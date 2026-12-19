#!/usr/bin/env python3
"""Decisions and checks of scripts/mac/test_mac.sh (macOS UI test design, section 6.3).

The shell script runs xcodebuild, tart, ssh and tar; everything that decides what runs, and every
check of what ran, is here as pure functions so that scripts/mac/tests/test_mac_ui_runner.py can break
them directly (design 6.3 "判定は ... 純粋な関数に置く", chapter 7).

Design: artifact/topics/macos-c-abi/designs/2026-11-23-macos-c-abi-ui-test-design.md

Two ways to run (6.3):
  vm   A tart VM that the runner qualifies by fact every time (6.3 step 0). No approval: the VM has
       no personal account, no shared clipboard and no shared folder. The sources go in by tar over
       ssh, the VM builds and runs, and only the values of 3.4 come back.
  mac  The user's own Mac. The three pillars of the iOS runner (U-9): the runner selects the tests
       by their declared categories, the declarations are checked (the enumeration comes from the
       VM, the build of this Mac is checked against it), and the user approves every run
       (--dry-run writes the list with a one-time ID, --approved consumes it in a ledger).

The C ABI's tests (test_mac.sh --capi; C ABI design part 2, 12.1 and 12.5) run in a VM only, by the same
qualification and hand-over: MacLibraryCApiTests and MacLibraryCApiHostlessTests in four variants (no sanitizer,
ASan, TSan, x86_64 under Rosetta). capi-unit-record judges a variant in the VM, capi-accept re-checks its record on
this Mac, and capi-summary decides the run.

The upgrade test from the 1.14.0 sample to 2.0.0 (test_mac.sh --upgrade; artifact/topics/macos-c-abi/designs/
2026-12-05-macos-c-abi-upgrade-test-design.md) runs UpgradeUITests in a VM by the same qualification and hand-over:
upgrade-plan makes a plan of `"mode": "upgrade"`, the upgrade-* commands check the 1.x tree, the two xctestrun copies,
the placed app's framework and registered copies and the fireAt line, upgrade-json writes the closed upgrade.json,
and summary judges such a plan without a baseline.

This module must run on the VM's /usr/bin/python3 (3.9): no `match`, no `X | Y` types.

Updating the pinned hashes (TRUSTED_FILES, FROZEN_FILES): only after a review of the change by
another model (iOS design 2 "信頼する部分"). `python3 scripts/mac/mac_ui_runner.py hashes` prints the
current values; record the review in artifact/topics/macos-c-abi/ next to the change.
"""

import argparse
import datetime
import fcntl
import hashlib
import io
import json
import os
import pathlib
import plistlib
import pwd
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time

# --- Fixed tables ---------------------------------------------------------------------------

UI_TARGET = "MacLibraryExampleUITests"
LIBRARY_UNIT_TARGET = "MacLibraryTests"
EXAMPLE_UNIT_TARGET = "MacLibraryExampleTests"
UNIT_TARGETS = (LIBRARY_UNIT_TARGET, EXAMPLE_UNIT_TARGET)
SAMPLE_BUNDLE_ID = "com.jonghyunkim.mac.nativetoolkit.example"
RUNNER_BUNDLE_ID = "mac.library.example.MacLibraryExampleUITests.xctrunner"
BASE_CLASS = "SampleUITestCase"

# The declared categories (3.3) and the ones that never run on this Mac (VM only).
CATEGORIES = ("notification", "ncsettings", "settings", "badge", "clipboard", "pasteprivacy", "sharepicker",
              "realservice", "panels", "coldstart")
VM_ONLY_CATEGORIES = ("ncsettings", "pasteprivacy", "realservice")
MAC_CATEGORIES = tuple(c for c in CATEGORIES if c not in VM_ONLY_CATEGORIES)

FEATURES = ("Dialog", "Notification", "Share", "Clipboard")
COMMON_FEATURE = "Common"
# Tests of one feature that go through another one too: they run with either. The same entries as `also` of
# scripts/common/test_features.json for this target (scripts/mac/tests/test_mac_ui_runner.py compares them; the VM gets
# the runner's two scripts only, so the table is not read here).
ALSO_FEATURES = {"ShareUITests/testS20_aShareWaitsForTheLibrarysDialog": ("Dialog",)}

# Classes in the order of 6.3 step 7, with their feature. Common runs with every --feature.
# The notification classes always run one test per xcodebuild (6.3 step 7).
UI_CLASSES = (
    ("SupportRuleTests", COMMON_FEATURE),
    ("NavigationUITests", COMMON_FEATURE),
    ("IdentifierInventoryUITests", COMMON_FEATURE),
    ("DialogUITests", "Dialog"),
    ("NotificationUITests", "Notification"),
    ("NotificationEventUITests", "Notification"),
    ("NotificationColdStartUITests", "Notification"),
    ("ClipboardSampleViewUITests", "Clipboard"),
    ("ClipboardSampleWaitRuleTests", "Clipboard"),
    ("ClipboardPasteUITests", "Clipboard"),
    ("ShareUITests", "Share"),
)
NOTIFICATION_CLASSES = ("NotificationUITests", "NotificationEventUITests", "NotificationColdStartUITests")
# The permission stage (U-7; VM only by its categories) and the paste privacy stage (U-12).
PERMISSION_CLASS = "NotificationPermissionUITests"
PERMISSION_ORDER = ("testNP2_requestPermissionDontAllow", "testNP3_showImmediateAsksThenShows",
                    "testNP1_requestPermissionAllow")
PRIVACY_CLASS = "ClipboardPrivacyUITests"
SEPARATE_CLASSES = ((PERMISSION_CLASS, "Notification"), (PRIVACY_CLASS, "Clipboard"))
# The U-30 probes (2026-11-28): one call per probe, only in a --qualification plan.
QUALIFICATION_CLASSES = ("MacQualificationProbeTests",)
# The watch (U-20): first of the notification tests, only when one is selected.
WATCH_TEST = "NotificationUITests/testN4_showImmediateBanner"
# Tests that share the sample's Share picker and may open Mail (S11): Mail is stopped after the class.
MAIL_CLASS = "ShareUITests"
# Classes whose tests never launch the sample, so they attach no button coverage (5.7).
NO_SAMPLE_CLASSES = ("SupportRuleTests", "ClipboardSampleWaitRuleTests")
# Classes only a script of their own runs (the upgrade test design, 2026-12-05, UG-12): enumerated and declared like
# the others, never selected by a normal plan (excluded as scriptOnly, in the VM too). `test_mac.sh --upgrade` runs
# UpgradeUITests one half per xcodebuild call from the plan of `upgrade-plan` (UG-13).
UPGRADE_CLASS = "UpgradeUITests"
SCRIPT_ONLY_CLASSES = ((UPGRADE_CLASS, "Notification"),)

ONE_TEST_TIMEOUT_SECONDS = 15 * 60
CLASS_TIMEOUT_SECONDS = 60 * 60

# Per-class minimum declarations (U-9 pillar 2 (2)); CLASS_ANY_OF: every test declares one of them.
CLASS_MINIMUMS = {
    "ClipboardSampleViewUITests": {"clipboard"},
    "ClipboardPasteUITests": {"clipboard"},
    PRIVACY_CLASS: {"clipboard", "pasteprivacy"},
    "NotificationEventUITests": {"notification"},
    "NotificationColdStartUITests": {"notification", "coldstart"},
    PERMISSION_CLASS: {"notification", "ncsettings"},
    UPGRADE_CLASS: {"notification", "ncsettings"},
}
CLASS_ANY_OF = {"ShareUITests": {"sharepicker", "realservice"}}

# Exclusion reasons (3.4 ExclusionReason): the one vocabulary of --dry-run, the results and the baseline.
EXCLUSION_REASONS = ("category", "vmOnly", "osOnly", "macDeferred", "qualificationOnly", "environmentExclusion",
                     "auditExpired", "ownerUnverified", "noUIOnThisMac", "scriptOnly")

# Tests that run only in the VM whatever their categories say. None today: every VM-only test is
# VM only through its categories (ncsettings, pasteprivacy, realservice). Keys must be declared.
VM_ONLY_TESTS = frozenset()
# Tests that run only on one major version of macOS (U-16, U-33). The back button cannot be pressed on
# 15.8.3 (9.0 (2)); 15 has no Copy in the share picker (M-3).
OS_ONLY_TESTS = {
    "NavigationUITests/testM1b_backReturnsToTheMenu": "26",
    "NavigationUITests/testM2_reopenedScreensStartFromTheirInitialState": "26",
    "ClipboardSampleViewUITests/testObservationStopsWhenTheScreenIsLeft": "26",
    "ShareUITests/testS2_shareTextCopy": "26",
    "ShareUITests/testS4_shareURLCopy": "26",
    # The upgrade test's group C (UG-9, UG-12): 15 replies through the 1.x category, 26 opens (mac26-reply is deferred).
    "UpgradeUITests/testUC2_upgradedRepliesThroughTheLegacyCategory": "15",
    "UpgradeUITests/testUC2b_upgradedOpensThroughTheLegacyCategory": "26",
}
# What each deferred test presses that has not been checked on macOS 26 (5.0, U-5, U-30): on 26 (the 26 VM
# since D-21 was revised on 2026-11-28; never this Mac) a test is selected only when every target of it is
# in MAC_VERIFIED_TARGETS. The reason is
# macDeferred when the test also waits for the Reply check (U-5), ownerUnverified otherwise.
MAC_DEFERRED_TESTS = {
    "NotificationEventUITests/testN20_categoryAddsOptions": ("ownerUnverified", ("notificationMenuItem",)),
    "NotificationEventUITests/testN23_openAction": ("ownerUnverified", ("notificationMenuItem",)),
    "NotificationColdStartUITests/testNC2_openActionLaunches": ("ownerUnverified", ("notificationMenuItem",)),
    "NotificationEventUITests/testN24_replyAction": ("macDeferred", ("notificationMenuItem", "replyInBanner")),
    "NotificationColdStartUITests/testNC3_replyLaunches": ("macDeferred", ("notificationMenuItem", "replyInBanner")),
    "ClipboardPasteUITests/testCB1_pasteButtonPastesWithoutConfirmation": ("ownerUnverified", ("pasteButton",)),
    "ShareUITests/testS2_shareTextCopy": ("ownerUnverified", ("pickerCopy",)),
    "ShareUITests/testS4_shareURLCopy": ("ownerUnverified", ("pickerCopy",)),
}
PRESS_TARGETS = ("notificationMenuItem", "replyInBanner", "pasteButton", "pickerCopy")
# The press targets checked on macOS 26: the results of U-30 (run in the 26 VM), copied here by hand after their
# record is read; the runner never writes this table. 2026-11-28, the mac26 stage in the 26 VM (26.6.2):
# MacQualificationProbeTests Q2 (the menu item), Q3 (Copy) and Q4 (the PasteButton) passed the check before the
# press (their owners; the candidates were not pressed). replyInBanner is the mac26-reply stage.
MAC_VERIFIED_TARGETS = frozenset({"notificationMenuItem", "pickerCopy", "pasteButton"})
# Tests of the qualification stages (U-30): never in a normal run or a baseline. mac26 and mac26-reply run in
# the 26 VM (`--where vm26`), vm-ja in the 15 VM (D-21 revised 2026-11-28).
QUALIFICATION_ONLY_TESTS = {
    "mac26": frozenset({"MacQualificationProbeTests/testQ1_windowOwnersAreReadable",
                        "MacQualificationProbeTests/testQ2_notificationMenuItemPassesTheCheck",
                        "MacQualificationProbeTests/testQ3_pickerCopyPassesTheCheck",
                        "MacQualificationProbeTests/testQ4_pasteButtonPassesTheCheck"}),
    "mac26-reply": frozenset({"MacQualificationProbeTests/testR1_replyStaysInTheBanner"}), "vm-ja": frozenset()}
QUALIFICATION_WHERE = {"mac26": "vm26", "mac26-reply": "vm26", "vm-ja": "vm"}
# Exclusions per environment (U-33: if the back button cannot be pressed on 26 either). Empty.
ENVIRONMENT_EXCLUSIONS = {"vm": {}, "vm26": {}, "mac": {}}

# The fixed Clipboard classes (U-26): their files are pinned whole and their methods listed (0c 3.1).
FROZEN_FILES = {
    "ClipboardSampleViewUITests.swift": "c1924aa9b959fd7d931248b5ebaecf0fc17dcdb0875b0472bfa80b4fbdccf028",
    "ClipboardSampleWaitRuleTests.swift": "c861faa4babd1f36578997532e2fe72881179b8c30b10c28e3fcadc0b7bbf0cb",
}
FROZEN_METHODS = {
    "ClipboardSampleViewUITests": (
        "testEveryButtonReportsAResult", "testAnExpectationThatDoesNotHoldIsShownAsAFailure",
        "testTheScopeArgumentFollowsThePicker", "testAnOrdinaryFailureIsRecordedInTheReachedList",
        "testCreatingANamedPasteboardAgainKeepsItsContents", "testCreatingAUniquePasteboardAgainReleasesThePreviousOne",
        "testANamedPasteboardGoesFromCreationThroughUseToRemoval",
        "testAUniquePasteboardGoesFromCreationThroughUseToRemoval", "testAppendFollowsTheOwnershipTheCopyReturned",
        "testObservationStopsWhenTheScreenIsLeft", "testACallerSuppliedPasteboardNameIsNotShown",
    ),
    "ClipboardSampleWaitRuleTests": (
        "testTheSameTextFromAnEarlierClickIsNotAccepted", "testAResultFromAnotherButtonIsNotAccepted",
        "testTheResultOfThisClickIsAccepted", "testALongerButtonNameDoesNotStandInForTheShorterOne",
        "testADetailWordDoesNotStandInForALabel", "testARepeatWithIdenticalTextIsAccepted",
    ),
}

# The trusted part (iOS design 2; macOS 6.1): the base file and the Support files, pinned per file.
# Pinned in stage 0d (2026-11-23) from commit 623a919b, the end of stage 0c. NotificationCenterUI,
# NotificationRules and OtherApps pinned again on 2026-11-24 after Codex's FinderFront review v1-v3
# (reviews/2026-11-23-macos-c-abi-finderfront-review-v1.md; stage 0d working notes 17).
# NotificationCenterUI pinned again on 2026-11-28 (pressInCenter: detection in the VM; Codex presscenter review v1).
# NotificationCenterUI and NotificationRules pinned again on 2026-11-28 (CenterLayoutRule; runner review v7 Codex B-1),
# and again the same day (the exceptions from the snapshot's parents; CenterLayoutRule review v1 A-1, A-2).
# NotificationRules, NotificationCenterUI, SampleApp, SharePicker and Panels pinned again on 2026-11-28 (the 26 VM:
# the closing root and the moving highlight, the probes' checks without a press, the panel column scrolled in).
# NotificationRules pinned again on 2026-11-30 (TB-0's VM runs, N22 on 15: the closing root of 15 for a press of the
# body, at the highlighted frame only; the C ABI's copy has the same rule).
# LegacySampleApp and NotificationScreen pinned again on 2026-12-06 (the upgrade test's implementation review: the 1.x
# halves' step table, the gate's skip code, the margin line, realpath(3); the shared host value wait and click time),
# after a review of the change by a Claude subagent (zero A; recorded in the upgrade test design, chapter 16).
BASE_FILE = "Support/SampleUITestCase.swift"
TRUSTED_FILES = {
    "Support/LegacySampleApp.swift": "e961bec120fb6ca793e9867b6b080942e0b84b47dc4d61ed573634efa3c25633",
    "Support/NotificationCenterUI.swift": "55c676616b29226e59985fc6093ee601da74fba88f840a3c88cfebe9f24171c8",
    "Support/NotificationCleanup.swift": "0b176bdde9c83566af5d3e653a0ad4f4e73312dd9f941036bf4205033eea0840",
    "Support/NotificationRules.swift": "908dadc51fc593db59132f8a3aa2e58ce5ac9c0e74f955695b301adace75cf65",
    "Support/NotificationScreen.swift": "4e2e81999bff2135bf9f4bddb8e8cd1d5bb9ba6d39b6431911f30cd3370063b4",
    "Support/OtherApps.swift": "165dfc696861f02159cc53a1fddeaacf156124a5929dd492936a524bd7bc56dc",
    "Support/Panels.swift": "04a858f6e6aae1ca4b5d4cc61bc09c2a340b7c358b686ae9f7db3d58161917e3",
    "Support/PrivacyPrompt.swift": "e552df65bbe391a0c4e5d6a003ef31c37d1847910168a300b2ea64384e01cf2c",
    "Support/RunnerPasteboard.swift": "7a4f14256a5808ebbcf0300aaa6370a1ac34d1fae8038b39bac20789fb336f27",
    "Support/SampleApp.swift": "fd9eda008b0223cacf000bd16f754576356b12f4a58eaa72ccd0d27e442c3113",
    "Support/SampleUITestCase.swift": "a1f2e883faf8c27bedace3b7a3163fb0bb5b3c398a5fb056fe868d799cb2fa19",
    "Support/SharePicker.swift": "2ef94af39439d39671b28464b0362408802877c747973fa8b18365c3f594eecf",
    "Support/StepCode.swift": "14924983b077d56945fe7ad83ce09f311aac4d5f9cbccb5617472264d6433a7f",
    "Support/SystemLabels.swift": "77c5daac0a7fc0de8f880eeeea009493e299e4bfcfd7e9230f2c69e711f8c295",
    "Support/UnexpectedInterruptionGuard.swift": "f1c9b99b3a5de5a420ca09f53b5a563a6c9ed16df2fe9a0d96b06827cd77cfad",
    "Support/WaitRule.swift": "accb6087e9294087b76ab5fa23a37336084e365fe91c71764bf65096b276e704",
}
DECLARATIONS_FILE = "Support/DeviceRequirements.json"
# The app the UI test target tests (its build settings' TEST_TARGET_NAME).
UI_TEST_TARGET_NAME = "MacLibraryExample"
STEP_CODE_FILE = "Support/StepCode.swift"

# Names that drive the system, the Mac or the pasteboard directly (6.1 "危ない名前"): only in the
# trusted part. `supportRoot` is the Support files' shared XCUIApplication (0c 1.7 (9)).
DANGEROUS_NAMES = ("XCUIApplication", "NSPasteboard", "NSWorkspace", "NSRunningApplication", "Process",
                   "addUIInterruptionMonitor", "typeKey", "typeText", "coordinate", "supportRoot")
# The frozen files' known occurrences, checked by count (0c 3.1).
FROZEN_DANGEROUS_COUNTS = {
    "ClipboardSampleViewUITests.swift": {"XCUIApplication": 9},
    "ClipboardSampleWaitRuleTests.swift": {},
}
# Known uses in the test files of a Support wrapper that has a dangerous name: (file, name) -> count.
# DialogUITests calls SampleAlert.typeKey, which checks the alert and the focus before the key (5.0).
# The allowance names the receiver too: `alert.typeKey(` only (Claude B-15).
TEST_FILE_DANGEROUS_ALLOWANCES = {("DialogUITests.swift", "typeKey"): (1, "alert")}
# The frozen files' identifier strings (`clipboard.`), checked by count (0c 3.1).
FROZEN_IDENTIFIER_COUNTS = {"ClipboardSampleViewUITests.swift": 10, "ClipboardSampleWaitRuleTests.swift": 0}
FORBIDDEN_NAMES = ("XCTExpectFailure", "XCTExpectedFailure", "XCTestObservationCenter", "XCTestObservation",
                   "NSPrincipalClass")
ALLOWED_IMPORTS = {"XCTest", "Foundation"}
ALLOWED_SUPPORT_IMPORTS = ALLOWED_IMPORTS | {"AppKit", "Darwin", "CoreGraphics"}
ALLOWED_ATTRIBUTES = {"MainActor", "discardableResult", "escaping", "Sendable", "autoclosure", "unknown"}
ALLOWED_POUND = {"available", "unavailable", "file", "fileID", "filePath", "line", "column", "function", "dsohandle"}
CONDITIONAL_POUND = {"if", "elseif", "else", "endif"}
HOOKS = ("setUpAfterGate", "tearDownAfterGate")
IDENTIFIER_STRING = re.compile(r"(?<![A-Za-z0-9_])(menu|dialog|notification|share|clipboard)\.(?=[A-Za-z]|$)")
FORBIDDEN_IN_TEST_FILES = {"extension", "protocol", "deinit", "required", "convenience", "dynamic"}
MODIFIERS = {"final", "private", "fileprivate", "internal", "public", "open", "nonisolated", "static", "class",
             "override", "mutating", "nonmutating", "lazy", "weak", "unowned", "indirect", "dynamic",
             "required", "convenience", "optional", "package"}

# Intended skips (6.3 "結果の読み方"): none today.
INTENDED_SKIPS = ()

# The VM (6.3 step 0, U-25). Provenance: 0a chapter 1.
VM_PROVENANCE = "cirrus-vanilla-15.7.7+15.8.3"
VM_OS = ("15.8.3", "24H241")
VM_XCODE = ("26.3", "17C529")
VM_LANGUAGE = "en-US"
# Every account of the VM must be of these types; only HolidayCalendar may be authenticated (it is a
# system account). Anything else, a Mail account above all, fails the qualification (fail closed).
VM_ALLOWED_ACCOUNT_TYPES = {"com.apple.account.HolidayCalendar": True, "com.apple.account.OnMyDevice": False,
                            "com.apple.account.iTunesStore": False}
MAC_MAJOR = "26"
# The VMs (6.3 step 0, U-25). D-21 was revised on 2026-11-28: macOS 26 is tested in a tart VM too and no UI test
# runs on this Mac (a notification of the user's that comes right before a click can take it: Codex presscenter
# review v1 A-1). Per VM: the tart name used by default, the SHA-256 of the IOPlatformUUID it must have (the raw
# value never goes into the repository; design 3.4, runner review v7: Claude C-3), the OS and Xcode it must run,
# its provenance and its major version. A value of None is not set up yet, and such a VM never qualifies.
VM_PROFILES = {
    "vm": {"name": "ntk-macos-15-new", "uuidSha256": "312580403526421032b40fadb9abc1de8ec6989094f6ec1d423240d1c7257d8e", "os": VM_OS,
           "xcode": VM_XCODE, "provenance": VM_PROVENANCE, "major": "15"},
    # 2026-11-28: made from Cirrus Labs' macos-tahoe-vanilla 26.6.2 and kept at 26.6.2 (25G83): the update to 26.7.3
    # needs 21.71 GB free and the VM has 18 GB (a recovery partition after the main one cannot be removed with SIP
    # on). Made again when Cirrus Labs publishes a 26.7 image. Xcode 26.6 copied from this Mac.
    "vm26": {"name": "ntk-macos-26", "uuidSha256": "98f721491be2debd258564157fd5ae2b386d5919969164f17af755e508a3a7f9",
             "os": ("26.6.2", "25G83"), "xcode": ("26.6", "17F113"),
             "provenance": "cirrus-macos-tahoe-vanilla-26.6.2", "major": "26"},
}
WHERE_VALUES = ("vm", "vm26", "mac")


def is_vm(where):
    return where in VM_PROFILES
# The Xcode this Mac builds with (U-23).
MAC_XCODE = "26.6"

COVERAGE_ATTACHMENT = re.compile(r"^ntk-button-coverage-v1(_\d+_[0-9A-Fa-f-]+)?\.json$")
APPROVAL_ID = re.compile(r"^[0-9a-f]{32}$")
APPROVAL_HOURS = 12
# What must be shown in the VM before anything runs on this Mac (design 9.2 last line, U-8, 9.1 and
# U-30): each value is where the check is recorded, or None while it is not done. An approval is
# refused while any is None (Claude B-14, Codex B-5). Since D-21 was revised (2026-11-28) no UI test runs on
# this Mac, but the table stays whole: an approval of this Mac, one of the audited unit suites only too, stays
# refused until every item is recorded. Whether to drop the table is decided after the 26 VM runs (runner
# review v7: Claude C-1).
MAC_RUN_PREREQUISITES = {
    # U-8: the monitor really stops a test, pressing nothing (an unexpected alert in the VM; 2026-11-28).
    "u8MonitorStopsTheTest": "artifact/topics/macos-c-abi/results/2026-11-28-macos-c-abi-prereq-u8-monitor.md",
    # 9.1: the parent KILLed during a real recording; the group stops, the sample left keeps the folder (2026-11-28).
    "killDuringRecording": "artifact/topics/macos-c-abi/results/2026-11-28-macos-c-abi-prereq-kill-during-recording.md",
    "windowOwnersReadableOn26": None,      # U-30 mac26 (now in the 26 VM): CGWindowListCopyWindowInfo on 26
    "decoyNotificationRoot": None,         # 6c and 7 "根（動き）": nothing reaches a decoy with the same title
}


def prerequisite_status(repo, table=None):
    """{name: record path or None}. A value counts only when it is a path inside artifact/ of the
    repository that exists (Claude v2 C-5); anything else is None, as if not checked."""
    status = {}
    for name, value in (MAC_RUN_PREREQUISITES if table is None else table).items():
        ok = isinstance(value, str) and value.startswith("artifact/") and ".." not in value.split("/") \
            and (pathlib.Path(repo) / value).is_file()
        status[name] = value if ok else None
    return status
DEFAULT_LEDGER = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir) / "Library" / "Application Support" / "native-toolkit" \
    / "test_mac-approvals.log"
LEDGER_LINE = re.compile(r"^[0-9a-f]{32}\t\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\+00:00|Z)\tmac$")
# The runner's own output under mac/ (git-ignored by mac/.gitignore; 3.4).
MAC_OUTPUT_PREFIX = "mac/MacLibraryExample/build/"
RUNNER_FILES = ("scripts/mac/mac_ui_runner.py", "scripts/mac/test_mac.sh", "scripts/mac/mac_unit_audit.json")
AUDIT_FILE = "scripts/mac/mac_unit_audit.json"
# The audit is bound to these parts of the tree (U-29): MacLibrary, MacLibraryTests, the project, the scheme
# and the workspace. The Unity plugin's Clipboard sources were in it while ClipboardDocumentationTests and
# ClipboardLogAuditTests read them (unit audit review v1: Codex B-2); since stage 0e (D-22) the plugin is out
# of the build and those two suites read MacLibrary's sources only.
AUDIT_TREE_PATHS = ("mac/MacLibrary/MacLibrary", "mac/MacLibrary/MacLibraryTests",
                    "mac/MacLibrary/MacLibrary.xcodeproj/project.pbxproj",
                    "mac/MacLibrary/MacLibrary.xcodeproj/xcshareddata/xcschemes",
                    "mac/MacWorkspace.xcworkspace/contents.xcworkspacedata")
AUDIT_PATTERNS = {
    "NSPasteboard.general": r"NSPasteboard\.general\b",
    ".general": r"(?<!NSPasteboard)\.general\b",
    "NSGeneralPboard": r"NSGeneralPboard",
    "CFPasteboard general": r"Apple CFPasteboard general",
    "NSPasteboard(name:": r"NSPasteboard\(\s*name\s*:",
    "MacClipboardManager.shared": r"MacClipboardManager\.shared\b",
    "UNUserNotificationCenter.current": r"UNUserNotificationCenter\.current\b",
    "MacNotificationManager.shared": r"MacNotificationManager\.shared\b",
    "NSSharingService": r"NSSharingService\w*",
    "MacShareManager.shared": r"MacShareManager\.shared\b",
    "NSWorkspace": r"NSWorkspace\w*",
    "TEST_HOST": r"TEST_HOST",
}
AUDIT_WORDS = tuple(AUDIT_PATTERNS)
# The suites share these helpers; their words are counted too (Claude B-11).
AUDIT_HELPER_GLOB = "**/Mock*.swift"


class RunnerError(Exception):
    """A check failed; the message says which and why."""


# --- Names (6.1 DeviceRequirements.json) ----------------------------------------------------

_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*/test[A-Za-z0-9_]*$")


def key_from_enumeration_id(identifier):
    """`MacLibraryExampleUITests/<Class>/<method>()` -> `<Class>/<method>`."""
    parts = identifier.split("/")
    if len(parts) != 3 or parts[0] != UI_TARGET or not parts[2].endswith("()"):
        raise RunnerError(f"unexpected enumeration identifier: {identifier}")
    return _checked_key(f"{parts[1]}/{parts[2][:-2]}", identifier)


def key_from_node_id(node_id):
    """`<Class>/<method>()` (xcresult nodeIdentifier) -> `<Class>/<method>`."""
    if not node_id.endswith("()") or node_id.count("/") != 1:
        raise RunnerError(f"unexpected nodeIdentifier: {node_id}")
    return _checked_key(node_id[:-2], node_id)


def enumeration_id_from_key(key):
    return f"{UI_TARGET}/{key}()"


def _checked_key(key, original):
    if not _KEY.match(key):
        raise RunnerError(f"not <Class>/test<Name>: {original}")
    return key


def class_of(key):
    return key.split("/", 1)[0]


def method_of(key):
    return key.split("/", 1)[1]


def duplicates(items):
    seen, repeated = set(), []
    for item in items:
        if item in seen and item not in repeated:
            repeated.append(item)
        seen.add(item)
    return repeated


# --- Enumeration (6.3 VM step 3) ------------------------------------------------------------

def parse_enumeration(text):
    """The UI test identifiers of `-enumerate-tests -test-enumeration-style flat
    -test-enumeration-format json`, in order. Only `MacLibraryExampleUITests/` entries are kept
    (the unit tests come too). The base class may be listed without methods; any other such
    entry stops the run."""
    data = json.loads(text)
    if data.get("errors"):
        raise RunnerError(f"the enumeration reported errors: {data['errors']}")
    values = data.get("values")
    if not isinstance(values, list) or len(values) != 1:
        raise RunnerError("the enumeration must have exactly one value (one test plan configuration)")
    if values[0].get("disabledTests"):
        raise RunnerError(f"the enumeration lists disabled tests: {values[0]['disabledTests']}")
    identifiers = []
    for test in values[0].get("enabledTests", []):
        identifier = test.get("identifier", "")
        if not identifier.startswith(UI_TARGET + "/"):
            continue
        if identifier.count("/") == 1:
            if identifier != f"{UI_TARGET}/{BASE_CLASS}":
                raise RunnerError(f"a class without test methods other than {BASE_CLASS}: {identifier}")
            continue
        key_from_enumeration_id(identifier)
        identifiers.append(identifier)
    return identifiers


def parse_declarations(text):
    """`Support/DeviceRequirements.json` -> {key: [categories]}. Repeated keys fail even though
    JSON parsers keep the last one silently."""
    def no_duplicates(pairs):
        repeated = duplicates([k for k, _ in pairs])
        if repeated:
            raise RunnerError(f"{DECLARATIONS_FILE} repeats keys: {repeated}")
        return dict(pairs)

    data = json.loads(text, object_pairs_hook=no_duplicates)
    if set(data) != {"schema", "tests"} or data["schema"] != 1 or not isinstance(data["tests"], dict):
        raise RunnerError(f"{DECLARATIONS_FILE} must be {{\"schema\": 1, \"tests\": {{...}}}}")
    table = {}
    for key, categories in data["tests"].items():
        _checked_key(key, key)
        if not isinstance(categories, list) or not all(isinstance(c, str) for c in categories):
            raise RunnerError(f"{DECLARATIONS_FILE} {key}: the value must be an array of strings")
        unknown = [c for c in categories if c not in CATEGORIES]
        if unknown:
            raise RunnerError(f"{DECLARATIONS_FILE} {key}: unknown categories {unknown}")
        if duplicates(categories):
            raise RunnerError(f"{DECLARATIONS_FILE} {key}: repeated categories {duplicates(categories)}")
        table[key] = list(categories)
    return table


def known_classes():
    return {c for c, _ in UI_CLASSES + SEPARATE_CLASSES + SCRIPT_ONLY_CLASSES} | set(QUALIFICATION_CLASSES)


def script_only_class_names():
    return {c for c, _ in SCRIPT_ONLY_CLASSES}


def table_keys():
    """Every key the runner's tables name; each must be declared (a renamed test stops the runner
    instead of dropping out of a table)."""
    keys = set(VM_ONLY_TESTS) | set(OS_ONLY_TESTS) | set(MAC_DEFERRED_TESTS) | ({WATCH_TEST} if WATCH_TEST else set())
    for tests in QUALIFICATION_ONLY_TESTS.values():
        keys |= set(tests)
    for table in ENVIRONMENT_EXCLUSIONS.values():
        keys |= set(table)
    keys |= {f"{PERMISSION_CLASS}/{m}" for m in PERMISSION_ORDER}
    return keys


def check_enumeration(identifiers, declarations):
    """VM step 3: the enumeration against the table, the class list, the minimums, the runner's
    tables and the frozen classes. Returns the problems (an empty list passes)."""
    problems = []
    if duplicates(identifiers):
        problems.append(f"the enumeration repeats identifiers: {duplicates(identifiers)}")
    keys = [key_from_enumeration_id(i) for i in identifiers]
    missing = sorted(set(keys) - set(declarations))
    extra = sorted(set(declarations) - set(keys))
    if missing:
        problems.append(f"tests without a declaration in {DECLARATIONS_FILE}: {missing}")
    if extra:
        problems.append(f"declarations without a test: {extra}")
    classes = {class_of(k) for k in keys}
    if classes != known_classes():
        problems.append(f"the enumerated classes differ from the runner's classes: not listed "
                        f"{sorted(classes - known_classes())}, not enumerated {sorted(known_classes() - classes)}")
    problems += check_class_minimums(declarations)
    undeclared = sorted(table_keys() - set(declarations))
    if undeclared:
        problems.append(f"the runner's tables name tests that are not declared (renamed?): {undeclared}")
    problems += check_frozen_methods(keys)
    return problems


def check_class_minimums(declarations):
    problems = []
    for key, categories in sorted(declarations.items()):
        minimum = CLASS_MINIMUMS.get(class_of(key), set())
        if not minimum <= set(categories):
            problems.append(f"{key} declares {sorted(categories)}, below the minimum of its class {sorted(minimum)}")
        any_of = CLASS_ANY_OF.get(class_of(key))
        if any_of and not any_of & set(categories):
            problems.append(f"{key} declares {sorted(categories)}, none of {sorted(any_of)} its class needs")
    return problems


def check_frozen_methods(keys):
    problems = []
    for cls, frozen in FROZEN_METHODS.items():
        methods = [method_of(k) for k in keys if class_of(k) == cls]
        if sorted(methods) != sorted(frozen):
            problems.append(f"{cls} methods differ from the frozen list: added {sorted(set(methods) - set(frozen))}, "
                            f"removed {sorted(set(frozen) - set(methods))}")
    return problems


# --- Hashes (6.3, iOS design 2 "信頼する部分") -----------------------------------------------

def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def file_sha256(path):
    return sha256_bytes(pathlib.Path(path).read_bytes())


def trusted_part_changes(tests_dir, pinned=None):
    """[(file, pinned, actual)] for the trusted files that differ (actual is None when missing),
    and Support files that are not in the table (a new Support file is not trusted)."""
    pinned = TRUSTED_FILES if pinned is None else pinned
    changes = []
    for relative, expected in sorted(pinned.items()):
        path = pathlib.Path(tests_dir) / relative
        actual = file_sha256(path) if path.is_file() else None
        if actual != expected:
            changes.append((relative, expected, actual))
    return changes


def frozen_file_problems(tests_dir, pinned=None):
    pinned = FROZEN_FILES if pinned is None else pinned
    problems = []
    for relative, expected in sorted(pinned.items()):
        path = pathlib.Path(tests_dir) / relative
        actual = file_sha256(path) if path.is_file() else None
        if actual != expected:
            problems.append(f"{relative} differs from the frozen file (sha256 {actual}, pinned {expected})")
    return problems


def folder_hash(root, exclude_prefixes=()):
    """One hash over every file under root (relative path and content), .DS_Store aside."""
    root = pathlib.Path(root)
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if (p.is_file() or p.is_symlink()) and p.name != ".DS_Store"):
        relative = path.relative_to(root).as_posix()
        if any(relative.startswith(prefix) for prefix in exclude_prefixes):
            continue
        content = os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
        digest.update(relative.encode() + b"\0" + sha256_bytes(content).encode() + b"\n")
    return digest.hexdigest()


def tree_hash(repo, paths):
    """One hash over the files git would hand over (`git ls-files -co --exclude-standard`) under
    the paths, the runner's output folder and .DS_Store aside. The same list goes to the VM."""
    files = git_file_list(repo, paths)
    digest = hashlib.sha256()
    for relative in files:
        path = pathlib.Path(repo) / relative
        if path.is_symlink():
            content = os.readlink(path).encode()
        elif path.is_file():
            content = path.read_bytes()
        else:
            continue  # deleted in the work tree but still listed
        digest.update(relative.encode() + b"\0" + sha256_bytes(content).encode() + b"\n")
    return digest.hexdigest()


def git_file_list(repo, paths):
    finished = subprocess.run(["git", "-C", str(repo), "ls-files", "-co", "--exclude-standard", "-z", "--", *paths],
                              capture_output=True)
    if finished.returncode != 0:
        raise RunnerError("git ls-files failed")
    names = [n.decode() for n in finished.stdout.split(b"\0") if n]
    return sorted(n for n in names if not n.startswith(MAC_OUTPUT_PREFIX) and not n.endswith("/.DS_Store")
                  and n != ".DS_Store")


def bundle_declaration_problems(source_path, bundle_paths):
    if not bundle_paths:
        return [f"no {DECLARATIONS_FILE} in the built test bundle"]
    expected = file_sha256(source_path)
    differing = [p for p in bundle_paths if file_sha256(p) != expected]
    return [f"{len(differing)} bundled copy(ies) differ from {DECLARATIONS_FILE}"] if differing else []


def bundle_info_plist_problems(info_plist_paths):
    problems = []
    for path in info_plist_paths:
        with open(path, "rb") as f:
            info = plistlib.load(f)
        if "NSPrincipalClass" in info:
            problems.append("the built test bundle's Info.plist sets NSPrincipalClass")
    return problems


