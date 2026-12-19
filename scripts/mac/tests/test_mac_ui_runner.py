"""Self-tests of scripts/mac/mac_ui_runner.py and the order of scripts/mac/test_mac.sh.

The runner keeps the UI tests off the parts of the user's own Mac they were not allowed to touch and
checks that the VM is the qualified one (macOS UI test design, U-9, 3.4 and 6.3). A runner that
quietly selects too much, or a check that quietly stops checking, looks exactly like one that works,
so every case here breaks one decision on purpose (design chapter 7, the runner's rows) and asserts
that it is caught, next to the near-miss that must pass.

On this Mac nothing here reaches the operating system's real operations: before the runner is imported,
os.kill, os.killpg and every subprocess but `git` and a `/bin/bash` with a PATH of three harmless tools are
replaced by guards that fail the test (review v1: Claude A-3, Codex B-4). The cleanup of run folders is
tested through a fake port (the runner has no way to signal there at all: review v5). The one exception
is RealProcessesInTheVM: only when the two facts of the VM hold (kern.hv_vmm_present 1 and a VirtualMac
model; this Mac skips it), it starts the supervisor perl with sh and sleep and signals those, its own
children only (review v4: Codex B-3; v5: Codex C-1). The script's VM half (`--in-vm`) is never run: a bash with `--in-vm` passes the
guard only for a truncated copy of the prelude whose fact readers are fakes (review v2: Claude B-2,
Codex A-1, B-4). The `--in-vm` path cannot be narrowed by PATH (it starts again with its own PATH). The mutation
harness runs these tests in the VM only (scripts/mac/tests/mac_ui_runner_mutations.py).

The fixtures in fixtures/mac_ui_runner/ are real output of Xcode 26.3 in the VM (macOS 15.8.3), stage
0d (2026-11-23; enumeration.json and the otool files taken again on 2026-11-28 in the 15 VM with the U-30 probes
and the rule tests; all seven taken again on 2026-11-30 in the 15 VM from the 1b tree feb7eceb), with the VM's home
folder replaced by <home>:
  enumeration.json        -enumerate-tests -test-enumeration-style flat -test-enumeration-format json
                          (the UI tests and MacLibraryExampleTests)
  unit-enumeration.json   the same for the MacLibrary scheme (MacLibraryTests)
  otool-ov.txt, otool-l.txt
                          otool -arch arm64 -ov / -l of MacLibraryExampleUITests.xctest
  xcresult-dialog-tests.json, xcresult-dialog-summary.json
                          xcresulttool get test-results tests / summary of the DialogUITests call
  xcresult-unit-tests.json
                          the same for MacLibraryTests (Swift Testing)

Run: python3 -m unittest scripts/mac/tests/test_mac_ui_runner.py
"""

import argparse
import io
import json
import os
import pathlib
import plistlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout

# --- Guards: no real signal, process list, removal, LaunchServices or ssh from these tests -------------

_REAL_POPEN = subprocess.Popen



def function_body_swift(text, name):
    """The text of the Swift function `name` (from its `func` line to the next line that closes it at the same depth)."""
    start = text.index(f"func {name}(")
    depth = 0
    for index in range(text.index("{", start), len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[start:index + 1]
    raise AssertionError(f"no end of {name}")

class OsOperationReached(AssertionError):
    pass


def _guard_kill(*args, **kwargs):
    raise OsOperationReached("a self-test reached os.kill / os.killpg")


_REAL_SCRIPT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "test_mac.sh"))


def _prelude_copy(path):
    """A truncated copy of the script's VM prelude made by PreludeLauncher: it ends right after the
    prelude and holds nothing of the VM half."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return False
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    # Nothing destructive may be in it either, whatever moved in the script (review v3: Claude C-6).
    if re.search(r"\b(rm|pkill|killall|kill|defaults|lsregister|tart|ssh)\b", code):
        return False
    return "PRELUDE-PASSED" in text and "in_vm_main" not in text and "vm_clean" not in text \
        and os.path.realpath(path) != _REAL_SCRIPT


def _allowed_command(args, env):
    argv = [args] if isinstance(args, str) else list(args)
    if not argv:
        return False
    if argv[0] == "git":
        return True
    if argv[0] == "/bin/bash":
        script = next((a for a in argv[1:] if not a.startswith("-")), "")
        if any(a.startswith("--in-vm") for a in argv[1:]):
            # The VM half is never run here (review v2: Claude B-2); only the prelude's truncated copy is.
            return _prelude_copy(script)
        return env is not None and set(env.get("PATH", "").split(":")) <= {env.get("HOME")}
    return False


class _GuardedPopen(_REAL_POPEN):
    def __init__(self, args, *rest, **kwargs):
        if not _allowed_command(args, kwargs.get("env")):
            raise OsOperationReached(f"a self-test reached a subprocess: {args!r}"[:200])
        super().__init__(args, *rest, **kwargs)


os.kill = _guard_kill
os.killpg = _guard_kill
subprocess.Popen = _GuardedPopen

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ('mac',)]
import mac_ui_runner as r  # noqa: E402


def _guard_libproc(*args, **kwargs):
    raise OsOperationReached("a self-test reached the real process table (libproc)")


# The process table is read through libproc (review v6): on this Mac the self-tests never read it. Only
# RealProcessesInTheVM, in the VM, takes the real one explicitly.
_REAL_LIBPROC = r.LibProc
r.LibProc = _guard_libproc

# Every plan of this Mac needs the VM checks recorded; the tests that approve set them here.
READY = {k: "recorded in a test" for k in r.MAC_RUN_PREREQUISITES}

HERE = pathlib.Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures" / "mac_ui_runner"
TESTS_DIR = ROOT / "mac" / "MacLibraryExample" / "MacLibraryExampleUITests"
SAMPLE_DIR = ROOT / "mac" / "MacLibraryExample" / "MacLibraryExample"
PBXPROJ = ROOT / "mac" / "MacLibraryExample" / "MacLibraryExample.xcodeproj" / "project.pbxproj"
SCRIPT = ROOT / "scripts" / "mac" / "test_mac.sh"
SOURCE_TEXT = (ROOT / "scripts" / "mac" / "mac_ui_runner.py").read_text()
VOCABULARY = r.step_vocabulary((TESTS_DIR / r.STEP_CODE_FILE).read_text(encoding="utf-8"))


def fixture(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


def declarations():
    return r.parse_declarations((TESTS_DIR / r.DECLARATIONS_FILE).read_text(encoding="utf-8"))


def enumeration():
    return r.parse_enumeration(fixture("enumeration.json"))


# The upgrade test's seven (the upgrade test design, 5.5, UG-12) are not in the sources yet: the self-tests that need the
# tree as it will be add them to the real enumeration and declarations, each only when it is not there already (so
# these helpers stay right after enumeration.json is taken again with them).
UPGRADE_KEYS = [f"UpgradeUITests/{method}" for _, method in r.UPGRADE_METHODS]


def upgrade_enumeration():
    ids = enumeration()
    return ids + [r.enumeration_id_from_key(k) for k in UPGRADE_KEYS if r.enumeration_id_from_key(k) not in ids]


def without_upgrade():
    """The real enumeration without the upgrade test's class (a tree before it, for the checks that refuse one)."""
    return [i for i in enumeration() if "/UpgradeUITests/" not in i]


def upgrade_declarations():
    table = declarations()
    for step, _ in r.UPGRADE_METHODS:
        table.setdefault(r.upgrade_step_key(step), sorted(r.upgrade_declaration(step)))
    return table


def ident(key):
    return r.enumeration_id_from_key(key)


def keys_of(identifiers):
    return [r.key_from_enumeration_id(i) for i in identifiers]


def enumeration_json(identifiers, extra=()):
    tests = [{"identifier": i} for i in identifiers] + [{"identifier": e} for e in extra]
    return json.dumps({"errors": [], "values": [{"disabledTests": [], "enabledTests": tests}]})


class Names(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(r.key_from_enumeration_id("MacLibraryExampleUITests/DialogUITests/testD1_x()"), "DialogUITests/testD1_x")
        self.assertEqual(r.key_from_node_id("DialogUITests/testD1_x()"), "DialogUITests/testD1_x")
        for bad in ("MacLibraryExampleTests/A/testB()", "MacLibraryExampleUITests/A/testB", "MacLibraryExampleUITests/A/helper()",
                    "MacLibraryExampleUITests/A/B/testC()"):
            with self.assertRaises(r.RunnerError, msg=bad):
                r.key_from_enumeration_id(bad)


class Enumeration(unittest.TestCase):
    def test_the_real_enumeration_matches_the_declarations(self):
        ids = upgrade_enumeration()
        # 135 taken in the VM (+ 4 SupportRuleTests (v7, vm26), the 5 U-30 probes (mac26 4, mac26-reply 1) and 1b
        # (D18-D21, S18-S20, N25)), the upgrade test's 7 (UG-12) and its 4 SupportRuleTests (added to the fixture
        # with the sources, 2026-12-05; the fixture is taken again in the VM at the next full run).
        self.assertEqual(len(ids), 146)
        self.assertEqual(r.check_enumeration(ids, upgrade_declarations()), [])
        self.assertEqual(r.check_enumeration(enumeration(), declarations()), [])
        self.assertEqual(sorted(k for k in keys_of(enumeration()) if k.startswith("UpgradeUITests/")), sorted(UPGRADE_KEYS))

    def test_unit_tests_and_the_base_class_are_dropped(self):
        ids = enumeration()[:2]
        text = enumeration_json(ids, extra=("MacLibraryExampleTests/Foo/testBar()", "MacLibraryExampleUITests/SampleUITestCase"))
        self.assertEqual(r.parse_enumeration(text), ids)

    def test_another_class_without_methods_stops(self):
        with self.assertRaises(r.RunnerError):
            r.parse_enumeration(enumeration_json([], extra=("MacLibraryExampleUITests/Helper",)))

    def test_errors_disabled_and_two_configurations_stop(self):
        for data in ({"errors": ["x"], "values": []},
                     {"errors": [], "values": [{"disabledTests": [{"identifier": "a"}], "enabledTests": []}]},
                     {"errors": [], "values": [{"enabledTests": []}, {"enabledTests": []}]}):
            with self.assertRaises(r.RunnerError):
                r.parse_enumeration(json.dumps(data))

    def test_an_unknown_name_stops(self):
        with self.assertRaises(r.RunnerError):
            r.parse_enumeration(enumeration_json(["MacLibraryExampleUITests/DialogUITests/notATest()"]))

    def test_a_repeated_identifier_is_a_problem(self):
        ids = enumeration()
        self.assertTrue(any("repeats" in p for p in r.check_enumeration(ids + ids[:1], declarations())))

    def test_a_missing_and_an_extra_declaration(self):
        ids = enumeration()
        table = declarations()
        removed = dict(table)
        removed.pop("DialogUITests/testD1_showDialogOK")
        self.assertTrue(any("without a declaration" in p for p in r.check_enumeration(ids, removed)))
        added = dict(table)
        added["DialogUITests/testD99_gone"] = []
        self.assertTrue(any("declarations without a test" in p for p in r.check_enumeration(ids, added)))

    def test_a_new_class_not_listed(self):
        ids = enumeration() + [ident("NewUITests/testA")]
        table = dict(declarations())
        table["NewUITests/testA"] = []
        self.assertTrue(any("classes differ" in p for p in r.check_enumeration(ids, table)))

    def test_class_minimums_and_any_of(self):
        table = dict(declarations())
        table["NotificationColdStartUITests/testNC1_bodyClickLaunches"] = ["notification"]
        self.assertTrue(any("below the minimum" in p for p in r.check_enumeration(enumeration(), table)))
        table = dict(declarations())
        table["ShareUITests/testS1_shareTextPickerEscape"] = []
        self.assertTrue(any("none of" in p for p in r.check_enumeration(enumeration(), table)))

    def test_a_renamed_test_of_a_table_stops(self):
        table = dict(declarations())
        ids = [i for i in enumeration() if "testCB1_" not in i] + [ident("ClipboardPasteUITests/testCB1_renamed")]
        table.pop("ClipboardPasteUITests/testCB1_pasteButtonPastesWithoutConfirmation")
        table["ClipboardPasteUITests/testCB1_renamed"] = ["clipboard"]
        self.assertTrue(any("tables name tests that are not declared" in p for p in r.check_enumeration(ids, table)))

    def test_frozen_methods(self):
        ids = [i for i in enumeration() if "testACallerSuppliedPasteboardNameIsNotShown" not in i]
        table = {k: v for k, v in declarations().items() if "testACallerSupplied" not in k}
        self.assertTrue(any("frozen list" in p for p in r.check_enumeration(ids, table)))

    def test_declarations_reject_repeats_and_unknown_categories(self):
        for text in ('{"schema": 1, "tests": {"A/testA": [], "A/testA": []}}',
                     '{"schema": 1, "tests": {"A/testA": ["camera"]}}',
                     '{"schema": 1, "tests": {"A/testA": ["panels", "panels"]}}',
                     '{"schema": 2, "tests": {}}',
                     '{"schema": 1, "tests": {"A/helper": []}}'):
            with self.assertRaises(r.RunnerError, msg=text):
                r.parse_declarations(text)


class Selection(unittest.TestCase):
    # The deferral is checked with no target verified (the table before U-30); the table as it is now is checked
    # in TwoVMs.
    def setUp(self):
        self._verified = r.MAC_VERIFIED_TARGETS
        r.MAC_VERIFIED_TARGETS = frozenset()

    def tearDown(self):
        r.MAC_VERIFIED_TARGETS = self._verified

    def mac(self, allowed=r.MAC_CATEGORIES, feature=None, verified=None, qualification=None):
        return r.select_tests(enumeration(), declarations(), "mac", "26", allowed, feature, verified, qualification)

    def test_this_mac_never_selects_vm_only_or_deferred_tests(self):
        selected, excluded = self.mac()
        keys = set(keys_of(selected))
        table = declarations()
        self.assertFalse([k for k in keys if set(table[k]) & set(r.VM_ONLY_CATEGORIES)])
        self.assertFalse(keys & set(r.MAC_DEFERRED_TESTS))
        self.assertEqual(len(selected), 115)  # + the upgrade test's 4 SupportRuleTests (2026-12-05)
        reasons = {r.key_from_enumeration_id(i): reason for i, _, reason in excluded}
        self.assertEqual(reasons["NotificationPermissionUITests/testNP1_requestPermissionAllow"], "vmOnly")
        self.assertEqual(reasons["ShareUITests/testS2_shareTextCopy"], "ownerUnverified")
        self.assertEqual(reasons["NotificationEventUITests/testN24_replyAction"], "macDeferred")
        self.assertTrue(all(reason in r.EXCLUSION_REASONS for reason in reasons.values()))

    def test_every_declared_category_must_be_allowed(self):
        # N18 declares badge and notification: badge alone is not enough ("all", not "any").
        selected, excluded = self.mac(allowed=("badge",))
        self.assertNotIn(ident("NotificationUITests/testN18_setBadgeCount"), selected)
        selected, _ = self.mac(allowed=("badge", "notification"))
        self.assertIn(ident("NotificationUITests/testN18_setBadgeCount"), selected)

    def test_nothing_allowed_runs_only_undeclared_tests(self):
        selected, _ = self.mac(allowed=())
        table = declarations()
        self.assertTrue(selected)
        self.assertFalse([i for i in selected if table[r.key_from_enumeration_id(i)]])

    def test_vm_only_categories_cannot_be_allowed_here(self):
        for category in r.VM_ONLY_CATEGORIES:
            with self.assertRaises(r.RunnerError):
                self.mac(allowed=("panels", category))
        with self.assertRaises(r.RunnerError):
            self.mac(allowed=("camera",))

    def test_the_vm_takes_no_allow_and_runs_everything_of_its_os(self):
        with self.assertRaises(r.RunnerError):
            r.select_tests(enumeration(), declarations(), "vm", "15", ["panels"])
        selected, excluded = r.select_tests(upgrade_enumeration(), upgrade_declarations(), "vm", "15", [])
        self.assertEqual(len(selected), 129)  # + the upgrade test's 4 SupportRuleTests (2026-12-05)
        probes = set().union(*r.QUALIFICATION_ONLY_TESTS.values())
        # The upgrade test is scriptOnly before it is osOnly (UG-12): all seven, UC2 and UC2b too.
        self.assertEqual(sorted(k for k in keys_of(i for i, _, _ in excluded) if k not in probes and k not in UPGRADE_KEYS),
                         sorted(k for k in r.OS_ONLY_TESTS if k not in UPGRADE_KEYS))
        self.assertTrue(all(reason == ("qualificationOnly" if r.key_from_enumeration_id(i) in probes else
                                       "scriptOnly" if r.key_from_enumeration_id(i) in UPGRADE_KEYS else "osOnly")
                            for i, _, reason in excluded))
        self.assertEqual(sorted(k for k in keys_of(i for i, _, _ in excluded) if k in UPGRADE_KEYS), sorted(UPGRADE_KEYS))

    def test_where_is_vm_or_mac_only(self):
        with self.assertRaises(r.RunnerError):
            r.select_tests(enumeration(), declarations(), "simulator", "15", [])

    def test_an_unchecked_target_keeps_a_test_deferred(self):
        selected, _ = self.mac(verified={"pickerCopy"})
        self.assertIn(ident("ShareUITests/testS2_shareTextCopy"), selected)
        self.assertNotIn(ident("NotificationEventUITests/testN24_replyAction"), selected)
        selected, _ = self.mac(verified={"notificationMenuItem"})
        self.assertIn(ident("NotificationEventUITests/testN23_openAction"), selected)
        self.assertNotIn(ident("NotificationEventUITests/testN24_replyAction"), selected)
        selected, _ = self.mac(verified={"notificationMenuItem", "replyInBanner"})
        self.assertIn(ident("NotificationEventUITests/testN24_replyAction"), selected)

    def test_feature_keeps_the_common_classes(self):
        selected, _ = self.mac(feature="Dialog")
        classes = {r.class_of(k) for k in keys_of(selected) if k not in r.ALSO_FEATURES}
        self.assertEqual(classes, {"DialogUITests", "SupportRuleTests", "NavigationUITests", "IdentifierInventoryUITests"})

    def test_several_features_are_their_union_and_a_test_of_two_features_runs_with_either(self):
        def keys(feature):
            return set(keys_of(r.select_tests(enumeration(), declarations(), "vm", "15", [], feature)[0]))
        self.assertEqual(r.parse_features("Share,Dialog,Share"), "Dialog,Share")
        self.assertIsNone(r.parse_features(""))
        self.assertEqual(keys("Dialog,Share"), keys("Dialog") | keys("Share"))
        self.assertEqual(keys(",".join(r.FEATURES)), keys(None))
        key, = r.ALSO_FEATURES
        for feature, there in (("Dialog", True), ("Share", True), ("Clipboard", False)):
            self.assertEqual(key in keys(feature), there, feature)
        for wrong in ("dialog", "Dialog,", ",", "Common"):
            with self.subTest(wrong), self.assertRaises(r.RunnerError):
                r.parse_features(wrong)

    def test_the_tables_are_the_ones_of_test_features_json(self):
        # The names decide the feature (scripts/common/feature_names.py); these tables also hold an order and stages.
        sys.path.insert(0, str(ROOT / "scripts" / "common"))
        import feature_names
        table = feature_names.load()
        self.assertEqual(sorted(table["features"]), sorted(r.FEATURES))
        for profile in (r.SAMPLE_PROFILE, r.CAPI_PROFILE):
            for name, feature in profile["UI_CLASSES"] + profile["SEPARATE_CLASSES"]:
                with self.subTest(name):
                    self.assertEqual(feature_names.feature_of(name, table["features"]) or r.COMMON_FEATURE, feature)
        self.assertEqual({k: tuple(v) for k, v in table["also"]["mac"].items()}, r.ALSO_FEATURES)

    def test_the_watch_comes_first_and_only_with_notification(self):
        selected, _ = self.mac()
        invocations = r.build_invocations(enumeration(), selected, "mac")
        self.assertEqual(invocations[0]["stage"], "watch")
        self.assertEqual(invocations[0]["expected"], [r.WATCH_TEST])
        self.assertTrue(all(len(inv["expected"]) == 1 for inv in invocations))
        selected, _ = self.mac(allowed=(), feature="Dialog")
        invocations = r.build_invocations(enumeration(), selected, "mac")
        self.assertFalse([inv for inv in invocations if inv["stage"] == "watch"])
        self.assertNotIn(r.WATCH_TEST, [k for inv in invocations for k in inv["expected"]])

    def test_a_plan_with_notification_tests_needs_the_watch(self):
        without_watch = [i for i in enumeration() if i != ident(r.WATCH_TEST)]
        with self.assertRaises(r.RunnerError):
            r.make_plan("mac", without_watch, declarations(), r.MAC_CATEGORIES, None, "26", "h", "t", [], False, None, ui_on_this_mac=True)
        # Without notification allowed, N1 and N17 (declaring nothing) run without the watch.
        plan = r.make_plan("mac", without_watch, declarations(), (), None, "26", "h", "t", [], False, None, ui_on_this_mac=True)
        self.assertIn(ident("NotificationUITests/testN1_permissionIsAuthorized"), plan["selected"])

    def test_make_plan_refuses_an_empty_selection_on_this_mac(self):
        table = {k: (["notification"] if not v else v) for k, v in declarations().items()}
        with self.assertRaises(r.RunnerError):
            r.make_plan("mac", enumeration(), table, (), None, "26", "h", "t", [], False, None, ui_on_this_mac=True)

    def test_vm_invocations_follow_6_3(self):
        selected, _ = r.select_tests(enumeration(), declarations(), "vm", "15", [])
        invocations = r.build_invocations(enumeration(), selected, "vm")
        stages = [inv["stage"] for inv in invocations]
        self.assertEqual(stages[:3], ["permission"] * 3)
        self.assertEqual([inv["name"].split("/")[1] for inv in invocations[:3]], list(r.PERMISSION_ORDER))
        self.assertTrue(all(inv["prepare"] == ["ncreset"] for inv in invocations[:3]))
        self.assertEqual(stages[-1], "privacy")
        notification = [inv for inv in invocations if inv["class"] in r.NOTIFICATION_CLASSES]
        self.assertTrue(all(len(inv["expected"]) == 1 for inv in notification))
        self.assertEqual(notification[0]["expected"], [r.WATCH_TEST])
        self.assertEqual([inv["prepare"] for inv in notification if inv["prepare"]], [["ncui"]] * 3)
        share = [inv for inv in invocations if inv["class"] == "ShareUITests"]
        self.assertEqual(share[-1]["after"], ["stopMail"])
        named = sorted(k for inv in invocations for k in inv["expected"])
        self.assertEqual(named, sorted(keys_of(selected)))

    def test_name_each_test_in_the_vm(self):
        selected, _ = r.select_tests(enumeration(), declarations(), "vm", "15", [])
        invocations = r.build_invocations(enumeration(), selected, "vm", name_each_test=True)
        self.assertTrue(all(len(inv["expected"]) == 1 for inv in invocations if inv["stage"] != "privacy"))

    def test_only_testing_is_never_empty_or_a_class(self):
        with self.assertRaises(r.RunnerError):
            r.only_testing_arguments({"name": "x", "onlyTesting": []})
        with self.assertRaises(r.RunnerError):
            r.only_testing_arguments({"name": "x", "onlyTesting": ["MacLibraryExampleUITests/DialogUITests"]})
        self.assertEqual(r.only_testing_arguments({"name": "x", "onlyTesting": [ident("DialogUITests/testD1_showDialogOK")]}),
                         ["-only-testing:" + ident("DialogUITests/testD1_showDialogOK")])

    def test_the_second_check_before_xcodebuild(self):
        self.assertTrue(r.mac_selection_leaks([ident("ShareUITests/testS2_shareTextCopy")], ["clipboard", "sharepicker"]))
        self.assertFalse(r.mac_selection_leaks([ident("ShareUITests/testS1_shareTextPickerEscape")], ["sharepicker"]))

    def test_qualification_tests_are_only_in_their_stage(self):
        old = r.QUALIFICATION_ONLY_TESTS
        try:
            r.QUALIFICATION_ONLY_TESTS = {"mac26": frozenset({"DialogUITests/testD1_showDialogOK"}), "mac26-reply": frozenset(),
                                          "vm-ja": frozenset()}
            selected, excluded = self.mac()
            self.assertNotIn(ident("DialogUITests/testD1_showDialogOK"), selected)
            selected, _ = r.select_tests(enumeration(), declarations(), "vm26", "26", [], qualification="mac26")
            self.assertEqual(selected, [ident("DialogUITests/testD1_showDialogOK")])
            with self.assertRaises(r.RunnerError):        # mac26 runs in the 26 VM (D-21 revised 2026-11-28)
                self.mac(qualification="mac26")
        finally:
            r.QUALIFICATION_ONLY_TESTS = old

    def test_the_mac26_probes_run_only_in_their_stage_one_call_each(self):
        # U-30 mac26 (2026-11-28): MacQualificationProbeTests, never in a normal plan or a baseline.
        probes = sorted(r.QUALIFICATION_ONLY_TESTS["mac26"])
        self.assertEqual(len(probes), 4)
        self.assertTrue(all(p.startswith("MacQualificationProbeTests/") for p in probes))
        self.assertEqual(r.QUALIFICATION_CLASSES, ("MacQualificationProbeTests",))
        for where, major in (("vm", "15"), ("vm26", "26")):
            selected, excluded = r.select_tests(enumeration(), declarations(), where, major, [])
            self.assertFalse(set(keys_of(selected)) & set(probes))
            self.assertTrue({p for p in probes} <= {r.key_from_enumeration_id(i) for i, _, reason in excluded
                                                   if reason == "qualificationOnly"})
        plan = r.make_plan("vm26", enumeration(), declarations(), (), None, "26", "a", "b", [], True, None,
                           qualification="mac26")
        self.assertEqual(sorted(keys_of(plan["selected"])), probes)
        self.assertEqual([i["stage"] for i in plan["invocations"]], ["qualification"] * 4)
        self.assertEqual(plan["unitInvocations"], [])
        self.assertIsNotNone(r.baseline_refusal({"os": "26.6.2", "osBuild": "25G83", "language": "en-US"}, plan, False,
                                                False, keys_of(plan["selected"]), []))


def unit_keys():
    return r.parse_unit_enumeration(fixture("enumeration.json"), (r.EXAMPLE_UNIT_TARGET,)) + \
        r.parse_unit_enumeration(fixture("unit-enumeration.json"), (r.LIBRARY_UNIT_TARGET,))


def mac_plan(allowed=r.MAC_CATEGORIES, audit=None, ready=True):
    old = dict(r.MAC_RUN_PREREQUISITES)
    try:
        if ready:
            r.MAC_RUN_PREREQUISITES.update(READY)
        return r.make_plan("mac", enumeration(), declarations(), allowed, None, "26", "a" * 40, "b" * 64, [], True,
                           audit or {"suites": ["DetectionUseCaseTests"], "expired": False, "hash": "c" * 64},
                           runner_files={"scripts/mac/mac_ui_runner.py": "d" * 64}, declarations_hash="e" * 64,
                           unit_keys=unit_keys(), environment={"osBuild": "25G342", "xcode": "26.6"}, ui_on_this_mac=True)
    finally:
        r.MAC_RUN_PREREQUISITES.clear()
        r.MAC_RUN_PREREQUISITES.update(old)


def unit_only_mac_plan(**extra):
    """A plan of this Mac as the runner's commands make it (no ui_on_this_mac)."""
    args = dict(feature=None, qualification=None, unit=True,
                audit={"suites": ["DetectionUseCaseTests"], "expired": False, "hash": "c" * 64})
    args.update(extra)
    return r.make_plan("mac", enumeration(), declarations(), args.get("allowed", ()), args["feature"], "26", "a" * 40,
                       "b" * 64, [], args["unit"], args["audit"], qualification=args["qualification"],
                       unit_keys=unit_keys())


class NoUIOnThisMac(unittest.TestCase):
    """D-21 revised 2026-11-28: no UI test runs on this Mac; where each way to one stops."""

    def test_a_plan_of_this_mac_selects_no_ui_test(self):
        plan = unit_only_mac_plan()
        self.assertEqual(plan["selected"], [])
        self.assertEqual(plan["invocations"], [])
        self.assertEqual(len(plan["excluded"]), len(enumeration()))
        self.assertEqual({e["reason"] for e in plan["excluded"]}, {"noUIOnThisMac"})
        self.assertIn("noUIOnThisMac", r.EXCLUSION_REASONS)
        self.assertTrue(plan["unitInvocations"])          # the audited unit suites stay as they were (U-29)

    def test_allow_feature_and_qualification_stop_the_plan(self):
        for extra in ({"allowed": ("panels",)}, {"allowed": r.MAC_CATEGORIES}, {"feature": "Dialog"},
                      {"qualification": "mac26"}, {"qualification": "mac26-reply"}):
            with self.assertRaises(r.RunnerError, msg=extra) as raised:
                unit_only_mac_plan(**extra)
            self.assertIn("do not run on this Mac", str(raised.exception))

    def test_a_plan_with_nothing_to_run_stops(self):
        for extra in ({"unit": False}, {"audit": {"suites": [], "expired": True, "hash": None}}):
            with self.assertRaises(r.RunnerError, msg=extra):
                unit_only_mac_plan(**extra)

    def test_no_baseline_and_no_approval_of_ui_tests_here(self):
        plan = unit_only_mac_plan()
        self.assertIsNotNone(r.baseline_refusal({"os": "26.7.3"}, plan, False, False, [], []))
        self.assertEqual(r.make_approval(plan)["tests"], [])
        # The approval path itself stays, and stays closed while a precondition is unchecked.
        self.assertTrue(any("not checked yet" in p for p in r.approval_problems(r.make_approval(plan), plan)))

    def test_the_dry_run_of_this_mac_tells_only_what_happens(self):
        # A plan without a UI test shows no UI line (runner review v7: Claude C-2).
        text = "\n".join(r.dry_run_text(unit_only_mac_plan(), {}, "2026-11-28T00:00+00:00"))
        for line in r.UNIT_ONLY_HAPPENINGS + r.UNIT_ONLY_PREPARATIONS:
            self.assertIn(line, text)
        for lines in list(r.HAPPENINGS.values()) + list(r.PREPARATIONS.values()):
            for line in lines:
                if line not in r.UNIT_ONLY_HAPPENINGS:      # the lines about the runner's own folders are shared
                    self.assertNotIn(line, text)
        old = dict(r.MAC_RUN_PREREQUISITES)
        try:
            r.MAC_RUN_PREREQUISITES.update(READY)
            ui = "\n".join(r.dry_run_text(mac_plan(), {}, "2026-11-28T00:00+00:00"))
        finally:
            r.MAC_RUN_PREREQUISITES.clear()
            r.MAC_RUN_PREREQUISITES.update(old)
        self.assertIn(r.HAPPENINGS[None][0], ui)
        self.assertNotIn(r.UNIT_ONLY_HAPPENINGS[0], ui)

    def test_no_command_of_the_runner_keeps_ui_on_this_mac(self):
        text = (ROOT / "scripts" / "mac" / "mac_ui_runner.py").read_text()
        uses = [l for l in text.splitlines() if "ui_on_this_mac" in l and not l.lstrip().startswith("#")]
        self.assertTrue(uses)
        self.assertFalse([l for l in uses if "ui_on_this_mac=True" in l or "ui_on_this_mac = True" in l])
        self.assertNotIn("ui_on_this_mac", function_body_py(text, "cmd_preflight"))
        self.assertIn("ui_on_this_mac=False", function_signature_py(text, "make_plan"))

    def test_the_shell_refuses_every_way_to_a_ui_test_here(self):
        text = SCRIPT.read_text()
        main = function_body(text, "main")
        self.assertIn('[[ -z "${ALLOW}" && -z "${FEATURE}" && -z "${QUALIFICATION}" && "${BASELINE}" == 0 ]] || \\\n'
                      '      fail "UI tests do not run on this Mac', main)
        self.assertIn('fail "--skip-unit leaves nothing to run on this Mac', main)
        preflight = [l for l in function_body(text, "run_mac").splitlines() if "preflight --where" in l]
        self.assertEqual(len(preflight), 1)
        self.assertIn("--where mac", preflight[0])


def function_body_py(text, name):
    start = text.index(f"\ndef {name}(")
    end = text.find("\ndef ", start + 1)
    return text[start:end]


def function_signature_py(text, name):
    body = function_body_py(text, name)
    return body[:body.index('"""')]


class TwoVMs(unittest.TestCase):
    """D-21 revised 2026-11-28: the macOS 15 VM (--where vm) and the macOS 26 VM (--where vm26)."""

    def test_the_26_vm_runs_the_tests_whose_targets_u30_verified(self):
        # 2026-11-28, mac26 in the 26 VM: the menu item, Copy and the PasteButton passed; Reply (mac26-reply) not yet.
        self.assertEqual(r.MAC_VERIFIED_TARGETS, {"notificationMenuItem", "pickerCopy", "pasteButton"})
        selected, excluded = r.select_tests(enumeration(), declarations(), "vm26", "26", [])
        keys = set(keys_of(selected))
        reasons = {r.key_from_enumeration_id(i): reason for i, _, reason in excluded}
        for key, (reason, targets) in r.MAC_DEFERRED_TESTS.items():
            if "replyInBanner" in targets:
                self.assertEqual(reasons.get(key), reason, key)
            else:
                self.assertIn(key, keys)
        self.assertEqual(sorted(k for k, (_, t) in r.MAC_DEFERRED_TESTS.items() if "replyInBanner" in t),
                         ["NotificationColdStartUITests/testNC3_replyLaunches", "NotificationEventUITests/testN24_replyAction"])

    def test_the_26_vm_runs_the_26_tests_and_keeps_the_deferred_ones(self):
        selected, excluded = r.select_tests(enumeration(), declarations(), "vm26", "26", [], verified_targets=frozenset())
        keys = set(keys_of(selected))
        reasons = {r.key_from_enumeration_id(i): reason for i, _, reason in excluded}
        self.assertIn("NavigationUITests/testM1b_backReturnsToTheMenu", keys)
        self.assertIn("NotificationPermissionUITests/testNP1_requestPermissionAllow", keys)   # VM only: runs here
        for key, (reason, _) in r.MAC_DEFERRED_TESTS.items():
            self.assertEqual(reasons.get(key), reason, key)
        self.assertFalse(keys & set(r.MAC_DEFERRED_TESTS))
        with self.assertRaises(r.RunnerError):
            r.select_tests(enumeration(), declarations(), "vm26", "26", ["panels"])
        selected, _ = r.select_tests(enumeration(), declarations(), "vm26", "26", [],
                                     verified_targets=set(r.PRESS_TARGETS))
        self.assertTrue(set(keys_of(selected)) >= set(r.MAC_DEFERRED_TESTS))

    def test_the_15_vm_never_runs_a_test_of_26(self):
        selected, _ = r.select_tests(enumeration(), declarations(), "vm", "15", [])
        self.assertFalse(set(keys_of(selected)) & {k for k, v in r.OS_ONLY_TESTS.items() if v == "26"})

    def test_qualification_stages_run_in_their_vm(self):
        for stage, where in r.QUALIFICATION_WHERE.items():
            self.assertIn(where, ("vm", "vm26"))
            for other in ("vm", "vm26", "mac"):
                if other != where:
                    with self.assertRaises(r.RunnerError, msg=(stage, other)):
                        r.select_tests(enumeration(), declarations(), other, "26", [], qualification=stage)
        self.assertEqual(r.QUALIFICATION_WHERE["mac26"], "vm26")
        self.assertEqual(r.QUALIFICATION_WHERE["mac26-reply"], "vm26")

    def test_a_vm_qualifies_only_by_its_own_profile(self):
        facts = good_facts()
        self.assertEqual([n for n, ok in r.vm_qualification(facts, "vm") if not ok], [])
        failing = [n for n, ok in r.vm_qualification(facts, "vm26") if not ok]
        self.assertTrue({"osVersion", "xcode", "pinnedUUID"} <= set(failing))
        other = dict(facts, platformUUID="00000000-0000-4000-8000-0000000000F2")
        self.assertEqual([n for n, ok in r.vm_qualification(other, "vm") if not ok], ["pinnedUUID"])
        old = dict(r.VM_PROFILES["vm26"])
        try:   # a profile not set up (None) never qualifies, whatever the facts
            r.VM_PROFILES["vm26"].update(uuidSha256=None, os=None, xcode=None)
            vm26 = dict(facts, osVersion="26.6.2", osBuild="25G83", xcodeVersion="26.6", xcodeBuild="17F113")
            self.assertEqual(sorted(n for n, ok in r.vm_qualification(vm26, "vm26") if not ok),
                             ["osVersion", "pinnedUUID", "xcode"])
            plan = r.make_plan("vm26", enumeration(), declarations(), (), None, "26", "a", "b", [], True, None)
            self.assertIn("--where vm26", r.baseline_refusal({"os": "26.6.2", "osBuild": "25G83", "language": "en-US"},
                                                             plan, False, False, keys_of(plan["selected"]), []))
        finally:
            r.VM_PROFILES["vm26"].clear()
            r.VM_PROFILES["vm26"].update(old)
        self.assertRegex(r.VM_PROFILES["vm26"]["uuidSha256"], r"^[0-9a-f]{64}$")
        self.assertEqual((r.VM_PROFILES["vm26"]["os"], r.VM_PROFILES["vm26"]["xcode"]), (("26.6.2", "25G83"), ("26.6", "17F113")))
        try:   # once set up, the 26 VM passes by its own values and the 15 VM's facts fail there
            r.VM_PROFILES["vm26"].update(uuidSha256=r.sha256_bytes(b"0F0E0D0C-0B0A-4908-8706-050403020100"), os=("26.7.3", "25H1"),
                                         xcode=("26.6", "17F113"))
            vm26 = dict(facts, platformUUID="0F0E0D0C-0B0A-4908-8706-050403020100", osVersion="26.7.3",
                        osBuild="25H1", xcodeVersion="26.6", xcodeBuild="17F113")
            self.assertEqual([n for n, ok in r.vm_qualification(vm26, "vm26") if not ok], [])
            self.assertEqual(sorted(n for n, ok in r.vm_qualification(vm26, "vm") if not ok),
                             ["osVersion", "pinnedUUID", "xcode"])
            self.assertEqual(sorted(n for n, ok in r.vm_qualification(facts, "vm26") if not ok),
                             ["osVersion", "pinnedUUID", "xcode"])
        finally:
            r.VM_PROFILES["vm26"].clear()
            r.VM_PROFILES["vm26"].update(old)
        self.assertEqual(r.VM_PROFILES["vm"]["name"], "ntk-macos-15-new")
        self.assertEqual(r.VM_PROFILES["vm26"]["name"], "ntk-macos-26")

    def test_the_repository_holds_only_the_hash_of_a_vm_uuid(self):
        # Design 3.4: the raw IOPlatformUUID never leaves the run (runner review v7: Claude C-3).
        self.assertRegex(_REAL_VM_UUID_SHA256, r"^[0-9a-f]{64}$")
        uuid = re.compile(r"[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}")
        for path in (ROOT / "scripts" / "mac" / "mac_ui_runner.py", SCRIPT):
            self.assertEqual(uuid.findall(path.read_text()), [], path.name)
        facts = good_facts()
        old = r.VM_PROFILES["vm"]["uuidSha256"]
        try:
            r.VM_PROFILES["vm"]["uuidSha256"] = FAKE_VM_UUID           # the raw value itself does not match
            self.assertIn("pinnedUUID", [n for n, ok in r.vm_qualification(facts, "vm") if not ok])
        finally:
            r.VM_PROFILES["vm"]["uuidSha256"] = old
        self.assertIn("pinnedUUID", [n for n, ok in r.vm_qualification(dict(facts, platformUUID=None), "vm") if not ok])

    def test_baselines_are_per_vm(self):
        self.assertEqual(r.baseline_name("vm26", "26.7.3"), "test_mac.baseline.vm26-26.7.3.json")
        plan = r.make_plan("vm26", enumeration(), declarations(), (), None, "26", "a", "b", [], True, None)
        every = keys_of(plan["selected"])
        refusal = r.baseline_refusal({"os": "26.7.3", "osBuild": "25H1", "language": "en-US"}, plan, False, False,
                                     every, [])
        self.assertIn("--where vm26", refusal)    # another 26 than the profile's: no baseline of the 26 VM
        vm15 = {"os": "15.8.3", "osBuild": "24H241", "language": "en-US"}
        self.assertIsNotNone(r.baseline_refusal(vm15, plan, False, False, every, []))

    def test_the_26_vm_changes_its_notification_settings_through_cfprefsd(self):
        # 2026-11-28: on 26 the settings are usernoted's group container and a direct write is undone; 15 is as before.
        text = SCRIPT.read_text()
        helper = function_body(text, "vm_nc_group")
        self.assertIn('/usr/bin/defaults export "${prefs}" -', helper)
        self.assertIn('/usr/bin/defaults import "${prefs}" "${RUN_DIR}/nc-group-prefs.plist"', helper)
        self.assertNotIn("plistlib.dump(", helper)                          # never the file itself
        reset = function_body(text, "vm_reset_permission")
        self.assertLess(reset.index('if [[ "$(vm_os_major)" -ge 26 ]]; then'), reset.index('vm_nc_group drop "${APP_ID}"'))
        # A settings file that cannot be read or parsed is never taken as "the entry is gone" (vm26 review v1 A-3).
        self.assertIn('vm_nc_group has "${APP_ID}" || found=$?', reset)
        self.assertIn('if [[ "${found}" == 1 ]]; then', reset)
        self.assertIn('case "${rc}" in 0|1) return "${rc}" ;; *) return 2 ;; esac', helper)
        self.assertIn('/usr/bin/defaults export "${prefs}" "${RUN_DIR}/nc-group-read.plist" || { rm -f "${RUN_DIR}/nc-group-read.plist"; return 2; }', helper)
        self.assertIn("except Exception:\n    sys.exit(2)", helper)
        self.assertIn('p = os.path.expanduser("~/Library/Preferences/com.apple.ncprefs.plist")', reset)   # 15 unchanged
        self.assertIn('if ! defaults read com.apple.ncprefs apps 2>/dev/null | grep -qF "${APP_ID}"; then', reset)
        prepare = function_body(text, "vm_prepare")
        self.assertIn('  if [[ "$(vm_os_major)" -ge 26 ]]; then\n    vm_nc_group dnd-off || {', prepare)
        # 26: other apps' notifications are removed before the run, and the removal is checked (2026-11-29).
        # Both OSes (2026-11-29): after the branch, before Notification Center is started again.
        self.assertIn("  fi\n  # 15 and 26 (2026-11-29: the 15 VM held Tips and the decoy probe's notifications as well).\n"
                      "  vm_nc_drop_other_apps\n  vm_restart_notification_ui\n", prepare)
        drop = function_body(text, "vm_nc_drop_other_apps")
        self.assertIn("delete from record where app_id in (select app_id from app where identifier != '${APP_ID}');", drop)
        # R-10 (upgrade implementation review A1): through the one helper that stops the daemons first, and checked.
        self.assertIn('vm_nc_db_delete "prepare" \\\n', drop)
        self.assertIn("select count(*) from record r join app a on r.app_id = a.app_id where a.identifier != '${APP_ID}';", drop)
        self.assertIn('|| { echo "NTK-VM prepare failed (notification records of other apps)"; exit 1; }', drop)
        self.assertNotIn("sqlite3", drop)
        # The run's app (TB-6): the sample's is the sample's id, as before the profiles; the capi's is its UI test app.
        vm = function_body(text, "in_vm_main")
        self.assertIn('APP_NAME=MacLibraryExample; APP_ID="${SAMPLE_ID}";', vm)
        self.assertIn('APP_NAME=MacLibraryCApiUITestApp; APP_ID="${CAPI_UI_APP_ID}";', vm)
        self.assertIn('CAPI_UI_APP_ID="com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp"', text)
        for body in (reset, drop):
            self.assertNotIn("SAMPLE_ID", body)
        self.assertEqual(function_body(SCRIPT.read_text(), "vm_os_major").strip(),
                         "/usr/bin/sw_vers -productVersion | /usr/bin/cut -d. -f1")
        self.assertIn('p = os.path.expanduser("~/Library/Preferences/com.apple.ncprefs.plist")', prepare)

    def test_a_qualification_stage_needs_no_watch(self):
        plan = r.make_plan("vm26", enumeration(), declarations(), (), None, "26", "a", "b", [], True, None,
                           qualification="mac26")
        self.assertNotIn(ident(r.WATCH_TEST), plan["selected"])
        self.assertIn("notification", plan["declarations"]["MacQualificationProbeTests/testQ2_notificationMenuItemPassesTheCheck"])

    def test_the_shell_takes_the_vm_by_where(self):
        text = SCRIPT.read_text()
        main = function_body(text, "main")
        self.assertIn('VM_WHERE=vm; [[ "${WHERE}" == vm26 ]] && VM_WHERE=vm26', main)
        self.assertIn('VM_NAME="ntk-macos-15-new"; [[ "${VM_WHERE}" == vm26 ]] && VM_NAME="ntk-macos-26"', main)
        self.assertIn('--where "${VM_WHERE}"', function_body(text, "vm_qualify"))
        self.assertIn('runner preflight --where "${WHERE}"', function_body(text, "run_vm"))


class Approval(unittest.TestCase):
    def test_the_same_plan_is_approved(self):
        plan = mac_plan()
        approval = r.make_approval(plan)
        self.assertEqual(r.approval_problems(approval, plan), [])
        self.assertEqual(approval["unitTests"], ["MacLibraryTests/DetectionUseCaseTests"])
        self.assertTrue(plan["unitInvocations"][0]["expected"])
        self.assertTrue(all(k.startswith("MacLibraryTests/DetectionUseCaseTests/")
                            for k in plan["unitInvocations"][0]["expected"]))

    def test_a_precondition_counts_only_as_an_existing_record(self):
        with tempfile.TemporaryDirectory() as repo:
            pathlib.Path(repo, "artifact").mkdir()
            pathlib.Path(repo, "artifact", "record.md").write_text("checked")
            table = {"a": "artifact/record.md", "b": "artifact/missing.md", "c": "yes", "d": None,
                     "e": "artifact/../outside.md"}
            self.assertEqual(r.prerequisite_status(repo, table),
                             {"a": "artifact/record.md", "b": None, "c": None, "d": None, "e": None})
        self.assertIn("decoyNotificationRoot", r.MAC_RUN_PREREQUISITES)

    def test_an_old_approval_or_unchecked_preconditions_are_refused(self):
        import datetime
        plan = mac_plan()
        approval = r.make_approval(plan)
        later = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=r.APPROVAL_HOURS, minutes=1)
        self.assertTrue(any("older than" in p for p in r.approval_problems(approval, plan, now=later)))
        not_ready = mac_plan(ready=False)
        self.assertTrue(any("not checked yet" in p for p in r.approval_problems(r.make_approval(not_ready), not_ready)))
        # Each value set is a record that exists; this Mac's window owners on 26 stay unchecked, so an
        # approval is still refused (the --approved path stays closed).
        status = r.prerequisite_status(ROOT)
        if (ROOT / "artifact").is_dir():  # the mutation harness's copy holds no records
            self.assertEqual({k: v for k, v in status.items() if v},
                             {k: v for k, v in r.MAC_RUN_PREREQUISITES.items() if v})
        self.assertIsNone(r.MAC_RUN_PREREQUISITES["windowOwnersReadableOn26"])
        self.assertTrue(any(v is None for v in status.values()))

    def test_any_change_is_refused(self):
        plan = mac_plan()
        approval = r.make_approval(plan)
        for change in (lambda a: a["tests"].pop(),
                       lambda a: a.__setitem__("allow", ["panels"]),
                       lambda a: a.__setitem__("head", "f" * 40),
                       lambda a: a.__setitem__("extra", 1),
                       lambda a: a.pop("unitTests"),
                       lambda a: a.__setitem__("approvalId", "nothex"),
                       lambda a: a["tests"].reverse(),
                       lambda a: a.__setitem__("baseline", True),
                       lambda a: a["environment"].__setitem__("xcode", "26.3")):
            changed = json.loads(json.dumps(approval))
            change(changed)
            self.assertTrue(r.approval_problems(changed, plan), change)

    def test_another_plan_is_refused(self):
        approval = r.make_approval(mac_plan())
        self.assertTrue(r.approval_problems(approval, mac_plan(allowed=("panels",))))

    def test_a_changed_trusted_part_is_refused(self):
        plan = r.make_plan("mac", enumeration(), declarations(), r.MAC_CATEGORIES, None, "26", "a", "b",
                           [("Support/SampleApp.swift", "x", "y")], False, None, ui_on_this_mac=True)
        self.assertTrue(any("trusted part" in p for p in r.approval_problems(r.make_approval(plan), plan)))

    def test_the_vm_has_no_approval(self):
        plan = r.make_plan("vm", enumeration(), declarations(), (), None, "15", "a", "b", [], True, None)
        with self.assertRaises(r.RunnerError):
            r.make_approval(plan)

    def test_the_digest_covers_the_invocations(self):
        plan = mac_plan()
        digest = r.plan_digest(plan)
        plan["invocations"][0]["onlyTesting"].append(ident("ShareUITests/testS2_shareTextCopy"))
        self.assertNotEqual(r.plan_digest(plan), digest)


class Ledger(unittest.TestCase):
    def test_an_id_runs_once(self):
        with tempfile.TemporaryDirectory() as d:
            ledger = pathlib.Path(d) / "ledger.log"
            r.consume_approval(ledger, "a" * 32)
            with self.assertRaises(r.RunnerError):
                r.consume_approval(ledger, "a" * 32)
            r.consume_approval(ledger, "b" * 32)
            self.assertEqual(r.ledger_ids(ledger.read_text()), ["a" * 32, "b" * 32])

    def test_a_broken_ledger_refuses(self):
        for text in ("aaaa\n", "a" * 32 + "\t2026-11-23T00:00:00+00:00\tmac", "a" * 32 + "\tyesterday\tmac\n"):
            with self.assertRaises(r.RunnerError):
                r.ledger_ids(text)

    def test_the_ledger_lives_under_the_account_home(self):
        self.assertTrue(str(r.DEFAULT_LEDGER).endswith("Library/Application Support/native-toolkit/test_mac-approvals.log"))


# A made-up IOPlatformUUID: the 15 VM's own value stays out of the repository (only its SHA-256 is pinned;
# runner review v7: Claude C-3). The VM's profile is pointed at it for the module and restored after.
FAKE_VM_UUID = "00000000-0000-4000-8000-0000000000F1"
_REAL_VM_UUID_SHA256 = r.VM_PROFILES["vm"]["uuidSha256"]


def setUpModule():
    r.VM_PROFILES["vm"]["uuidSha256"] = r.sha256_bytes(FAKE_VM_UUID.encode())


def tearDownModule():
    r.VM_PROFILES["vm"]["uuidSha256"] = _REAL_VM_UUID_SHA256


def good_facts():
    return {"hvVmmPresent": "1", "hwModel": "VirtualMac2,1", "osVersion": "15.8.3", "osBuild": "24H241",
            "mobileMeAccounts": "absent", "virtiofsMounts": "0", "xcodeVersion": "26.3", "xcodeBuild": "17C529",
            "language": "en-US", "platformUUID": FAKE_VM_UUID, "arch": "arm64",
            "vmBoottime": "1795358134", "bootSession": "00000000-0000-4000-8000-0000000000B1", "macAddress": "86:44:0f:12:49:26", "tartMacAddress": "86:44:0f:12:49:26",
            "accounts": [{"type": "com.apple.account.iTunesStore", "authenticated": "0"},
                         {"type": "com.apple.account.HolidayCalendar", "authenticated": "1"},
                         {"type": "com.apple.account.OnMyDevice", "authenticated": "0"}],
            "tartProblems": []}


TART_PS = "/opt/homebrew/Cellar/tart/2.30.1/libexec/tart.app/Contents/MacOS/tart run ntk-vm --no-graphics --no-clipboard\n" \
          "/bin/zsh -c tart run ntk-vm --no-graphics --no-clipboard > log\n"


class VMQualification(unittest.TestCase):
    def failing(self, facts):
        return [name for name, ok in r.vm_qualification(facts) if not ok]

    def test_the_vm_as_it_is_passes(self):
        self.assertEqual(self.failing(good_facts()), [])
        self.assertIsNone(r.vm_language_problem(good_facts()))

    def test_each_fact_that_does_not_hold_fails_its_item(self):
        cases = {
            "hvVmmPresent": ("hvVmmPresent", "0"), "hwModelVirtualMac": ("hwModel", "Mac15,6"),
            "osVersion": ("osVersion", "15.8.2"), "noAppleAccount": ("mobileMeAccounts", "present"),
            "noSharedFolder": ("virtiofsMounts", "1"), "xcode": ("xcodeBuild", "17F113"),
            "identity": ("platformUUID", "not-a-uuid"), "tartRunArgs": ("tartProblems", ["x"]),
            "identity ": ("vmBoottime", "soon"), "identity  ": ("bootSession", "x; reboot"), "tartIsThePeer": ("macAddress", "86:44:0f:12:49:27"),
            "tartIsThePeer ": ("tartMacAddress", "86:44:0f:12:49:27"),
        }
        for item, (key, value) in cases.items():
            facts = good_facts()
            facts[key] = value
            self.assertIn(item.strip(), self.failing(facts), key)
            facts = good_facts()
            facts.pop(key)
            self.assertIn(item.strip(), self.failing(facts), f"{key} missing")

    def test_accounts(self):
        for accounts in ([], None,
                         [{"type": "com.apple.account.IMAP", "authenticated": "1"}],
                         [{"type": "com.apple.account.AppleAccount", "authenticated": "0"}],
                         [{"type": "com.apple.account.iTunesStore", "authenticated": "1"}],
                         [{"type": "com.apple.account.HolidayCalendar", "authenticated": "?"}]):
            facts = good_facts()
            facts["accounts"] = accounts
            self.assertIn("accountsOnlySystem", self.failing(facts), accounts)

    def test_tart_run_arguments(self):
        self.assertEqual(r.tart_run_problems(TART_PS, "ntk-vm"), [])
        self.assertTrue(r.tart_run_problems(TART_PS.replace(" --no-clipboard", "", 1), "ntk-vm"))
        self.assertTrue(r.tart_run_problems(TART_PS.replace("--no-graphics", "--dir=x:/Users", 1), "ntk-vm"))
        self.assertTrue(r.tart_run_problems(TART_PS.replace("--no-graphics", "--net-bridged=en0", 1), "ntk-vm"))
        self.assertTrue(r.tart_run_problems(TART_PS + TART_PS.splitlines()[0] + "\n", "ntk-vm"))
        self.assertTrue(r.tart_run_problems(TART_PS, "other-vm"))
        # The zsh line that only mentions `tart run` is not the tart process, nor is another program
        # whose arguments read `run <vm>`.
        self.assertTrue(r.tart_run_problems(TART_PS.splitlines()[1], "ntk-vm"))
        self.assertEqual(r.tart_run_problems(TART_PS + "/usr/local/bin/tartlike run ntk-vm --dir=x:/Users\n", "ntk-vm"), [])

    def test_language_is_the_environment(self):
        facts = good_facts()
        facts["language"] = "ja"
        self.assertIsNotNone(r.vm_language_problem(facts))
        self.assertIsNone(r.vm_language_problem(facts, "vm-ja"))


class OutputBoundary(unittest.TestCase):
    def test_codes_pass_and_text_does_not(self):
        message = ("NTK-STEP:overlay /Users/someone/secret.txt Mail from Alice NTK-STEP:notAStep "
                   "NTK-PRECONDITION:notAuthorized NTK-GATED:panels NTK-GATED:camera NTK-INTERRUPTED")
        codes = r.public_codes(message, VOCABULARY)
        self.assertEqual(codes, ["NTK-STEP:overlay", "NTK-GATED:panels", "NTK-PRECONDITION:notAuthorized", "NTK-INTERRUPTED"])
        self.assertFalse([c for c in codes if "secret" in c or "Alice" in c])

    def test_a_record_with_anything_else_is_refused(self):
        good = {"test": "MacLibraryExampleUITests/DialogUITests/testD1_showDialogOK", "result": "failed",
                "kind": "failed", "codes": ["NTK-STEP:alert"], "seconds": 3.5}
        self.assertEqual(r.public_record(good), good)
        for change in ({"message": "x"}, {"test": "/Users/x/y"}, {"codes": ["Mail from Alice"]},
                       {"codes": ["NTK-STEP:x y"]}, {"result": "maybe"}, {"reason": "because"}, {"seconds": "1"},
                       {"kind": "other"}, {"invocation": "a b"}, {"runs": 0}, {"runs": "2"}):
            record = dict(good)
            record.update(change)
            with self.assertRaises(r.RunnerError, msg=change):
                r.public_record(record)

    def test_preconditions_and_runner_names_are_closed_lists(self):
        self.assertEqual(r.public_codes("NTK-PRECONDITION:userHomeIsJohn", VOCABULARY), [])
        good = {"test": "MacLibraryExampleUITests/DialogUITests/testD1_showDialogOK", "result": "failed"}
        for code in ("NTK-PRECONDITION:userHomeIsJohn", "NTK-RUNNER:mailFromAlice"):
            with self.assertRaises(r.RunnerError):
                r.public_record(dict(good, codes=[code]))
        self.assertTrue(r.public_record(dict(good, codes=["NTK-PRECONDITION:notAuthorized", "NTK-RUNNER:noResult"])))

    def test_messages_show_no_paths(self):
        for raw in ("the bundled copy differs: /Users/Alice Smith/private (copy)/x.json",
                    "fatal: '/private/var/folders/a b/x' failed", "see ~/Library/Logs/Alice Smith.log",
                    "/Users/Alice Smith/start", "copy at </Users/Alice Smith/x>", "`~/Alice Smith`", "a|/Users/x"):
            text = r.public_message(raw)
            self.assertEqual(text, r.WITHHELD, raw)  # a fixed code, nothing cut out of the message
            for fragment in ("Users", "Alice", "Smith", "private", "folders", "Library", "start", "(copy)"):
                self.assertNotIn(fragment, text, raw)
        kept = "Support/SampleApp.swift:12: MacLibraryTests/DetectionUseCaseTests and ./relative, 3 problem(s)"
        self.assertEqual(r.public_message(kept), kept)

    def test_the_step_vocabulary_comes_from_the_trusted_file(self):
        self.assertIn("overlay", VOCABULARY)
        self.assertEqual(len(VOCABULARY), len(set(VOCABULARY)))
        with self.assertRaises(r.RunnerError):
            r.step_vocabulary("enum Other {}")


def case(node, result, children=(), seconds=1.0):
    entry = {"nodeType": "Test Case", "nodeIdentifier": node, "result": result, "durationInSeconds": seconds,
             "children": [{"nodeType": "Failure Message", "name": c} if isinstance(c, str) else c for c in children]}
    return entry


def tests_json(cases, bundle="MacLibraryExampleUITests"):
    return json.dumps({"devices": [{"deviceId": "x", "platform": "macOS", "architecture": "arm64"}], "testNodes": [
        {"nodeType": "Test Plan", "children": [{"nodeType": "UI test bundle", "name": bundle, "children": [
            {"nodeType": "Test Suite", "children": list(cases)}]}]}]})


def summary_json(cases):
    count = {"Passed": 0, "Failed": 0, "Skipped": 0, "Expected Failure": 0}
    for c in cases:
        count[c["result"]] = count.get(c["result"], 0) + 1
    return json.dumps({"totalTestCount": len(cases), "passedTests": count["Passed"], "failedTests": count["Failed"],
                       "skippedTests": count["Skipped"], "expectedFailures": count["Expected Failure"]})


D1 = "DialogUITests/testD1_showDialogOK"
D2 = "DialogUITests/testD2_showDialogCancel"


class Results(unittest.TestCase):
    def invocation(self, keys=(D1, D2)):
        return {"name": "DialogUITests", "expected": list(keys), "timeout": 60}

    def test_a_clean_run(self):
        cases = [case(D1 + "()", "Passed"), case(D2 + "()", "Failed", ["NTK-STEP:alert /Users/x/private.txt"])]
        records, stop = r.record_invocation(self.invocation(), tests_json(cases), summary_json(cases), 1, False, VOCABULARY)
        self.assertFalse(stop)
        self.assertEqual([(x["test"], x["result"]) for x in records],
                         [("MacLibraryExampleUITests/" + D1, "passed"), ("MacLibraryExampleUITests/" + D2, "failed")])
        self.assertEqual(records[1]["codes"], ["NTK-STEP:alert"])
        self.assertNotIn("private", json.dumps(records))

    def test_results_must_be_exactly_the_names(self):
        cases = [case(D1 + "()", "Passed")]
        records, stop = r.record_invocation(self.invocation(), tests_json(cases), summary_json(cases), 0, False, VOCABULARY)
        self.assertTrue(stop)
        self.assertTrue(any(x["test"].endswith("#namedSet") for x in records))
        cases = [case(D1 + "()", "Passed"), case(D1 + "()", "Passed")]
        records, stop = r.record_invocation(self.invocation([D1]), tests_json(cases), summary_json(cases), 0, False, VOCABULARY)
        self.assertTrue(stop)

    def test_shapes_the_runner_does_not_know_stop(self):
        cases = [case(D1 + "()", "Passed", [{"nodeType": "Repetition", "name": "1"}])]
        records, stop = r.record_invocation(self.invocation([D1]), tests_json(cases), summary_json(cases), 0, False, VOCABULARY)
        self.assertTrue(stop)
        self.assertTrue(any(x["test"].endswith("#unknownShape") for x in records))
        cases = [case("DialogUITests/helper", "Passed")]
        _, stop = r.record_invocation(self.invocation([D1]), tests_json(cases), summary_json(cases), 0, False, VOCABULARY)
        self.assertTrue(stop)
        cases = [case(D1 + "()", "Passed")]
        _, stop = r.record_invocation(self.invocation([D1]), tests_json(cases, "Other"), summary_json(cases), 0, False, VOCABULARY)
        self.assertTrue(stop)

    def test_no_bundle_time_out_and_summary(self):
        records, stop = r.record_invocation(self.invocation(), None, None, 65, False, VOCABULARY)
        self.assertTrue(stop)
        cases = [case(D1 + "()", "Passed")]
        _, stop = r.record_invocation(self.invocation([D1]), tests_json(cases), summary_json(cases), 142, True, VOCABULARY)
        self.assertTrue(stop)
        bad_summary = json.dumps({"totalTestCount": 2, "passedTests": 2})
        _, stop = r.record_invocation(self.invocation([D1]), tests_json(cases), bad_summary, 0, False, VOCABULARY)
        self.assertTrue(stop)

    def test_classification(self):
        self.assertEqual(r.classify(D1, "Passed", None), "passed")
        for result, reason in (("Skipped", "NTK-GATED:panels"), ("Skipped", "NTK-PRECONDITION:notAuthorized"),
                               ("Skipped", "anything"), ("Expected Failure", None), ("Mixed", None)):
            self.assertEqual(r.classify(D1, result, reason), "failed", (result, reason))

    def test_the_real_dialog_results(self):
        tests = fixture("xcresult-dialog-tests.json")
        summary = fixture("xcresult-dialog-summary.json")
        cases, _ = r.parse_xcresult_tests(tests)
        keys = [r.key_from_node_id(c["node"]) for c in cases]
        records, stop = r.record_invocation({"name": "DialogUITests", "expected": keys, "timeout": 60}, tests, summary, 0,
                                            False, VOCABULARY)
        self.assertFalse(stop)
        self.assertEqual(len(records), 21)
        self.assertTrue(all(x["result"] == "passed" and x["seconds"] > 0 for x in records))

    def test_the_real_unit_results(self):
        records = r.unit_records("MacLibraryTests", fixture("xcresult-unit-tests.json"), 0, VOCABULARY)
        self.assertGreater(len(records), 300)
        self.assertTrue(all(x["result"] == "passed" for x in records))
        self.assertEqual(len({x["test"] for x in records}), len(records))
        # Nested suites keep three parts; parameterized tests count their expanded runs.
        self.assertTrue(any(x["test"].count("/") == 3 for x in records))
        self.assertEqual(sum(x["runs"] for x in records), 628)
        self.assertEqual(len(records), 498)

    def test_unit_results_must_be_the_planned_set(self):
        text = fixture("xcresult-unit-tests.json")
        planned = [k for k in unit_keys() if k.startswith("MacLibraryTests/")]
        records = r.unit_records("MacLibraryTests", text, 0, VOCABULARY, planned)
        self.assertFalse([x for x in records if "#" in x["test"]])
        records = r.unit_records("MacLibraryTests", text, 0, VOCABULARY, planned[1:])
        self.assertIn("MacLibraryTests#namedSet", [x["test"] for x in records])
        records = r.unit_records("MacLibraryTests", text, 0, VOCABULARY, planned + ["MacLibraryTests/Gone/test"])
        self.assertIn("MacLibraryTests#namedSet", [x["test"] for x in records])

    def test_unit_shapes_and_folded_names(self):
        def unit(cases):
            return json.dumps({"devices": [{"deviceId": "x", "platform": "macOS", "architecture": "arm64"}], "testNodes": [{"nodeType": "Unit test bundle",
                                                                              "name": "MacLibraryTests", "children": cases}]})
        records = r.unit_records("MacLibraryTests", unit([case("S/t()", "Passed", [{"nodeType": "Repetition"}])]), 0,
                                 VOCABULARY)
        self.assertIn("MacLibraryTests#unknownShape", [x["test"] for x in records])
        records = r.unit_records("MacLibraryTests", unit([case("S/t(a:)", "Passed"), case("S/t(b:)", "Passed")]), 0,
                                 VOCABULARY)
        self.assertIn("MacLibraryTests#readable", [x["test"] for x in records])

    def test_unit_destination_summary_arguments_and_bundles(self):
        text = fixture("xcresult-unit-tests.json")
        good = r.unit_records("MacLibraryTests", text, 0, VOCABULARY)
        self.assertFalse([x for x in good if "#" in x["test"]])
        data = json.loads(text)
        data["devices"] = data.get("devices", []) * 2 or [{"deviceId": "a"}, {"deviceId": "b"}]
        self.assertIn("MacLibraryTests#destination", [x["test"] for x in r.unit_records("MacLibraryTests", json.dumps(data), 0, VOCABULARY)])
        self.assertIn("MacLibraryTests#summary",
                      [x["test"] for x in r.unit_records("MacLibraryTests", text, 0, VOCABULARY, summary_text='{"totalTestCount": 1}')])

        def unit(cases, bundle="MacLibraryTests"):
            return json.dumps({"devices": [{"deviceId": "x", "platform": "macOS", "architecture": "arm64"}], "testNodes": [
                {"nodeType": "Unit test bundle", "name": bundle, "children": cases}]})
        failed_argument = case("S/t(a:)", "Passed", [{"nodeType": "Arguments", "name": "1", "result": "Failed"}])
        self.assertIn("MacLibraryTests#summary", [x["test"] for x in r.unit_records("MacLibraryTests", unit([failed_argument]), 0, VOCABULARY)])
        odd_argument = case("S/t(a:)", "Passed", [{"nodeType": "Arguments", "name": "1", "result": "Passed",
                                                   "children": [{"nodeType": "Repetition"}]}])
        self.assertIn("MacLibraryTests#unknownShape", [x["test"] for x in r.unit_records("MacLibraryTests", unit([odd_argument]), 0, VOCABULARY)])
        self.assertIn("MacLibraryTests#otherBundle",
                      [x["test"] for x in r.unit_records("MacLibraryTests", unit([case("S/t()", "Passed")], "Elsewhere"), 0, VOCABULARY)])
        with self.assertRaises(r.RunnerError):
            r.parse_unit_enumeration(json.dumps({"errors": [], "values": [{"enabledTests": [],
                                                                         "disabledTests": [{"identifier": "x"}]}]}),
                                     ("MacLibraryTests",))

    def test_a_result_of_no_or_two_destinations_stops(self):
        cases = [case(D1 + "()", "Passed")]
        for devices in ([], [{"deviceId": "a"}, {"deviceId": "b"}], [{"deviceId": "a", "platform": "iOS"}],
                        [{"deviceId": "a", "platform": "macOS", "architecture": "x86_64"}]):
            data = json.loads(tests_json(cases))
            data["devices"] = devices
            records, stop = r.record_invocation({"name": "x", "expected": [D1], "timeout": 1}, json.dumps(data),
                                                summary_json(cases), 0, False, VOCABULARY)
            self.assertTrue(stop)
            self.assertTrue(any(x["test"].endswith("#destination") for x in records))

    def test_a_destination_without_its_platform_or_another_in_the_summary(self):
        mac = {"deviceId": "x", "platform": "macOS", "architecture": "arm64"}
        self.assertTrue(r.destination_ok(json.dumps({"devices": [mac]})))
        for device in ({}, {"deviceId": "x"}, {"deviceId": "x", "platform": "macOS"},
                       {"deviceId": "x", "architecture": "arm64"}, dict(mac, deviceId="")):
            self.assertFalse(r.destination_ok(json.dumps({"devices": [device]})), device)  # Codex v3 B-2
        summary = {"devicesAndConfigurations": [{"device": {"deviceId": "y"}}]}
        self.assertFalse(r.destination_ok(json.dumps({"devices": [mac]}), json.dumps(summary)))
        summary = {"devicesAndConfigurations": [{"device": {"deviceId": "x"}}]}
        self.assertTrue(r.destination_ok(json.dumps({"devices": [mac]}), json.dumps(summary)))

    def test_argument_values_never_leave(self):
        tests = json.dumps({"devices": [{"deviceId": "x", "platform": "macOS", "architecture": "arm64"}], "testNodes": [{"nodeType": "Unit test bundle", "name": "MacLibraryTests", "children": [
            case("Suite/check(value:)", "Passed", [{"nodeType": "Arguments", "name": "/Users/x/secret", "result": "Passed"},
                                                   {"nodeType": "Arguments", "name": "2", "result": "Passed"}])]}]})
        records = r.unit_records("MacLibraryTests", tests, 0, VOCABULARY)
        self.assertEqual(records, [{"test": "MacLibraryTests/Suite/check", "result": "passed", "kind": "passed",
                                    "codes": [], "seconds": 1.0, "runs": 2}])

    def test_not_run_records_are_failures(self):
        records = r.not_run_records([{"expected": [D1, D2]}], "notificationStopped")
        self.assertTrue(all(x["result"] == "failed" and x["codes"] == ["NTK-STOP:notificationUI"] for x in records))


class Stale(unittest.TestCase):
    """What of a run still runs (run_processes). Nothing here signals: on this Mac the runner signals only its
    own unreaped children (review v5)."""
    ROOT_DIR = "/private/var/folders/x/T/ntk-test-mac.abc"
    XCODE = "/Applications/Xcode26.6.app/Contents"
    XB = XCODE + "/Developer/usr/bin/xcodebuild"
    SAMPLE = ROOT_DIR + "/dd-ui/Build/Products/Debug/MacLibraryExample.app/Contents/MacOS/MacLibraryExample"

    def marker(self, **change):
        marker = {"boottime": 1000, "created": 5000.0, "root": self.ROOT_DIR, "pgid": 300, "groups": [300],
                  "runId": "20261123T000000Z-abcdef",
                  "writers": [{"pid": 300, "start": 5001, "exe": self.XB, "pgid": 300}]}
        marker.update(change)
        return marker

    def proc(self, pid, start, exe, pgid=None, uid=501, zombie=False):
        return {"pid": pid, "pgid": pgid if pgid is not None else pid, "start": start, "exe": exe, "uid": uid,
                "zombie": zombie}

    def running(self, processes, marker=None, boot=1000, launched=None):
        state = r.run_processes(marker or self.marker(), boot, processes, [self.XCODE], self.ROOT_DIR, 501, launched)
        self.assertIsNone(state["refuse"])
        return state["running"]

    def test_a_recorded_writer_and_its_group(self):
        self.assertEqual(self.running([self.proc(300, 5001, self.XB),
                                       self.proc(301, 5002, self.XCODE + "/Developer/usr/bin/xctest", 300)]),
                         {"xcodebuild": 1, "tool": 1})

    def test_a_writer_whose_executable_cannot_be_read_still_runs(self):
        # Codex v5 A-1: PID and start time are the writer's; an unreadable executable is not "gone".
        self.assertEqual(self.running([self.proc(300, 5001, None)]), {"xcodebuild": 1})
        self.assertEqual(self.running([self.proc(301, 5002, None, 300)]), {"group": 1})

    def test_every_group_the_run_made_is_followed(self):
        # Codex v5 A-2: the first call's group 300 keeps a helper after the second call (group 400) was recorded.
        marker = self.marker(pgid=400, groups=[300, 400],
                             writers=[{"pid": 300, "start": 5001, "exe": self.XB, "pgid": 300},
                                      {"pid": 400, "start": 6001, "exe": self.XB, "pgid": 400}])
        helper = self.proc(302, 5003, self.XCODE + "/Developer/usr/bin/xctest", 300)
        self.assertEqual(self.running([helper], marker), {"tool": 1})
        older = self.marker(pgid=400, groups=[300, 400], writers=[{"pid": 400, "start": 6001, "exe": self.XB}])
        self.assertEqual(self.running([helper], older), {"tool": 1})  # the list of groups alone
        recorded = r.record_writer(r.record_writer({"writers": [], "launching": True},
                                                   {"pid": 300, "pgid": 300, "start": 5001, "exe": self.XB}, "xcodebuild"),
                                   {"pid": 400, "pgid": 400, "start": 6001, "exe": self.XB}, "xcodebuild")
        self.assertEqual(recorded["groups"], [300, 400])
        self.assertEqual([w["pgid"] for w in recorded["writers"]], [300, 400])
        self.assertNotIn("launching", recorded)  # recorded: no longer starting (review v4: Codex A-2)

    def test_a_reused_pid_with_another_start_is_not_the_writer(self):
        self.assertEqual(self.running([self.proc(300, 9000, "/System/Applications/Mail.app/Contents/MacOS/Mail", 900)]), {})

    def test_a_marker_of_an_earlier_boot_runs_nothing(self):
        self.assertEqual(self.running([self.proc(300, 5001, self.XB)], boot=2000), {})

    def test_a_sample_and_an_unreadable_process_of_this_user(self):
        self.assertEqual(self.running([self.proc(310, 5005, self.SAMPLE, 310)]), {"sample": 1})
        self.assertEqual(self.running([self.proc(320, 5006, None, 320)]), {"unknown": 1})
        self.assertEqual(self.running([self.proc(321, 5006, None, 321, uid=0)]), {})       # another user's
        self.assertEqual(self.running([self.proc(322, 4000, None, 322)]), {})              # older than the run
        self.assertEqual(self.running([self.proc(323, 5006, None, 323, zombie=True)]), {})  # a zombie writes nothing
        self.assertEqual(self.running([self.proc(311, 4000, self.SAMPLE, 311)]), {})        # before the marker

    def test_a_launching_marker_follows_the_started_number(self):
        launching = self.marker(launching=True)
        state = r.run_processes(launching, 1000, [], [self.XCODE], self.ROOT_DIR, 501, None)
        self.assertIn("never recorded", state["refuse"])              # the number is not known: refused
        self.assertEqual(self.running([], launching, launched=700), {})  # Claude v5 C-3: it ended, nothing runs
        self.assertEqual(self.running([self.proc(700, 5009, self.XB)], launching, launched=700), {"xcodebuild": 1})
        self.assertEqual(self.running([self.proc(701, 5009, self.XB, 700)], launching, launched=700), {"tool": 1})
        self.assertIsNone(r.run_processes(launching, 2000, [], [self.XCODE], self.ROOT_DIR, 501, None)["refuse"])

    def test_a_malformed_or_foreign_marker_is_refused(self):
        self.assertEqual(r.run_processes({"root": self.ROOT_DIR}, 1000, [], [self.XCODE])["refuse"], "malformed marker")
        self.assertIsNotNone(r.run_processes(self.marker(root="/"), 1000, [], [self.XCODE], self.ROOT_DIR)["refuse"])
        self.assertIsNotNone(r.run_processes(self.marker(), 900, [], [self.XCODE], self.ROOT_DIR)["refuse"])

    def test_the_description_holds_counts_only(self):
        text = r.describe_running({"tool": 1, "xcodebuild": 2})
        self.assertEqual(text, "NTK-STALE:alive 3 process(es) (2 xcodebuild, 1 tool)")


class FakePort:
    """The operating system for clean_run_folder: a process table and a log of what would have been done.
    It has no way to signal, as the real port has none (review v5)."""

    def __init__(self, processes, boot=1000, fail=False):
        self.table = [dict(p) for p in processes]
        self.boot = boot
        self.fail = fail
        self.log = []

    def processes(self):
        if self.fail:
            raise r.RunnerError("the process list could not be read")
        return [dict(p) for p in self.table]

    def boottime(self):
        return self.boot

    def uid(self):
        return 501

    def remove(self, folder):
        self.log.append(("remove", folder))

    def remove_fixture(self, path):
        self.log.append(("fixture", path))

    def unregister(self, app):
        self.log.append(("unregister", app))


class Stopping(unittest.TestCase):
    """The run folders of this Mac are removed only when nothing of their run runs; nothing is signalled."""
    ROOT_DIR = Stale.ROOT_DIR
    XCODE = Stale.XCODE
    XB = Stale.XB
    SAMPLE = Stale.SAMPLE

    def marker(self, **change):
        return Stale.marker(Stale(), **change)

    def test_the_port_cannot_signal(self):
        for name in ("signal", "signal_group", "kill"):
            self.assertFalse(hasattr(r.OsPort, name), name)
        self.assertNotIn("os.kill", SOURCE_TEXT)
        self.assertNotIn("os.killpg", SOURCE_TEXT)

    def test_a_running_writer_keeps_the_folder(self):
        port = FakePort([{"pid": 300, "pgid": 300, "start": 5001, "exe": self.XB, "uid": 501}])
        problem = r.clean_run_folder(self.ROOT_DIR, port, [self.XCODE], lambda folder: self.marker())
        self.assertEqual(problem, "NTK-STALE:alive 1 process(es) (1 xcodebuild)")
        self.assertEqual(port.log, [])

    def test_a_process_list_that_cannot_be_read_is_an_error(self):
        class Lib:
            def __init__(self, pids, short, paths=None, starts=None):
                self._pids, self._short, self.paths, self.starts, self.looked = pids, short, paths or {}, starts or {}, {}

            def pids(self):
                return self._pids

            def short(self, pid):
                self.looked[pid] = self.looked.get(pid, 0) + 1
                value = self._short(pid, self.looked[pid])
                return dict(value) if isinstance(value, dict) else value

            def start(self, pid):
                return self.starts.get(pid, 100.0)

            def path(self, pid):
                return self.paths.get(pid)

        me = os.getuid()
        mine = {"pid": 10, "ppid": 1, "pgid": 10, "uid": me, "zombie": False}
        for lib in (Lib(None, None), Lib([], None), Lib([10], lambda pid, n: None)):
            with self.assertRaises(r.RunnerError):      # never an empty list (review v5: Codex A-1)
                r._processes(lib)
        # A process gone between the listing and the look at it is left out (review v6: Claude A-1).
        self.assertEqual(r._processes(Lib([10, 11], lambda pid, n: dict(mine, pid=pid) if pid == 10 else "gone",
                                          {10: "/bin/x"})), [dict(mine, start=100.0, exe="/bin/x")])
        # Its executable unread: looked at again; gone by then, or another process of that number, left out.
        self.assertEqual(r._processes(Lib([10], lambda pid, n: mine if n == 1 else "gone")), [])
        lib = Lib([10], lambda pid, n: mine)
        self.assertEqual(r._processes(lib), [dict(mine, start=100.0, exe=None)])  # still there: counted
        self.assertEqual(lib.looked[10], 2)
        other = {"pid": 20, "ppid": 1, "pgid": 20, "uid": 0, "zombie": False}
        self.assertEqual(r._processes(Lib([20], lambda pid, n: other, {20: "/usr/sbin/x"})),
                         [dict(other, start=None, exe="/usr/sbin/x")])  # another user's: no start time

    def test_an_unreadable_process_list_keeps_the_folder(self):
        port = FakePort([], fail=True)  # Codex v5 A-1: a list that cannot be read is not an empty one
        self.assertIn("could not be read", r.clean_run_folder(self.ROOT_DIR, port, [self.XCODE], lambda f: self.marker()))
        self.assertEqual(port.log, [])
        self.assertIn("could not be read", r.stale_state(self.ROOT_DIR, port, [self.XCODE], lambda f: self.marker()))

    def test_a_helper_of_an_earlier_call_keeps_the_folder(self):
        marker = self.marker(pgid=400, groups=[300, 400])
        port = FakePort([{"pid": 302, "pgid": 300, "start": 5003, "exe": None, "uid": 501}])
        self.assertIsNotNone(r.clean_run_folder(self.ROOT_DIR, port, [self.XCODE], lambda f: marker))
        self.assertEqual(port.log, [])
        self.assertIsNotNone(r.settle_problem(marker, port.processes(), [self.XCODE], 1000, self.ROOT_DIR))
        self.assertIsNone(r.settle_problem(marker, [{"pid": 310, "pgid": 310, "start": 5005, "exe": self.SAMPLE}],
                                           [self.XCODE], 1000, self.ROOT_DIR))  # settle looks at the groups

    def test_a_folder_without_a_readable_marker_is_never_removed(self):
        def broken(folder):
            raise ValueError("not JSON")
        port = FakePort([])
        self.assertIsNotNone(r.clean_run_folder(self.ROOT_DIR, port, [self.XCODE], broken))
        self.assertEqual(port.log, [])
        self.assertTrue(r.stale_state(self.ROOT_DIR, port, [self.XCODE], broken).startswith("NTK-STALE:refused"))

    def test_a_clean_folder_goes_with_its_fixture(self):
        port = FakePort([])
        self.assertIsNone(r.clean_run_folder(self.ROOT_DIR, port, [self.XCODE], lambda folder: self.marker()))
        self.assertEqual(port.log, [("fixture", "/private/tmp/ntk-uitest-20261123T000000Z-abcdef"),
                                    ("remove", self.ROOT_DIR)])

    def test_a_launching_folder_with_its_pid_file(self):
        with tempfile.TemporaryDirectory(prefix="ntk-test-mac.") as folder:
            root = os.path.realpath(folder)
            marker = self.marker(root=root, launching=True)
            port = FakePort([])
            self.assertIn("never recorded", r.clean_run_folder(root, port, [self.XCODE], lambda f: marker))
            pathlib.Path(root, r.PIDFILE_NAME).write_text("700\n")
            self.assertEqual(r.launched_pid(root), 700)
            port = FakePort([{"pid": 701, "pgid": 700, "start": 5009, "exe": self.XB, "uid": 501}])
            self.assertIsNotNone(r.clean_run_folder(root, port, [self.XCODE], lambda f: marker))
            self.assertEqual(port.log, [])
            port = FakePort([])
            self.assertIsNone(r.clean_run_folder(root, port, [self.XCODE], lambda f: marker))
            self.assertIn(("remove", root), port.log)

    def settle_with(self, tables, seconds=15.0, marker=None):
        """settle() over a list of process tables, one per look, with a clock that the sleeps move."""
        clock = [0.0]
        looks = iter(tables)

        def processes():
            table = next(looks)
            if isinstance(table, Exception):
                raise table
            return table

        def sleep(n):
            clock[0] += n
        return r.settle(lambda f: marker or self.marker(), processes, [self.XCODE], lambda: 1000, lambda: clock[0],
                        sleep, seconds, self.ROOT_DIR), clock[0]

    def test_settle_waits_for_the_group_and_stops_at_its_end(self):
        helper = {"pid": 302, "pgid": 300, "start": 5003, "exe": self.XCODE + "/Developer/usr/bin/xctest", "uid": 501}
        # Left, then gone: settled, and the group is closed (review v6: Claude B-1, C-1; Codex B-2).
        (problem, empty), waited = self.settle_with([[helper], [helper], []])
        self.assertIsNone(problem)
        self.assertEqual((empty, waited), ([300], 1.0))
        # Left until the end: the run stops.
        (problem, empty), waited = self.settle_with([[helper]] * 40, seconds=2.0)
        self.assertIn("NTK-STALE:alive 1 process(es) (1 tool)", problem)
        self.assertIsNone(empty)
        self.assertEqual(waited, 2.0)
        # A table that cannot be read stops it at once.
        (problem, empty), waited = self.settle_with([r.RunnerError("x")])
        self.assertIn("could not be read", problem)
        self.assertEqual(waited, 0.0)

    def test_a_closed_group_is_not_counted(self):
        # A number shown empty by settle may be taken by anything later (review v6: Claude C-1).
        later = {"pid": 301, "pgid": 300, "start": 9000, "exe": "/usr/bin/ditto", "uid": 501}
        self.assertEqual(r.run_processes(self.marker(closed=[300]), 1000, [later], [self.XCODE], self.ROOT_DIR, 501,
                                         None)["running"], {})
        self.assertEqual(r.run_processes(self.marker(), 1000, [later], [self.XCODE], self.ROOT_DIR, 501,
                                         None)["running"], {"group": 1})
        self.assertEqual(r.open_groups(self.marker(groups=[300, 400], closed=[300])), [400])

    def test_the_vm_writes_down_what_is_left(self):
        table = [{"pid": 5, "pgid": 7}, {"pid": 6, "pgid": 7, "zombie": True}, {"pid": 8, "pgid": 8}]
        self.assertEqual(r.group_left(7, table), 1)
        self.assertEqual(r.group_left(9, table), 0)

    def test_a_stale_folder_that_stays_stops_the_run(self):
        alive = FakePort([{"pid": 300, "pgid": 300, "start": 5001, "exe": self.XB, "uid": 501}])
        lines, stop = r.clean_stale([self.ROOT_DIR], alive, [self.XCODE], lambda f: self.marker())
        self.assertIsNotNone(stop)                                   # review v5: nothing is stopped; the run is
        self.assertEqual(alive.log, [])
        self.assertTrue(lines[0].startswith("NTK-STALE:alive 1 process(es)"))
        idle = FakePort([])
        lines, stop = r.clean_stale([self.ROOT_DIR], idle, [self.XCODE], lambda f: self.marker())
        self.assertIsNone(stop)
        self.assertIn(("remove", self.ROOT_DIR), idle.log)

    def test_the_listing_shows_states_not_places(self):
        port = FakePort([{"pid": 300, "pgid": 300, "start": 5001, "exe": self.XB, "uid": 501}])
        listing = r.stale_listing([self.ROOT_DIR], port, [self.XCODE], lambda f: self.marker())
        self.assertEqual([e["state"] for e in listing], ["NTK-STALE:alive 1 process(es) (1 xcodebuild)"])
        self.assertNotIn("/", json.dumps(listing))
        listing = r.stale_listing([self.ROOT_DIR], FakePort([]), [self.XCODE], lambda f: self.marker())
        self.assertEqual([e["state"] for e in listing], ["removable"])

    def test_the_current_folder_is_the_approved_run(self):
        marker = dict(self.marker(), approvalId="a" * 32)
        ledger = "a" * 32 + "\t2026-11-23T00:00:00+00:00\tmac\n"
        self.assertIsNone(r.current_run_problem(marker, {"approvalId": "a" * 32}, ledger))
        self.assertIsNotNone(r.current_run_problem(marker, {"approvalId": "b" * 32}, ledger))
        self.assertIsNotNone(r.current_run_problem(dict(marker, approvalId=None), {"approvalId": "a" * 32}, ledger))
        self.assertIsNotNone(r.current_run_problem(marker, {"approvalId": "a" * 32}, ""))

    def test_the_run_folder_comes_with_its_marker(self):
        with tempfile.TemporaryDirectory() as scan:
            source = pathlib.Path(scan, "approval-source.json")
            source.write_text("{}")
            root = r.make_run_folder(scan, "20261123T000000Z-abcdef", "a" * 32, 1000, 5000.0,
                                     {"approval.approved.json": str(source)})
            self.assertFalse(list(pathlib.Path(scan).glob(r.STAGING_PREFIX + "*")))
            self.assertTrue(pathlib.Path(root, "tmp").is_dir())
            self.assertEqual(oct(os.stat(pathlib.Path(root, "approval.approved.json")).st_mode & 0o777), "0o444")
            self.assertTrue(os.path.basename(root).startswith(r.RUN_FOLDER_PREFIX))
            marker = json.loads(pathlib.Path(root, r.MARKER_NAME).read_text())
            self.assertEqual((marker["approvalId"], marker["root"]), ("a" * 32, os.path.realpath(root)))
            self.assertEqual(oct(os.stat(root).st_mode & 0o777), "0o700")
            with self.assertRaises(r.RunnerError):
                r.make_run_folder(scan, "bad", "a" * 32, 1000, 5000.0)
            # A copy that fails leaves no run folder: the staging folder never got its public name.
            names = sorted(os.listdir(scan))
            with self.assertRaises(OSError):
                r.make_run_folder(scan, "20261123T000001Z-abcdef", "b" * 32, 1000, 5000.0,
                                  {"approval.approved.json": str(pathlib.Path(scan, "missing.json"))})
            new = sorted(set(os.listdir(scan)) - set(names))
            self.assertTrue(all(n.startswith(r.STAGING_PREFIX) for n in new), new)

    def test_private_folders_left_by_a_killed_run(self):
        folders = ["/t/ntk-test-mac-private.a", "/t/ntk-test-mac-private.b", "/t/ntk-test-mac-private.c",
                   "/t/ntk-test-mac-private.d"]
        owners = {folders[0]: ({"pid": 10, "start": 100}, 0.0), folders[1]: ({"pid": 11, "start": 100}, 0.0),
                  folders[2]: (None, 990.0), folders[3]: (None, 100.0)}
        processes = [{"pid": 10, "start": 100}, {"pid": 11, "start": 555}]
        self.assertEqual(r.orphaned_private_folders(folders, owners, processes, now=1000.0),
                         [folders[1], folders[3]])

    def test_a_writer_is_recorded_only_as_the_expected_xcode(self):
        processes = [{"pid": 300, "pgid": 300, "start": 5001, "exe": "/usr/bin/perl"}]
        self.assertIsNone(r.writer_entry(300, processes, "/Applications/Xcode26.6.app/Contents/Developer"))
        processes[0]["exe"] = self.XB
        self.assertEqual(r.writer_entry(300, processes, "/Applications/Xcode26.6.app/Contents/Developer")["pgid"], 300)


class Audit(unittest.TestCase):
    MOCK = "struct MacClipboardManagerTests {}\nrepo.copy(scope: .general)\nrepo.read(scope: .general)\n"

    def audit(self, review=True, **change):
        audit = {"schema": 1, "treeHash": "t", "auditedBy": "Claude (stage 0d)", "auditedModel": "Claude",
                 "suites": [{"suite": "MacClipboardManagerTests", "file": "M.swift",
                             "allowed": [{"word": ".general", "count": 2, "reason": "passed to the mock"}]}],
                 "helpers": [{"file": "Mock/MockRepo.swift", "allowed": []}]}
        audit.update(change)
        audit["review"] = self.review(audit) if review is True else review
        return audit

    def review(self, audit, **change):
        review = {"by": "Codex", "model": "Codex", "file": "artifact/topics/macos-c-abi/reviews/unit-audit-v2.md",
                  "date": "2026-11-24", "treeHash": audit["treeHash"], "tableDigest": r.audit_table_digest(audit)}
        review.update(change)
        return review

    def state(self, audit=None, text=None, helpers=None, tree="t"):
        return r.audit_state(audit or self.audit(), tree, {"M.swift": self.MOCK if text is None else text},
                             {"Mock/MockRepo.swift": "struct MockRepo {}"} if helpers is None else helpers)

    def test_word_counts(self):
        counts = r.audit_word_counts("let p = NSPasteboard.general\nresolve(.general)\nx(scope: .general)\n"
                                     "MacShareManager.shared\nNSSharingServicePicker\nNSGeneralPboard\nNSPasteboard(name: x)")
        self.assertEqual(counts, {"NSPasteboard.general": 1, ".general": 2, "MacShareManager.shared": 1,
                                  "NSSharingService": 1, "NSGeneralPboard": 1, "NSPasteboard(name:": 1})

    def test_allowed_occurrences_must_match(self):
        self.assertEqual(self.state()["suites"], ["MacClipboardManagerTests"])
        for text in (self.MOCK + "PasteboardResolver.resolve(.general)\n", self.MOCK + "MacClipboardManager.shared.copy()\n",
                     "struct MacClipboardManagerTests {}\nrepo.copy(scope: .general)\n",
                     self.MOCK + "NSPasteboard.general.clearContents()\n"):
            self.assertEqual(self.state(text=text)["suites"], [], text)

    def test_the_file_must_declare_the_suite(self):
        self.assertEqual(self.state(text=self.MOCK.replace("MacClipboardManagerTests", "PasteboardResolverTests"))["suites"], [])

    def test_a_suite_twice_or_also_not_listed(self):
        audit = self.audit()
        audit["suites"].append(dict(audit["suites"][0]))
        self.assertEqual(self.state(audit=audit)["suites"], [])
        self.assertEqual(self.state(audit=self.audit(notListed=[{"suite": "MacClipboardManagerTests"}]))["suites"], [])

    def test_helpers_are_counted(self):
        self.assertEqual(self.state(helpers={"Mock/MockRepo.swift": "NSPasteboard.general"})["suites"], [])
        self.assertEqual(self.state(helpers={"Mock/MockRepo.swift": "struct MockRepo {}",
                                             "Mock/Other.swift": "UNUserNotificationCenter.current()"})["suites"], [])

    def test_a_reason_is_required(self):
        audit = self.audit()
        audit["suites"][0]["allowed"][0]["reason"] = ""
        self.assertEqual(self.state(audit=audit)["suites"], [])

    def test_an_expired_or_unreviewed_table_selects_nothing(self):
        state = self.state(tree="other")
        self.assertEqual((state["suites"], state["expired"]), ([], True))
        for review in (None, {"by": "x"}, {"by": "x", "date": "d", "treeHash": "older"}):
            state = self.state(audit=self.audit(review=review))
            self.assertEqual((state["suites"], state["expired"]), ([], True), review)
        good = self.audit()
        for change in ({"treeHash": "older"}, {"tableDigest": "0" * 64}, {"model": "claude "}, {"file": ""},
                       {"file": "somewhere/else.md"}, {"by": ""}):
            audit = dict(good, review=self.review(good, **change))
            self.assertEqual(self.state(audit=audit)["suites"], [], change)  # unit audit review v1: Codex B-3
        changed = dict(good, suites=good["suites"] + [{"suite": "Other", "file": "O.swift", "allowed": []}])
        self.assertFalse(r.audit_reviewed(changed))   # the table changed after its review: stale
        self.assertTrue(r.audit_reviewed(good))
        # N30: new records are kept next to the runner; a folder that only starts alike is not one.
        for place, taken in (("scripts/mac/reviews/unit-audit-v13.md", True), ("scripts/mac/reviewsX/a.md", False),
                             ("artifact/topics/macos-c-abi/results/a.md", False)):
            self.assertEqual(r.audit_reviewed(dict(good, review=self.review(good, file=place))), taken, place)
        plan = mac_plan(audit=state)
        self.assertEqual(plan["unitInvocations"], [])
        self.assertEqual(plan["unitExcluded"], [{"target": "MacLibraryTests", "reason": "auditExpired"}])

    def test_every_enumerated_suite_nested_too_is_in_the_table(self):
        keys = ["MacLibraryTests/MacClipboardManagerTests/a", "MacLibraryTests/P/I/b", "MacLibraryTests/P/c",
                "MacLibraryExampleTests/X/d"]
        self.assertEqual(r.enumerated_suites(keys), ["MacClipboardManagerTests", "P", "P.I"])
        listed = self.audit(notListed=[{"suite": "P"}, {"suite": "P.I"}])
        self.assertEqual(r.audit_state(listed, "t", {"M.swift": self.MOCK}, {"Mock/MockRepo.swift": ""},
                                       r.enumerated_suites(keys))["suites"], ["MacClipboardManagerTests"])
        missing = self.audit(notListed=[{"suite": "P"}])  # Codex B-1: the nested one is missing
        state = r.audit_state(missing, "t", {"M.swift": self.MOCK}, {"Mock/MockRepo.swift": ""}, r.enumerated_suites(keys))
        self.assertEqual((state["suites"], state["expired"]), ([], True))
        self.assertIn("P.I: enumerated but not in the table", state["problems"])
        nested = ["MacLibraryTests/MacClipboardManagerTests/Inner/e"]
        inner = self.audit(notListed=[{"suite": "MacClipboardManagerTests.Inner"}])
        self.assertIn("MacClipboardManagerTests.Inner: nested in an allowed suite but not allowed itself",
                      r.audit_inventory_problems(inner, r.enumerated_suites(nested)))

    def test_the_repository_table_is_bound_to_the_tree(self):
        audit = json.loads((ROOT / r.AUDIT_FILE).read_text(encoding="utf-8"))
        self.assertEqual(audit["schema"], 1)
        self.assertTrue(all(a["reason"] for s in audit["suites"] for a in s["allowed"]))
        self.assertNotIn("SharePickerPresenterTests", [s["suite"] for s in audit["suites"]])
        self.assertNotIn("PasteboardResolverTests", [s["suite"] for s in audit["suites"]])
        self.assertIn("mac/MacLibrary/MacLibrary", r.AUDIT_TREE_PATHS)  # Codex B-2: the sources the suites read
        self.assertFalse([p for p in r.AUDIT_TREE_PATHS if p.startswith("mac/UnityMacPlugin")])  # D-22 (stage 0e)
        keys = r.parse_unit_enumeration(fixture("unit-enumeration.json"), ("MacLibraryTests",))
        self.assertEqual(r.audit_inventory_problems(audit, r.enumerated_suites(keys)), [])  # Codex B-1
        if subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--git-dir"], capture_output=True).returncode != 0:
            self.skipTest("not a git checkout (the mutation harness's copy)")
        self.assertEqual(audit["treeHash"], r.tree_hash(ROOT, r.AUDIT_TREE_PATHS),
                         "the audited tree changed: audit the change, then update treeHash and the review")
        state = r._audit_for(ROOT, "mac")
        self.assertFalse([p for p in state["problems"] if "review" not in p], state["problems"])


class ReplyState(unittest.TestCase):
    ROOT_FRAME = (100, 100, 300, 80)
    MARGIN = 8

    def classify(self, before=None, after=None, fields=None, root=None, margin=None):
        return r.classify_reply_state(root if root is not None else self.ROOT_FRAME,
                                      before if before is not None else [[96, 96, 308, 88]],
                                      after if after is not None else [[96, 96, 308, 88]],
                                      fields if fields is not None else [{"inRoot": True, "focused": True}],
                                      self.MARGIN if margin is None else margin)

    def test_reply_inside_the_banner(self):
        self.assertEqual(self.classify(), "banner")

    def test_the_margin_boundary(self):
        self.assertEqual(self.classify(after=[[92, 92, 316, 96]]), "banner")
        self.assertEqual(self.classify(after=[[91, 92, 317, 96]]), "list")

    def test_a_new_window_or_growth_is_the_list(self):
        self.assertEqual(self.classify(after=[[96, 96, 308, 88], [0, 0, 400, 900]]), "list")
        self.assertEqual(self.classify(after=[[96, 96, 308, 400]]), "list")

    def test_the_field_must_be_one_focused_in_the_root(self):
        for fields in ([], [{"inRoot": True, "focused": False}],
                       [{"inRoot": True, "focused": True}, {"inRoot": True, "focused": False}],
                       [{"inRoot": False, "focused": True}], [{"inRoot": True}]):
            self.assertEqual(self.classify(fields=fields), "unknown", fields)

    def test_a_large_window_holding_the_banner_is_unknown(self):
        # The list may open inside one big window without changing the count or the frame.
        big = [[0, 0, 1200, 900]]
        self.assertEqual(self.classify(before=big, after=big), "unknown")

    def test_missing_values_are_unknown(self):
        self.assertEqual(self.classify(root=[1, 2, 3]), "unknown")
        self.assertEqual(self.classify(before=[[1, 2, 3, None]]), "unknown")
        self.assertEqual(self.classify(before=[]), "unknown")
        self.assertEqual(self.classify(margin=-1), "unknown")
        self.assertEqual(r.classify_reply_state(self.ROOT_FRAME, None, [], [], 8), "unknown")

    def test_a_window_that_lost_the_root_is_unknown(self):
        self.assertEqual(self.classify(after=[[600, 600, 10, 10]]), "unknown")


class Baseline(unittest.TestCase):
    def test_changed_added_removed_and_excluded(self):
        lines, lost = r.compare_with_baseline({"a": "passed", "b": "failed", "d": "passed"},
                                              {"a": "passed", "b": "passed", "c": "passed"}, {"c"},
                                              {"x": "osOnly"}, {"x": "osOnly", "y": "vmOnly"})
        self.assertTrue(lines[0].startswith("changed=1, added=1, removed=1"))
        self.assertIn("excluded changed=1", lines[0])
        self.assertEqual(lost, ["c"])

    def test_lost_coverage_by_a_skip(self):
        _, lost = r.compare_with_baseline({"a": "skipped"}, {"a": "passed"}, set())
        self.assertEqual(lost, ["a"])

    def test_fewer_expanded_runs_is_lost_coverage(self):
        # Same keys and results, one parameterized test ran 2 of its 3 arguments (review v3: Codex A-3).
        current, baseline = {"MacLibraryTests/S/t(a:)": "passed"}, {"MacLibraryTests/S/t(a:)": "passed"}
        lines, lost = r.compare_with_baseline(current, baseline, set(baseline), None, None,
                                              {"MacLibraryTests/S/t(a:)": 2}, {"MacLibraryTests/S/t(a:)": 3})
        self.assertIn("fewer runs=1", lines[0])
        self.assertIn("  RUNS MacLibraryTests/S/t(a:): 3 -> 2", lines)
        self.assertEqual(lost, ["MacLibraryTests/S/t(a:)"])
        _, lost = r.compare_with_baseline(current, baseline, set(baseline), None, None,
                                          {"MacLibraryTests/S/t(a:)": 3}, {"MacLibraryTests/S/t(a:)": 3})
        self.assertEqual(lost, [])
        # An older baseline without the per-test numbers: the expanded total of the target.
        lines, lost = r.compare_with_baseline(current, baseline, set(baseline), None, None,
                                              {"MacLibraryTests/S/t(a:)": 2}, None, {"MacLibraryTests": 3})
        self.assertIn("  RUNS MacLibraryTests (all): 3 -> 2", lines)
        self.assertEqual(lost, ["MacLibraryTests#expandedRuns"])

    def test_more_runs_are_shown_but_not_lost(self):
        current, baseline = {"MacLibraryTests/S/t(a:)": "passed"}, {"MacLibraryTests/S/t(a:)": "passed"}
        lines, lost = r.compare_with_baseline(current, baseline, set(baseline), None, None,
                                              {"MacLibraryTests/S/t(a:)": 4}, {"MacLibraryTests/S/t(a:)": 3})
        self.assertIn("fewer runs=0, more runs=1", lines[0])        # review v4: Codex B-2
        self.assertIn("  RUNS MacLibraryTests/S/t(a:): 3 -> 4", lines)
        self.assertEqual(lost, [])
        lines, lost = r.compare_with_baseline(current, baseline, set(baseline), None, None,
                                              {"MacLibraryTests/S/t(a:)": 4}, None, {"MacLibraryTests": 3})
        self.assertIn("  RUNS MacLibraryTests (all): 3 -> 4", lines)
        self.assertIn("more runs=1", lines[0])
        self.assertEqual(lost, [])

    def test_the_counts_hold_the_declared_and_the_expanded(self):
        counts = r.baseline_counts({"MacLibraryTests/S/t(a:)": "passed", "MacLibraryTests/S/u()": "passed"},
                                   {"MacLibraryTests/S/t(a:)": 3, "MacLibraryTests/S/u()": 1})
        self.assertEqual(counts["MacLibraryTests"], {"passed": 2, "runs": 4})

    def test_the_runs_this_run_compares(self):
        results = [{"test": "MacLibraryTests/S/t(a:)", "result": "passed", "runs": 3},
                   {"test": "MacLibraryTests/S/u()", "result": "passed"},
                   {"test": "MacLibraryTests#summary", "result": "failed"},
                   {"test": "MacLibraryExampleUITests/DialogUITests/testD1_showDialogOK", "result": "passed"}]
        runs = {"MacLibraryTests/S/t(a:)": 3, "MacLibraryTests/S/u()": 1}
        self.assertEqual(r.runs_to_compare(results, {"runs": {"x": 1}, "expandedRuns": {"MacLibraryTests": 4}}),
                         (runs, {"x": 1}, {}))
        self.assertEqual(r.runs_to_compare(results, {"expandedRuns": {"MacLibraryTests": 4}}),
                         (runs, None, {"MacLibraryTests": 4}))

    def test_the_names_a_run_left_in_tmpdir(self):
        before = ["a", "b"]
        after = ["a", "b", "c", r.RUN_FOLDER_PREFIX + "x", r.PRIVATE_PREFIX + "y", r.STAGING_PREFIX + "z"]
        self.assertEqual(r.tmp_new_names(before, after), ["c"])

    def test_names(self):
        self.assertEqual(r.baseline_name("vm", "15.8.3"), "test_mac.baseline.vm-15.8.3.json")
        for where, version in (("mac", "Mac Studio"), ("simulator", "26.2"), ("vm", "")):
            with self.assertRaises(r.RunnerError):
                r.baseline_name(where, version)

    def test_refusals(self):
        vm_env = {"os": "15.8.3", "osBuild": "24H241", "language": "en-US"}
        full = r.make_plan("vm", enumeration(), declarations(), (), None, "15", "a", "b", [], True, None)
        every = keys_of(full["selected"])
        self.assertIsNone(r.baseline_refusal(vm_env, full, False, False, every, []))
        self.assertIsNotNone(r.baseline_refusal(vm_env, full, True, False, every, []))
        self.assertIsNotNone(r.baseline_refusal(vm_env, full, False, True, every, []))
        self.assertIsNotNone(r.baseline_refusal(dict(vm_env, language="ja"), full, False, False, every, []))
        # Every eligible test executed exactly once, and nothing lost (Codex A-7, Claude A-4).
        self.assertIsNotNone(r.baseline_refusal(vm_env, full, False, False, every[1:], []))
        self.assertIsNotNone(r.baseline_refusal(vm_env, full, False, False, every + every[:1], []))
        self.assertIsNotNone(r.baseline_refusal(vm_env, full, False, False, None, []))
        self.assertIsNotNone(r.baseline_refusal(vm_env, full, False, False, every, ["x"]))
        feature = r.make_plan("vm", enumeration(), declarations(), (), "Dialog", "15", "a", "b", [], False, None)
        self.assertIsNotNone(r.baseline_refusal(vm_env, feature, False, False, keys_of(feature["selected"]), []))
        no_unit = r.make_plan("vm", enumeration(), declarations(), (), None, "15", "a", "b", [], False, None)
        self.assertIsNotNone(r.baseline_refusal(vm_env, no_unit, False, False, every, []))
        mac_env = {"os": "26.7.3"}
        plan = mac_plan()
        self.assertIsNone(r.baseline_refusal(mac_env, plan, False, False, keys_of(plan["selected"]), []))
        narrow = mac_plan(allowed=("panels",))
        self.assertIsNotNone(r.baseline_refusal(mac_env, narrow, False, False, keys_of(narrow["selected"]), []))
        expired = mac_plan(audit={"suites": [], "expired": True, "hash": None})
        self.assertIsNotNone(r.baseline_refusal(mac_env, expired, False, False, keys_of(expired["selected"]), []))

    def test_completeness(self):
        plan = r.make_plan("vm", enumeration(), declarations(), (), "Dialog", "15", "a", "b", [], False, None)
        records = [{"test": f"MacLibraryExampleUITests/{k}", "result": "passed"} for k in keys_of(plan["selected"])]
        records.append({"test": "MacLibraryExampleUITests#fixture", "result": "passed"})
        self.assertEqual(r.completeness_problems(plan, records), [])
        self.assertTrue(r.completeness_problems(plan, records[1:]))            # a call that gave nothing
        self.assertTrue(r.completeness_problems(plan, records + records[:1]))  # twice
        self.assertTrue(r.completeness_problems(plan, records[:-1]))            # the fixture result is missing
        full = r.make_plan("vm", enumeration(), declarations(), (), None, "15", "a", "b", [], True, None,
                           unit_keys=unit_keys())
        records = [{"test": f"MacLibraryExampleUITests/{k}", "result": "passed"} for k in keys_of(full["selected"])]
        records += [{"test": f"MacLibraryExampleUITests#{n}", "result": "passed"}
                    for n in ("fixture", "buttonCoverage", "privacyRestore")]
        self.assertEqual(r.completeness_problems(full, records),
                         ["no record of MacLibraryTests", "no record of MacLibraryExampleTests"])
        units = [{"test": k, "result": "passed"} for u in full["unitInvocations"] for k in u["expected"]]
        self.assertEqual(r.completeness_problems(full, records + units), [])
        self.assertEqual(r.completeness_problems(full, records + units[1:]),
                         ["the records of MacLibraryTests are not exactly its planned tests"])

    def test_the_excluded_map_holds_the_unit_targets(self):
        expired = mac_plan(audit={"suites": [], "expired": True, "hash": None})
        self.assertEqual(r.excluded_map(expired)["MacLibraryTests"], "auditExpired")

    def test_the_latest_baseline_of_the_same_kind(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("test_mac.baseline.mac-26.7.3.json", "test_mac.baseline.mac-26.10.json",
                         "test_mac.baseline.mac-26.11.2026-11-23.json", "test_mac.baseline.vm-27.json"):
                (pathlib.Path(d) / name).write_text("{}")
            self.assertEqual(r.latest_baseline(d, "mac").name, "test_mac.baseline.mac-26.10.json")
            self.assertIsNone(r.latest_baseline(d + "/none", "mac"))

    def test_the_baseline_keeps_eligible_executed_and_excluded(self):
        plan = r.make_plan("vm", upgrade_enumeration(), upgrade_declarations(), (), None, "15", "a", "b", [], True, None)
        results = {"MacLibraryExampleUITests/" + D1: "passed"}
        baseline = r.make_baseline({"os": "15.8.3"}, plan, results, {D1: 3.0}, "2026-11-23T00:00:00+00:00")
        self.assertEqual(len(baseline["eligible"]), 129)
        self.assertEqual(baseline["executed"], [D1])  # the same form as eligible (Codex v2 B-5)
        snapshot = {"scripts/mac/test_mac.sh": "1" * 64}
        named = r.make_baseline({"os": "15.8.3"}, dict(plan, runnerFiles=snapshot), results, {}, "2026-11-23T00:00:00+00:00")
        self.assertEqual(named["source"]["runnerFiles"], snapshot)  # the run's snapshot (review v4: Codex A-3)
        full = {f"MacLibraryExampleUITests/{k}": "passed" for k in keys_of(plan["selected"])}
        whole = r.make_baseline({"os": "15.8.3"}, plan, full, {}, "2026-11-23T00:00:00+00:00")
        self.assertEqual(whole["eligible"], whole["executed"])
        # The upgrade test's seven are excluded as scriptOnly, the difference from the earlier baseline UG-14 accepts.
        self.assertEqual(baseline["excluded"], dict(sorted(
            [(k, "osOnly") for k in r.OS_ONLY_TESTS if k not in UPGRADE_KEYS] + [(k, "scriptOnly") for k in UPGRADE_KEYS])))
        self.assertEqual(baseline["source"]["head"], "a")

    def test_the_estimate_reads_the_baseline_seconds(self):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "test_mac.baseline.vm-15.8.3.json").write_text(json.dumps({"seconds": {D1: 7.0}}))
            durations = r._durations(d, "26.7.3", "mac")
            plan = mac_plan()
            keys = [k for inv in plan["invocations"] for k in inv["expected"]]
            self.assertIn(D1, keys)
            self.assertEqual(r.estimate_seconds([D1], durations, per_call=0), 7)

    def test_the_estimate(self):
        self.assertEqual(r.estimate_seconds(["a", "b"], {"a": 10}, default=60, per_call=5), 80)


class RemovedTests(unittest.TestCase):
    """The table of tests removed on purpose (scripts/mac/baselines/test_mac.baseline.removed.json): only a baseline being saved
    reads it, only its tests may be missing, a listed test this tree has and any error of the table refuse the save,
    for the sample's and the C ABI's profiles alike."""

    OLD, GONE, KEPT = "MacLibraryTests/S/old", "MacLibraryTests/S/gone", "MacLibraryTests/S/kept"

    def setUp(self):
        self.addCleanup(r.apply_profile, "sample")
        self.repo = pathlib.Path(tempfile.mkdtemp(prefix="ntk-removed."))
        self.addCleanup(shutil.rmtree, self.repo, True)
        (self.repo / "a.txt").write_text("a")
        git(self.repo, "init", "-q")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "x")
        self.head = subprocess.run(["git", "-C", str(self.repo), "rev-parse", "HEAD"], capture_output=True,
                                   text=True).stdout.strip()

    def entry(self, test, **changes):
        return dict({"test": test, "kind": "renamed", "reason": "renamed in 2.0.0", "replacement": self.KEPT,
                     "commit": self.head}, **changes)

    def write_table(self, folder, tests, name=None):
        path = pathlib.Path(folder) / (name or r.removed_table_name())
        path.write_text(json.dumps({"schema": 1, "tests": tests}) if isinstance(tests, list) else tests)
        return path

    def test_the_comparison_shows_an_allowed_removal_and_keeps_the_others_lost(self):
        baseline = {self.OLD: "passed", self.GONE: "passed", self.KEPT: "passed"}
        allowed = {self.OLD: self.entry(self.OLD)}
        lines, lost = r.compare_with_baseline({self.KEPT: "passed"}, baseline, set(baseline), allowed_removed=allowed)
        self.assertIn("removed=2", lines[0])
        self.assertIn("removed allowed=1", lines[0])
        self.assertIn(f"  REMOVED {self.OLD}: passed (did not run; allowed: renamed in {self.head[:8]}, now {self.KEPT})",
                      lines)
        self.assertEqual(lost, [self.GONE])
        # Without the table (no --baseline) the removal is lost coverage, as before.
        self.assertEqual(r.compare_with_baseline({self.KEPT: "passed"}, baseline, set(baseline))[1], [self.GONE, self.OLD])
        # A listed test that skipped is still lost: the table allows a test that is not there, nothing else.
        self.assertEqual(r.compare_with_baseline({self.KEPT: "passed", self.OLD: "skipped"}, baseline, set(baseline),
                                                 allowed_removed=allowed)[1], [self.GONE, self.OLD])

    def test_the_committed_table_is_well_formed(self):
        table = r.load_removed_table(ROOT / "scripts" / "mac" / "baselines" / "test_mac.baseline.removed.json")
        self.assertEqual(len(table), 11)
        for test, entry in table.items():
            self.assertTrue(test.startswith(("MacLibraryTests/", "MacLibraryExampleTests/")), test)
            self.assertEqual(entry["replacement"] is None, entry["kind"] == "removed", test)

    def test_a_malformed_table_is_refused_whole(self):
        good = self.entry(self.OLD)
        cases = {
            "not json": "{",
            "a list": "[]",
            "no schema": json.dumps({"tests": [good]}),
            "schema 2": json.dumps({"schema": 2, "tests": [good]}),
            "another key": json.dumps({"schema": 1, "tests": [good], "x": 1}),
            "entry not an object": [good, "x"],
            "a key missing": [{k: v for k, v in good.items() if k != "reason"}],
            "a key more": [dict(good, note="x")],
            "kind": [self.entry(self.OLD, kind="deleted")],
            "empty reason": [self.entry(self.OLD, reason=" ")],
            "renamed without replacement": [self.entry(self.OLD, replacement=None)],
            "moved without replacement": [self.entry(self.OLD, kind="moved", replacement=None)],
            "replacement is the test": [self.entry(self.OLD, replacement=self.OLD)],
            "replacement of another target": [self.entry(self.OLD, replacement="Other/S/t")],
            "test of another target": [self.entry("Other/S/old")],
            "test without a suite": [self.entry("MacLibraryTests")],
            "short commit": [self.entry(self.OLD, commit=self.head[:8])],
            "upper case commit": [self.entry(self.OLD, commit=self.head.upper())],
            "listed twice": [good, self.entry(self.OLD, kind="moved")],
        }
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(r.load_removed_table(pathlib.Path(d) / "none.json"), {})
            for name, tests in cases.items():
                with self.assertRaises(r.RunnerError, msg=name):
                    r.load_removed_table(self.write_table(d, tests))
            path = self.write_table(d, [good, self.entry(self.GONE, kind="removed", replacement=None)])
            self.assertEqual(sorted(r.load_removed_table(path)), [self.GONE, self.OLD])
            link = pathlib.Path(d) / "link.json"
            link.symlink_to(path)
            with self.assertRaises(r.RunnerError):
                r.load_removed_table(link)

    def test_a_listed_test_of_this_tree_a_missing_replacement_and_a_foreign_commit_are_problems(self):
        baseline = {self.OLD: "passed", self.KEPT: "passed"}
        table = {self.OLD: self.entry(self.OLD)}
        self.assertEqual(r.removed_table_problems(table, {self.KEPT}, baseline, self.repo), [])
        self.assertIn("is in this tree", " ".join(r.removed_table_problems(table, {self.KEPT, self.OLD}, baseline)))
        self.assertIn("is not in this tree", " ".join(r.removed_table_problems(table, set(), baseline)))
        foreign = {self.OLD: self.entry(self.OLD, commit="f" * 40)}
        self.assertIn("not in HEAD's history", " ".join(r.removed_table_problems(foreign, {self.KEPT}, baseline, self.repo)))
        # The plan's enumeration and the unit tests its calls expected are this tree too, not only the results.
        plan = {"enumeration": [f"{r.UI_TARGET}/DialogUITests/testD1_x()"],
                "unitInvocations": [{"target": "MacLibraryTests", "expected": [self.OLD]}]}
        self.assertEqual(r.known_tests(plan, {self.KEPT: "passed"}),
                         {self.KEPT, self.OLD, f"{r.UI_TARGET}/DialogUITests/testD1_x"})

    def summary(self, profile, table, current, save=True, existing=(), created="2026-11-29T00:00:00+00:00",
                existing_run=(), baseline=True):
        """cmd_summary of a VM run of `profile` whose previous baseline passed OLD, GONE and KEPT (unit tests) and one UI
        test; the checks of baseline_refusal but the lost and failed tests are out of the way. The baselines are in
        self.folder (with `existing`), the run's plan, environment and results in self.run (with `existing_run`)."""
        r.apply_profile(profile)
        ui_key = "DialogUITests/testD1_x" if profile == "sample" else "DialogCApiUITests/testCD1_x"
        folder = pathlib.Path(tempfile.mkdtemp(prefix="ntk-removed-summary."))
        self.addCleanup(shutil.rmtree, folder, True)
        plan = {"schema": 1, "where": "vm26", "feature": None, "qualification": None, "allow": [], "excluded": [],
                "unitExcluded": [], "enumeration": [f"{r.UI_TARGET}/{ui_key}()"], "selected": [],
                "invocations": [{"stage": "ui", "expected": [ui_key]}],
                "unitInvocations": [{"target": "MacLibraryTests", "onlyTesting": ["MacLibraryTests"],
                                     "expected": sorted(current)}],
                "head": self.head, "macTree": "b" * 64, "declarationsHash": None, "tablesHash": None,
                "auditHash": None, "runnerFiles": {}}
        if profile != "sample":
            plan["profile"] = profile
        records = [{"test": f"{r.UI_TARGET}/{ui_key}", "result": "passed"},
                   {"test": f"{r.UI_TARGET}#fixture", "result": "passed"},
                   {"test": f"{r.UI_TARGET}#buttonCoverage", "result": "passed"}] + \
                  [{"test": t, "result": "passed"} for t in sorted(current)]
        run = folder / "run"
        run.mkdir()
        (run / "plan.json").write_text(json.dumps(plan))
        (run / "environment.json").write_text(json.dumps({"os": "26.6.2"}))
        (run / "results.jsonl").write_text("".join(json.dumps(x) + "\n" for x in records))
        baseline_path = folder / r.baseline_name("vm26", "26.6.2")
        for name in existing:
            (folder / name).write_text("{}")
        for name in existing_run:
            (run / name).write_text("{}")
        self.folder, self.run = folder, run
        baseline_path.write_text(json.dumps({"createdAt": created, "results": {
            f"{r.UI_TARGET}/{ui_key}": "passed", self.OLD: "passed", self.GONE: "passed", self.KEPT: "passed"}}))
        if not baseline:
            baseline_path.unlink()
        if table is not None:
            self.write_table(folder, table)
        argv = ["--profile", profile, "summary", "--plan", str(run / "plan.json"), "--environment",
                str(run / "environment.json"), "--results", str(run / "results.jsonl"),
                "--baseline-dir", str(folder), "--repo", str(self.repo)] + (["--save-baseline"] if save else [])
        refusal = lambda env, plan, failed, dirty, executed, lost, records: "lost" if lost else ("failed" if failed else None)
        out, self.err = io.StringIO(), io.StringIO()
        with unittest.mock.patch.object(r, "baseline_refusal", refusal), \
                unittest.mock.patch.object(r, "git_mac_changes", lambda repo: []), \
                unittest.mock.patch.object(r, "snapshot_changed", lambda repo, plan: False), \
                unittest.mock.patch.object(r, "runner_changed", lambda repo, plan: False), \
                redirect_stdout(out), redirect_stderr(self.err):
            code = r.main(argv)
        saved = json.loads(baseline_path.read_text()) if baseline_path.is_file() else None
        return code, out.getvalue(), saved

    def test_a_run_with_nothing_to_compare_with_fails(self):
        for profile in ("sample", "capi"):
            with self.subTest(profile=profile):
                every = {self.OLD, self.GONE, self.KEPT}
                code, out, _ = self.summary(profile, None, every, save=False)
                self.assertEqual(code, 0, out)
                code, out, _ = self.summary(profile, None, every, save=False, baseline=False)
                self.assertEqual(code, 1, out)
                self.assertIn("there is nothing to compare with", out)
                code, out, saved = self.summary(profile, None, every, baseline=False)
                self.assertEqual(code, 0, out)
                self.assertTrue(saved["results"])

    def test_what_a_run_leaves_out_is_said(self):
        plan = r.make_plan("vm", enumeration(), declarations(), [], "Dialog", "15", "h", "t", [], False, None)
        lines = "\n".join(r.not_run(plan, [{"test": "MacLibraryTests/A/b", "result": "skipped"}]))
        for part in ("UI tests of the other features: Clipboard ", "Notification ", "Share ", "--upgrade", "--skip-unit",
                     "every button", "testM1b_backReturnsToTheMenu: it does not run here (osOnly)", "A/b: it skips here"):
            self.assertIn(part, lines)
        # A class that is gone belongs to every run: no table says which feature it was.
        self.assertTrue(r.in_run_scope(f"{r.UI_TARGET}/GoneUITests/testG_x", plan))
        self.assertTrue(r.in_run_scope(f"{r.UI_TARGET}/ClipboardPasteUITests/testG_x", plan),
                        "a test that is gone, of a feature that did not run")
        here = next(r.key_from_enumeration_id(i) for i in enumeration() if "/ClipboardPasteUITests/" in i)
        self.assertFalse(r.in_run_scope(f"{r.UI_TARGET}/{here}", plan))

    def test_the_save_allows_only_the_listed_tests_in_both_profiles(self):
        for profile in ("sample", "capi"):
            with self.subTest(profile=profile):
                old, gone = self.entry(self.OLD), self.entry(self.GONE, kind="removed", replacement=None)
                # Both missing tests listed: saved, the removals shown and named in the new baseline.
                code, out, saved = self.summary(profile, [old, gone], {self.KEPT})
                self.assertEqual(code, 0, out)
                self.assertIn("[baseline] saved", out)
                self.assertIn(f"  REMOVED {self.OLD}: passed (did not run; allowed: renamed", out)
                self.assertEqual(sorted(saved["removedAllowed"]), [self.GONE, self.OLD])
                self.assertNotIn(self.OLD, saved["results"])
                # One missing test not listed: lost, refused as before.
                code, out, saved = self.summary(profile, [old], {self.KEPT})
                self.assertEqual(code, 1)
                self.assertIn("[baseline] not saved: lost", out)
                self.assertIn(f"  REMOVED {self.GONE}: passed (did not run)", out)
                self.assertIn(self.GONE, saved["results"], "the previous baseline stays")
                # No table: refused as before.
                code, out, _ = self.summary(profile, None, {self.KEPT})
                self.assertIn("[baseline] not saved: lost", out)
                # A listed test that is in this tree: an error of the table.
                code, out, _ = self.summary(profile, [old, gone], {self.KEPT, self.GONE})
                self.assertEqual(code, 1)
                self.assertIn("is listed as removed and is in this tree", out)
                self.assertIn("[baseline] not saved: ", out)
                # A malformed table: refused, nothing of it allowed.
                code, out, _ = self.summary(profile, [old, dict(gone, kind="gone")], {self.KEPT})
                self.assertEqual(code, 1)
                self.assertIn("[baseline] not saved: ", out)
                self.assertIn("kind must be one of", out)
                self.assertNotIn("allowed:", out)
                # Without --baseline the table is not read: the removals are lost coverage, as before.
                code, out, _ = self.summary(profile, [old, gone], {self.KEPT}, save=False)
                self.assertEqual(code, 1)
                self.assertNotIn("allowed:", out)

    def test_the_previous_baseline_is_kept_in_the_run_folder_under_its_time(self):
        """2026-12-02: the 26 VM's --capi-ui --baseline of the day stopped on the .2026-11-30.json an earlier save of
        the same day left. The kept name now has the UTC time to the second; the old date-only names stay.
        2026-12-12: the copy goes to the run's folder (beside --results), never beside the baselines."""
        old, gone = self.entry(self.OLD), self.entry(self.GONE, kind="removed", replacement=None)
        for profile in ("sample", "capi"):
            with self.subTest(profile=profile):
                r.apply_profile(profile)
                name = r.baseline_name("vm26", "26.6.2")[:-len(".json")]
                code, out, _ = self.summary(profile, [old, gone], {self.KEPT}, existing=(f"{name}.2026-11-30.json",),
                                            created="2026-11-30T18:45:01+00:00")
                self.assertEqual(code, 0, out)
                self.assertIn(f"[baseline] the previous baseline is kept in this run's folder as "
                              f"{name}.2026-11-30T184501Z.json", out)
                kept = json.loads((self.run / f"{name}.2026-11-30T184501Z.json").read_text())
                self.assertEqual(kept["createdAt"], "2026-11-30T18:45:01+00:00", "the previous baseline, as it was")
                self.assertFalse((self.folder / f"{name}.2026-11-30T184501Z.json").exists(), "nothing beside the baselines")
                self.assertTrue((self.folder / f"{name}.2026-11-30.json").is_file(), "the date-only name stays")
                self.assertIn("[baseline] saved", out)
                # The same second already kept: stopped, nothing overwritten, the baseline as it was.
                code, out, saved = self.summary(profile, [old, gone], {self.KEPT},
                                                existing_run=(f"{name}.2026-11-30T184501Z.json",),
                                                created="2026-11-30T18:45:01+00:00")
                self.assertEqual(code, 1)
                self.assertIn(f"{name}.2026-11-30T184501Z.json exists in this run's folder; not overwriting an earlier "
                              f"baseline", self.err.getvalue() + out)
                self.assertEqual(saved["createdAt"], "2026-11-30T18:45:01+00:00")
                self.assertEqual((self.run / f"{name}.2026-11-30T184501Z.json").read_text(), "{}")

    def test_the_kept_name_of_a_baseline(self):
        base = "test_mac.capi-ui.baseline.vm26-26.6.2.json"
        self.assertEqual(r.dated_baseline_name(base, "2026-11-30T18:45:01+00:00"),
                         "test_mac.capi-ui.baseline.vm26-26.6.2.2026-11-30T184501Z.json")
        self.assertEqual(r.dated_baseline_name(base, "2026-12-01T09:00:00+09:00"),
                         "test_mac.capi-ui.baseline.vm26-26.6.2.2026-12-01T000000Z.json", "UTC")
        self.assertEqual(r.dated_baseline_name(base, "2026-11-30T15:30:12Z"),
                         "test_mac.capi-ui.baseline.vm26-26.6.2.2026-11-30T153012Z.json")
        for bad in (None, "", "yesterday", "2026-11-30T00:00:00"):
            self.assertEqual(r.dated_baseline_name(base, bad), "test_mac.capi-ui.baseline.vm26-26.6.2.undated.json", bad)
        with tempfile.TemporaryDirectory() as d:
            for name in ("test_mac.baseline.vm26-26.6.2.json", "test_mac.baseline.vm26-26.6.2.2026-11-30T184501Z.json",
                         "test_mac.baseline.vm26-26.6.2.2026-11-30.json"):
                (pathlib.Path(d) / name).write_text("{}")
            self.assertEqual(r.latest_baseline(d, "vm26").name, "test_mac.baseline.vm26-26.6.2.json")

    def test_each_profile_reads_its_own_table(self):
        self.assertEqual(r.removed_table_name(), "test_mac.baseline.removed.json")
        r.apply_profile("capi")
        self.assertEqual(r.removed_table_name(), "test_mac.capi-ui.baseline.removed.json")


class Coverage(unittest.TestCase):
    def test_the_buttons_come_from_the_sample(self):
        buttons = r.expected_buttons({n: (SAMPLE_DIR / f).read_text() for n, f in (
            ("dialog", "DialogSampleView.swift"), ("notification", "NotificationSampleView.swift"),
            ("share", "ShareSampleView.swift"))})
        self.assertEqual(len(buttons), 52)  # + 4 Dialog (1b C2), 4 Share (C3) and 1 Notification (C6) buttons
        self.assertIn("notification.button.SetBadgeCount1", buttons)

    def write(self, d, name, value):
        (pathlib.Path(d) / name).write_text(value)

    def test_every_test_one_attachment_and_every_button(self):
        with tempfile.TemporaryDirectory() as d:
            self.write(d, "1.json", json.dumps(["dialog.button.A"]))
            self.write(d, "2.json", json.dumps(["dialog.button.B"]))
            manifest = [{"testIdentifier": D1 + "()", "attachments": [
                {"suggestedHumanReadableName": "ntk-button-coverage-v1_0_ABC.json", "exportedFileName": "1.json"}]},
                {"testIdentifier": D2 + "()", "attachments": [
                    {"suggestedHumanReadableName": "ntk-button-coverage-v1.json", "exportedFileName": "2.json"}]}]
            buttons = ["dialog.button.A", "dialog.button.B"]
            self.assertEqual(r.coverage_problems(manifest, d, [D1, D2], buttons), [])
            self.assertTrue(r.coverage_problems(manifest, d, [D1, D2], buttons + ["dialog.button.C"]))
            self.assertTrue(r.coverage_problems(manifest[:1], d, [D1, D2], buttons[:1]))
            self.write(d, "2.json", "{broken")
            self.assertTrue(r.coverage_problems(manifest, d, [D1, D2], buttons[:1]))
            twice = manifest + [manifest[0]]
            self.assertTrue(r.coverage_problems(twice, d, [D1], buttons[:1]))


class Fixture(unittest.TestCase):
    def test_the_fixture_is_made_anew_without_following_links(self):
        root = "/private/tmp/ntk-uitest-selftest-" + os.urandom(3).hex()
        try:
            r.fixture_create(root)
            manifest = r.fixture_manifest(root)
            self.assertEqual(sorted(manifest), sorted(r.FIXTURE_ITEMS))
            with self.assertRaises(r.RunnerError):
                r.fixture_create(root)  # never reused
        finally:
            shutil.rmtree(root, ignore_errors=True)
        with tempfile.TemporaryDirectory() as elsewhere:
            os.symlink(elsewhere, root)
            try:
                with self.assertRaises(r.RunnerError):
                    r.fixture_create(root)
                with self.assertRaises(r.RunnerError):
                    r.fixture_manifest(root)
                self.assertEqual(os.listdir(elsewhere), [])
            finally:
                os.unlink(root)

    def make(self):
        root = pathlib.Path("/private/tmp/ntk-uitest-selftest-" + os.urandom(3).hex())
        (root / "dirA").mkdir(parents=True)
        (root / "dirB").mkdir()
        for name in ("a.txt", "b.txt", "note.md", "pic.png", "default.txt"):
            (root / name).write_text(name)
        return root

    def test_the_ds_store_aside_any_change_is_found(self):
        root = self.make()
        try:
            before = r.fixture_manifest(root)
            (root / ".DS_Store").write_text("panel")
            self.assertEqual(r.fixture_problems(before, r.fixture_manifest(root)), [])
            (root / "default.txt").write_text("written")
            self.assertTrue(r.fixture_problems(before, r.fixture_manifest(root)))
            (root / "default.txt").write_text("default.txt")
            (root / "new-file.txt").write_text("")
            self.assertTrue(r.fixture_problems(before, r.fixture_manifest(root)))
            (root / "new-file.txt").unlink()
            os.symlink("/etc", root / "dirA" / "link")
            self.assertTrue(r.fixture_problems(before, r.fixture_manifest(root)))
        finally:
            shutil.rmtree(root)

    def test_a_symlink_fails_even_when_unchanged(self):
        manifest = {name: "x" for name in r.FIXTURE_ITEMS}
        manifest["dirA/link"] = "symlink"
        self.assertTrue(r.fixture_problems(manifest, dict(manifest)))
        manifest.pop("dirA/link")
        self.assertEqual(r.fixture_problems(manifest, dict(manifest)), [])

    def test_only_the_fixture_folder(self):
        with self.assertRaises(r.RunnerError):
            r.fixture_manifest("/Users/someone")


LSDUMP = """bundle id:   1
path:        /Users/me/Library/Developer/Xcode/DerivedData/MacWorkspace-abc/Build/Products/Debug/MacLibraryExample.app (0x1)
identifier:  com.jonghyunkim.mac.nativetoolkit.example
----------------------------------------------------------------
bundle id:   2
path:        /private/var/folders/T/ntk-test-mac.x/dd-ui/Build/Products/Debug/MacLibraryExample.app (0x2)
identifier:  com.jonghyunkim.mac.nativetoolkit.example
----------------------------------------------------------------
bundle id:   3
path:        /Applications/Safari.app (0x3)
identifier:  com.apple.Safari
----------------------------------------------------------------
bundle id:   4
path:        /Users/me/repo/mac/MacLibraryExample/build/x/MacLibraryExampleUITests-Runner.app (0x4)
identifier:  mac.library.example.MacLibraryExampleUITests.xctrunner
"""


class LaunchServices(unittest.TestCase):
    def test_copies_outside_this_run_with_marks_only(self):
        copies = r.lsregister_copies(LSDUMP, (r.SAMPLE_BUNDLE_ID, r.RUNNER_BUNDLE_ID), "/private/var/folders/T/ntk-test-mac.x",
                                     "/Users/me/repo", "/Users/me/Library/Developer/Xcode/DerivedData")
        self.assertEqual([c["place"] for c in copies], ["derivedData", "repository"])
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{12}", c["mark"]) for c in copies))

    def test_the_copy_mark(self):
        self.assertTrue(re.fullmatch(r"copy=[0-9a-f]{12}", r.copy_mark("/private/tmp")))


def copy_tests():
    d = tempfile.mkdtemp(prefix="ntk-mac-tests.")
    shutil.copytree(TESTS_DIR, pathlib.Path(d) / "tests")
    return pathlib.Path(d), pathlib.Path(d) / "tests"


class SourceRules(unittest.TestCase):
    def test_the_real_folder_passes(self):
        self.assertEqual(r.check_test_folder(TESTS_DIR, PBXPROJ.read_text()), [])
        self.assertEqual(r.frozen_file_problems(TESTS_DIR), [])
        self.assertEqual(r.trusted_part_changes(TESTS_DIR), [])

    def problems_after(self, relative, old, new):
        base, tests = copy_tests()
        try:
            path = tests / relative
            if old is None:
                path.write_text(new)
            else:
                text = path.read_text()
                self.assertEqual(text.count(old), 1, old)
                path.write_text(text.replace(old, new))
            return r.check_test_folder(tests, PBXPROJ.read_text()) + r.frozen_file_problems(tests), \
                r.trusted_part_changes(tests)
        finally:
            shutil.rmtree(base)

    def test_breaking_a_test_file(self):
        cases = [
            ("DialogUITests.swift", "import XCTest\n", "import XCTest\n#if DEBUG\n#endif\n"),
            ("DialogUITests.swift", "final class DialogUITests", "class DialogUITests"),
            ("DialogUITests.swift", "import XCTest\n", "import XCTest\nimport AppKit\n"),
            ("DialogUITests.swift", "import XCTest\n", "import XCTest\nlet x = supportRoot\n"),
            ("DialogUITests.swift", "import XCTest\n", "import XCTest\nfunc f(e: XCUIElement) { e.typeText(\"a\") }\n"),
            ("DialogUITests.swift", "import XCTest\n", "import XCTest\nlet s = \"dialog.button.ShowDialog\"\n"),
            ("DialogUITests.swift", "import XCTest\n", "import XCTest\nfunc g() { XCTExpectFailure(\"x\") }\n"),
            ("DialogUITests.swift", "import XCTest\n", "import XCTest\nextension DialogUITests {}\n"),
            ("DialogUITests.swift", "try alert.typeKey(key)", "try sample.typeKey(key)"),
            ("NavigationUITests.swift", "    func testM1a_menuOpensEachScreen() throws {",
             "    func testM1a_menuOpensEachScreen() async throws {"),
        ]
        for relative, old, new in cases:
            problems, _ = self.problems_after(relative, old, new)
            self.assertTrue(problems, new)

    def test_breaking_a_frozen_file(self):
        problems, _ = self.problems_after("ClipboardSampleWaitRuleTests.swift", "import XCTest\n", "import XCTest\n\n")
        self.assertTrue(any("frozen" in p for p in problems))

    def test_breaking_the_trusted_part(self):
        _, changes = self.problems_after("Support/SampleApp.swift", "import AppKit\n", "import AppKit\n\n")
        self.assertEqual([c[0] for c in changes], ["Support/SampleApp.swift"])
        problems, _ = self.problems_after("Support/Extra.swift", None, "import Foundation\n")
        self.assertTrue(any("not in the trusted table" in p for p in problems))

    def test_regex_literals_and_division(self):
        tokens = r.lex('let m = text.firstMatch(of: /let name = "([^"]+)"/)\nlet q = a / b / c\nlet e = #/x"y/#\n')
        self.assertEqual([t.text for t in tokens if t.kind == "regex"], ['/let name = "([^"]+)"/', '#/x"y/#'])
        self.assertFalse([t for t in tokens if t.kind == "string"])
        self.assertEqual(sum(1 for t in tokens if t.kind == "punct" and t.text == "/"), 2)

    def test_a_bundle_table_that_differs(self):
        with tempfile.TemporaryDirectory() as d:
            copy = pathlib.Path(d) / "DeviceRequirements.json"
            copy.write_text((TESTS_DIR / r.DECLARATIONS_FILE).read_text() + " ")
            self.assertTrue(r.bundle_declaration_problems(TESTS_DIR / r.DECLARATIONS_FILE, [copy]))
            self.assertTrue(r.bundle_declaration_problems(TESTS_DIR / r.DECLARATIONS_FILE, []))


class BinaryInventory(unittest.TestCase):
    def test_the_real_bundle_holds_the_enumerated_tests(self):
        keys = r.binary_test_keys(r.parse_otool_classes(fixture("otool-ov.txt"), fixture("otool-l.txt")))
        self.assertEqual(r.binary_inventory_problems(keys, enumeration()), [])
        self.assertTrue(r.binary_inventory_problems(keys[1:], enumeration()))
        self.assertTrue(r.binary_inventory_problems(keys + [keys[0]], enumeration()))


def function_body(text, name):
    m = re.search(r"^" + re.escape(name) + r"\(\) \{[^\n]*\n(.*?)^\}\n", text, re.S | re.M)
    assert m, name
    return m.group(1)


class Calls(unittest.TestCase):
    """The checks right before every xcodebuild on this Mac (Claude A-1, Codex A-2, B-2, Claude B-10)."""
    ROOT_DIR = "/private/var/folders/x/T/ntk-test-mac.abc"
    NAMES = ["MacLibraryExampleUITests/DialogUITests/testD1_showDialogOK()"]

    def test_call(self, *extra, drop=None, names=None):
        args = ["test-without-building", "-xctestrun", self.ROOT_DIR + "/dd-ui/Build/Products/x.xctestrun",
                "-destination", "platform=macOS,arch=arm64"] + ["-only-testing:" + n for n in (names or self.NAMES)] + \
            ["-derivedDataPath", self.ROOT_DIR + "/dd-test", "-resultBundlePath", self.ROOT_DIR + "/ui-0.xcresult"]
        if drop:
            i = args.index(drop)
            del args[i:i + 2]
        return args + list(extra)

    def test_the_planned_call_passes(self):
        self.assertEqual(r.call_problems(self.ROOT_DIR, self.test_call(), "test", self.NAMES), [])
        build = ["build-for-testing", "-workspace", self.ROOT_DIR + "/src/mac/MacWorkspace.xcworkspace", "-scheme",
                 "MacLibraryExample", "-derivedDataPath", self.ROOT_DIR + "/dd-ui"]
        self.assertEqual(r.call_problems(self.ROOT_DIR, build, "build"), [])

    def test_paths_outside_twice_or_missing(self):
        for args in (self.test_call(drop="-derivedDataPath"), self.test_call(drop="-resultBundlePath"),
                     self.test_call("-derivedDataPath", self.ROOT_DIR + "/again"),
                     self.test_call("-derivedDataPath=" + self.ROOT_DIR + "/x"),
                     [a.replace(self.ROOT_DIR + "/dd-test", "/Users/x/Library/Developer/Xcode/DerivedData") for a in self.test_call()],
                     [a.replace(self.ROOT_DIR + "/dd-test", self.ROOT_DIR + "/../escape") for a in self.test_call()],
                     [a.replace(self.ROOT_DIR + "/dd-test", self.ROOT_DIR) for a in self.test_call()],
                     self.test_call("build-for-testing"), self.test_call("test")):
            self.assertTrue(r.call_problems(self.ROOT_DIR, args, "test", self.NAMES), args)

    def test_names_must_be_the_plans(self):
        self.assertTrue(r.call_problems(self.ROOT_DIR, self.test_call(names=[]), "test", self.NAMES)
                        if False else r.call_problems(self.ROOT_DIR, [a for a in self.test_call() if not a.startswith("-only")],
                                                      "test", self.NAMES))
        self.assertTrue(r.call_problems(self.ROOT_DIR, self.test_call(names=["MacLibraryExampleUITests/ShareUITests/testS2_shareTextCopy()"]),
                                        "test", self.NAMES))
        self.assertTrue(r.call_problems(self.ROOT_DIR, self.test_call("-skip-testing:X"), "test", self.NAMES))
        self.assertTrue(r.call_problems(self.ROOT_DIR, self.test_call("-only-testing", "X"), "test", self.NAMES))
        self.assertTrue(r.call_problems(self.ROOT_DIR, self.test_call(), "test", []))
        # No names on either side is still refused: a test call without -only-testing runs everything.
        self.assertTrue(r.call_problems(self.ROOT_DIR, [a for a in self.test_call() if not a.startswith("-only")], "test", []))

    def test_only_the_runners_options_and_values(self):
        for extra in (("-xcconfig", "/tmp/x.xcconfig"), ("-test-iterations", "3"), ("OTHER_SWIFT_FLAGS=-DX",),
                      ("-parallel-testing-enabled", "YES"), ("-collect-test-diagnostics", "on-failure")):
            self.assertTrue(r.call_problems(self.ROOT_DIR, self.test_call(*extra), "test", self.NAMES), extra)
        wrong = [a.replace("platform=macOS,arch=arm64", "platform=macOS,arch=x86_64") for a in self.test_call()]
        self.assertTrue(r.call_problems(self.ROOT_DIR, wrong, "test", self.NAMES))
        self.assertTrue(r.call_problems(self.ROOT_DIR, self.test_call(drop="-destination"), "test", self.NAMES))
        build = ["build-for-testing", "-workspace", self.ROOT_DIR + "/src/mac/MacWorkspace.xcworkspace", "-scheme",
                 "SomeOtherScheme", "-derivedDataPath", self.ROOT_DIR + "/dd-ui"]
        self.assertTrue(r.call_problems(self.ROOT_DIR, build, "build"))

    def test_symlinks_in_the_paths(self):
        with tempfile.TemporaryDirectory() as d:
            root = os.path.realpath(d)
            os.mkdir(root + "/real")
            os.symlink(root + "/real", root + "/dd-test")
            args = ["-derivedDataPath", root + "/dd-test/x"]
            self.assertTrue(r.path_symlink_problems(root, args))
            self.assertEqual(r.path_symlink_problems(root, ["-derivedDataPath", root + "/real/x"]), [])

    def test_unit_names_on_this_mac_are_the_audited_suites(self):
        plan = mac_plan()
        self.assertEqual(r.unit_only_testing_arguments(plan, 0), ["-only-testing:MacLibraryTests/DetectionUseCaseTests"])
        for names in (["MacLibraryTests"], ["MacLibraryTests/PasteboardResolverTests"], ["MacLibraryExampleTests"], []):
            plan["unitInvocations"][0]["onlyTesting"] = names
            with self.assertRaises(r.RunnerError, msg=names):
                r.unit_only_testing_arguments(plan, 0)


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                   env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@example.invalid", "HOME": str(repo), "PATH": os.environ.get("PATH", "")})


class Gate(unittest.TestCase):
    """R-19 before every xcodebuild on this Mac, and the approval's wiring (Claude B-8), in a temporary git
    repository with a temporary ledger."""

    def setUp(self):
        plan = mac_plan()
        self.repo = pathlib.Path(tempfile.mkdtemp(prefix="ntk-gate."))
        self.addCleanup(shutil.rmtree, self.repo, True)
        for relative in r.RUNNER_FILES:
            path = self.repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("runner file " + relative)
        (self.repo / "mac").mkdir()
        (self.repo / "mac" / "a.txt").write_text("a")
        git(self.repo, "init", "-q")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "x")
        self.head = subprocess.run(["git", "-C", str(self.repo), "rev-parse", "HEAD"], capture_output=True,
                                   text=True).stdout.strip()
        plan["head"] = self.head
        plan["macTree"] = r.tree_hash(self.repo, ["mac"])
        plan["runnerFiles"] = r.runner_file_hashes(self.repo)
        self.plan = plan
        self.approval = r.make_approval(plan)
        self.ledger = self.repo.parent / (self.repo.name + ".ledger")
        r.consume_approval(self.ledger, self.approval["approvalId"])

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)
        for path in (self.ledger, self.ledger.with_name(self.ledger.name + ".lock")):
            if path.exists():
                path.unlink()

    def problems(self, plan=None, approval=None, ledger=None):
        return r.gate_problems(plan or self.plan, approval or self.approval, self.repo, self.head, ledger or self.ledger)

    def test_the_approved_plan_passes(self):
        self.assertEqual(self.problems(), [])

    def test_each_change_stops(self):
        changed = json.loads(json.dumps(self.plan))
        changed["invocations"][0]["onlyTesting"].append("x")
        self.assertTrue(self.problems(plan=changed))
        other = self.repo.parent / (self.repo.name + ".other-ledger")
        self.assertTrue(self.problems(ledger=other))
        (self.repo / "scripts" / "mac" / "mac_ui_runner.py").write_text("changed")
        self.assertTrue(self.problems())
        git(self.repo, "checkout", "--", "scripts/mac/mac_ui_runner.py")
        self.assertEqual(self.problems(), [])
        (self.repo / "mac" / "a.txt").write_text("changed")
        self.assertTrue(self.problems())

    def test_the_approve_command_consumes_only_a_matching_approval(self):
        plan_path = self.repo.parent / (self.repo.name + ".plan.json")
        good = self.repo.parent / (self.repo.name + ".good.json")
        bad = self.repo.parent / (self.repo.name + ".bad.json")
        ledger = self.repo.parent / (self.repo.name + ".approve-ledger")
        for path in (plan_path, good, bad, ledger, ledger.with_name(ledger.name + ".lock")):
            self.addCleanup(lambda p=path: p.exists() and p.unlink())
        plan_path.write_text(json.dumps(self.plan))
        approval = r.make_approval(self.plan)
        good.write_text(json.dumps(approval))
        bad.write_text(json.dumps(dict(approval, allow=["panels"])))
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            base = ["approve", "--plan", str(plan_path), "--repo", str(self.repo), "--ledger-for-self-test", str(ledger)]
            self.assertNotEqual(r.main(base + ["--approved", str(bad)]), 0)
            self.assertFalse(ledger.exists())  # refused: nothing consumed
            self.assertEqual(r.main(base + ["--approved", str(good)]), 0)
            self.assertEqual(r.ledger_ids(ledger.read_text()), [approval["approvalId"]])
            self.assertNotEqual(r.main(base + ["--approved", str(good)]), 0)  # once only
            self.assertEqual(r.ledger_ids(ledger.read_text()), [approval["approvalId"]])

    def test_a_plan_of_other_runner_files_or_another_tree(self):
        # git is clean here; only the hashes tell the plan was made from something else.
        other = json.loads(json.dumps(self.plan))
        other["runnerFiles"] = dict(other["runnerFiles"], **{"scripts/mac/test_mac.sh": "0" * 64})
        self.assertTrue(r.runner_problems(other, self.repo))
        other = json.loads(json.dumps(self.plan))
        other["macTree"] = "0" * 64
        self.assertTrue(r.tree_problems(other, self.repo, self.head))
        self.assertEqual(r.tree_problems(self.plan, self.repo, self.head), [])


    def test_a_baseline_is_saved_only_from_the_planned_tree(self):
        self.assertFalse(r.snapshot_changed(self.repo, self.plan))
        (self.repo / "mac" / "a.txt").write_text("changed and committed")
        git(self.repo, "commit", "-q", "-am", "y")  # clean again, but not the tree the VM built (Codex v3 A-4)
        self.assertTrue(r.snapshot_changed(self.repo, self.plan))


    def test_the_baseline_names_the_runner_the_run_used(self):
        self.assertFalse(r.runner_changed(self.repo, self.plan))
        self.assertTrue(r.runner_changed(self.repo, dict(self.plan, runnerFiles={})))
        (self.repo / "scripts" / "mac" / "test_mac.sh").write_text("edited while the VM ran")  # review v4: Codex A-3
        self.assertTrue(r.runner_changed(self.repo, self.plan))

    def test_the_vms_copy_of_the_runner_is_the_snapshot(self):
        snapshot = self.repo.parent / (self.repo.name + ".snapshot")
        snapshot.mkdir()
        self.addCleanup(shutil.rmtree, snapshot, True)
        for relative in r.RUNNER_FILES:
            shutil.copyfile(self.repo / relative, snapshot / os.path.basename(relative))
        hashes = r.runner_snapshot_hashes(snapshot)
        self.assertEqual(hashes, self.plan["runnerFiles"])
        vm = {k: v for k, v in hashes.items() if k != "scripts/mac/mac_unit_audit.json"}
        self.assertTrue(r.runner_copy_matches(vm, hashes))
        self.assertFalse(r.runner_copy_matches(dict(vm, **{"scripts/mac/test_mac.sh": "0" * 64}), hashes))
        self.assertFalse(r.runner_copy_matches({"scripts/mac/test_mac.sh": vm["scripts/mac/test_mac.sh"]}, hashes))
        self.assertFalse(r.runner_copy_matches({}, {}))


class NotificationCenterPress(unittest.TestCase):
    """Every click into Notification Center reads the groups it shows at the check, right before the click
    and right after it (2026-11-28: a banner of another app came 0.2 s before the click and took it)."""

    def setUp(self):
        self.text = (TESTS_DIR / "Support" / "NotificationCenterUI.swift").read_text()

    def test_every_click_goes_through_the_guarded_press(self):
        self.assertEqual(self.text.count(".click()"), 1)
        helper = self.text[self.text.index("private func pressInCenter("):self.text.index("private func checkBeforePress(")]
        self.assertIn("element.click()", helper)
        self.assertEqual(self.text.count("try pressInCenter("), 5)

    def test_the_press_compares_the_layout_before_and_after(self):
        helper = self.text[self.text.index("private func pressInCenter("):self.text.index("private func checkBeforePress(")]
        order = [helper.index(x) for x in ("let atCheck = try NotificationCenterRead.groups()",
                                           "try checkBeforePress(element",
                                           "let beforePress = try NotificationCenterRead.groups()",
                                           "guard CenterLayoutRule.beforeClick(atCheck: atCheck, beforeClick: beforePress) == .clear else {",
                                           "element.click()",
                                           "let context = CenterPressContext(press: press, osMajor: SampleUITestCase.osMajorVersion)",
                                           "let clicked = ProcessInfo.processInfo.systemUptime",
                                           "var reads = [try NotificationCenterRead.read(expecting: banner, at: since)]",
                                           "while !CenterLayoutRule.readsAreDone(beforeClick: beforePress, reads: reads, ",
                                           "reads.append(try NotificationCenterRead.read(expecting: banner, at: since))",
                                           "let verdict = CenterLayoutRule.afterClickSettling(beforeClick: beforePress, reads: reads, "
                                           "deadline: CenterLayoutRule.settleTimeout,",
                                           "switch verdict {")]
        self.assertEqual(order, sorted(order))
        # The time of a read is taken once its snapshot is walked, never before it (closing review v1 B-1).
        read = self.text[self.text.index("static func read(expecting banner: BannerAnchor?, at time: () -> TimeInterval)"):]
        read = read[:read.index("static func openMenuFrames(")]
        self.assertLess(read.index("root = try center.snapshot()"), read.index("visit(root, parent: nil)"))
        self.assertLess(read.index("visit(root, parent: nil)"), read.index("at: time()"))
        self.assertEqual(read.count("time()"), 1)
        # Each press names its kind; only the answer to the permission prompt is `.promptAnswer` (vm26 review v1 A-2).
        for call, press in (("try pressInCenter(element, root: root, press: .body,", 1),
                            ("try pressInCenter(options, root: root, press: .options,", 1),
                            ("try pressInCenter(item, root: root, press: .menuItem,", 1),
                            ("try pressInCenter(options, root: prompt, press: .promptOptions,", 1),
                            ("try pressInCenter(item, root: prompt, press: .promptAnswer,", 1)):
            self.assertEqual(self.text.count(call), press, call)
        self.assertEqual(self.text.count("press: .promptAnswer"), 1)
        after = helper[helper.index("switch verdict {"):]
        # The sample's own banner is confirmed in each read's own snapshot (settle review v1 B-1).
        read = self.text[self.text.index("static func read(expecting banner: BannerAnchor?"):self.text.index("/// Frames of the menus")]
        self.assertIn("if let banner, !node.identifier.isEmpty, banner.matches(node.label) {", read)
        self.assertIn("expectedBanner: bannerGroups.count == 1 ? bannerGroups[0] : nil)", read)
        self.assertEqual(self.text.count("expecting: banner)"), 1)   # only answerPermissionPrompt passes it on (NP3)
        self.assertEqual(after.count("        case .clear:\n            break\n"), 1)   # only .clear goes on
        self.assertEqual(after.count("throw SampleUITestError"), 2)
        groups = self.text[self.text.index("static func groups()"):self.text.index("/// Frames of the menus")]
        self.assertIn("out.append(CenterGroup(identifier: node.identifier, frame: node.frame, parent: parent))", groups)
        self.assertIn("visit(child, parent: below)", groups)            # the snapshot's parents (CenterLayoutRule review v1)
        # Identifiers and frames are kept, never labels; the one label read is compared with the expected banner's whole
        # label and not kept (settle review v1 B-1).
        self.assertEqual(groups.count(".label"), 1)
        self.assertIn("banner.matches(node.label)", groups)
        # Groups without an identifier are compared too (Codex v7 B-1): the only test of the identifier is the one
        # that passes it down as the parent.
        self.assertIn("            if node.elementType == .group, node.frame.width > 0, node.frame.height > 0 {\n"
                      "                out.append(", groups)
        self.assertEqual(groups.count("identifier.isEmpty"), 2)   # the parent, and a banner needs an identifier
        self.assertIn("            if node.elementType == .group, !node.identifier.isEmpty {\n                below = node.identifier",
                      groups)

    def test_the_comparison_is_the_pure_rule_with_its_cases(self):
        # The cases live in SupportRuleTests and run in the VM (runner review v7: Codex B-1).
        rules = (TESTS_DIR / "SupportRuleTests.swift").read_text()
        for name in ("testCenterLayoutBeforeTheClickTakesOnlyTheSameGroups",
                     "testCenterLayoutAfterTheClickTellsWhatItCanAndRefusesTheRest",
                     "testCenterLayoutDoesNotSeeWhatItsReadsCannotShow"):
            self.assertIn(f"func {name}()", rules)
            self.assertEqual(r.parse_declarations((TESTS_DIR / r.DECLARATIONS_FILE).read_text())[f"SupportRuleTests/{name}"], [])
        for verdict in (".clear", ".changed", ".arrived", ".cannotTell"):
            self.assertIn(verdict, rules)
        # The counterexamples of the CenterLayoutRule review v1 and the 15.8.3 reads are checked from the test.
        after = rules[rules.index("func testCenterLayoutAfterTheClickTellsWhatItCanAndRefusesTheRest()"):]
        after = after[:after.index("\n    }\n")]
        self.assertIn("checkWhatARightPressDoesOn15()", after)
        self.assertIn("checkNoExceptionFromFramesAlone()", after)
        self.assertIn("checkTheSettledReads()", after)


class Commands(unittest.TestCase):
    def test_the_approval_file_is_read_without_showing_its_place(self):
        with tempfile.TemporaryDirectory(prefix="Example Person (private) ") as folder:
            good = pathlib.Path(folder, "approval list.json")
            good.write_text(json.dumps({"stale": [{"mark": "abc"}]}))
            broken = pathlib.Path(folder, "broken.json")
            broken.write_text("{not json")
            out = pathlib.Path(folder, "stale.json")
            for path in (pathlib.Path(folder, "missing.json"), broken, pathlib.Path(folder)):
                err, std = io.StringIO(), io.StringIO()
                with redirect_stderr(err), redirect_stdout(std):
                    self.assertEqual(r.main(["approval-stale", "--approved", str(path), "--out", str(out)]), 1)
                shown = err.getvalue() + std.getvalue()
                self.assertIn("could not be read as an approval list", shown)  # review v4: Codex A-1
                for fragment in ("Example", "Person", "private", "missing", "broken", "Traceback", "/"):
                    self.assertNotIn(fragment, shown)
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                self.assertEqual(r.main(["approval-stale", "--approved", str(good), "--out", str(out)]), 0)
            self.assertEqual(json.loads(out.read_text()), [{"mark": "abc"}])

    def test_an_unexpected_error_shows_no_path(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = r.main(["fixture-compare", "--before", "/nonexistent/before.json", "--after", "/nonexistent/after.json"])
        self.assertEqual(code, 2)
        self.assertNotIn("/nonexistent", err.getvalue())
        self.assertIn("NTK-RUNNER:internal", err.getvalue())

    def test_stale_needs_exactly_one_mode(self):
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertNotEqual(r.main(["stale", "--scan-root", "/nonexistent"]), 0)

    def test_the_guards_are_in_place(self):
        with self.assertRaises(OsOperationReached):
            os.kill(os.getpid(), 0)
        with self.assertRaises(OsOperationReached):
            subprocess.run(["/bin/ps", "-ax"], capture_output=True)
        with self.assertRaises(OsOperationReached):
            r.OsPort().processes()


def _real(args, timeout=90, env=None):
    """A real subprocess, for RealProcessesInTheVM only (it never runs on this Mac)."""
    process = _REAL_POPEN(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    out, err = process.communicate(timeout=timeout)
    return process.returncode, out, err


def _in_the_vm():
    """The same two facts the VM half reads: this is a VM, a VirtualMac (this Mac answers 0 and its model)."""
    try:
        return _real(["/usr/sbin/sysctl", "-n", "kern.hv_vmm_present"])[1].strip() == "1" and \
            _real(["/usr/sbin/sysctl", "-n", "hw.model"])[1].strip().startswith("VirtualMac")
    except OSError:
        return False


@unittest.skipUnless(_in_the_vm(), "real processes and signals run only in the VM (review v4: Codex B-3)")
class RealProcessesInTheVM(unittest.TestCase):
    """The supervisor perl with real processes: only the test's own children (sleep and sh)
    are started and signalled, and only inside the VM (the harness runs these there; this Mac skips them)."""

    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp(prefix="ntk-real."))
        self.addCleanup(shutil.rmtree, self.dir, True)
        text = SCRIPT.read_text()
        self.perl = text[text.index("CAPPED_PERL='") + len("CAPPED_PERL='"):text.index("'", text.index("CAPPED_PERL='") + len("CAPPED_PERL='"))]
        self.env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(self.dir), "P": self.perl,
                    "D": str(self.dir), "RUNNER": str(ROOT / "scripts" / "mac" / "mac_ui_runner.py"), "PY": sys.executable}

    def bash(self, script, timeout=90):
        return _real(["/bin/bash", "-c", script], timeout=timeout, env=self.env)

    def group(self, pgid):
        out = _real(["/bin/ps", "-axo", "pid=,pgid="])[1]
        return [int(a) for a, b in (line.split() for line in out.splitlines()) if int(b) == pgid]

    def wait_for(self, condition, seconds=40):
        deadline = time.time() + seconds
        while time.time() < deadline:
            if condition():
                return True
            time.sleep(0.2)
        return False

    def test_a_pid_file_that_cannot_be_made_starts_nothing(self):
        code, _, _ = self.bash('/usr/bin/perl -e "$P" 30 "$D/no/such/folder/pid" - /bin/sh -c \'touch "$D/started"; sleep 30\'')
        self.assertNotEqual(code, 0)
        time.sleep(1)
        self.assertFalse((self.dir / "started").exists())

    def test_term_stops_the_group_while_the_leader_is_its_own(self):
        code, out, err = self.bash('/usr/bin/perl -e "$P" 60 "$D/pid" - /bin/sh -c "sleep 60 & sleep 60" & w=$!\n'
                                   'for i in $(seq 1 50); do [ -s "$D/pid" ] && break; sleep 0.1; done; sleep 0.5\n'
                                   'kill -TERM "$w"; wait "$w"; echo "rc=$?"')
        self.assertIn("rc=143", out, err)
        self.assertEqual(self.group(int((self.dir / "pid").read_text())), [])

    def test_the_stop_file_stops_the_group(self):
        # How the shell asks on this Mac: it never signals a number (review v5: Codex A-3).
        code, out, err = self.bash('/usr/bin/perl -e "$P" 60 "$D/pid" "$D/stop" /bin/sh -c "sleep 60 & sleep 60" & w=$!\n'
                                   'for i in $(seq 1 50); do [ -s "$D/pid" ] && break; sleep 0.1; done; sleep 0.5\n'
                                   ': > "$D/stop"; wait "$w"; echo "rc=$?"')
        self.assertIn("rc=143", out, err)
        self.assertEqual(self.group(int((self.dir / "pid").read_text())), [])

    def test_a_shell_that_is_gone_leaves_nothing_running(self):
        # perl's parent is a bash that ends after a second, as a runner shell killed without its trap.
        code, out, err = self.bash('/bin/bash -c \'/usr/bin/perl -e "$P" 60 "$D/pid" - /bin/sh -c "sleep 60 & sleep 60" '
                                   '> /dev/null 2>&1 & sleep 1\'')
        pgid = int((self.dir / "pid").read_text())
        self.assertTrue(self.wait_for(lambda: self.group(pgid) == []), "the group of a supervisor whose shell ended")

    def test_nothing_is_sent_after_the_leader_was_reaped(self):
        code, out, err = self.bash('/usr/bin/perl -e "$P" 60 "$D/pid" - /bin/sh -c "/bin/sleep 60 > /dev/null 2>&1 & exit 0"; '
                                   'echo "rc=$?"')
        self.assertIn("rc=0", out, err)
        pgid = int((self.dir / "pid").read_text())
        left = self.group(pgid)
        self.assertEqual(len(left), 1)        # the leader ended and perl sent nothing to the rest of its group
        _real(["/bin/kill", "-TERM", str(left[0])])

    def test_the_time_limit(self):
        code, out, err = self.bash('/usr/bin/perl -e "$P" 1 "$D/pid" - /bin/sh -c "sleep 60"; echo "rc=$?"')
        self.assertIn("rc=142", out, err)
        self.assertEqual(self.group(int((self.dir / "pid").read_text())), [])


@unittest.skipUnless(_in_the_vm(), "the real process table is read only in the VM (review v6: Claude A-1, B-1)")
class RealCleanupInTheVM(unittest.TestCase):
    """The cleanup's judgement over the VM's real process table (libproc): what it removes is logged by a fake
    port (nothing is removed or signalled through it); only the test's own sh and sleep are started, and the
    one sleep left is ended by the test in the VM."""

    def setUp(self):
        self.scan = pathlib.Path(tempfile.mkdtemp(prefix="ntk-real-scan."))
        self.addCleanup(shutil.rmtree, self.scan, True)
        out = _real(["/usr/sbin/sysctl", "-n", "kern.boottime"])[1]
        self.boot = int(re.search(r"sec = (\d+)", out).group(1))
        self.root = r.make_run_folder(str(self.scan), "20261123T000000Z-abcdef", "a" * 32, self.boot, time.time())

    def port(self):
        test = self

        class Port:
            log = []

            def processes(self):
                return r._processes(_REAL_LIBPROC())

            def boottime(self):
                return test.boot

            def uid(self):
                return os.getuid()

            def remove(self, folder):
                self.log.append(("remove", folder))

            def remove_fixture(self, path):
                self.log.append(("fixture", path))

            def unregister(self, app):
                self.log.append(("unregister", app))
        return Port()

    def test_a_folder_with_only_its_marker_can_be_removed(self):
        port = self.port()
        self.assertIsNone(r.clean_run_folder(self.root, port, [], r._read_marker))  # Claude v6 A-1
        self.assertIn(("remove", self.root), port.log)
        table = r._processes(_REAL_LIBPROC())
        self.assertTrue(any(p["pid"] == os.getpid() and p["exe"] for p in table))
        self.assertFalse([p for p in table if p["uid"] == os.getuid() and p["exe"] is None and not p["zombie"]
                          and p["start"] and p["start"] >= r._read_marker(self.root)["created"]])

    def test_a_helper_left_by_its_leader_stops_the_next_call_and_keeps_the_folder(self):
        env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(self.scan), "ROOT": self.root,
               "RUNNER": str(ROOT / "scripts" / "mac" / "mac_ui_runner.py"), "PY": sys.executable}
        text = SCRIPT.read_text()
        env["P"] = text[text.index("CAPPED_PERL='") + len("CAPPED_PERL='"):text.index("'", text.index("CAPPED_PERL='") + len("CAPPED_PERL='"))]
        code, out, err = _real(["/bin/bash", "-c",
                                '/usr/bin/perl -e "$P" 60 "$ROOT/xcodebuild.pid" - /bin/sh -c "/bin/sleep 60 > /dev/null 2>&1 & exit 0"'],
                               env=env)
        pgid = int(pathlib.Path(self.root, r.PIDFILE_NAME).read_text())
        marker_path = pathlib.Path(self.root, r.MARKER_NAME)
        marker = r.record_writer(json.loads(marker_path.read_text()), {"pid": pgid, "pgid": pgid, "start": 0.0, "exe": "/bin/sh"},
                                 "xcodebuild")
        marker_path.write_text(json.dumps(marker))
        try:
            code, out, err = _real(["/bin/bash", "-c", '"$PY" "$RUNNER" settle --root "$ROOT" --seconds 2 || exit 1\n'
                                                        'touch "$ROOT/next"'], env=env)
            self.assertEqual(code, 1, err)
            self.assertIn("NTK-STALE:alive 1 process(es) (1 group)", err)
            self.assertFalse(pathlib.Path(self.root, "next").exists())       # the next call never starts
            port = self.port()
            self.assertEqual(r.clean_run_folder(self.root, port, [], r._read_marker),
                             "NTK-STALE:alive 1 process(es) (1 group)")
            self.assertEqual(port.log, [])                                  # the folder stays
        finally:
            for p in r._processes(_REAL_LIBPROC()):
                if p["pgid"] == pgid and p["pid"] != pgid:
                    _real(["/bin/kill", "-TERM", str(p["pid"])])
        time.sleep(0.5)
        code, out, err = _real(["/bin/bash", "-c", '"$PY" "$RUNNER" settle --root "$ROOT" --seconds 5'], env=env)
        self.assertEqual(code, 0, err)
        self.assertIn(pgid, json.loads(marker_path.read_text())["closed"])  # shown empty: closed (Claude v6 C-1)


class PreludeLauncher(unittest.TestCase):
    """The VM prelude's behaviour (review v2: Codex A-1, B-4), run on a truncated copy of it: the copy ends
    right after the prelude with `echo PRELUDE-PASSED`, and its fact readers (/usr/sbin/sysctl,
    /usr/sbin/ioreg) are replaced by fakes in a temporary folder. The real script's VM half is never run."""

    UUID = "11111111-2222-3333-4444-555555555555"

    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp(prefix="ntk-prelude."))
        self.addCleanup(shutil.rmtree, self.dir, True)
        text = SCRIPT.read_text()
        prelude = text[:text.index("# --- end of the VM prelude ---")]
        sysctl, ioreg = self.dir / "fake-sysctl", self.dir / "fake-ioreg"
        # Each fact is read once before the restart and once after it; `<fact>.after`, when present, is
        # what every read after the first returns (review v3: Codex B-4).
        fact = ('fact() { n=$(cat "%(d)s/$1.count" 2>/dev/null || echo 0); echo $((n + 1)) > "%(d)s/$1.count"; '
                'if [ "$n" -ge 1 ] && [ -f "%(d)s/$1.after" ]; then cat "%(d)s/$1.after"; else cat "%(d)s/$1"; fi; }\n'
                % {"d": self.dir})
        sysctl.write_text('#!/bin/sh\n' + fact + 'case "$2" in kern.hv_vmm_present) fact hv;; hw.model) fact model;; esac\n')
        ioreg.write_text('#!/bin/sh\n' + fact + 'printf \'  "IOPlatformUUID" = "%s"\\n\' "$(fact uuid)"\n')
        for fake in (sysctl, ioreg):
            fake.chmod(0o700)
        self.facts(hv="1", model="VirtualMac2,1", uuid=self.UUID)
        copy = prelude.replace("/usr/sbin/sysctl", str(sysctl)).replace("/usr/sbin/ioreg", str(ioreg))
        self.assertNotIn("/usr/sbin/sysctl", copy)
        self.copy = self.dir / "prelude.sh"
        self.copy.write_text(copy + 'echo "PRELUDE-PASSED $(compgen -e | sort | tr \'\\n\' \' \')"\nexit 0\n')

    def facts(self, hv=None, model=None, uuid=None):
        for name, value in (("hv", hv), ("model", model), ("uuid", uuid)):
            if value is not None:
                (self.dir / name).write_text(value + "\n")

    def run_copy(self, *args, env=None, bash=("/bin/bash",)):
        return subprocess.run([*bash, str(self.copy), *args], capture_output=True, text=True, timeout=30,
                              env=env if env is not None else {"PATH": "/usr/bin:/bin", "HOME": str(self.dir)})

    def test_the_restart_happens_whatever_the_caller_sets(self):
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.dir), "NTK_IN_VM_CLEAN": "1", "BASH_ENV": "/nonexistent",
               "BASH_FUNC_command%%": "() { echo 1; }", "EXTRA": "x"}
        finished = self.run_copy("--in-vm", "clean", "20261123T000000Z-abcdef", self.UUID, env=env)
        self.assertEqual(finished.returncode, 0, finished.stderr)
        passed = finished.stdout.strip()
        self.assertTrue(passed.startswith("PRELUDE-PASSED"))
        self.assertNotIn("NTK_IN_VM_CLEAN", passed)
        self.assertNotIn("EXTRA", passed)

    def test_the_started_side_refuses_any_other_environment(self):
        args = ("--in-vm-clean", "clean", "20261123T000000Z-abcdef", self.UUID)
        self.assertEqual(self.run_copy(*args).returncode, 96)  # not privileged
        clean = {"HOME": str(self.dir), "USER": "u", "LOGNAME": "u", "LC_ALL": "C", "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"}
        privileged = ("/bin/bash", "--noprofile", "--norc", "-p")
        self.assertEqual(self.run_copy(*args, env=clean, bash=privileged).returncode, 0)
        self.assertEqual(self.run_copy(*args, env=dict(clean, EXTRA="x"), bash=privileged).returncode, 96)
        self.assertEqual(self.run_copy(*args, env=dict(clean, PATH="/tmp:/usr/bin:/bin:/usr/sbin:/sbin"),
                                       bash=privileged).returncode, 96)

    def test_each_fact_stops_it_before_and_after_the_restart(self):
        args = ("--in-vm", "clean", "20261123T000000Z-abcdef", self.UUID)
        for change in ({"hv": "0"}, {"model": "Mac15,6"}, {"uuid": "00000000-0000-0000-0000-000000000000"}):
            self.facts(**change)
            finished = self.run_copy(*args)
            self.assertEqual(finished.returncode, 96, change)
            self.assertNotIn("PRELUDE-PASSED", finished.stdout)
            self.facts(hv="1", model="VirtualMac2,1", uuid=self.UUID)
        self.assertEqual(self.run_copy("--in-vm", "clean", "20261123T000000Z-abcdef").returncode, 96)  # no UUID

    def test_each_fact_changed_only_after_the_restart_stops_it(self):
        args = ("--in-vm", "clean", "20261123T000000Z-abcdef", self.UUID)
        self.assertEqual(self.run_copy(*args).returncode, 0)
        for name, after in (("hv", "0"), ("model", "Mac15,6"), ("uuid", "00000000-0000-0000-0000-000000000000")):
            for f in self.dir.glob("*.count"):
                f.unlink()
            (self.dir / (name + ".after")).write_text(after + "\n")
            finished = self.run_copy(*args)
            self.assertEqual(finished.returncode, 96, name)
            self.assertNotIn("PRELUDE-PASSED", finished.stdout)
            self.assertIn("2", (self.dir / (name + ".count")).read_text(), name)  # read again after the restart
            (self.dir / (name + ".after")).unlink()

    def test_a_copy_with_anything_destructive_is_never_run(self):
        for line in ("rm -rf \"$HOME/x\"", "pkill -x Finder", "killall Dock", "kill 1", "defaults write a b c",
                     "lsregister -u x"):
            bad = self.dir / "bad.sh"
            bad.write_text(self.copy.read_text().replace("echo \"PRELUDE-PASSED", line + "\necho \"PRELUDE-PASSED", 1))
            with self.assertRaises(OsOperationReached, msg=line):
                subprocess.run(["/bin/bash", str(bad), "--in-vm", "clean", "x", self.UUID], capture_output=True)

    def test_the_guard_refuses_the_real_script_with_in_vm(self):
        with self.assertRaises(OsOperationReached):
            subprocess.run(["/bin/bash", str(SCRIPT), "--in-vm", "clean", "x", "y"], capture_output=True)
        with self.assertRaises(OsOperationReached):
            subprocess.run(["/bin/bash", str(SCRIPT), "--in-vm-clean", "clean", "x", "y"], capture_output=True)


class ShellOrder(unittest.TestCase):
    """The order of the script (design 7 "中断", review v1): read, never run."""

    def setUp(self):
        self.text = SCRIPT.read_text()

    def test_the_vm_half_starts_clean_and_checks_three_facts_first(self):
        lines = [l.strip() for l in self.text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
        self.assertEqual(lines[0], "set -euo pipefail")
        self.assertEqual(lines[1], 'if [[ "${1:-}" == "--in-vm" || "${1:-}" == "--in-vm-clean" ]]; then')
        self.assertTrue(lines[2].startswith('[[ "$(/usr/sbin/sysctl -n kern.hv_vmm_present 2>/dev/null)" == "1" ]] || {'))
        self.assertTrue(lines[3].startswith('case "$(/usr/sbin/sysctl -n hw.model 2>/dev/null)" in VirtualMac*) ;; *)'))
        self.assertIn('/usr/sbin/ioreg -rd1 -c IOPlatformExpertDevice', lines[4])
        self.assertIn('== "$4" ]]', lines[4])
        self.assertTrue(lines[5].endswith("exit 96; }"))
        self.assertEqual(lines[6], 'if [[ "$1" == "--in-vm" ]]; then')
        self.assertTrue(lines[7].startswith("exec /usr/bin/env -i HOME="))
        self.assertIn('/bin/bash --noprofile --norc -p "${BASH_SOURCE[0]}" --in-vm-clean "${@:2}"', lines[8])
        self.assertNotIn("NTK_IN_VM_CLEAN", self.text)  # nothing the caller can set skips the restart (Codex v2 A-1)
        prelude = self.text[:self.text.index("# --- end of the VM prelude ---")]
        self.assertIn('[[ -o privileged && -z "$(declare -F)" && "${PATH}" == "/usr/bin:/bin:/usr/sbin:/sbin"', prelude)
        self.assertIn("HOME|USER|LOGNAME|LC_ALL|PATH|PWD|SHLVL|OLDPWD|_) ;;", prelude)
        body = [l.strip() for l in function_body(self.text, "in_vm_main").splitlines()]
        self.assertTrue(body[0].startswith('[[ "$(/usr/sbin/sysctl -n kern.hv_vmm_present 2>/dev/null)" == "1" ]] || {'))
        self.assertTrue(body[1].startswith('case "$(/usr/sbin/sysctl -n hw.model 2>/dev/null)" in VirtualMac*) ;; *)'))
        self.assertIn("/usr/sbin/ioreg -rd1 -c IOPlatformExpertDevice", body[2])
        self.assertEqual(body[3], '|| { echo "Error: --in-vm runs only in the qualified VM" >&2; exit 96; }')
        self.assertIn('\nif [[ "${1:-}" == "--in-vm-clean" ]]; then shift; in_vm_main "$@"; exit 0; fi\n', self.text)

    def test_the_script_ends_on_lines_that_end_it(self):
        # bash reads a line whole before it runs it: after a long run nothing more is read from the file,
        # however it changed meanwhile (review v5: Claude B-1).
        code = [l for l in self.text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
        self.assertEqual(code[-1], 'main "$@"; exit $?')
        self.assertEqual(code[-2], 'if [[ "${1:-}" == "--in-vm-clean" ]]; then shift; in_vm_main "$@"; exit 0; fi')
        self.assertEqual(code[-3], "}")
        # Every other line at the top is a function, an assignment of a constant, `set` or the prelude.
        top = self.text[:self.text.index("\nmain() {")]
        outside = re.sub(r"^[a-z_]+\(\) \{.*?^\}\n", "", top, flags=re.S | re.M)
        outside = re.sub(r"^CAPPED_PERL='.*?'$", "", outside, flags=re.S | re.M)
        outside = outside[outside.index("# --- end of the VM prelude ---"):]
        for line in outside.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped.startswith(("unset ", "for __name", "case ", "done",
                                                                                 "-p ", "TIME_FLAGS=", "-maximum")):
                continue
            self.assertRegex(stripped, r"^[A-Z_]+=(\"[^\"`]*\"|'[^']*'|\(.*)(; [A-Z_]+=\"[^\"`]*\")*$", stripped)

    def test_nothing_destructive_runs_before_the_vm_dispatch(self):
        top = self.text[:self.text.index('\nif [[ "${1:-}" == "--in-vm-clean" ]]; then shift;')]
        top = top[:top.index("\nmain() {")]
        outside = re.sub(r"^[a-z_]+\(\) \{.*?^\}\n", "", top, flags=re.S | re.M)
        outside = re.sub(r"^CAPPED_PERL='.*?'$", "", outside, flags=re.S | re.M)
        for line in outside.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or re.match(r"^[A-Z_]+=\"[^\"$`]*\"$", stripped):
                continue
            self.assertIsNone(re.search(r"\b(rm|pkill|killall|kill|defaults|lsregister|ssh|tart|xcodebuild|mkdir|tee)\b",
                                        stripped), stripped)

    def test_one_trap_covers_every_exit_before_anything_is_made(self):
        main = function_body(self.text, "main")
        self.assertLess(main.index("trap on_exit EXIT"), main.index('RUN_ID="$(date'))
        self.assertIn("trap 'exit 129' HUP", main)
        self.assertLess(main.index('PRIVATE="$(umask 077; mktemp -d'), main.index("trap on_exit EXIT"))
        self.assertLess(main.index("trap on_exit EXIT"), main.index('runner private --dir "${PRIVATE}" --own "$$"'))
        self.assertLess(main.index('runner private --dir "${PRIVATE}" --own "$$"'),
                        main.index('runner private --scan-root "${SCAN_ROOT}" --dir "${PRIVATE}"'))
        body = function_body(self.text, "on_exit")
        self.assertLess(body.index("mac_cleanup"), body.index('rm -rf "${PRIVATE}"'))
        run_mac = function_body(self.text, "run_mac")
        self.assertLess(run_mac.index("runner approve"), run_mac.index("runner make-run-folder"))
        self.assertNotIn("mktemp", run_mac)
        self.assertLess(run_mac.index("runner make-run-folder"), run_mac.index("mac_xcodebuild "))
        at = run_mac.index("--current-root \"${MAC_TMP}\" --clean")
        stop = run_mac[at:at + 200]
        self.assertIn('--approved "${MAC_TMP}/approval.approved.json" --repo "${ROOT_DIR}"', stop)

    def test_perl_signals_the_group_only_while_its_leader_is_its_own(self):
        perl = self.text[self.text.index("CAPPED_PERL='"):self.text.index("capped_group() {")]
        gone = perl[perl.index("my $gone = sub {"):perl.index("};", perl.index("my $gone = sub {"))]
        self.assertIn("return 1 if $reaped;", gone)
        self.assertIn("my $r = waitpid($pid, POSIX::WNOHANG());", gone)
        self.assertIn("if ($r == $pid) { $status = $?; $reaped = 1; return 1; }", gone)
        self.assertIn("if ($r == -1) { $reaped = 1; return 1; }", gone)
        stop = perl[perl.index("my $stop = sub {"):perl.index("};", perl.index("my $stop = sub {"))]
        self.assertLess(stop.index("return if $gone->();"), stop.index('kill "TERM", -$pid;'))
        self.assertIn("for (1..60) { return if $gone->();", stop)
        kill = stop.index('kill "KILL", -$pid;')
        self.assertEqual(stop[kill - len("return if $gone->();\n    "):kill], "return if $gone->();\n    ")
        self.assertIn("return unless $pid > 0;", stop)
        self.assertEqual(perl.count("kill "), 2)  # only these two, both to its own unreaped child's group
        self.assertNotIn("alarm", perl)

    def test_perl_stops_on_time_on_the_stop_file_and_when_its_shell_is_gone(self):
        perl = self.text[self.text.index("CAPPED_PERL='"):self.text.index("capped_group() {")]
        loop = perl[perl.index("until ($gone->()) {"):]
        self.assertIn("if (time >= $deadline) { $stop->(); exit 142; }", loop)
        self.assertIn('if ($stopfile ne "-" && -e $stopfile) { $stop->(); exit 143; }', loop)  # Codex v5 A-3
        self.assertIn("if (getppid() != $parent) { $stop->(); exit 129; }", loop)

    def test_perl_starts_nothing_it_cannot_record(self):
        perl = self.text[self.text.index("CAPPED_PERL='"):self.text.index("capped_group() {")]
        fork = perl.index("my $child = fork;")
        self.assertLess(perl.index('open($f, ">", $pidfile) or die'), fork)   # review v4: Codex A-2
        self.assertLess(perl.index("for my $name (keys %number) { $SIG{$name}"), fork)
        self.assertLess(perl.index("POSIX::sigprocmask(POSIX::SIG_BLOCK(), $blocked, $before);"), fork)  # Claude v5 C-1
        unblock = perl.index("POSIX::sigprocmask(POSIX::SIG_SETMASK(), $before);\n  if ($f)")
        self.assertLess(perl.index("$pid = $child; setpgrp($pid, $pid);"), unblock)
        self.assertIn('if ($f) { unless ((print {$f} "$pid\\n") && close($f)) { $stop->(); exit 125; } }', perl)

    def test_the_vm_keeps_a_failed_result_bundle_until_it_is_written_down(self):
        ui = function_body(self.text, "vm_ui")
        keep = ui.index('if [[ "${failed}" == 1 && -d "${RES}/ui-${index}.xcresult" ]]; then')
        self.assertLess(ui.index('grep -q \'"result": "failed"\' "${RES}/ui-${index}.records" && failed=1'), keep)
        self.assertIn('cp -R "${RES}/ui-${index}.xcresult" "${FAILED_KEEP}/"', ui[keep:])
        self.assertIn('FAILED_KEEP="${HOME}/ntk/failed/${run_id}"', self.text)
        self.assertNotIn("ntk/failed", function_body(self.text, "vm_clean"))  # a run never removes them
        finish = function_body(self.text, "vm_finish")
        told = finish.index('if [[ -d "${FAILED_KEEP}" ]]; then')
        self.assertIn('echo "NTK-VM kept $(ls -d "${FAILED_KEEP}"/*.xcresult 2>/dev/null | wc -l | tr -d \' \') failed result bundle(s)',
                      finish[told:])                                          # the count is told (Codex v1 C-2)
        removals = sorted(l.strip() for l in finish.splitlines() if re.search(r"\brm\b", l))
        # never the kept ones; the gate's marker of the run goes too (TB-6)
        self.assertEqual(removals, ['rm -f "${VM_GATE_MARKER}"', 'rm -rf "${FX}"', 'rm -rf "${RUN_DIR}"'])
        self.assertFalse(re.search(r"FAILED_KEEP=", finish))
        self.assertNotIn("${HOME}/ntk/failed", self.text.replace('FAILED_KEEP="${HOME}/ntk/failed/${run_id}"', ""))

    def test_the_vm_is_the_same_by_its_uuid_and_its_boot_within_seconds(self):
        # The guest's clock moves kern.boottime across a second's edge (2026-11-28); a restart is minutes away.
        check = function_body(self.text, "vm_identity_check")
        self.assertIn('VM_BOOT_SLACK="5"', self.text)
        self.assertIn("$(vm_identity_check) || { echo 'Error: the VM is not the one that was qualified' >&2; exit 96; }",
                      function_body(self.text, "vm_ssh"))
        self.assertIn("s=\\$(/usr/sbin/sysctl -n kern.bootsessionuuid); \\", function_body(self.text, "vm_ssh"))
        def same(u, b, s="S-1"):
            script = ('VM_UUID=U-1; VM_BOOT=1000; VM_SESSION=S-1; VM_BOOT_SLACK=5\nvm_identity_check() {\n' + check +
                      '\n}\n' f'u={u}; b={b}; s={s}; eval "$(vm_identity_check)" && echo same || echo other')
            done = subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True,
                                  env={"PATH": str(ROOT), "HOME": str(ROOT)})
            return done.stdout.strip()
        for b in (1000, 1001, 999, 1005, 995):
            self.assertEqual(same("U-1", b), "same", b)
        for b in (1006, 994, 1060, 940, "''", "x1000", "-1000"):
            self.assertEqual(same("U-1", b), "other", b)
        self.assertEqual(same("U-2", 1000), "other")      # the UUID stays exact
        self.assertEqual(same("''", 1000), "other")
        # Another boot is another session, whatever its seconds (runner review v7: Codex B-2).
        self.assertEqual(same("U-1", 1000, "S-2"), "other")
        self.assertEqual(same("U-1", 1000, "''"), "other")

    def test_the_vm_writes_down_what_each_xcodebuild_left(self):
        capped = function_body(self.text, "capped_group")
        self.assertLess(capped.index('/usr/bin/perl -e "${CAPPED_PERL}"'),
                        capped.index('vrunner settle-report --pgid "$(cat "${pidfile}")" --log "${RUN_DIR}/settle.log"'))
        self.assertIn('[[ "${pidfile}" != - ]] || pidfile="${RUN_DIR}/capped.pid"', capped)  # review v6: Claude B-1
        self.assertIn('return "${code}"', capped)
        self.assertIn('  if [[ -s "${pidfile}" ]]; then\n    vrunner settle-report', capped)
        self.assertIn('vrunner settle-summary --log "${RUN_DIR}/settle.log"', function_body(self.text, "vm_finish"))

    def test_the_shell_never_signals_a_number_on_this_mac(self):
        stop = function_body(self.text, "stop_waiter")
        self.assertIn(': > "${MAC_STOPFILE}"\n  wait "${MAC_WAITER}"', stop)   # review v5: Codex A-3
        host = self.text[self.text.index("mac_gate() {"):]
        host = host[:host.index("\nmain() {")]
        for line in host.splitlines():
            if not line.strip().startswith("#"):
                self.assertIsNone(re.search(r"\b(kill|pkill|killall)\b", line), line)
        gate = function_body(self.text, "mac_xcodebuild")
        self.assertIn('"${MAC_PIDFILE}" "${MAC_STOPFILE}" /usr/bin/env -i', gate)
        self.assertLess(gate.index('\n  runner marker --root "${MAC_TMP}" --launching || fail'),
                        gate.index('/usr/bin/perl -e "${CAPPED_PERL}"'))  # review v4: Codex A-2
        wait = gate.index('wait "${MAC_WAITER}" || code=$?')
        self.assertLess(wait, gate.index('runner settle --root "${MAC_TMP}" || exit 1'))  # Codex v5 A-2
        self.assertLess(gate.index("runner settle"), gate.index('rm -f "${MAC_PIDFILE}"\n  return'))
        self.assertLess(function_body(self.text, "mac_cleanup").index("stop_waiter"),
                        function_body(self.text, "mac_cleanup").index("runner stop-current"))
        self.assertNotIn("own-child", self.text)
        self.assertNotIn("MAC_KEEP", self.text)

    def test_the_approval_file_is_read_only_by_the_runner(self):
        self.assertNotIn('open(sys.argv[1])).get("stale")', self.text)          # review v4: Codex A-1
        self.assertIn('runner approval-stale --approved "${APPROVED}" --out "${stale}"', self.text)
        for line in self.text.splitlines():
            if "${APPROVED}" in line and "python3" in line:
                self.fail(line)
        self.assertIn('[[ -f "${APPROVED}" && -r "${APPROVED}" ]] || fail "the approval file does not exist or cannot be read"',
                      self.text)

    def test_the_vm_runs_the_runner_snapshot_the_plan_names(self):
        push = function_body(self.text, "vm_push")
        self.assertLess(push.index('runner runner-hashes --dir "${PRIVATE}/runner-snapshot"'),
                        push.index('(cd "${PRIVATE}/runner-snapshot" && COPYFILE_DISABLE=1 tar'))  # Codex v4 A-3
        self.assertNotIn('cd "${ROOT_DIR}/scripts"', push)
        body = function_body(self.text, "vm_enumeration")
        self.assertLess(body.index('\n  runner runner-hashes-match --vm "$(vm_op runner-hashes "${RUN_ID}")"'),
                        body.index("vm_op clean"))
        self.assertIn('--snapshot "${PRIVATE}/runner-files.json" \\\n    || fail "the VM\'s copy of the runner', body)
        vm_op = self.text[self.text.index("    runner-hashes) "):]
        vm_op = vm_op[:vm_op.index(";;")]
        self.assertEqual(vm_op.count('/usr/bin/shasum -a 256 "${RUN_DIR}/runner/'), 2)  # Claude v5 C-2
        self.assertNotIn("vrunner", vm_op)
        self.assertNotIn("python3", vm_op)
        self.assertNotIn("mac_ui_runner.py runner-hashes", vm_op)
        # preflight, this Mac's preflight and the upgrade test's upgrade-plan (2026-12-05)
        self.assertEqual(self.text.count('--runner-files "${PRIVATE}/runner-files.json"'), 3)
        self.assertIn('--runner-files "${PRIVATE}/runner-files.json"', function_body(self.text, "run_vm_upgrade"))

    def test_the_cleanup_stops_writers_before_anything_goes(self):
        self.assertIn('runner stop-current --root "${MAC_TMP}"', function_body(self.text, "mac_cleanup"))
        self.assertNotIn("pkill", function_body(self.text, "mac_cleanup"))

    def test_every_xcodebuild_of_this_mac_passes_the_gate_and_the_call_check(self):
        body = function_body(self.text, "run_mac")
        direct = [line for line in body.splitlines() if re.search(r"(^|\s)xcodebuild\s", line)
                  and "mac_xcodebuild" not in line and "-version" not in line and not line.strip().startswith("#")]
        self.assertEqual(direct, [])
        gate = function_body(self.text, "mac_xcodebuild")
        start = gate.index('/usr/bin/perl -e "${CAPPED_PERL}"')
        self.assertLess(gate.index("mac_gate"), gate.index("runner check-call"))
        self.assertLess(gate.index("runner check-call"), start)
        self.assertIn("|| exit 97", gate[gate.index("runner check-call"):start])
        self.assertIn('/usr/bin/env -i "${environment[@]}"', gate)   # Claude v2 C-2
        self.assertIn('< /dev/null > "${log}" 2>&1 &\n  MAC_WAITER=$!', gate)  # $! is perl (Claude v2 B-1)
        self.assertIn('TMPDIR="${MAC_TMP}/tmp/"', gate)  # Claude v3 B-1
        self.assertNotIn("capped_group", gate)
        self.assertIn('runner marker --root "${MAC_TMP}" --pid', gate)
        self.assertIn('--expect-under "$(cd -P "${MAC_XCODE_DIR}" && pwd -P)"', gate)
        self.assertNotIn("kill", gate)
        self.assertIn('    stop_waiter\n    fail "the xcodebuild could not be recorded', gate)
        cleanup = function_body(self.text, "mac_cleanup")
        self.assertLess(cleanup.index("stop_waiter"), cleanup.index("runner stop-current"))

    def test_the_vm_builds_the_tree_the_plan_names(self):
        body = function_body(self.text, "vm_enumeration")
        self.assertLess(body.index("vm_push"), body.index('"$(vm_op tree-hash "${RUN_ID}")" == "${mac_tree}"'))
        self.assertLess(body.index('== "${mac_tree}"'), body.index("vm_op clean"))  # before the build (Codex v3 A-4)
        self.assertIn('git -C "${ROOT_DIR}" rev-parse HEAD)" == "${head}"', body)
        self.assertEqual(self.text.count('vm_enumeration "${head}" "${mac_tree}"'), 2)
        self.assertIn('tree-hash) vrunner tree-hash --dir "${RUN_DIR}/src" ;;', self.text)

    def test_tmpdir_names_are_counted_around_the_run(self):
        body = function_body(self.text, "run_mac")
        before = body.index('runner tmp-names --dir "${SCAN_ROOT}" --out "${MAC_TMP}/tmp-before.json"')
        self.assertLess(before, body.index("mac_xcodebuild"))  # Claude v3 B-1
        self.assertLess(body.rindex("mac_xcodebuild"),
                        body.index('runner tmp-names --dir "${SCAN_ROOT}" --compare "${MAC_TMP}/tmp-before.json"'))

    def test_names_are_read_on_their_own(self):
        body = function_body(self.text, "read_only_testing")
        self.assertIn('|| fail "the planned names could not be read"', body)
        self.assertIn('[[ ${#ONLY_TESTING[@]} -gt 0 ]] || fail', body)
        for name in ("vm_unit", "vm_ui"):
            vm_body = function_body(self.text, name)
            self.assertIn('[[ -n "${args}" ]] || exit 1', vm_body)
        self.assertNotIn("$(runner only-testing", function_body(self.text, "run_mac"))

    def test_every_ssh_command_checks_the_vm(self):
        body = function_body(self.text, "vm_ssh")
        self.assertIn('ps -axo args= | runner tart-check --ps - --vm "${VM_NAME}" || exit 96', body)
        self.assertIn("$(vm_identity_check) || {", body)
        self.assertIn("exit 96; }; $*", body)
        self.assertEqual(function_body(self.text, "vm_op").count("vm_ssh "), 1)
        self.assertIn("--in-vm ${op} ${id} ${VM_UUID}", function_body(self.text, "vm_op"))
        self.assertIn("ssh -F /dev/null", function_body(self.text, "vm_ssh_raw"))

    def test_the_boot_time_is_the_sec_field(self):
        # `{ sec = 1795358134, usec = 232279 } ...`: a greedy `.*sec =` took the usec (found in the VM).
        self.assertEqual(self.text.count("sed -E 's/^\\{ sec = ([0-9]+),.*/\\1/'"), 1)
        self.assertEqual(self.text.count("sed -E 's/^\\\\{ sec = ([0-9]+),.*/\\\\1/'"), 1)
        self.assertNotIn(".*sec = ", self.text)

    def test_raw_things_stay_private(self):
        self.assertNotIn(".ps.txt", self.text)
        body = function_body(self.text, "vm_qualify")
        self.assertIn("ps -axo args= | runner vm-qualify", body)
        self.assertNotIn("${OUT}/.", body)
        self.assertNotIn("lsregister.txt", function_body(self.text, "run_mac"))

    def test_this_mac_builds_only_the_library_and_registers_nothing(self):
        # No UI test runs on this Mac (D-21 revised 2026-11-28; runner review v7: Claude B-1).
        body = function_body(self.text, "run_mac")
        code = "\n".join(l for l in body.splitlines() if not l.lstrip().startswith("#"))
        self.assertEqual(re.findall(r"-scheme (\S+)", code), ["MacLibrary"])
        for word in ("LSREGISTER", "lsregister --dump", "otool", "check-build", "fixture-create", "TEST_RUNNER_NTK",
                     "runner invocations", "dd-ui", "copy-mark"):
            self.assertNotIn(word, code, word)
        approve = code.index("runner approve")
        check = code.index('fail "the plan of this Mac names UI tests')
        self.assertLess(approve, check)
        self.assertLess(check, code.index("make-run-folder"))

    def test_a_call_without_results_stops_the_vm_run(self):
        body = function_body(self.text, "run_vm")
        self.assertIn('    if [[ "${rc}" != 0 || "$((status + passed))" == 0 ]]; then\n', body)
        self.assertIn('[[ "${rc}" != 96 ]] || fail', body)
        self.assertIn('--kind runStopped', body)
        self.assertIn('"${passed}" != 1', body)

    def test_where_is_required(self):
        # The script runs with a PATH that holds only what its argument checks need: whatever a
        # broken check lets through cannot reach ssh, tart, xcodebuild, pkill, defaults or the clock.
        with tempfile.TemporaryDirectory() as tools:
            for name in ("dirname", "basename"):
                found = shutil.which(name)
                if found:
                    os.symlink(found, pathlib.Path(tools) / name)
            # The interpreter itself, not /usr/bin/python3 (in the VM a shim that looks for Xcode).
            os.symlink(os.path.realpath(sys.executable), pathlib.Path(tools) / "python3")
            env = {"PATH": tools, "HOME": tools}

            def run(*args):
                return subprocess.run(["/bin/bash", str(SCRIPT), *args], capture_output=True, text=True, env=env, timeout=60)

            finished = run()
            self.assertNotEqual(finished.returncode, 0)
            self.assertIn("--where vm|vm26|mac is required", finished.stderr)
            self.assertIn("--approved", run("--where", "mac").stderr)
            for args in (("--allow", "panels"), ("--feature", "Dialog"), ("--qualification", "mac26"), ("--baseline",)):
                self.assertIn("UI tests do not run on this Mac", run("--where", "mac", "--dry-run", *args).stderr, args)
            self.assertIn("leaves nothing to run", run("--where", "mac", "--dry-run", "--skip-unit").stderr)
            self.assertIn("runs with --where vm26", run("--where", "vm", "--qualification", "mac26").stderr)
            self.assertIn("runs with --where vm", run("--where", "vm26", "--qualification", "vm-ja").stderr)
            self.assertIn("for --where mac", run("--where", "vm26", "--dry-run").stderr)
            self.assertIn("for --where mac", run("--where", "vm", "--allow", "panels").stderr)
            self.assertIn("separate runs", run("--where", "mac", "--dry-run", "--approved", "x").stderr)
            self.assertIn("not implemented", run("--where", "mac", "--dry-run", "--allow-lsregister").stderr)

if __name__ == "__main__":
    unittest.main()


class CApiRuns(unittest.TestCase):
    """test_mac.sh --capi (C ABI design part 2, 12.1 and 12.5): a variant's record, its form, and the summary."""

    SUMMARY = json.dumps({"result": "Passed", "totalTestCount": 40, "passedTests": 40, "failedTests": 0, "skippedTests": 0,
                          "expectedFailures": 0})
    PLAIN = "\t@rpath/MacLibrary.framework/Versions/A/MacLibrary\n\t/usr/lib/libSystem.B.dylib\n"

    def otool(self, runtime=None):
        text = self.PLAIN + (f"\t@rpath/{runtime} (compatibility version 0.0.0)\n" if runtime else "")
        return [text, text]

    @staticmethod
    def tests(*names):
        return json.dumps({"testNodes": [{"nodeType": "Test Plan", "children": [
            {"nodeType": "Unit test bundle", "name": bundle, "children": [
                {"nodeType": "Test Case", "nodeIdentifier": n.split("/", 1)[1]} for n in names if n.startswith(bundle + "/")]}
            for bundle in sorted({n.split("/", 1)[0] for n in names})]}]})

    NAMES = ["MacLibraryCApiHostlessTests/HostlessTests/testA()", "MacLibraryCApiTests/CommonTests/each(value:)"]

    def record(self, variant="normal", exit_code=0, summary=None, log="Test Suite 'All tests' passed\n", otool=None,
               tests=None):
        return r.capi_unit_record(variant, exit_code, self.SUMMARY if summary is None else summary, log,
                                  self.otool() if otool is None else otool, self.tests(*self.NAMES) if tests is None else tests)

    def test_a_variant_that_passed(self):
        self.assertEqual(self.record(), {"variant": "normal", "status": "PASS", "tests": 40, "codes": [],
                                         "names": self.NAMES})
        for variant, runtime in (("asan", "libclang_rt.asan_osx_dynamic.dylib"), ("tsan", "libclang_rt.tsan_osx_dynamic.dylib")):
            with self.subTest(variant=variant):
                self.assertEqual(self.record(variant, otool=self.otool(runtime))["codes"], [])
        self.assertEqual(self.record("x86_64")["codes"], [])

    def test_each_way_a_variant_fails(self):
        failing = dict(json.loads(self.SUMMARY), passedTests=39, failedTests=1, result="Failed")
        skipped = dict(json.loads(self.SUMMARY), skippedTests=1)
        cases = {
            "exit": self.record(exit_code=65),
            "summary": self.record(summary="not json"),
            "noTests": self.record(summary=json.dumps({"result": "Passed", "totalTestCount": 0})),
            "failedTests": self.record(summary=json.dumps(failing)),
            "skippedTests": self.record(summary=json.dumps(skipped)),
            "sanitizer": self.record(log="==123==ERROR: AddressSanitizer: heap-use-after-free\n"),
            "runtime": self.record("asan"),
            "otool": self.record(otool=[self.PLAIN]),
            "names": self.record(tests=self.tests("MacLibraryCApiTests/CommonTests/a name with a /Users/path")),
        }
        for code, record in cases.items():
            with self.subTest(code=code):
                self.assertEqual(record["status"], "FAIL")
                self.assertIn(code, record["codes"])
        self.assertIn("runtime", self.record("normal", otool=self.otool("libclang_rt.tsan_osx_dynamic.dylib"))["codes"])
        self.assertIn("sanitizer", self.record(log=None)["codes"], "a missing log is not a clean one")
        self.assertIn("sanitizer", self.record(log="ThreadSanitizer: reported 2 warnings\n")["codes"])
        for text in ("", "not json", "[]", "{}"):
            self.assertIn("names", self.record(tests=text)["codes"], text)
        self.assertIn("summary", r.capi_unit_record("normal", 0, None, "", self.otool(), None)["codes"])
        with self.assertRaises(r.RunnerError):
            r.capi_unit_record("ubsan", 0, self.SUMMARY, "", self.otool(), None)

    def test_only_the_form_of_a_record_leaves_the_vm(self):
        good = {"variant": "asan", "status": "PASS", "tests": 3, "codes": [], "names": self.NAMES}
        self.assertEqual(r.capi_record(good), good)
        for bad in (dict(good, detail="/Users/x"), dict(good, variant="ubsan"), dict(good, status="OK"), dict(good, tests=-1),
                    dict(good, tests=True), dict(good, codes=["exit"]), dict(good, status="FAIL"),
                    dict(good, status="FAIL", codes=["a path"]), dict(good, status="FAIL", codes=["exit", "exit"]), [],
                    dict(good, names=["/Users/x"]), dict(good, names=["A/b c()"]), dict(good, names="A/b()"),
                    dict(good, names=[1]), {k: v for k, v in good.items() if k != "names"}):
            with self.subTest(bad=bad):
                with self.assertRaises(r.RunnerError):
                    r.capi_record(bad)

    def test_the_summary_wants_every_variant_once_passed_with_the_same_count(self):
        variants = list(r.CAPI_VARIANTS)
        passed = [{"variant": v, "status": "PASS", "tests": 40, "codes": [], "names": self.NAMES} for v in variants]
        self.assertEqual(r.capi_summary(passed, variants)[0], True)
        for records in (passed[:3], passed + passed[:1], passed[:3] + [dict(passed[3], tests=39)],
                        passed[:3] + [dict(passed[3], status="FAIL", codes=["exit"])],
                        passed[:3] + [dict(passed[3], names=self.NAMES[:1] + ["MacLibraryCApiTests/CommonTests/other()"])]):
            with self.subTest(records=records):
                self.assertEqual(r.capi_summary(records, variants)[0], False)
        self.assertFalse(r.capi_summary(passed, variants[:3])[0], "a record of a variant that was not run")

    def test_the_names_are_compared_with_the_saved_ones_or_saved(self):
        records = [{"variant": v, "status": "PASS", "tests": 2, "codes": [], "names": self.NAMES} for v in r.CAPI_VARIANTS]
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / r.CAPI_NAMES
            self.assertFalse(r.capi_names_summary(records, folder, False, True)[0], "nothing to compare with")
            self.assertFalse(r.capi_names_summary(records, folder, True, False)[0])
            self.assertFalse(path.exists(), "a run with failures saves nothing")
            self.assertTrue(r.capi_names_summary(records, folder, True, True)[0])
            self.assertEqual(json.loads(path.read_text()), {"tests": self.NAMES})
            self.assertTrue(r.capi_names_summary(records, folder, False, True)[0])
            self.assertFalse(r.capi_names_summary(records, folder, False, False)[0])
            path.write_text(json.dumps({"tests": self.NAMES[:1]}))
            passed, lines = r.capi_names_summary(records, folder, False, True)
            self.assertTrue(passed)
            self.assertIn(f"  ADDED {self.NAMES[1]}", lines)
            path.write_text(json.dumps({"tests": self.NAMES + ["MacLibraryCApiTests/Gone/testG()"]}))
            passed, lines = r.capi_names_summary(records, folder, False, True)
            self.assertFalse(passed)
            self.assertIn("MacLibraryCApiTests/Gone/testG()", " ".join(lines))
            passed, lines = r.capi_names_summary(records, folder, True, True)
            self.assertTrue(passed)
            self.assertIn("  REMOVED MacLibraryCApiTests/Gone/testG() (no longer in the baseline)", lines)

    def test_accept_keeps_one_record_and_refuses_anything_else(self):
        with tempfile.TemporaryDirectory() as folder:
            results = pathlib.Path(folder) / "capi.jsonl"
            line = json.dumps({"variant": "tsan", "status": "PASS", "tests": 2, "codes": [], "names": self.NAMES})
            with StdinText("NTK-VM noise\n" + line + "\n"), redirect_stdout(io.StringIO()):
                self.assertEqual(r.main(["capi-accept", "--results", str(results)]), 0)
            self.assertEqual(json.loads(results.read_text())["variant"], "tsan")
            for text in ("", line + "\n" + line + "\n", "{not json}\n", json.dumps({"variant": "tsan"}) + "\n"):
                with self.subTest(text=text):
                    with StdinText(text), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                        self.assertNotEqual(r.main(["capi-accept", "--results", str(results)]), 0)

    def test_the_capi_builds_with_xcode_26_6_in_the_vm_and_the_profiles_keep_theirs(self):
        """TB-2 review v1 A-2: the macOS 15 VM's default Xcode is 26.3, which has no `@c`."""
        for line, ok in (("Xcode 26.6", True), ("Xcode 26.6.1", True), (" Xcode 26.6 ", True), ("Xcode 26.3", False),
                         ("Xcode 26.60", False), ("Xcode 26.6 beta", False), ("", False), (None, False)):
            with self.subTest(line=line):
                self.assertEqual(r.capi_xcode_ok(line), ok)
        self.assertEqual(r.VM_PROFILES["vm"]["xcode"], r.VM_XCODE, "the 15 VM's qualification is not loosened")
        self.assertEqual(r.VM_XCODE[0], "26.3")
        text = SCRIPT.read_text()
        chooser = function_body(text, "capi_developer_dir")
        self.assertIn('vrunner capi-xcode-check --version "${version}"', chooser)
        self.assertIn("return 1", chooser)
        for name in ("vm_capi_build", "vm_capi_unit"):
            body = function_body(text, name)
            self.assertIn('developer="$(capi_developer_dir)" ||', body)
            calls = [l for l in body.splitlines() if re.search(r"\b(xcodebuild|xcrun)\b", l) and not l.strip().startswith("#")]
            self.assertTrue(calls)
            for line in calls:
                self.assertIn('/usr/bin/env DEVELOPER_DIR="${developer}"', line, line)
        # The unit tests and their host get the VM's marker (VMGate).
        self.assertIn('/usr/bin/env DEVELOPER_DIR="${developer}" TEST_RUNNER_NTK_HOST=vm xcodebuild test-without-building',
                      function_body(text, "vm_capi_unit"))
        # The other runs of the VM keep its default Xcode.
        for name in ("vm_build", "vm_unit", "vm_ui"):
            self.assertNotIn("DEVELOPER_DIR", function_body(text, name))

    def test_the_summary_keeps_the_vms_default_xcode_and_the_one_the_capi_used_apart(self):
        """TB-2 review v2 B: in the macOS 15 VM the default is 26.3 and the C ABI is built and run with 26.6."""
        self.assertEqual(r.capi_xcode_used(["26.6"] * 4), ("26.6", []))
        self.assertEqual(r.capi_xcode_used([]), (None, []))
        self.assertTrue(r.capi_xcode_used(["26.6", "26.3"])[1])
        self.assertTrue(r.capi_xcode_used(["26.3"])[1])
        variants = list(r.CAPI_VARIANTS)
        with tempfile.TemporaryDirectory() as folder:
            results = pathlib.Path(folder) / "capi.jsonl"
            results.write_text("".join(json.dumps({"variant": v, "status": "PASS", "tests": 40, "codes": [],
                                                   "names": self.NAMES}) + "\n"
                                       for v in variants))

            (pathlib.Path(folder) / r.CAPI_NAMES).write_text(json.dumps({"tests": self.NAMES}))

            def summary(*xcode_args):
                out = pathlib.Path(folder) / "capi-summary.json"
                with redirect_stdout(io.StringIO()) as shown, redirect_stderr(io.StringIO()):
                    code = r.main(["capi-summary", "--results", str(results), "--variants", " ".join(variants),
                                   "--head", "h", "--mac-tree", "t", "--os", "15.7.2 24G325", "--out", str(out),
                                   "--baseline-dir", folder, *xcode_args])
                return code, json.loads(out.read_text()), shown.getvalue()

            code, saved, shown = summary("--vm-xcode", "26.3", *[a for _ in variants for a in ("--capi-xcode", "26.6")])
            self.assertEqual(code, 0)
            self.assertEqual((saved["vmXcode"], saved["capiXcode"], saved["passed"]), ("26.3", "26.6", True))
            self.assertNotIn("xcode", saved, "no one field that could be read as either")
            self.assertIn("the VM's default 26.3, the C ABI's 26.6", shown)
            for xcode_args in (("--capi-xcode", "26.3"), ("--capi-xcode", "26.6", "--capi-xcode", "26.6.1")):
                with self.subTest(xcode_args=xcode_args):
                    code, saved, _ = summary("--vm-xcode", "26.3", *xcode_args)
                    self.assertEqual((code, saved["passed"], saved["vmXcode"]), (1, False, "26.3"))
            code, saved, _ = summary("--vm-xcode", "26.3")
            self.assertEqual(saved["capiXcode"], None, "no build reported its Xcode")
        text = SCRIPT.read_text()
        build = function_body(text, "vm_capi_build")
        self.assertLess(build.index('developer="$(capi_developer_dir)"'), build.index('echo "NTK-VM capi xcode ${version#Xcode }"'))
        self.assertIn('version="$(/usr/bin/env DEVELOPER_DIR="${developer}" xcodebuild -version', build)
        # head after xcodebuild -version let SIGPIPE and pipefail end the step silently (3 in 40 in the macOS 26
        # VM, 2026-12-05): no xcodebuild -version is read through head anywhere in the script.
        self.assertNotRegex(text, r"xcodebuild -version[^\n]*\| *head")
        self.assertIn('xcodebuild -version 2>/dev/null | sed -n 1p)" || version=""', build)
        body = function_body(text, "run_vm_capi")
        self.assertIn('runner capi-xcode-check --version "Xcode ${used}"', body)
        self.assertLess(body.index('capi-xcode-check --version "Xcode ${used}"'), body.index('capi_xcodes+=(--capi-xcode "${used}")'))
        self.assertIn('echo "[capi] ${variant}: built with Xcode ${used} (the VM\'s default: ${vm_xcode})"', body)
        self.assertIn('--vm-xcode "${vm_xcode}" ${capi_xcodes[@]+"${capi_xcodes[@]}"}', body)
        self.assertNotIn("--xcode ", body)

    def test_the_shell_runs_the_capi_in_a_vm_only_and_alone(self):
        text = SCRIPT.read_text()
        main = function_body(text, "main")
        self.assertIn('fail "--capi runs in a VM only (C ABI design part 2, 12.5): use --where vm or vm26"', main)
        self.assertIn('fail "--capi takes no other option but --where, --vm, --baseline and --keep-vm-run"', main)
        self.assertLess(main.index('if [[ "${CAPI}" == 1 ]]; then\n    CAPI_RESULTS'), main.index("    run_vm\n"))
        body = function_body(text, "run_vm_capi")
        # The same order as run_vm: the copy and the runner checked before anything is built.
        self.assertLess(body.index("vm_push"), body.index('"$(vm_op tree-hash "${RUN_ID}")" == "${mac_tree}"'))
        self.assertLess(body.index('\n  runner runner-hashes-match --vm "$(vm_op runner-hashes "${RUN_ID}")"'),
                        body.index("vm_op clean"))
        self.assertIn('--snapshot "${PRIVATE}/runner-files.json" \\\n    || fail "the VM\'s copy of the runner', body)
        self.assertLess(body.index("vm_op clean"), body.index("vm_op capi-build"))
        self.assertEqual(body.count('[[ "${rc}" != 96 ]] || fail "the VM is not the one that was qualified"'), 2)
        self.assertIn('runner capi-summary --results "${CAPI_RESULTS}"', body)
        for name in ("vm_capi_build", "vm_capi_unit"):
            self.assertIn("capped_group ", function_body(text, name))
        self.assertIn("capi-build) vm_capi_build", text)
        self.assertIn("capi-unit) vm_capi_unit", text)
        self.assertEqual(sorted(r.CAPI_VARIANTS), sorted('normal asan tsan x86_64'.split()))
        self.assertIn('CAPI_VARIANTS="normal asan tsan x86_64"', main)
        # --baseline saves the names of its tests; a run without it compares with them.
        self.assertIn('names_args=(--baseline-dir "${BASELINE_DIR}")\n  [[ "${BASELINE}" == 1 ]] && names_args+=(--save-baseline)', body)

    def test_a_feature_run_has_the_unit_tests(self):
        main = function_body(SCRIPT.read_text(), "main")
        self.assertIn('\n  UNIT=1; [[ "${SKIP_UNIT}" == 1 ]] && UNIT=0\n', main)
        self.assertNotIn('"${FEATURE}" ]] || SKIP_UNIT', main)


class CApiUIProfile(unittest.TestCase):
    """test_mac.sh --capi-ui (C ABI design part 2, 12.2): the sample's VM way with the capi profile. The sample's
    values stay exactly what they were before the profiles (their digest is pinned), the capi profile has its own
    target, trusted part and tables under the same closed source rules, and neither accepts the other's names."""

    # The digest of the sample's values (PROFILE_NAMES, the public test pattern, the pbxproj marker and a baseline
    # name), taken from the runner before the profiles were added (2026-11-30: 93e008b0...). Taken again the same day
    # for one change of the sample's own: NotificationRules pinned again in TRUSTED_FILES (the closing root of 15, N22;
    # nothing else of the sample's values moved). Taken again on 2026-12-05 for the upgrade test (its design UG-12): the
    # new SCRIPT_ONLY_CLASSES, UpgradeUITests in CLASS_MINIMUMS and UC2 and UC2b in OS_ONLY_TESTS, nothing else.
    # Taken again on 2026-12-06 for the upgrade test's implementation review: LegacySampleApp and NotificationScreen
    # pinned again in TRUSTED_FILES, nothing else.
    # Taken again on 2026-12-13 for the new ALSO_FEATURES (feature-scoped-testing), nothing else.
    SAMPLE_DIGEST = "6aa59ca94c78b29801bf654e47e850cbc866bbad825d10461f269ba67dcf5e38"
    CAPI_TESTS = ROOT / "mac" / "MacLibraryCApiUITests"
    CAPI_PBXPROJ = ROOT / "mac" / "MacLibraryCApi" / "MacLibraryCApi.xcodeproj" / "project.pbxproj"

    def tearDown(self):
        r.apply_profile("sample")

    @staticmethod
    def sample_digest():
        names = [n for n in r.PROFILE_NAMES if n not in ("_PUBLIC_TEST", "UI_TEST_TARGET_NAME", "BASELINE_PREFIX",
                                                          "COVERAGE_KIND")]

        def canon(v):
            if isinstance(v, re.Pattern):
                return ["re", v.pattern]
            if isinstance(v, dict):
                return [["k", canon(k), canon(x)] for k, x in sorted(v.items(), key=lambda kv: repr(kv[0]))]
            if isinstance(v, (set, frozenset)):
                return ["set"] + sorted(canon(x) for x in v)
            if isinstance(v, (list, tuple)):
                return [canon(x) for x in v]
            return v
        values = {n: canon(getattr(r, n)) for n in names}
        values["_PUBLIC_TEST"] = r._PUBLIC_TEST.pattern
        values["pbx"] = f"TEST_TARGET_NAME = {r.UI_TEST_TARGET_NAME};"
        values["baseline"] = r.baseline_name("vm", "15.8.3")
        return r.sha256_bytes(json.dumps(values, sort_keys=True, default=str).encode())

    def test_the_sample_profile_is_the_values_as_they_were(self):
        self.assertEqual(r.CURRENT_PROFILE, "sample")
        self.assertEqual(self.sample_digest(), self.SAMPLE_DIGEST)
        self.assertEqual(r.COVERAGE_KIND, "sample")
        r.apply_profile("capi")
        self.assertNotEqual(self.sample_digest(), self.SAMPLE_DIGEST)
        r.apply_profile("sample")
        self.assertEqual(self.sample_digest(), self.SAMPLE_DIGEST, "back to the sample's values exactly")
        for name in r.PROFILE_NAMES:
            self.assertIs(getattr(r, name), r.SAMPLE_PROFILE[name], name)
        with self.assertRaises(r.RunnerError):
            r.apply_profile("other")

    def test_the_vm_restarts_notification_center_after_a_failed_notification_class_of_the_profile(self):
        """TB-6 review v1 B-2: the classes come from the profile (its notification classes and its permission class);
        the sample's are the four the script listed before."""
        r.apply_profile("sample")
        self.assertEqual(r.notification_restart_classes(), {"NotificationPermissionUITests", "NotificationUITests",
                                                           "NotificationEventUITests", "NotificationColdStartUITests"})
        r.apply_profile("capi")
        self.assertEqual(r.notification_restart_classes(), {"NotificationPermissionCApiUITests", "NotificationCApiUITests",
                                                           "NotificationColdStartCApiUITests"})
        for name, expected in (("NotificationCApiUITests", 0), ("DialogCApiUITests", 1), ("NotificationUITests", 1)):
            self.assertEqual(r.cmd_notification_class(argparse.Namespace(cls=name)), expected, name)
        r.apply_profile("sample")
        self.assertEqual(r.cmd_notification_class(argparse.Namespace(cls="NotificationUITests")), 0)
        self.assertEqual(r.cmd_notification_class(argparse.Namespace(cls="NotificationCApiUITests")), 1)
        ui = function_body(SCRIPT.read_text(), "vm_ui")
        self.assertIn('if [[ "${failed}" == 1 ]] && vrunner notification-class --class "${class}"; then', ui)
        self.assertNotIn("NotificationEventUITests", ui, "no fixed list of classes in the script")

    def test_the_vm_unregisters_every_copy_outside_the_run_or_stops(self):
        """TB-7 review v2 B-1 (and v1 A-1): the real `vm_unregister_outside` and `vm_lsregister_outside`, run by bash
        over a stand-in `lsregister`. A dump that fails or comes out empty stops the preparation (it is not "no copy"),
        a failed `-u` stops it, a copy that stays after its `-u` stops it; nothing outside the run, or every one
        unregistered, goes on."""
        shell = SCRIPT.read_text()
        functions = "".join(f"{name}() {{\n{function_body(shell, name)}}}\n"
                            for name in ("vm_lsregister_outside", "vm_unregister_outside"))
        capi = "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp"
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            run = root / "run"
            run.mkdir()
            state = root / "registered.txt"
            stub = root / "lsregister"
            stub.write_text("""#!/bin/bash
mode="$(cat "$STUB_MODE")"
if [[ "$1" == -dump ]]; then
  [[ "$mode" == dumpfail ]] && exit 1
  [[ "$mode" == empty ]] && exit 0
  [[ "$mode" == faillater && -f "$STUB_DUMPED" ]] && exit 1
  touch "$STUB_DUMPED"
  echo "identifier:   com.apple.finder"
  echo "path:   /System/Library/CoreServices/Finder.app (0x1)"
  while IFS= read -r line; do
    echo "----------------------------------------------------------------------"
    echo "identifier:   $STUB_ID"
    echo "path:   $line (0x2)"
  done < "$STUB_STATE"
  exit 0
fi
if [[ "$1" == -u ]]; then
  [[ "$mode" == ufail ]] && exit 1
  [[ "$mode" == stays ]] && exit 0
  grep -vxF "$2" "$STUB_STATE" > "$STUB_STATE.new" || true
  mv "$STUB_STATE.new" "$STUB_STATE"
  exit 0
fi
exit 2
""")
            stub.chmod(0o755)

            # The guard of these self-tests lets bash run only with PATH and HOME one folder: the tools it uses are
            # links there.
            tools = root / "bin"
            tools.mkdir()
            for tool in ("/bin/cat", "/usr/bin/grep", "/bin/mv", "/usr/bin/touch", "/bin/rm", "/usr/bin/wc", "/usr/bin/tr"):
                (tools / pathlib.Path(tool).name).symlink_to(tool)
            (tools / "python3").symlink_to(sys.executable)

            def prepare(mode, registered):
                state.write_text("".join(f"{path}\n" for path in registered))
                (root / "mode").write_text(mode)
                (root / "dumped").unlink(missing_ok=True)
                script = (f'LSREGISTER="{stub}"; RUN_DIR="{run}"; LOGS="{root}"\n'
                          f'vrunner() {{ python3 -I -B "{ROOT / "scripts" / "mac" / "mac_ui_runner.py"}" --profile capi "$@"; }}\n'
                          + functions + "vm_unregister_outside\necho END\n")
                env = {"PATH": str(tools), "HOME": str(tools), "STUB_MODE": str(root / "mode"), "STUB_STATE": str(state),
                       "STUB_ID": capi, "STUB_DUMPED": str(root / "dumped")}
                done = subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True, env=env, timeout=60)
                return done.returncode, done.stdout

            outside = ["/Applications/Other/MacLibraryCApiUITestApp.app"]
            inside = [str(run / "dd-ui" / "MacLibraryCApiUITestApp.app")]
            code, out = prepare("ok", [])
            self.assertEqual((code, out.strip().splitlines()[-1]), (0, "END"), "a dump with no copy outside goes on")
            code, out = prepare("ok", inside)
            self.assertEqual((code, out.strip().splitlines()[-1]), (0, "END"), "the run's own copy stays")
            code, out = prepare("ok", outside + inside)
            self.assertEqual(code, 0, out)
            self.assertIn("NTK-VM unregistered a copy outside this run", out)
            self.assertEqual(state.read_text().splitlines(), inside)
            for mode, message in (("dumpfail", "NTK-VM prepare failed (lsregister -dump)"),
                                  ("empty", "NTK-VM prepare failed (lsregister -dump)"),
                                  ("faillater", "NTK-VM prepare failed (lsregister -dump)"),
                                  ("ufail", "NTK-VM prepare failed (lsregister -u of a copy outside this run)"),
                                  ("stays", "NTK-VM prepare failed (1 registered copies outside this run stayed)")):
                code, out = prepare(mode, outside)
                self.assertEqual(code, 1, f"{mode}: {out}")
                self.assertIn(message, out, mode)
                self.assertNotIn("END", out, mode)
            # A dump that fails is not "no copy", also with nothing registered.
            code, out = prepare("dumpfail", [])
            self.assertEqual(code, 1, out)

    def test_the_capi_profile_has_its_own_names_and_no_sample_table(self):
        r.apply_profile("capi")
        self.assertEqual((r.UI_TARGET, r.BASE_CLASS, r.BASE_FILE), ("MacLibraryCApiUITests", "CApiUITestCase",
                                                                      "Support/CApiUITestCase.swift"))
        for name in ("FROZEN_FILES", "FROZEN_METHODS", "MAC_DEFERRED_TESTS", "VM_ONLY_TESTS",
                     "CLASS_ANY_OF", "TEST_FILE_DANGEROUS_ALLOWANCES", "QUALIFICATION_CLASSES"):
            self.assertFalse(getattr(r, name), name)
        # TB-6: the sample's notification stage with the C ABI's classes (the permission stage, the notification class
        # one test per call, its watch) and their minimum declarations.
        self.assertEqual(r.FEATURES, ("Dialog", "Notification", "Share"))
        # TB-7: Copy of the picker is on 26 only.
        self.assertEqual(r.OS_ONLY_TESTS, {"ShareCApiUITests/testCH1_pickerCopyCompletes": "26"})
        self.assertEqual(r.NOTIFICATION_CLASSES, ("NotificationCApiUITests", "NotificationColdStartCApiUITests"))
        self.assertEqual((r.PERMISSION_CLASS, r.PERMISSION_ORDER), ("NotificationPermissionCApiUITests",
                         ("testCP1_requestPermissionDontAllow", "testCP2_requestPermissionAllow")))
        self.assertEqual(r.SEPARATE_CLASSES, (("NotificationPermissionCApiUITests", "Notification"),))
        self.assertEqual(r.WATCH_TEST, "NotificationCApiUITests/testCN0_showImmediateBanner")
        self.assertEqual(r.CLASS_MINIMUMS, {"NotificationCApiUITests": {"notification"},
                                            "NotificationColdStartCApiUITests": {"notification", "coldstart"},
                                            "NotificationPermissionCApiUITests": {"notification", "ncsettings"},
                                            "ShareCApiUITests": {"sharepicker"}})
        self.assertFalse(set().union(*r.QUALIFICATION_ONLY_TESTS.values()))
        self.assertTrue(r.baseline_name("vm", "15.8.3").startswith("test_mac.capi-ui.baseline."))
        # The same closed rules: the vocabulary, the dangerous names and the imports are the sample's.
        for name in ("DANGEROUS_NAMES", "FORBIDDEN_NAMES", "ALLOWED_IMPORTS", "ALLOWED_SUPPORT_IMPORTS", "HOOKS",
                     "CATEGORIES", "DECLARATIONS_FILE", "STEP_CODE_FILE"):
            self.assertNotIn(name, r.PROFILE_NAMES, name)

    def test_the_capi_sources_pass_the_closed_rules_with_their_pinned_trusted_part(self):
        r.apply_profile("capi")
        self.assertEqual(r.check_test_folder(self.CAPI_TESTS, self.CAPI_PBXPROJ.read_text()), [])
        self.assertEqual(r.trusted_part_changes(self.CAPI_TESTS), [], "the capi trusted files are pinned as they are")
        self.assertEqual(sorted(r.TRUSTED_FILES), ["Support/CApiApp.swift", "Support/CApiNotificationCenter.swift",
                                                   "Support/CApiNotificationRules.swift", "Support/CApiOverlay.swift",
                                                   "Support/CApiUITestCase.swift", "Support/StepCode.swift",
                                                   "Support/UnexpectedInterruptionGuard.swift", "Support/VMGate.swift"])
        # The gate of the UI tests is the app's own, and the unit tests' and their host's, byte for byte (--capi-ui
        # review v1 A-1).
        gate = (self.CAPI_TESTS / "Support" / "VMGate.swift").read_bytes()
        for folder in ("MacLibraryCApiUITestApp", "MacLibraryCApiTestHost", "MacLibraryCApiTests", "MacLibraryCApiHostlessTests"):
            self.assertEqual((ROOT / "mac" / folder / "VMGate.swift").read_bytes(), gate, folder)
        # Each starts with the gate: the app and the host in main, before the notification install and the app object.
        for folder, name in (("MacLibraryCApiUITestApp", "UITestAppMain.swift"), ("MacLibraryCApiTestHost", "TestHostAppDelegate.swift")):
            main = (ROOT / "mac" / folder / name).read_text().split("static func main() {", 1)[1]
            gate = main.index("guard VMGate.allowsThisProcess() else {")
            self.assertLess(gate, main.index("NSApplication.shared"), name)
            if "ntk_notification_install()" in main:
                self.assertLess(gate, main.index("ntk_notification_install()"), name)
        # TB-6: the run's marker. The gate's form of the run id is the runner's; the VM writes it in a capi UI run's
        # prepare (anew, not through a link) and removes it in the finish and the next run's clean.
        swift_gate = (self.CAPI_TESTS / "Support" / "VMGate.swift").read_text()
        self.assertIn('static let markerPath = "/private/tmp/ntk-vm-gate"', swift_gate)
        self.assertIn('#"\\Antk-vm-gate [0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}\\z"#', swift_gate)
        # B-2 (TB-7 review v1): one descriptor without following a link, checked with fstat; the fact before the file.
        self.assertIn("open(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)", swift_gate)
        self.assertIn("defer { close(descriptor) }", swift_gate)
        self.assertIn("fstat(descriptor, &status)", swift_gate)
        this = function_body_swift(swift_gate, "allowsThisProcess")
        self.assertLess(this.index("guard fact == 1 else { return false }"), this.index("readMarker()"))
        self.assertIn("guard hypervisorPresent == 1 else { return false }", swift_gate)
        shell = SCRIPT.read_text()
        self.assertIn("RUN_ID_PATTERN='^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}$'", shell)
        self.assertIn('VM_GATE_MARKER="/private/tmp/ntk-vm-gate"', shell)
        # TB-7 review v1 A-1: the copy mark of a real path is the Support's (CS5 holds the same two values), and the
        # unregistration in the VM is checked by a second dump.
        self.assertEqual(r.copy_mark("/Applications/NTK-none/MacLibraryCApiUITestApp.app"), "copy=9fcfb3b47816")
        self.assertEqual(r.copy_mark("/Applications/NTK-other/MacLibraryCApiUITestApp.app"), "copy=69448e050c92")
        unregister = function_body(shell, "vm_unregister_outside")
        self.assertNotIn("|| true", unregister + function_body(shell, "vm_lsregister_outside"))
        self.assertLess(function_body(shell, "vm_prepare").index("vm_unregister_outside"),
                        function_body(shell, "vm_prepare").index("vrunner copy-mark"))
        prepare = function_body(shell, "vm_prepare")
        self.assertIn('if [[ "${PROFILE}" == capi ]]; then', prepare)
        self.assertIn("( umask 077; set -C; printf 'ntk-vm-gate %s\\n' \"${run_id}\" > \"${VM_GATE_MARKER}\" )", prepare)
        self.assertLess(prepare.index('rm -f "${VM_GATE_MARKER}"'), prepare.index("set -C"))
        for name in ("vm_finish", "vm_clean"):
            self.assertIn('rm -f "${VM_GATE_MARKER}"', function_body(shell, name), name)
        self.assertEqual((ROOT / "mac" / "MacLibraryCApiTests" / "VMGatedTestCase.swift").read_bytes(),
                         (ROOT / "mac" / "MacLibraryCApiHostlessTests" / "VMGatedTestCase.swift").read_bytes())
        for folder in ("MacLibraryCApiTests", "MacLibraryCApiHostlessTests"):
            for path in sorted((ROOT / "mac" / folder).glob("*.swift")):
                for declared in re.findall(r"^(?:@MainActor\s+)?(?:final )?class \w+: (\w+)", path.read_text(), re.M):
                    if path.name != "VMGatedTestCase.swift" and declared.endswith("TestCase"):
                        self.assertEqual(declared, "VMGatedTestCase", path.name)
        self.assertTrue(r.step_vocabulary((self.CAPI_TESTS / r.STEP_CODE_FILE).read_text()))
        # A test file that reaches the app directly is refused, as in the sample.
        bad = "import XCTest\nfinal class X: CApiUITestCase {\n    func testA() throws { _ = XCUIApplication() }\n}\n"
        self.assertTrue(r.check_swift_source("X.swift", bad))
        self.assertTrue(r.check_swift_source("X.swift", bad.replace("CApiUITestCase", "SampleUITestCase")))
        # The sample's sources are not the capi's, and the reverse.
        r.apply_profile("sample")
        self.assertTrue(r.check_test_folder(self.CAPI_TESTS, self.CAPI_PBXPROJ.read_text()))

    def test_neither_profile_takes_the_others_names(self):
        sample_id = "MacLibraryExampleUITests/DialogUITests/testD1()"
        capi_id = "MacLibraryCApiUITests/DialogCApiUITests/testCD1_alertButtonAndSuppression()"
        self.assertEqual(r.key_from_enumeration_id(sample_id), "DialogUITests/testD1")
        with self.assertRaises(r.RunnerError):
            r.key_from_enumeration_id(capi_id)
        with self.assertRaises(r.RunnerError):
            r.public_record({"test": capi_id[:-2], "result": "passed"})
        r.apply_profile("capi")
        self.assertEqual(r.key_from_enumeration_id(capi_id), "DialogCApiUITests/testCD1_alertButtonAndSuppression")
        with self.assertRaises(r.RunnerError):
            r.key_from_enumeration_id(sample_id)
        with self.assertRaises(r.RunnerError):
            r.public_record({"test": "MacLibraryExampleUITests/DialogUITests/testD1", "result": "passed"})
        with self.assertRaises(r.RunnerError):
            r.public_record({"test": "MacLibraryTests/Suite/test", "result": "passed"})
        self.assertEqual(r.public_record({"test": capi_id[:-2], "result": "passed"})["result"], "passed")

    def test_a_capi_plan_names_its_profile_and_is_refused_by_the_sample(self):
        r.apply_profile("capi")
        declarations = r.parse_declarations((self.CAPI_TESTS / r.DECLARATIONS_FILE).read_text())
        identifiers = [r.enumeration_id_from_key(k) for k in sorted(declarations)]
        self.assertEqual(r.check_enumeration(identifiers, declarations), [])
        plan = r.make_plan("vm26", identifiers, declarations, [], None, "26", "h", "t", [], False, None)
        self.assertEqual(plan["profile"], "capi")
        self.assertEqual(sorted(plan["selected"]), sorted(identifiers))
        # The permission stage first (one call each, after ncreset), then the classes; the notification class one test
        # per call, ncui before the first (TB-6).
        notification = sorted(k for k in declarations if k.startswith("NotificationCApiUITests/"))
        self.assertEqual([(inv["stage"], inv["class"], inv["expected"], inv["prepare"]) for inv in plan["invocations"]],
                         [("permission", "NotificationPermissionCApiUITests", [f"NotificationPermissionCApiUITests/{m}"], ["ncreset"])
                          for m in r.PERMISSION_ORDER]
                         + [("ui", "CApiSupportRuleTests", sorted(k for k in declarations if k.startswith("CApiSupportRuleTests/")), []),
                            ("ui", "DialogCApiUITests", sorted(k for k in declarations if k.startswith("DialogCApiUITests/")), [])]
                         + [("watch" if k == r.WATCH_TEST else "ui", "NotificationCApiUITests", [k], ["ncui"] if n == 0 else [])
                            for n, k in enumerate(notification)]
                         + [("ui", "NotificationColdStartCApiUITests", [k], ["ncui"] if n == 0 else [])
                            for n, k in enumerate(sorted(k for k in declarations if k.startswith("NotificationColdStartCApiUITests/")))]
                         + [("ui", "ShareCApiUITests", sorted(k for k in declarations if k.startswith("ShareCApiUITests/")), [])])
        self.assertEqual(notification[0], r.WATCH_TEST)
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "plan.json"
            path.write_text(json.dumps(plan))
            self.assertEqual(r._load_plan(path)["profile"], "capi")
            r.apply_profile("sample")
            with self.assertRaises(r.RunnerError):
                r._load_plan(path)
            sample_plan = dict(plan)
            del sample_plan["profile"]
            path.write_text(json.dumps(sample_plan))
            self.assertNotIn("profile", r._load_plan(path))
            r.apply_profile("capi")
            with self.assertRaises(r.RunnerError):
                r._load_plan(path)

    def test_a_full_capi_run_can_be_a_baseline_and_a_sample_run_without_units_cannot(self):
        """--capi-ui review v1 A-2: the full-run rule per profile; the other rules of the baseline stay."""
        r.apply_profile("capi")
        declarations = r.parse_declarations((self.CAPI_TESTS / r.DECLARATIONS_FILE).read_text())
        identifiers = [r.enumeration_id_from_key(k) for k in sorted(declarations)]
        every = sorted(declarations)
        records = [{"test": "MacLibraryCApiUITests#buttonCoverage", "result": "passed"},
                   {"test": "MacLibraryCApiUITests#fixture", "result": "passed"}]
        for where in ("vm", "vm26"):
            profile = r.VM_PROFILES[where]
            env = {"os": profile["os"][0], "osBuild": profile["os"][1], "language": r.VM_LANGUAGE}
            plan = r.make_plan(where, identifiers, declarations, [], None, profile["major"], "h", "t", [], False, None)
            # Every test the VM may run: on 15, the picker's Copy (26 only) is excluded (osOnly; TB-7).
            every = sorted(r.key_from_enumeration_id(i) for i in plan["selected"])
            self.assertEqual(sorted(declarations) == every, where == "vm26", where)
            self.assertIsNone(r.baseline_refusal(env, plan, False, False, every, [], records), where)
            # TB-7 review v1 C-1: the osOnly exemption holds only for another macOS's test, and only when the plan was
            # made for the macOS it ran on.
            if where == "vm":
                other = dict(env, os="26.6.2")
                self.assertIn("the plan's major and the environment's differ",
                              r.baseline_refusal(other, plan, False, False, every, [], records) or "")
            else:
                copy_key = "ShareCApiUITests/testCH1_pickerCopyCompletes"
                copy_id = r.enumeration_id_from_key(copy_key)
                own = dict(plan, selected=[i for i in plan["selected"] if i != copy_id],
                           excluded=[{"id": copy_id, "categories": ["sharepicker", "clipboard"], "reason": "osOnly"}])
                refused = r.baseline_refusal(env, own, False, False, [k for k in every if k != copy_key], [], records) or ""
                self.assertIn("nothing excluded but another macOS's", refused, "26 put its own CH1 aside")
            # The rules that stay: failures, a test not executed, a lost one, a dirty mac/, another environment.
            self.assertIsNotNone(r.baseline_refusal(env, plan, True, False, every, [], records))
            self.assertIsNotNone(r.baseline_refusal(env, plan, False, False, every[1:], [], records))
            self.assertIsNotNone(r.baseline_refusal(env, plan, False, False, every, ["x"], records))
            self.assertIsNotNone(r.baseline_refusal(env, plan, False, True, every, [], records))
            self.assertIsNotNone(r.baseline_refusal(dict(env, language="ja"), plan, False, False, every, [], records))
            # The capi's own full run: the coverage and the fixture recorded once and passed, nothing excluded.
            for bad in ([], records[:1], records[1:], records + records[:1],
                        [dict(records[0], result="failed"), records[1]]):
                self.assertIn("--baseline needs the", r.baseline_refusal(env, plan, False, False, every, [], bad) or "", bad)
            partial = dict(plan, selected=plan["selected"][1:], excluded=[{"id": plan["selected"][0], "categories": [],
                                                                         "reason": "osOnly"}])
            self.assertIn("every C ABI UI test", r.baseline_refusal(env, partial, False, False, every[1:], [], records) or "")
            self.assertIn("every C ABI UI test", r.baseline_refusal(env, dict(plan, feature="Dialog"), False, False, every, [], records) or "")
        # The sample keeps its rule: no unit invocation (--skip-unit) is no baseline, whatever the records.
        r.apply_profile("sample")
        sample_plan = {"where": "vm", "feature": None, "unitInvocations": [], "selected": [], "qualification": None}
        profile = r.VM_PROFILES["vm"]
        env = {"os": profile["os"][0], "osBuild": profile["os"][1], "language": r.VM_LANGUAGE}
        self.assertEqual(r.baseline_refusal(env, sample_plan, False, False, [], [], records),
                         "--baseline needs a full run in the VM (no --feature, no --skip-unit)")

    def test_the_rows_of_the_app_are_the_rows_the_tests_press(self):
        app = ROOT / "mac" / "MacLibraryCApiUITestApp"
        rows = r.expected_rows({p.name: p.read_text() for p in sorted(app.glob("*Rows.swift"))})
        self.assertEqual(sorted(p.name for p in app.glob("*Rows.swift")), ["DialogRows.swift", "NotificationRows.swift", "ShareRows.swift"])
        support = (self.CAPI_TESTS / "Support" / "CApiApp.swift").read_text()
        enum = re.search(r"enum CApiRow: String, CaseIterable \{(.*?)\n\}", support, re.S).group(1)
        self.assertEqual(rows, re.findall(r'case \w+ = "([\w.]+)"', enum))
        with self.assertRaises(r.RunnerError):
            r.expected_rows({"Empty.swift": "enum X {}"})

    def test_the_shell_runs_the_capi_profile_on_the_vm_way(self):
        text = SCRIPT.read_text()
        main = function_body(text, "main")
        self.assertIn('--capi-ui) CAPI_UI=1; shift ;;', main)
        self.assertIn('fail "--capi-ui runs in a VM only (C ABI design part 2, 12.5): use --where vm or vm26"', main)
        self.assertIn('runner() { python3 "${ROOT_DIR}/scripts/mac/mac_ui_runner.py" --profile "${PROFILE}" "$@"; }', main)
        self.assertLess(main.index("PROFILE=sample"), main.index("PROFILE=capi"))
        vm = function_body(text, "in_vm_main")
        # The sample's names are the ones the script used before the profiles.
        self.assertIn('APP_NAME=MacLibraryExample; APP_ID="${SAMPLE_ID}"; UI_TARGET_NAME=MacLibraryExampleUITests', vm)
        self.assertIn('UI_SCHEMES="MacLibraryExample MacLibrary"; TESTS_DIR="${SRC}/MacLibraryExample/MacLibraryExampleUITests"', vm)
        self.assertIn('vrunner() { /usr/bin/python3 "${RUN_DIR}/runner/mac_ui_runner.py" --profile "${PROFILE}" "$@"; }', vm)
        self.assertIn('*) echo "Error: unknown profile of the run" >&2; exit 96 ;;', vm)
        # Xcode 26.6 for the capi profile only, checked by the runner (capi_developer_dir), never for the sample.
        export = vm.index('export DEVELOPER_DIR="${CAPI_UI_DEVELOPER}"')
        self.assertLess(vm.index('if [[ "${PROFILE}" == capi ]]; then'), export)
        self.assertIn('CAPI_UI_DEVELOPER="$(capi_developer_dir)" ||', vm)
        sample_way = text.index("sample)\n      APP_NAME=MacLibraryExample")
        binary = 'UI_XCTEST_BINARY="${UI_TARGET_NAME}-Runner.app/Contents/PlugIns/${UI_TARGET_NAME}.xctest/Contents/MacOS/${UI_TARGET_NAME}"'
        self.assertIn(binary, vm)
        self.assertGreater(text.index(binary), sample_way)
        self.assertIn('for scheme in ${UI_SCHEMES}; do', function_body(text, "vm_build"))
        enumeration = function_body(text, "vm_enumeration")
        self.assertIn('runner capi-xcode-check --version "Xcode ${CAPI_UI_XCODE}"', enumeration)
        self.assertIn('vm_op enumerate-lib "${RUN_ID}" > "${OUT}/unit-enumeration.json"', enumeration)
        self.assertIn('printf \'%s\\n\' "${PROFILE}" | vm_ssh', function_body(text, "vm_push"))

    def test_the_shell_refuses_capi_ui_outside_a_vm_and_with_other_selections(self):
        with tempfile.TemporaryDirectory() as tools:
            for name in ("dirname", "basename"):
                found = shutil.which(name)
                if found:
                    os.symlink(found, pathlib.Path(tools) / name)
            os.symlink(os.path.realpath(sys.executable), pathlib.Path(tools) / "python3")
            env = {"PATH": tools, "HOME": tools}

            def run(*args):
                return subprocess.run(["/bin/bash", str(SCRIPT), *args], capture_output=True, text=True, env=env, timeout=60)

            self.assertIn("--capi-ui runs in a VM only", run("--where", "mac", "--capi-ui").stderr)
            for args in (("--capi",), ("--feature", "Dialog"), ("--skip-unit",), ("--qualification", "mac26")):
                finished = run("--where", "vm26", "--capi-ui", *args)
                self.assertNotEqual(finished.returncode, 0, args)
                self.assertIn("--capi-ui takes no", finished.stderr, args)


# --- The upgrade test (artifact/topics/macos-c-abi/designs/2026-12-05-macos-c-abi-upgrade-test-design.md) ------------
# Chapter 7, the runner's self-tests: every way a broken upgrade run could pass is broken here on purpose, next to the
# run that must pass. Nothing here runs a VM, xcodebuild, ditto or lsregister; the inputs are made in temporary folders.

UPGRADE_RUN = "/private/var/folders/T/ntk-test-mac.u"
UPGRADE_PLACE = UPGRADE_RUN + "/install/MacLibraryExample.app"
UPGRADE_TEST_ROOT = UPGRADE_RUN + "/dd-ui/Build/Products"
UPGRADE_CURRENT = UPGRADE_TEST_ROOT + "/Debug"
UPGRADE_LEGACY = UPGRADE_RUN + "/dd-legacy/Build/Products/Debug"
UPGRADE_MARK = "copy=0123456789ab"


def upgrade_plan(where="vm", group=None):
    return r.make_upgrade_plan(where, upgrade_enumeration(), upgrade_declarations(), group)


def upgrade_half_records(invocation, cases=None, exit_code=0, timed_out=False):
    """The records `record` gives for one half; by default exactly its test, Passed."""
    key = invocation["expected"][0]
    cases = [case(key + "()", "Passed")] if cases is None else cases
    records, _ = r.record_invocation(invocation, tests_json(cases), summary_json(cases), exit_code, timed_out, VOCABULARY)
    return records


def upgrade_passing_records(plan):
    records = [rec for inv in plan["invocations"] for rec in upgrade_half_records(inv)]
    return records + [r.upgrade_check_record(name, True) for name in plan["required"]]


def upgrade_facts(plan, **changes):
    facts = []
    for group in plan["groups"]:
        for half in r.UPGRADE_HALVES:
            ident, version = r.UPGRADE_FRAMEWORKS[half]
            facts.append({"group": group, "half": half, "frameworkId": ident, "frameworkVersion": version})
            facts.append({"group": group, "half": half, "installedMark": UPGRADE_MARK, "registeredCopies": 1,
                          "registeredOnlyAtPlace": True})
            facts.append(dict({"group": group, "half": half, "runningMark": UPGRADE_MARK}))
    if changes:
        facts.append(dict({"group": plan["groups"][0], "half": "legacy"}, **changes))
    return facts


def upgrade_document_of(plan):
    document, problems = r.upgrade_document(plan["where"], upgrade_facts(plan))
    assert not problems, problems
    return document


def upgrade_summary(plan, records, document=None, extra=(), baseline=None):
    """`summary` of an upgrade plan: (exit code, what it printed)."""
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "plan.json").write_text(json.dumps(plan))
        (d / "env.json").write_text("{}")
        (d / "results.jsonl").write_text("".join(json.dumps(x) + "\n" for x in records))
        (d / "baselines").mkdir()
        if baseline is not None:
            (d / "baselines" / r.baseline_name(plan["where"], "15.8.3")).write_text(json.dumps(baseline))
        arguments = ["summary", "--plan", str(d / "plan.json"), "--environment", str(d / "env.json"),
                     "--results", str(d / "results.jsonl"), "--baseline-dir", str(d / "baselines"), "--repo", str(d)]
        if document is not False:
            (d / "upgrade.json").write_text(json.dumps(upgrade_document_of(plan) if document is None else document))
            arguments += ["--upgrade-json", str(d / "upgrade.json")]
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = r.main(arguments + list(extra))
        return code, out.getvalue()


def run_cli(*arguments):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = r.main([str(a) for a in arguments])
    return code, out.getvalue(), err.getvalue()


def records_of(text):
    return [json.loads(line) for line in text.splitlines() if line.startswith("{")]


class UpgradeTables(unittest.TestCase):
    """UG-12: the class, its exclusion from every normal plan, the minimums, and the steps against the tables."""

    def test_a_normal_plan_excludes_all_seven_as_script_only(self):
        for where, major in (("vm", "15"), ("vm26", "26")):
            selected, excluded = r.select_tests(upgrade_enumeration(), upgrade_declarations(), where, major, [])
            self.assertFalse(set(keys_of(selected)) & set(UPGRADE_KEYS), where)
            self.assertEqual(sorted(r.key_from_enumeration_id(i) for i, _, reason in excluded if reason == "scriptOnly"),
                             sorted(UPGRADE_KEYS), where)
            plan = r.make_plan(where, upgrade_enumeration(), upgrade_declarations(), (), None, major, "a", "b", [],
                               False, None)
            self.assertFalse({k for inv in plan["invocations"] for k in inv["expected"]} & set(UPGRADE_KEYS), where)
            self.assertEqual({e["reason"] for e in plan["excluded"] if r.key_from_enumeration_id(e["id"]) in UPGRADE_KEYS},
                             {"scriptOnly"}, where)
        _, excluded = r.select_tests(upgrade_enumeration(), upgrade_declarations(), "mac", "26", list(r.MAC_CATEGORIES))
        self.assertEqual({reason for i, _, reason in excluded if r.key_from_enumeration_id(i) in UPGRADE_KEYS},
                         {"scriptOnly"})

    def test_script_only_comes_after_the_qualification_stage_and_before_the_os(self):
        uc2 = "UpgradeUITests/testUC2_upgradedRepliesThroughTheLegacyCategory"
        uc2b = "UpgradeUITests/testUC2b_upgradedOpensThroughTheLegacyCategory"
        for key, where, major in ((uc2, "vm26", "26"), (uc2b, "vm", "15"), (uc2, "vm", "15")):
            self.assertEqual(r.exclusion_reason(key, ["notification", "ncsettings"], where, major, set(r.CATEGORIES),
                                                r.MAC_VERIFIED_TARGETS, None), "scriptOnly", (key, where))
        self.assertEqual(r.exclusion_reason(uc2, ["notification", "ncsettings"], "vm26", "26", set(r.CATEGORIES),
                                            r.MAC_VERIFIED_TARGETS, "mac26"), "qualificationOnly")
        self.assertIn("scriptOnly", r.EXCLUSION_REASONS)
        self.assertEqual(r.OS_ONLY_TESTS[uc2], "15")
        self.assertEqual(r.OS_ONLY_TESTS[uc2b], "26")
        self.assertEqual(r.feature_of_class("UpgradeUITests"), "Notification")

    def test_the_class_needs_its_minimums(self):
        self.assertEqual(r.CLASS_MINIMUMS["UpgradeUITests"], {"notification", "ncsettings"})
        table = upgrade_declarations()
        table["UpgradeUITests/testUA1_legacySchedulesAndShows"] = ["notification"]
        self.assertTrue(any("below the minimum" in p for p in r.check_enumeration(upgrade_enumeration(), table)))
        self.assertTrue(any("testUA1" in p and "not declared as" in p
                            for p in r.upgrade_tables_problems(upgrade_enumeration(), table)))

    def test_the_steps_are_exactly_the_enumerated_tests_and_their_declarations(self):
        self.assertEqual(r.upgrade_tables_problems(upgrade_enumeration(), upgrade_declarations()), [])
        ua1 = ident("UpgradeUITests/testUA1_legacySchedulesAndShows")
        missing = [i for i in upgrade_enumeration() if i != ua1]
        self.assertTrue(any("not enumerated" in p and "testUA1" in p
                            for p in r.upgrade_tables_problems(missing, upgrade_declarations())))
        extra = upgrade_enumeration() + [ident("UpgradeUITests/testUD1_extra")]
        table = dict(upgrade_declarations(), **{"UpgradeUITests/testUD1_extra": ["notification", "ncsettings"]})
        problems = r.upgrade_tables_problems(extra, table)
        self.assertTrue(any("not stepped" in p and "testUD1_extra" in p for p in problems))
        self.assertTrue(any("no step names" in p for p in problems))
        table = upgrade_declarations()
        table["UpgradeUITests/testUB2_upgradedLaunchesFromTheLegacyBanner"] = ["notification", "ncsettings"]
        self.assertTrue(any("testUB2" in p for p in r.upgrade_tables_problems(upgrade_enumeration(), table)))
        table = upgrade_declarations()
        table["UpgradeUITests/testUA2_upgradedListsCancelsAndRemoves"] = ["notification", "ncsettings", "coldstart"]
        self.assertTrue(any("testUA2" in p for p in r.upgrade_tables_problems(upgrade_enumeration(), table)))

    def test_the_steps_agree_with_os_only_tests(self):
        uc2b = "UpgradeUITests/testUC2b_upgradedOpensThroughTheLegacyCategory"
        with unittest.mock.patch.dict(r.OS_ONLY_TESTS):
            del r.OS_ONLY_TESTS[uc2b]
            self.assertTrue(any("UC2b" in p and "OS_ONLY_TESTS" in p
                                for p in r.upgrade_tables_problems(upgrade_enumeration(), upgrade_declarations())))
        with unittest.mock.patch.dict(r.UPGRADE_STEPS, {"vm": ("UA1", "UA2", "UB1", "UB2", "UC2", "UC1")}):
            self.assertTrue(any("not a 1.x half and a 2.0.0 half" in p
                                for p in r.upgrade_tables_problems(upgrade_enumeration(), upgrade_declarations())))

    def test_the_method_names_are_the_designs(self):
        self.assertEqual([m for _, m in r.UPGRADE_METHODS], [
            "testUA1_legacySchedulesAndShows", "testUA2_upgradedListsCancelsAndRemoves",
            "testUB1_legacySchedulesForTheUpgrade", "testUB2_upgradedLaunchesFromTheLegacyBanner",
            "testUC1_legacyRegistersTheCategoryAndSchedules", "testUC2_upgradedRepliesThroughTheLegacyCategory",
            "testUC2b_upgradedOpensThroughTheLegacyCategory"])
        self.assertEqual(r.SCRIPT_ONLY_CLASSES, (("UpgradeUITests", "Notification"),))
        with self.assertRaises(r.RunnerError):
            r.upgrade_step_key("UD1")

    def test_every_record_name_is_public_and_the_new_codes_are_closed(self):
        for name in r.upgrade_required_checks(r.UPGRADE_GROUPS) + [f"MacLibraryExampleUITests/{k}" for k in UPGRADE_KEYS]:
            self.assertEqual(r.public_record({"test": name, "result": "passed"})["test"], name)
        self.assertEqual(len(r.upgrade_required_checks(r.UPGRADE_GROUPS)), 20)  # 4 + 1 + 3 x 5 (5.5)
        for code in ("NTK-RUNNER:upgradeFireAt", "NTK-RUNNER:upgradeInstall", "NTK-RUNNER:upgradeTables",
                     "NTK-PRECONDITION:upgradeTiming"):
            r.public_record({"test": "MacLibraryExampleUITests#upgradeTables", "result": "failed", "codes": [code]})
        self.assertEqual(r.public_codes("x NTK-PRECONDITION:upgradeTiming y", VOCABULARY), ["NTK-PRECONDITION:upgradeTiming"])
        with self.assertRaises(r.RunnerError):
            r.public_record({"test": "MacLibraryExampleUITests/A-legacy#upgradeCopies", "result": "passed"})

    def test_the_capi_profile_has_no_upgrade_test(self):
        ids, table = upgrade_enumeration(), upgrade_declarations()
        try:
            r.apply_profile("capi")
            self.assertEqual(r.SCRIPT_ONLY_CLASSES, ())
            self.assertNotIn("UpgradeUITests", r.known_classes())
            with self.assertRaises(r.RunnerError):
                r.make_upgrade_plan("vm", ids, table)
        finally:
            r.apply_profile("sample")
        self.assertIn("UpgradeUITests", r.known_classes())


class UpgradePlan(unittest.TestCase):
    """UG-13 (1)-(3): the plan of `upgrade-plan`."""

    def test_the_plan_of_each_vm(self):
        for where, last, other in (("vm", "UC2", "UC2b"), ("vm26", "UC2b", "UC2")):
            plan = upgrade_plan(where)
            self.assertEqual(plan["mode"], "upgrade")
            self.assertEqual([inv["step"] for inv in plan["invocations"]], ["UA1", "UA2", "UB1", "UB2", "UC1", last])
            self.assertEqual([inv["half"] for inv in plan["invocations"]], ["legacy", "upgraded"] * 3)
            self.assertEqual({inv["stage"] for inv in plan["invocations"]}, {"upgrade"})
            self.assertTrue(all(len(inv["onlyTesting"]) == 1 and inv["timeout"] == r.ONE_TEST_TIMEOUT_SECONDS
                                for inv in plan["invocations"]))
            self.assertEqual(plan["unitInvocations"], [])
            self.assertEqual([(r.key_from_enumeration_id(e["id"]), e["reason"]) for e in plan["excluded"]],
                             [(r.upgrade_step_key(other), "osOnly")])
            self.assertEqual(len(plan["required"]), 21)  # the 20 of 5.5 and #fixture
            self.assertNotIn("MacLibraryExampleUITests#buttonCoverage", plan["required"])
            self.assertEqual(plan["legacy"], {"tag": "1.14.0", "commit": "eaa20819c5ca5c3603261f361a7f761e29484e01"})

    def test_one_group(self):
        plan = upgrade_plan("vm", "B")
        self.assertEqual([inv["step"] for inv in plan["invocations"]], ["UB1", "UB2"])
        self.assertEqual(plan["excluded"], [])
        self.assertEqual(len(plan["required"]), 11)  # the 5 of the whole run, the group's 5 and #fixture
        plan = upgrade_plan("vm", "C")
        self.assertEqual([inv["step"] for inv in plan["invocations"]], ["UC1", "UC2"])
        self.assertEqual([e["reason"] for e in plan["excluded"]], ["osOnly"])

    def test_the_plan_refuses(self):
        with self.assertRaises(r.RunnerError):
            upgrade_plan("mac")
        with self.assertRaises(r.RunnerError):
            upgrade_plan("vm", "D")
        with self.assertRaises(r.RunnerError):
            r.make_upgrade_plan("vm", without_upgrade(), declarations())  # the class is not in the enumeration

    def test_the_commands_take_the_plan(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "enumeration.json").write_text(enumeration_json(upgrade_enumeration()))
            (d / "declarations.json").write_text(json.dumps({"schema": 1, "tests": upgrade_declarations()}))
            code, out, _ = run_cli("upgrade-plan", "--where", "vm26", "--enumeration", d / "enumeration.json",
                                   "--declarations", d / "declarations.json", "--plan", d / "plan.json")
            self.assertEqual(code, 0)
            self.assertIn("EXCLUDE UpgradeUITests/testUC2_upgradedRepliesThroughTheLegacyCategory osOnly", out)
            plan = json.loads((d / "plan.json").read_text())
            self.assertEqual(plan["mode"], "upgrade")
            code, out, _ = run_cli("only-testing", "--plan", d / "plan.json", "--index", "5")
            self.assertEqual(out.strip(), "-only-testing:MacLibraryExampleUITests/UpgradeUITests/"
                                          "testUC2b_upgradedOpensThroughTheLegacyCategory()")
            code, out, _ = run_cli("upgrade-check", "--enumeration", d / "enumeration.json",
                                   "--declarations", d / "declarations.json")
            self.assertEqual((code, records_of(out)[0]["result"]), (0, "passed"))
            (d / "enumeration.json").write_text(enumeration_json(without_upgrade()))
            code, out, _ = run_cli("upgrade-check", "--enumeration", d / "enumeration.json",
                                   "--declarations", d / "declarations.json")
            self.assertEqual((code, records_of(out)), (1, [{"test": "MacLibraryExampleUITests#upgradeTables",
                                                            "result": "failed", "kind": "failed",
                                                            "codes": ["NTK-RUNNER:upgradeTables"]}]))
            code, _, _ = run_cli("upgrade-plan", "--where", "vm", "--enumeration", d / "enumeration.json",
                                 "--declarations", d / "declarations.json", "--plan", d / "other.json")
            self.assertNotEqual(code, 0)
            self.assertFalse((d / "other.json").exists())

    def test_not_run_names_only_the_halves_it_is_given(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "plan.json"
            path.write_text(json.dumps(upgrade_plan()))
            code, out, _ = run_cli("not-run", "--plan", path, "--index", "1", "--index", "3", "--kind", "runStopped")
            self.assertEqual(code, 0)
            self.assertEqual([(x["test"], x["kind"]) for x in records_of(out)], [
                ("MacLibraryExampleUITests/UpgradeUITests/testUA2_upgradedListsCancelsAndRemoves", "runStopped"),
                ("MacLibraryExampleUITests/UpgradeUITests/testUB2_upgradedLaunchesFromTheLegacyBanner", "runStopped")])
            code, out, _ = run_cli("not-run", "--plan", path, "--from-index", "4", "--kind", "runStopped")
            self.assertEqual(len(records_of(out)), 2)
            for arguments in (("--from-index", "1", "--index", "1"), (), ("--index", "9")):
                code, out, _ = run_cli("not-run", "--plan", path, *arguments, "--kind", "runStopped")
                self.assertNotEqual(code, 0, arguments)
                self.assertEqual(records_of(out), [], arguments)


class UpgradeVerdict(unittest.TestCase):
    """UG-13 (4)-(5), 6, 6.1, 6.2 and the judging rows of chapter 7."""

    HOSTILE_BASELINE = {"results": {f"MacLibraryExampleUITests/{D1}": "passed"}, "excluded": {}, "seconds": {}}

    def assertFails(self, plan, records, *words, document=None):
        code, out = upgrade_summary(plan, records, document)
        self.assertEqual(code, 1, out)
        self.assertIn("[upgrade] FAIL", out)
        for word in words:
            self.assertIn(word, out)
        return out

    def test_a_run_that_passed_everything_needs_no_button_coverage_and_no_baseline(self):
        for plan in (upgrade_plan("vm"), upgrade_plan("vm26"), upgrade_plan("vm", "A")):
            code, out = upgrade_summary(plan, upgrade_passing_records(plan), baseline=self.HOSTILE_BASELINE)
            self.assertEqual(code, 0, out)
            self.assertIn("[upgrade] PASS", out)
            self.assertNotIn("baseline", out)
            self.assertNotIn("buttonCoverage", out)

    def test_each_way_a_half_can_go_wrong_fails(self):
        plan = upgrade_plan()
        half = plan["invocations"][1]
        key = half["expected"][0]
        other = plan["invocations"][3]["expected"][0]
        passed = case(key + "()", "Passed")
        ways = {
            "Passed but exit 65": dict(exit_code=65),
            "a skip": dict(cases=[case(key + "()", "Skipped", ["Test skipped - NTK-UPGRADE-STEP not this step"])]),
            "zero tests": dict(cases=[]),
            "two results": dict(cases=[passed, case(other + "()", "Passed")]),
            "another name": dict(cases=[case(other + "()", "Passed")]),
            "a time-out": dict(timed_out=True),
            "a failure": dict(cases=[case(key + "()", "Failed", ["NTK-STEP:overlay"])]),
        }
        for way, arguments in ways.items():
            records = [rec for inv in plan["invocations"] if inv is not half for rec in upgrade_half_records(inv)]
            records += upgrade_half_records(half, **arguments)
            records += [r.upgrade_check_record(name, True) for name in plan["required"]]
            self.assertFails(plan, records)
        # Another destination than one arm64 Mac.
        text = json.loads(tests_json([passed]))
        text["devices"] = [{"deviceId": "x", "platform": "iOS", "architecture": "arm64"}]
        records, _ = r.record_invocation(half, json.dumps(text), summary_json([passed]), 0, False, VOCABULARY)
        self.assertTrue(any(x["test"].endswith("#destination") for x in records))
        others = [rec for inv in plan["invocations"] if inv is not half for rec in upgrade_half_records(inv)]
        self.assertFails(plan, others + records + [r.upgrade_check_record(n, True) for n in plan["required"]])

    def test_a_check_that_failed_is_missing_or_is_twice_fails(self):
        plan = upgrade_plan()
        good = upgrade_passing_records(plan)
        for name in plan["required"]:
            failed = [x if x["test"] != name else r.upgrade_check_record(name, False) for x in good]
            self.assertFails(plan, failed, f"FAILED {name}")
            self.assertTrue(r.upgrade_summary_problems(plan, [x for x in good if x["test"] != name]), name)
            self.assertTrue(r.upgrade_summary_problems(plan, good + [r.upgrade_check_record(name, True)]), name)
        self.assertFails(plan, [x for x in good if x["test"] != "MacLibraryExampleUITests/B/upgraded#upgradeCopies"],
                         "no MacLibraryExampleUITests/B/upgraded#upgradeCopies record")

    def test_a_late_half_is_named_apart_and_fails(self):
        plan = upgrade_plan()
        half = plan["invocations"][1]
        key = half["expected"][0]
        late = upgrade_half_records(half, cases=[case(key + "()", "Skipped",
                                                      ["Test skipped - NTK-PRECONDITION:upgradeTiming fireAt"])])
        self.assertEqual(late[0]["codes"], ["NTK-PRECONDITION:upgradeTiming"])
        records = [x for x in upgrade_passing_records(plan) if x["test"] != f"MacLibraryExampleUITests/{key}"] + late
        self.assertFails(plan, records, "LATE (upgradeTiming")

    def test_halves_not_run_fail(self):
        plan = upgrade_plan()
        legacy, upgraded = plan["invocations"][2], plan["invocations"][3]
        records = [x for x in upgrade_passing_records(plan)
                   if x["test"] not in (f"MacLibraryExampleUITests/{legacy['name']}", f"MacLibraryExampleUITests/{upgraded['name']}")]
        records += upgrade_half_records(legacy, cases=[case(legacy["name"] + "()", "Failed", ["NTK-STEP:overlay"])])
        records += r.not_run_records([upgraded], "runStopped")
        out = self.assertFails(plan, records, "NOT RUN (runStopped)")
        self.assertNotIn("ran although", out)
        self.assertIn("group B: FAIL", out)
        self.assertIn("group A: PASS", out)

    def test_a_half_that_6_1_stops_but_that_ran_is_named(self):
        plan = upgrade_plan()
        legacy = plan["invocations"][0]
        records = [x for x in upgrade_passing_records(plan) if x["test"] != f"MacLibraryExampleUITests/{legacy['name']}"]
        records += upgrade_half_records(legacy, cases=[case(legacy["name"] + "()", "Failed")])
        self.assertTrue(any("testUA2" in p and "ran although" in p for p in r.upgrade_flow_problems(plan, records)))
        for check in ("MacLibraryExampleUITests#upgradeXctestrun", "MacLibraryExampleUITests/C#upgradeReset"):
            records = [x if x["test"] != check else r.upgrade_check_record(check, False) for x in upgrade_passing_records(plan)]
            self.assertTrue(any("ran although" in p for p in r.upgrade_flow_problems(plan, records)), check)
        name = "MacLibraryExampleUITests/A/upgraded#upgradeFramework"
        records = [x if x["test"] != name else r.upgrade_check_record(name, False, "NTK-RUNNER:upgradeInstall")
                   for x in upgrade_passing_records(plan)]
        self.assertEqual([p for p in r.upgrade_flow_problems(plan, records)],
                         ["MacLibraryExampleUITests/UpgradeUITests/testUA2_upgradedListsCancelsAndRemoves ran although 6.1 stops it"])
        # A mismatch of UX-4 alone (placed, the wrong framework) stops nothing: the half runs (UG-19).
        records = [x if x["test"] != name else r.upgrade_check_record(name, False) for x in upgrade_passing_records(plan)]
        self.assertEqual(r.upgrade_flow_problems(plan, records), [])
        self.assertIn("group A: FAIL", self.assertFails(plan, records))

    def test_a_run_stopped_by_a_check_of_the_whole_run_needs_no_later_check(self):
        plan = upgrade_plan()
        records = [r.upgrade_check_record("MacLibraryExampleUITests#upgradeTag", True),
                   r.upgrade_check_record("MacLibraryExampleUITests#upgradeLegacyTree", False),
                   r.upgrade_check_record("MacLibraryExampleUITests#upgradeRestore", True)]
        records += r.not_run_records(plan["invocations"], "runStopped")
        problems = r.upgrade_summary_problems(plan, records)
        self.assertEqual(problems, [])
        self.assertFails(plan, records, "FAILED MacLibraryExampleUITests#upgradeLegacyTree")
        # Without the runStopped records, every missing check is named.
        self.assertTrue(any("upgradeReset" in p for p in r.upgrade_summary_problems(plan, records[:3])))
        # The restore is needed even then (6.1: upgrade-restore and finish run).
        self.assertTrue(any("upgradeRestore" in p for p in r.upgrade_summary_problems(plan, records[:2] + records[3:])))

    def test_normal_tests_are_not_in_scope_and_strangers_are_problems(self):
        plan = upgrade_plan()
        good = upgrade_passing_records(plan)
        for stranger in ({"test": f"MacLibraryExampleUITests/{D1}", "result": "passed", "kind": "passed"},
                         {"test": "MacLibraryExampleUITests#buttonCoverage", "result": "passed", "kind": "passed"},
                         {"test": "MacLibraryExampleUITests/D/legacy#upgradeCopies", "result": "passed", "kind": "passed"},
                         {"test": "MacLibraryTests#noResult", "result": "passed", "kind": "passed"}):
            self.assertFails(plan, good + [stranger], "outside the plan")
        # A runner record of a planned half is a failure, not a stranger.
        timeout = {"test": "MacLibraryExampleUITests/UpgradeUITests/testUA1_legacySchedulesAndShows#timeout",
                   "result": "failed", "kind": "failed", "codes": ["NTK-RUNNER:timeout"]}
        self.assertEqual(r.upgrade_summary_problems(plan, good + [timeout]), [])
        self.assertFails(plan, good + [timeout])

    def test_the_summary_keeps_no_baseline_and_wants_upgrade_json(self):
        plan = upgrade_plan()
        good = upgrade_passing_records(plan)
        code, out = upgrade_summary(plan, good, extra=("--save-baseline",))
        self.assertEqual(code, 1)
        self.assertIn("keeps no baseline", out)
        self.assertFails(plan, good, "no upgrade.json", document=False)
        document = upgrade_document_of(plan)
        document["groups"][1]["halves"][1]["runningMark"] = "copy=ffffffffffff"
        self.assertFails(plan, good, "the running copy is not the placed one", document=document)
        document = upgrade_document_of(plan)
        document["groups"] = document["groups"][:2]
        self.assertFails(plan, good, "upgrade.json has no C/legacy", document=document)
        self.assertFails(plan, [], "no record of")

    def test_two_records_of_a_half_fail(self):
        plan = upgrade_plan()
        good = upgrade_passing_records(plan)
        self.assertFails(plan, good + upgrade_half_records(plan["invocations"][0]), "more than one record")


def fake_xctestrun(extra_environment=None):
    """An xctestrun of the shape the copies expect (the names are UPGRADE_XCTESTRUN_KEYS'; UQ-2 checks them)."""
    root, debug = "__TESTROOT__", "__TESTROOT__/Debug"
    environment = {key: debug for key in r.UPGRADE_XCTESTRUN_KEYS["searchKeys"]}
    environment.update({"NSUnbufferedIO": "YES"}, **(extra_environment or {}))
    return plistlib.dumps({
        "__xctestrun_metadata__": {"FormatVersion": 2},
        "TestConfigurations": [{"Name": "Test Scheme Action", "TestTargets": [
            {"BlueprintName": "MacLibraryExampleUITests",
             "TestHostPath": f"{debug}/MacLibraryExampleUITests-Runner.app",
             "TestBundlePath": "__TESTHOST__/Contents/PlugIns/MacLibraryExampleUITests.xctest",
             "UITargetAppPath": f"{debug}/MacLibraryExample.app",
             "DependentProductPaths": [f"{debug}/MacLibrary.framework", f"{debug}/MacLibraryExample.app",
                                       f"{debug}/MacLibraryExampleUITests-Runner.app"],
             "UITargetAppEnvironmentVariables": environment,
             "TestingEnvironmentVariables": {"DYLD_FRAMEWORK_PATH": debug, "DYLD_LIBRARY_PATH": debug},
             "EnvironmentVariables": {"OS_ACTIVITY_DT_MODE": "YES"}, "IsUITestBundle": True},
            {"BlueprintName": "MacLibraryExampleTests", "TestHostPath": f"{debug}/MacLibraryExample.app",
             "TestBundlePath": "__TESTHOST__/Contents/PlugIns/MacLibraryExampleTests.xctest",
             "DependentProductPaths": [f"{debug}/MacLibraryExample.app"]}]}],
        "Root": root})


class UpgradeXctestrun(unittest.TestCase):
    """UG-4, UG-5 (1), UX-3: the two copies and their check."""

    def copies(self, source=None):
        return r.upgrade_xctestrun_copies(source or fake_xctestrun(), UPGRADE_TEST_ROOT, UPGRADE_PLACE, UPGRADE_LEGACY,
                                          UPGRADE_CURRENT)

    @staticmethod
    def ui(data):
        return plistlib.loads(data)["TestConfigurations"][0]["TestTargets"][0]

    def test_the_copies_change_only_the_app_and_its_search_paths(self):
        copies, problems = self.copies()
        self.assertEqual(problems, [])
        for half, search in (("legacy", UPGRADE_LEGACY), ("upgraded", UPGRADE_CURRENT)):
            ui = self.ui(copies[half])
            self.assertEqual(ui["UITargetAppPath"], UPGRADE_PLACE)
            self.assertEqual([p for p in ui["DependentProductPaths"] if p.endswith("/MacLibraryExample.app")], [UPGRADE_PLACE])
            self.assertTrue(all(ui["UITargetAppEnvironmentVariables"][k] == search
                                for k in r.UPGRADE_XCTESTRUN_KEYS["searchKeys"]))
            # The runner, its bundle and the runner's own search paths stay in the current build in both (v3.1).
            self.assertEqual(ui["TestHostPath"], UPGRADE_CURRENT + "/MacLibraryExampleUITests-Runner.app")
            self.assertEqual(ui["TestingEnvironmentVariables"]["DYLD_FRAMEWORK_PATH"], UPGRADE_CURRENT)
            self.assertNotIn(b"__TESTROOT__", copies[half])
        unit = plistlib.loads(copies["legacy"])["TestConfigurations"][0]["TestTargets"][1]
        self.assertEqual(unit["TestHostPath"], UPGRADE_CURRENT + "/MacLibraryExample.app")  # not the UI test target

    def test_a_search_path_left_as_it_was_is_a_problem(self):
        source = fake_xctestrun()
        copy = plistlib.loads(r.upgrade_xctestrun(source, UPGRADE_TEST_ROOT, UPGRADE_PLACE, UPGRADE_LEGACY))
        copy["TestConfigurations"][0]["TestTargets"][0]["UITargetAppEnvironmentVariables"]["DYLD_FRAMEWORK_PATH"] = UPGRADE_CURRENT
        problems = r.upgrade_xctestrun_problems(source, plistlib.dumps(copy), UPGRADE_TEST_ROOT, UPGRADE_PLACE,
                                                UPGRADE_LEGACY)
        self.assertEqual(problems, ["DYLD_FRAMEWORK_PATH is not the half's build (a search path left as it was?)"])
        # A copy that set the app and forgot every search path.
        copy = plistlib.loads(r.upgrade_xctestrun(source, UPGRADE_TEST_ROOT, UPGRADE_PLACE, UPGRADE_CURRENT))
        problems = r.upgrade_xctestrun_problems(source, plistlib.dumps(copy), UPGRADE_TEST_ROOT, UPGRADE_PLACE,
                                                UPGRADE_LEGACY)
        self.assertEqual(len(problems), len(r.UPGRADE_XCTESTRUN_KEYS["searchKeys"]))
        # The whole pair with the same build on both sides (6.2).
        _, problems = r.upgrade_xctestrun_copies(source, UPGRADE_TEST_ROOT, UPGRADE_PLACE, UPGRADE_CURRENT, UPGRADE_CURRENT)
        self.assertIn("the 1.x half searches the current build", problems)
        self.assertIn("both halves search the same build", problems)

    def test_another_search_path_of_the_app_that_names_the_current_build_is_a_problem(self):
        source = fake_xctestrun({"DYLD_INSERT_LIBRARIES": "__TESTROOT__/Debug/libX.dylib"})
        copies, problems = self.copies(source)
        self.assertEqual(problems, ["legacy: DYLD_INSERT_LIBRARIES still names the current build"])

    def test_any_other_change_is_a_problem(self):
        source = fake_xctestrun()
        good = r.upgrade_xctestrun(source, UPGRADE_TEST_ROOT, UPGRADE_PLACE, UPGRADE_LEGACY)

        def broken(change):
            data = plistlib.loads(good)
            change(data, data["TestConfigurations"][0]["TestTargets"][0])
            return r.upgrade_xctestrun_problems(source, plistlib.dumps(data), UPGRADE_TEST_ROOT, UPGRADE_PLACE,
                                                UPGRADE_LEGACY)

        def runner_in_legacy(data, ui):
            ui["TestHostPath"] = UPGRADE_LEGACY + "/MacLibraryExampleUITests-Runner.app"

        def app_elsewhere(data, ui):
            ui["UITargetAppPath"] = UPGRADE_LEGACY + "/MacLibraryExample.app"

        def two_apps(data, ui):
            ui["DependentProductPaths"].append(UPGRADE_CURRENT + "/MacLibraryExample.app")

        def framework_dropped(data, ui):
            ui["DependentProductPaths"] = [p for p in ui["DependentProductPaths"] if "MacLibrary.framework" not in p]

        def runner_environment(data, ui):
            ui["TestingEnvironmentVariables"]["DYLD_FRAMEWORK_PATH"] = UPGRADE_LEGACY

        def unit_target(data, ui):
            data["TestConfigurations"][0]["TestTargets"][1]["TestHostPath"] = UPGRADE_PLACE

        def left_unexpanded(data, ui):
            ui["EnvironmentVariables"]["X"] = "__TESTROOT__/Debug"

        def no_environment(data, ui):
            del ui["UITargetAppEnvironmentVariables"]

        for change, word in ((runner_in_legacy, "TestHostPath"), (app_elsewhere, "UITargetAppPath is not the place"),
                             (two_apps, "not hold exactly the place"), (framework_dropped, "changed more than the app"),
                             (runner_environment, "TestingEnvironmentVariables.DYLD_FRAMEWORK_PATH"),
                             (unit_target, "TestTargets.1.TestHostPath"), (left_unexpanded, "still holds __TESTROOT__"),
                             (no_environment, "no UITargetAppEnvironmentVariables")):
            problems = broken(change)
            self.assertTrue(any(word in p for p in problems), (change.__name__, problems))
        self.assertEqual(r.upgrade_xctestrun_problems(source, b"not a plist", UPGRADE_TEST_ROOT, UPGRADE_PLACE,
                                                      UPGRADE_LEGACY),
                         ["the xctestrun or its copy cannot be read as a property list"])
        two = plistlib.loads(source)
        two["TestConfigurations"][0]["TestTargets"].append(dict(two["TestConfigurations"][0]["TestTargets"][0]))
        with self.assertRaises(r.RunnerError):
            r.upgrade_xctestrun(plistlib.dumps(two), UPGRADE_TEST_ROOT, UPGRADE_PLACE, UPGRADE_LEGACY)

    def test_the_command_writes_both_copies_only_when_they_pass_and_shows_no_place(self):
        with tempfile.TemporaryDirectory(prefix="Jane Doe (private) ") as d:
            d = pathlib.Path(d)
            products = d / "dd-ui" / "Build" / "Products"
            products.mkdir(parents=True)
            source = products / "MacLibraryExample_macosx.xctestrun"
            source.write_bytes(fake_xctestrun())
            (d / "upgrade").mkdir()
            arguments = ["upgrade-xctestrun", "--source", source, "--place", d / "install" / "MacLibraryExample.app",
                         "--legacy-products", d / "dd-legacy" / "Build" / "Products" / "Debug",
                         "--upgraded-products", products / "Debug"]
            code, out, err = run_cli(*arguments, "--out-dir", d / "upgrade")
            self.assertEqual(code, 0, err)
            self.assertEqual(records_of(out), [{"test": "MacLibraryExampleUITests#upgradeXctestrun", "result": "passed",
                                                "kind": "passed", "codes": []}])
            self.assertEqual(sorted(p.name for p in (d / "upgrade").iterdir()), ["legacy.xctestrun", "upgraded.xctestrun"])
            legacy = plistlib.loads((d / "upgrade" / "legacy.xctestrun").read_bytes())
            self.assertEqual(legacy["TestConfigurations"][0]["TestTargets"][0]["TestHostPath"],
                             str(products.resolve() / "Debug" / "MacLibraryExampleUITests-Runner.app"))
            # Next to the original: refused, nothing written, the one xctestrun of Build/Products kept.
            code, out, err = run_cli(*arguments, "--out-dir", products)
            self.assertEqual(code, 1)
            self.assertEqual(records_of(out)[0]["result"], "failed")
            self.assertEqual([p.name for p in products.glob("*.xctestrun")], [source.name])
            # The 1.x half searching the current build: refused.
            (d / "again").mkdir()
            code, out, err = run_cli(*arguments[:5], "--legacy-products", products / "Debug", *arguments[7:],
                                     "--out-dir", d / "again")
            self.assertEqual(code, 1)
            self.assertEqual(list((d / "again").iterdir()), [])
            for shown in (out, err):
                for fragment in ("Jane", "Doe", "private", "Traceback"):
                    self.assertNotIn(fragment, shown)


class UpgradeTreeHash(unittest.TestCase):
    """UG-2, UX-2: `legacy-tree-hash` from git archive and `upgrade-tree-hash` of the unpacked folder."""

    def repository(self, d):
        repo = pathlib.Path(d) / "repo"
        (repo / "mac" / "sub").mkdir(parents=True)
        (repo / "mac" / "a.txt").write_text("a\n")
        (repo / "mac" / "sub" / "run.sh").write_text("#!/bin/sh\n")
        os.chmod(repo / "mac" / "sub" / "run.sh", 0o755)
        os.symlink("a.txt", repo / "mac" / "link")
        (repo / "other.txt").write_text("not handed over\n")
        git(repo, "init", "-q")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "x")
        return repo

    @staticmethod
    def unpack(repo, into):
        archive = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", "HEAD", "mac"], capture_output=True,
                                 check=True).stdout
        into.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            try:
                tar.extractall(into, filter="tar")
            except TypeError:  # an older Python without extraction filters
                tar.extractall(into)
        return archive

    def test_the_same_tree_gives_the_same_hash_and_one_byte_another(self):
        with tempfile.TemporaryDirectory() as d:
            repo = self.repository(d)
            folder = pathlib.Path(d) / "legacy"
            archive = self.unpack(repo, folder)
            expected = r.legacy_tree_hash(repo, "HEAD")
            self.assertEqual(r.archive_tree_hash(archive), expected)
            self.assertEqual(r.folder_tree_hash(folder), expected)

            def differs(change, undo):
                change()
                try:
                    self.assertNotEqual(r.folder_tree_hash(folder), expected, change.__name__)
                finally:
                    undo()
                self.assertEqual(r.folder_tree_hash(folder), expected)

            a = folder / "mac" / "a.txt"
            script = folder / "mac" / "sub" / "run.sh"
            link = folder / "mac" / "link"

            def one_byte():
                a.write_text("b\n")

            def exec_bit():
                os.chmod(script, 0o644)

            def link_target():
                link.unlink()
                os.symlink("sub/run.sh", link)

            def link_as_file():
                link.unlink()
                link.write_text("a.txt")

            def renamed():
                a.rename(folder / "mac" / "renamed.txt")

            def added():
                (folder / "mac" / "new.txt").write_text("")

            def restore_link():
                link.unlink()
                os.symlink("a.txt", link)

            differs(one_byte, lambda: a.write_text("a\n"))
            differs(exec_bit, lambda: os.chmod(script, 0o755))
            differs(link_target, restore_link)
            differs(link_as_file, restore_link)
            differs(renamed, lambda: (folder / "mac" / "renamed.txt").rename(a))
            differs(added, lambda: (folder / "mac" / "new.txt").unlink())
            self.assertNotEqual(r.legacy_tree_hash(repo, "HEAD", "other.txt"), expected)

    def test_the_commands(self):
        with tempfile.TemporaryDirectory(prefix="Jane Doe ") as d:
            repo = self.repository(d)
            folder = pathlib.Path(d) / "legacy"
            self.unpack(repo, folder)
            code, out, _ = run_cli("legacy-tree-hash", "--repo", repo, "--commit", "HEAD")
            expected = out.strip()
            self.assertEqual((code, expected), (0, r.folder_tree_hash(folder)))
            code, out, _ = run_cli("upgrade-tree-hash", folder, "--expected", expected)
            self.assertEqual((code, records_of(out)[0]["test"], records_of(out)[0]["result"]),
                             (0, "MacLibraryExampleUITests#upgradeLegacyTree", "passed"))
            (folder / "mac" / "a.txt").write_text("changed\n")
            code, out, err = run_cli("upgrade-tree-hash", folder, "--expected", expected)
            self.assertEqual((code, records_of(out)[0]["result"]), (1, "failed"))
            self.assertNotIn("Jane", out + err)
            code, _, err = run_cli("legacy-tree-hash", "--repo", repo, "--commit", "0" * 40)
            self.assertNotEqual(code, 0)
            self.assertNotIn("Jane", err)

    def test_the_tag_must_name_the_fixed_commit(self):
        with tempfile.TemporaryDirectory() as d:
            repo = self.repository(d)
            code, out, _ = run_cli("upgrade-tag", "--repo", repo)
            self.assertEqual((code, records_of(out)[0]["result"]), (1, "failed"))  # no tag
            git(repo, "tag", "1.14.0")
            head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            code, out, _ = run_cli("upgrade-tag", "--repo", repo)
            self.assertEqual((code, records_of(out)[0]["result"]), (1, "failed"))  # another commit
            with unittest.mock.patch.object(r, "LEGACY_COMMIT", head):
                code, out, _ = run_cli("upgrade-tag", "--repo", repo)
            self.assertEqual((code, records_of(out)), (0, [{"test": "MacLibraryExampleUITests#upgradeTag",
                                                            "result": "passed", "kind": "passed", "codes": []}]))

    def test_paths_that_are_not_plain_stop(self):
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w") as tar:
            info = tarfile.TarInfo("mac/../escape.txt")
            info.size = 1
            tar.addfile(info, io.BytesIO(b"x"))
        with self.assertRaises(r.RunnerError):
            r.archive_tree_hash(buffer.getvalue())


class UpgradeLog(unittest.TestCase):
    """UG-6 and UG-5 (5): the fireAt and copy lines of a half's log, and `upgrade-half-log`."""

    STARTED = 1765000000  # the half's start; the press is in the half, the fire the next minute's 0 second
    FIRE_AT = 1765000020

    def test_exactly_one_line_of_its_form_within_the_window(self):
        line = f"NTK-UPGRADE-FIRE-AT {self.FIRE_AT}"
        self.assertEqual(r.upgrade_fire_at(f"Test Case started\n  {line}  \nTest Case passed\n", self.STARTED,
                                           self.STARTED + 30), (self.FIRE_AT, None))
        refused = {
            "no line": "Test Case passed\n",
            "two lines": f"{line}\n{line}\n",
            "two values": f"{line}\nNTK-UPGRADE-FIRE-AT {self.FIRE_AT + 60}\n",
            "nine digits": "NTK-UPGRADE-FIRE-AT 176500002\n",
            "a word after it": f"{line} later\n",
            "a word before it": f"at {line}\n",
            "no space": f"NTK-UPGRADE-FIRE-AT{self.FIRE_AT}\n",
            "not the 0 second": f"NTK-UPGRADE-FIRE-AT {self.FIRE_AT + 1}\n",
            "before the half": f"NTK-UPGRADE-FIRE-AT {self.FIRE_AT - 60}\n",
            "more than 60 seconds after the half": f"NTK-UPGRADE-FIRE-AT {self.FIRE_AT + 120}\n",
        }
        for why, text in refused.items():
            value, reason = r.upgrade_fire_at(text, self.STARTED, self.STARTED + 30)
            self.assertIsNone(value, why)
            self.assertTrue(reason, why)
        # The last second of the window passes, the next does not.
        self.assertEqual(r.upgrade_fire_at(f"NTK-UPGRADE-FIRE-AT {self.FIRE_AT}\n", self.STARTED, self.FIRE_AT - 60)[0],
                         self.FIRE_AT)
        self.assertIsNone(r.upgrade_fire_at(f"NTK-UPGRADE-FIRE-AT {self.FIRE_AT}\n", self.STARTED, self.FIRE_AT - 61)[0])

    def test_the_copy_line(self):
        self.assertEqual(r.upgrade_running_mark(f"x\nNTK-UPGRADE-COPY {UPGRADE_MARK}\n"), UPGRADE_MARK)
        for text in ("", f"NTK-UPGRADE-COPY {UPGRADE_MARK}\nNTK-UPGRADE-COPY {UPGRADE_MARK}\n",
                     "NTK-UPGRADE-COPY copy=0123\n", "NTK-UPGRADE-COPY /private/var/x\n",
                     f"NTK-UPGRADE-COPY {UPGRADE_MARK} /private/var/x\n"):
            self.assertIsNone(r.upgrade_running_mark(text), text)

    def test_the_half_log_command(self):
        plan = upgrade_plan()
        with tempfile.TemporaryDirectory(prefix="Jane Doe ") as d:
            d = pathlib.Path(d)
            (d / "plan.json").write_text(json.dumps(plan))
            records = upgrade_half_records(plan["invocations"][0])
            (d / "records.jsonl").write_text("".join(json.dumps(x) + "\n" for x in records))
            (d / "good.log").write_text(f"NTK-UPGRADE-COPY {UPGRADE_MARK}\nNTK-UPGRADE-FIRE-AT {self.FIRE_AT}\n")
            (d / "bad.log").write_text(f"NTK-UPGRADE-COPY {UPGRADE_MARK}\n")
            base = ["upgrade-half-log", "--plan", d / "plan.json", "--records", d / "records.jsonl",
                    "--facts", d / "facts.jsonl", "--started", self.STARTED, "--ended", self.STARTED + 30]
            code, out, _ = run_cli(*base, "--index", 0, "--log", d / "good.log", "--fire-at-out", d / "fire-at")
            self.assertEqual((code, records_of(out)), (0, records))
            self.assertEqual((d / "fire-at").read_text(), f"{self.FIRE_AT}\n")
            code, out, err = run_cli(*base, "--index", 0, "--log", d / "bad.log", "--fire-at-out", d / "fire-at-2")
            self.assertEqual(code, 1)
            self.assertEqual(records_of(out), [dict(records[0], result="failed", kind="failed",
                                                    codes=["NTK-RUNNER:upgradeFireAt"])])
            self.assertFalse((d / "fire-at-2").exists())
            self.assertIn("NTK-RUNNER:upgradeFireAt", err)
            self.assertNotIn("Jane", out + err)
            # A 2.0.0 half: its records as they were, its running copy only.
            upgraded = upgrade_half_records(plan["invocations"][1])
            (d / "records.jsonl").write_text("".join(json.dumps(x) + "\n" for x in upgraded))
            code, out, _ = run_cli("upgrade-half-log", "--plan", d / "plan.json", "--records", d / "records.jsonl",
                                   "--facts", d / "facts.jsonl", "--index", 1, "--log", d / "missing.log")
            self.assertEqual((code, records_of(out)), (0, upgraded))
            facts = [json.loads(line) for line in (d / "facts.jsonl").read_text().splitlines()]
            self.assertEqual(facts, [{"group": "A", "half": "legacy", "runningMark": UPGRADE_MARK}] * 2 +
                             [{"group": "A", "half": "upgraded", "runningMark": None}])

    def test_a_half_without_its_test_record_keeps_its_runner_records(self):
        plan = upgrade_plan()
        runner = [{"test": "MacLibraryExampleUITests/UpgradeUITests/testUA1_legacySchedulesAndShows#noResult",
                   "result": "failed", "kind": "failed", "codes": ["NTK-RUNNER:noResult"]}]
        self.assertEqual(r.upgrade_fire_at_failed(runner, plan["invocations"][0]["name"]), runner)


def lsdump(entries):
    """An `lsregister -dump` of (path, bundle id) entries, in the form of LSDUMP."""
    separator = "\n" + "-" * 64 + "\n"
    return separator.join(f"bundle id:   {n}\npath:        {path} (0x{n})\nidentifier:  {ident}"
                          for n, (path, ident) in enumerate(entries, 1)) + "\n"


UPGRADE_DUMP_ENTRIES = [
    (UPGRADE_PLACE, r.SAMPLE_BUNDLE_ID),
    (UPGRADE_PLACE, r.SAMPLE_BUNDLE_ID),  # the same copy twice
    (UPGRADE_RUN + "/dd-ui/Build/Products/Debug/MacLibraryExample.app", r.SAMPLE_BUNDLE_ID),
    ("/private/var/folders/T/ntk-test-mac.old/install/MacLibraryExample.app", r.SAMPLE_BUNDLE_ID),
    (UPGRADE_RUN + "/dd-ui/Build/Products/Debug/MacLibraryExampleUITests-Runner.app", r.RUNNER_BUNDLE_ID),
]
LSDUMP_UPGRADE = lsdump(UPGRADE_DUMP_ENTRIES)


class UpgradeCopiesAndFramework(unittest.TestCase):
    """UX-5 (`upgrade_copies`, inside the run folder and outside it) and UX-4 (the placed app's framework)."""

    def test_copies_inside_and_outside_the_run_folder(self):
        copies = r.upgrade_copies(LSDUMP_UPGRADE, r.SAMPLE_BUNDLE_ID, UPGRADE_PLACE, UPGRADE_RUN)
        self.assertEqual([c["where"] for c in copies], ["place", "runFolder", "outside"])
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{12}", c["mark"]) for c in copies))
        self.assertFalse(r.upgrade_copies_passed(copies))
        only = lsdump([UPGRADE_DUMP_ENTRIES[0], UPGRADE_DUMP_ENTRIES[4]])
        copies = r.upgrade_copies(only, r.SAMPLE_BUNDLE_ID, UPGRADE_PLACE, UPGRADE_RUN)
        self.assertEqual(copies, [{"mark": r.copy_mark(UPGRADE_PLACE)[len("copy="):], "where": "place"}])
        self.assertTrue(r.upgrade_copies_passed(copies))
        # The normal run's count leaves the run folder out; this one does not (the DerivedData of the run is in it).
        self.assertEqual(len(r.lsregister_copies(LSDUMP_UPGRADE, (r.SAMPLE_BUNDLE_ID,), UPGRADE_RUN, "", "")), 1)
        self.assertFalse(r.upgrade_copies_passed([]))
        self.assertFalse(r.upgrade_copies_passed([{"mark": "0" * 12, "where": "outside"}]))
        self.assertFalse(r.upgrade_copies_passed([{"mark": "0" * 12, "where": "runFolder"}]))

    def test_the_registered_copies_at_or_under_a_root(self):
        """A3: what an upgrade run's unregistering checks (the place, or a whole run folder), either profile's ids."""
        ids = {r.SAMPLE_BUNDLE_ID, r.RUNNER_BUNDLE_ID}
        self.assertEqual(r.registered_under(LSDUMP_UPGRADE, ids, UPGRADE_PLACE), [UPGRADE_PLACE])
        self.assertEqual(r.registered_under(LSDUMP_UPGRADE, ids, UPGRADE_RUN),
                         [UPGRADE_PLACE, UPGRADE_RUN + "/dd-ui/Build/Products/Debug/MacLibraryExample.app",
                          UPGRADE_RUN + "/dd-ui/Build/Products/Debug/MacLibraryExampleUITests-Runner.app"])
        self.assertEqual(r.registered_under(LSDUMP_UPGRADE, {r.SAMPLE_BUNDLE_ID}, UPGRADE_RUN + "/dd-ui"),
                         [UPGRADE_RUN + "/dd-ui/Build/Products/Debug/MacLibraryExample.app"])
        # A folder whose name only begins like the root is not under it.
        self.assertEqual(r.registered_under(LSDUMP_UPGRADE, ids, UPGRADE_RUN[:-1]), [])
        self.assertEqual(r.registered_under(LSDUMP_UPGRADE, ids, "/private/var/folders/T/ntk-test-mac.old"),
                         ["/private/var/folders/T/ntk-test-mac.old/install/MacLibraryExample.app"])
        with tempfile.TemporaryDirectory() as d:
            dump = pathlib.Path(d) / "dump.txt"
            capi = lsdump([(UPGRADE_RUN + "/dd-ui/X.app", r.CAPI_PROFILE["SAMPLE_BUNDLE_ID"]),
                           (UPGRADE_RUN + "/dd-ui/Y.app", "com.apple.other")])
            dump.write_text(LSDUMP_UPGRADE + "-" * 64 + "\n" + capi)
            self.assertEqual(run_cli("registered-under", "--dump", dump, "--root", UPGRADE_RUN), (0, "4\n", ""))
            code, out, _ = run_cli("registered-under", "--dump", dump, "--root", UPGRADE_PLACE, "--paths")
            self.assertEqual((code, out), (0, UPGRADE_PLACE + "\n"))
            self.assertEqual(run_cli("registered-under", "--dump", dump, "--root", "relative")[0], 1)

    def test_the_copies_command(self):
        with tempfile.TemporaryDirectory(prefix="Jane Doe ") as d:
            d = pathlib.Path(d)
            (d / "dump.txt").write_text(LSDUMP_UPGRADE)
            code, out, err = run_cli("upgrade-copies", "--group", "B", "--half", "upgraded", "--dump", d / "dump.txt",
                                     "--place", UPGRADE_PLACE, "--run-root", UPGRADE_RUN, "--facts", d / "facts.jsonl")
            self.assertEqual((code, records_of(out)), (1, [{"test": "MacLibraryExampleUITests/B/upgraded#upgradeCopies",
                                                            "result": "failed", "kind": "failed", "codes": []}]))
            self.assertNotIn("/", err)  # marks only
            fact = json.loads((d / "facts.jsonl").read_text())
            self.assertEqual(fact, {"group": "B", "half": "upgraded", "installedMark": r.copy_mark(UPGRADE_PLACE),
                                    "registeredCopies": 3, "registeredOnlyAtPlace": False})

    def test_the_declared_version_in_a_vm_run_folder(self):
        # The VM runs the runner from <run>/runner/ with the tree in <run>/src/mac/ (vm_prepare): loading it there
        # reads that tree's version, and without the header it still loads (the upgraded half then cannot match).
        import importlib.util
        header = ROOT / "mac" / "MacLibraryCApi" / "include" / "NativeToolkitC" / "Common.h"

        def load(runner):
            spec = importlib.util.spec_from_file_location("mac_ui_runner_in_a_vm", runner)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module.UPGRADE_FRAMEWORKS["upgraded"][1]

        with tempfile.TemporaryDirectory() as folder:
            run = pathlib.Path(folder)
            (run / "runner").mkdir()
            runner = run / "runner" / "mac_ui_runner.py"
            runner.write_bytes((ROOT / "scripts" / "mac" / "mac_ui_runner.py").read_bytes())
            self.assertIsNone(load(runner))
            include = run / "src" / "mac" / "MacLibraryCApi" / "include" / "NativeToolkitC"
            include.mkdir(parents=True)
            include.joinpath("Common.h").write_text(header.read_text(encoding="utf-8"), encoding="utf-8")
            self.assertEqual(load(runner), r.UPGRADE_FRAMEWORKS["upgraded"][1])

    def test_the_framework_of_each_half(self):
        legacy = {"CFBundleIdentifier": "mac.library.MacLibrary.MacLibrary", "CFBundleShortVersionString": "1.3.0"}
        current = {"CFBundleIdentifier": "com.jonghyunkim.nativetoolkit.MacLibrary",
                   "CFBundleShortVersionString": r.UPGRADE_FRAMEWORKS["upgraded"][1]}
        self.assertEqual(r.upgrade_framework_facts("legacy", legacy), (True, legacy["CFBundleIdentifier"], "1.3.0"))
        self.assertEqual(r.upgrade_framework_facts("upgraded", current)[0], True)
        self.assertEqual(r.upgrade_framework_facts("legacy", current)[0], False)  # UM-1: 2.x in the 1.x half
        self.assertEqual(r.upgrade_framework_facts("upgraded", legacy)[0], False)  # UM-2: still 1.x
        self.assertEqual(r.upgrade_framework_facts("legacy", None), (False, None, None))
        # A value outside upgrade.json's vocabulary is never kept.
        self.assertEqual(r.upgrade_framework_facts("legacy", {"CFBundleIdentifier": "/private/var/x",
                                                              "CFBundleShortVersionString": "9"}), (False, None, None))

    def test_the_framework_command(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            app = d / "install" / "MacLibraryExample.app"
            plist = app / r.UPGRADE_FRAMEWORK_PLIST
            plist.parent.mkdir(parents=True)
            plist.write_bytes(plistlib.dumps({"CFBundleIdentifier": "mac.library.MacLibrary.MacLibrary",
                                              "CFBundleShortVersionString": "1.3.0"}))
            name = "MacLibraryExampleUITests/A/legacy#upgradeFramework"
            code, out, _ = run_cli("upgrade-framework", "--group", "A", "--half", "legacy", "--app", app,
                                   "--facts", d / "facts.jsonl")
            self.assertEqual((code, records_of(out)), (0, [{"test": name, "result": "passed", "kind": "passed", "codes": []}]))
            code, out, _ = run_cli("upgrade-framework", "--group", "A", "--half", "upgraded", "--app", app)
            self.assertEqual((code, records_of(out)[0]["result"]), (1, "failed"))
            code, out, _ = run_cli("upgrade-framework", "--group", "A", "--half", "upgraded", "--app", d / "missing.app")
            self.assertEqual((code, records_of(out)[0]["codes"]), (1, []))
            code, out, _ = run_cli("upgrade-framework", "--group", "C", "--half", "upgraded", "--not-placed")
            self.assertEqual((code, records_of(out)), (1, [{"test": "MacLibraryExampleUITests/C/upgraded#upgradeFramework",
                                                            "result": "failed", "kind": "failed",
                                                            "codes": ["NTK-RUNNER:upgradeInstall"]}]))
            self.assertEqual(json.loads((d / "facts.jsonl").read_text()),
                             {"group": "A", "half": "legacy", "frameworkId": "mac.library.MacLibrary.MacLibrary",
                              "frameworkVersion": "1.3.0"})


class UpgradeJson(unittest.TestCase):
    """UG-20: upgrade.json is written in its closed vocabulary only."""

    def test_a_document_of_the_facts(self):
        plan = upgrade_plan()
        document = upgrade_document_of(plan)
        self.assertEqual(list(document), ["vm", "groups"])
        self.assertEqual([g["group"] for g in document["groups"]], ["A", "B", "C"])
        half = document["groups"][0]["halves"][0]
        self.assertEqual(half, {"half": "legacy", "place": "install", "relativePath": "install/MacLibraryExample.app",
                                "installedMark": UPGRADE_MARK, "registeredCopies": 1, "registeredOnlyAtPlace": True,
                                "runningMark": UPGRADE_MARK, "frameworkId": "mac.library.MacLibrary.MacLibrary",
                                "frameworkVersion": "1.3.0"})
        self.assertEqual(r.upgrade_document_problems(document, plan), [])
        # A half not run keeps None where it has no value; the vocabulary passes, the evidence does not.
        document, problems = r.upgrade_document("vm", [{"group": "A", "half": "legacy", "registeredCopies": 0,
                                                        "registeredOnlyAtPlace": False}])
        self.assertEqual(problems, [])
        self.assertTrue(r.upgrade_document_problems(document, upgrade_plan("vm", "A")))

    def test_values_outside_the_vocabulary_are_never_written(self):
        plan = upgrade_plan()
        outside = {"installedMark": "/private/var/folders/T/x", "runningMark": "copy=XYZ",
                   "registeredCopies": True, "registeredOnlyAtPlace": "yes", "frameworkId": "other.id",
                   "frameworkVersion": "1.4.0"}
        for key, value in outside.items():
            facts = [f for f in upgrade_facts(plan) if not (f["group"] == "A" and f["half"] == "legacy" and key in f)]
            facts.append({"group": "A", "half": "legacy", key: value})
            _, problems = r.upgrade_document("vm", facts)
            self.assertTrue(any(key in p for p in problems), (key, problems))
        for line, word in (({"group": "A", "half": "legacy", "path": "/private/var/x"}, "outside upgrade.json"),
                           ({"group": "D", "half": "legacy"}, "known group"),
                           ({"group": "A", "half": "legacy", "runningMark": UPGRADE_MARK}, "given twice")):
            _, problems = r.upgrade_document("vm", upgrade_facts(plan) + [line])
            self.assertTrue(any(word in p for p in problems), (line, problems))
        document = upgrade_document_of(plan)
        document["groups"][0]["halves"][0]["note"] = "x"
        self.assertTrue(r.upgrade_document_problems(document))
        document = upgrade_document_of(plan)
        document["extra"] = 1
        self.assertTrue(r.upgrade_document_problems(document))
        document = upgrade_document_of(plan)
        document["groups"][0]["halves"].reverse()
        self.assertTrue(r.upgrade_document_problems(document))
        document = upgrade_document_of(plan)
        document["groups"][0]["halves"][0]["relativePath"] = "/private/var/folders/T/x/install/MacLibraryExample.app"
        self.assertTrue(r.upgrade_document_problems(document))
        document = upgrade_document_of(plan)
        self.assertTrue(r.upgrade_document_problems(document, upgrade_plan("vm26")))  # another VM

    def test_the_commands_write_only_a_closed_document(self):
        plan = upgrade_plan()
        with tempfile.TemporaryDirectory(prefix="Jane Doe ") as d:
            d = pathlib.Path(d)
            (d / "facts.jsonl").write_text("".join(json.dumps(f) + "\n" for f in upgrade_facts(plan)))
            (d / "plan.json").write_text(json.dumps(plan))
            code, _, _ = run_cli("upgrade-json", "--where", "vm", "--facts", d / "facts.jsonl", "--out", d / "upgrade.json")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads((d / "upgrade.json").read_text()), upgrade_document_of(plan))
            code, _, _ = run_cli("upgrade-json-check", "--file", d / "upgrade.json", "--plan", d / "plan.json")
            self.assertEqual(code, 0)
            with open(d / "facts.jsonl", "a") as f:
                f.write(json.dumps({"group": "B", "half": "upgraded", "frameworkVersion": str(d)}) + "\n")
            code, out, err = run_cli("upgrade-json", "--where", "vm", "--facts", d / "facts.jsonl", "--out", d / "other.json")
            self.assertEqual(code, 1)
            self.assertFalse((d / "other.json").exists())
            self.assertIn("NTK-RUNNER:upgradeInstall", err)
            self.assertNotIn("Jane", out + err)
            (d / "upgrade.json").write_text(json.dumps(dict(upgrade_document_of(plan), vm="vm26")))
            code, _, _ = run_cli("upgrade-json-check", "--file", d / "upgrade.json", "--plan", d / "plan.json")
            self.assertEqual(code, 1)


class UpgradeShell(unittest.TestCase):
    """test_mac.sh --upgrade (the upgrade test design, chapter 8 and UG-18): read, never run."""

    def setUp(self):
        self.text = SCRIPT.read_text()

    def test_the_upgrade_variables_never_come_from_outside(self):
        top = self.text[self.text.index("# What a test may touch reaches it only"):self.text.index("unset __name")]
        for name in ("NTK_UPGRADE_STEP", "NTK_UPGRADE_INSTALLED_AT", "NTK_UPGRADE_FIRE_AT", "TEST_RUNNER_*"):
            self.assertIn(name, top)
        self.assertNotIn("NTK_UPGRADE", function_body(self.text, "vm_ui"))   # the normal halves never pass them

    def test_a_stopped_run_restores_before_the_finish_and_the_next_clean_restores_first(self):
        on_exit = function_body(self.text, "on_exit")
        self.assertLess(on_exit.index('vm_op upgrade-restore "${RUN_ID}"'), on_exit.index('vm_op finish "${RUN_ID}"'))
        # A2: only a run past its clean puts anything back on its exit.
        self.assertIn('if [[ "${UPGRADE}" == 1 && "${UPGRADE_STARTED}" == 1 && "${UPGRADE_RESTORED}" != 1 ]]; then', on_exit)
        run = function_body(self.text, "run_vm_upgrade")
        self.assertLess(run.index('vm_op upgrade-restore "${RUN_ID}"'), run.index('vm_op upgrade-json "${RUN_ID}"'))
        self.assertLess(run.index('vm_op upgrade-json "${RUN_ID}"'), run.index('vm_op finish "${RUN_ID}"'))
        # A1: the count of the re-creations starts before the clean; A2: a failed clean stops the run, then it started.
        begin, clean_call = run.index('vm_op upgrade-begin "${RUN_ID}"'), run.index('rc=0; vm_op clean "${RUN_ID}" > "${out}" || rc=$?')
        self.assertLess(begin, clean_call)
        stop = run.index('[[ "${rc}" == 0 ]] || fail "the VM\'s clean could not put back a stopped upgrade run')
        self.assertLess(clean_call, stop)
        self.assertLess(stop, run.index("UPGRADE_STARTED=1"))
        self.assertLess(run.index("UPGRADE_STARTED=1"), run.index('vm_op prepare "${RUN_ID}"'))
        self.assertNotIn('vm_op clean "${RUN_ID}" |', run)
        # A3: a failed finish fails the run.
        self.assertIn('vm_op finish "${RUN_ID}" "${KEEP_VM_RUN}" > "${PRIVATE}/finish.out" || finished=$?', run)
        self.assertLess(run.index("runner summary --plan"), run.index('if [[ "${finished}" != 0 ]]; then'))
        self.assertIn("UPGRADE_STARTED=0", function_body(self.text, "main"))
        clean = function_body(self.text, "vm_clean")
        self.assertLess(clean.index('if [[ -e "${STATE}/upgrade-active" || -L "${STATE}/upgrade-active" ]]; then'),
                        clean.index('for folder in "${RUNS}"/*; do'))
        self.assertIn("vm_upgrade_recover_left || {", clean)
        self.assertIn("exit 1; }", clean[clean.index("vm_upgrade_recover_left"):])
        self.assertIn('${RUN_ID_PATTERN}', function_body(self.text, "vm_upgrade_recover_left"))
        self.assertIn("upgrade-begin) vm_upgrade_begin ;;", function_body(self.text, "in_vm_main"))
        group = function_body(self.text, "vm_upgrade_group")
        self.assertLess(group.index("vm_upgrade_mark_active || {"), group.index("if vm_upgrade_reset; then"))
        self.assertNotIn("upgrade-log-start", group)
        restore = function_body(self.text, "vm_upgrade_restore")
        self.assertLess(restore.index("vm_upgrade_reset || ok=0"), restore.index('rm -f "${marker}"'))
        self.assertIn('if vm_unregister_in "${PLACE}"; then', restore)
        finish = function_body(self.text, "vm_finish")
        self.assertIn('"${PLACE}"', finish)
        self.assertIn('"${DD_LEGACY}/Build/Products/Debug/${APP_NAME}.app"', finish)
        held = finish.index('if [[ -f "${RUN_DIR}/upgrade-log-start" ]] && ! vm_unregister_in "${RUN_DIR}"; then')
        self.assertLess(held, finish.index('rm -rf "${RUN_DIR}"'))
        self.assertLess(finish.index('if [[ "${held}" == 1 ]]; then'), finish.index('rm -rf "${RUN_DIR}"'))

    def test_every_deletion_of_the_notification_database_goes_through_the_one_helper(self):
        # R-10 (A1): no sqlite3 writes outside vm_nc_db_delete; the reset and the prepare use it.
        for line in self.text.splitlines():
            if "sqlite3" in line and "delete from" in line:
                self.fail(f"a deletion outside vm_nc_db_delete: {line.strip()}")
        helper = function_body(self.text, "vm_nc_db_delete")
        self.assertLess(helper.index("kill -STOP ${pids}"), helper.index("sqlite3 -cmd '.timeout 10000' \"${db}\" \"$2\""))
        self.assertLess(helper.index("if ! vm_nc_held ${pids}; then"), helper.index("sqlite3 -cmd"))
        self.assertLess(helper.index("sqlite3 -cmd"), helper.index("kill -KILL ${pids}"))
        self.assertIn("vm_nc_db_delete \"upgrade reset\" \"delete from app where identifier = '${SAMPLE_ID}';\"",
                      function_body(self.text, "vm_upgrade_reset_once"))
        self.assertIn('echo "usernoted NotificationCenter usernotificationsd"', function_body(self.text, "vm_nc_daemons"))
        self.assertNotIn("killall", function_body(self.text, "vm_upgrade_reset_once"))

    # --- The real shell functions, run by bash over stand-ins (no real process, database or LaunchServices) -------

    def shell(self, names, body, files=None, env=None, tools=("cat", "grep", "rm", "mkdir", "seq", "tr", "sort")):
        """Runs the script's functions `names` and then `body` in bash with PATH and HOME one temporary folder (the
        guard of these self-tests): the tools named are links there, `files` ({name: text}) are written there (stand-in
        executables when their text starts with #!). Returns (code, stdout, folder)."""
        functions = "".join(f"{name}() {{\n{function_body(self.text, name)}}}\n" for name in names)
        folder = pathlib.Path(tempfile.mkdtemp(prefix="ntk-shell."))
        self.addCleanup(shutil.rmtree, folder, True)
        system = {"cat": "/bin/cat", "grep": "/usr/bin/grep", "rm": "/bin/rm", "mkdir": "/bin/mkdir",
                  "seq": "/usr/bin/seq", "tr": "/usr/bin/tr", "sort": "/usr/bin/sort", "mv": "/bin/mv"}
        for tool in tools:
            (folder / tool).symlink_to(system[tool])
        (folder / "python3").symlink_to(sys.executable)
        for name, text in (files or {}).items():
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            if text.startswith("#!"):
                path.chmod(0o755)
        script = (f'RUN_ID_PATTERN=\'^[0-9]{{8}}T[0-9]{{6}}Z-[0-9a-f]{{6}}$\'\n'
                  f'NC_DB="Library/Group Containers/group.com.apple.usernoted/db2/db"\n'
                  f'vrunner() {{ python3 -I -B "{ROOT / "scripts" / "mac" / "mac_ui_runner.py"}" --profile sample "$@"; }}\n'
                  + functions + body)
        environment = {"PATH": str(folder), "HOME": str(folder)}
        environment.update(env or {})
        done = subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True, env=environment, timeout=120,
                              cwd=folder)
        return done.returncode, done.stdout, folder

    # The process table of the stand-ins: "<name> <pid> <state>" lines; kill (a function over the builtin), pgrep and
    # ps read and write it. MODE says what goes wrong.
    PROCESS_STUBS = {
        "pgrep": """#!/bin/bash
[[ "$1" == -x ]] || exit 2
found=1
while read -r name pid state; do [[ "$name" == "$2" ]] && { echo "$pid"; found=0; }; done < "$HOME/procs"
exit $found
""",
        "ps": """#!/bin/bash
pid="${@: -1}"
while read -r name p state; do [[ "$p" == "$pid" ]] && { echo "$state   "; exit 0; }; done < "$HOME/procs"
exit 1
""",
        "sqlite3": """#!/bin/bash
echo "$*" >> "$HOME/sql.log"
mode="$(cat "$HOME/mode")"
case "$*" in
  *"delete from"*)
    [[ "$mode" == sqlfail ]] && exit 1
    [[ "$mode" == newproc ]] && echo "usernoted 900 S" >> "$HOME/procs"
    exit 0 ;;
  *) [[ "$mode" == left ]] && echo 3 || echo 0; exit 0 ;;
esac
""",
        "sleep": "#!/bin/bash\nexit 0\n",
    }
    KILL_FUNCTION = """kill() {
  local sig="$1"; shift
  local mode; mode="$(cat "$HOME/mode")"
  echo "kill $sig $*" >> "$HOME/kill.log"
  local name pid state out=""
  while read -r name pid state; do
    if [[ " $* " == *" $pid "* ]]; then
      case "$sig" in
        -STOP) [[ "$mode" == nostop ]] || state=T ;;
        -CONT) state=S ;;
        -KILL) continue ;;
      esac
    fi
    out+="$name $pid $state"$'\\n'
  done < "$HOME/procs"
  if [[ "$sig" == -KILL && "$mode" != noback ]]; then
    out+="usernoted 501 S"$'\\n'"NotificationCenter 502 S"$'\\n'
  fi
  printf '%s' "$out" > "$HOME/procs"
}
"""
    DB_NAMES = ("vm_nc_daemons", "vm_nc_daemon_pids", "vm_nc_held", "vm_nc_back", "vm_nc_db_delete")

    def delete(self, mode, procs, os_major=15, db=True):
        files = dict(self.PROCESS_STUBS, procs=procs, mode=mode)
        if db:
            files["Library/Group Containers/group.com.apple.usernoted/db2/db"] = "x"
        body = (f"vm_os_major() {{ echo {os_major}; }}\n" + self.KILL_FUNCTION +
                "vm_nc_db_delete what \"delete from app where identifier = 'x';\" \"select count(*) from app;\"\n"
                "echo \"RC=$?\"\n")
        code, out, folder = self.shell(self.DB_NAMES, body, files)
        self.assertEqual(code, 0, out)
        sql = (folder / "sql.log").read_text() if (folder / "sql.log").exists() else ""
        kills = (folder / "kill.log").read_text() if (folder / "kill.log").exists() else ""
        return out, sql, kills

    RUNNING = "usernoted 101 S\nNotificationCenter 102 S\n"

    def test_the_database_is_written_only_while_the_daemons_are_shown_stopped(self):
        """A1: the real vm_nc_db_delete over stand-in processes and sqlite3."""
        out, sql, kills = self.delete("ok", self.RUNNING)
        self.assertIn("RC=0", out)
        self.assertEqual(sql.count("delete from app"), 1)
        self.assertEqual(kills.splitlines(), ["kill -STOP 101 102", "kill -KILL 101 102"])
        # 26: usernotificationsd is stopped with them when it runs, and may be absent.
        out, sql, kills = self.delete("ok", self.RUNNING + "usernotificationsd 103 S\n", os_major=26)
        self.assertIn("RC=0", out)
        self.assertEqual(kills.splitlines()[0], "kill -STOP 101 102 103")
        out, _, _ = self.delete("ok", self.RUNNING, os_major=26)
        self.assertIn("RC=0", out)
        # Not shown stopped: nothing is deleted, and they go on (CONT).
        out, sql, kills = self.delete("nostop", self.RUNNING)
        self.assertIn("RC=1", out)
        self.assertIn("could not be shown stopped; nothing was deleted", out)
        self.assertEqual(sql, "")
        self.assertEqual(kills.splitlines(), ["kill -STOP 101 102", "kill -CONT 101 102"])
        # A daemon that does not run cannot be stopped: nothing is deleted.
        out, sql, kills = self.delete("ok", "NotificationCenter 102 S\n")
        self.assertIn("RC=1", out)
        self.assertIn("usernoted is not running; nothing was deleted", out)
        self.assertEqual((sql, kills), ("", ""))
        # No database: a failure, never "nothing to delete".
        out, sql, kills = self.delete("ok", self.RUNNING, db=False)
        self.assertIn("RC=1", out)
        self.assertIn("no notification database", out)
        self.assertEqual((sql, kills), ("", ""))
        # The daemons do not come back in time (A4): a failure.
        out, _, _ = self.delete("noback", self.RUNNING)
        self.assertIn("RC=1", out)
        self.assertIn("did not come back in 30 s", out)
        # The deletion left rows, failed, or a daemon started meanwhile: a failure, after they were started again.
        for mode, message in (("left", "the deletion left 3"), ("sqlfail", "the deletion failed"),
                              ("newproc", "a notification daemon ran during the deletion")):
            out, _, kills = self.delete(mode, self.RUNNING)
            self.assertIn("RC=1", out, mode)
            self.assertIn(message, out, mode)
            self.assertIn("kill -KILL", kills, mode)

    PLIST_HEAD = '<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict>'

    def settings(self, export):
        defaults = "#!/bin/bash\n[[ \"$1 $2\" == \"export com.apple.ncprefs\" ]] || exit 9\n" + export
        body = ("vm_os_major() { echo 15; }\nRUN_DIR=\"$HOME\"; SAMPLE_ID=com.example.sample\n"
                "vm_nc_has com.example.sample; echo \"HAS=$?\"\nvm_upgrade_settings_gone; echo \"GONE=$?\"\n")
        code, out, _ = self.shell(("vm_nc_has", "vm_upgrade_settings_gone"), body, {"defaults": defaults})
        self.assertEqual(code, 0, out)
        return out

    def test_the_15_settings_are_read_or_the_reset_fails(self):
        """A4: on 15 a settings file that cannot be read is never "the entry is gone"."""
        def plist(apps):
            entries = "".join(f"<dict><key>bundle-id</key><string>{a}</string></dict>" for a in apps)
            return f"cat > \"$3\" <<'P'\n{self.PLIST_HEAD}<key>apps</key><array>{entries}</array></dict></plist>\nP\n"
        out = self.settings(plist(["com.apple.Tips", "com.example.sample"]))
        self.assertIn("HAS=0", out)
        self.assertIn("GONE=1", out)
        self.assertIn("still hold the sample", out)
        out = self.settings(plist(["com.apple.Tips"]))
        self.assertIn("HAS=1", out)
        self.assertIn("GONE=0", out)
        out = self.settings(f"cat > \"$3\" <<'P'\n{self.PLIST_HEAD}</dict></plist>\nP\n")   # read, no entry at all
        self.assertIn("HAS=1", out)
        self.assertIn("GONE=0", out)
        for broken in ("exit 1\n", "echo garbage > \"$3\"\n",
                       f"cat > \"$3\" <<'P'\n{self.PLIST_HEAD}<key>apps</key><string>x</string></dict></plist>\nP\n"):
            out = self.settings(broken)
            self.assertIn("HAS=2", out, broken)
            self.assertIn("GONE=1", out, broken)
            self.assertIn("could not be read", out, broken)

    LSREGISTER_STUB = """#!/bin/bash
if [[ "$1" == -dump ]]; then
  echo "identifier:   com.apple.finder"
  echo "path:   /System/Library/CoreServices/Finder.app (0x1)"
  while IFS= read -r line; do
    echo "----------------------------------------------------------------------"
    echo "identifier:   com.jonghyunkim.mac.nativetoolkit.example"
    echo "path:   $line (0x2)"
  done < "$HOME/registered"
  exit 0
fi
if [[ "$1" == -u ]]; then
  [[ "$(cat "$HOME/mode")" == stays ]] && exit 1
  grep -vxF "$2" "$HOME/registered" > "$HOME/registered.new" || true
  mv "$HOME/registered.new" "$HOME/registered"
  exit 0
fi
exit 2
"""
    MARKER_NAMES = ("vm_unregister_in", "vm_upgrade_marker_ours", "vm_upgrade_mark_active", "vm_upgrade_recover_left",
                    "vm_upgrade_restore")
    THIS_RUN, LEFT_RUN = "20261206T010000Z-aaaaaa", "20261205T230000Z-bbbbbb"

    def marker_run(self, body, marker=None, registered=(), mode="ok", reset=0):
        """The marker functions with the run folders in the temporary home: runs/<id>, state/upgrade-active."""
        files = {"lsregister": self.LSREGISTER_STUB, "mode": mode,
                 f"runs/{self.THIS_RUN}/install/MacLibraryExample.app/Contents/Info.plist": "x",
                 f"runs/{self.LEFT_RUN}/install/MacLibraryExample.app/Contents/Info.plist": "x"}
        if marker is not None:
            files["state/upgrade-active"] = marker + "\n"
        prelude = (f'run_id={self.THIS_RUN}; STATE="$HOME/state"; RUNS="$HOME/runs"; RUN_DIR="$RUNS/{self.THIS_RUN}"\n'
                   'LSREGISTER="$HOME/lsregister"; PLACE="$RUN_DIR/install/MacLibraryExample.app"\n'
                   'UI_TARGET_NAME=MacLibraryExampleUITests; mkdir -p "$STATE"\n'
                   f'vm_upgrade_reset() {{ echo RESET >> "$HOME/reset.log"; return {reset}; }}\n'
                   'vm_upgrade_db_recreations() { echo 0; }\n'
                   'printf "%s" "$REGISTERED" > "$HOME/registered"\n')
        home_registered = "\n".join(registered) + ("\n" if registered else "")
        code, out, folder = self.shell(self.MARKER_NAMES, prelude + body, files,
                                       env={"REGISTERED": home_registered}, tools=("cat", "grep", "rm", "mkdir", "mv"))
        marker_file = folder / "state" / "upgrade-active"
        marker_now = marker_file.read_text().strip() if marker_file.exists() else None
        resets = (folder / "reset.log").read_text().count("RESET") if (folder / "reset.log").exists() else 0
        place = (folder / "runs" / self.THIS_RUN / "install" / "MacLibraryExample.app").exists()
        left = (folder / "registered").read_text().split()
        return code, out, marker_now, resets, place, left, folder

    def test_the_restore_removes_only_its_own_marker_and_checks_the_unregistering(self):
        """A2 and A3: the real vm_upgrade_restore over a stand-in lsregister and reset."""
        body = "vm_upgrade_restore\n"
        # This run's marker: put back, unregistered (checked), removed, then the marker gone.
        code, out, marker, resets, place, left, folder = self.marker_run(
            'printf "%s\\n" "$PLACE" > "$HOME/registered"\n' + body, marker=self.THIS_RUN)
        self.assertEqual((code, marker, resets, place, left), (0, None, 1, False, []), out)
        self.assertIn('"result": "passed"', out)
        # No marker (no group ran): the same, and no marker is made.
        code, out, marker, resets, place, left, _ = self.marker_run(body)
        self.assertEqual((marker, resets, place), (None, 1, False), out)
        self.assertIn('"result": "passed"', out)
        # Another run's marker: nothing is put back, the marker is left as it is, UX-7 fails.
        code, out, marker, resets, place, left, _ = self.marker_run(body, marker=self.LEFT_RUN)
        self.assertEqual((marker, resets, place), (self.LEFT_RUN, 0, True), out)
        self.assertIn('"result": "failed"', out)
        self.assertIn("names another run; nothing was put back", out)
        # The placed app stays registered (lsregister -u fails): UX-7 fails, the app and this run's marker stay.
        code, out, marker, resets, place, left, _ = self.marker_run(
            'printf "%s\\n" "$PLACE" > "$HOME/registered"\n' + body, marker=self.THIS_RUN, mode="stays")
        self.assertEqual((marker, place, len(left)), (self.THIS_RUN, True, 1), out)
        self.assertIn('"result": "failed"', out)
        self.assertIn("1 registered copies stayed", out)
        # The same with no marker yet: this run's is written for the next clean.
        code, out, marker, _, place, _, _ = self.marker_run(
            'printf "%s\\n" "$PLACE" > "$HOME/registered"\n' + body, mode="stays")
        self.assertEqual((marker, place), (self.THIS_RUN, True), out)
        # The reset failed: UX-7 fails and this run's marker stays.
        code, out, marker, resets, _, _, _ = self.marker_run(body, marker=self.THIS_RUN, reset=1)
        self.assertEqual((marker, resets), (self.THIS_RUN, 1), out)
        self.assertIn('"result": "failed"', out)

    def test_the_clean_recovers_a_left_run_or_keeps_its_marker(self):
        """A2: the real vm_upgrade_recover_left (vm_clean stops the run when it fails)."""
        body = 'vm_upgrade_recover_left; echo "RC=$?"\n'
        left_copies = ('printf "%s\\n%s\\n" "$RUNS/' + self.LEFT_RUN + '/install/MacLibraryExample.app" '
                       '"$RUNS/' + self.LEFT_RUN + '/dd-ui/Build/Products/Debug/MacLibraryExample.app" > "$HOME/registered"\n')
        code, out, marker, resets, _, left, _ = self.marker_run(left_copies + body, marker=self.LEFT_RUN)
        self.assertEqual((marker, resets, left), (None, 1, []), out)
        self.assertIn("RC=0", out)
        self.assertIn("restored the notification state a stopped upgrade run left", out)
        # Its copies stay registered: nothing is put back and the marker stays.
        code, out, marker, resets, _, left, _ = self.marker_run(left_copies + body, marker=self.LEFT_RUN, mode="stays")
        self.assertEqual((marker, resets, len(left)), (self.LEFT_RUN, 0, 2), out)
        self.assertIn("RC=1", out)
        # The reset fails: the marker stays.
        code, out, marker, resets, _, _, _ = self.marker_run(body, marker=self.LEFT_RUN, reset=1)
        self.assertEqual((marker, resets), (self.LEFT_RUN, 1), out)
        self.assertIn("RC=1", out)
        # This run never writes over another run's marker.
        code, out, marker, _, _, _, _ = self.marker_run('vm_upgrade_mark_active; echo "RC=$?"\n', marker=self.LEFT_RUN)
        self.assertEqual(marker, self.LEFT_RUN, out)
        self.assertIn("RC=1", out)
        code, out, marker, _, _, _, _ = self.marker_run('vm_upgrade_mark_active; echo "RC=$?"\n')
        self.assertEqual(marker, self.THIS_RUN, out)
        self.assertIn("RC=0", out)

    def test_the_count_of_re_creations_is_unknown_without_its_start(self):
        body = 'RUN_DIR="$HOME"; LOGS="$HOME"\nvm_upgrade_db_recreations\n'
        code, out, _ = self.shell(("vm_upgrade_db_recreations",), body)
        self.assertEqual((code, out.strip()), (0, "?"))

    def test_the_legacy_app_is_re_signed_with_an_identifier_only_requirement(self):
        build = function_body(self.text, "vm_upgrade_legacy_build")
        self.assertIn("--preserve-metadata=entitlements,identifier,flags", build)
        self.assertIn('-r="designated => identifier \\"${SAMPLE_ID}\\""', build)
        self.assertNotIn("--deep", "\n".join(l for l in build.splitlines() if not l.lstrip().startswith("#")))
        self.assertLess(build.index("/usr/bin/codesign --force"), build.index("/usr/bin/codesign -d -r-"))

    def test_each_half_gets_only_its_own_variables(self):
        half = function_body(self.text, "vm_upgrade_half")
        self.assertEqual(half.count("TEST_RUNNER_NTK_UPGRADE_STEP="), 1)
        self.assertIn('-xctestrun "${UPGRADE_DIR}/${half}.xctestrun"', half)
        group = function_body(self.text, "vm_upgrade_group")
        upgraded = group[group.index('vm_upgrade_half "${upgraded_index}"'):]
        self.assertIn('"TEST_RUNNER_NTK_UPGRADE_FIRE_AT=${fire_at}"', upgraded)
        self.assertIn('"TEST_RUNNER_NTK_UPGRADE_INSTALLED_AT=${installed_at}"', upgraded)
        legacy = group[group.index('vm_upgrade_half "${legacy_index}"'):group.index('vm_upgrade_half "${upgraded_index}"')]
        self.assertNotIn("TEST_RUNNER_NTK_UPGRADE_FIRE_AT", legacy)

    def test_the_options_of_an_upgrade_run(self):
        main = function_body(self.text, "main")
        self.assertIn('fail "--upgrade runs in a VM only', main)
        self.assertIn('fail "--group goes with --upgrade only"', main)
        self.assertLess(main.index('elif [[ "${UPGRADE}" == 1 ]]; then\n    run_vm_upgrade'),
                        main.index('elif [[ "${WHERE}" != mac ]]; then\n    run_vm'))


class StdinText:
    """sys.stdin as the given text for the duration."""

    def __init__(self, text):
        self.text = text

    def __enter__(self):
        self.saved = sys.stdin
        sys.stdin = io.StringIO(self.text)

    def __exit__(self, *exc):
        sys.stdin = self.saved
        return False
