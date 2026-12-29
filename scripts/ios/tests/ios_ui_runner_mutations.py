"""Mutation runs of the iOS UI test runner (design chapter 7; stage 0d reviews v1 and v2).

Breaks one decision at a time in a copy of the repository's runner (scripts/, the UI test folder,
the sample's sources and the project file) and runs scripts/ios/tests/test_ios_ui_runner.py there.
Every mutation must be caught; the first entry changes nothing and must survive.

Every copy is kept away from the real approval ledger: the copy's ledger home is replaced by the
copy's folder and HOME points there too, whatever the mutation does, and the real ledger
(~/Library/Application Support/native-toolkit/) is compared before and after the run.

Not a unit test (the name does not start with test_). Run:
    python3 scripts/ios/tests/ios_ui_runner_mutations.py [--only <part of a title>,...]
"""

import argparse
import hashlib
import os
import pathlib
import pwd
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[3]
M = "scripts/ios/ios_ui_runner.py"
S = "scripts/ios/test_ios.sh"
H = "scripts/ios/tests/ios_ui_runner_mutations.py"
SB = "ios/IosLibraryExample/IosLibraryExampleUITests/Support/Springboard.swift"
CB = "ios/IosLibraryExample/IosLibraryExampleUITests/ClipboardPasteUITests.swift"
SAMPLE = "ios/IosLibraryExample/IosLibraryExample/NotificationSampleView.swift"
ROWS = "ios/IosLibraryCApiUITestApp/Rows/CommonRows.swift"
BASE = "ios/IosLibraryCApiUITests/CApiUITestCase.swift"
PBX = "ios/IosLibraryCApi/IosLibraryCApi.xcodeproj/project.pbxproj"
COPIED = ("scripts", "ios/IosLibraryExample/IosLibraryExampleUITests", "ios/IosLibraryExample/IosLibraryExample",
          "ios/IosLibraryExample/IosLibraryExample.xcodeproj/project.pbxproj", "ios/IosLibraryCApiUITestApp",
          "ios/IosLibraryCApiUITests", "ios/IosLibraryCApi/include/NativeToolkitC", "ios/IosLibraryCApi/IosLibraryCApi.xcodeproj/project.pbxproj",
          "ios/IosLibraryCApi/IosLibraryCApi.xcodeproj/xcshareddata/xcschemes/IosLibraryCApi.xcscheme")
LEDGER_HOME = "pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir)"
REAL_LEDGER_DIR = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir) / "Library" / "Application Support" / "native-toolkit"