def step_vocabulary(step_code_text):
    """The cases of `enum StepCode` (Support/StepCode.swift, a trusted file): the only values that
    may follow `NTK-STEP:` in what leaves the run (3.4)."""
    m = re.search(r"enum StepCode: String, CaseIterable \{(.*?)\n\}", step_code_text, re.S)
    if not m:
        raise RunnerError("Support/StepCode.swift has no `enum StepCode: String, CaseIterable`")
    cases = re.findall(r"^\s*case (\w+)\s*$", m.group(1), re.M)
    if not cases or duplicates(cases):
        raise RunnerError("Support/StepCode.swift: no cases, or repeated cases")
    return cases


# --- Closed source rules (6.1) ----------------------------------------------------------------

class Token:
    __slots__ = ("kind", "text", "line", "segments")

    def __init__(self, kind, text, line, segments=None):
        self.kind = kind          # ident, eident (`escaped`), string, regex, pound, attr, number, punct
        self.text = text
        self.line = line
        self.segments = segments  # literal parts of a string

    def __repr__(self):
        return f"Token({self.kind}, {self.text!r}, {self.line})"


class LexError(Exception):
    pass


_IDENT = re.compile(r"[^\W\d]\w*|\$\w+", re.UNICODE)
_NUMBER = re.compile(r"0[xob][0-9A-Fa-f_]+|\d[\d_]*(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?")
# A bare regex literal may follow these (6.1: `firstMatch(of: /.../)`); after a value, `/` divides.
_REGEX_AFTER_PUNCT = set("(,:=[{!&|?;")
_REGEX_AFTER_WORDS = {"return", "in", "case", "where", "try", "await", "throw", "if", "guard", "while"}


def lex(text):
    """Swift tokens without comments; string literals become one token with their literal parts,
    followed by the tokens of their interpolations (so code inside `\\(...)` is still checked).
    Regex literals (`/.../` and `#/.../#`) become one token, so their quotes do not open strings."""
    tokens, _, _ = _lex(text, 0, 1, stop_at_paren=False)
    return tokens


def _regex_may_start(tokens):
    if not tokens:
        return True
    prev = tokens[-1]
    if prev.kind == "punct":
        return prev.text in _REGEX_AFTER_PUNCT
    return prev.kind == "ident" and prev.text in _REGEX_AFTER_WORDS


def _bare_regex_end(text, i):
    """The index after the closing `/` of a bare regex literal starting at i, or None. A bare
    literal does not start with a space and stays on one line; `\\` escapes, `[...]` may hold `/`."""
    n = len(text)
    j = i + 1
    if j >= n or text[j] in " \t\n/*":
        return None
    in_class = 0
    while j < n:
        c = text[j]
        if c == "\n":
            return None
        if c == "\\":
            j += 2
            continue
        if c == "[":
            in_class += 1
        elif c == "]" and in_class:
            in_class -= 1
        elif c == "/" and not in_class:
            return j + 1 if text[j - 1] not in " \t" else None
        j += 1
    return None


def _lex(text, i, line, stop_at_paren):
    tokens = []
    depth = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
            i += 1
        elif c.isspace():
            i += 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            i, line = _skip_block_comment(text, i, line)
        elif re.match(r"#+/", text[i:i + 8]):
            pounds = len(re.match(r"#+", text[i:]).group(0))
            closing = "/" + "#" * pounds
            j = text.find(closing, i + pounds + 1)
            if j < 0:
                raise LexError(f"line {line}: unterminated extended regex literal")
            body = text[i:j + len(closing)]
            tokens.append(Token("regex", body, line))
            line += body.count("\n")
            i = j + len(closing)
        elif c == '"' or (c == "#" and re.match(r"#+\"", text[i:])):
            token, i, line, inner = _lex_string(text, i, line)
            tokens.append(token)
            tokens.extend(inner)
        elif c == "#":
            m = _IDENT.match(text, i + 1)
            if not m:
                raise LexError(f"line {line}: unsupported '#' construct")
            tokens.append(Token("pound", m.group(0), line))
            i = m.end()
        elif c == "/" and _regex_may_start(tokens) and _bare_regex_end(text, i) is not None:
            end = _bare_regex_end(text, i)
            tokens.append(Token("regex", text[i:end], line))
            i = end
        elif c == "@":
            m = _IDENT.match(text, i + 1)
            if not m:
                raise LexError(f"line {line}: '@' without a name")
            tokens.append(Token("attr", m.group(0), line))
            i = m.end()
        elif c == "`":
            j = text.find("`", i + 1)
            if j < 0:
                raise LexError(f"line {line}: unterminated escaped identifier")
            tokens.append(Token("eident", text[i + 1:j], line))
            i = j + 1
        elif _NUMBER.match(text, i) and c.isdigit():
            m = _NUMBER.match(text, i)
            tokens.append(Token("number", m.group(0), line))
            i = m.end()
        elif _IDENT.match(text, i):
            m = _IDENT.match(text, i)
            tokens.append(Token("ident", m.group(0), line))
            i = m.end()
        else:
            if stop_at_paren:
                if c == "(":
                    depth += 1
                elif c == ")":
                    if depth == 0:
                        return tokens, i + 1, line
                    depth -= 1
            tokens.append(Token("punct", c, line))
            i += 1
    if stop_at_paren:
        raise LexError(f"line {line}: unterminated string interpolation")
    return tokens, i, line


def _skip_block_comment(text, i, line):
    depth = 0
    n = len(text)
    while i < n:
        if text.startswith("/*", i):
            depth += 1
            i += 2
        elif text.startswith("*/", i):
            depth -= 1
            i += 2
            if depth == 0:
                return i, line
        else:
            if text[i] == "\n":
                line += 1
            i += 1
    raise LexError(f"line {line}: unterminated block comment")


def _lex_string(text, i, line):
    start_line = line
    pounds = 0
    while text[i] == "#":
        pounds += 1
        i += 1
    multiline = text.startswith('"""', i)
    i += 3 if multiline else 1
    closing = ('"""' if multiline else '"') + "#" * pounds
    escape = "\\" + "#" * pounds
    segments, current, inner = [], [], []
    n = len(text)
    while True:
        if i >= n:
            raise LexError(f"line {start_line}: unterminated string")
        if text.startswith(closing, i):
            i += len(closing)
            break
        if text.startswith(escape, i):
            j = i + len(escape)
            if j < n and text[j] == "(":
                segments.append("".join(current))
                current = []
                tokens, i, line = _lex(text, j + 1, line, stop_at_paren=True)
                inner.extend(tokens)
                continue
            if j < n:
                current.append(text[j])
                if text[j] == "\n":
                    line += 1
                i = j + 1
                continue
        ch = text[i]
        if ch == "\n":
            if not multiline:
                raise LexError(f"line {line}: newline in a single-line string")
            line += 1
        current.append(ch)
        i += 1
    segments.append("".join(current))
    return Token("string", "".join(segments), start_line, segments), i, line, inner


def file_role(relative):
    if relative == BASE_FILE:
        return "base"
    if relative in TRUSTED_FILES:
        return "trusted"
    if relative in FROZEN_FILES:
        return "frozen"
    return "test"


def _word(token, *words):
    return token is not None and token.kind == "ident" and token.text in words


def _at(tokens, i):
    return tokens[i] if 0 <= i < len(tokens) else None


def _preceding_declaration_words(tokens, i):
    """Modifiers and attributes written before the keyword at i."""
    modifiers, attributes = [], []
    j = i - 1
    while j >= 0:
        t = tokens[j]
        if t.kind == "ident" and t.text in MODIFIERS:
            modifiers.append(t.text)
        elif t.kind == "attr":
            attributes.append(t.text)
        elif t.kind == "punct" and t.text == ")" and _attribute_argument_start(tokens, j) is not None:
            j = _attribute_argument_start(tokens, j)
            continue
        else:
            break
        j -= 1
    return modifiers, attributes


def _attribute_argument_start(tokens, close_index):
    depth = 0
    for j in range(close_index, -1, -1):
        if tokens[j].kind == "punct" and tokens[j].text == ")":
            depth += 1
        elif tokens[j].kind == "punct" and tokens[j].text == "(":
            depth -= 1
            if depth == 0:
                return j - 1 if j > 0 and tokens[j - 1].kind == "attr" else None
    return None


def check_swift_source(relative, text):
    """The closed rules of 6.1 for one file of the test folder. Returns the problems."""
    role = file_role(relative)
    try:
        tokens = lex(text)
    except LexError as e:
        return [f"{relative}: cannot read the source ({e})"]
    problems = []

    def problem(token, message):
        problems.append(f"{relative}:{token.line}: {message}")

    dangerous_counts = {name: 0 for name in DANGEROUS_NAMES}
    identifier_strings = 0
    for i, t in enumerate(tokens):
        nxt = _at(tokens, i + 1)
        prev = _at(tokens, i - 1)
        if t.kind == "pound":
            # `#if` and its kin are never in ALLOWED_POUND (6.1: no conditional compilation anywhere).
            if t.text not in ALLOWED_POUND:
                problem(t, f"#{t.text} is not allowed" + (" (6.1)" if t.text in CONDITIONAL_POUND else ""))
            continue
        if t.kind == "attr":
            if t.text not in ALLOWED_ATTRIBUTES:
                problem(t, f"the attribute @{t.text} is not allowed")
            continue
        if t.kind == "regex":
            continue
        if t.kind == "string":
            if role in ("test", "frozen") and any(IDENTIFIER_STRING.search(s) for s in t.segments):
                identifier_strings += 1
                if role == "test":
                    problem(t, "an identifier string of the sample outside the trusted part")
            if "NSPrincipalClass" in t.text:
                problem(t, "NSPrincipalClass is not allowed")
            continue
        if t.kind not in ("ident", "eident"):
            continue
        word = t.text
        if word in DANGEROUS_NAMES:
            allowance = TEST_FILE_DANGEROUS_ALLOWANCES.get((relative.rsplit("/", 1)[-1], word))
            receiver_ok = allowance is not None and _at(tokens, i - 1) is not None and _at(tokens, i - 1).text == "." \
                and _word(_at(tokens, i - 2), allowance[1]) and nxt is not None and nxt.text == "("
            dangerous_counts[word] += 1
            if role == "test" and allowance is not None and not receiver_ok:
                problem(t, f"{word} is allowed here only as {allowance[1]}.{word}(...)")
        if word in FORBIDDEN_NAMES:
            problem(t, f"{word} is not allowed")
        if t.kind == "eident":
            continue  # `class` in backticks is a name, not the keyword
        if word == "import":
            k = i + 1
            if _word(_at(tokens, k), "struct", "class", "enum", "protocol", "typealias", "func", "var", "let"):
                k += 1
            module = _at(tokens, k)
            allowed = ALLOWED_SUPPORT_IMPORTS if role in ("base", "trusted") else ALLOWED_IMPORTS
            if module is None or module.text not in allowed:
                problem(t, f"import {module.text if module else ''} is not allowed (only {sorted(allowed)})")
        if role in ("test", "frozen"):
            if word in FORBIDDEN_IN_TEST_FILES:
                problem(t, f"'{word}' is not allowed outside the trusted part")
            if word == "actor" and nxt is not None and nxt.kind == "ident" and _at(tokens, i + 2) is not None \
                    and _at(tokens, i + 2).text in ("{", ":", "<"):
                problem(t, "an actor is not allowed outside the trusted part")
        if word == "class":
            if nxt is not None and nxt.kind == "ident" and (nxt.text in ("func", "var", "let", "subscript") or nxt.text in MODIFIERS):
                if role != "base":
                    problem(t, f"'class {nxt.text}' is not allowed outside the base file")
                continue
            if prev is not None and prev.kind == "punct" and prev.text in (":", ","):
                continue  # `protocol P: class`
            problems += [f"{relative}:{t.line}: {m}" for m in _class_declaration_problems(tokens, i, role)]
        if word == "extension" and role in ("base", "trusted"):
            target = _at(tokens, i + 1)
            if target is not None and target.text in ("XCTestCase", BASE_CLASS):
                problem(t, f"an extension of {target.text} is not allowed")
        if word == "override" and role != "base":
            shape = [(_at(tokens, i + k).text if _at(tokens, i + k) else "") for k in range(1, 6)]
            ok = shape[0] == "func" and shape[1] in HOOKS and shape[2:4] == ["(", ")"] and \
                (shape[4] == "{" or (shape[4] == "throws" and (_at(tokens, i + 6) and _at(tokens, i + 6).text == "{")))
            if not ok or _word(prev, "static", "class"):
                problem(t, "override is allowed only for 'func setUpAfterGate()' and 'func tearDownAfterGate()'")
        if word == "func" and nxt is not None and nxt.kind in ("ident", "eident") and nxt.text.startswith("test"):
            # XCTest takes only `test*` methods without arguments that return nothing; the trusted part
            # may name a helper `testHost() throws -> TestHost`.
            returns = [(_at(tokens, i + k).text if _at(tokens, i + k) else "") for k in range(2, 7)]
            if not (role in ("base", "trusted") and returns[:2] == ["(", ")"] and
                    ("->" in "".join(returns[2:5]) or returns[2:4] == ["-", ">"] or returns[3:5] == ["-", ">"])):
                problems += [f"{relative}:{t.line}: {m}" for m in _test_method_problems(tokens, i)]

    if role == "frozen":
        expected_counts = FROZEN_DANGEROUS_COUNTS.get(relative, {})
        for name in DANGEROUS_NAMES:
            if dangerous_counts[name] != expected_counts.get(name, 0):
                problems.append(f"{relative}: {name} appears {dangerous_counts[name]} times, the frozen file has "
                                f"{expected_counts.get(name, 0)}")
        if identifier_strings != FROZEN_IDENTIFIER_COUNTS.get(relative, 0):
            problems.append(f"{relative}: {identifier_strings} identifier strings, the frozen file has "
                            f"{FROZEN_IDENTIFIER_COUNTS.get(relative, 0)}")
    elif role == "test":
        name_only = relative.rsplit("/", 1)[-1]
        for name, count in dangerous_counts.items():
            allowed = TEST_FILE_DANGEROUS_ALLOWANCES.get((name_only, name), (0, None))[0]
            if count != allowed and (count or allowed):
                problems.append(f"{relative}: {name} appears {count} times; outside the trusted part it may appear "
                                f"{allowed} times")
    return problems


def _class_declaration_problems(tokens, i, role):
    modifiers, attributes = _preceding_declaration_words(tokens, i)
    name = _at(tokens, i + 1)
    if name is None or name.kind not in ("ident", "eident"):
        return ["a class without a name"]
    k = i + 2
    inherits = []
    while k < len(tokens) and not (tokens[k].kind == "punct" and tokens[k].text == "{"):
        inherits.append(tokens[k].text)
        k += 1
    if role in ("test", "frozen"):
        if modifiers != ["final"] or attributes or inherits != [":", BASE_CLASS]:
            return [f"class {name.text}: only 'final class <Name>: {BASE_CLASS}' is allowed outside the trusted part"]
        return []
    if role == "base" and name.text == BASE_CLASS:
        return [] if inherits == [":", "XCTestCase"] and not attributes and not modifiers else \
            [f"the base class must be 'class {BASE_CLASS}: XCTestCase'"]
    return []


def _test_method_problems(tokens, i):
    name = tokens[i + 1].text
    modifiers, attributes = _preceding_declaration_words(tokens, i)
    after = [(_at(tokens, i + k).text if _at(tokens, i + k) else "") for k in range(2, 6)]
    shape_ok = after[:2] == ["(", ")"] and (after[2] == "{" or after[2:4] == ["throws", "{"])
    problems = []
    if not shape_ok or tokens[i + 1].kind != "ident":
        problems.append(f"{name}: a test method must be 'func {name}()' or 'func {name}() throws' (no async)")
    if modifiers or any(a != "MainActor" for a in attributes):
        problems.append(f"{name}: a test method takes no modifiers and only @MainActor")
    return problems


def check_test_folder(tests_dir, pbxproj_text):
    """6.1 over the whole folder: only Swift files and the declaration table, every Swift file
    under the closed rules, every Support file in the trusted table, no Info.plist switch."""
    root = pathlib.Path(tests_dir)
    problems = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            problems.append(f"{relative}: symbolic links are not allowed in the test folder")
            continue
        if path.is_dir() or path.name == ".DS_Store":
            continue
        if relative == DECLARATIONS_FILE:
            continue
        if path.suffix != ".swift":
            problems.append(f"{relative}: only .swift files and {DECLARATIONS_FILE} are allowed in the test folder")
            continue
        if relative.startswith("Support/") and relative not in TRUSTED_FILES:
            problems.append(f"{relative}: a Support file that is not in the trusted table")
        problems += check_swift_source(relative, path.read_text(encoding="utf-8"))
    problems += pbxproj_problems(pbxproj_text)
    return problems


def pbxproj_problems(pbxproj_text):
    problems = []
    if "NSPrincipalClass" in pbxproj_text:
        problems.append("project.pbxproj mentions NSPrincipalClass")
    blocks = re.findall(r"isa = XCBuildConfiguration;\s*buildSettings = \{(.*?)\n\t\t\t\};", pbxproj_text, re.S)
    ui_blocks = [b for b in blocks if f"TEST_TARGET_NAME = {UI_TEST_TARGET_NAME};" in b]
    if not ui_blocks:
        problems.append("project.pbxproj: the UI test target's build configurations were not found")
    for block in ui_blocks:
        if "GENERATE_INFOPLIST_FILE = YES;" not in block or re.search(r"\bINFOPLIST_FILE\s*=", block):
            problems.append("project.pbxproj: the UI test target must generate its Info.plist (no INFOPLIST_FILE)")
    return problems


# --- Selection (6.3 "選ぶ") and the plan ---------------------------------------------------------

def feature_of_class(name):
    for c, feature in UI_CLASSES + SEPARATE_CLASSES + SCRIPT_ONLY_CLASSES:
        if c == name:
            return feature
    if name in QUALIFICATION_CLASSES:
        return COMMON_FEATURE
    raise RunnerError(f"unknown class {name}")


def parse_features(text):
    """--feature as the plan keeps it: the names in the order of FEATURES, once each, or None for every one."""
    if not text:
        return None
    wanted = text.split(",")
    unknown = sorted(set(wanted) - set(FEATURES))
    if unknown:
        raise RunnerError(f"--feature takes {', '.join(FEATURES)}, separated by commas; not {unknown}")
    return ",".join(f for f in FEATURES if f in wanted)


def in_feature(key, feature):
    """Whether a run of `feature` (parse_features) has this test: its class is of one of them or common, or the test
    goes through one of them too."""
    if feature is None:
        return True
    own = (feature_of_class(class_of(key)), *ALSO_FEATURES.get(key, ()))
    return COMMON_FEATURE in own or bool(set(own) & set(feature.split(",")))


def deferred_reason(key, verified_targets):
    """The reason a test waits on this Mac, or None when every target it presses was checked on 26."""
    entry = MAC_DEFERRED_TESTS.get(key)
    if entry is None:
        return None
    reason, targets = entry
    if all(t in verified_targets for t in targets):
        return None
    return reason


def exclusion_reason(key, categories, where, os_major, allowed, verified_targets, qualification):
    """The ExclusionReason of a test in this environment, or None when it runs. The order is the
    order of 6.3 step 2; the first that applies is the reason."""
    qualification_tests = set().union(*QUALIFICATION_ONLY_TESTS.values())
    if qualification is not None:
        return None if key in QUALIFICATION_ONLY_TESTS[qualification] else "qualificationOnly"
    if key in qualification_tests:
        return "qualificationOnly"
    # After the qualification stages and before the OS (UG-12): a normal plan excludes all seven upgrade tests so.
    if class_of(key) in script_only_class_names():
        return "scriptOnly"
    if key in OS_ONLY_TESTS and OS_ONLY_TESTS[key] != os_major:
        return "osOnly"
    if key in ENVIRONMENT_EXCLUSIONS.get(where, {}):
        return "environmentExclusion"
    if where == "vm26":
        deferred = deferred_reason(key, verified_targets)
        if deferred:
            return deferred
    if where == "mac":
        if key in VM_ONLY_TESTS or any(c in VM_ONLY_CATEGORIES for c in categories):
            return "vmOnly"
        deferred = deferred_reason(key, verified_targets)
        if deferred:
            return deferred
        if any(c not in allowed for c in categories):
            return "category"
    return None


def select_tests(identifiers, declarations, where, os_major, allowed, feature=None, verified_targets=None,
                 qualification=None):
    """(selected identifiers, excluded [(identifier, categories, reason)]).

    In the VM every category is allowed; only the OS, the environment and the qualification
    stages exclude. On this Mac a test runs only when every category it declares is in --allow, it
    is not VM only, not of another OS, not deferred (its press targets unchecked) and not a
    qualification probe outside --qualification. Tests outside --feature are neither."""
    allowed = set(allowed)
    verified = MAC_VERIFIED_TARGETS if verified_targets is None else frozenset(verified_targets)
    unknown = allowed - set(CATEGORIES)
    if unknown:
        raise RunnerError(f"unknown categories in --allow: {sorted(unknown)}")
    if is_vm(where) and allowed:
        raise RunnerError("--allow is for this Mac only (the VM allows every category)")
    if where == "mac" and allowed & set(VM_ONLY_CATEGORIES):
        raise RunnerError(f"VM-only categories cannot be allowed on this Mac: {sorted(allowed & set(VM_ONLY_CATEGORIES))}")
    if where not in WHERE_VALUES:
        raise RunnerError(f"--where must be vm, vm26 or mac, not {where!r}")
    if qualification is not None and qualification not in QUALIFICATION_ONLY_TESTS:
        raise RunnerError(f"unknown qualification stage {qualification}")
    if qualification is not None and QUALIFICATION_WHERE[qualification] != where:
        raise RunnerError(f"the qualification stage {qualification} runs with --where {QUALIFICATION_WHERE[qualification]}")
    selected, excluded = [], []
    for identifier in identifiers:
        key = key_from_enumeration_id(identifier)
        if not in_feature(key, feature):
            continue
        categories = declarations[key]
        reason = exclusion_reason(key, categories, where, os_major, allowed if where == "mac" else set(CATEGORIES),
                                  verified, qualification)
        if reason is None:
            selected.append(identifier)
        else:
            excluded.append((identifier, categories, reason))
    return selected, excluded


def build_invocations(identifiers, selected, where, name_each_test=False):
    """The xcodebuild runs in the order of 6.3: the permission stage (one test each, a reset
    before each), the classes (the watch first of the notification tests, the notification tests one
    each), the paste privacy stage. In the VM a class is one call naming its selected methods, unless
    --name-each-test; on this Mac every test is its own call.

    `prepare` says what the runner does before the call: `ncreset` (VM: reset the sample's
    notification permission and check it), `ncui` (VM: restart the notification UI), `privacy`
    (VM: the paste privacy preview is set before the stage and removed after it). `after` says
    what follows: `stopMail` (VM)."""
    chosen = set(selected)
    by_class = {}
    for identifier in identifiers:
        by_class.setdefault(class_of(key_from_enumeration_id(identifier)), []).append(identifier)
    one_each = name_each_test or where == "mac"
    invocations = []

    def add(stage, name, cls, tests, prepare=(), after=()):
        if not tests:
            return
        invocations.append({"index": len(invocations), "stage": stage, "name": name, "class": cls,
                            "onlyTesting": list(tests), "expected": [key_from_enumeration_id(i) for i in tests],
                            "timeout": ONE_TEST_TIMEOUT_SECONDS if len(tests) == 1 else CLASS_TIMEOUT_SECONDS,
                            "prepare": list(prepare), "after": list(after)})

    for method in PERMISSION_ORDER:
        identifier = enumeration_id_from_key(f"{PERMISSION_CLASS}/{method}")
        if identifier in chosen:
            add("permission", f"{PERMISSION_CLASS}/{method}", PERMISSION_CLASS, [identifier], prepare=("ncreset",))
    stray = [i for i in by_class.get(PERMISSION_CLASS, []) if i in chosen and
             method_of(key_from_enumeration_id(i)) not in PERMISSION_ORDER]
    if stray:
        raise RunnerError(f"tests of {PERMISSION_CLASS} outside the permission order: {stray}")
    watch = enumeration_id_from_key(WATCH_TEST) if WATCH_TEST else None
    watch_first = where == "mac" and watch in chosen
    if watch_first:
        add("watch", WATCH_TEST, class_of(WATCH_TEST), [watch])
    for cls, _ in UI_CLASSES:
        tests = [i for i in by_class.get(cls, []) if i in chosen and not (watch_first and i == watch)]
        if not tests:
            continue
        if cls in NOTIFICATION_CLASSES:
            if cls == "NotificationUITests" and watch in tests:
                tests = [watch] + [t for t in tests if t != watch]
            for n, test in enumerate(tests):
                key = key_from_enumeration_id(test)
                stage = "watch" if test == watch else "ui"
                add(stage, key, cls, [test], prepare=("ncui",) if n == 0 and is_vm(where) else ())
            continue
        after = ("stopMail",) if cls == MAIL_CLASS and is_vm(where) else ()
        if one_each:
            for n, test in enumerate(tests):
                add("ui", key_from_enumeration_id(test), cls, [test],
                    after=after if n == len(tests) - 1 else ())
        else:
            add("ui", cls, cls, tests, after=after)
    add("privacy", PRIVACY_CLASS, PRIVACY_CLASS, [i for i in by_class.get(PRIVACY_CLASS, []) if i in chosen],
        prepare=("privacy",))
    for qualification_class in QUALIFICATION_CLASSES:
        for test in [i for i in by_class.get(qualification_class, []) if i in chosen]:
            add("qualification", key_from_enumeration_id(test), qualification_class, [test])
    return invocations


def only_testing_arguments(invocation):
    """`-only-testing:<name>` for each name. Never empty: without -only-testing every test runs."""
    names = invocation.get("onlyTesting") or []
    if not names:
        raise RunnerError(f"{invocation.get('name')}: refusing to build an xcodebuild call without -only-testing")
    for name in names:
        if not name.startswith(UI_TARGET + "/") or name.count("/") != 2 or not name.endswith("()"):
            raise RunnerError(f"{name}: not one test of {UI_TARGET}")
    return [f"-only-testing:{name}" for name in names]


def unit_only_testing_arguments(plan, index):
    """`-only-testing:` of a unit call. In the VM a whole target; on this Mac only `MacLibraryTests/<suite>`
    of the audited suites the plan recorded, never a whole target (Claude B-10). Never empty."""
    names = plan["unitInvocations"][index]["onlyTesting"]
    if not names:
        raise RunnerError("refusing a unit call without -only-testing")
    for name in names:
        if plan["where"] == "mac":
            target, _, suite = name.partition("/")
            if target != LIBRARY_UNIT_TARGET or not suite or suite not in plan.get("auditSuites", []):
                raise RunnerError(f"{name}: this Mac runs only the audited suites of {LIBRARY_UNIT_TARGET}")
        elif name not in UNIT_TARGETS:
            raise RunnerError(f"{name}: not a unit target")
    return [f"-only-testing:{name}" for name in names]


XCODEBUILD_ACTIONS = ("build-for-testing", "test-without-building", "test", "build", "clean", "archive",
                      "analyze", "installsrc", "install")


def _inside(root, path):
    """A strict, plain path under root: absolute, no empty, `.` or `..` part, no newline."""
    if not root or not path or not path.startswith(root.rstrip("/") + "/") or "\n" in path:
        return False
    return not any(part in ("", ".", "..") for part in path[len(root.rstrip("/")) + 1:].split("/"))


def call_problems(root, arguments, kind, expected_only_testing=()):
    """The xcodebuild arguments of one call on this Mac (iOS `require_own_paths`, Claude A-1, Codex B-2):
    exactly one action (`build-for-testing` for a build, `test-without-building` for a test), each of
    `-derivedDataPath`, `-resultBundlePath` (tests), `-workspace` (builds) and `-xctestrun` (tests)
    exactly once as two arguments with a plain path inside the run's private folder, and for a test the
    `-only-testing:` names exactly the planned ones (Codex A-2: a failed lookup never becomes a full run)."""
    problems = []
    actions = [a for a in arguments if a in XCODEBUILD_ACTIONS]
    want = "build-for-testing" if kind == "build" else "test-without-building"
    if actions != [want]:
        problems.append(f"the call must have exactly the action {want}, it has {actions}")
    needs = {"-derivedDataPath": 1, "-resultBundlePath": 0 if kind == "build" else 1,
             "-workspace": 1 if kind == "build" else 0, "-xctestrun": 0 if kind == "build" else 1}
    for option, count in needs.items():
        positions = [i for i, a in enumerate(arguments) if a == option]
        spelled = [a for a in arguments if a.lower().startswith(option.lower()) and a != option]
        if len(positions) != count or spelled:
            problems.append(f"{option} must appear exactly {count} time(s) as its own argument")
            continue
        for i in positions:
            if i + 1 >= len(arguments) or not _inside(root, arguments[i + 1]):
                problems.append(f"{option} must name a path inside the run's private folder")
    problems += _option_problems(arguments, kind)
    named = [a[len("-only-testing:"):] for a in arguments if a.startswith("-only-testing:")]
    # Any other spelling (-only-testing without the colon, -skip-testing) is refused by _option_problems.
    if kind == "build":
        if named:
            problems.append("a build names no test")
    elif not named or named != list(expected_only_testing):
        problems.append("the -only-testing names differ from the plan's for this call")
    return problems


# The options a call may carry and the values they may take (Claude v2 C-3); None = any value (paths
# are checked above).
CALL_OPTIONS = {
    "build": {"-workspace": None, "-scheme": ("MacLibraryExample", "MacLibrary"),
              "-destination": ("platform=macOS,arch=arm64",), "-derivedDataPath": None},
    "test": {"-xctestrun": None, "-destination": ("platform=macOS,arch=arm64",), "-derivedDataPath": None,
             "-resultBundlePath": None, "-parallel-testing-enabled": ("NO",), "-test-timeouts-enabled": ("YES",),
             "-default-test-execution-time-allowance": ("120",), "-maximum-test-execution-time-allowance": ("240",),
             "-collect-test-diagnostics": ("never",)},
}


def _option_problems(arguments, kind):
    problems = []
    allowed = CALL_OPTIONS[kind]
    i = 0
    while i < len(arguments):
        a = arguments[i]
        if a in XCODEBUILD_ACTIONS or a.startswith("-only-testing:"):
            i += 1
            continue
        if a not in allowed:
            problems.append(f"an argument the runner does not pass: {a.split('=', 1)[0][:40]}")
            i += 1
            continue
        if i + 1 >= len(arguments):
            problems.append(f"{a} without a value")
            break
        if allowed[a] is not None and arguments[i + 1] not in allowed[a]:
            problems.append(f"{a} with a value the runner does not pass")
        i += 2
    if kind == "test" and "-destination" not in arguments:
        problems.append("-destination is missing")
    return problems


def path_symlink_problems(root, arguments):
    """No part of a path the call names, from the private folder down, may be a symlink (iOS A-2)."""
    problems = []
    for i, a in enumerate(arguments[:-1]):
        if a in ("-derivedDataPath", "-resultBundlePath", "-workspace", "-xctestrun"):
            path = arguments[i + 1]
            if not _inside(root, path):
                continue
            current = root.rstrip("/")
            for part in path[len(current) + 1:].split("/"):
                current = current + "/" + part
                if os.path.islink(current):
                    problems.append(f"{a} passes through a symlink")
                    break
    if os.path.islink(root) or os.path.realpath(root) != root:
        problems.append("the private folder is not its own real path")
    return problems


def mac_selection_leaks(names, allowed):
    """The -only-testing names of a run on this Mac that must never run here (a second check, right
    before xcodebuild, of what select_tests excluded)."""
    problems = []
    for name in names:
        key = key_from_enumeration_id(name)
        if key in VM_ONLY_TESTS or key in MAC_DEFERRED_TESTS and deferred_reason(key, MAC_VERIFIED_TARGETS):
            problems.append(f"{key} never runs on this Mac")
    return problems


def unit_invocations(where, audit_suites, unit_keys=None):
    """VM: both unit targets whole (MacLibraryExampleTests and SharePickerPresenterTests are VM only,
    U-29). This Mac: the audited suites of MacLibraryTests only, each named. `expected` is the set of
    tests the enumeration gives for those names (Codex A-8); the results must be exactly that set."""
    keys = list(unit_keys or [])
    if is_vm(where):
        return [{"target": t, "onlyTesting": [t], "expected": [k for k in keys if k.split("/", 1)[0] == t]}
                for t in (LIBRARY_UNIT_TARGET, EXAMPLE_UNIT_TARGET)]
    if not audit_suites:
        return []
    names = [f"{LIBRARY_UNIT_TARGET}/{s}" for s in audit_suites]
    return [{"target": LIBRARY_UNIT_TARGET, "onlyTesting": names,
             "expected": [k for k in keys if any(k.startswith(n + "/") for n in names)]}]


def make_plan(where, identifiers, declarations, allowed, feature, os_major, head, mac_tree, trusted_changes,
              unit, audit_state, name_each_test=False, runner_files=None, qualification=None, tables_hash=None,
              declarations_hash=None, lsregister=None, stale=None, unit_keys=None, environment=None,
              baseline=False, prerequisites=None, ui_on_this_mac=False):
    """The plan of one run. On this Mac no UI test is ever selected (D-21 revised 2026-11-28): every UI test is
    excluded as noUIOnThisMac and --allow, --feature and --qualification are refused, so the approval, its
    ledger and the preconditions stay for the audited unit suites only. `ui_on_this_mac` keeps the old selection
    reachable for the self-tests of that code; the runner's commands never pass it."""
    if where == "mac" and not ui_on_this_mac and (allowed or feature is not None or qualification is not None):
        raise RunnerError("UI tests do not run on this Mac (D-21 revised 2026-11-28): --allow, --feature and "
                          "--qualification are refused; run them in a VM (--where vm or vm26)")
    selected, excluded = select_tests(identifiers, declarations, where, os_major, allowed, feature,
                                      qualification=qualification)
    if where == "mac" and not ui_on_this_mac:
        excluded = sorted([(i, c, "noUIOnThisMac") for i, c, _ in excluded] +
                          [(i, declarations.get(key_from_enumeration_id(i), []), "noUIOnThisMac") for i in selected])
        selected = []
    if where == "mac" and ui_on_this_mac:
        leaked = mac_selection_leaks(selected, allowed)
        if leaked:
            raise RunnerError("; ".join(leaked))
        if not selected:
            raise RunnerError("no test is selected for this Mac; nothing to approve or run")
    # A qualification stage (U-30) runs its probes only; a probe that needs banners fails by itself without them.
    if qualification is None and any("notification" in declarations[key_from_enumeration_id(i)] for i in selected) and \
            (not WATCH_TEST or enumeration_id_from_key(WATCH_TEST) not in selected):
        raise RunnerError("tests that declare notification are selected without the watch N4 (U-20)")
    invocations = build_invocations(identifiers, selected, where, name_each_test)
    named = [k for inv in invocations for k in inv["expected"]]
    if sorted(named) != sorted(key_from_enumeration_id(i) for i in selected) or duplicates(named):
        raise RunnerError("the invocations do not cover exactly the selected tests")
    suites = audit_state.get("suites", []) if audit_state else []
    units = unit_invocations(where, suites, unit_keys) if unit and qualification is None else []
    for u in units:
        if unit_keys is not None and not u["expected"]:
            raise RunnerError(f"the enumeration has no tests for {u['onlyTesting']}")
    unit_excluded = []
    if where == "mac" and unit and qualification is None and audit_state and audit_state.get("expired"):
        unit_excluded = [{"target": LIBRARY_UNIT_TARGET, "reason": "auditExpired"}]
    if where == "mac" and not ui_on_this_mac and not units:
        raise RunnerError("nothing runs on this Mac: no UI test ever does, and no audited unit suite is selected")
    return {
        "schema": 1, "where": where, "feature": feature, "qualification": qualification, "allow": sorted(allowed),
        "osMajor": os_major, "head": head, "macTree": mac_tree,
        "trustedPart": {"unchanged": not trusted_changes,
                        "changed": [{"file": f, "pinned": p, "actual": a} for f, p, a in trusted_changes]},
        "tablesHash": tables_hash or runner_tables_hash(), "declarationsHash": declarations_hash,
        "auditHash": audit_state.get("hash") if audit_state else None,
        "enumeration": identifiers, "declarations": declarations, "selected": selected,
        "excluded": [{"id": i, "categories": c, "reason": r} for i, c, r in excluded],
        "invocations": invocations, "unitInvocations": units, "unitExcluded": unit_excluded,
        "nameEachTest": name_each_test or where == "mac", "runnerFiles": dict(runner_files or {}),
        "lsregister": lsregister or [], "stale": stale or [], "auditSuites": list(suites),
        "environment": dict(environment or {}), "baseline": bool(baseline),
        "prerequisites": dict(prerequisites if prerequisites is not None else MAC_RUN_PREREQUISITES) if where == "mac" else {},
        # The sample's plans have no profile key, as before the profiles; any other profile names itself.
        **({} if CURRENT_PROFILE == "sample" else {"profile": CURRENT_PROFILE}),
    }


def runner_tables_hash():
    """One hash over the runner's selection tables (the baseline's `source` and the approval)."""
    tables = {"vmOnly": sorted(VM_ONLY_TESTS), "osOnly": OS_ONLY_TESTS,
              "scriptOnly": sorted(script_only_class_names()),
              "macDeferred": {k: [v[0], list(v[1])] for k, v in MAC_DEFERRED_TESTS.items()},
              "verified": sorted(MAC_VERIFIED_TARGETS),
              "qualification": {k: sorted(v) for k, v in QUALIFICATION_ONLY_TESTS.items()},
              "environment": ENVIRONMENT_EXCLUSIONS}
    return sha256_bytes(json.dumps(tables, sort_keys=True).encode())


# --- Approval (U-9 pillar 3, 6.3 --dry-run / --approved) --------------------------------------

def plan_digest(plan):
    """SHA-256 of the whole plan in a canonical form (iOS 0d R-19): the approval names exactly
    these invocations, names and expected results."""
    return sha256_bytes(json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode())


def runner_file_hashes(repo):
    return {relative: file_sha256(pathlib.Path(repo) / relative) for relative in RUNNER_FILES}


def make_approval(plan, created_at=None, approval_id=None):
    if plan["where"] != "mac":
        raise RunnerError("approval lists are for runs on this Mac")
    return {
        "planDigest": plan_digest(plan),
        "runnerFiles": plan.get("runnerFiles", {}),
        "schema": 1,
        "approvalId": approval_id or secrets.token_hex(16),
        "createdAt": created_at or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "feature": plan["feature"], "qualification": plan["qualification"], "allow": plan["allow"],
        "head": plan["head"], "macTree": plan["macTree"], "trustedPart": plan["trustedPart"],
        "tablesHash": plan["tablesHash"], "auditHash": plan["auditHash"],
        "tests": [{"id": i, "categories": plan["declarations"][key_from_enumeration_id(i)]} for i in plan["selected"]],
        "unitTests": [n for u in plan["unitInvocations"] for n in u["onlyTesting"]],
        "excluded": plan["excluded"], "unitExcluded": plan["unitExcluded"],
        "lsregister": plan["lsregister"], "stale": plan["stale"], "environment": plan["environment"],
        "baseline": plan["baseline"], "prerequisites": plan["prerequisites"],
    }


_CREATED_AT = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\+00:00|Z)$")


def approval_problems(approval, plan, now=None):
    """The approved list must be exactly the list the runner would write now: the same keys, and
    the same value for each, apart from the ID and the time (iOS 0d R-8). It is good for
    APPROVAL_HOURS after it was written (Claude B-9), and only once every precondition of a run on
    this Mac is recorded as checked (MAC_RUN_PREREQUISITES; Claude B-14, Codex B-5)."""
    if not isinstance(approval, dict) or approval.get("schema") != 1:
        return ["the approval file is not a schema 1 approval list"]
    if plan.get("where") != "mac":
        return ["approvals are for runs on this Mac"]
    problems = []
    if not APPROVAL_ID.match(str(approval.get("approvalId", ""))):
        problems.append("the approval ID is missing or malformed")
    if not _CREATED_AT.match(str(approval.get("createdAt", ""))):
        problems.append("the approval time is missing or malformed")
    expected = make_approval(plan, created_at=approval.get("createdAt"), approval_id=approval.get("approvalId"))
    unknown = sorted(set(approval) - set(expected))
    missing = sorted(set(expected) - set(approval))
    if unknown or missing:
        problems.append(f"the approval's keys differ: unknown {unknown}, missing {missing}")
    for field in sorted(set(expected) & set(approval)):
        if field in ("approvalId", "createdAt"):
            continue
        if approval[field] != expected[field]:
            if field == "tests":
                approved = [t.get("id") if isinstance(t, dict) else t for t in approval[field]]
                selected = [t["id"] for t in expected[field]]
                problems.append(f"the approved tests differ from the selection: approved only "
                                f"{[t for t in approved if t not in selected][:5]}, selected only "
                                f"{[t for t in selected if t not in approved][:5]}"
                                + (", order or categories differ" if sorted(map(str, approved)) == sorted(map(str, selected)) else ""))
            else:
                problems.append(f"{field} differs from the approved list")
    if not plan["trustedPart"]["unchanged"]:
        problems.append("the trusted part changed; this Mac cannot run until its hashes are pinned after a review")
    if _CREATED_AT.match(str(approval.get("createdAt", ""))):
        created = datetime.datetime.fromisoformat(str(approval["createdAt"]).replace("Z", "+00:00"))
        current = now or datetime.datetime.now(datetime.timezone.utc)
        if current - created > datetime.timedelta(hours=APPROVAL_HOURS) or created - current > datetime.timedelta(minutes=5):
            problems.append(f"the approval is older than {APPROVAL_HOURS} hours (or from the future); plan and ask again")
    unchecked = sorted(k for k, v in plan.get("prerequisites", {}).items() if not v)
    if unchecked:
        problems.append(f"preconditions of a run on this Mac are not checked yet: {unchecked}")
    return problems


def ledger_ids(text):
    """The IDs of a ledger. Every line must be `<ID><TAB><time><TAB>mac`; a broken line refuses the
    run (fail closed. iOS 0d R-7)."""
    if text and not text.endswith("\n"):
        raise RunnerError("the approval ledger's last line is incomplete; check it by hand before a run on this Mac")
    ids = []
    for number, line in enumerate(text.splitlines(), 1):
        if not LEDGER_LINE.match(line):
            raise RunnerError(f"the approval ledger has a malformed line {number}; check it by hand")
        ids.append(line.split("\t", 1)[0])
    return ids


def consume_approval(path, approval_id, now=None):
    """Records the ID as used before anything runs on this Mac; an ID already there is refused (an
    approval runs once, and a run that stopped needs a new approval). Under a lock of its own, the
    whole ledger is checked, then written to a temporary file, synced, renamed, and the folder synced."""
    if not APPROVAL_ID.match(approval_id):
        raise RunnerError("malformed approval ID")
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.parent / (path.name + ".lock"), "a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise RunnerError("the approval ledger is not a regular file")
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if approval_id in ledger_ids(text):
            raise RunnerError(f"the approval {approval_id} was already used; run --dry-run and ask again")
        stamp = now or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        line = f"{approval_id}\t{stamp}\tmac\n"
        if not LEDGER_LINE.match(line[:-1]):
            raise RunnerError("the new ledger line is malformed")
        fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                out.write(text + line)
                out.flush()
                os.fsync(out.fileno())
            os.replace(temporary, path)
        except BaseException:
            if os.path.exists(temporary):
                os.unlink(temporary)
            raise
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)


def uncommitted_mac_changes(porcelain):
    """Paths under mac/ that differ from the commit (`git status --porcelain=v1 -uall -- mac`), apart
    from the runner's own output."""
    paths = []
    for line in porcelain.splitlines():
        if not line.strip():
            continue
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        path = path.strip('"')
        if not path.startswith(MAC_OUTPUT_PREFIX):
            paths.append(path)
    return paths


# --- The built test bundle's inventory (U-9 pillar 2 (5)) ----------------------------------------

def selrefs_address(load_commands_text):
    """Start of (__DATA*, __objc_selrefs) from `otool -l`."""
    m = re.search(r"sectname __objc_selrefs\s+segname __DATA\w*\s+addr (0x[0-9a-f]+)", load_commands_text)
    if not m:
        raise RunnerError("otool -l has no __objc_selrefs section")
    return int(m.group(1), 16)


def _swift_class_name(objc_name):
    """`_TtC24MacLibraryExampleUITests13DialogUITests` -> `DialogUITests`; plain names stay."""
    m = re.fullmatch(r"_TtC(\d+)(\w+)", objc_name)
    if not m:
        return objc_name
    rest = m.group(2)[int(m.group(1)):]
    m2 = re.fullmatch(r"(\d+)(\w+)", rest)
    if not m2 or len(m2.group(2)) != int(m2.group(1)):
        return objc_name
    return m2.group(2)


def parse_otool_classes(objc_text, load_commands_text):
    """{class address: {"name", "superclass" (address or external name), "selectors"}} from
    `otool -ov`, with relative method list names resolved through __objc_selrefs (iOS 0d 2.5)."""
    lines = objc_text.splitlines()
    selref_base = selrefs_address(load_commands_text)
    selrefs = {}
    in_selrefs = False
    index = 0
    for line in lines:
        if line.startswith("Contents of "):
            in_selrefs = "__objc_selrefs" in line
            index = 0
            continue
        if in_selrefs:
            m = re.match(r"\s+0x[0-9a-f]+ (\S+)$", line)
            if m:
                selrefs[selref_base + 8 * index] = m.group(1)
                index += 1
    classes = {}
    current = None
    section = None
    in_metaclass = False
    in_methods = False
    for line in lines:
        if line.startswith("Contents of "):
            section = line
            current = None
            continue
        if "__objc_classlist" not in (section or ""):
            continue
        m = re.match(r"^[0-9a-f]{16} (0x[0-9a-f]+) (\S+)$", line)
        if m:
            current = {"address": int(m.group(1), 16), "symbol": m.group(2), "name": None,
                       "superclass": None, "selectors": []}
            classes[current["address"]] = current
            in_metaclass = False
            in_methods = False
            continue
        if current is None:
            continue
        if line.startswith("Meta Class"):
            in_metaclass = True
            continue
        if in_metaclass:
            continue
        m = re.match(r"^    superclass (0x[0-9a-f]+)(?: (\S+))?$", line)
        if m:
            address = int(m.group(1), 16)
            current["superclass"] = address if address else (m.group(2) or "")
            continue
        m = re.match(r"^        name\s+0x[0-9a-f]+ (\S+)$", line)
        if m and current["name"] is None:
            current["name"] = _swift_class_name(m.group(1))
            continue
        m = re.match(r"^        (\w+)\s", line)
        if m:
            in_methods = m.group(1) == "baseMethods"
            continue
        if not in_methods:
            continue
        m = re.match(r"^            name\s+0x[0-9a-f]+ \((0x[0-9a-f]+)\)(?: (\S+))?$", line)
        if m:
            slot = int(m.group(1), 16)
            if slot not in selrefs:
                raise RunnerError(f"a method name points outside __objc_selrefs: {m.group(1)}")
            if m.group(2) and m.group(2) != selrefs[slot]:
                raise RunnerError(f"otool's selector {m.group(2)} differs from __objc_selrefs {selrefs[slot]}")
            current["selectors"].append(selrefs[slot])
            continue
        m = re.match(r"^            name\s+0x[0-9a-f]+ (\S+)$", line)
        if m:
            current["selectors"].append(m.group(1))
    return classes


def normalize_test_selector(selector):
    """`test<Name>` and `test<Name>AndReturnError:` -> `test<Name>`; anything else is not a test."""
    if not selector.startswith("test"):
        return None
    if selector.endswith("AndReturnError:"):
        selector = selector[: -len("AndReturnError:")]
    if ":" in selector or not re.fullmatch(r"test[A-Za-z0-9_]*", selector):
        return None
    return selector


def binary_test_keys(classes):
    """`<Class>/<method>` for every XCTestCase subclass of the binary, inherited tests included."""
    def chain(entry):
        seen = []
        while entry is not None:
            if entry["address"] in seen:
                raise RunnerError("a class cycle in the binary")
            seen.append(entry["address"])
            parent = entry["superclass"]
            if isinstance(parent, int):
                entry = classes.get(parent)
                if entry is None:
                    return None, seen
            else:
                return parent, seen
        return None, seen

    keys = []
    for entry in classes.values():
        root, ancestry = chain(entry)
        if root != "_OBJC_CLASS_$_XCTestCase":
            continue
        methods = []
        for address in ancestry:
            for selector in classes[address]["selectors"]:
                normalized = normalize_test_selector(selector)
                if normalized and normalized not in methods:
                    methods.append(normalized)
        keys += [f"{entry['name']}/{m}" for m in methods]
    return keys


def binary_inventory_problems(binary_keys, identifiers):
    problems = []
    if duplicates(binary_keys):
        problems.append(f"the binary repeats tests: {duplicates(binary_keys)}")
    enumerated = {key_from_enumeration_id(i) for i in identifiers}
    only_binary = sorted(set(binary_keys) - enumerated)
    only_enumeration = sorted(enumerated - set(binary_keys))
    if only_binary or only_enumeration:
        problems.append(f"the built tests differ from the VM's enumeration: only in the binary {only_binary}, "
                        f"only in the enumeration {only_enumeration}")
    return problems


# --- VM qualification (6.3 VM step 0) -------------------------------------------------------

def tart_run_problems(ps_lines, vm):
    """The one `tart run <vm>` process of this Mac must have --no-clipboard and neither --dir nor
    --net-bridged. `ps -axo args=` lines; only the tart executable's own process counts."""
    runs = []
    for line in ps_lines.splitlines():
        args = line.split()
        if len(args) < 3:
            continue
        exe = args[0]
        if not (exe.endswith("/tart") or exe == "tart" or exe.endswith("/tart.app/Contents/MacOS/tart")):
            continue
        if args[1] == "run" and args[2] == vm:
            runs.append(args)
    if len(runs) != 1:
        return [f"expected exactly one `tart run {vm}` process, found {len(runs)}"]
    args = runs[0]
    problems = []
    if "--no-clipboard" not in args:
        problems.append("tart run lacks --no-clipboard (the VM would share this Mac's clipboard)")
    for flag in ("--dir", "--net-bridged"):
        if any(a == flag or a.startswith(flag + "=") for a in args):
            problems.append(f"tart run has {flag} (a shared folder or a bridged network)")
    return problems


def vm_qualification(facts, where="vm"):
    """[(item, passed)] of 6.3 step 0 from the facts the shell read; a fact that is missing or
    cannot be read fails its item. The raw values never leave the run (3.4)."""
    profile = VM_PROFILES[where]

    def get(name):
        return facts.get(name)

    accounts = get("accounts")
    accounts_ok = isinstance(accounts, list) and bool(accounts)
    if accounts_ok:
        for entry in accounts:
            kind = entry.get("type") if isinstance(entry, dict) else None
            if kind not in VM_ALLOWED_ACCOUNT_TYPES:
                accounts_ok = False
            elif entry.get("authenticated") not in (0, 1, "0", "1"):
                accounts_ok = False
            elif str(entry.get("authenticated")) == "1" and not VM_ALLOWED_ACCOUNT_TYPES[kind]:
                accounts_ok = False
    items = [
        ("tartRunArgs", get("tartProblems") == []),
        ("hvVmmPresent", get("hvVmmPresent") == "1"),
        ("hwModelVirtualMac", isinstance(get("hwModel"), str) and get("hwModel").startswith("VirtualMac")),
        ("osVersion", profile["os"] is not None and (get("osVersion"), get("osBuild")) == profile["os"]),
        ("noAppleAccount", get("mobileMeAccounts") == "absent"),
        ("accountsOnlySystem", accounts_ok),
        ("noSharedFolder", get("virtiofsMounts") == "0"),
        ("tartIsThePeer", isinstance(get("macAddress"), str) and
         re.fullmatch(r"[0-9a-f]{2}(:[0-9a-f]{2}){5}", get("macAddress").lower()) is not None and
         str(get("tartMacAddress") or "").lower() == get("macAddress").lower()),
        ("xcode", profile["xcode"] is not None and (get("xcodeVersion"), get("xcodeBuild")) == profile["xcode"]),
        ("identity", isinstance(get("platformUUID"), str) and
         re.fullmatch(r"[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}", get("platformUUID")) is not None
         and isinstance(get("vmBoottime"), str) and re.fullmatch(r"[1-9][0-9]{8,11}", get("vmBoottime")) is not None
         and isinstance(get("bootSession"), str) and
         re.fullmatch(r"[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}", get("bootSession")) is not None),
        # The VM of this --where by its IOPlatformUUID (D-21 revised 2026-11-28: two VMs are never mixed up).
        ("pinnedUUID", profile["uuidSha256"] is not None and isinstance(get("platformUUID"), str) and
         sha256_bytes(get("platformUUID").encode()) == profile["uuidSha256"]),
    ]
    return items


def vm_language_problem(facts, qualification=None):
    """The language is the measuring environment, not the qualification: en-US for normal runs and
    baselines, ja only for the vm-ja stage (6.3 step 0)."""
    language = facts.get("language")
    wanted = "ja" if qualification == "vm-ja" else VM_LANGUAGE
    if language != wanted:
        return f"the VM's language is not {wanted}"
    return None


# --- Output boundary (3.4) --------------------------------------------------------------------

RESULT_KINDS = ("passed", "failed", "skipped")
RECORD_KINDS = ("passed", "failed", "skipped", "excluded", "watchStopped", "notificationStopped", "runStopped")
# The names of the runner's own problems (NTK-RUNNER:<name>); each is written by some path of the runner.
RUNNER_PROBLEMS = ("timeout", "noResult", "destination", "zeroTests", "summary", "unreadableName", "otherBundle",
                   "unknownShape", "readable", "namedSet", "exitCode", "buttonCoverage", "fixture", "privacyRestore",
                   "permissionReset", "missingResult", "upgradeFireAt", "upgradeInstall", "upgradeTables")
# The preconditions the tests name (`NTK-PRECONDITION:<name>`; 3.4). A closed list like StepCode: a name
# outside it is dropped from what leaves the run (Claude C-8).
PRECONDITION_NAMES = ("notAuthorized", "notNotDetermined", "coldStartTiming", "pastePrivacyPreview", "upgradeTiming")
_PUBLIC_TEST = re.compile(r"^(MacLibraryExampleUITests/[A-Za-z_][A-Za-z0-9_]*/test[A-Za-z0-9_]*"
                          r"|(MacLibraryTests|MacLibraryExampleTests)(/[A-Za-z_][A-Za-z0-9_]*){1,3}"
                          r"|(MacLibraryExampleUITests|MacLibraryTests|MacLibraryExampleTests)(/[A-Za-z0-9_/]+)?#[A-Za-z]+)$")
_PUBLIC_CODE = re.compile(r"^(NTK-STEP:[A-Za-z0-9_-]+|NTK-GATED:[a-z]+|NTK-PRECONDITION:[A-Za-z]+"
                          r"|NTK-INTERRUPTED|NTK-STOP:[A-Za-z]+|NTK-STALE:[a-z]+|NTK-RUNNER:[A-Za-z]+|NTK-RAW:[A-Za-z ]+)$")


def public_codes(message, step_vocabulary_values):
    """The codes of 3.4 found in a failure or skip message, in order and once each; everything else
    in the message is dropped. `NTK-STEP:` passes only with a value of `enum StepCode`."""
    codes = []
    if not message:
        return codes
    for m in re.finditer(r"NTK-STEP:([A-Za-z0-9_-]+)", message):
        if m.group(1) in step_vocabulary_values:
            codes.append(f"NTK-STEP:{m.group(1)}")
    for m in re.finditer(r"NTK-GATED:([a-z]+)", message):
        if m.group(1) in CATEGORIES:
            codes.append(f"NTK-GATED:{m.group(1)}")
    for m in re.finditer(r"NTK-PRECONDITION:([A-Za-z][A-Za-z0-9]{0,40})(?![A-Za-z0-9])", message):
        if m.group(1) in PRECONDITION_NAMES:
            codes.append(f"NTK-PRECONDITION:{m.group(1)}")
    if "NTK-INTERRUPTED" in message:
        codes.append("NTK-INTERRUPTED")
    out = []
    for code in codes:
        if code not in out:
            out.append(code)
    return out


def public_record(record):
    """The record exactly as it may leave the run (3.4), or RunnerError. Only these keys, and each
    value of its allowed form: the test key, the kind, the codes, the seconds, the reason."""
    allowed_keys = {"test", "result", "kind", "codes", "seconds", "reason", "invocation", "runs"}
    if not isinstance(record, dict) or not set(record) <= allowed_keys or "test" not in record or "result" not in record:
        raise RunnerError("a record with keys outside 3.4")
    if not isinstance(record["test"], str) or not _PUBLIC_TEST.match(record["test"]):
        raise RunnerError("a record whose test is not a test key")
    if record["result"] not in RESULT_KINDS:
        raise RunnerError("a record with an unknown result")
    if record.get("kind", record["result"]) not in RECORD_KINDS:
        raise RunnerError("a record with an unknown kind")
    codes = record.get("codes", [])
    if not isinstance(codes, list) or not all(isinstance(c, str) and _PUBLIC_CODE.match(c) for c in codes):
        raise RunnerError("a record with a code outside 3.4")
    for code in codes:
        name = code.split(":", 1)[1] if ":" in code else ""
        if (code.startswith("NTK-PRECONDITION:") and name not in PRECONDITION_NAMES) or \
                (code.startswith("NTK-RUNNER:") and name not in RUNNER_PROBLEMS):
            raise RunnerError("a record with a code outside 3.4")
    if "seconds" in record and not (isinstance(record["seconds"], (int, float)) and record["seconds"] >= 0):
        raise RunnerError("a record with seconds that are not a number")
    if "runs" in record and not (isinstance(record["runs"], int) and record["runs"] >= 1):
        raise RunnerError("a record with runs that are not a count")
    if "reason" in record and record["reason"] not in EXCLUSION_REASONS:
        raise RunnerError("a record with a reason outside ExclusionReason")
    if "invocation" in record and not (isinstance(record["invocation"], str) and
                                       re.fullmatch(r"[A-Za-z0-9_/]+", record["invocation"])):
        raise RunnerError("a record with an invocation name outside 3.4")
    return dict(record)


# --- Results (6.3 "結果の読み方") -----------------------------------------------------------------

KNOWN_CASE_CHILDREN = {"Failure Message"}


def parse_xcresult_tests(text):
    """[{"node", "bundle", "result", "skipReason", "message", "unknownShape", "seconds"}] for every
    Test Case of `xcresulttool get test-results tests`, in order, and the device ids."""
    data = json.loads(text)
    cases = []

    def walk(node, bundle):
        if node.get("nodeType") in ("Unit test bundle", "UI test bundle"):
            bundle = node.get("name")
        if node.get("nodeType") == "Test Case":
            children = node.get("children", [])
            messages = [c.get("name", "") for c in children if c.get("nodeType") == "Failure Message"]
            skip = next((m[len("Test skipped - "):] for m in messages if m.startswith("Test skipped - ")), None)
            shapes = sorted({str(c.get("nodeType")) for c in children} - KNOWN_CASE_CHILDREN)
            arguments = sum(1 for c in children if c.get("nodeType") == "Arguments")
            seconds = node.get("durationInSeconds")
            cases.append({"node": node.get("nodeIdentifier", ""), "bundle": bundle, "result": node.get("result", ""),
                          "skipReason": skip if skip is not None else ("" if node.get("result") == "Skipped" else None),
                          "message": "\n".join(messages), "unknownShape": shapes, "arguments": arguments,
                          "seconds": round(float(seconds), 1) if isinstance(seconds, (int, float)) else None})
            return
        for child in node.get("children", []):
            walk(child, bundle)

    for node in data.get("testNodes", []):
        walk(node, None)
    return cases, [d.get("deviceId") for d in data.get("devices", [])]


def destination_ok(tests_text, summary_text=None):
    """Exactly one device, and it is a Mac of arm64 (this Mac or the VM; Claude v2 C-4); a missing platform or
    architecture is not a Mac (Codex v3 B-2). With the summary, its devices name the same device."""
    devices = json.loads(tests_text).get("devices", [])
    if len(devices) != 1 or not isinstance(devices[0], dict):
        return False
    device = devices[0]
    if device.get("platform") != "macOS" or device.get("architecture") != "arm64" or not device.get("deviceId"):
        return False
    if summary_text is not None:
        try:
            configured = [c.get("device", {}).get("deviceId") for c in json.loads(summary_text).get("devicesAndConfigurations", [])]
        except (ValueError, AttributeError):
            return False
        if configured and configured != [device["deviceId"]]:
            return False
    return True


def summary_problems(summary_text, cases):
    summary = json.loads(summary_text)
    counted = {"Passed": "passedTests", "Failed": "failedTests", "Skipped": "skippedTests",
               "Expected Failure": "expectedFailures"}
    problems = []
    if summary.get("totalTestCount") != len(cases):
        problems.append(f"the summary counts {summary.get('totalTestCount')} tests, the test list {len(cases)}")
    for result, field in counted.items():
        n = sum(1 for c in cases if c["result"] == result)
        if summary.get(field, 0) != n:
            problems.append(f"the summary's {field} is {summary.get(field)}, the test list has {n}")
    return problems


def classify(key, result, skip_reason):
    """passed|failed|skipped. Expected Failure, gated, precondition and unlisted skips fail."""
    if result == "Passed":
        return "passed"
    if result == "Skipped":
        reason = skip_reason or ""
        if "NTK-GATED:" in reason or "NTK-PRECONDITION:" in reason:
            return "failed"
        for allowed_key, prefix in INTENDED_SKIPS:
            if key == allowed_key and reason.startswith(prefix):
                return "skipped"
        return "failed"
    return "failed"


def ran_exactly_problems(result_keys, expected_keys):
    """The results must be exactly the named tests: no duplicate, none missing, none extra."""
    problems = []
    if duplicates(result_keys):
        problems.append(f"the results repeat tests: {duplicates(result_keys)}")
    missing = sorted(set(expected_keys) - set(result_keys))
    extra = sorted(set(result_keys) - set(expected_keys))
    if missing:
        problems.append(f"named but not in the results: {missing}")
    if extra:
        problems.append(f"in the results but not named: {extra}")
    if duplicates(expected_keys):
        problems.append(f"the names repeat tests: {duplicates(expected_keys)}")
    return problems


def record_invocation(invocation, tests_text, summary_text, exit_code, timed_out, vocabulary, target=None):
    """The public records (3.4) of one UI xcodebuild run, and whether the run must stop now: no
    result bundle, a time-out, a test case whose name cannot be read or that has a shape the runner
    does not know (iOS 0d R-20), a summary that does not agree, or results that are not exactly the
    named tests. Failure messages stay out; only their codes come through."""
    target = UI_TARGET if target is None else target
    name = invocation["name"]
    records = []
    stop = False

    def pseudo(problem, stops=True):
        nonlocal stop
        records.append({"test": f"{target}/{name}#{problem}", "result": "failed", "kind": "failed",
                        "codes": [f"NTK-RUNNER:{problem}"]})
        stop = stop or stops

    if timed_out:
        pseudo("timeout")
    if tests_text is None:
        pseudo("noResult")
        return [public_record(r) for r in records], True
    cases, devices = parse_xcresult_tests(tests_text)
    if not destination_ok(tests_text, summary_text):
        pseudo("destination")  # one run is one Mac (this one or the VM); more, none, or not a Mac is not this run
    if not cases:
        pseudo("zeroTests")
    if summary_text is None or summary_problems(summary_text, cases):
        pseudo("summary")
    pairs = []
    for case in cases:
        try:
            key = key_from_node_id(case["node"])
        except RunnerError:
            pseudo("unreadableName")
            continue
        if case["bundle"] != target:
            pseudo("otherBundle")
            continue
        if case["unknownShape"]:
            pseudo("unknownShape")
            continue
        pairs.append((case, key))
    if len(pairs) != len(cases):
        pseudo("readable")
    if ran_exactly_problems([key for _, key in pairs], invocation["expected"]):
        pseudo("namedSet")
    if exit_code != 0 and cases and all(c["result"] in ("Passed", "Skipped") for c in cases):
        pseudo("exitCode", stops=False)
    for case, key in pairs:
        outcome = classify(key, case["result"], case["skipReason"])
        codes = public_codes(case["message"], vocabulary)
        if case["result"] == "Expected Failure":
            codes.append("NTK-RAW:Expected Failure")
        record = {"test": f"{target}/{key}", "result": outcome, "kind": outcome, "codes": codes}
        if case["seconds"] is not None:
            record["seconds"] = case["seconds"]
        records.append(record)
    return [public_record(r) for r in records], stop


UNIT_CASE_CHILDREN = KNOWN_CASE_CHILDREN | {"Arguments"}


def unit_key(target, identifier, enumerated=False):
    """`<suite>[/<nested>]/<test>(<labels>)` (xcresult) or, with `enumerated`, `<target>/<suite>/.../<test>(<labels>)`
    (the enumeration) -> `<target>/<suite>[/<nested>]/<test>`; the same form for both, so they can be compared.
    (A suite may carry its target's name, as `MacLibraryTests/MacLibraryTests/example()`.)"""
    node = identifier[len(target) + 1:] if enumerated else identifier
    node = re.sub(r"\(.*\)$", "", node)
    return f"{target}/" + re.sub(r"[^A-Za-z0-9_/]", "_", node)


def parse_unit_enumeration(text, targets):
    """The unit test keys of an enumeration (`-enumerate-tests ... json`), for the given targets."""
    data = json.loads(text)
    if data.get("errors"):
        raise RunnerError("the enumeration reported errors")
    values = data.get("values")
    if not isinstance(values, list) or len(values) != 1:
        raise RunnerError("the enumeration must have exactly one value")
    if values[0].get("disabledTests"):
        raise RunnerError("the enumeration lists disabled tests")
    keys = []
    for test in values[0].get("enabledTests", []):
        identifier = test.get("identifier", "")
        target = identifier.split("/", 1)[0]
        if target in targets and identifier.count("/") >= 2:
            keys.append(unit_key(target, identifier, enumerated=True))
    return keys


def _argument_problems(case_node):
    """The `Arguments` children of a parameterized test: each has a result that agrees with its case,
    and no child of its own but messages (Codex v2 B-1)."""
    problems = []
    result = case_node.get("result")
    for child in case_node.get("children", []):
        if child.get("nodeType") != "Arguments":
            continue
        if child.get("result") not in ("Passed", "Failed", "Skipped", "Expected Failure"):
            problems.append("unknownShape")
        elif result == "Passed" and child.get("result") != "Passed":
            problems.append("summary")
        if {str(c.get("nodeType")) for c in child.get("children", [])} - KNOWN_CASE_CHILDREN:
            problems.append("unknownShape")
    return problems


def _unit_case_nodes(tests_text):
    data = json.loads(tests_text)
    nodes = []

    def walk(node):
        if node.get("nodeType") == "Test Case":
            nodes.append(node)
            return
        for child in node.get("children", []):
            walk(child)
    for node in data.get("testNodes", []):
        walk(node)
    return nodes


def unit_records(target, tests_text, exit_code, vocabulary, expected=None, summary_text=None):
    """Unit test results as `<target>/<suite>[/<nested suite>]/<test>` (Swift Testing and XCTest alike).
    A parameterized Swift Testing test is one record with `runs`, its expanded count (its `Arguments`
    children, whose values stay out; 6.3 "件数は展開の後の数"). Skips fail like UI skips; the messages
    stay out. With `expected` (the planned keys from the enumeration), the results must be exactly
    that set, each once (Codex A-8); a child that is neither a message nor arguments stops (R-20)."""
    if tests_text is None:
        return [public_record({"test": f"{target}#noResult", "result": "failed", "codes": ["NTK-RUNNER:noResult"]})]
    cases, _ = parse_xcresult_tests(tests_text)
    records, problems = [], []
    if not destination_ok(tests_text, summary_text):
        problems.append("destination")
    if summary_text is not None and summary_problems(summary_text, cases):
        problems.append("summary")
    for node in _unit_case_nodes(tests_text):
        problems += _argument_problems(node)
    for case in cases:
        if case["bundle"] != target:
            problems.append("otherBundle")  # any bundle but the named target (Codex v2 B-1)
            continue
        if set(case["unknownShape"]) - UNIT_CASE_CHILDREN:
            problems.append("unknownShape")
            continue
        key = unit_key(target, case["node"])
        outcome = classify(key, case["result"], case["skipReason"])
        record = {"test": key, "result": outcome, "kind": outcome,
                  "codes": public_codes(case["message"], vocabulary), "runs": max(1, case["arguments"])}
        if case["seconds"] is not None:
            record["seconds"] = case["seconds"]
        records.append(record)
    keys = [r["test"] for r in records]
    if duplicates(keys):
        problems.append("readable")  # two tests fall on one key once their labels are dropped (Claude B-16)
    if expected is not None and (sorted(set(keys)) != sorted(set(expected)) or duplicates(list(expected))):
        problems.append("namedSet")
    if not records:
        problems.append("zeroTests")
    if exit_code != 0 and all(r["result"] == "passed" for r in records):
        problems.append("exitCode")
    for problem in sorted(set(problems)):
        records.append({"test": f"{target}#{problem}", "result": "failed", "codes": [f"NTK-RUNNER:{problem}"]})
    return [public_record(r) for r in records]


STOP_CODES = {"watchStopped": "NTK-STOP:watch", "notificationStopped": "NTK-STOP:notificationUI",
              "runStopped": "NTK-STOP:noResult"}


def not_run_records(invocations, kind):
    """The tests of invocations that were not run because the watch or a notification test failed
    (U-20, 5.0), or because a call returned no result (Codex A-7, Claude A-4): failures, never passes."""
    code = STOP_CODES[kind]
    return [public_record({"test": f"{UI_TARGET}/{k}", "result": "failed", "kind": kind, "codes": [code]})
            for inv in invocations for k in inv["expected"]]


# --- Button coverage (5.7, full VM runs) -----------------------------------------------------

def expected_buttons(sample_sources):
    """`<screen>.button.<name>` for every `enum ButtonName` case of the Dialog, Notification and
    Share identifier enums (`{"dialog": text, ...}`)."""
    buttons = []
    for screen, text in sample_sources.items():
        m = re.search(r"enum ButtonName: String, CaseIterable \{(.*?)\n    \}", text, re.S)
        if not m:
            raise RunnerError(f"no ButtonName enum for {screen}")
        buttons += [f"{screen}.button.{name}" for name in re.findall(r'case \w+ = "(\w+)"', m.group(1))]
    return buttons