MUTATIONS = [
    ('baseline: no mutation (must survive)', None, None, None),
    ('pillar 1 selection: all categories -> any category', M, '        if kind == "device" and missing:', '        if kind == "device" and len(missing) == len(categories) and categories:'),
    ('pillar 1 selection: a simulator-only test on the device', M, '        if kind == "device" and key in SIMULATOR_ONLY_TESTS:', '        if False:'),
    ('pillar 1 selection: D22 dropped from the simulator-only set', M, '    "DialogUITests/testD22_aRequestUnderControlCenterIsShown",\n', ''),
    ('pillar 1 selection: S19 dropped from the simulator-only set', M, '    "ShareUITests/testS19_aSheetDismissedFromOutsideReportsDismissedBySystem",\n', ''),
    ('pillar 1 plan: a simulator-only leak not checked', M, '        leaked = device_simulator_only_problems(selected)', '        leaked = []'),
    ('pillar 1 naming: a simulator-only name not refused', M, '            if key in SIMULATOR_ONLY_TESTS:\n                problems.append', '            if False:\n                problems.append'),
    ('pillar 2: a renamed simulator-only test passes', M, '    missing = sorted(SIMULATOR_ONLY_TESTS - set(declarations))', '    missing = []'),
    ('pillar 1 destination: fail open', M, '    return "simulator" if udid in sim_udids else "device"', '    return "simulator"'),
    ('pillar 1 enumeration: on the device', M, '    target = udid if kind == "simulator" else enumerate_udid', '    target = udid'),
    ('pillar 1 naming: an empty -only-testing list', M, '    if not names:\n        raise RunnerError(f"{invocation.get(\'name\')}: refusing', '    if False:\n        raise RunnerError(f"{invocation.get(\'name\')}: refusing'),
    ('pillar 1 naming: a class on the device', M, '            if name.count("/") != 2 or not name.endswith("()"):', '            if False:'),
    ('pillar 1 results: duplicates ignored', M, '    if duplicates(result_keys):\n        problems.append', '    if False:\n        problems.append'),
    ('pillar 1 results: sets not compared', M, '    if len(result_keys) != len(set(result_keys)) or sorted(set(result_keys)) != sorted(set(expected_keys)):', '    if False:'),
    ('pillar 2: a missing declaration passes', M, '    if missing:\n        problems.append(f"tests without a declaration', '    if False:\n        problems.append(f"tests without a declaration'),
    ('pillar 2: UI_CLASSES not checked', M, '    if classes != known_classes:', '    if False:'),
    ('pillar 2: class minimums not checked', M, '        if not minimum <= set(categories):', '        if False:'),
    ('pillar 2: the frozen 22 not checked', M, '    if sorted(methods) != sorted(FROZEN_CLIPBOARD_METHODS):', '    if False:'),
    ('pillar 2: the bundled declarations not checked', M, '    return [f"the bundled copy differs from {DECLARATIONS_FILE}: {p}" for p in bundle_paths if file_sha256(p) != expected]', '    return []'),
    ('pillar 2 binary: AndReturnError kept', M, '    if selector.endswith("AndReturnError:"):\n        selector = selector[: -len("AndReturnError:")]', '    pass'),
    ('pillar 2 rules: a class that is not final', M, '        if modifiers != ["final"] or attributes or inherits != [":", BASE_CLASS]:', '        if inherits[:1] != [":"]:'),
    ('pillar 2 rules: any override', M, '            if not ok or _word(prev, "static", "class"):', '            if False:'),
    ('pillar 2 rules: #if allowed', M, '    if role != "base":\n        return [(t.line,', '    if role != "base":\n        return []\n        return [(t.line,'),
    ('pillar 2 rules: async tests allowed', M, '    shape_ok = after[:2] == ["(", ")"] and (after[2] == "{" or after[2:4] == ["throws", "{"])', '    shape_ok = after[:2] == ["(", ")"]'),
    ('pillar 2 rules: dangerous names anywhere', M, '    elif relative not in DANGEROUS_NAME_FILES:', '    elif False:'),
    ('pillar 2 rules: XCTExpectFailure allowed', M, 'FORBIDDEN_NAMES = ("XCTExpectFailure", "XCTExpectedFailure", ', 'FORBIDDEN_NAMES = ('),
    ('pillar 2 rules: identifier strings allowed', M, '                if not in_enum and any(IDENTIFIER_STRING.search(s) for s in t.segments):', '                if False:'),
    ("pillar 2 rules: the frozen file's counts not checked", M, '            if dangerous_counts[name] != expected:', '            if False:'),
    ('trusted part: hashes not checked', M, '        if actual != expected:\n            changes.append', '        if False:\n            changes.append'),
    ('pillar 3: the approved tests not compared', M, '        if approval[field] != expected[field]:', '        if field != "tests" and approval[field] != expected[field]:'),
    ('pillar 3: --device-allow not compared', M, '        if field in ("approvalId", "createdAt"):', '        if field in ("approvalId", "createdAt", "deviceAllow"):'),
    ('pillar 3: the ledger not read', M, '        if approval_id in ledger_ids(text):', '        if False:'),
    ('results: Expected Failure passes', M, '    if result == "Expected Failure":\n        return "failed"', '    if result == "Expected Failure":\n        return "passed"'),
    ('results: an unlisted skip is a skip', M, '        return "failed", f"skip not in the intended list', '        return "skipped", f"skip not in the intended list'),
    ('results: NTK-GATED is a skip', M, '        if "NTK-GATED:" in reason:\n            return "failed"', '        if "NTK-GATED:" in reason:\n            return "skipped"'),
    ('cleanup: HUP left out of the trap', S, "  trap 'exit 129' HUP\n", ''),
    ('cleanup: the trap set after the first device call', S, '  setup_device_tmp\n  RESULT_ROOT=', '  RESULT_ROOT='),
    ('cleanup: the device guard removed', S, 'device_guard() {\n  if [[ "${DEVICE_TRAP_READY}" != 1 || "${APPROVAL_CONSUMED}" != 1 ]]; then\n    echo "Error: refusing to touch the device before the approval is consumed and the cleanup trap is set" >&2\n    return 97\n  fi\n  runner', 'device_guard() {\n  runner'),
    ('baseline: lost coverage in scope ignored', M, '            if baseline_results[t] == "passed":\n                lost.append(t)', '            pass'),
    ('v1-1 cmd_approve ignores a mismatch', M, '    if problems:\n        return _fail("the approval does not match this run', '    if False:\n        return _fail("the approval does not match this run'),
    ('v1-2 cmd_record does not return 3 on the device', M, 'stopping the device run", 3)', 'stopping the device run", 0)'),
    ('v1-3 cmd_may_uninstall always 0', M, '    return _fail("reinstall is not allowed and approved; not removing the sample from the device")', '    return 0'),
    ('v1-4 cmd_verify_tree always 0', M, '    if problems:\n        return _fail("the tree changed after the enumeration', '    if False:\n        return _fail("the tree changed after the enumeration'),
    ('v1-5 preflight accepts a changed trusted part', M, '    if args.kind == "device" and changes and not args.dry_run:', '    if False:'),
    ('v1-6 summary skips the ran-versus-approved check', M, '        if ran != approved:', '        if False:'),
    ('v1-7 lost baseline tests do not fail', M, '    failed = failed or uncompared or (bool(lost) and not args.save_baseline)', '    failed = failed or uncompared'),
    ('feature: nothing to compare with passes', M, '    failed = failed or uncompared or (bool(lost) and not args.save_baseline)', '    failed = failed or (bool(lost) and not args.save_baseline)'),
    ('feature: the common tests left out', M, '    return COMMON_FEATURE in own or bool(set(own) & set(feature.split(",")))', '    return bool(set(own) & set(feature.split(",")))'),
    ('feature: a test of two features not read', M, '    own = (feature_of_class(class_of(key)), *ALSO_FEATURES.get(key, ()))', '    own = (feature_of_class(class_of(key)),)'),
    ('feature: a class of which some tests are chosen named as a whole', M, '        whole = kind == "simulator" and not name_each_test and len(tests) == len(by_class[cls])', '        whole = kind == "simulator" and not name_each_test'),
    ('feature: a gone test of another feature is not missed', M, '    if identifier not in plan["enumeration"]:\n        return True\n', ''),
    ('feature: no unit test with --feature', S, '[[ "${KIND}" == "simulator" && "${SKIP_UNIT}" -eq 0', '[[ "${KIND}" == "simulator" && -z "${FEATURE}" && "${SKIP_UNIT}" -eq 0'),
    ('feature: Simulator.app not checked before the sample', S, 'require_no_simulator_app\nrunner check-sources', 'runner check-sources'),
    ('feature: an unknown feature accepted', M, '    if unknown:\n        raise RunnerError(f"--feature takes', '    if False:\n        raise RunnerError(f"--feature takes'),
    ('capi-ui names: a test that is gone passes', M, '    return lines, [f"{t} is in {file_name} and no longer exists" for t in gone]', '    return lines, []'),
    ('capi-ui names: no file passes', M, '        return [], [f"there is no {file_name}:', '        return [], [] and [f"there is no {file_name}:'),
    ('capi-ui: the feature ignored', M, '                 and capi_in_feature(capi_key_from_enumeration_id(i), feature)]', ']'),
    ('v1-8 exit code != 0 with every test passed', M, '    if exit_code != 0 and cases and all(', '    if False and cases and all('),
    ('v1-9 zero tests', M, '    if not cases:\n        pseudo("zeroTests"', '    if False:\n        pseudo("zeroTests"'),
    ('v1-10 duplicated tests in the binary', M, '    if duplicates(binary_keys):', '    if False:'),
    ('v1-11 NSPrincipalClass in the Info.plist', M, '        if "NSPrincipalClass" in info:', '        if False:'),
    ('R-6 the ledger follows an environment variable', M, '    ledger = pathlib.Path(args.ledger_for_self_test) if args.ledger_for_self_test else DEFAULT_LEDGER', '    ledger = pathlib.Path(os.environ.get("NTK_TEST_IOS_APPROVAL_LEDGER", str(DEFAULT_LEDGER)))'),
    ('R-6 the ledger follows $HOME', M, 'DEFAULT_LEDGER = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir)', 'DEFAULT_LEDGER = pathlib.Path.home()'),
    ('R-7 malformed lines not checked', M, '        if not LEDGER_LINE.match(line):\n            raise', '        if False:\n            raise'),
    ('R-7 an incomplete last line not checked', M, '    if text and not text.endswith("\\n"):', '    if False:'),
    ('R-7 a symlinked ledger allowed', M, '        if path.is_symlink() or (path.exists() and not path.is_file()):', '        if False:'),
    ('R-8 only the test IDs compared', M, '        if approval[field] != expected[field]:', '        if (field == "tests" and [t.get("id") for t in approval[field]] != [t["id"] for t in expected[field]]) or (field not in ("tests", "excluded") and approval[field] != expected[field]):'),
    ('R-8 unknown keys allowed', M, '    if unknown or missing:', '    if missing:'),
    ('R-9 uncommitted changes under ios/ ignored', M, '    dirty = git_ios_changes(repo)\n    if dirty:\n        problems.append(f"uncommitted', '    dirty = git_ios_changes(repo)\n    if False:\n        problems.append(f"uncommitted'),
    ('R-10 sim_xcodebuild does not check the destination', S, '    if [[ "${previous}" == "-destination" && "${argument}" != "platform=iOS Simulator,id="* ]]; then', '    if false; then'),
    ('R-10 a device destination on a continuation line', S, '  -destination "platform=iOS Simulator,id=${ENUM_UDID}" -derivedDataPath "${DD_SIM}" -quiet \\', '  -destination "platform=iOS,id=${UDID}" -derivedDataPath "${DD_SIM}" -quiet \\'),
    ('R-11 nothing stops the device', M, '    def pseudo(problem, message, stops=True):', '    def pseudo(problem, message, stops=False):'),
    ('R-11 unknown shapes ignored', M, '        if case["unknownShape"]:', '        if False:'),
    ('R-11 unreadable names not counted', M, '    if len(pairs) != len(cases):', '    if False:'),
    ('R-12 the device DerivedData outside the trap folder', S, '      -derivedDataPath "${DEVICE_TMP}/dd-test" -collect-test-diagnostics never \\\n', ''),
    ('R-13 a failed exec exits 0', S, ' or die "cannot run $ARGV[0]: $!\\n"\'', "'"),
    ('R-14 the device bundle not checked', M, '    problems = binary_inventory_problems(keys, plan["enumeration"])\n    problems += bundle_problems(args.tests_dir, args.products)', '    problems = binary_inventory_problems(keys, plan["enumeration"])'),
    ('R-15 an empty device plan allowed', M, '    if kind == "device" and not selected:', '    if False:'),
    ('R-17 the simulator does not name each test', M, '        whole = kind == "simulator" and not name_each_test and len(tests) == len(by_class[cls])', '        whole = kind == "simulator" and len(tests) == len(by_class[cls])'),
    ("R-18 the runner files' commit not checked", M, '    problems = []\n    for relative in RUNNER_FILES:', '    problems = []\n    for relative in ():'),
    ("R-18 the runner files' hashes not compared", M, '    if not plan.get("runnerFiles") or runner_file_hashes(repo) != plan["runnerFiles"]:', '    if False:'),
    ('R-18 approve does not check the runner', M, '    problems += runner_problems(plan, args.repo)\n', ''),
    ('R-19 the gate ignores the plan digest', M, '    if plan_digest(plan) != approval.get("planDigest"):', '    if False:'),
    ('R-19 the gate ignores the ledger', M, '    if not consumed:\n        problems.append', '    if False:\n        problems.append'),
    ('R-19 device_guard without the gate', S, '  runner device-gate --plan "${PLAN}" --approved "${APPROVED}" --repo "${ROOT_DIR}" --tests-dir "${TESTS_DIR}" || return 97\n', ''),
    ('R-19 the plan is not switched to the read-only copy', S, '  PLAN="${DEVICE_TMP}/plan.approved.json"\n  device_devicectl', '  device_devicectl'),
    ('R-19 the plan of the C ABI is not switched to the read-only copy', S, '  PLAN="${DEVICE_TMP}/plan.approved.json"\n\n  echo "[capi-device]', '\n  echo "[capi-device]'),
    ('R-20 only four unknown child kinds', M, '            shapes = sorted({str(c.get("nodeType")) for c in node.get("children", [])} - KNOWN_CASE_CHILDREN)', '            shapes = sorted({str(c.get("nodeType")) for c in node.get("children", [])} & {"Repetition", "Arguments", "Device", "Test Plan Configuration"})'),
    ("R-21 the sample's reply placeholder back to Type a message", SAMPLE, 'textInputPlaceholder: "IosLibraryExample reply"', 'textInputPlaceholder: "Type a message"'),
    ("R-21 the expanded root not checked for the sample's content", SB, '        )), "content of the expanded sample notification")\n        return root', '        ))\n        return root'),
    ('R-21 the reply window not taken again before Send', SB, '        let typed = try exactlyOne(springboard.windows.containing(afterTyping), "reply window")', '        let typed = scope'),
    ('R-3 CB1 presses Allow Paste without the source check', CB, 'try springboard.tapPasteAlertFromKnownSource(SystemLabels.allowPaste)', 'try springboard.tapAlertButton(SystemLabels.allowPaste)'),
    ('C NTK_TEST_IOS_SOURCE_ONLY works when executed', S, 'if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then\n  if [[ "${NTK_TEST_IOS_SOURCE_ONLY:-0}" == 1 ]]; then\n    return 0\n  fi\nelif [[ -n "${NTK_TEST_IOS_SOURCE_ONLY:-}" ]]; then\n  echo "Error: NTK_TEST_IOS_SOURCE_ONLY is for the self-tests that source this file; unset it to run" >&2\n  exit 2\nfi', 'if [[ "${NTK_TEST_IOS_SOURCE_ONLY:-0}" == 1 ]]; then\n  return 0 2>/dev/null || exit 0\nfi'),
    ('device run 1: sim_xcodebuild without the path check', S, '  require_own_paths "${OUT_DIR:-}" "$@" || return 97\n', ''),
    ('device run 1: device_xcodebuild without the path check', S, '  require_own_paths "${DEVICE_TMP:-}" "$@" || return 97\n  capped "${seconds}"', '  capped "${seconds}"'),
    ('device run 1: the simulator may use BUILD_ROOT outside the run', S, '  require_own_paths "${OUT_DIR:-}" "$@" || return 97\n', '  require_own_paths "${BUILD_ROOT}" "$@" || return 97\n'),
    ('device run 1: the device may use BUILD_ROOT', S, '  require_own_paths "${DEVICE_TMP:-}" "$@" || return 97\n  capped "${seconds}"', '  require_own_paths "${BUILD_ROOT}" "$@" || return 97\n  capped "${seconds}"'),
    ('device run 1: the device build outside DEVICE_TMP', S, '  DD_DEVICE="${DEVICE_TMP}/dd-build"\n', '  DD_DEVICE="${BUILD_ROOT}/DerivedData-device"\n'),
    ('device run 1: the simulator build shared between runs', S, 'DD_SIM="${OUT_DIR}/dd-build"\n', 'DD_SIM="${BUILD_ROOT}/DerivedData-simulator"\n'),
    ('device run 1: -derivedDataPath given twice', S, '  if [[ "${derived_count}" -ne 1 ]] || ! path_inside', '  if [[ "${derived_count}" -lt 1 ]] || ! path_inside'),
    ('device run 1: -resultBundlePath given twice', S, '  if [[ "${bundle_count}" -ne 1 ]] || ! path_inside', '  if [[ "${bundle_count}" -lt 1 ]] || ! path_inside'),
    ('device run 1: -derivedDataPath without a value', S, '  if [[ "${derived_count}" -ne 1 ]] || ! path_inside "${root}" "${derived}"; then', '  if [[ "${derived_count}" -ne 1 ]] || { [[ -n "${derived}" ]] && ! path_inside "${root}" "${derived}"; }; then'),
    ('device run 1: the = form and other spellings', S, '    if [[ "${lower}" == *deriveddatapath* || "${lower}" == *resultbundlepath* ]]; then', '    if false; then'),
    ('device run 1: a symlink accepted', S, '    [[ -L "${prefix}" ]] && return 1\n', ''),
    ('device run 1: a test without -resultBundlePath', S, '  if [[ "${action}" == "build-for-testing" ]]; then\n    [[ "${bundle_count}" -eq 0 ]] && return 0\n  fi\n', '  [[ "${bundle_count}" -eq 0 ]] && return 0\n'),
    ('device run 1: the enumeration in the default DerivedData', S, '  -derivedDataPath "${OUT_DIR}/dd-enumerate" -resultBundlePath "${OUT_DIR}/enumerate.xcresult" \\\n', ''),
    ('device run 1: the simulator classes in the default DerivedData', S, '      -derivedDataPath "${OUT_DIR}/dd-test" -parallel-testing-enabled NO', '      -parallel-testing-enabled NO'),
    ('capi-ui: the script lets a device through', S, 'if [[ "${CAPI_UI}" -eq 1 && "${KIND}" != "simulator" ]]; then', 'if false; then'),
    ('capi-ui: the plan lets a device through', M, '    if kind != "simulator":\n        raise RunnerError("the UI tests of the C ABI', '    if False:\n        raise RunnerError("the UI tests of the C ABI'),
    ('capi-ui: other options accepted', S, 'if [[ "${CAPI_UI}" -eq 1 || "${CAPI}" -eq 1 ]]; then', 'if false; then'),
    ('capi-ui: no restart before a call', S, '    capi_restart_simulator\n', ''),
    ('capi-ui: Simulator.app not checked at the start', S, '  runner capi-check-xcode --xcode "${XCODE}"\n  require_no_simulator_app\n', '  runner capi-check-xcode --xcode "${XCODE}"\n'),
    ('capi-ui: Simulator.app not checked before a restart', S, '  capi_restart_simulator() {\n    require_no_simulator_app\n', '  capi_restart_simulator() {\n'),
    ('capi-ui: no deletion before a fresh test', M, '                add("fresh", capi_key_from_enumeration_id(identifier), cls, [identifier], [identifier], True)', '                add("fresh", capi_key_from_enumeration_id(identifier), cls, [identifier], [identifier], False)'),
    ('capi-ui: the script ignores the deletion', S, '      xcrun simctl uninstall "${UDID}" "${CAPI_BUNDLE_ID}" \\\n        || {', '      : \\\n        || {'),
    ('capi-ui: deletes the sample instead', S, '      xcrun simctl uninstall "${UDID}" "${CAPI_BUNDLE_ID}"', '      xcrun simctl uninstall "${UDID}" "${BUNDLE_ID}"'),
    ('capi-ui: the fresh tests all in one run', M, '        if fresh:\n            for identifier in tests:', '        if False:\n            for identifier in tests:'),
    ('capi-ui: unknown classes pass', M, '    if classes != known:\n        problems.append(f"the enumerated classes differ from CAPI_UI_CLASSES', '    if False:\n        problems.append(f"the enumerated classes differ from CAPI_UI_CLASSES'),
    ('capi-ui: the bundle of the app not checked', M, '    require(CAPI_UI_APP_TARGET, f"PRODUCT_BUNDLE_IDENTIFIER = {CAPI_UI_BUNDLE_ID};")\n', ''),
    ('capi-ui: the bundle constant is the host', M, 'CAPI_UI_BUNDLE_ID = "com.jonghyunkim.nativetoolkit.IosLibraryCApiUITestApp"', 'CAPI_UI_BUNDLE_ID = "com.jonghyunkim.nativetoolkit.IosLibraryCApiTestHost"'),
    ('capi-ui: the app imports the Swift API', 'ios/IosLibraryCApiUITestApp/Rows/CommonRows.swift', 'import Foundation\n', 'import Foundation\nimport IosLibrary\n'),
    ('capi-ui: the summary does not stop the script', S, '  runner capi-summary --plan "${PLAN}" --results "${RESULTS}" "${names_args[@]}"\n', '  runner capi-summary --plan "${PLAN}" --results "${RESULTS}" "${names_args[@]}" || true\n'),
    ('capi-ui form: internal import IosLibrary', ROWS, 'import Foundation\n', 'import Foundation\ninternal import IosLibrary\n'),
    ('capi-ui form: public import IosLibrary', ROWS, 'import Foundation\n', 'import Foundation\npublic import IosLibrary\n'),
    ('capi-ui form: package import IosLibrary', ROWS, 'import Foundation\n', 'import Foundation\npackage import IosLibrary\n'),
    ('capi-ui form: import os; import IosLibrary', ROWS, 'import Foundation\n', 'import Foundation\nimport os; import IosLibrary\n'),
    ('capi-ui form: @_spi import IosLibrary', ROWS, 'import Foundation\n', 'import Foundation\n@_spi(X) import IosLibrary\n'),
    ('capi-ui form: a row with a fixed report', ROWS, 'report(String(ntk_last_system_code()))', 'report("0")'),
    ('capi-ui form: ntk_ only in a comment', ROWS, 'report(String(ntk_last_system_code()))', 'report("0") // ntk_last_system_code()'),
    ('capi-ui form: UIPasteboard in a row', ROWS, 'report(String(ntk_last_system_code()))', 'UIPasteboard.general.string = "x"; report(String(ntk_last_system_code()))'),
    ('capi-ui form: a .m file', 'ios/IosLibraryCApiUITestApp/Extra.m', '', '#import <IosLibrary/IosLibrary.h>\n'),
    ('capi-ui check: a row is not checked', M, '        problems += _capi_row_problems(relative, tokens, functions)\n', ''),
    ('capi-ui check: the forbidden names not checked', M, '            if token.kind in ("ident", "eident") and token.text in CAPI_APP_FORBIDDEN_NAMES:', '            if False:'),
    ('capi-ui check: other languages pass', M, '            problems.append(f"{relative}: the app holds Swift sources only', '            continue\n            problems.append(f"{relative}: the app holds Swift sources only'),
    ('capi-ui simulator only: SDKROOT and platforms not required', M, '        for setting in CAPI_SIMULATOR_ONLY_SETTINGS:\n            require(target, setting)\n', ''),
    ('capi-ui simulator only: a team passes', M, '            if "DEVELOPMENT_TEAM" in block:', '            if False:'),
    ('capi-ui simulator only: setUpWithError not final', BASE, 'final override func setUpWithError', 'override func setUpWithError'),
    ('capi-ui simulator only: launchApp without the guard', BASE, '        try Self.requireSimulator()\n        let app = CApiUITestApp(', '        let app = CApiUITestApp('),
    ('capi-ui simulator only: the tests not checked', M, '    problems += capi_test_source_problems(args.tests_dir)\n', ''),
    ('capi-ui binary: not checked', S, '  runner capi-check-binary --nm', '  : runner capi-check-binary --nm'),
    ('capi-ui binary: only the main executable read', S, '    nm -u "${CAPI_DYLIB}" >> "${OUT_DIR}/app-nm.txt"\n    otool -L "${CAPI_DYLIB}" >> "${OUT_DIR}/app-otool.txt"\n', '    :\n'),
    ('capi-ui binary: only the dylib read', S, '  nm -u "${CAPI_MAIN}" >> "${OUT_DIR}/app-nm.txt"\n', ''),
    ('capi-ui binary: the executable may be missing', S, '  [[ -f "${CAPI_MAIN}" ]] || { echo "Error: the built app has no executable: ${CAPI_MAIN}" >&2; exit 1; }\n  nm -u "${CAPI_MAIN}" >> "${OUT_DIR}/app-nm.txt"\n  otool -L "${CAPI_MAIN}" >> "${OUT_DIR}/app-otool.txt"\n', '  if [[ -f "${CAPI_MAIN}" ]]; then\n    nm -u "${CAPI_MAIN}" >> "${OUT_DIR}/app-nm.txt"\n    otool -L "${CAPI_MAIN}" >> "${OUT_DIR}/app-otool.txt"\n  fi\n'),
    ('capi-ui binary: the dylib may be missing', S, ' && [[ ! -f "${CAPI_DYLIB}" ]]; then', ' && false; then'),
    ('capi-ui restart: no time limit on the state query', S, '    capped 120 xcrun simctl list -j devices > "${OUT_DIR}/simctl-restart.json" \\\n', '    xcrun simctl list -j devices > "${OUT_DIR}/simctl-restart.json" \\\n'),
    ('capi-ui restore: no warning', S, '    if [[ "${state}" != "Shutdown" ]]; then\n      echo "Warning: ${UDID} was shut down', '    if false; then\n      echo "Warning: ${UDID} was shut down'),
    ('capi-ui guards: the simulator check does not throw', BASE, '        throw CApiUITestError("the UI tests of the C ABI run on the simulator only; nothing was done")\n', ''),
    ('capi-ui guards: the alert check does not throw', BASE, '            throw CApiUITestError("the test left a system alert open; nothing was pressed")\n', ''),
    ('capi-ui check: dlopen dropped from the table', M, '"NSClassFromString", "objc_getClass", "dlopen", "dlsym",', '"NSClassFromString", "objc_getClass", "dlsym",'),
    ('capi-ui binary: Swift symbols pass', M, '    if swift:\n        problems.append', '    if False:\n        problems.append'),
    ('capi-ui binary: the C set not compared', M, '    if imported != set(calls):', '    if False:'),
    ('capi-ui binary: IosLibrary may be loaded', M, '    if "IosLibrary.framework/" in otool_text:', '    if False:'),
    ('capi-ui xcode: not checked', S, 'if [[ "${CAPI_UI}" -eq 1 ]]; then\n  runner capi-check-xcode --xcode "${XCODE}"\n', 'if [[ "${CAPI_UI}" -eq 1 ]]; then\n'),
    ('coverage xcode: not checked', S, 'if [[ "${COVERAGE}" -eq 1 ]]; then\n  runner capi-check-xcode --xcode "${XCODE}"\n', 'if [[ "${COVERAGE}" -eq 1 ]]; then\n'),
    ('capi-ui xcode: any version passes', M, '    if re.match(r"Xcode " + re.escape(CAPI_UI_XCODE) + r"(\\.\\d+)? ", xcode + " "):', '    if True:'),
    ('capi-ui restart: no warning', S, '  if [[ "${INITIAL_SIM_STATE}" == "Booted" ]]; then\n    echo "Warning: --capi-ui', '  if false; then\n    echo "Warning: --capi-ui'),
    ('capi-ui restart: the state not confirmed', S, '    if [[ "${state}" != "Shutdown" ]]; then\n      echo "Error: ${UDID} did not shut down', '    if false; then\n      echo "Error: ${UDID} did not shut down'),
    ('capi-ui restart: a failed boot ignored', S, '    capped 300 xcrun simctl bootstatus "${UDID}" -b > /dev/null \\\n      || { echo "Error: ${UDID} did not boot (simctl bootstatus failed)" >&2; exit 1; }', '    capped 300 xcrun simctl bootstatus "${UDID}" -b > /dev/null || true'),
    ('capi-ui deletion: a kept permission ignored', S, '      finish_deletion "${CAPI_BUNDLE_ID}" "${CAPI_APP}" || exit 1\n', ''),
    ('capi-ui deletion: a permission that never goes passes', S, 'after its deletion" >&2\n  return 1\n', 'after its deletion" >&2\n  return 0\n'),
    ('capi-ui deletion: the settings of any app count', S, 'grep -F "<key>$1</key>"', 'grep -F "$1"'),
    ('sample: a kept permission ignored', S, '      finish_deletion "${BUNDLE_ID}" "${DD_SIM}/Build/Products/Debug-iphonesimulator/IosLibraryExample.app" || exit 1\n', ''),
    ('Device Hub not checked before the sample', S, 'require_no_simulator_app() {\n  local status=0\n  pgrep -x \'Simulator|DeviceHub\'', 'require_no_simulator_app() {\n  local status=0\n  pgrep -x Simulator'),
    ('capi-ui restart: a failed deletion ignored', S, '        || { echo "Error: could not delete ${CAPI_BUNDLE_ID} from ${UDID} (simctl uninstall failed)" >&2; exit 1; }', '        || true'),
    ('capi-ui build: a failed build ignored', S, '    > "${OUT_DIR}/build-simulator.log" 2>&1 || { echo "Error: the simulator build failed (${OUT_DIR}/build-simulator.log)" >&2; exit 1; }\n  XCTESTRUN="$(ls', '    > "${OUT_DIR}/build-simulator.log" 2>&1 || true\n  XCTESTRUN="$(ls'),
    ('C the harness stops moving the ledger', H, '    code = code.replace(LEDGER_HOME, f"pathlib.Path({str(root)!r})")\n', ''),
]