def coverage_problems(manifest_entries, attachment_dir, keys_using_sample, buttons):
    """Each test that launches the sample leaves exactly one `ntk-button-coverage-v1.json` (a JSON
    array of unique strings); together they press every button of Dialog, Notification and Share."""
    found = {}
    for entry in manifest_entries:
        try:
            key = key_from_node_id(entry.get("testIdentifier", ""))
        except RunnerError:
            continue
        for attachment in entry.get("attachments", []):
            if COVERAGE_ATTACHMENT.match(attachment.get("suggestedHumanReadableName", "")):
                found.setdefault(key, []).append(attachment["exportedFileName"])
    problems, pressed = [], set()
    for key in keys_using_sample:
        files = found.get(key, [])
        if len(files) != 1:
            problems.append(f"{key}: {len(files)} button coverage attachments, expected exactly 1")
            continue
        try:
            values = json.loads((pathlib.Path(attachment_dir) / files[0]).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            problems.append(f"{key}: the button coverage attachment is not JSON")
            continue
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            problems.append(f"{key}: the button coverage attachment is not an array of strings")
            continue
        if duplicates(values):
            problems.append(f"{key}: the button coverage attachment repeats values")
        pressed |= set(values)
    not_pressed = sorted(set(buttons) - pressed)
    if not_pressed:
        problems.append(f"buttons no test pressed: {not_pressed}")
    return problems


# --- Fixture (U-11) -------------------------------------------------------------------------

FIXTURE_NAME = re.compile(r"^/private/tmp/ntk-uitest-[A-Za-z0-9-]+$")
FIXTURE_ITEMS = ("a.txt", "b.txt", "note.md", "pic.png", "dirA", "dirB", "default.txt")


FIXTURE_CONTENT = {"a.txt": b"a\n", "b.txt": b"b\n", "note.md": b"# note\n", "default.txt": b"default\n",
                   "pic.png": __import__("base64").b64decode(
                       "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")}


def _fixture_root_problem(root):
    """The fixture root must be a real folder of this user, not a symlink (U-11; Codex A-10)."""
    try:
        info = os.lstat(root)
    except OSError:
        return "the fixture is missing"
    import stat
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        return "the fixture root is not a folder of this user"
    return None


def fixture_create(root):
    """Makes the fixture anew: the root and its two folders with mkdir (never reusing one that exists),
    the files with O_CREAT | O_EXCL | O_NOFOLLOW, so nothing is written through a symlink (U-11)."""
    root = str(root)
    if not FIXTURE_NAME.match(root):
        raise RunnerError("the fixture is not the shared temporary folder ntk-uitest-<id>")
    try:
        os.mkdir(root, 0o700)
    except FileExistsError:
        raise RunnerError("the fixture folder already exists; not reusing it")
    problem = _fixture_root_problem(root)
    if problem:
        raise RunnerError(problem)
    for folder in ("dirA", "dirB"):
        os.mkdir(os.path.join(root, folder), 0o700)
    for name, content in FIXTURE_CONTENT.items():
        fd = os.open(os.path.join(root, name), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as out:
            out.write(content)


def fixture_manifest(root):
    """{relative: "dir" | sha256} of the fixture, without following symlinks; `.DS_Store` aside (the
    open panel writes one, 0c 1.7 (3)); a symlink is recorded as such and fails the comparison."""
    root = str(root)
    if not FIXTURE_NAME.match(root):
        raise RunnerError("the fixture is not the shared temporary folder ntk-uitest-<id>")
    problem = _fixture_root_problem(root)
    if problem:
        raise RunnerError(problem)
    manifest = {}
    for directory, folders, files in os.walk(root, followlinks=False):
        for name in sorted(folders + files):
            path = os.path.join(directory, name)
            relative = os.path.relpath(path, root)
            if name == ".DS_Store":
                continue
            if os.path.islink(path):
                manifest[relative] = "symlink"
            elif os.path.isdir(path):
                manifest[relative] = "dir"
            else:
                with open(path, "rb") as f:
                    manifest[relative] = sha256_bytes(f.read())
    return manifest


def fixture_problems(before, after):
    problems = []
    for name in sorted(set(before) | set(after)):
        if before.get(name) != after.get(name):
            problems.append(f"fixture item {name}: {before.get(name, 'absent')} -> {after.get(name, 'absent')}")
    if "symlink" in before.values() or "symlink" in after.values():
        problems.append("the fixture holds a symlink")
    if sorted(n for n in before if "/" not in n) != sorted(FIXTURE_ITEMS):
        problems.append("the fixture did not start with exactly its seven items")
    return problems


# --- LaunchServices (U-21) -------------------------------------------------------------------

def lsregister_copies(dump_text, bundle_ids, run_root, repo_root, derived_root):
    """The registered copies of the sample and the runner (`lsregister -dump`) outside this run's
    folder: [{"path", "mark", "place"}]. `mark` is the first 12 of the SHA-256 of the real path, and
    `place` one of derivedData, repository, applications, other (3.4: the path never leaves)."""
    copies = []
    blocks = re.split(r"\n-{10,}\n", dump_text)
    for block in blocks:
        ident = re.search(r"^identifier:\s+(\S+)", block, re.M)
        path = re.search(r"^path:\s+(.+?)(?: \(0x[0-9a-f]+\))?$", block, re.M)
        if not ident or not path or ident.group(1) not in bundle_ids:
            continue
        p = path.group(1).strip()
        if run_root and (p == run_root or p.startswith(run_root.rstrip("/") + "/")):
            continue
        real = os.path.realpath(p)
        if derived_root and real.startswith(derived_root.rstrip("/") + "/"):
            place = "derivedData"
        elif repo_root and real.startswith(repo_root.rstrip("/") + "/"):
            place = "repository"
        elif real.startswith("/Applications/"):
            place = "applications"
        else:
            place = "other"
        entry = {"path": p, "mark": sha256_bytes(real.encode())[:12], "place": place}
        if entry not in copies:
            copies.append(entry)
    return copies


def copy_mark(app_path):
    """`copy=<12 hex>` of the real path of the app (TEST_RUNNER_NTK_EXPECTED_COPY, U-21)."""
    return "copy=" + sha256_bytes(os.path.realpath(app_path).encode())[:12]


# --- The stopped run's writers (6.3 the Mac step 4) --------------------------------------------

def _under(path, root):
    return bool(path) and bool(root) and path.startswith(root.rstrip("/") + "/")


# What of a run still runs, by kind (the closed vocabulary of NTK-STALE:alive; review v5).
RUNNING_KINDS = ("xcodebuild", "tool", "group", "sample", "unknown")


def run_processes(marker, boottime_now, processes, tool_roots, folder=None, uid=None, launched_pid=None):
    """What of a run is still running on this Mac. The runner never signals any of it here (review v5:
    it signals only its own unreaped children); a run folder is removed only when this shows that nothing
    of the run runs, and stays otherwise.

    marker: {"boottime", "created", "root", "writers": [{"pid", "start", "exe", "pgid"}], "groups", "launching"}
    processes: [{"pid", "pgid", "start", "exe", "uid", "zombie"}] of this Mac now (exe: the real path, or None
    when it cannot be read). launched_pid: the number in the run's pid file, for a marker still `launching`.

    Returns {"refuse": reason or None, "running": {kind: count}}:
      xcodebuild  a recorded writer, by PID and start time (whatever its executable reads now: Codex v5 A-1)
      tool        a process of a recorded xcodebuild group under an Xcode (every group the run made: v5 A-2)
      group       any other process of those groups, its executable read or not
      sample      a process whose executable is under the folder and that started after the marker
      unknown     a process of this user that started after the marker and whose executable cannot be read
    A marker of an earlier boot runs nothing. A marker that names another folder, is later than this boot or
    is malformed is refused; so is one still `launching` whose started number is not known."""
    try:
        boot = int(marker["boottime"])
        created = float(marker["created"])
        root = str(marker["root"])
        writers = [w for w in marker.get("writers", []) if isinstance(w, dict)]
        groups = {int(g) for g in marker.get("groups") or []}
    except (KeyError, TypeError, ValueError, AttributeError):
        return {"refuse": "malformed marker", "running": {}}
    if folder is not None and (os.path.realpath(folder) != root or
                               not os.path.basename(root).startswith(RUN_FOLDER_PREFIX)):
        return {"refuse": "the marker names another folder", "running": {}}
    if boot > boottime_now:
        return {"refuse": "the marker's boot time is later than now", "running": {}}
    if boot < boottime_now:
        return {"refuse": None, "running": {}}
    if marker.get("pgid") is not None:
        groups.add(int(marker["pgid"]))
    groups |= {int(w["pgid"]) for w in writers if isinstance(w.get("pgid"), int)}
    # A group shown empty by settle is closed: its number may be taken later by anything (review v6: Claude C-1).
    groups -= {int(g) for g in marker.get("closed") or []}
    if marker.get("launching"):
        if not isinstance(launched_pid, int):
            return {"refuse": "an xcodebuild was started and never recorded, and its number is not known; the folder "
                              "stays until the Mac restarts", "running": {}}
        groups.add(launched_pid)  # the started child leads its own group
    running = {}

    def add(kind):
        running[kind] = running.get(kind, 0) + 1

    for p in processes:
        if p.get("zombie"):
            continue
        start = p.get("start")
        after = isinstance(start, (int, float)) and start >= created
        if any(p.get("pid") == w.get("pid") and start == w.get("start") for w in writers) or \
                (marker.get("launching") and p.get("pid") == launched_pid):
            add("xcodebuild")
        elif p.get("pgid") in groups:
            add("tool" if any(_under(p.get("exe"), t) for t in tool_roots) else "group")
        elif _under(p.get("exe"), root) and after:
            add("sample")
        elif p.get("exe") is None and after and (uid is None or p.get("uid") == uid):
            add("unknown")
    return {"refuse": None, "running": running}


def describe_running(running):
    """`NTK-STALE:alive` with the counts by kind: never a place, a name or a number of a process."""
    parts = [f"{running[k]} {k}" for k in RUNNING_KINDS if running.get(k)]
    return f"NTK-STALE:alive {sum(running.values())} process(es) ({', '.join(parts)})"


MARKER_NAME = "ntk-run-marker.json"
RUN_FOLDER_PREFIX = "ntk-test-mac."


LSREGISTER = "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"
# The copies a run builds and registers with LaunchServices; removed with its folder. The upgrade test's (its design
# UG-18) as well: the app it places and replaces, and the 1.x app it builds.
RUN_APPS = ("dd-ui/Build/Products/Debug/MacLibraryExample.app",
            "dd-ui/Build/Products/Debug/MacLibraryExampleUITests-Runner.app",
            "install/MacLibraryExample.app",
            "dd-legacy/Build/Products/Debug/MacLibraryExample.app")


class OsPort:
    """The operating system as the stale-run and current-run cleanup see it: it reads the process list and
    removes only a run's own folder, fixture and registrations; it has no way to signal (review v5). The
    self-tests on this Mac pass a fake port, so that no real process list or removal is reached (review
    v1: Codex A-5, Claude A-3); the runner passes this one."""

    def processes(self):
        return _processes()

    def boottime(self):
        return _boottime()

    def uid(self):
        return os.getuid()

    def remove(self, folder):
        _remove_run_folder(folder)

    def remove_fixture(self, path):
        _remove_fixture(path)

    def unregister(self, app):
        subprocess.run([LSREGISTER, "-u", app], capture_output=True)


PIDFILE_NAME = "xcodebuild.pid"


def launched_pid(folder):
    """The number the supervisor wrote for the xcodebuild it started (the pid file in the run folder), or
    None."""
    try:
        text = (pathlib.Path(folder) / PIDFILE_NAME).read_text().strip()
    except OSError:
        return None
    return int(text) if re.fullmatch(r"[1-9][0-9]*", text) else None


def clean_run_folder(folder, port, tool_roots, read_marker):
    """A run folder of this Mac (a stopped one, or the current one at its end): its marker must be there
    and name it, and nothing of the run may run (run_processes); then its registrations, its fixture and
    the folder go. Nothing is ever signalled. Returns None, or the reason the folder stays (Codex A-6: a
    folder without a readable marker is never removed; v5: one where something runs, or where that
    cannot be shown, stays)."""
    try:
        marker = read_marker(folder)
    except (OSError, ValueError):
        return "NTK-STALE:refused the run folder has no readable marker"
    if not isinstance(marker, dict):
        return "NTK-STALE:refused the run folder has no readable marker"
    try:
        state = run_processes(marker, port.boottime(), port.processes(), tool_roots, folder, port.uid(),
                              launched_pid(folder))
    except RunnerError:
        return "NTK-STALE:refused the process list could not be read"
    if state["refuse"]:
        return f"NTK-STALE:refused {state['refuse']}"
    if state["running"]:
        return describe_running(state["running"])
    for app in RUN_APPS:
        path = os.path.join(folder, app)
        if os.path.isdir(path) and not os.path.islink(path):
            port.unregister(path)
    run_id = str(marker.get("runId", ""))
    if re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}", run_id):
        port.remove_fixture(f"/private/tmp/ntk-uitest-{run_id}")
    port.remove(folder)
    return None


def settle_problem(marker, processes, tool_roots, boottime_now, folder=None):
    """After an xcodebuild of this Mac ended (perl reaped it): whether anything of the run's xcodebuild groups
    still runs. The next one starts only when nothing does (review v5: Codex A-2)."""
    state = run_processes(marker, boottime_now, processes, tool_roots, folder)
    if state["refuse"]:
        return f"NTK-STALE:refused {state['refuse']}"
    left = {k: n for k, n in state["running"].items() if k in ("xcodebuild", "tool", "group")}
    return describe_running(left) if left else None


def writer_entry(pid, processes, expect_under):
    """The marker's entry of a writer once its real executable is under `expect_under` (the Xcode the
    runner calls): a process caught between fork and exec is not recorded (Claude B-4)."""
    found = [p for p in processes if p.get("pid") == pid]
    expect_under = os.path.realpath(expect_under) if expect_under else expect_under
    if len(found) != 1 or not _under(found[0].get("exe"), expect_under):
        return None
    return {"pid": pid, "start": found[0]["start"], "exe": found[0]["exe"], "pgid": found[0]["pgid"]}


# --- U-29: the audit of this Mac's unit tests --------------------------------------------------

def audit_word_counts(text):
    """{word: count} of AUDIT_WORDS in one test file. `.general` counts the scope value only (not the
    `.general` of `NSPasteboard.general`, which has its own word). A word counts as a prefix
    (`NSSharingServicePicker` is an `NSSharingService`; Claude B-11)."""
    counts = {}
    for word, pattern in AUDIT_PATTERNS.items():
        n = len(re.findall(pattern, text))
        if n:
            counts[word] = n
    return counts


def _declares(text, suite):
    return re.search(r"\b(struct|class|enum|actor)\s+" + re.escape(suite) + r"\b", text) is not None


def audit_table_digest(audit):
    """The digest of the table without its `review`: what a review names, so a changed table has none."""
    return sha256_bytes(json.dumps({k: v for k, v in audit.items() if k != "review"}, sort_keys=True).encode())


# Where a review of the audit is recorded: next to the runner. The closed macos-c-abi topic has the ones up to
# 2026-12-05, and the review in use is one of them (sdk-maintenance N30).
AUDIT_REVIEW_FOLDERS = ("scripts/mac/reviews/", "artifact/topics/macos-c-abi/reviews/")


def audit_reviewed(audit):
    """Whether the table has a review by another model of this very table and tree (unit audit review v1:
    Codex B-3): by, model, the record's file and date, the tree hash and the table digest; the reviewing model
    is not the auditing one."""
    review = audit.get("review")
    if not isinstance(review, dict):
        return False
    if not all(isinstance(review.get(k), str) and review.get(k) for k in ("by", "model", "file", "date")):
        return False
    if not str(review["file"]).startswith(AUDIT_REVIEW_FOLDERS):
        return False
    if str(review["model"]).strip().lower() == str(audit.get("auditedModel", "")).strip().lower():
        return False
    return review.get("treeHash") == audit.get("treeHash") and review.get("tableDigest") == audit_table_digest(audit)


def enumerated_suites(unit_keys, target="MacLibraryTests"):
    """The suites of the target's enumeration, nested ones by their full name (`Outer.Inner`)."""
    out = set()
    for key in unit_keys:
        parts = key.split("/")
        if parts[0] == target and len(parts) >= 3:
            out.add(".".join(parts[1:-1]))
    return sorted(out)


def audit_inventory_problems(audit, suites):
    """Every enumerated suite, nested ones too, is in the table (allowed or notListed), and a suite nested in
    an allowed one is allowed itself, since running the outer one runs it (unit audit review v1: Codex B-1)."""
    allowed = {e.get("suite") for e in audit.get("suites", [])}
    known = allowed | {e.get("suite") for e in audit.get("notListed", [])}
    problems = [f"{name}: enumerated but not in the table" for name in suites if name not in known]
    for name in suites:
        outer = [a for a in allowed if a and name.startswith(a + ".")]
        if outer and name not in allowed:
            problems.append(f"{name}: nested in an allowed suite but not allowed itself")
    return problems


def audit_state(audit, current_tree_hash, file_texts, helper_texts=None, suites_enumerated=None):
    """{"suites": [audited suites that may run on this Mac], "expired": bool, "hash", "problems"}.

    The table is expired (no suite on this Mac) when its tree hash is not the current tree's, or its
    review (by another model, naming the same tree hash) is missing. A suite runs only when its file
    declares it, it is listed once and not also under notListed, and every word count of its file
    equals the allowed occurrences the audit wrote. The helper files the suites share (the mocks) must
    match their own allowed occurrences, or nothing runs (Codex B-3, Claude B-11). This is a helper
    check, not the audit itself."""
    problems = []
    if not isinstance(audit, dict) or audit.get("schema") != 1:
        return {"suites": [], "expired": True, "hash": None, "problems": ["the audit is not a schema 1 table"]}
    digest = sha256_bytes(json.dumps(audit, sort_keys=True).encode())
    reviewed = audit_reviewed(audit)
    inventory = audit_inventory_problems(audit, suites_enumerated) if suites_enumerated is not None else []
    problems += inventory
    expired = audit.get("treeHash") != current_tree_hash or not reviewed or bool(inventory)
    if audit.get("treeHash") != current_tree_hash:
        problems.append("the audited tree differs from the current one (expired)")
    if not reviewed:
        problems.append("the audit has no review by another model of this table and tree yet")
    names = [e.get("suite") for e in audit.get("suites", [])]
    not_listed = {e.get("suite") for e in audit.get("notListed", [])}
    for name in duplicates(names):
        problems.append(f"{name}: listed twice")
    helpers_ok = True
    for entry in audit.get("helpers", []):
        file = entry.get("file")
        text = (helper_texts or {}).get(file)
        allowed = {a["word"]: a["count"] for a in entry.get("allowed", []) if a.get("reason")}
        if text is None or audit_word_counts(text) != allowed:
            problems.append(f"helper {file}: missing, or its words differ from the allowed occurrences")
            helpers_ok = False
    for file in sorted(set(helper_texts or {}) - {e.get("file") for e in audit.get("helpers", [])}):
        if audit_word_counts(helper_texts[file]):
            problems.append(f"helper {file}: not in the table but has audit words")
            helpers_ok = False
    suites = []
    for entry in audit.get("suites", []):
        name, file = entry.get("suite"), entry.get("file")
        if not name or name in not_listed or duplicates(names) and name in duplicates(names):
            problems.append(f"{name}: also under notListed, repeated or unnamed")
            continue
        if file not in file_texts:
            problems.append(f"{name}: its file {file} is missing")
            continue
        if not _declares(file_texts[file], name):
            problems.append(f"{name}: its file {file} does not declare it")
            continue
        counts = audit_word_counts(file_texts[file])
        allowed = {a["word"]: a["count"] for a in entry.get("allowed", []) if a.get("reason")}
        if counts != allowed:
            problems.append(f"{name}: the words of its file {counts} differ from the allowed occurrences {allowed}")
            continue
        suites.append(name)
    if not helpers_ok:
        suites = []
    return {"suites": [] if expired else suites, "expired": expired or not helpers_ok, "hash": digest,
            "problems": problems}


# --- U-30: whether Reply opened the list ---------------------------------------------------------

def _contains(outer, inner):
    ox, oy, ow, oh = outer
    ix, iy, iw, ih = inner
    return ox <= ix and oy <= iy and ix + iw <= ox + ow and iy + ih <= oy + oh


def _expanded(frame, margin):
    x, y, w, h = frame
    return (x - margin, y - margin, w + 2 * margin, h + 2 * margin)


def _frame(value):
    if not isinstance(value, (list, tuple)) or len(value) != 4 or \
            not all(isinstance(v, (int, float)) for v in value) or value[2] < 0 or value[3] < 0:
        return None
    return tuple(float(v) for v in value)


def classify_reply_state(root_before, windows_before, windows_after, fields_after, margin):
    """"list", "banner" or "unknown" (U-30): whether Reply opened the Notification Center list.

    root_before: the frame of the sample's banner root before Reply. windows_*: the frames of the
    notification center's windows in front of the sample's window, before and within 2 s after.
    fields_after: [{"inRoot": bool, "focused": bool}] of the reply fields. Precondition: exactly one
    window before, containing the root and inside the root plus the margin (a banner-sized window).
    "list" when a window was added, or the window holding the root grew past root plus margin.
    "banner" when the count is the same, that window stays inside root plus margin, and exactly one
    focused field is in the root. Anything else, or any value missing, is "unknown"."""
    root = _frame(root_before)
    if root is None or not isinstance(windows_before, list) or not isinstance(windows_after, list) \
            or not isinstance(fields_after, list) or not isinstance(margin, (int, float)) or margin < 0:
        return "unknown"
    before = [_frame(w) for w in windows_before]
    after = [_frame(w) for w in windows_after]
    if any(w is None for w in before + after):
        return "unknown"
    bound = _expanded(root, margin)
    holding_before = [w for w in before if _contains(w, root)]
    if len(before) != 1 or len(holding_before) != 1 or not _contains(bound, holding_before[0]):
        return "unknown"
    if len(after) > len(before):
        return "list"
    holding_after = [w for w in after if _contains(w, root)]
    if len(holding_after) == 1 and not _contains(bound, holding_after[0]):
        return "list"
    if len(after) != len(before) or len(holding_after) != 1:
        return "unknown"
    if not all(isinstance(f, dict) and isinstance(f.get("inRoot"), bool) and isinstance(f.get("focused"), bool)
               for f in fields_after):
        return "unknown"
    focused = [f for f in fields_after if f["inRoot"] and f["focused"]]
    in_root = [f for f in fields_after if f["inRoot"]]
    if len(focused) == 1 and len(in_root) == 1:
        return "banner"
    return "unknown"


# --- Baseline (6.3 "基準のファイル") ---------------------------------------------------------------

# The baselines' file names start with this (scripts/mac/baselines/test_mac.baseline.<where>-<os>.json for the sample).
BASELINE_PREFIX = "test_mac.baseline"


def dated_baseline_name(name, created_at):
    """The name the previous baseline is kept under in the run's folder: its createdAt in UTC to the second
    (`<name>.2026-11-30T153012Z.json`), so that a baseline can be taken again on the same day (2026-12-02; the
    older names kept only the date, `<name>.2026-11-30.json`, and stay as they are). A createdAt that does not
    read as a time with its offset is `undated`. latest_baseline never takes either form."""
    stamp = "undated"
    try:
        moment = datetime.datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
        if moment.tzinfo is not None:
            stamp = moment.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    except ValueError:
        pass
    return name[:-len(".json")] + "." + stamp + ".json"


def baseline_name(where, os_version):
    if where not in WHERE_VALUES or not re.fullmatch(r"\d+(\.\d+)*", str(os_version)):
        raise RunnerError("a baseline name needs vm|vm26|mac and an OS version")
    return f"{BASELINE_PREFIX}.{where}-{os_version}.json"


def compare_with_baseline(current, baseline_results, in_scope, current_excluded=None, baseline_excluded=None,
                          current_runs=None, baseline_runs=None, baseline_totals=None, allowed_removed=None):
    """(report lines, lost tests). changed / added / removed of the results, and the excluded set and
    reasons that changed (shown for review, never hidden: 6.3 "基準の条件"). A test of this run's
    scope that passed in the baseline and now skipped or did not run is lost coverage, but for one
    of `allowed_removed` (the table of removed tests, when a baseline is saved) that did not run."""
    lines, lost = [], []
    changed = sorted(t for t in current.keys() & baseline_results.keys() if current[t] != baseline_results[t])
    added = sorted(current.keys() - baseline_results.keys())
    removed = sorted(baseline_results.keys() - current.keys())
    for t in changed:
        lines.append(f"  CHANGED {t}: {baseline_results[t]} -> {current[t]}")
        if baseline_results[t] == "passed" and current[t] == "skipped":
            lost.append(t)
    for t in added:
        lines.append(f"  ADDED {t}: {current[t]}")
    out_of_scope = allowed = 0
    for t in removed:
        if t in in_scope:
            entry = (allowed_removed or {}).get(t)
            if entry is not None and baseline_results[t] == "passed":
                # Removed on purpose, from the table of removed tests (`load_removed_table`): shown, not lost.
                allowed += 1
                now = f", now {entry['replacement']}" if entry["replacement"] else ""
                lines.append(f"  REMOVED {t}: passed (did not run; allowed: {entry['kind']} in "
                             f"{entry['commit'][:8]}{now})")
                continue
            lines.append(f"  REMOVED {t}: {baseline_results[t]} (did not run)")
            if baseline_results[t] == "passed":
                lost.append(t)
        else:
            out_of_scope += 1
    excluded_changes = []
    if current_excluded is not None and baseline_excluded is not None:
        for t in sorted(set(current_excluded) | set(baseline_excluded)):
            if current_excluded.get(t) != baseline_excluded.get(t):
                excluded_changes.append(t)
                lines.append(f"  EXCLUDED {t}: {baseline_excluded.get(t, '-')} -> {current_excluded.get(t, '-')}")
    # The expanded runs of parameterized tests (review v3: Codex A-3): fewer runs of a test is lost coverage
    # even when its key and result are the same; without per-test numbers in an older baseline, the totals
    # per target are compared.
    shrunk = grown = 0
    if current_runs is not None:
        if baseline_runs:
            for t in sorted(set(current_runs) & set(baseline_runs)):
                if current_runs[t] != baseline_runs[t]:
                    lines.append(f"  RUNS {t}: {baseline_runs[t]} -> {current_runs[t]}")
                    if current_runs[t] < baseline_runs[t]:
                        shrunk += 1
                        lost.append(t)
                    else:
                        grown += 1
        for target, total in sorted((baseline_totals or {}).items()):
            now = sum(n for t, n in current_runs.items() if t.split("/", 1)[0] == target)
            if any(t.split("/", 1)[0] == target for t in current_runs) and now != total:
                lines.append(f"  RUNS {target} (all): {total} -> {now}")
                if now < total:
                    shrunk += 1
                    lost.append(f"{target}#expandedRuns")
                else:
                    grown += 1
    header = (f"changed={len(changed)}, added={len(added)}, removed={len(removed) - out_of_scope}, "
              f"outside this run={out_of_scope}, excluded changed={len(excluded_changes)}, fewer runs={shrunk}, "
              f"more runs={grown}, removed allowed={allowed}")
    return [header] + lines, sorted(set(lost))


# The tests removed on purpose since the previous baseline (renamed, moved or deleted with what they tested): when a
# baseline is saved, and only then, a test of the table that passed in the previous baseline and is not in this tree
# is not lost coverage. One table per profile, next to its baselines; a missing table is an empty one. Every entry
# names the test, what happened to it, why, its replacement (none only for a test deleted with its subject) and the
# commit that removed it, an ancestor of HEAD. A test of the table that is in this tree is an error of the table.
REMOVED_KINDS = ("renamed", "moved", "removed")
REMOVED_ENTRY_KEYS = {"test", "kind", "reason", "replacement", "commit"}
_REMOVED_TEST = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(/[A-Za-z_][A-Za-z0-9_]*)+(\([A-Za-z0-9_:]*\))?")


def removed_table_name():
    return f"{BASELINE_PREFIX}.removed.json"


def load_removed_table(path):
    """{test: entry} of the table of removed tests at `path` ({} when there is none). Any error of its form raises
    RunnerError: the whole table is refused, never the good entries kept."""
    path = pathlib.Path(path)
    if not os.path.lexists(path):
        return {}
    if path.is_symlink() or not path.is_file():
        raise RunnerError(f"{path.name} is not a regular file")
    try:
        data = json.loads(_read(path))
    except ValueError as error:
        raise RunnerError(f"{path.name} is not JSON ({error})")
    if not isinstance(data, dict) or set(data) != {"schema", "tests"} or data["schema"] != 1 \
            or not isinstance(data["tests"], list):
        raise RunnerError(f"{path.name} must be {{\"schema\": 1, \"tests\": [...]}}")
    targets = (UI_TARGET,) + UNIT_TARGETS
    table = {}
    for number, entry in enumerate(data["tests"], 1):
        where = f"{path.name} entry {number}"
        if not isinstance(entry, dict) or set(entry) != REMOVED_ENTRY_KEYS:
            raise RunnerError(f"{where}: the keys must be exactly {sorted(REMOVED_ENTRY_KEYS)}")
        test, kind, replacement = entry["test"], entry["kind"], entry["replacement"]
        if not isinstance(test, str) or not _REMOVED_TEST.fullmatch(test) or test.split("/", 1)[0] not in targets:
            raise RunnerError(f"{where}: test must be a test of {', '.join(targets)}")
        if test in table:
            raise RunnerError(f"{where}: {test} is listed twice")
        if kind not in REMOVED_KINDS:
            raise RunnerError(f"{where}: kind must be one of {', '.join(REMOVED_KINDS)}")
        if not isinstance(entry["reason"], str) or not entry["reason"].strip():
            raise RunnerError(f"{where}: reason must be a non-empty string")
        if replacement is None:
            if kind != "removed":
                raise RunnerError(f"{where}: a test {kind} names its replacement")
        elif not isinstance(replacement, str) or not _REMOVED_TEST.fullmatch(replacement) \
                or replacement.split("/", 1)[0] not in targets or replacement == test:
            raise RunnerError(f"{where}: replacement must be null or another test of {', '.join(targets)}")
        if not isinstance(entry["commit"], str) or not re.fullmatch(r"[0-9a-f]{40}", entry["commit"]):
            raise RunnerError(f"{where}: commit must be a full commit hash")
        table[test] = dict(entry)
    return table


def known_tests(plan, current):
    """The tests this tree has, as far as the run knows them: its results, the UI enumeration and the unit tests
    its calls expected."""
    known = set(current)
    known.update(f"{UI_TARGET}/{key_from_enumeration_id(i)}" for i in plan.get("enumeration", []))
    for u in plan.get("unitInvocations", []):
        known.update(u.get("expected", []))
    return known


def commit_in_history(repo, commit):
    """Whether `commit` is HEAD or one of its ancestors in `repo`."""
    return subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", commit, "HEAD"],
                          capture_output=True).returncode == 0


def removed_table_problems(table, known, baseline_results, repo=None):
    """What is wrong with a table for this run: a listed test this tree has, the replacement of a test the table
    allows now (one that was in the previous baseline and is not in this run) that this tree does not have, a
    commit that is not in HEAD's history (`repo` None: not checked)."""
    problems = []
    for test, entry in sorted(table.items()):
        if test in known:
            problems.append(f"{test} is listed as removed and is in this tree")
        if entry["replacement"] and test in baseline_results and test not in known \
                and entry["replacement"] not in known:
            problems.append(f"the replacement of {test}, {entry['replacement']}, is not in this tree")
        if repo is not None and not commit_in_history(repo, entry["commit"]):
            problems.append(f"the commit of {test}, {entry['commit'][:8]}, is not in HEAD's history")
    return problems


def removed_allowances(baseline_dir, plan, current, baseline_results, repo):
    """(the table's entries a saved baseline allows, the table's refusal or None)."""
    path = pathlib.Path(baseline_dir) / removed_table_name()
    try:
        table = load_removed_table(path)
    except RunnerError as error:
        return {}, str(error)
    problems = removed_table_problems(table, known_tests(plan, current), baseline_results, repo)
    if problems:
        return {}, f"{path.name}: " + "; ".join(problems)
    return table, None


def in_run_scope(test, plan):
    """Whether a baseline test belongs to this run: its feature ran, it was not excluded here, and
    unit tests count only when they ran. A UI test this build no longer has belongs to every run, whatever
    its feature: a test that is gone must not wait for a run of its own feature to be missed."""
    target, _, key = test.partition("/")
    if target in UNIT_TARGETS:
        return any(u["target"] == target for u in plan.get("unitInvocations", []))
    if target != UI_TARGET or "/" not in key:
        return True
    identifier = enumeration_id_from_key(key)
    if identifier not in plan["enumeration"]:
        return True
    if any(entry["id"] == identifier for entry in plan["excluded"]):
        return False
    return in_feature(key, plan["feature"])


def not_run(plan, results):
    """What this run left out, for the reader: scripts/common/test_feature.py repeats these lines."""
    chosen = set(plan["selected"]) | {entry["id"] for entry in plan["excluded"]}
    others, lines = {}, []
    for identifier in plan["enumeration"]:
        name = class_of(key_from_enumeration_id(identifier))
        if identifier not in chosen and name not in {c for c, _ in SCRIPT_ONLY_CLASSES} | set(QUALIFICATION_CLASSES):
            feature = feature_of_class(name)
            others[feature] = others.get(feature, 0) + 1
    if others:
        lines.append("UI tests of the other features: " + ", ".join(f"{f} {n}" for f, n in sorted(others.items())))
    if is_vm(plan["where"]) and CURRENT_PROFILE == "sample":
        lines.append("the upgrade tests (scripts/mac/test_mac.sh --upgrade)")
        if not plan["unitInvocations"]:
            lines.append("the unit tests (--skip-unit)")
    if is_vm(plan["where"]) and plan["feature"] is not None:
        lines.append("the check that every button is pressed (a run of every feature)")
    lines += [f"{UI_TARGET}/{key_from_enumeration_id(e['id'])}: it does not run here ({e['reason']})"
              for e in plan["excluded"] if e["reason"] not in ("scriptOnly", "qualificationOnly")]
    return lines + [f"{r['test']}: it skips here" for r in results if r["result"] == "skipped"]


def baseline_counts(results, runs=None):
    """Per target (UI tests per feature): the outcomes of the test keys, and for unit tests the expanded
    runs too (`runs`; review v3: Codex A-3)."""
    counts = {}
    for test, n in (runs or {}).items():
        target = test.split("/", 1)[0]
        bucket = counts.setdefault(target, {})
        bucket["runs"] = bucket.get("runs", 0) + n
    for test, outcome in results.items():
        target = test.split("/", 1)[0].split("#", 1)[0]
        if target == UI_TARGET and "/" in test:
            feature = feature_of_class(test.split("/")[1])
            bucket = counts.setdefault(target, {}).setdefault(feature, {})
        else:
            bucket = counts.setdefault(target, {})
        bucket[outcome] = bucket.get(outcome, 0) + 1
    return counts


def excluded_map(plan):
    """{test or unit target: reason} of what this run excluded; the same for saving and comparing a
    baseline, unit targets included (Codex B-6)."""
    excluded = {key_from_enumeration_id(e["id"]): e["reason"] for e in plan["excluded"]
                if e["reason"] != "qualificationOnly"}
    for u in plan.get("unitExcluded", []):
        excluded[u["target"]] = u["reason"]
    return dict(sorted(excluded.items()))


def completeness_problems(plan, records):
    """Every planned test has exactly one record, every planned unit call has its records, and the
    runner's own checks that belong to this run came back (Codex A-7, Claude A-4): a call that returned
    nothing never passes as an empty success."""
    problems = []
    ui = [r["test"] for r in records if r["test"].startswith(UI_TARGET + "/") and "#" not in r["test"]]
    expected = [f"{UI_TARGET}/{k}" for inv in plan["invocations"] for k in inv["expected"]]
    if duplicates(ui):
        problems.append("a test has more than one record")
    if sorted(set(ui)) != sorted(set(expected)):
        problems.append(f"{len(set(expected) - set(ui))} planned test(s) without a record, "
                        f"{len(set(ui) - set(expected))} record(s) outside the plan")
    for u in plan.get("unitInvocations", []):
        got = [r["test"] for r in records if r["test"].split("/", 1)[0].split("#", 1)[0] == u["target"]
               and "#" not in r["test"]]
        if not got and not any(r["test"].startswith(u["target"] + "#") for r in records):
            problems.append(f"no record of {u['target']}")
        elif "expected" in u and (sorted(set(got)) != sorted(set(u["expected"])) or duplicates(got)):
            problems.append(f"the records of {u['target']} are not exactly its planned tests")
    names = {r["test"] for r in records}
    required = []
    if is_vm(plan["where"]):
        required.append(f"{UI_TARGET}#fixture")
        if plan["feature"] is None and plan.get("qualification") is None:
            required.append(f"{UI_TARGET}#buttonCoverage")
    elif "panels" in plan["allow"] and any("panels" in plan["declarations"][key_from_enumeration_id(i)]
                                           for i in plan["selected"]):
        required.append(f"{UI_TARGET}#fixture")
    if any(inv["stage"] == "privacy" for inv in plan["invocations"]):
        required.append(f"{UI_TARGET}#privacyRestore")
    stopped = any(r.get("kind") in ("watchStopped", "notificationStopped", "runStopped") for r in records)
    for name in required:
        if name not in names and not (stopped and name.endswith("#buttonCoverage")):
            problems.append(f"no {name.split('#', 1)[1]} result")
    return problems


def full_run_refusal(plan, records, env=None):
    """Whether a VM run is a full run of its profile, or why not (6.3 "基準の条件"; the capi profile, --capi-ui review
    v1 A-2). The sample: no --feature and its unit invocations (no --skip-unit), as before the profiles. The C ABI's UI
    tests, which have no unit test: no --feature, every enumerated UI test selected but those of another macOS only
    (`osOnly`, OS_ONLY_TESTS; TB-7), and the button coverage and the fixture each recorded once and passed. The
    exemption holds only when the test's macOS is not the plan's, and the plan's major is the major of the run's
    environment (TB-7 review v1 C-1): a plan that put a test of its own macOS aside, or that was made for another
    macOS than the one it ran on, is not a full run."""
    if CURRENT_PROFILE == "sample":
        if plan["feature"] is not None or not plan["unitInvocations"]:
            return "--baseline needs a full run in the VM (no --feature, no --skip-unit)"
        return None
    plan_major = str(plan.get("osMajor") or "")
    env_major = str((env or {}).get("os") or "").split(".")[0]
    if plan["excluded"] and (not plan_major or plan_major != env_major):
        return "--baseline needs the plan made for the macOS it ran on (the plan's major and the environment's differ)"
    os_only = [e for e in plan["excluded"] if e.get("reason") == "osOnly"
               and OS_ONLY_TESTS.get(key_from_enumeration_id(e["id"])) not in (None, plan_major)]
    others = [e for e in plan["excluded"] if e not in os_only]
    if plan["feature"] is not None or others or \
            sorted(plan["selected"] + [e["id"] for e in os_only]) != sorted(plan["enumeration"]):
        return "--baseline needs every C ABI UI test selected (no --feature, nothing excluded but another macOS's)"
    for name in ("buttonCoverage", "fixture"):
        found = [r for r in (records or []) if r.get("test") == f"{UI_TARGET}#{name}"]
        if len(found) != 1 or found[0].get("result") != "passed":
            return f"--baseline needs the {name} record once and passed"
    return None


def baseline_refusal(env, plan, failed, dirty_mac, executed=None, lost=None, records=None):
    """6.3 "基準の条件" (U-32): no failure, every eligible test executed (Codex A-7), nothing lost. A VM run is a full run
    of its profile (`full_run_refusal`; `records` are the run's results, for the capi profile)."""
    if plan.get("qualification"):
        return "a qualification stage is never a baseline"
    if failed:
        return "the run has failures"
    eligible = sorted(key_from_enumeration_id(i) for i in plan["selected"])
    if executed is None or sorted(executed) != eligible:
        return "--baseline needs every eligible test executed exactly once"
    if lost:
        return "tests that passed in the previous baseline did not pass now"
    if is_vm(plan["where"]):
        profile = VM_PROFILES[plan["where"]]
        full = full_run_refusal(plan, records, env)
        if full:
            return full
        if dirty_mac:
            return "--baseline needs mac/ without uncommitted changes"
        if profile["os"] is None or (env.get("os"), env.get("osBuild")) != profile["os"] or env.get("language") != VM_LANGUAGE:
            return f"the VM is not the baseline environment of --where {plan['where']} ({profile['os']}, {VM_LANGUAGE})"
        return None
    if sorted(plan["allow"]) != sorted(MAC_CATEGORIES):
        return "--baseline on this Mac needs all seven categories allowed (U-32)"
    if plan["feature"] is not None or not plan["unitInvocations"] or plan["unitExcluded"]:
        return "--baseline on this Mac needs every eligible test and the audited unit tests"
    if dirty_mac:
        return "--baseline needs mac/ without uncommitted changes"
    return None


def make_baseline(env, plan, results, durations, created, runs=None):
    """The baseline of a run. Its runner is the plan's `runnerFiles`: the snapshot the run handed over and
    checked, never the files as they are when it ends (review v4: Codex A-3)."""
    eligible = sorted(key_from_enumeration_id(i) for i in plan["selected"])
    excluded = excluded_map(plan)
    executed = sorted(t.split("/", 1)[1] for t in results if t.startswith(UI_TARGET + "/"))
    return {
        "schema": 1, "createdAt": created,
        "where": plan["where"], "os": env.get("os"), "osBuild": env.get("osBuild"), "arch": env.get("arch"),
        "language": env.get("language"), "xcode": env.get("xcode"), "signing": env.get("signing"),
        "vm": env.get("vm"), "allowed": list(CATEGORIES) if is_vm(plan["where"]) else plan["allow"],
        "source": {"head": plan["head"], "macTree": plan["macTree"], "declarations": plan["declarationsHash"],
                   "tables": plan["tablesHash"], "audit": plan["auditHash"],
                   "runnerFiles": dict(plan.get("runnerFiles") or {})},
        "eligible": eligible, "executed": executed, "excluded": excluded,
        "counts": baseline_counts(results, runs), "results": dict(sorted(results.items())),
        "runs": dict(sorted((runs or {}).items())),
        "seconds": dict(sorted(durations.items())),
        "expandedRuns": {t: sum(n for k, n in (runs or {}).items() if k.split("/", 1)[0] == t) for t in UNIT_TARGETS
                         if any(k.split("/", 1)[0] == t for k in (runs or {}))},
    }


def estimate_seconds(keys, durations, default=60.0, per_call=12.0, calls=None):
    """A time estimate for --dry-run: the baseline's seconds of each test (the VM's when this Mac has
    none), a default for a test without one, and a cost per xcodebuild call."""
    total = sum(float(durations.get(k, default)) for k in keys)
    return int(total + per_call * (calls if calls is not None else len(keys)))


# --- What this Mac sees and needs (6.5) --------------------------------------------------------