def snapshot(directory):
    """The real ledger folder: None when it does not exist, else each file's hash."""
    if not directory.exists():
        return None
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(directory.iterdir()) if p.is_file()}


def prepare_copy(root, relative=None, old=None, new=None):
    """Copies what the self-tests read into root, applies one mutation, and moves the copy's
    ledger into root. Returns False when the mutation's text is not found exactly once."""
    for part in COPIED:
        source, target = REPO / part, root / part
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        else:
            shutil.copy(source, target)
    applied = True
    if relative is not None:
        path = root / relative
        text = path.read_text(encoding="utf-8") if path.exists() or old != "" else ""
        if old == "":
            path.write_text(new, encoding="utf-8")
        elif text.count(old) != 1:
            applied = False
        else:
            path.write_text(text.replace(old, new), encoding="utf-8")
    runner = root / M
    code = runner.read_text(encoding="utf-8")
    code = code.replace(LEDGER_HOME, f"pathlib.Path({str(root)!r})")
    if "getpwuid" in code:
        raise RuntimeError("the copy of the runner could still reach the real ledger; update LEDGER_HOME")
    runner.write_text(code, encoding="utf-8")
    return applied


def run_one(title, relative, old, new):
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        if not prepare_copy(root, relative, old, new):
            return "NOT APPLIED"
        finished = subprocess.run([sys.executable, "-m", "unittest", "scripts.ios.tests.test_ios_ui_runner"], cwd=root,
                                  capture_output=True, text=True, timeout=900, env=dict(os.environ, HOME=str(root)),
                                  stdin=subprocess.DEVNULL)
        failing = sorted({line.split(" ")[1] for line in finished.stderr.splitlines()
                          if line.startswith(("FAIL:", "ERROR:"))})
        return ("CAUGHT " if finished.returncode else "SURVIVED ") + ", ".join(failing[:3])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", default="", help="comma-separated parts of titles")
    args = parser.parse_args()
    before = snapshot(REAL_LEDGER_DIR)
    bad = 0
    for title, relative, old, new in MUTATIONS:
        if args.only and title != MUTATIONS[0][0] and not any(o in title for o in args.only.split(",")):
            continue
        outcome = run_one(title, relative, old, new)
        expected = "SURVIVED" if title == MUTATIONS[0][0] else "CAUGHT"
        bad += not outcome.startswith(expected)
        print(f"{'ok ' if outcome.startswith(expected) else 'BAD'} {title}: {outcome}", flush=True)
        if title == MUTATIONS[0][0] and not outcome.startswith(expected):
            # Tests that fail on the unchanged copy would count every mutation as caught.
            print("BAD the self-tests do not pass on the unchanged copy, so nothing can be told from the mutations")
            break
    after = snapshot(REAL_LEDGER_DIR)
    if before != after:
        print(f"BAD the real ledger changed during the run: {before} -> {after}")
        bad += 1
    else:
        print(f"ok  the real ledger is unchanged ({'absent' if after is None else 'present'})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