HAPPENINGS = {
    None: ["The sample app (MacLibraryExample) comes to the front again and again; keep hands off the mouse "
           "and keyboard for the whole run",
           "XCUITest records the screen while the tests run. The runner keeps its DerivedData and result bundles "
           "in a private temporary folder (xcodebuild's TMPDIR too) and deletes it at the end when nothing of the "
           "run is shown running; otherwise it stays and the run says what still runs (NTK-STALE:alive). That "
           "Xcode leaves nothing elsewhere is not confirmed yet: the run counts the new names in $TMPDIR before "
           "and after",
           "Every run of the runner, this --dry-run too, first removes the runner's own private temporary folders "
           "that an earlier run killed without its cleanup left behind (their owner is no longer running)",
           "The runner registers its own build of the sample with LaunchServices and removes that registration "
           "with the folder (kept with it while something of the run runs)",
           "The runner never stops a process of an earlier run on this Mac: an earlier run's folder goes only "
           "when nothing of its run is shown running, and the approved run stops before it builds otherwise"],
    "notification": ["Notifications of the sample appear and play their sound; the sample's notifications are "
                     "removed and its schedule cancelled",
                     "Finder comes to the front (your Finder windows and file names may show)",
                     "If another app's notification arrives between the runner's last look at Notification Center "
                     "and its click (a race of unbounded length), the click can reach that notification and open "
                     "that app, and the runner may not notice. This is why no UI test runs on this Mac (D-21 "
                     "revised 2026-11-28); the line stays for the record"],
    "settings": ["System Settings opens at the Notifications pane and is closed if it was not open before"],
    "badge": ["The Dock badge of the sample is set to 1 and back to 0"],
    "clipboard": ["The general pasteboard is overwritten with test strings and is not restored (its old "
                  "contents are never read)"],
    "sharepicker": ["The share picker opens over the sample and shows the services; only Escape is pressed"],
    "panels": ["Open and save panels open (first in the folder they used last, showing its file names), then "
               "move to the test folder under /private/tmp"],
    "coldstart": ["The sample is quit and launched again from its notification"],
}
# What a plan of this Mac without a UI test (every plan of this Mac since D-21 was revised on 2026-11-28) does
# and needs: only the library's audited unit suites are built and run (runner review v7: Claude C-2).
UNIT_ONLY_HAPPENINGS = [
    "Only the audited unit suites of MacLibrary are built (Xcode 26.6, the project's automatic signing) and run; "
    "no UI test runs, no app of the sample is built, launched or registered with LaunchServices (D-21 revised "
    "2026-11-28)",
    "The runner keeps its DerivedData and result bundles in a private temporary folder (xcodebuild's TMPDIR too) "
    "and deletes it at the end when nothing of the run is shown running; the run counts the new names in $TMPDIR "
    "before and after",
    "Every run of the runner, this --dry-run too, first removes the runner's own private temporary folders that an "
    "earlier run killed without its cleanup left behind (their owner is no longer running)",
    "The runner never stops a process of an earlier run on this Mac: an earlier run's folder goes only when nothing "
    "of its run is shown running, and the approved run stops before it builds otherwise",
]
UNIT_ONLY_PREPARATIONS = ["Keep the Mac awake and connected to power for the build and the unit tests"]
PREPARATIONS = {
    None: ["Unlock the Mac, keep it awake (no screen lock or screen saver) and connected to power",
           "Close or move private windows to another Space",
           "Grant the accessibility and automation access the UI test runner asks for (U-31)"],
    "notification": ["Required: turn on a Focus that allows only MacLibraryExample (another app's notification "
                     "arriving right before a click could take it; 2026-11-28), and \"Allow notifications when "
                     "mirroring or sharing the display\" (U-20); turn it back afterwards",
                     "The sample's notifications must already be allowed (the run stops otherwise; U-7)"],
    "clipboard": ["Turn off Handoff and Universal Clipboard for the run (otherwise do not allow clipboard)"],
    "coldstart": ["No extra registered copies of the sample (the list below shows them; remove them yourself, "
                  "--allow-lsregister is not implemented)"],
}


def dry_run_text(plan, durations, now_text):
    """The lines --dry-run prints for the user: what runs and why others do not, what happens on this
    Mac, what to prepare and how long (6.5). Only values of 3.4."""
    lines = []
    allowed = plan["allow"]
    lines.append(f"[dry-run] this Mac, allowed categories: {','.join(allowed) or '(none)'}"
                 + (f", feature {plan['feature']}" if plan["feature"] else "")
                 + (f", qualification {plan['qualification']}" if plan["qualification"] else ""))
    lines.append(f"[dry-run] {len(plan['selected'])} UI tests to run, {len(plan['excluded'])} excluded")
    for inv in plan["invocations"]:
        for key in inv["expected"]:
            categories = plan["declarations"][key]
            label = " (watch)" if inv["stage"] == "watch" else ""
            lines.append(f"  RUN     {key}  [{','.join(categories) or '-'}]{label}")
    for entry in plan["excluded"]:
        lines.append(f"  EXCLUDE {key_from_enumeration_id(entry['id'])}  [{','.join(entry['categories']) or '-'}] "
                     f"{entry['reason']}")
    units = [n for u in plan["unitInvocations"] for n in u["onlyTesting"]]
    lines.append(f"[dry-run] unit tests (U-29): {len(units)} suites named" if units else
                 "[dry-run] unit tests (U-29): none" + (" (the audit is expired or not reviewed)"
                                                         if plan["unitExcluded"] else ""))
    for name in units:
        lines.append(f"  UNIT    {name}")
    used = set(c for i in plan["selected"] for c in plan["declarations"][key_from_enumeration_id(i)])
    ui = bool(plan["selected"])
    lines.append("[dry-run] what happens on this Mac:")
    happenings = [t for c in [None] + [c for c in CATEGORIES if c in used] for t in HAPPENINGS.get(c, [])] \
        if ui else UNIT_ONLY_HAPPENINGS
    for text in happenings:
        lines.append(f"  - {text}")
    if "panels" in used:
        lines.append("  - The runner makes and deletes the test folder /private/tmp/ntk-uitest-<run id>")
    lines.append("[dry-run] what to prepare:")
    preparations = [t for c in [None] + [c for c in CATEGORIES if c in used] for t in PREPARATIONS.get(c, [])] \
        if ui else UNIT_ONLY_PREPARATIONS
    for text in preparations:
        lines.append(f"  - {text}")
    if plan["lsregister"]:
        lines.append(f"[dry-run] extra registered copies of the sample or the runner: {len(plan['lsregister'])}")
        for copy in plan["lsregister"]:
            lines.append(f"  COPY    {copy['mark']} ({copy['place']})")
        lines.append("  (to see them yourself: lsregister -dump | grep -B2 -A2 " + SAMPLE_BUNDLE_ID + ")")
    if plan["stale"]:
        stay = [e for e in plan["stale"] if isinstance(e, dict) and e.get("state") != "removable"]
        lines.append(f"[dry-run] stopped runs left {len(plan['stale'])} folder(s); the approved run removes those "
                     "where nothing of their run runs, with their registrations and fixtures. The runner never stops "
                     "a process of an earlier run on this Mac")
        for entry in stay:
            lines.append(f"  STALE   {entry.get('state')}")
        if stay:
            lines.append("  (quit what still runs of them, or restart the Mac, before the approved run: "
                         "it stops before it builds while any of them stays)")
    unchecked = sorted(k for k, v in plan.get("prerequisites", {}).items() if not v)
    if unchecked:
        lines.append(f"[dry-run] NOT READY: checks in the VM that must come first are not recorded ({', '.join(unchecked)}); "
                     "an approval of this list is refused until they are")
    keys = [k for inv in plan["invocations"] for k in inv["expected"]]
    seconds = estimate_seconds(keys, durations, calls=len(plan["invocations"])) + 300 + 120 * bool(units)
    lines.append(f"[dry-run] time: about {max(1, round(seconds / 60))} minutes (a build of about 5 minutes "
                 f"included; from the baseline's times), planned at {now_text}")
    return lines


# --- Command line -----------------------------------------------------------------------------

def _read(path):
    return pathlib.Path(path).read_text(encoding="utf-8")


def _write_json(path, value):
    pathlib.Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


_PATH_START = re.compile(r"(^|[^A-Za-z0-9._-])(/|~/)")
WITHHELD = "NTK-RUNNER:withheld (a message that named a place was not shown)"


def public_message(text):
    """A message as it may be shown (review v3: Codex A-5). The runner's messages are built from fixed
    words, counts and public names, never places; a message that still holds anything that starts like an
    absolute path is not shown at all, only the fixed code `WITHHELD` (nothing of it is cut out and kept,
    so no part of a place, a name with spaces say, can come through)."""
    text = str(text)
    return WITHHELD if _PATH_START.search(text) else text


def _say(text):
    print(public_message(text))


def _fail(message, code=1):
    print(f"Error: {public_message(message)}", file=sys.stderr)
    return code


def _vocabulary(tests_dir):
    return step_vocabulary(_read(pathlib.Path(tests_dir) / STEP_CODE_FILE))


def cmd_check_sources(args):
    problems = check_test_folder(args.tests_dir, _read(args.pbxproj))
    problems += frozen_file_problems(args.tests_dir)
    for problem in problems:
        _say(f"  FAIL {problem}")
    if problems:
        return _fail(f"{len(problems)} closed source rule violation(s) (design 6.1)")
    print("[sources] the closed source rules pass (design 6.1)")
    return 0


def cmd_hashes(args):
    for relative in sorted(TRUSTED_FILES):
        print(f'    "{relative}": "{file_sha256(pathlib.Path(args.tests_dir) / relative)}",')
    for relative in sorted(FROZEN_FILES):
        print(f'    "{relative}": "{file_sha256(pathlib.Path(args.tests_dir) / relative)}",')
    return 0


def _ps_text(source):
    """`ps -axo args=` comes on stdin (`-`), never through a file: the whole process list of this Mac is
    not written anywhere (Codex A-9, Claude A-2)."""
    if source != "-":
        raise RunnerError("the process list is read from stdin only")
    return sys.stdin.read()


def cmd_tart_check(args):
    """Before every command sent to the VM: the VM still runs with --no-clipboard and without a shared
    folder (Claude B-2: it may have been started again with other arguments)."""
    problems = tart_run_problems(_ps_text(args.ps), args.vm)
    if problems:
        return _fail("the VM's tart run arguments changed: " + "; ".join(problems))
    return 0


def cmd_vm_qualify(args):
    facts = json.loads(_read(args.facts))
    facts["tartProblems"] = tart_run_problems(_ps_text(args.ps), args.vm)
    items = vm_qualification(facts, args.where)
    failed = [name for name, ok in items if not ok]
    language = vm_language_problem(facts, args.qualification)
    for name, ok in items:
        print(f"  {'pass' if ok else 'FAIL'} {name}")
    result = {"provenance": VM_PROFILES[args.where]["provenance"], "items": {name: ok for name, ok in items}}
    _write_json(args.out, result)
    pathlib.Path(args.uuid_out).write_text(f"{facts.get('platformUUID', '')}\t{facts.get('vmBoottime', '')}\t{facts.get('bootSession', '')}\n",
                                           encoding="utf-8")
    if failed:
        return _fail(f"the VM is not qualified ({', '.join(failed)}); not running there and not switching to this "
                     "Mac (design 6.3 step 0)")
    if language:
        return _fail(language)
    print(f"[vm] qualified ({args.where}: {VM_PROFILES[args.where]['provenance']}; {len(items)} items)")
    return 0


def _audit_for(repo, where, unit_keys=None):
    if where != "mac":
        return None
    audit_path = pathlib.Path(repo) / AUDIT_FILE
    if not audit_path.is_file():
        return {"suites": [], "expired": True, "hash": None, "problems": ["no audit table"]}
    audit = json.loads(_read(audit_path))
    tests_root = pathlib.Path(repo) / "mac/MacLibrary/MacLibraryTests"
    texts = {}
    for entry in audit.get("suites", []):
        file = entry.get("file")
        path = tests_root / str(file)
        if file and path.is_file() and not path.is_symlink():
            texts[file] = _read(path)
    helpers = {p.relative_to(tests_root).as_posix(): _read(p) for p in sorted(tests_root.glob(AUDIT_HELPER_GLOB))}
    return audit_state(audit, tree_hash(repo, AUDIT_TREE_PATHS), texts, helpers,
                       enumerated_suites(unit_keys, LIBRARY_UNIT_TARGET) if unit_keys is not None else None)


def _durations(baseline_dir, os_version, where):
    for name in ([baseline_name(where, os_version)] if os_version else []) + [baseline_name("vm", VM_OS[0])]:
        path = pathlib.Path(baseline_dir) / name
        if path.is_file():
            data = json.loads(_read(path))
            return dict(data.get("seconds", {}))  # keyed `<Class>/<method>`, as the plan's `expected`
    return {}


def cmd_preflight(args):
    identifiers = parse_enumeration(_read(args.enumeration))
    declarations_path = pathlib.Path(args.tests_dir) / DECLARATIONS_FILE
    declarations = parse_declarations(_read(declarations_path))
    problems = check_enumeration(identifiers, declarations)
    for problem in problems:
        _say(f"  FAIL {problem}")
    if problems:
        return _fail(f"{len(problems)} problem(s) between the enumeration and the declarations (design 6.3 step 3)")
    print(f"[enumeration] {len(identifiers)} UI tests match {DECLARATIONS_FILE} exactly")
    changes = trusted_part_changes(args.tests_dir)
    for relative, pinned, actual in changes:
        print(f"Warning: the trusted part changed: {relative}", file=sys.stderr)
    if args.where == "mac" and args.runner_files and json.loads(_read(args.runner_files)) != runner_file_hashes(args.repo):
        return _fail("the runner changed after its copy was handed to the VM; run again")
    allowed = [c for c in (args.allow or "").split(",") if c]
    unit_text = _read(args.unit_enumeration) if args.unit_enumeration else None
    if unit_text is None and (CURRENT_PROFILE == "sample" or args.unit == "1"):
        return _fail("--unit-enumeration is required for the sample's run")
    audit = _audit_for(args.repo, args.where,
                       parse_unit_enumeration(unit_text, (LIBRARY_UNIT_TARGET,)) if unit_text else [])
    if audit:
        for problem in audit["problems"]:
            print(f"[audit] {problem}")
    plan = make_plan(args.where, identifiers, declarations, allowed, parse_features(args.feature), args.os_major, args.head,
                     args.mac_tree, changes, args.unit == "1", audit, args.name_each_test,
                     runner_file_hashes(args.repo) if args.where == "mac" else
                     (json.loads(_read(args.runner_files)) if args.runner_files else None), args.qualification or None,
                     declarations_hash=file_sha256(declarations_path),
                     lsregister=json.loads(_read(args.lsregister)) if args.lsregister else None,
                     stale=json.loads(_read(args.stale)) if args.stale else None,
                     unit_keys=parse_unit_enumeration(_read(args.enumeration), (EXAMPLE_UNIT_TARGET,)) +
                     (parse_unit_enumeration(unit_text, (LIBRARY_UNIT_TARGET,)) if unit_text else []),
                     environment={"osVersion": args.os_version, "osBuild": args.os_build, "xcode": args.xcode},
                     baseline=args.baseline, prerequisites=prerequisite_status(args.repo))
    _write_json(args.plan, plan)
    if is_vm(args.where):
        print(f"[select] {args.where}: {len(plan['selected'])} UI tests to run, {len(plan['excluded'])} excluded, "
              f"{len(plan['invocations'])} xcodebuild calls")
        for entry in plan["excluded"]:
            print(f"  EXCLUDE {key_from_enumeration_id(entry['id'])} {entry['reason']}")
        return 0
    durations = _durations(args.baseline_dir, args.os_version, "mac")
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes")
    for line in dry_run_text(plan, durations, now):
        print(line)
    if changes and args.dry_run:
        print("[dry-run] THE TRUSTED PART CHANGED: this list cannot run on this Mac until its hashes are pinned "
              "after a review by another model")
    if args.dry_run:
        approval = make_approval(plan)
        _write_json(args.approval_out, approval)
        print(f"[dry-run] approval ID {approval['approvalId']}")
        for problem in git_runner_file_changes(args.repo):
            print(f"[dry-run] {problem.upper()}: the run will refuse until the runner is committed")
        dirty = git_mac_changes(args.repo)
        if dirty:
            print(f"[dry-run] UNCOMMITTED CHANGES UNDER mac/ ({len(dirty)}): the run will refuse until they are "
                  "committed")
        print("[dry-run] show the list above to the user; after approval run again with --approved <that file>")
    return 0


def git_mac_changes(repo):
    finished = subprocess.run(["git", "-C", str(repo), "status", "--porcelain=v1", "-uall", "--", "mac"],
                              capture_output=True, text=True)
    if finished.returncode != 0:
        raise RunnerError("git status failed")
    return uncommitted_mac_changes(finished.stdout)


def git_runner_file_changes(repo):
    """The runner's files that are not committed as they are (iOS 0d R-18)."""
    problems = []
    for relative in RUNNER_FILES:
        tracked = subprocess.run(["git", "-C", str(repo), "ls-files", "--error-unmatch", "--", relative],
                                 capture_output=True, text=True)
        if tracked.returncode != 0:
            problems.append(f"{relative} is not committed")
            continue
        status = subprocess.run(["git", "-C", str(repo), "status", "--porcelain=v1", "--", relative],
                                capture_output=True, text=True)
        if status.returncode != 0 or status.stdout.strip():
            problems.append(f"{relative} differs from the commit")
    return problems


def runner_problems(plan, repo):
    problems = git_runner_file_changes(repo)
    if not plan.get("runnerFiles") or runner_file_hashes(repo) != plan["runnerFiles"]:
        problems.append("the runner files differ from the ones the approved plan was made with")
    return problems


def tree_problems(plan, repo, head):
    problems = []
    if head != plan["head"]:
        problems.append("HEAD differs from the enumeration's")
    if tree_hash(repo, ["mac"]) != plan["macTree"]:
        problems.append("mac/ changed after the enumeration")
    dirty = git_mac_changes(repo)
    if dirty:
        problems.append(f"uncommitted changes under mac/ ({len(dirty)})")
    return problems


def gate_problems(plan, approval, repo, head, ledger):
    """Before every xcodebuild on this Mac: the approved plan unchanged (digest), its ID consumed,
    the runner committed and unchanged, the tree as enumerated (iOS 0d R-18, R-19)."""
    problems = []
    if plan.get("where") != "mac" or not isinstance(approval, dict):
        return ["not an approved plan for this Mac"]
    if plan_digest(plan) != approval.get("planDigest"):
        problems.append("the plan differs from the approved one")
    try:
        consumed = approval.get("approvalId") in ledger_ids(pathlib.Path(ledger).read_text(encoding="utf-8"))
    except (OSError, RunnerError):
        consumed = False
    if not consumed:
        problems.append("the approval was not consumed in the ledger")
    problems += runner_problems(plan, repo)
    if approval.get("runnerFiles") != plan.get("runnerFiles"):
        problems.append("the approval names other runner files")
    return problems + tree_problems(plan, repo, head)


def _head(repo):
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def cmd_approve(args):
    plan = _load_plan(args.plan)
    try:
        approval = json.loads(_read(args.approved))
    except (OSError, ValueError):
        return _fail("cannot read the approval file")
    problems = approval_problems(approval, plan)
    problems += tree_problems(plan, args.repo, _head(args.repo))
    problems += runner_problems(plan, args.repo)
    for problem in problems:
        _say(f"  FAIL {problem}")
    if problems:
        return _fail("the approval does not match this run; run --dry-run and ask the user again")
    ledger = pathlib.Path(args.ledger_for_self_test) if args.ledger_for_self_test else DEFAULT_LEDGER
    try:
        consume_approval(ledger, approval["approvalId"])
    except RunnerError as e:
        return _fail(str(e))
    print(f"[approval] {approval['approvalId']} matches and is now consumed")
    return 0


def cmd_gate(args):
    plan = _load_plan(args.plan)
    approval = json.loads(_read(args.approved))
    ledger = pathlib.Path(args.ledger_for_self_test) if args.ledger_for_self_test else DEFAULT_LEDGER
    problems = gate_problems(plan, approval, args.repo, _head(args.repo), ledger)
    for problem in problems:
        print(public_message(f"  FAIL {problem}"), file=sys.stderr)
    if problems:
        return _fail("not running on this Mac: the approved plan, the runner or the tree changed", 97)
    return 0


def cmd_invocations(args):
    plan = _load_plan(args.plan)
    for inv in plan["invocations"]:
        print(f"{inv['index']}\t{inv['stage']}\t{inv['name']}\t{inv['timeout']}\t{','.join(inv['prepare']) or '-'}\t"
              f"{','.join(inv['after']) or '-'}\t{inv['class']}")
    return 0


def cmd_only_testing(args):
    plan = _load_plan(args.plan)
    if args.unit is not None:
        for argument in unit_only_testing_arguments(plan, args.unit):
            print(argument)
        return 0
    invocation = plan["invocations"][args.index]
    if plan["where"] == "mac":
        problems = mac_selection_leaks(invocation["onlyTesting"], plan["allow"])
        if problems:
            return _fail("; ".join(problems), 97)
    for argument in only_testing_arguments(invocation):
        print(argument)
    return 0


def cmd_record(args):
    plan = _load_plan(args.plan)
    invocation = plan["invocations"][args.index]
    tests_text = _read(args.tests_json) if args.tests_json and pathlib.Path(args.tests_json).is_file() else None
    summary_text = _read(args.summary_json) if args.summary_json and pathlib.Path(args.summary_json).is_file() else None
    records, stop = record_invocation(invocation, tests_text, summary_text, args.exit_code, args.timed_out == "1",
                                      _vocabulary(args.tests_dir))
    for record in records:
        record["invocation"] = re.sub(r"[^A-Za-z0-9_/]", "_", invocation["name"])
        print(json.dumps(public_record(record), ensure_ascii=False))
    return 3 if stop and plan["where"] == "mac" else 0


def cmd_unit_record(args):
    plan = _load_plan(args.plan)
    invocation = plan["unitInvocations"][args.index]
    tests_text = _read(args.tests_json) if pathlib.Path(args.tests_json).is_file() else None
    summary_text = _read(args.summary_json) if args.summary_json and pathlib.Path(args.summary_json).is_file() else None
    if summary_text is None and tests_text is not None:
        summary_text = "{}"  # a missing summary is a problem, not a pass
    for record in unit_records(invocation["target"], tests_text, args.exit_code, _vocabulary(args.tests_dir),
                               invocation["expected"], summary_text):
        print(json.dumps(record, ensure_ascii=False))
    return 0


def cmd_check_call(args):
    """Right before an xcodebuild on this Mac: the call's own paths and names (call_problems)."""
    plan = _load_plan(args.plan)
    if args.kind == "ui":
        expected = [a[len("-only-testing:"):] for a in only_testing_arguments(plan["invocations"][args.index])]
    elif args.kind == "unit":
        expected = [a[len("-only-testing:"):] for a in unit_only_testing_arguments(plan, args.index)]
    else:
        expected = []
    problems = call_problems(args.root, args.arguments, "build" if args.kind == "build" else "test", expected)
    problems += path_symlink_problems(args.root, args.arguments)
    if args.kind == "ui":
        problems += mac_selection_leaks(plan["invocations"][args.index]["onlyTesting"], plan["allow"])
    for problem in problems:
        print(public_message(f"  FAIL {problem}"), file=sys.stderr)
    return _fail("the xcodebuild call is not the planned one in the private folder", 97) if problems else 0


def cmd_not_run(args):
    """--from-index: that call and every later one (the normal run). --index: those calls only (the upgrade test's
    halves that 6.1 does not run, the later groups still running)."""
    plan = _load_plan(args.plan)
    if (args.from_index is None) == (not args.index):
        return _fail("not-run takes either --from-index or --index")
    if args.index:
        rest = [inv for inv in plan["invocations"] if inv["index"] in args.index]
        if len(rest) != len(set(args.index)):
            return _fail("not-run --index names a call outside the plan")
    else:
        rest = [inv for inv in plan["invocations"] if inv["index"] >= args.from_index]
    for record in not_run_records(rest, args.kind):
        print(json.dumps(record, ensure_ascii=False))
    return 0


def cmd_accept(args):
    """Re-checks the records that came back from the VM (or a run on this Mac) against 3.4 before they
    are kept: a line that is not a public record stops the run."""
    count = 0
    with open(args.results, "a", encoding="utf-8") as out:
        for line in sys.stdin:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                record = public_record(json.loads(line))
            except (ValueError, RunnerError) as e:
                return _fail(f"a result line outside 3.4 was refused ({e})", 3)
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
            if record["result"] != "passed":
                codes = " ".join(record.get("codes", []))
                print(f"  {record.get('kind', record['result']).upper()} {record['test']} {codes}".rstrip())
    print(f"  {count} result(s)")
    return 0


def expected_rows(row_sources):
    """The C ABI's UI test app (capi profile): the identifier of every row of its `<Feature>Rows.swift` files
    (`("dialog.<row>", "<title>", <action>)`), each once."""
    rows = []
    for name, text in sorted(row_sources.items()):
        found = re.findall(r'^\s*\("((?:dialog|notification|share|clipboard)\.[A-Za-z0-9]+)", "', text, re.M)
        if not found:
            raise RunnerError(f"no rows in {name}")
        rows += found
    if duplicates(rows):
        raise RunnerError(f"rows repeated: {duplicates(rows)}")
    return rows


def cmd_coverage(args):
    plan = _load_plan(args.plan)
    sample = pathlib.Path(args.sample_dir)
    if COVERAGE_KIND == "rows":
        buttons = expected_rows({p.name: _read(p) for p in sorted(sample.glob("*Rows.swift"))})
    else:
        buttons = expected_buttons({"dialog": _read(sample / "DialogSampleView.swift"),
                                    "notification": _read(sample / "NotificationSampleView.swift"),
                                    "share": _read(sample / "ShareSampleView.swift")})
    keys = [k for inv in plan["invocations"] for k in inv["expected"] if class_of(k) not in NO_SAMPLE_CLASSES]
    merged = []
    for manifest in sorted(pathlib.Path(args.attachments_root).glob("*/manifest.json")):
        for entry in json.loads(_read(manifest)):
            for attachment in entry.get("attachments", []):
                attachment["exportedFileName"] = str(manifest.parent.name + "/" + attachment["exportedFileName"])
            merged.append(entry)
    problems = coverage_problems(merged, args.attachments_root, keys, buttons)
    record = {"test": f"{UI_TARGET}#buttonCoverage", "result": "failed" if problems else "passed",
              "codes": ["NTK-RUNNER:buttonCoverage"] if problems else []}
    print(json.dumps(public_record(record)))
    for problem in problems:
        print(f"  coverage: {problem}", file=sys.stderr)
    return 0


def cmd_check_build(args):
    """The built bundle: its copy of the declarations, its Info.plist, and the tests its binary holds
    against the VM's enumeration (pillar 2 (5); in the VM too, as a check of the reading)."""
    products = pathlib.Path(args.products)
    bundles = [str(p) for p in products.rglob(f"{UI_TARGET}.xctest/Contents/Resources/DeviceRequirements.json")]
    problems = bundle_declaration_problems(pathlib.Path(args.tests_dir) / DECLARATIONS_FILE, bundles)
    infos = [str(p) for p in products.rglob(f"{UI_TARGET}.xctest/Contents/Info.plist")]
    if not infos:
        problems.append(f"no Info.plist in the built {UI_TARGET}.xctest")
    problems += bundle_info_plist_problems(infos)
    identifiers = parse_enumeration(_read(args.enumeration))
    keys = binary_test_keys(parse_otool_classes(_read(args.otool_objc), _read(args.otool_load)))
    problems += binary_inventory_problems(keys, identifiers)
    for problem in problems:
        _say(f"  FAIL {problem}")
    if problems:
        return _fail("the built tests do not match the enumeration (design 6.3)")
    print(f"[binary] the built bundle has the {len(keys)} enumerated tests and the same declarations")
    return 0


def cmd_fixture_manifest(args):
    print(json.dumps(fixture_manifest(args.dir), sort_keys=True))
    return 0


def cmd_fixture_compare(args):
    problems = fixture_problems(json.loads(_read(args.before)), json.loads(_read(args.after)))
    record = {"test": f"{UI_TARGET}#fixture", "result": "failed" if problems else "passed",
              "codes": ["NTK-RUNNER:fixture"] if problems else []}
    print(json.dumps(public_record(record)))
    return 0


def notification_restart_classes():
    """The classes after whose failed call the VM restarts Notification Center (6b): the profile's notification classes
    and its permission class (the sample's four, the C ABI's three; TB-6 review v1 B-2)."""
    return set(NOTIFICATION_CLASSES) | ({PERMISSION_CLASS} if PERMISSION_CLASS else set())


def cmd_notification_class(args):
    """Exit 0 when `--class` is one of `notification_restart_classes()` of the profile, 1 otherwise."""
    return 0 if args.cls in notification_restart_classes() else 1


def cmd_copy_mark(args):
    print(copy_mark(args.app))
    return 0


def cmd_lsregister(args):
    copies = lsregister_copies(_read(args.dump), (SAMPLE_BUNDLE_ID, RUNNER_BUNDLE_ID), args.run_root,
                               args.repo_root, args.derived_root)
    if args.paths:
        for copy in copies:
            print(copy["path"])
    else:
        _write_json(args.out, [{"mark": c["mark"], "place": c["place"]} for c in copies])
        print(f"[lsregister] {len(copies)} extra registered copies of the sample or the runner")
    return 0


class LibProc:
    """The process table through libproc (read only; review v6: Claude A-1). No `ps`: a listing tool would be
    in its own list, gone (and its executable unreadable) by the time it is looked at."""
    SHORT_INFO, BSD_INFO, ZOMBIE, ESRCH = 13, 3, 5, 3

    def __init__(self):
        import ctypes

        class Short(ctypes.Structure):  # struct proc_bsdshortinfo
            _fields_ = [("pid", ctypes.c_uint32), ("ppid", ctypes.c_uint32), ("pgid", ctypes.c_uint32),
                        ("status", ctypes.c_uint32), ("comm", ctypes.c_char * 16), ("flags", ctypes.c_uint32),
                        ("uid", ctypes.c_uint32), ("gid", ctypes.c_uint32), ("ruid", ctypes.c_uint32),
                        ("rgid", ctypes.c_uint32), ("svuid", ctypes.c_uint32), ("svgid", ctypes.c_uint32),
                        ("rfu", ctypes.c_uint32)]

        class Bsd(ctypes.Structure):  # struct proc_bsdinfo (the start time; this user's processes only)
            _fields_ = [("flags", ctypes.c_uint32), ("status", ctypes.c_uint32), ("xstatus", ctypes.c_uint32),
                        ("pid", ctypes.c_uint32), ("ppid", ctypes.c_uint32), ("uid", ctypes.c_uint32),
                        ("gid", ctypes.c_uint32), ("ruid", ctypes.c_uint32), ("rgid", ctypes.c_uint32),
                        ("svuid", ctypes.c_uint32), ("svgid", ctypes.c_uint32), ("rfu", ctypes.c_uint32),
                        ("comm", ctypes.c_char * 16), ("name", ctypes.c_char * 32), ("nfiles", ctypes.c_uint32),
                        ("pgid", ctypes.c_uint32), ("pjobc", ctypes.c_uint32), ("tdev", ctypes.c_uint32),
                        ("tpgid", ctypes.c_uint32), ("nice", ctypes.c_int32), ("start_sec", ctypes.c_uint64),
                        ("start_usec", ctypes.c_uint64)]

        self.ctypes, self.Short, self.Bsd = ctypes, Short, Bsd
        self.lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)

    def pids(self):
        ctypes = self.ctypes
        size = self.lib.proc_listallpids(None, 0)
        if size <= 0:
            return None
        buf = (ctypes.c_int * (size + 256))()
        n = self.lib.proc_listallpids(buf, ctypes.sizeof(buf))
        return [buf[i] for i in range(n)] if n > 0 else None

    def short(self, pid):
        """(pid, ppid, pgid, uid, zombie), "gone", or None (cannot be read)."""
        info = self.Short()
        if self.lib.proc_pidinfo(pid, self.SHORT_INFO, 0, self.ctypes.byref(info), self.ctypes.sizeof(info)) \
                == self.ctypes.sizeof(info):
            return {"pid": info.pid, "ppid": info.ppid, "pgid": info.pgid, "uid": info.uid,
                    "zombie": info.status == self.ZOMBIE}
        return "gone" if self.ctypes.get_errno() == self.ESRCH else None

    def start(self, pid):
        info = self.Bsd()
        if self.lib.proc_pidinfo(pid, self.BSD_INFO, 0, self.ctypes.byref(info), self.ctypes.sizeof(info)) \
                == self.ctypes.sizeof(info):
            return info.start_sec + info.start_usec / 1e6
        return None

    def path(self, pid):
        buf = self.ctypes.create_string_buffer(4096)
        if self.lib.proc_pidpath(pid, buf, 4096) > 0:
            return os.path.realpath(buf.value.decode(errors="replace"))
        return None


def _processes(lib=None):
    """[{"pid", "pgid", "ppid", "uid", "zombie", "start", "exe"}] of this Mac, read only. A table that cannot be
    read is an error, never an empty list (review v5: Codex A-1). `start` (seconds, with the microseconds) is
    read for this user's processes only (None for others). A process whose executable cannot be read is looked
    at once more: one that ended meanwhile is left out, so only one still there counts (review v6: Claude
    A-1)."""
    lib = lib or LibProc()
    pids = lib.pids()
    if not pids:
        raise RunnerError("the process list could not be read")
    me = os.getuid()
    processes = []
    for pid in pids:
        info = lib.short(pid)
        if info == "gone":
            continue
        if info is None:
            raise RunnerError("the process list could not be read")
        info["start"] = lib.start(pid) if info["uid"] == me else None
        info["exe"] = lib.path(pid)
        processes.append(info)
    for info in [p for p in processes if p["exe"] is None]:
        again = lib.short(info["pid"])
        if again == "gone" or (isinstance(again, dict) and info["uid"] == me and lib.start(info["pid"]) != info["start"]):
            processes.remove(info)
        else:
            info["exe"] = lib.path(info["pid"])
    return processes


def cmd_approval_stale(args):
    """The stopped runs an approval lists, for the approved run's plan (review v3: Codex B-5). The approval
    file is the user's, at a place of theirs: any failure to read it is a fixed message, never its place or
    a traceback (review v4: Codex A-1)."""
    try:
        approval = json.loads(_read(args.approved))
        stale = approval.get("stale") if isinstance(approval, dict) else None
    except (OSError, ValueError, UnicodeDecodeError):
        return _fail("the approval file could not be read as an approval list")
    if stale is not None and not isinstance(stale, list):
        return _fail("the approval file could not be read as an approval list")
    _write_json(args.out, stale)
    return 0


def tmp_new_names(before, after):
    """The names in $TMPDIR that a run added, its own folders aside (counted, never listed)."""
    return sorted(n for n in set(after) - set(before)
                  if not n.startswith((RUN_FOLDER_PREFIX, PRIVATE_PREFIX, STAGING_PREFIX)))


def cmd_tmp_names(args):
    """Names only, never contents. `--out`: the names before the run (written into the private folder).
    `--compare`: how many new names the run left (review v3: Claude B-1)."""
    names = sorted(os.listdir(args.dir))
    if args.out:
        _write_json(args.out, names)
        return 0
    added = tmp_new_names(json.loads(_read(args.compare)), names)
    print(f"[tmp] {len(added)} new name(s) in $TMPDIR during the run" + (" (look at them before the next run)" if added else ""))
    return 0


def _boottime():
    out = subprocess.run(["/usr/sbin/sysctl", "-n", "kern.boottime"], capture_output=True, text=True).stdout
    m = re.search(r"sec = (\d+)", out)
    if not m:
        raise RunnerError("cannot read kern.boottime")
    return int(m.group(1))


def record_writer(marker, entry, role):
    """The marker with this writer recorded: its identity and its group (kept with every group the run made
    before), and no longer `launching` (review v4: Codex A-2)."""
    marker = dict(marker)
    marker["writers"] = list(marker.get("writers", [])) + [
        {"role": role, "pid": entry["pid"], "start": entry["start"], "exe": entry["exe"], "pgid": entry["pgid"]}]
    marker["groups"] = sorted(set(marker.get("groups") or []) | {entry["pgid"]})  # every group (review v5: Codex A-2)
    marker["pgid"] = entry["pgid"]
    marker.pop("launching", None)
    return marker


def cmd_marker(args):
    """Writes or extends the run folder's marker: the run, this boot, and each writer's PID, start time,
    real executable and group (the stopped run's cleanup, 6.3 the Mac step 4). A writer is recorded only
    once its executable is the Xcode the runner calls (Claude B-4); otherwise this fails (exit 1) and the
    caller stops the run."""
    path = pathlib.Path(args.root) / MARKER_NAME
    if args.launching:
        # Written before an xcodebuild starts; only recording it clears this. A folder whose marker still
        # says so is followed by the number in its pid file, and stays while that number or its group runs, or
        # when the file holds no number (review v4: Codex A-2; v5: Claude C-3).
        marker = json.loads(_read(path))
        marker["launching"] = True
    elif args.pid is None:
        marker = {"schema": 1, "runId": args.run_id, "boottime": _boottime(), "created": time.time(),
                  "root": os.path.realpath(args.root), "writers": [], "pgid": None}
    else:
        marker = json.loads(_read(path))
        entry = None
        for _ in range(100):
            entry = writer_entry(args.pid, _processes(), args.expect_under)
            if entry:
                break
            time.sleep(0.1)
        if entry is None:
            return _fail("the writer could not be recorded (not running, or not the expected Xcode)")
        marker = record_writer(marker, entry, args.role)
    tmp = path.with_suffix(".tmp")
    _write_json(tmp, marker)
    os.replace(tmp, path)
    return 0


def _tool_roots():
    return [str(p) + "/Contents" for p in pathlib.Path("/Applications").glob("Xcode*.app")]


def _run_folders(scan_root, current_root):
    folders = []
    for folder in sorted(pathlib.Path(scan_root).glob(RUN_FOLDER_PREFIX + "*")):
        if folder.is_symlink() or not folder.is_dir() or folder.stat().st_uid != os.getuid():
            continue
        if current_root and os.path.realpath(folder) == os.path.realpath(current_root):
            continue
        folders.append(str(folder))
    return folders


def _read_marker(folder):
    return json.loads(_read(pathlib.Path(folder) / MARKER_NAME))


STALE_HINT = ("look for folders whose names start with `ntk-test-mac.` in your temporary folder ($TMPDIR); "
              "each holds ntk-run-marker.json. The runner never stops a process of a run on this Mac after its own "
              "supervisor ended: quit what still runs, or restart the Mac, and the next run removes the folder. "
              "In Activity Monitor (review v6: Claude C-2): xcodebuild = a process named xcodebuild; tool = "
              "xctest, XCTestAgent, testmanagerd or another process from Xcode; group = another process xcodebuild "
              "started (Show Process Group); sample = MacLibraryExample or MacLibraryExampleUITests-Runner; "
              "unknown = a process of yours that started during the run and whose program cannot be read")


def _mark(text):
    return sha256_bytes(str(text).encode())[:12]


def stale_entry(folder, state):
    """What --dry-run shows and the approval holds about one previous run folder: an opaque mark of its
    real path and what of it still runs (counts by kind) or why it cannot be cleaned. Never its place."""
    return {"folder": _mark(os.path.realpath(folder)), "state": state}


def stale_state(folder, port, tool_roots, read_marker):
    """removable, or NTK-STALE:alive / NTK-STALE:refused with the reason (review v5: a previous run is never
    stopped on this Mac; what runs is shown and stopping it is the user's, a restart also ends it)."""
    try:
        marker = read_marker(folder)
    except (OSError, ValueError):
        return "NTK-STALE:refused the run folder has no readable marker"
    if not isinstance(marker, dict):
        return "NTK-STALE:refused the run folder has no readable marker"
    try:
        state = run_processes(marker, port.boottime(), port.processes(), tool_roots, folder, port.uid(),
                              launched_pid(folder))
    except RunnerError:
        return "NTK-STALE:refused the process list could not be read"
    if state["refuse"]:
        return f"NTK-STALE:refused {state['refuse']}"
    return describe_running(state["running"]) if state["running"] else "removable"


def stale_listing(folders, port, tool_roots, read_marker):
    return sorted((stale_entry(f, stale_state(f, port, tool_roots, read_marker)) for f in folders),
                  key=lambda e: e["folder"])


def cmd_stale(args):
    """Previous run folders of this Mac. `--list` writes what --dry-run shows (and the approval holds);
    `--clean` runs only with a consumed approval (the same gate as every xcodebuild) and removes each
    folder where nothing of its run runs, with its registrations and fixture. Nothing is signalled: a
    folder where something runs, or where that cannot be shown, stays, and the run stops before it builds
    (review v5). Exactly one of the two."""
    if args.list == args.clean:
        return _fail("give exactly one of --list and --clean")
    port = OsPort()
    tools = _tool_roots()
    folders = _run_folders(args.scan_root, args.current_root)
    if args.list:
        listing = stale_listing(folders, port, tools, _read_marker)
        _write_json(args.out, listing)
        for entry in listing:
            if entry["state"] != "removable":
                print(f"{entry['state']} (a stopped run)")
        return 0
    if not (args.plan and args.approved and args.repo):
        return _fail("--clean needs --plan, --approved and --repo")
    plan = _load_plan(args.plan)
    approval = json.loads(_read(args.approved))
    ledger = pathlib.Path(args.ledger_for_self_test) if args.ledger_for_self_test else DEFAULT_LEDGER
    if gate_problems(plan, approval, args.repo, _head(args.repo), ledger):
        return _fail("NTK-STALE:changed the approval or the plan differ; plan and ask again")
    lines, problem = clean_stale(folders, port, tools, _read_marker)
    for line in lines:
        print(line)
    return _fail(problem) if problem else 0


def clean_stale(folders, port, tool_roots, read_marker):
    """(lines to print, the reason the run stops or None): each earlier run folder where nothing of its run
    runs goes; any other stays, and then the run stops before it builds (review v5)."""
    lines, left = [], 0
    for folder in folders:
        problem = clean_run_folder(folder, port, tool_roots, read_marker)
        if problem:
            left += 1
            lines.append(f"{problem} (a stopped run; its folder stays)")
        else:
            lines.append("[stale] a stopped run's folder was removed")
    stop = (f"{left} stopped run folder(s) stay: quit what still runs of them or restart the Mac, then plan and ask "
            "again; " + STALE_HINT)
    return lines, stop if left else None


def current_run_problem(marker, approval, ledger_text):
    """The current run's folder is cleaned only as the run its approval made: the marker names that
    approval, and the approval was consumed (review v2: Codex A-3)."""
    if not isinstance(marker, dict) or not isinstance(approval, dict):
        return "no marker or no approval"
    if not APPROVAL_ID.match(str(marker.get("approvalId", ""))) or marker.get("approvalId") != approval.get("approvalId"):
        return "the marker does not name this run's approval"
    try:
        if marker["approvalId"] not in ledger_ids(ledger_text):
            return "the approval was not consumed"
    except RunnerError:
        return "the approval ledger cannot be read"
    return None


def cmd_stop_current(args):
    """The end of a run on this Mac: the folder must be the one the approval made (its marker names the
    consumed approval) and nothing of the run may run; then its registrations, fixture and folder are
    removed. Nothing is signalled here: the run's xcodebuilds were stopped by their own supervisor (perl,
    its unreaped child) before this; otherwise the folder stays and the run fails (Codex A-4, review v5)."""
    root = os.path.realpath(args.root)
    if not os.path.basename(root).startswith(RUN_FOLDER_PREFIX):
        return _fail("not a run folder")
    ledger = pathlib.Path(args.ledger_for_self_test) if args.ledger_for_self_test else DEFAULT_LEDGER
    try:
        marker = _read_marker(root)
        approval = json.loads(_read(pathlib.Path(root) / "approval.approved.json"))
        ledger_text = ledger.read_text(encoding="utf-8") if ledger.exists() else ""
    except (OSError, ValueError):
        return _fail("the run's private folder stays: no readable marker or approval; " + STALE_HINT)
    problem = current_run_problem(marker, approval, ledger_text)
    if problem:
        return _fail(f"the run's private folder stays ({problem}); " + STALE_HINT)
    problem = clean_run_folder(root, OsPort(), _tool_roots(), _read_marker)
    if problem:
        return _fail(f"the run's private folder stays: {problem}; " + STALE_HINT)
    return 0


def settle(read_marker, processes, tool_roots, boottime, clock, sleep, seconds, folder):
    """Waits up to `seconds` until nothing of the run's open xcodebuild groups runs. Returns (None, the groups
    now shown empty) or (the reason the run stops, None); a table that cannot be read stops it too (review
    v6: Claude B-1, Codex B-2)."""
    deadline = clock() + seconds
    while True:
        try:
            marker = read_marker(folder)
            problem = settle_problem(marker, processes(), tool_roots, boottime(), folder)
        except (OSError, ValueError, RunnerError):
            return "NTK-STALE:refused the marker or the process list could not be read", None
        if problem is None:
            return None, open_groups(marker)
        if clock() >= deadline:
            return f"{problem} of this run's xcodebuild after it ended; the run stops and its folder stays", None
        sleep(0.5)


def open_groups(marker):
    """The run's groups not yet shown empty."""
    closed = set(marker.get("closed") or [])
    groups = set(marker.get("groups") or []) | ({marker["pgid"]} if marker.get("pgid") is not None else set())
    groups |= {w["pgid"] for w in marker.get("writers", []) if isinstance(w, dict) and isinstance(w.get("pgid"), int)}
    return sorted(g for g in groups if g not in closed)


def cmd_settle(args):
    """After an xcodebuild of this Mac ended: settle, then the groups shown empty are written to the marker as
    closed, so a later process that takes such a number is never counted as this run's (review v6: Claude
    C-1). Otherwise the run stops with its folder kept (review v5: Codex A-2)."""
    root = os.path.realpath(args.root)
    problem, empty = settle(_read_marker, _processes, _tool_roots(), _boottime, time.time, time.sleep, args.seconds, root)
    if problem:
        return _fail(problem)
    path = pathlib.Path(root) / MARKER_NAME
    marker = _read_marker(root)
    marker["closed"] = sorted(set(marker.get("closed") or []) | set(empty))
    tmp = path.with_suffix(".tmp")
    _write_json(tmp, marker)
    os.replace(tmp, path)
    return 0


def group_left(pgid, processes):
    """How many processes (zombies aside) of that group are there."""
    return sum(1 for p in processes if p.get("pgid") == pgid and not p.get("zombie"))


def cmd_settle_report(args):
    """The VM's half of settle (review v6: Claude B-1, Codex B-2): after an xcodebuild there ended, waits up to
    --seconds for its group to be empty and only writes down what was left (the VM is cleaned anyway)."""
    started = time.time()
    deadline = started + args.seconds
    first = None
    while True:
        table = _processes()
        left = group_left(args.pgid, table)
        if first is None:
            first = sorted(os.path.basename(str(p.get("exe"))) for p in table
                           if p.get("pgid") == args.pgid and not p.get("zombie"))
        if left == 0 or time.time() >= deadline:
            break
        time.sleep(0.5)
    with open(args.log, "a", encoding="utf-8") as f:
        f.write(f"{left} {time.time() - started:.1f} {','.join(first) or '-'}\n")
    return 0


def cmd_settle_summary(args):
    try:
        rows = [line.split() for line in _read(args.log).splitlines() if line.strip()]
        counts = [int(r[0]) for r in rows]
        waits = [float(r[1]) for r in rows if len(r) > 1]
    except (OSError, ValueError):
        counts, waits = [], []
    left = [n for n in counts if n]
    print(f"NTK-VM settle calls={len(counts)} left-after-15s={len(left)} most={max(left) if left else 0} "
          f"longest-wait={max(waits) if waits else 0:.1f}s")
    return 0


STAGING_PREFIX = "ntk-test-mac-staging."


def make_run_folder(scan_root, run_id, approval_id, boottime, now, copies=None):
    """The private run folder, complete before it exists under its name (review v3: Codex B-3): a staging
    folder (another prefix) gets the marker naming the consumed approval, the copies of the plan and the
    approval (read only), and the folder for xcodebuild's TMPDIR; then one rename gives it the run-folder
    name. A run killed before the rename leaves only a staging folder, which `private --clean` removes."""
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}", run_id) or not APPROVAL_ID.match(approval_id):
        raise RunnerError("malformed run ID or approval ID")
    staging = os.path.realpath(tempfile.mkdtemp(prefix=STAGING_PREFIX, dir=scan_root))
    root = os.path.join(os.path.dirname(staging), RUN_FOLDER_PREFIX + os.path.basename(staging)[len(STAGING_PREFIX):])
    if os.path.lexists(root):
        raise RunnerError("the run folder name is taken")
    marker = {"schema": 1, "runId": run_id, "approvalId": approval_id, "boottime": boottime, "created": now,
              "root": root, "writers": [], "pgid": None}
    _write_json(pathlib.Path(staging) / MARKER_NAME, marker)
    os.mkdir(os.path.join(staging, "tmp"), 0o700)
    for name, source in (copies or {}).items():
        target = os.path.join(staging, name)
        shutil.copyfile(source, target)
        os.chmod(target, 0o444)
    os.rename(staging, root)
    return root


def cmd_make_run_folder(args):
    approval = json.loads(_read(args.approved))
    ledger = pathlib.Path(args.ledger_for_self_test) if args.ledger_for_self_test else DEFAULT_LEDGER
    if approval.get("approvalId") not in ledger_ids(ledger.read_text(encoding="utf-8") if ledger.exists() else ""):
        return _fail("the approval was not consumed; no run folder")
    copies = {"approval.approved.json": args.approved}
    if args.plan:
        copies["plan.approved.json"] = args.plan
    print(make_run_folder(args.scan_root, args.run_id, approval["approvalId"], _boottime(), time.time(), copies))
    return 0


PRIVATE_PREFIX = "ntk-test-mac-private."
OWNER_NAME = "owner.json"


def orphaned_private_folders(folders, owners, processes, now, grace=120.0):
    """The private folders (VM facts, LaunchServices dumps) a run killed without its trap left (Claude v2
    B-3): those whose owner (the runner's shell: PID and start time) is no longer running. A folder
    without an owner file counts only once it is older than `grace` (a run that is just starting)."""
    alive = {(p.get("pid"), p.get("start")) for p in processes}
    out = []
    for folder in folders:
        owner, made = owners.get(folder, (None, None))
        if owner is None:
            if made is not None and now - made > grace:
                out.append(folder)
        elif (owner.get("pid"), owner.get("start")) not in alive:
            out.append(folder)
    return out


def cmd_private(args):
    """`--own <pid>`: record the runner's shell as the owner of its private folder. Otherwise: remove the
    private folders of earlier runs of this user that their owner left behind, and run folders a run killed
    before it renamed them (staging folders; no owner, older than the grace)."""
    if args.own is not None:
        found = [p for p in _processes() if p["pid"] == args.own]
        if len(found) != 1:
            return _fail("the owner is not running")
        _write_json(pathlib.Path(args.dir) / OWNER_NAME, {"pid": found[0]["pid"], "start": found[0]["start"]})
        return 0
    folders, owners = [], {}
    current = os.path.realpath(args.dir) if args.dir else None
    scan = pathlib.Path(args.scan_root)
    for folder in sorted(list(scan.glob(PRIVATE_PREFIX + "*")) + list(scan.glob(STAGING_PREFIX + "*"))):
        if folder.is_symlink() or not folder.is_dir() or folder.stat().st_uid != os.getuid() \
                or os.path.realpath(folder) == current:
            continue
        try:
            owner = json.loads(_read(folder / OWNER_NAME))
        except (OSError, ValueError):
            owner = None
        folders.append(str(folder))
        owners[str(folder)] = (owner, folder.stat().st_mtime)
    removed = 0
    for folder in orphaned_private_folders(folders, owners, _processes(), time.time()):
        subprocess.run(["/bin/rm", "-rf", "--", folder], check=True)
        removed += 1
    if removed:
        print(f"[private] removed {removed} private folder(s) an earlier run left")
    return 0


def _remove_run_folder(folder):
    folder = pathlib.Path(folder)
    if folder.is_symlink() or not folder.is_dir() or folder.stat().st_uid != os.getuid() \
            or not folder.name.startswith(RUN_FOLDER_PREFIX):
        raise RunnerError("refusing to remove a folder that is not a run folder of this user")
    subprocess.run(["/bin/rm", "-rf", "--", str(folder)], check=True)


def _remove_fixture(path):
    if not FIXTURE_NAME.match(path) or not os.path.lexists(path):
        return
    if _fixture_root_problem(path):
        raise RunnerError("refusing to remove a fixture that is not a folder of this user")
    subprocess.run(["/bin/rm", "-rf", "--", path], check=True)


def cmd_fixture_create(args):
    fixture_create(args.dir)
    return 0


def cmd_audit_check(args):
    state = _audit_for(args.repo, "mac")
    for problem in state["problems"]:
        print(f"  {problem}")
    print(f"[audit] {len(state['suites'])} suites may run on this Mac; expired={state['expired']}")
    return 0


def cmd_audit_hash(args):
    print(tree_hash(args.repo, AUDIT_TREE_PATHS))
    return 0


def copy_tree_hash(root):
    """The tree hash of a copy of `mac/` (the files `git_file_list` gave, copied with tar): the same
    form as tree_hash, so a copy can be compared with the approved tree (Claude B-12)."""
    root = pathlib.Path(root)
    digest = hashlib.sha256()
    entries = []
    for directory, folders, files in os.walk(root / "mac", followlinks=False):
        for name in files + [f for f in folders if os.path.islink(os.path.join(directory, f))]:
            path = pathlib.Path(directory) / name
            if name == ".DS_Store":
                continue
            entries.append((path.relative_to(root).as_posix(), path))
    for relative, path in sorted(entries):
        content = os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
        digest.update(relative.encode() + b"\0" + sha256_bytes(content).encode() + b"\n")
    return digest.hexdigest()


def cmd_tree_hash(args):
    print(copy_tree_hash(args.dir) if args.dir else tree_hash(args.repo, ["mac"]))
    return 0


def cmd_file_list(args):
    """The files of mac/ that go to the VM and into this Mac's copy, NUL separated."""
    sys.stdout.write("".join(name + "\0" for name in git_file_list(args.repo, ["mac"])))
    return 0


def cmd_summary(args):
    plan = _load_plan(args.plan)
    if _is_upgrade_plan(plan):
        return upgrade_summary(args, plan)
    env = json.loads(_read(args.environment))
    results = [json.loads(line) for line in open(args.results, encoding="utf-8") if line.strip()]
    counts = {}
    for r in results:
        counts[r["result"]] = counts.get(r["result"], 0) + 1
    print(f"[summary] {len(results)} results: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    for r in results:
        if r["result"] == "failed":
            print(f"  FAILED {r['test']} {' '.join(r.get('codes', []))}".rstrip())
    for entry in plan["excluded"]:
        print(f"  EXCLUDED {key_from_enumeration_id(entry['id'])}: {entry['reason']}")
    for entry in plan.get("unitExcluded", []):
        print(f"  EXCLUDED {entry['target']}: {entry['reason']}")
    failed = bool(counts.get("failed"))
    for problem in completeness_problems(plan, results):
        print(f"  FAILED (incomplete) {problem}")
        failed = True
    current = {r["test"]: r["result"] for r in results if "#" not in r["test"]}
    durations = {r["test"].split("/", 1)[1]: r["seconds"] for r in results
                 if "#" not in r["test"] and r["test"].startswith(UI_TARGET + "/") and "seconds" in r}
    if plan["where"] == "mac" and args.approved:
        approval = json.loads(_read(args.approved))
        ran = sorted(enumeration_id_from_key(t.split("/", 1)[1]) for t in current if t.startswith(UI_TARGET + "/"))
        approved = sorted(t["id"] for t in approval.get("tests", []))
        if ran != approved:
            print("[approval] FAILED: the tests that ran differ from the approved list")
            failed = True
    excluded_now = excluded_map(plan)
    baseline_path = pathlib.Path(args.baseline_dir) / baseline_name(plan["where"], env["os"])
    compare_path = baseline_path if baseline_path.is_file() else latest_baseline(args.baseline_dir, plan["where"])
    lost, allowed_removed, table_refusal = [], {}, None
    if compare_path is not None and compare_path != baseline_path:
        print(f"[baseline] none for this OS version; comparing with {compare_path.name} (another version)")
    if compare_path is not None:
        baseline = json.loads(_read(compare_path))
        if args.save_baseline:
            # Only a baseline being saved reads the table of removed tests; any error of it refuses the save.
            allowed_removed, table_refusal = removed_allowances(args.baseline_dir, plan, current,
                                                                baseline["results"], args.repo)
        in_scope = {t for t in baseline["results"] if in_run_scope(t, plan)}
        lines, lost = compare_with_baseline(current, baseline["results"], in_scope, excluded_now,
                                            baseline.get("excluded", {}) if plan["feature"] is None else None,
                                            *runs_to_compare(results, baseline), allowed_removed=allowed_removed)
        print(f"[baseline] {compare_path.name}: {lines[0]}")
        for line in lines[1:]:
            print(line)
        if lost:
            print(f"[baseline] FAILED: {len(lost)} test(s) that passed in the baseline skipped, did not run or ran "
                  f"fewer arguments: {lost}")
    else:
        print(f"[baseline] none ({baseline_path.name})")
        if is_vm(plan["where"]) and not args.save_baseline:
            print("[baseline] FAILED: there is nothing to compare with, so a test that did not run would not be seen")
            failed = True
    failed = failed or bool(lost)
    for line in not_run(plan, results):
        print(f"[not run] {line}")
    if args.save_baseline:
        executed = [t.split("/", 1)[1] for t in current if t.startswith(UI_TARGET + "/")]
        refusal = table_refusal or baseline_refusal(env, plan, failed, bool(git_mac_changes(args.repo)), executed,
                                                    lost, results)
        if refusal is None and snapshot_changed(args.repo, plan):
            refusal = "mac/ or HEAD changed after the run was planned (review v3: Codex A-4)"
        if refusal is None and runner_changed(args.repo, plan):
            refusal = "the runner is not the one the run used (review v4: Codex A-3)"
        if refusal:
            print(f"[baseline] not saved: {refusal}")
            return 1
        if baseline_path.is_file():
            # The previous baseline is kept in this run's folder (beside --results, which git ignores), not beside
            # the baselines: git keeps every committed baseline, and the dated copies only piled up in scripts/
            # (2026-12-12, sdk-maintenance).
            old = json.loads(_read(baseline_path))
            kept = pathlib.Path(args.results).parent / dated_baseline_name(baseline_path.name, old.get("createdAt"))
            if kept.exists():
                return _fail(f"{kept.name} exists in this run's folder; not overwriting an earlier baseline")
            shutil.copy2(baseline_path, kept)
            print(f"[baseline] the previous baseline is kept in this run's folder as {kept.name}")
        created = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        saved = make_baseline(env, plan, current, durations, created, unit_runs(results))
        used = sorted(t for t in allowed_removed if t in baseline["results"] and t not in current)
        if used:
            # The removals this baseline accepted, named in it (the table may be trimmed later).
            saved["removedAllowed"] = {t: allowed_removed[t] for t in used}
        _write_json(baseline_path, saved)
        print(f"[baseline] saved {baseline_path.name}")
    return 1 if failed else 0


def unit_runs(results):
    """{unit test: its expanded runs} of the records (review v3: Codex A-3)."""
    return {r["test"]: r.get("runs", 1) for r in results
            if "#" not in r["test"] and r["test"].split("/", 1)[0] in UNIT_TARGETS}


def runs_to_compare(results, baseline):
    """(this run's runs, the baseline's per-test runs, the baseline's totals per target): the totals only
    for an older baseline without per-test numbers."""
    return unit_runs(results), baseline.get("runs"), ({} if baseline.get("runs") else baseline.get("expandedRuns", {}))


def runner_changed(repo, plan):
    """Whether the runner files are not the ones the run used: the plan's `runnerFiles` (the snapshot handed
    to the VM and checked there; on this Mac, the committed files the gate checked) must be there and be what
    the repository holds now, so a baseline names the runner that made it (review v4: Codex A-3)."""
    return not plan.get("runnerFiles") or runner_file_hashes(repo) != plan["runnerFiles"]


def runner_snapshot_hashes(folder):
    """{runner file: sha256} of a flat copy of the runner files (the snapshot handed to the VM, or the VM's
    copy of it, which holds only the two scripts)."""
    out = {}
    for relative in RUNNER_FILES:
        path = pathlib.Path(folder) / os.path.basename(relative)
        if path.is_file():
            out[relative] = file_sha256(path)
    return out


def runner_copy_matches(vm_hashes, snapshot):
    """The VM's copy holds exactly the two scripts of the snapshot, unchanged."""
    scripts = {k: v for k, v in snapshot.items() if k != "scripts/mac/mac_unit_audit.json"}
    return isinstance(vm_hashes, dict) and len(scripts) == 2 and vm_hashes == scripts


def cmd_runner_hashes(args):
    print(json.dumps(runner_snapshot_hashes(args.dir), sort_keys=True))
    return 0


def cmd_runner_hashes_match(args):
    try:
        vm_hashes = json.loads(args.vm)
    except ValueError:
        return 1
    return 0 if runner_copy_matches(vm_hashes, json.loads(_read(args.snapshot))) else 1


def snapshot_changed(repo, plan):
    """Whether mac/ or HEAD is no longer what the run was planned and built from (review v3: Codex A-4)."""
    return tree_hash(repo, ["mac"]) != plan["macTree"] or _head(repo) != plan["head"]


def latest_baseline(baseline_dir, where):
    """The newest baseline of the same `where` when none matches this OS version (Claude C-10); dated
    copies of earlier baselines are not candidates."""
    candidates = []
    for path in pathlib.Path(baseline_dir).glob(f"{BASELINE_PREFIX}.{where}-*.json"):
        m = re.fullmatch(rf"{re.escape(BASELINE_PREFIX)}\.{where}-(\d+(?:\.\d+)*)\.json", path.name)
        if m:
            candidates.append((tuple(int(x) for x in m.group(1).split(".")), path))
    return max(candidates)[1] if candidates else None


# --- The upgrade test (test_mac.sh --upgrade; artifact/topics/macos-c-abi/designs/2026-12-05-macos-c-abi-upgrade-test-design.md)
#
# In a VM, each group (A, B, C) runs a 1.x half and a 2.0.0 half of UpgradeUITests, the app replaced in one place of the
# run folder between them (UG-3). As for the normal run, what decides and what checks is here as pure functions that
# take their inputs as arguments and files; the script runs git, tar, ssh, ditto, lsregister and xcodebuild only.

# The fixed 1.x (UG-2, UX-1): the lightweight tag and the commit it must name (F-1), and the folder handed to the VM.
LEGACY_TAG = "1.14.0"
LEGACY_COMMIT = "eaa20819c5ca5c3603261f361a7f761e29484e01"
LEGACY_TREE_PATH = "mac"
# The steps (5.5): the name and its method. The letter is the group; a 1 is the 1.x half, a 2 the 2.0.0 half.
UPGRADE_METHODS = (
    ("UA1", "testUA1_legacySchedulesAndShows"),
    ("UA2", "testUA2_upgradedListsCancelsAndRemoves"),
    ("UB1", "testUB1_legacySchedulesForTheUpgrade"),
    ("UB2", "testUB2_upgradedLaunchesFromTheLegacyBanner"),
    ("UC1", "testUC1_legacyRegistersTheCategoryAndSchedules"),
    ("UC2", "testUC2_upgradedRepliesThroughTheLegacyCategory"),
    ("UC2b", "testUC2b_upgradedOpensThroughTheLegacyCategory"),
)
# The steps each VM runs, in order (5.5, UG-9): 15 replies through the 1.x category (UC2), 26 opens (UC2b).
UPGRADE_STEPS = {"vm": ("UA1", "UA2", "UB1", "UB2", "UC1", "UC2"),
                 "vm26": ("UA1", "UA2", "UB1", "UB2", "UC1", "UC2b")}
UPGRADE_GROUPS = ("A", "B", "C")
UPGRADE_HALVES = ("legacy", "upgraded")
# UB2 is a cold start as well (5.5); every step declares notification and ncsettings (CLASS_MINIMUMS).
UPGRADE_COLD_START_STEPS = ("UB2",)
# The records of the script's own checks (5.5): of the whole run, of each group, and of each half of a group.
UPGRADE_RUN_CHECKS = ("upgradeTag", "upgradeLegacyTree", "upgradeXctestrun", "upgradeTables", "upgradeRestore")
UPGRADE_GROUP_CHECKS = ("upgradeReset",)
UPGRADE_HALF_CHECKS = ("upgradeFramework", "upgradeCopies")
# The checks of the whole run after whose failure no half runs (6.1): UX-2, UX-3 and the tables.
UPGRADE_STOPPING_CHECKS = ("upgradeLegacyTree", "upgradeXctestrun", "upgradeTables")
def declared_library_version():
    """The version the tree's C ABI Common.h declares, which the build script gives both frameworks. The runner
    is in scripts/mac/ of the repository, or in runner/ of a VM run folder next to src/mac/ (vm_prepare); None
    when neither has the header, so that loading the runner never fails and an upgraded half cannot match."""
    here = pathlib.Path(__file__).resolve().parent
    for mac in (here.parents[1] / "mac", here.parent / "src" / "mac"):
        header = mac / "MacLibraryCApi" / "include" / "NativeToolkitC" / "Common.h"
        if not header.is_file():
            continue
        text = header.read_text(encoding="utf-8")
        parts = [re.search(rf"^#define NTK_VERSION_{part} (\d+)", text, re.M) for part in ("MAJOR", "MINOR", "PATCH")]
        return ".".join(found.group(1) for found in parts) if all(parts) else None
    return None


# The framework each half must carry (UG-5 (2), UX-4): its bundle id and version (F-1; 0g changed the id). The
# upgraded half carries the version this tree declares.
UPGRADE_FRAMEWORKS = {"legacy": ("mac.library.MacLibrary.MacLibrary", "1.3.0"),
                      "upgraded": ("com.jonghyunkim.nativetoolkit.MacLibrary", declared_library_version())}
# PROVISIONAL (UQ-1, UQ-2): where the placed app keeps the framework's Info.plist (both trees embed MacLibrary.framework;
# a macOS framework keeps it in Versions/A/Resources, reached through the Resources link). Matched with the real bundle.
UPGRADE_FRAMEWORK_PLIST = "Contents/Frameworks/MacLibrary.framework/Resources/Info.plist"
# The place (3, UG-3, UG-20): where the app is put in the run folder and replaced; only this relative path is public.
UPGRADE_APP_NAME = "MacLibraryExample.app"
UPGRADE_PLACE = "install"
UPGRADE_RELATIVE_PATH = f"{UPGRADE_PLACE}/{UPGRADE_APP_NAME}"
# The keys of a macOS xctestrun the two copies read and change (UG-4, UX-3). PROVISIONAL: the names of the iOS
# xctestrun (ios_ui_runner.py) and of `man xcodebuild.xctestrun`, not yet read from a real macOS one. UQ-2 matches
# every name here with the real file in the VM; they are kept in this one table so that UQ-2 changes one place.
UPGRADE_XCTESTRUN_KEYS = {
    "blueprint": "BlueprintName",
    "targetApp": "UITargetAppPath",
    "dependents": "DependentProductPaths",
    "appEnvironment": "UITargetAppEnvironmentVariables",
    "testHost": "TestHostPath",
    "testBundle": "TestBundlePath",
    "testRootToken": "__TESTROOT__",
    "testHostToken": "__TESTHOST__",
    "searchKeys": ("DYLD_FRAMEWORK_PATH", "DYLD_LIBRARY_PATH", "__XPC_DYLD_FRAMEWORK_PATH", "__XPC_DYLD_LIBRARY_PATH",
                   "__XCODE_BUILT_PRODUCTS_DIR_PATHS"),
}
# The two copies, in <run folder>/upgrade/ (UG-4: never in Build/Products, whose one xctestrun xctestrun_of relies on).
UPGRADE_XCTESTRUN_NAMES = {"legacy": "legacy.xctestrun", "upgraded": "upgraded.xctestrun"}
# The lines a half's test prints (UG-6, UG-5 (5)). PROVISIONAL (UQ-7 and the first run): a line of `print` comes into
# the xcodebuild log as it is, so the whole line, spaces aside, must be the token and its value.
UPGRADE_FIRE_AT_TOKEN = "NTK-UPGRADE-FIRE-AT"
UPGRADE_COPY_TOKEN = "NTK-UPGRADE-COPY"
_UPGRADE_FIRE_AT_LINE = re.compile(r"NTK-UPGRADE-FIRE-AT (\d{10})")
_UPGRADE_COPY_LINE = re.compile(r"NTK-UPGRADE-COPY (copy=[0-9a-f]{12})")
# The OS fires a 1.x ScheduleCalendar(+1m) at the 0 second of the minute after the press (F-4): within 60 seconds of it.
UPGRADE_FIRE_WINDOW_SECONDS = 60
# upgrade.json (UG-20): its closed vocabulary. A value outside it is never written.
UPGRADE_JSON_HALF_KEYS = ("half", "place", "relativePath", "installedMark", "registeredCopies", "registeredOnlyAtPlace",
                          "runningMark", "frameworkId", "frameworkVersion")
UPGRADE_FACT_KEYS = ("installedMark", "registeredCopies", "registeredOnlyAtPlace", "runningMark", "frameworkId",
                     "frameworkVersion")
_COPY_MARK = re.compile(r"copy=[0-9a-f]{12}")


def upgrade_step_key(step):
    """`UpgradeUITests/<method>` of a step name (`UA1` ... `UC2b`)."""
    for name, method in UPGRADE_METHODS:
        if name == step:
            return f"{UPGRADE_CLASS}/{method}"
    raise RunnerError(f"unknown upgrade step {step!r}")


def upgrade_group_of(step):
    return step[1]


def upgrade_half_of(step):
    return "legacy" if step[2:] == "1" else "upgraded"


def upgrade_declaration(step):
    return {"notification", "ncsettings"} | ({"coldstart"} if step in UPGRADE_COLD_START_STEPS else set())


def upgrade_check_name(check, group=None, half=None):
    """The record of one of the script's checks (5.5): `<target>#<check>`, `<target>/<group>#<check>` or
    `<target>/<group>/<half>#<check>`."""
    if group is None:
        return f"{UI_TARGET}#{check}"
    if half is None:
        return f"{UI_TARGET}/{group}#{check}"
    return f"{UI_TARGET}/{group}/{half}#{check}"


def upgrade_required_checks(groups):
    """The script's records a run of these groups must have, each exactly once (UG-13 (4), 5.5): the five of the whole
    run, and the reset and each half's framework and copies of every group (4 + 1 + 3 x 5 = 20 for all three)."""
    names = [upgrade_check_name(c) for c in UPGRADE_RUN_CHECKS]
    for group in groups:
        names += [upgrade_check_name(c, group) for c in UPGRADE_GROUP_CHECKS]
        for half in UPGRADE_HALVES:
            names += [upgrade_check_name(c, group, half) for c in UPGRADE_HALF_CHECKS]
    return names


def upgrade_tables_problems(identifiers, declarations):
    """`upgrade-check` (8, the VM step 2): the seven enumerated tests, their declarations and the steps of both VMs
    agree with each other and with OS_ONLY_TESTS, and every name of a record is public. An empty list passes."""
    problems = []
    keys = [key_from_enumeration_id(i) for i in identifiers]
    enumerated = {k for k in keys if class_of(k) == UPGRADE_CLASS}
    stepped = {upgrade_step_key(step) for step, _ in UPGRADE_METHODS}
    if enumerated != stepped:
        problems.append(f"the enumerated {UPGRADE_CLASS} tests differ from the steps: not stepped "
                        f"{sorted(enumerated - stepped)}, not enumerated {sorted(stepped - enumerated)}")
    for step, _ in UPGRADE_METHODS:
        key = upgrade_step_key(step)
        if set(declarations.get(key, [])) != upgrade_declaration(step):
            problems.append(f"{key} is not declared as {sorted(upgrade_declaration(step))}")
        if not _PUBLIC_TEST.match(f"{UI_TARGET}/{key}"):
            problems.append(f"{key} is not a public test name")
    declared = sorted(k for k in declarations if class_of(k) == UPGRADE_CLASS and k not in stepped)
    if declared:
        problems.append(f"{UPGRADE_CLASS} declarations that no step names: {declared}")
    for where, steps in sorted(UPGRADE_STEPS.items()):
        groups = [upgrade_group_of(s) for s in steps]
        halves = [upgrade_half_of(s) for s in steps]
        if groups != [g for g in UPGRADE_GROUPS for _ in UPGRADE_HALVES] or \
                halves != list(UPGRADE_HALVES) * len(UPGRADE_GROUPS):
            problems.append(f"the steps of {where} are not a 1.x half and a 2.0.0 half of each group in order")
        major = VM_PROFILES[where]["major"]
        for step, _ in UPGRADE_METHODS:
            key = upgrade_step_key(step)
            runs_here = key not in OS_ONLY_TESTS or OS_ONLY_TESTS[key] == major
            if runs_here != (step in steps):
                problems.append(f"{step} is {'' if step in steps else 'not '}a step of {where}, and OS_ONLY_TESTS "
                                f"says it {'runs' if runs_here else 'does not run'} on {major}")
    for name in upgrade_required_checks(UPGRADE_GROUPS) + [f"{UI_TARGET}#fixture"]:
        if not _PUBLIC_TEST.match(name):
            problems.append(f"{name} is not a public record name")
    return problems


def make_upgrade_plan(where, identifiers, declarations, group=None, head=None, mac_tree=None, declarations_hash=None,
                      runner_files=None, environment=None):
    """The plan of `test_mac.sh --upgrade` (UG-13): `"mode": "upgrade"`, the two halves of each group in order (stage
    `upgrade`, one test per call), no unit call, and the step of the other OS excluded as osOnly. With a group, only
    its two halves (the other groups are neither run nor excluded, as tests outside --feature)."""
    if CURRENT_PROFILE != "sample":
        raise RunnerError("the upgrade test is the sample's only")
    if where not in UPGRADE_STEPS:
        raise RunnerError("the upgrade test runs in a VM only: --where vm or vm26")
    if group is not None and group not in UPGRADE_GROUPS:
        raise RunnerError(f"unknown group {group!r}: A, B or C")
    problems = upgrade_tables_problems(identifiers, declarations)
    if problems:
        raise RunnerError("; ".join(problems))
    groups = [group] if group else list(UPGRADE_GROUPS)
    major = VM_PROFILES[where]["major"]
    invocations, excluded = [], []
    for step in UPGRADE_STEPS[where]:
        if upgrade_group_of(step) not in groups:
            continue
        key = upgrade_step_key(step)
        invocations.append({"index": len(invocations), "stage": "upgrade", "name": key, "class": UPGRADE_CLASS,
                            "onlyTesting": [enumeration_id_from_key(key)], "expected": [key],
                            "timeout": ONE_TEST_TIMEOUT_SECONDS, "prepare": [], "after": [], "step": step,
                            "group": upgrade_group_of(step), "half": upgrade_half_of(step)})
    for step, _ in UPGRADE_METHODS:
        key = upgrade_step_key(step)
        if upgrade_group_of(step) in groups and step not in UPGRADE_STEPS[where]:
            if OS_ONLY_TESTS.get(key, major) == major:
                raise RunnerError(f"{step} is not run on {major} but has no osOnly entry")
            excluded.append({"id": enumeration_id_from_key(key), "categories": declarations[key], "reason": "osOnly"})
    return {
        "schema": 1, "mode": "upgrade", "where": where, "group": group, "groups": groups,
        "feature": None, "qualification": None, "allow": [], "osMajor": major, "head": head, "macTree": mac_tree,
        "legacy": {"tag": LEGACY_TAG, "commit": LEGACY_COMMIT},
        "tablesHash": runner_tables_hash(), "declarationsHash": declarations_hash,
        "enumeration": identifiers, "declarations": declarations,
        "selected": [inv["onlyTesting"][0] for inv in invocations], "excluded": excluded,
        "invocations": invocations, "unitInvocations": [], "unitExcluded": [],
        "required": upgrade_required_checks(groups) + [f"{UI_TARGET}#fixture"],
        "nameEachTest": True, "runnerFiles": dict(runner_files or {}), "lsregister": [], "stale": [], "auditSuites": [],
        "environment": dict(environment or {}), "baseline": False, "prerequisites": {},
    }


def _is_upgrade_plan(plan):
    return plan.get("mode") == "upgrade"


def _first_records(records):
    by_name = {}
    for record in records:
        by_name.setdefault(record["test"], record)
    return by_name


def upgrade_summary_problems(plan, records):
    """The completeness of an upgrade run (UG-13 (4)): every planned half and every required record of the script
    exactly once, and nothing outside the plan. A runner record of a planned half (`<half>#timeout` and the like) is
    a failure, not a stranger. No #buttonCoverage, no baseline, and no normal test is in scope. A check record may be
    missing only where 6.1 stopped what it checks before it: the whole run's after UX-2, UX-3 or the tables failed,
    a group's or a half's when its halves have their runStopped records (those fail the run by themselves)."""
    problems = []
    planned = [f"{UI_TARGET}/{k}" for inv in plan["invocations"] for k in inv["expected"]]
    tests = [r["test"] for r in records if "#" not in r["test"]]
    if duplicates(tests):
        problems.append(f"tests with more than one record: {duplicates(tests)}")
    for name in sorted(set(planned) - set(tests)):
        problems.append(f"no record of {name}")
    for name in sorted(set(tests) - set(planned)):
        problems.append(f"a record outside the plan: {name}")
    by_name = _first_records(records)

    def stopped(name):
        return by_name.get(name, {}).get("kind") == "runStopped"

    run_stopped = any(by_name.get(upgrade_check_name(c), {}).get("result") == "failed" for c in UPGRADE_STOPPING_CHECKS)
    halves = {(inv["group"], inv["half"]): f"{UI_TARGET}/{inv['name']}" for inv in plan["invocations"]}

    def excused(name):
        if name in [upgrade_check_name(c) for c in UPGRADE_STOPPING_CHECKS] + [f"{UI_TARGET}#fixture"]:
            return run_stopped
        for (group, half), test in halves.items():
            if name in [upgrade_check_name(c, group, half) for c in UPGRADE_HALF_CHECKS]:
                return stopped(test)
        for group in plan["groups"]:
            if name in [upgrade_check_name(c, group) for c in UPGRADE_GROUP_CHECKS]:
                return all(stopped(t) for (g, _), t in halves.items() if g == group)
        return False

    required = upgrade_required_checks(plan["groups"]) + [f"{UI_TARGET}#fixture"]
    checks = [r["test"] for r in records if "#" in r["test"]]
    for name in required:
        n = checks.count(name)
        if n == 0 and not excused(name):
            problems.append(f"no {name} record")
        elif n > 1:
            problems.append(f"{n} records of {name}, not one")
    for name in sorted(set(checks) - set(required)):
        test, _, problem = name.partition("#")
        if not (test in planned and problem in RUNNER_PROBLEMS):
            problems.append(f"a record outside the plan: {name}")
    return problems + upgrade_flow_problems(plan, records)


def upgrade_flow_problems(plan, records):
    """Whether the halves that ran are the ones 6.1 lets run: after a failed check of the whole run (UX-2, UX-3, the
    tables) no half runs; after a failed reset (UX-6) neither half of the group; after a failed placing
    (NTK-RUNNER:upgradeInstall) not that half nor, for the 1.x one, the 2.0.0 one; after a 1.x half that did not
    pass, not the 2.0.0 half. A half not run has its runStopped record. These are the script's mistakes; the run has
    failed already when they show."""
    by_name = _first_records(records)

    def failed(name):
        return name in by_name and by_name[name]["result"] != "passed"

    def not_placed(name):
        return "NTK-RUNNER:upgradeInstall" in by_name.get(name, {}).get("codes", [])

    problems = []
    run_stopped = any(failed(upgrade_check_name(c)) for c in UPGRADE_STOPPING_CHECKS)
    for group in plan["groups"]:
        halves = {inv["half"]: f"{UI_TARGET}/{inv['name']}" for inv in plan["invocations"] if inv["group"] == group}
        legacy, upgraded = halves.get("legacy"), halves.get("upgraded")
        must_stop = set()
        if run_stopped or failed(upgrade_check_name("upgradeReset", group)) or \
                not_placed(upgrade_check_name("upgradeFramework", group, "legacy")):
            must_stop |= {legacy, upgraded}
        if not_placed(upgrade_check_name("upgradeFramework", group, "upgraded")):
            must_stop.add(upgraded)
        if failed(legacy):
            must_stop.add(upgraded)
        for name in sorted(n for n in must_stop if n):
            if name in by_name and by_name[name].get("kind") != "runStopped":
                problems.append(f"{name} ran although 6.1 stops it")
    return problems


def upgrade_group_verdicts(plan, records):
    """{group: passed}: both halves and the group's five records passed exactly once (6: UX-4 and UX-5 fail the group
    even when its halves pass)."""
    results = {}
    for record in records:
        results.setdefault(record["test"], []).append(record["result"])
    verdicts = {}
    for group in plan["groups"]:
        names = [f"{UI_TARGET}/{inv['name']}" for inv in plan["invocations"] if inv["group"] == group]
        names += [n for n in upgrade_required_checks([group]) if n not in upgrade_required_checks([])]
        verdicts[group] = all(results.get(n) == ["passed"] for n in names)
    return verdicts


def upgrade_fire_at(log_text, started, ended):
    """(fireAt, None) or (None, why) from the log of a 1.x half (UG-6): exactly one line, the token and a 10-digit
    epoch second, the 0 second of a minute, within 60 seconds after a press made while the half ran
    (started < fireAt <= ended + 60; the press is in the half)."""
    lines = [line.strip() for line in log_text.splitlines() if UPGRADE_FIRE_AT_TOKEN in line]
    if len(lines) != 1:
        return None, f"{len(lines)} lines of {UPGRADE_FIRE_AT_TOKEN}, not one"
    m = _UPGRADE_FIRE_AT_LINE.fullmatch(lines[0])
    if not m:
        return None, f"the {UPGRADE_FIRE_AT_TOKEN} line is not the token and a 10-digit epoch second"
    value = int(m.group(1))
    if value % 60:
        return None, "fireAt is not the 0 second of a minute"
    if not started < value <= ended + UPGRADE_FIRE_WINDOW_SECONDS:
        return None, f"fireAt is not within {UPGRADE_FIRE_WINDOW_SECONDS} seconds after a press in the half"
    return value, None


def upgrade_running_mark(log_text):
    """The copy mark a half's test printed (`NTK-UPGRADE-COPY copy=<12 hex>`, UG-5 (5)), or None unless exactly one
    line of that form."""
    lines = [line.strip() for line in log_text.splitlines() if UPGRADE_COPY_TOKEN in line]
    if len(lines) != 1:
        return None
    m = _UPGRADE_COPY_LINE.fullmatch(lines[0])
    return m.group(1) if m else None


def upgrade_fire_at_failed(records, key):
    """The records of a 1.x half with its test record failed by NTK-RUNNER:upgradeFireAt (6.1). A half without a test
    record (no result bundle) keeps its runner records; the script gives it its runStopped record."""
    out = []
    for record in records:
        if record["test"] == f"{UI_TARGET}/{key}":
            codes = [c for c in record.get("codes", []) if c != "NTK-RUNNER:upgradeFireAt"]
            record = dict(record, result="failed", kind="failed", codes=codes + ["NTK-RUNNER:upgradeFireAt"])
        out.append(public_record(record))
    return out


def upgrade_check_record(name, passed, code=None):
    """A record of one of the script's checks (5.5)."""
    return public_record({"test": name, "result": "passed" if passed else "failed",
                          "kind": "passed" if passed else "failed", "codes": [] if passed or not code else [code]})


def upgrade_copies(dump_text, bundle_id, place, run_root):
    """Every registered copy of the bundle id (`lsregister -dump`), inside the run folder and outside it (UX-5;
    lsregister_copies leaves the run folder out): [{"mark", "where"}], `where` one of place (the app placed in the run
    folder), runFolder (another copy in it, the run's DerivedData say) and outside. One entry per real path."""
    place_real = os.path.realpath(place)
    root_real = os.path.realpath(run_root)
    copies, seen = [], set()
    for block in re.split(r"\n-{10,}\n", dump_text):
        ident = re.search(r"^identifier:\s+(\S+)", block, re.M)
        path = re.search(r"^path:\s+(.+?)(?: \(0x[0-9a-f]+\))?$", block, re.M)
        if not ident or not path or ident.group(1) != bundle_id:
            continue
        real = os.path.realpath(path.group(1).strip())
        if real in seen:
            continue
        seen.add(real)
        where = "place" if real == place_real else ("runFolder" if _under(real, root_real) else "outside")
        copies.append({"mark": sha256_bytes(real.encode())[:12], "where": where})
    return copies


def registered_under(dump_text, bundle_ids, root):
    """The registered paths (`lsregister -dump`) of the bundle ids whose real path is `root` or lies under it, each
    once, in the dump's order (the upgrade run's checked unregistering; implementation review A3)."""
    root_real = os.path.realpath(root)
    paths = []
    for block in re.split(r"\n-{10,}\n", dump_text):
        ident = re.search(r"^identifier:\s+(\S+)", block, re.M)
        path = re.search(r"^path:\s+(.+?)(?: \(0x[0-9a-f]+\))?$", block, re.M)
        if not ident or not path or ident.group(1) not in bundle_ids:
            continue
        registered = path.group(1).strip()
        real = os.path.realpath(registered)
        if (real == root_real or _under(real, root_real)) and registered not in paths:
            paths.append(registered)
    return paths


def upgrade_copies_passed(copies):
    """UX-5: the one registered copy of the sample is the placed one."""
    return len(copies) == 1 and copies[0]["where"] == "place"


def upgrade_framework_facts(half, info):
    """(passed, frameworkId, frameworkVersion) of the placed app's framework (UX-4) from its Info.plist (a dict, or
    None when it could not be read). The id and the version are kept only when they are values of upgrade.json's
    closed vocabulary; anything else is None."""
    if not isinstance(info, dict):
        return False, None, None
    known_ids = {i for i, _ in UPGRADE_FRAMEWORKS.values()}
    known_versions = {v for _, v in UPGRADE_FRAMEWORKS.values()}
    ident, version = info.get("CFBundleIdentifier"), info.get("CFBundleShortVersionString")
    passed = (ident, version) == UPGRADE_FRAMEWORKS[half]
    return passed, ident if ident in known_ids else None, version if version in known_versions else None


def upgrade_half_entry(half, facts):
    """One half of upgrade.json from its facts (UG-20); a missing fact is None."""
    entry = {"half": half, "place": UPGRADE_PLACE, "relativePath": UPGRADE_RELATIVE_PATH}
    for key in UPGRADE_FACT_KEYS:
        entry[key] = facts.get(key)
    return entry


def upgrade_document(where, fact_lines):
    """(upgrade.json, problems) from the facts the VM steps appended, one JSON object per line with `group`, `half`
    and some of UPGRADE_FACT_KEYS. A fact given twice, a key outside the list, or a group or half outside the tables is
    a problem; so is any value outside the closed vocabulary (upgrade_document_problems)."""
    problems = []
    merged = {}
    for line in fact_lines:
        if not isinstance(line, dict) or line.get("group") not in UPGRADE_GROUPS or line.get("half") not in UPGRADE_HALVES:
            problems.append("a fact without a known group and half")
            continue
        facts = merged.setdefault((line["group"], line["half"]), {})
        for key, value in line.items():
            if key in ("group", "half"):
                continue
            if key not in UPGRADE_FACT_KEYS:
                problems.append("a fact outside upgrade.json")
            elif key in facts:
                problems.append(f"{line['group']}/{line['half']}: {key} given twice")
            else:
                facts[key] = value
    groups = []
    for group in UPGRADE_GROUPS:
        halves = [upgrade_half_entry(half, merged[(group, half)]) for half in UPGRADE_HALVES if (group, half) in merged]
        if halves:
            groups.append({"group": group, "halves": halves})
    document = {"vm": where, "groups": groups}
    return document, problems + upgrade_document_problems(document)


def upgrade_document_problems(document, plan=None):
    """upgrade.json against its closed vocabulary (UG-20): only its keys, and each value of its form or None. With the
    plan, the evidence of the DoD as well: every planned group with both halves, every value there, one registered
    copy and that the placed one, the running copy the placed one, and each half's framework."""
    problems = []
    if not isinstance(document, dict) or sorted(document) != ["groups", "vm"]:
        return ["upgrade.json has keys outside vm and groups"]
    if document["vm"] not in UPGRADE_STEPS:
        problems.append("upgrade.json names no VM of the upgrade test")
    if not isinstance(document["groups"], list):
        return problems + ["upgrade.json's groups are not a list"]
    seen_groups = []
    for group in document["groups"]:
        if not isinstance(group, dict) or sorted(group) != ["group", "halves"] or group["group"] not in UPGRADE_GROUPS \
                or not isinstance(group["halves"], list):
            problems.append("a group of upgrade.json outside its form")
            continue
        seen_groups.append(group["group"])
        halves = [h.get("half") if isinstance(h, dict) else None for h in group["halves"]]
        if duplicates(halves) or [h for h in UPGRADE_HALVES if h in halves] != halves:
            problems.append(f"group {group['group']}: halves repeated, unknown or out of order")
        for half in group["halves"]:
            problems += [f"group {group['group']}: {p}" for p in _upgrade_half_problems(half)]
    if duplicates(seen_groups) or [g for g in UPGRADE_GROUPS if g in seen_groups] != seen_groups:
        problems.append("upgrade.json's groups repeated or out of order")
    if plan is not None and not problems:
        problems += _upgrade_document_evidence_problems(document, plan)
    return problems


def _upgrade_half_problems(half):
    if not isinstance(half, dict) or list(half) != list(UPGRADE_JSON_HALF_KEYS):
        return ["a half with keys outside upgrade.json"]
    ids = {i for i, _ in UPGRADE_FRAMEWORKS.values()}
    versions = {v for _, v in UPGRADE_FRAMEWORKS.values()}
    checks = (
        ("half", lambda v: v in UPGRADE_HALVES),
        ("place", lambda v: v == UPGRADE_PLACE),
        ("relativePath", lambda v: v == UPGRADE_RELATIVE_PATH),
        ("installedMark", lambda v: v is None or (isinstance(v, str) and _COPY_MARK.fullmatch(v) is not None)),
        ("registeredCopies", lambda v: v is None or (type(v) is int and 0 <= v <= 99)),
        ("registeredOnlyAtPlace", lambda v: v is None or isinstance(v, bool)),
        ("runningMark", lambda v: v is None or (isinstance(v, str) and _COPY_MARK.fullmatch(v) is not None)),
        ("frameworkId", lambda v: v is None or (isinstance(v, str) and v in ids)),
        ("frameworkVersion", lambda v: v is None or (isinstance(v, str) and v in versions)),
    )
    return [f"{key} outside the vocabulary of upgrade.json" for key, ok in checks if not ok(half[key])]


def _upgrade_document_evidence_problems(document, plan):
    problems = []
    if document["vm"] != plan["where"]:
        problems.append("upgrade.json is of another VM")
    groups = {g["group"]: {h["half"]: h for h in g["halves"]} for g in document["groups"]}
    for group in plan["groups"]:
        for half in UPGRADE_HALVES:
            entry = groups.get(group, {}).get(half)
            if entry is None:
                problems.append(f"upgrade.json has no {group}/{half}")
                continue
            if any(entry[key] is None for key in UPGRADE_FACT_KEYS):
                problems.append(f"upgrade.json's {group}/{half} lacks a value")
                continue
            if entry["registeredCopies"] != 1 or entry["registeredOnlyAtPlace"] is not True:
                problems.append(f"upgrade.json's {group}/{half}: not exactly one registered copy, the placed one")
            if entry["runningMark"] != entry["installedMark"]:
                problems.append(f"upgrade.json's {group}/{half}: the running copy is not the placed one")
            if (entry["frameworkId"], entry["frameworkVersion"]) != UPGRADE_FRAMEWORKS[half]:
                problems.append(f"upgrade.json's {group}/{half}: not the framework of its half")
    extra = sorted(set(groups) - set(plan["groups"]))
    if extra:
        problems.append(f"upgrade.json has groups outside the plan: {extra}")
    return problems


# The two tree hashes (UG-2, UX-2): `legacy-tree-hash` on this Mac from `git archive <commit> mac`, `upgrade-tree-hash`
# in the VM on the folder it was unpacked in. One line per file in the order of its path: the path, its kind (f a
# file, x an executable file, l a symbolic link) and the SHA-256 of its content (of a link, of the path it points to).
# Folders are not counted (git keeps none of its own).

def _tree_entries_hash(entries):
    if duplicates([relative for relative, _, _ in entries]):
        raise RunnerError("a path is in the tree twice")
    digest = hashlib.sha256()
    for relative, kind, content_hash in sorted(entries):
        digest.update(relative.encode() + b"\0" + kind.encode() + b"\0" + content_hash.encode() + b"\n")
    return digest.hexdigest()


def _tree_relative(name):
    if not name or name.startswith("/") or "\n" in name or any(p in ("", ".", "..") for p in name.split("/")):
        raise RunnerError("a path of the tree that is not a plain relative path")
    return name


def archive_tree_hash(tar_bytes):
    """The tree hash of a tar archive (`git archive --format=tar`)."""
    entries = []
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:") as archive:
        for member in archive.getmembers():
            if member.isdir():
                continue
            relative = _tree_relative(member.name)
            if member.issym():
                entries.append((relative, "l", sha256_bytes(member.linkname.encode())))
            elif member.isreg():
                content = archive.extractfile(member).read()
                entries.append((relative, "x" if member.mode & 0o100 else "f", sha256_bytes(content)))
            else:
                raise RunnerError("an entry of the archive that is neither a file, a link nor a folder")
    return _tree_entries_hash(entries)


def folder_tree_hash(root):
    """The tree hash of a folder (the unpacked archive): the same lines as archive_tree_hash. Links are not followed;
    anything but a folder, a file or a link stops."""
    root = pathlib.Path(root)
    entries = []
    for directory, folders, files in os.walk(root, followlinks=False):
        for name in files + folders:
            path = pathlib.Path(directory) / name
            relative = _tree_relative(path.relative_to(root).as_posix())
            mode = os.lstat(path).st_mode
            if stat.S_ISLNK(mode):
                entries.append((relative, "l", sha256_bytes(os.readlink(path).encode())))
            elif stat.S_ISDIR(mode):
                continue
            elif stat.S_ISREG(mode):
                entries.append((relative, "x" if mode & 0o100 else "f", sha256_bytes(path.read_bytes())))
            else:
                raise RunnerError("an entry of the folder that is neither a file, a link nor a folder")
    return _tree_entries_hash(entries)


def legacy_tree_hash(repo, commit, path=LEGACY_TREE_PATH):
    """The tree hash of `git archive --format=tar <commit> <path>` (UG-2): what the VM must find unpacked."""
    finished = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", commit, path], capture_output=True)
    if finished.returncode != 0:
        raise RunnerError("git archive failed")
    return archive_tree_hash(finished.stdout)


def legacy_tag_commit(repo, tag=LEGACY_TAG):
    """The commit the tag names, or None."""
    finished = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}"],
                              capture_output=True, text=True)
    return finished.stdout.strip() if finished.returncode == 0 else None


# The two xctestrun copies (UG-4, UG-5 (1), UX-3).

def _expand_test_root(node, test_root):
    token = UPGRADE_XCTESTRUN_KEYS["testRootToken"]
    if isinstance(node, str):
        return node.replace(token, test_root)
    if isinstance(node, dict):
        return {k: _expand_test_root(v, test_root) for k, v in node.items()}
    if isinstance(node, list):
        return [_expand_test_root(v, test_root) for v in node]
    return node


def _xctestrun_ui_targets(node, path=()):
    """[(path, target)] of the UI test target's entries (their BlueprintName is the UI test target)."""
    found = []
    if isinstance(node, dict):
        if node.get(UPGRADE_XCTESTRUN_KEYS["blueprint"]) == UI_TARGET:
            found.append((path, node))
        for key, value in node.items():
            found += _xctestrun_ui_targets(value, path + (key,))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            found += _xctestrun_ui_targets(value, path + (index,))
    return found


def _plist_differences(a, b, path=()):
    """The paths at which two property lists differ (a key on one side only, a list of another length, a value)."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for key in sorted(set(a) | set(b), key=str):
            out += [path + (key,)] if key not in a or key not in b else _plist_differences(a[key], b[key], path + (key,))
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        out = []
        for index, (x, y) in enumerate(zip(a, b)):
            out += _plist_differences(x, y, path + (index,))
        return out
    return [] if type(a) is type(b) and a == b else [path]


def _holds_text(node, text):
    if isinstance(node, str):
        return text in node
    if isinstance(node, dict):
        return any(_holds_text(v, text) for v in node.values())
    if isinstance(node, list):
        return any(_holds_text(v, text) for v in node)
    return False


def _is_app_path(path):
    return str(path).endswith("/" + UPGRADE_APP_NAME)


def upgrade_xctestrun(source_bytes, test_root, place, search_dir):
    """The copy of one half (UG-4): __TESTROOT__ expanded to the current build's Build/Products everywhere, and in the UI
    test target only the app (its path and its entry among the dependent products) set to the place and the app's
    framework search paths set to the half's build. Returns the bytes of the copy."""
    keys = UPGRADE_XCTESTRUN_KEYS
    data = _expand_test_root(plistlib.loads(source_bytes), test_root)
    targets = _xctestrun_ui_targets(data)
    if len(targets) != 1:
        raise RunnerError(f"the xctestrun has {len(targets)} entries for {UI_TARGET}, not one")
    target = targets[0][1]
    target[keys["targetApp"]] = place
    target[keys["dependents"]] = [p for p in target.get(keys["dependents"], []) if not _is_app_path(p)] + [place]
    environment = target.get(keys["appEnvironment"])
    if isinstance(environment, dict):
        for key in keys["searchKeys"]:
            environment[key] = search_dir
    return plistlib.dumps(data)


def upgrade_xctestrun_problems(source_bytes, copy_bytes, test_root, place, search_dir):
    """UX-3 for one copy, against the original with __TESTROOT__ expanded the same way (UG-5 (1)): only the app's path,
    its entry among the dependent products and the app's search paths differ; they name the place and the half's
    build; no __TESTROOT__ is left; the test runner and the test bundle stay in the current build; and in a copy
    whose build is not the current one no other search path of the app still names the current build. The messages
    name keys, never paths."""
    keys = UPGRADE_XCTESTRUN_KEYS
    try:
        original = _expand_test_root(plistlib.loads(source_bytes), test_root)
        copy = plistlib.loads(copy_bytes)
    except Exception:  # noqa: BLE001 - an unreadable property list is a problem, not a crash
        return ["the xctestrun or its copy cannot be read as a property list"]
    problems = []
    if _holds_text(copy, keys["testRootToken"]):
        problems.append(f"the copy still holds {keys['testRootToken']}")
    found_original, found_copy = _xctestrun_ui_targets(original), _xctestrun_ui_targets(copy)
    if len(found_original) != 1 or len(found_copy) != 1 or found_original[0][0] != found_copy[0][0]:
        return problems + [f"not exactly one {UI_TARGET} entry, at the same place in both"]
    target_path, target = found_copy[0]
    original_target = found_original[0][1]
    allowed = [target_path + (keys["targetApp"],), target_path + (keys["dependents"],)] + \
        [target_path + (keys["appEnvironment"], k) for k in keys["searchKeys"]]
    for difference in _plist_differences(original, copy):
        if not any(difference[:len(a)] == a for a in allowed):
            problems.append(f"the copy changes {'.'.join(str(p) for p in difference) or 'the whole file'}, which must "
                            "stay as in the original")
    if target.get(keys["targetApp"]) != place:
        problems.append(f"{keys['targetApp']} is not the place")
    dependents = target.get(keys["dependents"], [])
    if not isinstance(dependents, list):
        problems.append(f"{keys['dependents']} is not a list")
    else:
        if [p for p in dependents if _is_app_path(p)] != [place]:
            problems.append(f"{keys['dependents']} do not hold exactly the place as the app")
        original_others = [p for p in original_target.get(keys["dependents"], []) if not _is_app_path(p)]
        if [p for p in dependents if not _is_app_path(p)] != original_others:
            problems.append(f"{keys['dependents']} changed more than the app")
    environment = target.get(keys["appEnvironment"])
    if not isinstance(environment, dict):
        problems.append(f"the UI test target has no {keys['appEnvironment']}")
    else:
        for key in keys["searchKeys"]:
            if environment.get(key) != search_dir:
                problems.append(f"{key} is not the half's build (a search path left as it was?)")
        if not _under(search_dir, test_root):
            for key, value in sorted(environment.items()):
                if key not in keys["searchKeys"] and ("DYLD" in key or "PATH" in key) and test_root in str(value):
                    problems.append(f"{key} still names the current build")
    host = target.get(keys["testHost"])
    if not (isinstance(host, str) and _under(host, test_root)):
        problems.append(f"{keys['testHost']} is not in the current build")
    bundle = target.get(keys["testBundle"])
    if not (isinstance(bundle, str) and (_under(bundle, test_root) or bundle.startswith(keys["testHostToken"] + "/"))):
        problems.append(f"{keys['testBundle']} is not in the current build")
    return problems


def upgrade_xctestrun_pair_problems(test_root, legacy_search, upgraded_search, place):
    """UX-3 across the copies: the 1.x half searches a build outside the current one, the 2.0.0 half the current one,
    so the two differ (6.2: copies that name the same build fail), and the place is in neither build."""
    problems = []
    if legacy_search == test_root or _under(legacy_search, test_root):
        problems.append("the 1.x half searches the current build")
    if not _under(upgraded_search, test_root):
        problems.append("the 2.0.0 half does not search the current build")
    if legacy_search == upgraded_search:
        problems.append("both halves search the same build")
    if _under(place, test_root) or _under(place, legacy_search):
        problems.append("the place is inside a build")
    return problems


def upgrade_xctestrun_copies(source_bytes, test_root, place, legacy_search, upgraded_search):
    """({half: bytes}, problems) of both copies (UX-3). Every path is a real absolute one."""
    copies = {}
    problems = upgrade_xctestrun_pair_problems(test_root, legacy_search, upgraded_search, place)
    for half, search in (("legacy", legacy_search), ("upgraded", upgraded_search)):
        copies[half] = upgrade_xctestrun(source_bytes, test_root, place, search)
        problems += [f"{half}: {p}" for p in
                     upgrade_xctestrun_problems(source_bytes, copies[half], test_root, place, search)]
    return copies, problems


# --- The upgrade test's commands (8): each reads its inputs from arguments and files and prints its record -------

def _print_record(record):
    print(json.dumps(public_record(record), ensure_ascii=False))


def _append_facts(path, group, half, facts):
    if path:
        with open(path, "a", encoding="utf-8") as out:
            out.write(json.dumps(dict({"group": group, "half": half}, **facts), ensure_ascii=False) + "\n")


def _read_records(path):
    return [public_record(json.loads(line.strip())) for line in _read(path).splitlines() if line.strip().startswith("{")]


def cmd_upgrade_tag(args):
    """UX-1 (this Mac, reads only): the tag names the fixed commit."""
    passed = legacy_tag_commit(args.repo) == LEGACY_COMMIT
    if not passed:
        print(f"  FAIL the tag {LEGACY_TAG} does not name the fixed commit", file=sys.stderr)
    _print_record(upgrade_check_record(upgrade_check_name("upgradeTag"), passed))
    return 0 if passed else 1


def cmd_legacy_tree_hash(args):
    print(legacy_tree_hash(args.repo, args.commit))
    return 0


def cmd_upgrade_tree_hash(args):
    """UX-2 (the VM): the hash of the unpacked 1.x tree; with --expected, its record."""
    actual = folder_tree_hash(args.dir)
    if args.expected is None:
        print(actual)
        return 0
    passed = actual == args.expected
    if not passed:
        print("  FAIL the 1.x tree in the VM is not the fixed commit's", file=sys.stderr)
    _print_record(upgrade_check_record(upgrade_check_name("upgradeLegacyTree"), passed))
    return 0 if passed else 1


def cmd_upgrade_check(args):
    """The steps, the declarations and the enumeration (8, the VM step 2)."""
    problems = upgrade_tables_problems(parse_enumeration(_read(args.enumeration)),
                                       parse_declarations(_read(args.declarations)))
    for problem in problems:
        _say(f"  FAIL {problem}")
    _print_record(upgrade_check_record(upgrade_check_name("upgradeTables"), not problems, "NTK-RUNNER:upgradeTables"))
    return 1 if problems else 0


def cmd_upgrade_plan(args):
    identifiers = parse_enumeration(_read(args.enumeration))
    declarations = parse_declarations(_read(args.declarations))
    plan = make_upgrade_plan(args.where, identifiers, declarations, args.group, args.head, args.mac_tree,
                             file_sha256(args.declarations),
                             json.loads(_read(args.runner_files)) if args.runner_files else None,
                             {"osVersion": args.os_version, "osBuild": args.os_build, "xcode": args.xcode})
    _write_json(args.plan, plan)
    print(f"[upgrade] {args.where}: {len(plan['invocations'])} halves of group(s) {','.join(plan['groups'])}, "
          f"{len(plan['excluded'])} excluded")
    for entry in plan["excluded"]:
        print(f"  EXCLUDE {key_from_enumeration_id(entry['id'])} {entry['reason']}")
    return 0


def cmd_upgrade_xctestrun(args):
    """UX-3 (the VM step 3): writes legacy.xctestrun and upgraded.xctestrun in --out-dir, only when both pass."""
    source = pathlib.Path(args.source)
    out_dir = pathlib.Path(args.out_dir).resolve()
    test_root = str(source.parent.resolve())
    problems = []
    if out_dir == source.parent.resolve():
        problems.append("the copies must not sit next to the original (xctestrun_of relies on one there)")
    copies, more = upgrade_xctestrun_copies(source.read_bytes(), test_root, os.path.realpath(args.place),
                                            os.path.realpath(args.legacy_products),
                                            os.path.realpath(args.upgraded_products))
    problems += more
    for problem in problems:
        _say(f"  FAIL {problem}")
    if not problems:
        for half, data in copies.items():
            (out_dir / UPGRADE_XCTESTRUN_NAMES[half]).write_bytes(data)
    _print_record(upgrade_check_record(upgrade_check_name("upgradeXctestrun"), not problems))
    return 1 if problems else 0


def cmd_upgrade_framework(args):
    """UX-4 before a half: the placed app's framework. --not-placed: ditto or lsregister failed (6.1)."""
    info = None
    if not args.not_placed:
        try:
            with open(pathlib.Path(args.app) / UPGRADE_FRAMEWORK_PLIST, "rb") as f:
                info = plistlib.load(f)
        except Exception:  # noqa: BLE001 - an unreadable Info.plist fails the record
            info = None
    passed, ident, version = upgrade_framework_facts(args.half, info)
    _append_facts(args.facts, args.group, args.half, {"frameworkId": ident, "frameworkVersion": version})
    name = upgrade_check_name("upgradeFramework", args.group, args.half)
    if args.not_placed:
        _print_record(upgrade_check_record(name, False, "NTK-RUNNER:upgradeInstall"))
        return 1
    if not passed:
        print(f"  FAIL the {args.half} half's framework is not {' '.join(UPGRADE_FRAMEWORKS[args.half])}", file=sys.stderr)
    _print_record(upgrade_check_record(name, passed))
    return 0 if passed else 1


def cmd_registered_under(args):
    """The number of registered copies of the sample's and the C ABI's apps and runners at or under --root (with
    --paths: their paths, one a line; the VM only, they never leave it). A run folder may hold either profile's."""
    if not args.root.startswith("/"):
        return _fail("--root must be an absolute path")
    ids = {profile[name] for profile in PROFILES.values() for name in ("SAMPLE_BUNDLE_ID", "RUNNER_BUNDLE_ID")}
    paths = registered_under(_read(args.dump), ids, args.root)
    if args.paths:
        for path in paths:
            print(path)
    else:
        print(len(paths))
    return 0


def cmd_upgrade_copies(args):
    """UX-5 before a half: the registered copies of the sample, counted inside the run folder too."""
    copies = upgrade_copies(_read(args.dump), SAMPLE_BUNDLE_ID, args.place, args.run_root)
    passed = upgrade_copies_passed(copies)
    _append_facts(args.facts, args.group, args.half, {"installedMark": copy_mark(args.place),
                                                      "registeredCopies": len(copies), "registeredOnlyAtPlace": passed})
    if not passed:
        print(f"  FAIL {len(copies)} registered copies: " + ", ".join(f"{c['where']} {c['mark']}" for c in copies),
              file=sys.stderr)
    _print_record(upgrade_check_record(upgrade_check_name("upgradeCopies", args.group, args.half), passed))
    return 0 if passed else 1


def cmd_upgrade_half_log(args):
    """After a half's `record`: its records again (a 1.x half's test failed by NTK-RUNNER:upgradeFireAt when its fireAt
    line is not right; 6.1), the running copy's mark as a fact, and for a 1.x half the fireAt to hand to the 2.0.0
    half (--fire-at-out). Exit 1 when the 2.0.0 half must not run for want of a fireAt."""
    plan = _load_plan(args.plan)
    if not _is_upgrade_plan(plan):
        return _fail("not an upgrade plan")
    invocation = plan["invocations"][args.index]
    log_text = _read(args.log) if pathlib.Path(args.log).is_file() else ""
    records = _read_records(args.records)
    _append_facts(args.facts, invocation["group"], invocation["half"], {"runningMark": upgrade_running_mark(log_text)})
    if invocation["half"] != "legacy":
        for record in records:
            _print_record(record)
        return 0
    if not args.fire_at_out or args.started is None or args.ended is None:
        return _fail("a 1.x half needs --started, --ended and --fire-at-out")
    fire_at, why = upgrade_fire_at(log_text, args.started, args.ended)
    if fire_at is None:
        print(f"  FAIL NTK-RUNNER:upgradeFireAt {why}", file=sys.stderr)
        records = upgrade_fire_at_failed(records, invocation["name"])
    for record in records:
        _print_record(record)
    if fire_at is None:
        return 1
    pathlib.Path(args.fire_at_out).write_text(f"{fire_at}\n", encoding="utf-8")
    return 0


def cmd_upgrade_json(args):
    """upgrade.json from the facts (UG-20): written only when every value is of the closed vocabulary."""
    path = pathlib.Path(args.facts)
    lines = [json.loads(line) for line in _read(path).splitlines() if line.strip()] if path.is_file() else []
    document, problems = upgrade_document(args.where, lines)
    for problem in problems:
        _say(f"  FAIL {problem}")
    if problems:
        return _fail("NTK-RUNNER:upgradeInstall upgrade.json was not written: a value outside its vocabulary")
    _write_json(args.out, document)
    print(f"[upgrade] upgrade.json: {sum(len(g['halves']) for g in document['groups'])} halves")
    return 0


def cmd_upgrade_json_check(args):
    """upgrade.json as it came back from the VM, before it is kept: its vocabulary, and with --plan the evidence."""
    try:
        document = json.loads(_read(args.file))
    except (OSError, ValueError):
        return _fail("upgrade.json cannot be read")
    problems = upgrade_document_problems(document, _load_plan(args.plan) if args.plan else None)
    for problem in problems:
        _say(f"  FAIL {problem}")
    return 1 if problems else 0


def upgrade_summary(args, plan):
    """The summary of an upgrade run (UG-13 (4)): no #buttonCoverage, no baseline read or compared, only the planned
    halves in scope; every required record exactly once; PASS only when every record passed and upgrade.json holds the
    evidence. Halves not run (runStopped) and late halves (NTK-PRECONDITION:upgradeTiming) fail, and are named apart."""
    if args.save_baseline or args.approved:
        return _fail("an upgrade run keeps no baseline and needs no approval (UG-13)")
    results = [json.loads(line) for line in open(args.results, encoding="utf-8") if line.strip()]
    counts = {}
    for record in results:
        counts[record["result"]] = counts.get(record["result"], 0) + 1
    print(f"[upgrade] {plan['where']}: {len(results)} results: " +
          ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    for record in results:
        if record["result"] == "passed":
            continue
        codes = record.get("codes", [])
        if record.get("kind") == "runStopped":
            word = "NOT RUN (runStopped)"
        elif "NTK-PRECONDITION:upgradeTiming" in codes:
            word = "LATE (upgradeTiming: apart from the product's failures, never a pass)"
        else:
            word = "FAILED"
        print(f"  {word} {record['test']} {' '.join(codes)}".rstrip())
    for entry in plan["excluded"]:
        print(f"  EXCLUDED {key_from_enumeration_id(entry['id'])}: {entry['reason']}")
    problems = upgrade_summary_problems(plan, results)
    all_passed = bool(results) and all(r["result"] == "passed" for r in results)
    if not args.upgrade_json or not pathlib.Path(args.upgrade_json).is_file():
        problems.append("no upgrade.json")
    else:
        try:
            document = json.loads(_read(args.upgrade_json))
        except ValueError:
            document = None
        # The evidence is checked once every record passed; before that the run has failed anyway.
        problems += [f"upgrade.json: {p}" for p in upgrade_document_problems(document, plan if all_passed else None)]
    for problem in problems:
        _say(f"  FAILED (incomplete) {problem}")
    for group, passed in upgrade_group_verdicts(plan, results).items():
        print(f"  group {group}: {'PASS' if passed else 'FAIL'}")
    failed = bool(problems) or not all_passed
    print(f"[upgrade] {'FAIL' if failed else 'PASS'}")
    return 1 if failed else 0


# --- The C ABI's tests in the VM (test_mac.sh --capi; C ABI design part 2, 12.1 and 12.5) -------------------------

# The four ways MacLibraryCApiTests and MacLibraryCApiHostlessTests run, in this order: no sanitizer, ASan, TSan, and
# x86_64 under Rosetta (no sanitizer).
CAPI_VARIANTS = ("normal", "asan", "tsan", "x86_64")
# The Xcode the C ABI compiles with (`@c`; C ABI design part 2, 5.6): its own xcodebuild in the VM, chosen for the C
# ABI's runs only. The VM profiles' Xcode stays what they qualify (TB-2 review v1 A-2).
CAPI_XCODE = "26.6"
# The runtime a framework built with the variant loads (otool -L), macOS's names.
CAPI_SANITIZER_RUNTIME = {"asan": "libclang_rt.asan_osx_dynamic.dylib", "tsan": "libclang_rt.tsan_osx_dynamic.dylib"}
_ANY_SANITIZER_RUNTIME = re.compile(r"libclang_rt\.\w*san\w*\.dylib")
# What a sanitizer prints when it reports (compiler-rt's own forms), as scripts/ios/ios_capi_runner.py reads them.
_CAPI_SANITIZER = r"(?:Address|Thread|UndefinedBehavior|Leak)Sanitizer"
CAPI_SANITIZER_REPORT = re.compile(
    r"(?:ERROR|WARNING): " + _CAPI_SANITIZER + r"|SUMMARY: " + _CAPI_SANITIZER + r"|" + _CAPI_SANITIZER + r":DEADLYSIGNAL"
    + r"|" + _CAPI_SANITIZER + r": CHECK failed:" + r"|FATAL: " + _CAPI_SANITIZER
    + r"|FATAL: Memory layout is incompatible with TSan" + r"|ThreadSanitizer: reported [1-9]\d* warnings?"
    + r"|==\d+==ERROR:" + r"|: runtime error: ")
# The reasons a variant failed. Only these names leave the VM: a sanitizer's lines and the test output can hold
# paths of the VM, so they stay in its run folder (3.4).
CAPI_CODES = ("build", "noResult", "exit", "summary", "failedTests", "skippedTests", "noTests", "sanitizer", "runtime",
              "otool", "names")
# A test's name as it may leave the VM: its target, its suites and its function, all from this repository's sources.
CAPI_TEST_NAME = re.compile(r"^[A-Za-z_]\w*(?:/[A-Za-z_]\w*)+\((?:\w+:)*\)$", re.A)
# The names a full `--capi` run had (`--capi --baseline`): the same in both VMs, so there is one file.
CAPI_NAMES = "test_mac.capi.names.json"


def capi_test_names(tests_text):
    """The names of the tests of a result bundle (`xcresulttool get test-results tests`), `<target>/<suite>/<test>`,
    or None when there is no list or a name has another form."""
    names = []

    def walk(node, bundle):
        if node.get("nodeType") == "Unit test bundle":
            bundle = node.get("name", "")
        if node.get("nodeType") == "Test Case":
            names.append(f"{bundle}/{node.get('nodeIdentifier')}")
        for child in node.get("children", []):
            walk(child, bundle)
    try:
        for node in json.loads(tests_text or "").get("testNodes", []):
            walk(node, "")
    except (ValueError, AttributeError):
        return None
    return sorted(names) if names and all(CAPI_TEST_NAME.match(n) for n in names) else None


def capi_unit_record(variant, exit_code, summary_text, log_text, otool_texts, tests_text):
    """One variant's record: PASS when xcodebuild ended with 0, the summary has every test passed and none skipped,
    the log has no sanitizer report, both frameworks load the variant's sanitizer runtime and no other, and the names of
    its tests can be read."""
    if variant not in CAPI_VARIANTS:
        raise RunnerError(f"unknown variant {variant}")
    codes, tests = [], 0
    if exit_code != 0:
        codes.append("exit")
    try:
        summary = json.loads(summary_text) if summary_text is not None else None
    except ValueError:
        summary = None
    if not isinstance(summary, dict):
        codes.append("summary")
    else:
        total = summary.get("totalTestCount")
        if not isinstance(total, int) or total <= 0:
            codes.append("noTests")
        else:
            tests = total
            if summary.get("passedTests") != total or summary.get("failedTests", 0) != 0 or summary.get("result") != "Passed":
                codes.append("failedTests")
            if summary.get("skippedTests", 0) != 0 or summary.get("expectedFailures", 0) != 0:
                codes.append("skippedTests")
    if log_text is None or any(CAPI_SANITIZER_REPORT.search(line) for line in log_text.splitlines()):
        codes.append("sanitizer")
    wanted = [CAPI_SANITIZER_RUNTIME[variant]] if variant in CAPI_SANITIZER_RUNTIME else []
    if len(otool_texts) != 2 or any(text is None for text in otool_texts):
        codes.append("otool")
    elif any(sorted(set(_ANY_SANITIZER_RUNTIME.findall(text))) != wanted for text in otool_texts):
        codes.append("runtime")
    names = capi_test_names(tests_text)
    if names is None:
        codes.append("names")
    return {"variant": variant, "status": "FAIL" if codes else "PASS", "tests": tests, "codes": codes, "names": names or []}


def capi_xcode_ok(version_line):
    """Whether the first line of `xcodebuild -version` is Xcode 26.6 (26.6 or 26.6.x)."""
    return bool(re.fullmatch(r"Xcode " + re.escape(CAPI_XCODE) + r"(\.\d+)?", (version_line or "").strip()))


def capi_xcode_used(versions):
    """(capiXcode, problems): the one Xcode the C ABI's variants were built with in the VM, as each build reported it
    after its check (`NTK-VM capi xcode`), apart from the VM's default (TB-2 review v2 B). None when no variant was
    built; a version that is not 26.6, or variants built with different ones, are problems."""
    found = sorted(set(versions or []))
    problems = [f"FAIL a C ABI build with Xcode {v}, not {CAPI_XCODE}" for v in found if not capi_xcode_ok(f"Xcode {v}")]
    if len(found) > 1:
        problems.append(f"FAIL the variants were built with different Xcodes: {', '.join(found)}")
    return (found[0] if len(found) == 1 else (" ".join(found) or None)), problems


def cmd_capi_xcode_check(args):
    if not capi_xcode_ok(args.version):
        print(f"not Xcode {CAPI_XCODE}")
        return 1
    print(f"Xcode {CAPI_XCODE}")
    return 0


def capi_record(record):
    """The record exactly as it may leave the VM, or RunnerError: these keys and these values only."""
    if not isinstance(record, dict) or set(record) != {"variant", "status", "tests", "codes", "names"}:
        raise RunnerError("a C ABI record with keys outside its form")
    if record["variant"] not in CAPI_VARIANTS or record["status"] not in ("PASS", "FAIL"):
        raise RunnerError("a C ABI record with an unknown variant or status")
    if type(record["tests"]) is not int or record["tests"] < 0:
        raise RunnerError("a C ABI record whose test count is not a count")
    codes = record["codes"]
    if not isinstance(codes, list) or not all(code in CAPI_CODES for code in codes) or len(set(codes)) != len(codes):
        raise RunnerError("a C ABI record with a code outside its form")
    if not isinstance(record["names"], list) or not all(isinstance(n, str) and CAPI_TEST_NAME.match(n) for n in record["names"]):
        raise RunnerError("a C ABI record with a test name outside its form")
    if (record["status"] == "PASS") != (not codes):
        raise RunnerError("a C ABI record whose status and codes disagree")
    return dict(record)


def capi_summary(records, variants):
    """(passed, lines): every variant once, in order, each PASS, and all with the same number of tests (the same
    tests ran four ways)."""
    lines, passed = [], True
    by_variant = {}
    for record in records:
        if record["variant"] in by_variant:
            lines.append(f"FAIL {record['variant']}: recorded twice")
            passed = False
        by_variant[record["variant"]] = record
    for variant in variants:
        record = by_variant.get(variant)
        if record is None:
            lines.append(f"FAIL {variant}: no record")
            passed = False
            continue
        detail = f" ({' '.join(record['codes'])})" if record["codes"] else ""
        lines.append(f"{record['status']} {variant}: {record['tests']} tests{detail}")
        passed = passed and record["status"] == "PASS"
    extra = sorted(set(by_variant) - set(variants))
    if extra:
        lines.append(f"FAIL records of variants not run: {', '.join(extra)}")
        passed = False
    counts = {by_variant[v]["tests"] for v in variants if v in by_variant}
    if len(counts) > 1:
        lines.append(f"FAIL the variants ran different numbers of tests: {sorted(counts)}")
        passed = False
    names = [set(by_variant[v]["names"]) for v in variants if v in by_variant and by_variant[v]["status"] == "PASS"]
    differ = sorted(set.union(*names) - set.intersection(*names)) if names else []
    if differ:
        lines.append(f"FAIL {len(differ)} test(s) did not run in every variant, first: {differ[0]}")
        passed = False
    return passed, lines


def capi_names_summary(records, baseline_dir, save, passed):
    """(passed, lines): the tests that ran against the names a full run saved, or, with `save`, saves them. A test that
    is gone fails the run; a new one is only shown."""
    path = pathlib.Path(baseline_dir) / CAPI_NAMES
    names = sorted({n for record in records if record["status"] == "PASS" for n in record["names"]})
    if save:
        if not passed:
            return False, ["[baseline] not saved: the run has failures"]
        before = set(json.loads(_read(path))["tests"]) if path.is_file() else set()
        _write_json(path, {"tests": names})
        return True, [f"  REMOVED {n} (no longer in the baseline)" for n in sorted(before - set(names))] + \
            [f"[baseline] saved {path.name} ({len(names)} names)"]
    if not path.is_file():
        return False, [f"[baseline] FAILED: there is no {path.name}: a test that is gone would not be seen (--baseline)"]
    saved = set(json.loads(_read(path))["tests"])
    gone, added = sorted(saved - set(names)), sorted(set(names) - saved)
    lines = [f"[baseline] {path.name}: added={len(added)}, removed={len(gone)}"]
    lines += [f"  ADDED {n}" for n in added] + [f"  REMOVED {n} (did not run)" for n in gone]
    return passed and not gone, lines + ([f"[baseline] FAILED: {len(gone)} test(s) did not run"] if gone else [])


def _optional_text(path):
    p = pathlib.Path(path)
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None


def cmd_capi_unit_record(args):
    record = capi_unit_record(args.variant, args.exit_code, _optional_text(args.summary_json), _optional_text(args.log),
                              [_optional_text(path) for path in args.otool or []], _optional_text(args.tests_json))
    print(json.dumps(capi_record(record)))
    return 0


def cmd_capi_not_run(args):
    if args.code not in ("build", "noResult"):
        raise RunnerError("unknown reason")
    print(json.dumps(capi_record({"variant": args.variant, "status": "FAIL", "tests": 0, "codes": [args.code],
                                  "names": []})))
    return 0


def cmd_capi_accept(args):
    """Re-checks the records that came back from the VM before they are kept: a line outside the form stops the run."""
    count = 0
    with open(args.results, "a", encoding="utf-8") as out:
        for line in sys.stdin:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                record = capi_record(json.loads(line))
            except ValueError as e:
                raise RunnerError(f"a C ABI result line that is not JSON ({e})")
            out.write(json.dumps(record, sort_keys=True) + "\n")
            count += 1
            detail = f" ({' '.join(record['codes'])})" if record["codes"] else ""
            print(f"  {record['status']} {record['variant']}: {record['tests']} tests{detail}")
    if count != 1:
        raise RunnerError(f"{count} C ABI records for one variant")
    return 0


def cmd_capi_summary(args):
    records = [capi_record(json.loads(line)) for line in open(args.results, encoding="utf-8") if line.strip()]
    variants = args.variants.split()
    passed, lines = capi_summary(records, variants)
    capi_xcode, problems = capi_xcode_used(args.capi_xcode)
    lines += problems
    passed, more = capi_names_summary(records, args.baseline_dir, args.save_baseline, passed and not problems)
    lines += more
    for line in lines:
        print(f"  {line}")
    print(f"  Xcode: the VM's default {args.vm_xcode}, the C ABI's {capi_xcode or 'none (no variant built)'}")
    # The VM's default Xcode (its profile's) and the one the C ABI was built and run with are kept apart.
    _write_json(args.out, {"head": args.head, "macTree": args.mac_tree, "os": args.os, "vmXcode": args.vm_xcode,
                           "capiXcode": capi_xcode, "variants": variants, "records": records, "passed": passed})
    print(f"[capi] {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


# --- Profiles: whose UI tests run (test_mac.sh --capi-ui; C ABI design part 2, 12.2) ---------------------------

# The values above that name the sample's UI tests. The sample profile is exactly them, as they are written above
# (a self-test pins their digest); the capi profile is the C ABI's UI tests of `MacLibraryCApiUITests`, under the
# same closed source rules (6.1) with its own trusted part, and nothing of the sample's tables: no frozen file, no
# notification stage, no qualification probe, no OS-only or deferred test. A process uses one profile, chosen
# before its command runs (`--profile`); a plan of another profile names it, and a command refuses a plan of a
# profile it does not run.
PROFILE_NAMES = ("UI_TARGET", "SAMPLE_BUNDLE_ID", "RUNNER_BUNDLE_ID", "BASE_CLASS", "FEATURES", "ALSO_FEATURES", "UI_CLASSES",
                 "NOTIFICATION_CLASSES", "PERMISSION_CLASS", "PERMISSION_ORDER", "PRIVACY_CLASS", "SEPARATE_CLASSES",
                 "QUALIFICATION_CLASSES", "SCRIPT_ONLY_CLASSES", "WATCH_TEST", "MAIL_CLASS", "NO_SAMPLE_CLASSES", "CLASS_MINIMUMS",
                 "CLASS_ANY_OF", "VM_ONLY_TESTS", "OS_ONLY_TESTS", "MAC_DEFERRED_TESTS", "QUALIFICATION_ONLY_TESTS",
                 "ENVIRONMENT_EXCLUSIONS", "FROZEN_FILES", "FROZEN_METHODS", "BASE_FILE", "TRUSTED_FILES",
                 "FROZEN_DANGEROUS_COUNTS", "TEST_FILE_DANGEROUS_ALLOWANCES", "FROZEN_IDENTIFIER_COUNTS", "RUN_APPS",
                 "_PUBLIC_TEST", "UI_TEST_TARGET_NAME", "BASELINE_PREFIX", "COVERAGE_KIND")
# The sample's button coverage reads the screens' `ButtonName` enums; the capi's the app's rows.
COVERAGE_KIND = "sample"
SAMPLE_PROFILE = {name: globals()[name] for name in PROFILE_NAMES}
CAPI_UI_TARGET = "MacLibraryCApiUITests"
# Pinned on 2026-11-30 (TB-4, `--capi-ui`), and again the same day after Codex's --capi-ui review v1 (A-1: the VM gate
# of the base and the app, `VMGate.swift`, the same file as the app's; B-1: the sample's check before a press and its
# fixture rule, `CApiOverlay.swift`, and `CApiApp` driving the panels in the fixture), and after review v2 B-1 (the
# sample's fixture column of `Panels.fixtureItem` and its column scrolling, in `CApiApp`). Copies of the sample's trusted
# files with the names of the target (`CApiUITestCase` from `SampleUITestCase`, `StepCode`,
# `UnexpectedInterruptionGuard`), the ported overlay check, and the driver of the C ABI's UI test app (`CApiApp`).
# Pinned again on 2026-11-30 for TB-6: the sample's Notification Center driver and its pure rules ported
# (`CApiNotificationCenter.swift` from `NotificationCenterUI.swift`, `CApiNotificationRules.swift` from
# `NotificationRules.swift`, without the sample's own tables and its U-30 probes), the sample's labels of Notification
# Center and `frontmostPID` in `CApiOverlay.swift`, and the notification rows, state, focus and `activate` in
# `CApiApp.swift`. Again for TB-6's cold start: `VMGate.swift` takes the run's marker as well (the same five copies),
# `CApiApp.swift` the `showLater` row and the sample's cold start steps, `CApiNotificationRules.swift` its banner.
# Again for CD3: `CApiApp.swift` reads the alert's icon until two screenshots in a row are the same (the VM runs: the
# alert was still appearing right after it was found). `CApiNotificationRules.swift` again for the closing root of 15
# (the sample's NotificationRules, N22). `CApiApp.swift` and `CApiOverlay.swift` again for the 26 VM runs (CC1: the
# woken app's copy mark read after its window and once it is there; CH1: Copy waited for, the picker's buttons named on a
# failure, service titles only), and for that review's B-1 (identifiers too only from a fixed table). Again for TB-7
# review v1: `VMGate.swift` (B-1 the whole marker
# matched, CR refused; B-2 one descriptor with O_NOFOLLOW, fstat, a bounded read, the fact before the file), the copy
# mark of the cold start (A-1: `LaunchCopy` and `SHA256Digest` in `CApiNotificationRules.swift`, `expectedLaunchCopy`
# in `CApiUITestCase.swift`, `checkLaunchCopy` in `CApiApp.swift`). Again on 2026-12-01 for the 15 VM's CD1 (the suppression
# checkbox pressed while the alert was appearing): `CApiApp.swift` waits until what a press into an alert, a panel or the
# picker hits has settled (`waitSettled`, two reads in a row the same), and reads the checkbox back on. Again on
# 2026-12-05 for that fix's Codex review v1 (stage 3): `waitSettled` reads the alert's element the press hits, not the
# whole alert (B-1), and a read that ends at or after the limit on a monotonic clock never counts as settled (B-2);
# after that fix's review (A), every wait in the file that reads until something holds (`waitUntil`, `settledIcon`,
# Copy, the check before a press) takes the same limit, one `ReadLimit`.
CAPI_TRUSTED_FILES = {
    "Support/CApiApp.swift": "e40174b004d397e39930db09f602a044b76d5f479e5e1d3268676763509e4435",
    "Support/CApiNotificationCenter.swift": "4e50b6428de97860f707419ce7d1c811c0d1eac6d9a0f919733abc249de24b83",
    "Support/CApiNotificationRules.swift": "6c9c14b0728757353fd7a9cac94188bb5b098447b576e0dfb87f3a370aec1eff",
    "Support/CApiOverlay.swift": "11bfa61db853f179fb181825174db3eed94125eea308d4b16cc652ec9adab972",
    "Support/CApiUITestCase.swift": "490da4a89d1d6cc466dfef410f44fd0b527422aa201ca40b4977b80d9d734774",
    "Support/StepCode.swift": "883914ccda37b35ee6470b5d7234582f1dbc7a74c4d717cebaafd51c5499f122",
    "Support/UnexpectedInterruptionGuard.swift": "97c3648d0f92de1d39574d541582821421b3ec3d91be3bcb9e5e09cd2bff7bd7",
    "Support/VMGate.swift": "0871d84aa480e1c489d59bfd83b38da2e664e932b6a7ed3734e7746de4ce2e62",
}
CAPI_PROFILE = dict(SAMPLE_PROFILE, **{
    "UI_TARGET": CAPI_UI_TARGET,
    "SAMPLE_BUNDLE_ID": "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp",
    "RUNNER_BUNDLE_ID": "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITests.xctrunner",
    "BASE_CLASS": "CApiUITestCase",
    "FEATURES": ("Dialog", "Notification", "Share"),
    "ALSO_FEATURES": {},
    "UI_CLASSES": (("CApiSupportRuleTests", COMMON_FEATURE), ("DialogCApiUITests", "Dialog"),
                   ("NotificationCApiUITests", "Notification"), ("NotificationColdStartCApiUITests", "Notification"),
                   ("ShareCApiUITests", "Share")),
    # TB-6: the sample's notification stage with the C ABI's classes. The permission tests run first, one per call, each
    # after `ncreset` (the app's permission reset in the VM), ending authorized; the notification tests one per call,
    # `ncui` before the first.
    "NOTIFICATION_CLASSES": ("NotificationCApiUITests", "NotificationColdStartCApiUITests"),
    "PERMISSION_CLASS": "NotificationPermissionCApiUITests",
    "PERMISSION_ORDER": ("testCP1_requestPermissionDontAllow", "testCP2_requestPermissionAllow"),
    "PRIVACY_CLASS": "",
    "SEPARATE_CLASSES": (("NotificationPermissionCApiUITests", "Notification"),),
    "QUALIFICATION_CLASSES": (),
    "SCRIPT_ONLY_CLASSES": (),
    # The watch (U-20) of a capi run that selects `notification`: its N4, CN0.
    "WATCH_TEST": "NotificationCApiUITests/testCN0_showImmediateBanner",
    "MAIL_CLASS": "",
    "NO_SAMPLE_CLASSES": ("CApiSupportRuleTests",),
    "CLASS_MINIMUMS": {"NotificationCApiUITests": {"notification"},
                       "NotificationColdStartCApiUITests": {"notification", "coldstart"},
                       "NotificationPermissionCApiUITests": {"notification", "ncsettings"},
                       "ShareCApiUITests": {"sharepicker"}},
    "CLASS_ANY_OF": {},
    "VM_ONLY_TESTS": frozenset(),
    # TB-7: the picker's Copy exists on macOS 26 only (the sample's S2, M-3).
    "OS_ONLY_TESTS": {"ShareCApiUITests/testCH1_pickerCopyCompletes": "26"},
    "MAC_DEFERRED_TESTS": {},
    "QUALIFICATION_ONLY_TESTS": {stage: frozenset() for stage in QUALIFICATION_ONLY_TESTS},
    "ENVIRONMENT_EXCLUSIONS": {where: {} for where in ENVIRONMENT_EXCLUSIONS},
    "FROZEN_FILES": {},
    "FROZEN_METHODS": {},
    "BASE_FILE": "Support/CApiUITestCase.swift",
    "TRUSTED_FILES": CAPI_TRUSTED_FILES,
    "FROZEN_DANGEROUS_COUNTS": {},
    "TEST_FILE_DANGEROUS_ALLOWANCES": {},
    "FROZEN_IDENTIFIER_COUNTS": {},
    "RUN_APPS": ("dd-ui/Build/Products/Debug/MacLibraryCApiUITestApp.app",
                 "dd-ui/Build/Products/Debug/MacLibraryCApiUITests-Runner.app"),
    "_PUBLIC_TEST": re.compile(r"^(MacLibraryCApiUITests/[A-Za-z_][A-Za-z0-9_]*/test[A-Za-z0-9_]*"
                               r"|MacLibraryCApiUITests(/[A-Za-z0-9_/]+)?#[A-Za-z]+)$"),
    "UI_TEST_TARGET_NAME": "MacLibraryCApiUITestApp",
    "BASELINE_PREFIX": "test_mac.capi-ui.baseline",
    "COVERAGE_KIND": "rows",
})
PROFILES = {"sample": SAMPLE_PROFILE, "capi": CAPI_PROFILE}
CURRENT_PROFILE = "sample"


def apply_profile(name):
    """Sets the module's values to the profile's (every name of PROFILE_NAMES)."""
    global CURRENT_PROFILE
    if name not in PROFILES:
        raise RunnerError(f"unknown profile {name}")
    globals().update(PROFILES[name])
    CURRENT_PROFILE = name


def _load_plan(path):
    """A plan of this process's profile (a sample plan has no profile key)."""
    plan = json.loads(_read(path))
    if plan.get("profile", "sample") != CURRENT_PROFILE:
        raise RunnerError(f"a plan of the {plan.get('profile', 'sample')} profile, and this run is of the {CURRENT_PROFILE} profile")
    return plan


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--profile", choices=tuple(PROFILES), default="sample")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("check-sources")
    p.add_argument("--tests-dir", required=True)
    p.add_argument("--pbxproj", required=True)
    p.set_defaults(func=cmd_check_sources)

    p = sub.add_parser("hashes")
    p.add_argument("--tests-dir", required=True)
    p.set_defaults(func=cmd_hashes)

    p = sub.add_parser("tart-check")
    p.add_argument("--ps", required=True)
    p.add_argument("--vm", required=True)
    p.set_defaults(func=cmd_tart_check)

    p = sub.add_parser("vm-qualify")
    p.add_argument("--where", default="vm", choices=tuple(VM_PROFILES))
    p.add_argument("--facts", required=True)
    p.add_argument("--ps", required=True)
    p.add_argument("--vm", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--uuid-out", required=True)
    p.add_argument("--qualification", default="")
    p.set_defaults(func=cmd_vm_qualify)

    p = sub.add_parser("preflight")
    p.add_argument("--where", required=True, choices=WHERE_VALUES)
    p.add_argument("--enumeration", required=True)
    p.add_argument("--unit-enumeration")
    p.add_argument("--tests-dir", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--allow", default="")
    p.add_argument("--os-build", default="")
    p.add_argument("--xcode", default="")
    p.add_argument("--baseline", action="store_true")
    p.add_argument("--feature", default="")
    p.add_argument("--qualification", default="")
    p.add_argument("--os-major", required=True)
    p.add_argument("--os-version", default="")
    p.add_argument("--head", required=True)
    p.add_argument("--mac-tree", required=True)
    p.add_argument("--unit", choices=("0", "1"), required=True)
    p.add_argument("--plan", required=True)
    p.add_argument("--baseline-dir", required=True)
    p.add_argument("--runner-files", default="")
    p.add_argument("--name-each-test", action="store_true")
    p.add_argument("--lsregister")
    p.add_argument("--stale")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--approval-out")
    p.set_defaults(func=cmd_preflight)

    p = sub.add_parser("approve")
    p.add_argument("--plan", required=True)
    p.add_argument("--approved", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--ledger-for-self-test", help=argparse.SUPPRESS)
    p.set_defaults(func=cmd_approve)

    p = sub.add_parser("gate")
    p.add_argument("--plan", required=True)
    p.add_argument("--approved", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--ledger-for-self-test", help=argparse.SUPPRESS)
    p.set_defaults(func=cmd_gate)

    p = sub.add_parser("invocations")
    p.add_argument("--plan", required=True)
    p.set_defaults(func=cmd_invocations)

    p = sub.add_parser("only-testing")
    p.add_argument("--plan", required=True)
    p.add_argument("--index", type=int)
    p.add_argument("--unit", type=int)
    p.set_defaults(func=cmd_only_testing)

    p = sub.add_parser("record")
    p.add_argument("--plan", required=True)
    p.add_argument("--index", type=int, required=True)
    p.add_argument("--tests-json")
    p.add_argument("--summary-json")
    p.add_argument("--exit-code", type=int, required=True)
    p.add_argument("--timed-out", default="0")
    p.add_argument("--tests-dir", required=True)
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("check-call")
    p.add_argument("--plan", required=True)
    p.add_argument("--root", required=True)
    p.add_argument("--kind", required=True, choices=("build", "unit", "ui"))
    p.add_argument("--index", type=int, default=0)
    p.add_argument("arguments", nargs=argparse.REMAINDER)
    p.set_defaults(func=cmd_check_call)

    p = sub.add_parser("unit-record")
    p.add_argument("--plan", required=True)
    p.add_argument("--index", type=int, required=True)
    p.add_argument("--summary-json")
    p.add_argument("--tests-json", required=True)
    p.add_argument("--exit-code", type=int, required=True)
    p.add_argument("--tests-dir", required=True)
    p.set_defaults(func=cmd_unit_record)

    p = sub.add_parser("not-run")
    p.add_argument("--plan", required=True)
    p.add_argument("--from-index", type=int)
    p.add_argument("--index", type=int, action="append", default=[])
    p.add_argument("--kind", required=True, choices=tuple(STOP_CODES))
    p.set_defaults(func=cmd_not_run)

    p = sub.add_parser("accept")
    p.add_argument("--results", required=True)
    p.set_defaults(func=cmd_accept)

    p = sub.add_parser("coverage")
    p.add_argument("--plan", required=True)
    p.add_argument("--sample-dir", required=True)
    p.add_argument("--attachments-root", required=True)
    p.set_defaults(func=cmd_coverage)

    p = sub.add_parser("check-build")
    p.add_argument("--products", required=True)
    p.add_argument("--tests-dir", required=True)
    p.add_argument("--enumeration", required=True)
    p.add_argument("--otool-objc", required=True)
    p.add_argument("--otool-load", required=True)
    p.set_defaults(func=cmd_check_build)

    p = sub.add_parser("fixture-create")
    p.add_argument("--dir", required=True)
    p.set_defaults(func=cmd_fixture_create)

    p = sub.add_parser("fixture-manifest")
    p.add_argument("--dir", required=True)
    p.set_defaults(func=cmd_fixture_manifest)

    p = sub.add_parser("fixture-compare")
    p.add_argument("--before", required=True)
    p.add_argument("--after", required=True)
    p.set_defaults(func=cmd_fixture_compare)

    p = sub.add_parser("notification-class")
    p.add_argument("--class", dest="cls", required=True)
    p.set_defaults(func=cmd_notification_class)

    p = sub.add_parser("copy-mark")
    p.add_argument("--app", required=True)
    p.set_defaults(func=cmd_copy_mark)

    p = sub.add_parser("lsregister")
    p.add_argument("--dump", required=True)
    p.add_argument("--run-root", default="")
    p.add_argument("--repo-root", default="")
    p.add_argument("--derived-root", default="")
    p.add_argument("--paths", action="store_true")
    p.add_argument("--out")
    p.set_defaults(func=cmd_lsregister)

    p = sub.add_parser("marker")
    p.add_argument("--root", required=True)
    p.add_argument("--run-id", default="")
    p.add_argument("--pid", type=int)
    p.add_argument("--role", default="")
    p.add_argument("--expect-under", default="")
    p.add_argument("--launching", action="store_true")
    p.set_defaults(func=cmd_marker)

    p = sub.add_parser("stale")
    p.add_argument("--scan-root", required=True)
    p.add_argument("--current-root", default="")
    p.add_argument("--list", action="store_true")
    p.add_argument("--clean", action="store_true")
    p.add_argument("--plan")
    p.add_argument("--approved")
    p.add_argument("--repo")
    p.add_argument("--out")
    p.add_argument("--ledger-for-self-test", help=argparse.SUPPRESS)
    p.set_defaults(func=cmd_stale)

    p = sub.add_parser("stop-current")
    p.add_argument("--root", required=True)
    p.add_argument("--ledger-for-self-test", help=argparse.SUPPRESS)
    p.set_defaults(func=cmd_stop_current)

    p = sub.add_parser("make-run-folder")
    p.add_argument("--scan-root", required=True)
    p.add_argument("--plan")
    p.add_argument("--run-id", required=True)
    p.add_argument("--approved", required=True)
    p.add_argument("--ledger-for-self-test", help=argparse.SUPPRESS)
    p.set_defaults(func=cmd_make_run_folder)

    p = sub.add_parser("settle")
    p.add_argument("--root", required=True)
    p.add_argument("--seconds", type=float, default=15.0)
    p.set_defaults(func=cmd_settle)

    p = sub.add_parser("settle-report")
    p.add_argument("--pgid", type=int, required=True)
    p.add_argument("--seconds", type=float, default=15.0)
    p.add_argument("--log", required=True)
    p.set_defaults(func=cmd_settle_report)

    p = sub.add_parser("settle-summary")
    p.add_argument("--log", required=True)
    p.set_defaults(func=cmd_settle_summary)

    p = sub.add_parser("runner-hashes")
    p.add_argument("--dir", required=True)
    p.set_defaults(func=cmd_runner_hashes)

    p = sub.add_parser("runner-hashes-match")
    p.add_argument("--vm", required=True)
    p.add_argument("--snapshot", required=True)
    p.set_defaults(func=cmd_runner_hashes_match)

    p = sub.add_parser("approval-stale")
    p.add_argument("--approved", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_approval_stale)

    p = sub.add_parser("tmp-names")
    p.add_argument("--dir", required=True)
    p.add_argument("--out")
    p.add_argument("--compare")
    p.set_defaults(func=cmd_tmp_names)

    p = sub.add_parser("private")
    p.add_argument("--scan-root", default="")
    p.add_argument("--dir", default="")
    p.add_argument("--own", type=int)
    p.set_defaults(func=cmd_private)

    p = sub.add_parser("audit-check")
    p.add_argument("--repo", required=True)
    p.set_defaults(func=cmd_audit_check)

    p = sub.add_parser("audit-hash")
    p.add_argument("--repo", required=True)
    p.set_defaults(func=cmd_audit_hash)

    p = sub.add_parser("tree-hash")
    p.add_argument("--repo")
    p.add_argument("--dir")
    p.set_defaults(func=cmd_tree_hash)

    p = sub.add_parser("file-list")
    p.add_argument("--repo", required=True)
    p.set_defaults(func=cmd_file_list)

    p = sub.add_parser("summary")
    p.add_argument("--plan", required=True)
    p.add_argument("--environment", required=True)
    p.add_argument("--results", required=True)
    p.add_argument("--baseline-dir", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--approved")
    p.add_argument("--save-baseline", action="store_true")
    p.add_argument("--upgrade-json")
    p.set_defaults(func=cmd_summary)

    # The upgrade test (test_mac.sh --upgrade; the upgrade test design, chapter 8).
    p = sub.add_parser("upgrade-tag")
    p.add_argument("--repo", required=True)
    p.set_defaults(func=cmd_upgrade_tag)

    p = sub.add_parser("legacy-tree-hash")
    p.add_argument("--repo", default=".")
    p.add_argument("--commit", default=LEGACY_COMMIT)
    p.set_defaults(func=cmd_legacy_tree_hash)

    p = sub.add_parser("upgrade-tree-hash")
    p.add_argument("dir")
    p.add_argument("--expected")
    p.set_defaults(func=cmd_upgrade_tree_hash)

    p = sub.add_parser("upgrade-check")
    p.add_argument("--enumeration", required=True)
    p.add_argument("--declarations", required=True)
    p.set_defaults(func=cmd_upgrade_check)

    p = sub.add_parser("upgrade-plan")
    p.add_argument("--where", required=True, choices=tuple(UPGRADE_STEPS))
    p.add_argument("--enumeration", required=True)
    p.add_argument("--declarations", required=True)
    p.add_argument("--group", choices=UPGRADE_GROUPS)
    p.add_argument("--plan", required=True)
    p.add_argument("--head")
    p.add_argument("--mac-tree")
    p.add_argument("--runner-files")
    p.add_argument("--os-version")
    p.add_argument("--os-build")
    p.add_argument("--xcode")
    p.set_defaults(func=cmd_upgrade_plan)

    p = sub.add_parser("upgrade-xctestrun")
    p.add_argument("--source", required=True)
    p.add_argument("--place", required=True)
    p.add_argument("--legacy-products", required=True)
    p.add_argument("--upgraded-products", required=True)
    p.add_argument("--out-dir", required=True)
    p.set_defaults(func=cmd_upgrade_xctestrun)

    p = sub.add_parser("upgrade-framework")
    p.add_argument("--group", required=True, choices=UPGRADE_GROUPS)
    p.add_argument("--half", required=True, choices=UPGRADE_HALVES)
    p.add_argument("--app")
    p.add_argument("--not-placed", action="store_true")
    p.add_argument("--facts")
    p.set_defaults(func=cmd_upgrade_framework)

    p = sub.add_parser("upgrade-copies")
    p.add_argument("--group", required=True, choices=UPGRADE_GROUPS)
    p.add_argument("--half", required=True, choices=UPGRADE_HALVES)
    p.add_argument("--dump", required=True)
    p.add_argument("--place", required=True)
    p.add_argument("--run-root", required=True)
    p.add_argument("--facts")
    p.set_defaults(func=cmd_upgrade_copies)

    p = sub.add_parser("registered-under")
    p.add_argument("--dump", required=True)
    p.add_argument("--root", required=True)
    p.add_argument("--paths", action="store_true")
    p.set_defaults(func=cmd_registered_under)

    p = sub.add_parser("upgrade-half-log")
    p.add_argument("--plan", required=True)
    p.add_argument("--index", type=int, required=True)
    p.add_argument("--log", required=True)
    p.add_argument("--records", required=True)
    p.add_argument("--started", type=int)
    p.add_argument("--ended", type=int)
    p.add_argument("--fire-at-out")
    p.add_argument("--facts")
    p.set_defaults(func=cmd_upgrade_half_log)

    p = sub.add_parser("upgrade-json")
    p.add_argument("--where", required=True, choices=tuple(UPGRADE_STEPS))
    p.add_argument("--facts", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_upgrade_json)

    p = sub.add_parser("upgrade-json-check")
    p.add_argument("--file", required=True)
    p.add_argument("--plan")
    p.set_defaults(func=cmd_upgrade_json_check)

    p = sub.add_parser("capi-unit-record")
    p.add_argument("--variant", required=True, choices=CAPI_VARIANTS)
    p.add_argument("--summary-json", required=True)
    p.add_argument("--tests-json", required=True)
    p.add_argument("--exit-code", required=True, type=int)
    p.add_argument("--log", required=True)
    p.add_argument("--otool", action="append")
    p.set_defaults(func=cmd_capi_unit_record)

    p = sub.add_parser("capi-xcode-check")
    p.add_argument("--version", required=True)
    p.set_defaults(func=cmd_capi_xcode_check)

    p = sub.add_parser("capi-not-run")
    p.add_argument("--variant", required=True, choices=CAPI_VARIANTS)
    p.add_argument("--code", required=True, choices=("build", "noResult"))
    p.set_defaults(func=cmd_capi_not_run)

    p = sub.add_parser("capi-accept")
    p.add_argument("--results", required=True)
    p.set_defaults(func=cmd_capi_accept)

    p = sub.add_parser("capi-summary")
    p.add_argument("--results", required=True)
    p.add_argument("--variants", required=True)
    p.add_argument("--head", required=True)
    p.add_argument("--mac-tree", required=True)
    p.add_argument("--os", required=True)
    p.add_argument("--vm-xcode", required=True)
    p.add_argument("--capi-xcode", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--baseline-dir", required=True)
    p.add_argument("--save-baseline", action="store_true")
    p.set_defaults(func=cmd_capi_summary)

    args = parser.parse_args(argv)
    if args.profile != CURRENT_PROFILE:
        apply_profile(args.profile)
    try:
        return args.func(args)
    except RunnerError as e:
        return _fail(str(e))
    except Exception as e:  # noqa: BLE001 - a traceback would show this Mac's paths (Claude B-13)
        return _fail(f"NTK-RUNNER:internal {type(e).__name__} in {args.command}", 2)


if __name__ == "__main__":
    sys.exit(main())
