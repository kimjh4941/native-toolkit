"""Mutation runs of the macOS UI test runner (macOS UI test design, chapter 7: the runner's rows).

Breaks one decision at a time in a copy of the runner (scripts/mac/mac_ui_runner.py, scripts/mac/test_mac.sh,
the self-tests and their fixtures, the UI test folder, the sample's sources and the project file, the
capi UI tests, their app, the C ABI's test folders, the capi project file and the table of removed
tests: `COPIED`) and runs scripts/mac/tests/test_mac_ui_runner.py there. Every mutation must be caught;
the first entry changes nothing and must survive. Nothing runs on this Mac at all, and nothing uses the
VM's screen (no UI test, no xcodebuild).

It runs only in the VM (it checks kern.hv_vmm_present and hw.model first and refuses elsewhere): the
broken copies are never run on this Mac (design 7; review v1: Claude A-3, Codex B-4). Not a unit test.
In the VM, from a copy of the files above:
    /usr/bin/python3 scripts/mac/tests/mac_ui_runner_mutations.py [--only <part of a title>,...]
"""

import argparse
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[3]
M = "scripts/mac/mac_ui_runner.py"
S = "scripts/mac/test_mac.sh"
NC = "mac/MacLibraryExample/MacLibraryExampleUITests/Support/NotificationCenterUI.swift"
# Everything the self-tests read. Since the capi profile (TB-4 to TB-7) and the table of removed tests (6474110c),
# they also read the capi UI tests, their app (its `*Rows.swift` and gate), the gates of the unit tests and their host,
# the capi project file and the committed table; without them the baseline failed in the copy (stage 3). The
# self-test test_mac_ui_runner_mutations.py runs the self-tests, records every path in the repository they open or
# list, and checks that each is under an entry here.
COPIED = ("scripts/common/feature_names.py", "scripts/common/test_features.json",
          "scripts/mac/mac_ui_runner.py", "scripts/mac/test_mac.sh",
          "scripts/mac/baselines/test_mac.baseline.removed.json",
          "scripts/mac/tests/test_mac_ui_runner.py", "scripts/mac/tests/fixtures/mac_ui_runner",
          "mac/MacLibraryExample/MacLibraryExampleUITests", "mac/MacLibraryExample/MacLibraryExample",
          "mac/MacLibraryExample/MacLibraryExample.xcodeproj/project.pbxproj",
          "mac/MacLibraryCApiUITests", "mac/MacLibraryCApiUITestApp", "mac/MacLibraryCApiTestHost",
          "mac/MacLibraryCApiTests", "mac/MacLibraryCApiHostlessTests",
          "mac/MacLibraryCApi/MacLibraryCApi.xcodeproj/project.pbxproj",
          "mac/MacLibraryCApi/include/NativeToolkitC/Common.h")

MUTATIONS = [
    ("baseline: no mutation (must survive)", None, None, None),
    # Pillar 1: the selection.
    ("pillar 1: deferred tests selected without their targets", M,
     "    if all(t in verified_targets for t in targets):", "    if True:"),
    ("pillar 1: the Reply target forgotten for N24", M,
     "(\"macDeferred\", (\"notificationMenuItem\", \"replyInBanner\")),\n    \"NotificationColdStartUITests/testNC3",
     "(\"macDeferred\", (\"notificationMenuItem\",)),\n    \"NotificationColdStartUITests/testNC3"),
    ("pillar 1: OS-only tests run on another OS", M,
     "    if key in OS_ONLY_TESTS and OS_ONLY_TESTS[key] != os_major:", "    if False:"),
    ("pillar 1: qualification probes in a normal run", M,
     "    if key in qualification_tests:\n        return \"qualificationOnly\"", "    if False:\n        return \"qualificationOnly\""),
    ("pillar 1: an empty -only-testing list", M,
     "    if not names:\n        raise RunnerError(f\"{invocation.get('name')}: refusing",
     "    if False:\n        raise RunnerError(f\"{invocation.get('name')}: refusing"),
    ("pillar 1: a class named on its own", M,
     "        if not name.startswith(UI_TARGET + \"/\") or name.count(\"/\") != 2 or not name.endswith(\"()\"):",
     "        if not name.startswith(UI_TARGET + \"/\"):"),
    ("pillar 1: the watch not first of the notification tests", M,
     "                tests = [watch] + [t for t in tests if t != watch]", "                pass"),
    ("pillar 1: notification tests without the watch", M,
     "            (not WATCH_TEST or enumeration_id_from_key(WATCH_TEST) not in selected):", "            False:"),
    ("pillar 1: a unit call of anything but a whole unit target", M,
     "        if name not in UNIT_TARGETS:\n            raise RunnerError(f\"{name}: not a unit target\")",
     "        if False:\n            raise RunnerError(f\"{name}: not a unit target\")"),
    # Pillar 2: the declarations and the sources.
    ("pillar 2: a missing declaration passes", M,
     "    if missing:\n        problems.append(f\"tests without a declaration", "    if False:\n        problems.append(f\"tests without a declaration"),
    ("pillar 2: the classes not checked", M, "    if classes != known_classes():", "    if False:"),
    ("pillar 2: class minimums not checked", M, "        if not minimum <= set(categories):", "        if False:"),
    ("pillar 2: a renamed test of a table passes", M,
     "    undeclared = sorted(table_keys() - set(declarations))", "    undeclared = []"),
    ("pillar 2: frozen methods not checked", M, "        if sorted(methods) != sorted(frozen):", "        if False:"),
    ("pillar 2: frozen files not hashed", M,
     "        if actual != expected:\n            problems.append(f\"{relative} differs from the frozen file",
     "        if False:\n            problems.append(f\"{relative} differs from the frozen file"),
    ("pillar 2: #if allowed", M,
     "ALLOWED_POUND = {\"available\",", "ALLOWED_POUND = {\"if\", \"endif\", \"else\", \"elseif\", \"available\","),
    ("pillar 2: dangerous names allowed in test files", M,
     "            if count != allowed and (count or allowed):", "            if False:"),
    ("pillar 2: the typeKey receiver not checked (B-15)", M,
     "            if role == \"test\" and allowance is not None and not receiver_ok:", "            if False:"),
    ("pillar 2: identifier strings allowed in test files", M,
     "                if role == \"test\":\n                    problem(t, \"an identifier string", "                if False:\n                    problem(t, \"an identifier string"),
    ("pillar 2: a non-final test class", M,
     "        if modifiers != [\"final\"] or attributes or inherits != [\":\", BASE_CLASS]:",
     "        if inherits != [\":\", BASE_CLASS]:"),
    ("pillar 2: async tests allowed", M,
     "    shape_ok = after[:2] == [\"(\", \")\"] and (after[2] == \"{\" or after[2:4] == [\"throws\", \"{\"])",
     "    shape_ok = True"),
    ("pillar 2: an untrusted Support file allowed", M,
     "        if relative.startswith(\"Support/\") and relative not in TRUSTED_FILES:", "        if False:"),
    ("pillar 2: trusted changes not seen", M,
     "        if actual != expected:\n            changes.append", "        if False:\n            changes.append"),
    ("pillar 2: the bundled table not compared", M,
     "    differing = [p for p in bundle_paths if file_sha256(p) != expected]", "    differing = []"),
    ("pillar 2: the binary inventory not compared", M, "    if only_binary or only_enumeration:", "    if False:"),
    ("pillar 2: regex literals lexed as division", M,
     "        elif c == \"/\" and _regex_may_start(tokens) and _bare_regex_end(text, i) is not None:", "        elif False:"),
    # The VM's qualification and binding.
    ("VM: --no-clipboard not checked", M, "    if \"--no-clipboard\" not in args:", "    if False:"),
    ("VM: --dir not checked", M, "    for flag in (\"--dir\", \"--net-bridged\"):", "    for flag in (\"--net-bridged\",):"),
    ("VM: the zsh line counted as tart", M,
     "        if not (exe.endswith(\"/tart\") or exe == \"tart\" or exe.endswith(\"/tart.app/Contents/MacOS/tart\")):",
     "        if \"tart\" not in line:"),
    ("VM: two tart runs accepted", M, "    if len(runs) != 1:", "    if not runs:"),
    ("VM: accounts not checked", M, "        (\"accountsOnlySystem\", accounts_ok),", "        (\"accountsOnlySystem\", True),"),
    ("VM: an authenticated account of any listed type", M,
     "            elif str(entry.get(\"authenticated\")) == \"1\" and not VM_ALLOWED_ACCOUNT_TYPES[kind]:", "            elif False:"),
    ("VM: the identity not bound", M,
     "        (\"identity\", isinstance(get(\"platformUUID\"), str) and",
     "        (\"identity\", True or isinstance(get(\"platformUUID\"), str) and"),
    ("VM: the screen's scale not checked (N42)", M, "        (\"display\", get(\"display\") == VM_DISPLAY),", "        (\"display\", True),"),
    ("VM: hv_vmm_present not checked", M, "        (\"hvVmmPresent\", get(\"hvVmmPresent\") == \"1\"),", "        (\"hvVmmPresent\", True),"),
    ("VM: the boot session not compared", S,
     "[ \\\"\\$s\\\" = '${VM_SESSION}' ] && \\\n[ -n \\\"\\$s\\\" ] && ", ""),
    ("VM: the boot session not read in qualification", M,
     '         and isinstance(get("bootSession"), str) and', '         and True or isinstance(get("bootSession"), str) and'),
    ("VM: the identity check removed from ssh", S,
     "$(vm_identity_check) || {", "true || {"),
    ("VM: the boot time not compared (B-2)", S,
     " && [ \\\"\\$b\\\" -ge 0 ] && \\\n[ \\$((b - ${VM_BOOT})) -ge -${VM_BOOT_SLACK} ] && [ \\$((b - ${VM_BOOT})) -le ${VM_BOOT_SLACK} ]\"",
     "\""),
    ("VM: the UUID not compared (2026-11-28 slack)", S,
     "[ \\\"\\$u\\\" = '${VM_UUID}' ] && [ \\\"\\$s\\\"", "[ \\\"\\$s\\\""),
    ("VM: the boot slack widened to minutes (2026-11-28)", S,
     'VM_BOOT_SLACK="5"', 'VM_BOOT_SLACK="600"'),
    ("VM: a boot time that is not a number taken as 0 (2026-11-28)", S,
     "in ''|*[!0-9]*) b=-1 ;; esac", "in ''|*[!0-9]*) b=${VM_BOOT} ;; esac"),
    ("VM: tart not checked again before a command (B-2)", S,
     "  ps -axo args= | runner tart-check --ps - --vm \"${VM_NAME}\" || exit 96\n", ""),
    ("VM: the user's ssh config used (C-7)", S, "  ssh -F /dev/null -i", "  ssh -i"),
    ("in-VM: the UUID not checked (B-1)", S,
     "== \"$3\" ]] \\\n    || { echo \"Error: --in-vm runs only in the qualified VM\" >&2; exit 96; }",
     "== \"$3\" ]] \\\n    || true"),
    # The output boundary (3.4).
    ("output: any NTK-STEP passes", M,
     "        if m.group(1) in step_vocabulary_values:\n            codes.append(f\"NTK-STEP:{m.group(1)}\")",
     "        if True:\n            codes.append(f\"NTK-STEP:{m.group(1)}\")"),
    ("output: any precondition name passes (C-8)", M,
     "        if m.group(1) in PRECONDITION_NAMES:\n            codes.append", "        if True:\n            codes.append"),
    ("output: any code name accepted in a record (C-8)", M,
     "        if (code.startswith(\"NTK-PRECONDITION:\") and name not in PRECONDITION_NAMES) or \\",
     "        if False and \\"),
    ("output: extra keys accepted", M,
     "    if not isinstance(record, dict) or not set(record) <= allowed_keys or \"test\" not in record or \"result\" not in record:",
     "    if not isinstance(record, dict) or \"test\" not in record or \"result\" not in record:"),
    ("output: any code accepted", M,
     "    if not isinstance(codes, list) or not all(isinstance(c, str) and _PUBLIC_CODE.match(c) for c in codes):",
     "    if not isinstance(codes, list):"),
    ("output: the failure text shown", M,
     "        record = {\"test\": f\"{target}/{key}\", \"result\": outcome, \"kind\": outcome, \"codes\": codes}",
     "        record = {\"test\": f\"{target}/{key}\", \"result\": outcome, \"kind\": outcome, \"codes\": codes + ([case[\"message\"]] if case[\"message\"] else [])}"),
    ("output: a traceback shows paths (B-13)", M,
     "    except Exception as e:  # noqa: BLE001", "    except ZeroDivisionError as e:  # noqa: BLE001"),
    # Results.
    ("results: duplicates ignored", M, "    if duplicates(result_keys):\n        problems.append", "    if False:\n        problems.append"),
    ("results: missing names ignored", M,
     "    if missing:\n        problems.append(f\"named but not in the results", "    if False:\n        problems.append(f\"named but not in the results"),
    ("results: unknown children trusted", M,
     "        if case[\"unknownShape\"]:\n            pseudo(\"unknownShape\")", "        if False:\n            pseudo(\"unknownShape\")"),
    ("results: a gated skip passes", M,
     "        if \"NTK-GATED:\" in reason or \"NTK-PRECONDITION:\" in reason:\n            return \"failed\"",
     "        if \"NTK-GATED:\" in reason or \"NTK-PRECONDITION:\" in reason:\n            return \"skipped\""),
    ("results: any skip passes", M, "                return \"skipped\"\n        return \"failed\"", "                return \"skipped\"\n        return \"skipped\""),
    ("results: the summary not compared", M,
     "    if summary_text is None or summary_problems(summary_text, cases):", "    if summary_text is None:"),
    ("results: not-run tests count as passed", M,
     "    return [public_record({\"test\": f\"{UI_TARGET}/{k}\", \"result\": \"failed\", \"kind\": kind",
     "    return [public_record({\"test\": f\"{UI_TARGET}/{k}\", \"result\": \"passed\", \"kind\": kind"),
    ("unit: the planned set not compared (A-8)", M,
     "    if expected is not None and (sorted(set(keys)) != sorted(set(expected)) or duplicates(list(expected))):",
     "    if False:"),
    ("unit: unknown children trusted (A-8)", M,
     "        if set(case[\"unknownShape\"]) - UNIT_CASE_CHILDREN:", "        if False:"),
    ("unit: folded names accepted (B-16)", M,
     "    if duplicates(keys):\n        problems.append(\"readable\")", "    if False:\n        problems.append(\"readable\")"),
    ("completeness: a planned test without a record (A-7)", M,
     "    if sorted(set(ui)) != sorted(set(expected)):", "    if False:"),
    ("completeness: a test twice (A-7)", M,
     "    if duplicates(ui):\n        problems.append(\"a test has more than one record\")",
     "    if False:\n        problems.append(\"a test has more than one record\")"),
    ("completeness: a missing runner result (A-7)", M,
     "        if name not in names and not (stopped and name.endswith(\"#buttonCoverage\")):", "        if False:"),
    # The order of the shell (design 7 "中断").
    ("shell: the trap after the run's output", S,
     "  trap on_exit EXIT\n  trap 'exit 130'",
     "  trap 'exit 130'"),
    ("shell: the private folder kept", S, "  rm -rf \"${PRIVATE}\"\n  exit \"${code}\"", "  exit \"${code}\""),
    ("shell: a VM call without results goes on (A-7)", S,
     "    if [[ \"${rc}\" != 0 || \"$((status + passed))\" == 0 ]]; then", "    if false; then"),
    ("shell: the watch passes without a pass (A-7)", S,
     "    elif [[ \"${stage}\" == watch && ( \"${status}\" != 0 || \"${passed}\" != 1 ) ]]; then",
     "    elif [[ \"${stage}\" == watch && \"${status}\" != 0 ]]; then"),
    ("shell: the process list written to the results (A-9)", S,
     "  ps -axo args= | runner vm-qualify", "  ps -axo args= > \"${OUT}/.ps.txt\"; cat \"${OUT}/.ps.txt\" | runner vm-qualify"),
    # U-30: classify_reply_state.
    ("reply: the banner-sized precondition dropped", M,
     "    if len(before) != 1 or len(holding_before) != 1 or not _contains(bound, holding_before[0]):",
     "    if len(before) != 1 or len(holding_before) != 1:"),
    ("reply: an added window not the list", M, "    if len(after) > len(before):\n        return \"list\"", "    if False:\n        return \"list\""),
    ("reply: growth past the margin not the list", M,
     "    if len(holding_after) == 1 and not _contains(bound, holding_after[0]):\n        return \"list\"",
     "    if False:\n        return \"list\""),
    ("reply: a field that is not focused accepted", M, "    if len(focused) == 1 and len(in_root) == 1:", "    if len(in_root) == 1:"),
    ("reply: two fields accepted", M, "    if len(focused) == 1 and len(in_root) == 1:", "    if len(focused) >= 1:"),
    ("reply: the margin boundary moved", M,
     "    return ox <= ix and oy <= iy and ix + iw <= ox + ow and iy + ih <= oy + oh",
     "    return ox < ix and oy < iy and ix + iw < ox + ow and iy + ih < oy + oh"),
    # The baseline, the coverage and the fixture.
    ("baseline: a run with failures saved", M, "    if failed:\n        return \"the run has failures\"", "    if False:\n        return \"the run has failures\""),
    ("baseline: a run with missing tests saved (A-7)", M,
     "    if executed is None or sorted(executed) != eligible:", "    if False:"),
    ("baseline: lost tests saved (A-7)", M, "    if lost:\n        return \"tests that passed", "    if False:\n        return \"tests that passed"),
    ("baseline: excluded changes hidden", M, "            if current_excluded.get(t) != baseline_excluded.get(t):", "            if False:"),
    ("baseline: lost coverage not reported", M,
     "            if baseline_results[t] == \"passed\":\n                lost.append(t)", "            if False:\n                lost.append(t)"),
    ("coverage: more than one attachment accepted", M, "        if len(files) != 1:", "        if not files:"),
    ("coverage: unpressed buttons accepted", M, "    if not_pressed:\n        problems.append", "    if False:\n        problems.append"),
    ("fixture: a changed item accepted", M, "        if before.get(name) != after.get(name):", "        if False:"),
    ("fixture: a symlink accepted", M, "    if \"symlink\" in before.values() or \"symlink\" in after.values():", "    if False:"),
    ("fixture: an existing folder reused (A-10)", M,
     "    except FileExistsError:\n        raise RunnerError(\"the fixture folder already exists; not reusing it\")",
     "    except FileExistsError:\n        pass"),
    ("fixture: a symlinked root accepted (A-10)", M,
     "    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():",
     "    if not stat.S_ISDIR(os.stat(root).st_mode):"),
    ("in-VM: a caller's flag skips the restart (v2 A-1)", S,
     "  if [[ \"$1\" == \"--in-vm\" ]]; then\n    exec /usr/bin/env -i", "  if [[ \"$1\" == \"--in-vm\" && -z \"${SKIP:-}\" ]]; then\n    exec /usr/bin/env -i"),
    ("in-VM: no restart at all (v2 A-1)", S,
     "  if [[ \"$1\" == \"--in-vm\" ]]; then\n    exec /usr/bin/env -i", "  if false; then\n    exec /usr/bin/env -i"),
    ("in-VM: the started side trusts any environment (v2 A-1)", S,
     "  [[ -o privileged && -z \"$(declare -F)\" && \"${PATH}\" == \"/usr/bin:/bin:/usr/sbin:/sbin\" && \"${LC_ALL:-}\" == C ]] \\\n    ||",
     "  true \\\n    ||"),
    ("in-VM: extra variables accepted after the restart (v2 A-1)", S,
     "    case \"${__name}\" in HOME|USER|LOGNAME|LC_ALL|PATH|PWD|SHLVL|OLDPWD|_) ;; *) echo",
     "    case \"${__name}\" in *) ;; esac; case x in y) echo"),
    ("in-VM: hv_vmm_present not checked in the prelude (A-1)", S,
     "if [[ \"${1:-}\" == \"--in-vm\" || \"${1:-}\" == \"--in-vm-clean\" ]]; then\n  [[ \"$(/usr/sbin/sysctl -n kern.hv_vmm_present 2>/dev/null)\" == \"1\" ]]",
     "if [[ \"${1:-}\" == \"--in-vm\" || \"${1:-}\" == \"--in-vm-clean\" ]]; then\n  [[ \"1\" == \"1\" ]]"),
    ("in-VM: the model not checked in the prelude (A-1)", S,
     "  case \"$(/usr/sbin/sysctl -n hw.model 2>/dev/null)\" in VirtualMac*) ;; *) echo \"Error: --in-vm runs only in the VM\" >&2; exit 96 ;; esac\n  [[ $# -ge 4",
     "  [[ $# -ge 4"),
    ("in-VM: the UUID not checked in the prelude (B-1)", S,
     "== \"$4\" ]] \\\n    || { echo \"Error: --in-vm runs only in the qualified VM\" >&2; exit 96; }",
     "== \"$4\" ]] \\\n    || true"),
    ("results: two destinations accepted", M,
     "    if len(devices) != 1 or not isinstance(devices[0], dict):\n        return False", "    if not devices:\n        return False"),
    ("results: a device that is not a Mac accepted (v2 C-4)", M,
     "    if device.get(\"platform\") != \"macOS\" or device.get(\"architecture\") != \"arm64\" or not device.get(\"deviceId\"):\n        return False",
     "    if False:\n        return False"),
    ("completeness: a unit target without records (A-7)", M,
     "        if not got and not any(r[\"test\"].startswith(u[\"target\"] + \"#\") for r in records):", "        if False:"),
    ("completeness: unit records not compared with the plan (v2 B-1)", M,
     "        elif \"expected\" in u and (sorted(set(got)) != sorted(set(u[\"expected\"])) or duplicates(got)):", "        elif False:"),
    ("unit: the destination not checked (v2 B-1)", M,
     "    if not destination_ok(tests_text, summary_text):\n        problems.append(\"destination\")", "    if False:\n        problems.append(\"destination\")"),
    ("unit: the summary not compared (v2 B-1)", M,
     "    if summary_text is not None and summary_problems(summary_text, cases):", "    if False:"),
    ("unit: argument results not checked (v2 B-1)", M,
     "        elif result == \"Passed\" and child.get(\"result\") != \"Passed\":", "        elif False:"),
    ("unit: an unknown bundle dropped silently (v2 B-1)", M,
     "            problems.append(\"otherBundle\")  # any bundle", "            pass  # any bundle"),
    ("unit: disabled tests accepted (v2 B-1)", M,
     "    if values[0].get(\"disabledTests\"):\n        raise RunnerError(\"the enumeration lists disabled tests\")\n    keys = []",
     "    keys = []"),
    ("private: a running owner's folder removed (v2 B-3)", M,
     "        elif (owner.get(\"pid\"), owner.get(\"start\")) not in alive:", "        else:"),
    ("private: a folder just made removed (v2 B-3)", M,
     "            if made is not None and now - made > grace:", "            if True:"),
    ("baseline: executed in another form (v2 B-5)", M,
     "    executed = sorted(t.split(\"/\", 1)[1] for t in results if t.startswith(UI_TARGET + \"/\"))",
     "    executed = sorted(t for t in results if t.startswith(UI_TARGET + \"/\"))"),
    ("output: paths shown in messages (v2 B-6, v3 A-5)", M,
     "    return WITHHELD if _PATH_START.search(text) else text", "    return text"),
    ("output: a path after a bracket not seen (v3 A-5)", M,
     "_PATH_START = re.compile(r\"(^|[^A-Za-z0-9._-])(/|~/)\")", "_PATH_START = re.compile(r\"(^|[\\s])(/|~/)\")"),
    ("VM: tart and the peer not bound (v2 B-2)", M,
     "         str(get(\"tartMacAddress\") or \"\").lower() == get(\"macAddress\").lower()),", "         True),"),
    ("shell: HUP not trapped", S,
     "  trap 'exit 130' INT; trap 'exit 143' TERM; trap 'exit 129' HUP\n",
     "  trap 'exit 130' INT; trap 'exit 143' TERM\n"),
    ("shell: perl signals the group after it reaped the leader (v2 A-2)", S,
     "    return if $gone->();\n    kill \"TERM\", -$pid;", "    kill \"TERM\", -$pid;"),
    ("shell: perl KILLs the group without looking again (v3 A-1)", S,
     "    return if $gone->();\n    kill \"KILL\", -$pid;", "    kill \"KILL\", -$pid;"),
    ("shell: the VM's copy not compared with the plan's tree (v3 A-4)", S,
     "Codex A-4).\n  [[ \"$(vm_op tree-hash \"${RUN_ID}\")\" == \"${mac_tree}\" && ", "Codex A-4).\n  [[ "),
    ("shell: the C ABI's VM copy not compared with the tree", S,
     "run_vm_capi() {\n  local head mac_tree variant rc used vm_xcode capi_xcodes=()\n  head=\"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\"\n  mac_tree=\"$(runner tree-hash --repo \"${ROOT_DIR}\")\"\n  vm_qualify\n  vm_push\n  [[ \"$(vm_op tree-hash \"${RUN_ID}\")\" == \"${mac_tree}\" && ", "run_vm_capi() {\n  local head mac_tree variant rc used vm_xcode capi_xcodes=()\n  head=\"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\"\n  mac_tree=\"$(runner tree-hash --repo \"${ROOT_DIR}\")\"\n  vm_qualify\n  vm_push\n  [[ "),
    ("shell: the coverage's VM copy not compared with the tree", S,
     "run_vm_coverage() {\n  local head mac_tree part rc\n  head=\"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\"\n  mac_tree=\"$(runner tree-hash --repo \"${ROOT_DIR}\")\"\n  vm_qualify\n  vm_push\n  [[ \"$(vm_op tree-hash \"${RUN_ID}\")\" == \"${mac_tree}\" && ", "run_vm_coverage() {\n  local head mac_tree part rc\n  head=\"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\"\n  mac_tree=\"$(runner tree-hash --repo \"${ROOT_DIR}\")\"\n  vm_qualify\n  vm_push\n  [[ "),
    ("shell: left private folders not removed (v2 B-3)", S,
     "runner private --scan-root \"${SCAN_ROOT}\" --dir \"${PRIVATE}\"\n", ""),
    # Review v3.
    ("v3 A-3: fewer runs of a test not compared", M,
     "                if current_runs[t] < baseline_runs[t]:", "                if False:"),
    ("v3 A-3: fewer runs of a target not compared", M,
     "            if any(t.split(\"/\", 1)[0] == target for t in current_runs) and now != total:", "            if False:"),
    ("v3 A-3: the runs not handed to the comparison", M,
     "    return unit_runs(results), baseline.get(\"runs\"),", "    return {}, baseline.get(\"runs\"),"),
    ("v3 A-3: the counts without the expanded runs", M,
     "        bucket[\"runs\"] = bucket.get(\"runs\", 0) + n", "        pass"),
    ("v3 A-4: a baseline saved from another tree", M,
     "    return tree_hash(repo, [\"mac\"]) != plan[\"macTree\"] or _head(repo) != plan[\"head\"]", "    return False"),
    ("v3 B-2: another device in the summary", M,
     "        if configured and configured != [device[\"deviceId\"]]:", "        if False:"),
    ("v3 B-4: the facts not read again after the restart", S,
     "if [[ \"${1:-}\" == \"--in-vm\" || \"${1:-}\" == \"--in-vm-clean\" ]]; then\n  [[",
     "if [[ \"${1:-}\" == \"--in-vm\" || \"${1:-}\" == \"--in-vm-clean\" ]]; then\n  [[ \"$1\" == \"--in-vm-clean\" ]] || [["),
    # Review v4.
    ("v4 A-2: perl opens the pid file after the fork", S,
     '  my $f;\n  if ($pidfile ne "-") { open($f, ">", $pidfile) or die "pid file: $!\\n"; }\n',
     "  my $f;\n"),
    ("v4 A-2: perl leaves its child when the pid file cannot be written", S,
     "{ $stop->(); exit 125; } }", "{ exit 125; } }"),
    ("v4 A-3: the VM's runner copy not compared", S,
     "Codex A-4).\n  [[ \"$(vm_op tree-hash \"${RUN_ID}\")\" == \"${mac_tree}\" && \"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\" == \"${head}\" ]] \\\n    || fail \"mac/ changed while it was handed to the VM; run again\"\n  runner runner-hashes-match --vm",
     "Codex A-4).\n  [[ \"$(vm_op tree-hash \"${RUN_ID}\")\" == \"${mac_tree}\" && \"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\" == \"${head}\" ]] \\\n    || fail \"mac/ changed while it was handed to the VM; run again\"\n  true || runner runner-hashes-match --vm"),
    ("v4 A-3: the C ABI's VM runner copy not compared", S,
     "run_vm_capi() {\n  local head mac_tree variant rc used vm_xcode capi_xcodes=()\n  head=\"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\"\n  mac_tree=\"$(runner tree-hash --repo \"${ROOT_DIR}\")\"\n  vm_qualify\n  vm_push\n  [[ \"$(vm_op tree-hash \"${RUN_ID}\")\" == \"${mac_tree}\" && \"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\" == \"${head}\" ]] \\\n    || fail \"mac/ changed while it was handed to the VM; run again\"\n  runner runner-hashes-match --vm",
     "run_vm_capi() {\n  local head mac_tree variant rc used vm_xcode capi_xcodes=()\n  head=\"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\"\n  mac_tree=\"$(runner tree-hash --repo \"${ROOT_DIR}\")\"\n  vm_qualify\n  vm_push\n  [[ \"$(vm_op tree-hash \"${RUN_ID}\")\" == \"${mac_tree}\" && \"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\" == \"${head}\" ]] \\\n    || fail \"mac/ changed while it was handed to the VM; run again\"\n  true || runner runner-hashes-match --vm"),
    ("v4 A-3: the coverage's VM runner copy not compared", S,
     "run_vm_coverage() {\n  local head mac_tree part rc\n  head=\"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\"\n  mac_tree=\"$(runner tree-hash --repo \"${ROOT_DIR}\")\"\n  vm_qualify\n  vm_push\n  [[ \"$(vm_op tree-hash \"${RUN_ID}\")\" == \"${mac_tree}\" && \"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\" == \"${head}\" ]] \\\n    || fail \"mac/ changed while it was handed to the VM; run again\"\n  runner runner-hashes-match --vm",
     "run_vm_coverage() {\n  local head mac_tree part rc\n  head=\"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\"\n  mac_tree=\"$(runner tree-hash --repo \"${ROOT_DIR}\")\"\n  vm_qualify\n  vm_push\n  [[ \"$(vm_op tree-hash \"${RUN_ID}\")\" == \"${mac_tree}\" && \"$(git -C \"${ROOT_DIR}\" rev-parse HEAD)\" == \"${head}\" ]] \\\n    || fail \"mac/ changed while it was handed to the VM; run again\"\n  true || runner runner-hashes-match --vm"),
    ("v4 A-3: the copy compared with anything", M,
     "    return isinstance(vm_hashes, dict) and len(snapshot) == 2 and vm_hashes == snapshot", "    return True"),
    ("v4 A-3: the baseline does not name the run's snapshot", M,
     "                   \"runnerFiles\": dict(plan.get(\"runnerFiles\") or {})},",
     "                   \"runnerFiles\": {}},"),
    ("v4 A-3: a changed runner not refused", M,
     "    return not plan.get(\"runnerFiles\") or runner_file_hashes(repo) != plan[\"runnerFiles\"]", "    return False"),
    ("v4 A-3: the tar from the repository, not the snapshot", S,
     "  (cd \"${PRIVATE}/runner-snapshot\" && COPYFILE_DISABLE=1 tar", "  (cd \"${ROOT_DIR}/scripts/mac\" && COPYFILE_DISABLE=1 tar"),
    ("v4 B-2: more runs not shown", M,
     "                if current_runs[t] != baseline_runs[t]:", "                if current_runs[t] < baseline_runs[t]:"),
    ("v3 Claude C-6: a prelude copy with a destructive command run", "scripts/mac/tests/test_mac_ui_runner.py",
     "    if re.search(r\"\\b(rm|pkill|killall|kill|defaults|lsregister|tart|ssh)\\b\", code):\n        return False",
     "    if False:\n        return False"),
    # Review v5: the supervisor signals only its own unreaped child.
    ("v5 A-1: a process list that cannot be read is empty", M,
     '    if not pids:\n        raise RunnerError("the process list could not be read")',
     '    if not pids:\n        return []'),
    ("v5 A-3: perl outlives its shell", S,
     "    if (getppid() != $parent) { $stop->(); exit 129; }\n",
     ""),
    ("v5 A-3: perl signals after it reaped the leader", S,
     "    if ($r == -1) { $reaped = 1; return 1; }",
     "    if ($r == -1) { return 0; }"),
    ("v5 C-1: the signals not blocked across the fork", S,
     "  POSIX::sigprocmask(POSIX::SIG_BLOCK(), $blocked, $before);\n",
     ""),
    ("v5 C-2: the VM's copy hashed by the copy", S,
     '"$(/usr/bin/shasum -a 256 "${RUN_DIR}/runner/test_mac.sh" | /usr/bin/awk \'{print $1}\')" ;;',
     '"$(/usr/bin/python3 "${RUN_DIR}/runner/mac_ui_runner.py" runner-hashes --dir "${RUN_DIR}/runner" >/dev/null; /usr/bin/shasum -a 256 "${RUN_DIR}/runner/test_mac.sh" | /usr/bin/awk \'{print $1}\')" ;;'),
    ("v5 B-1: the script reads on after the run", S,
     'main "$@"; exit $?\n',
     'main "$@"\n'),
    # Review v6.
    ("v6 A-1: a process gone before its look is an error", M,
     '        if info == "gone":\n            continue', '        if False:\n            continue'),
    ("v6 A-1: an unreadable process table entry is skipped", M,
     '        if info is None:\n            raise RunnerError("the process list could not be read")',
     '        if info is None:\n            continue'),
    ("v6 A-1: an unread executable not looked at again", M,
     '            processes.remove(info)\n', '            pass\n'),
    ("v6 A-1: the table read with ps again", M,
     '    lib = lib or LibProc()', '    lib = lib or LibProc()\n    subprocess.run(["/bin/ps", "-ax"], capture_output=True)'),
    ("v6 B-1: the VM does not write down what is left", S,
     '  if [[ -s "${pidfile}" ]]; then\n    vrunner settle-report', '  if false; then\n    vrunner settle-report'),
    ("v6 B-1: a zombie counted as left", M,
     '    return sum(1 for p in processes if p.get("pgid") == pgid and not p.get("zombie"))',
     '    return sum(1 for p in processes if p.get("pgid") == pgid)'),
    # 2026-11-28: the press into Notification Center reads its groups before and after.
    ("NC press: the layout not compared before the click", NC,
     "        guard CenterLayoutRule.beforeClick(atCheck: atCheck, beforeClick: beforePress) == .clear else {",
     "        guard true else {"),
    ("NC press: a new notification after the click ignored", NC,
     "        switch verdict {", "        switch CenterPressVerdict.clear {"),
    ("NC press: the banner taken from more than one group", NC,
     "        return CenterRead(out, at: time(), expectedBanner: bannerGroups.count == 1 ? bannerGroups[0] : nil)",
     "        return CenterRead(out, at: time(), expectedBanner: bannerGroups.first)"),
    ("NC press: only the first read after the click", NC,
     "            reads.append(try NotificationCenterRead.read(expecting: banner, at: since))", "            break"),
    ("NC press: the layout without the frames", NC,
     "                out.append(CenterGroup(identifier: node.identifier, frame: node.frame, parent: parent))",
     "                out.append(CenterGroup(identifier: node.identifier, frame: .zero, parent: parent))"),
    ("NC press: the snapshot's parents not passed down", NC,
     "                visit(child, parent: below)", "                visit(child, parent: nil)"),
    ("NC press: groups without an identifier left out again", NC,
     "            if node.elementType == .group, node.frame.width > 0, node.frame.height > 0 {",
     "            if node.elementType == .group, !node.identifier.isEmpty, node.frame.width > 0, node.frame.height > 0 {"),
    ("NC press: what the reads cannot tell taken as safe", NC,
     "        case .clear:\n            break\n", "        case .clear, .cannotTell:\n            break\n"),
    ("NC press: every press taken as an answer to the prompt", NC,
     "try pressInCenter(element, root: root, press: .body,", "try pressInCenter(element, root: root, press: .promptAnswer,"),
    ("NC press: the OS not passed", NC,
     "let context = CenterPressContext(press: press, osMajor: SampleUITestCase.osMajorVersion)",
     "let context = CenterPressContext(press: press, osMajor: 26)"),
    ("NC press: a bare click", NC,
     '        return try pressInCenter(item, root: prompt, press: .promptAnswer, kind: { .menuItem }, sampleIs: nil,',
     '        try checkBeforePress(item, kind: { .menuItem }, sampleIs: nil, name: "permission item")\n        item.click()\n        return nil\n        _ = try pressInCenter(item, root: prompt, press: .promptAnswer, kind: { .menuItem }, sampleIs: nil,'),
    # 2026-12-13: --feature, and the names of the C ABI's tests (artifact/topics/feature-scoped-testing).
    ("feature: the common tests left out", M,
     '    return COMMON_FEATURE in own or bool(set(own) & set(feature.split(",")))',
     '    return bool(set(own) & set(feature.split(",")))'),
    ("feature: a test of two features not read", M,
     '    own = (feature_of_class(class_of(key)), *ALSO_FEATURES.get(key, ()))', '    own = (feature_of_class(class_of(key)),)'),
    ("feature: nothing to compare with passes", M,
     '        if not args.save_baseline:\n            print("[baseline] FAILED: there is nothing',
     '        if False:\n            print("[baseline] FAILED: there is nothing'),
    ("feature: no unit test with --feature", S,
     '  UNIT=1; [[ "${SKIP_UNIT}" == 1 ]] && UNIT=0', '  UNIT=1; [[ "${SKIP_UNIT}" == 1 || -n "${FEATURE}" ]] && UNIT=0'),
    ("feature: a gone test of another feature is not missed", M,
     '    if identifier not in plan["enumeration"]:\n        return True\n', ''),
    ("capi names: a test that is gone passes", M, '    return passed and not gone, lines +', '    return passed, lines +'),
    ("capi names: no file passes", M, '    if not path.is_file():\n        return False,', '    if not path.is_file():\n        return passed,'),
    ("capi names: any text leaves the VM", M,
     '    if not isinstance(record["names"], list) or not all(', '    if False and not all('),
    ("capi names: the variants not compared", M, '    if differ:\n        lines.append(', '    if False:\n        lines.append('),
    # 2026-11-28: D-21 revised. No UI test on this Mac; two VMs, each qualified by its own profile.
    ("two VMs: the UUID not pinned per VM", M,
     '         sha256_bytes(get("platformUUID").encode()) == profile["uuidSha256"]),',
     '         True),'),
    ("two VMs: the raw UUID compared with the pinned hash", M,
     '         sha256_bytes(get("platformUUID").encode()) == profile["uuidSha256"]),',
     '         get("platformUUID") in (profile["uuidSha256"], sha256_bytes(get("platformUUID").encode()))),'),
    ("two VMs: a profile not set up qualifies", M,
     '        ("osVersion", profile["os"] is not None and (get("osVersion"), get("osBuild")) == profile["os"]),',
     '        ("osVersion", profile["os"] is None or (get("osVersion"), get("osBuild")) == profile["os"]),'),
    ("two VMs: the 26 VM runs the deferred tests", M,
     '    if where == "vm26":\n        deferred = deferred_reason(key, verified_targets)',
     '    if False:\n        deferred = deferred_reason(key, verified_targets)'),
    ("two VMs: mac26 taken in the 15 VM", M,
     'QUALIFICATION_WHERE = {"mac26": "vm26", "mac26-reply": "vm26", "vm-ja": "vm"}',
     'QUALIFICATION_WHERE = {"mac26": "vm", "mac26-reply": "vm26", "vm-ja": "vm"}'),
    ("two VMs: the 26 VM's baseline without its profile", M,
     '    if profile["os"] is None or (env.get("os"), env.get("osBuild")) != profile["os"] or env.get("language") != VM_LANGUAGE:',
     '    if profile["os"] is not None and (env.get("os"), env.get("osBuild")) != profile["os"] or env.get("language") != VM_LANGUAGE:'),
    ("two VMs: the shell qualifies the 26 VM as the 15 VM", S,
     '    --where "${WHERE}"\n', '    --where vm\n'),
    ("26 VM: the reset writes the group file directly", S,
     '      vm_nc_group drop "${APP_ID}" || continue', '      true || continue'),
    ("26 VM: the reset not checked", S,
     '      if [[ "${found}" == 1 ]]; then', '      if [[ "${found}" != 0 ]]; then'),
    ("26 VM: a settings file that cannot be parsed taken as no entry", S,
     "except Exception:\n    sys.exit(2)\nif mode ==", "except Exception:\n    sys.exit(1)\nif mode =="),
    ("26 VM: dnd_prefs left as it is", S,
     '    vm_nc_group dnd-off || {', '    true || {'),
    ("26 VM: the settings of 15 used on 26", S,
     '  if [[ "$(vm_os_major)" -ge 26 ]]; then\n    vm_nc_group dnd-off', '  if false; then\n    vm_nc_group dnd-off'),
    ("VM: other apps' notifications left", S,
     "  vm_nc_drop_other_apps\n  vm_restart_notification_ui\n", "  vm_restart_notification_ui\n"),
    ("VM: other apps' notifications dropped on 26 only", S,
     "  fi\n  # 15 and 26 (2026-11-29: the 15 VM held Tips and the decoy probe's notifications as well).\n  vm_nc_drop_other_apps\n",
     "    vm_nc_drop_other_apps\n  fi\n  # 15 and 26 (2026-11-29: the 15 VM held Tips and the decoy probe's notifications as well).\n"),
    ("VM: the removal of other apps' notifications not checked", S,
     '    [[ "${left}" == 0 ]] || { rc=1;', '    true || { rc=1;'),
    ("qualification: the watch required in a qualification stage", M,
     '    if qualification is None and any("notification" in declarations', '    if any("notification" in declarations'),
    ("qualification: the probes in a normal plan", M,
     'QUALIFICATION_CLASSES = ("MacQualificationProbeTests",)', 'QUALIFICATION_CLASSES = ()'),
    ("two VMs: the shell takes mac26 in the 15 VM", S,
     '    vm:|vm:vm-ja|vm26:|vm26:mac26|vm26:mac26-reply) ;;', '    vm:|vm:vm-ja|vm:mac26|vm26:|vm26:mac26|vm26:mac26-reply) ;;'),
    # The upgrade test's runner (its design, 2026-12-05, chapter 7: the runner's self-tests). Added before the first run
    # in the VM; their CAUGHT is checked there with the others.
    ("upgrade: a normal plan selects the upgrade test", M,
     '    if class_of(key) in script_only_class_names():\n        return "scriptOnly"',
     '    if False:\n        return "scriptOnly"'),
    ("upgrade: a missing check record passes", M,
     '        if n == 0 and not excused(name):', '        if False:'),
    ("upgrade: a check recorded twice passes", M, '        elif n > 1:', '        elif n > 2:'),
    ("upgrade: a 2.0.0 half after a failed 1.x half not named", M,
     '        if failed(legacy):\n            must_stop.add(upgraded)', '        if False:\n            must_stop.add(upgraded)'),
    ("upgrade: upgrade.json's evidence not read", M,
     'upgrade_document_problems(document, plan if all_passed else None)', 'upgrade_document_problems(document, None)'),
    ("upgrade: a search path left at the current build", M,
     '            if environment.get(key) != search_dir:', '            if environment.get(key) is None:'),
    ("upgrade: other keys of an xctestrun copy not compared", M,
     '        if not any(difference[:len(a)] == a for a in allowed):', '        if False:'),
    ("upgrade: two fireAt lines taken", M,
     '    if len(lines) != 1:\n        return None, f"{len(lines)} lines of {UPGRADE_FIRE_AT_TOKEN}, not one"',
     '    if not lines:\n        return None, f"{len(lines)} lines of {UPGRADE_FIRE_AT_TOKEN}, not one"'),
    ("upgrade: a fireAt long after the half taken", M,
     '    if not started < value <= ended + UPGRADE_FIRE_WINDOW_SECONDS:', '    if not started < value:'),
    ("upgrade: copies in the run folder not counted", M,
     '        if real in seen:\n            continue\n        seen.add(real)',
     '        if real in seen or (real != place_real and _under(real, root_real)):\n            continue\n        seen.add(real)'),
    ("upgrade: upgrade.json takes any value", M,
     '    return [f"{key} outside the vocabulary of upgrade.json" for key, ok in checks if not ok(half[key])]',
     '    return []'),
    ("upgrade: the tree hash leaves out the executable bit", M,
     '                entries.append((relative, "x" if mode & 0o100 else "f", sha256_bytes(path.read_bytes())))',
     '                entries.append((relative, "f", sha256_bytes(path.read_bytes())))'),
]


# The upgrade test's mutations (the upgrade test design 2026-12-05, chapter 7): each breaks test_mac.sh --upgrade so that
# a broken upgrade could pass, and one run of one group in the macOS 15 VM must fail where the table says. They are not
# self-test mutations: `--apply-upgrade <id> --to <clone>` writes one into a throwaway clone of the repository (never the
# repository itself) on this Mac, which only edits that file; the run is `<clone>/scripts/mac/test_mac.sh --where vm --upgrade
# --group <group>`, which starts nothing on this Mac. `--judge-upgrade <id> --results <results.jsonl>` then says whether
# the run's records show the failure the table expects (upgrade_mutation_caught).
UT = "MacLibraryExampleUITests"
UPGRADE_MUTATIONS = {
    "UM-1": ("A", "the 1.x half gets the 2.0.0 app (no replacement at all)", S,
             '  local legacy_app="${DD_LEGACY}/Build/Products/Debug/${APP_NAME}.app"\n',
             '  local legacy_app="${DD_UI}/Build/Products/Debug/${APP_NAME}.app"\n'),
    "UM-2": ("A", "the replacement before the 2.0.0 half is skipped", S,
             '  vm_upgrade_place "${upgraded_app}" || placed=0\n',
             '  : vm_upgrade_place "${upgraded_app}" || placed=0\n'),
    "UM-3": ("B", "a 2.0.0 copy outside the place (the DerivedData one) stays registered", S,
             '  vm_upgrade_place "${upgraded_app}" || placed=0\n',
             '  vm_upgrade_place "${upgraded_app}" && "${LSREGISTER}" -f "${upgraded_app}" > /dev/null 2>&1 || placed=0\n'),
    "UM-4": ("A", "70 seconds between the halves (the 2.0.0 half is too late for the fire)", S,
             '  installed_at="$(date +%s)"\n',
             '  sleep 70\n  installed_at="$(date +%s)"\n'),
    "UM-5": ("A", "NTK_UPGRADE_STEP is not passed (the halves skip at their gate)", S,
             '    TEST_RUNNER_NTK_UPGRADE_STEP="${step}" ${1+"$@"} \\\n',
             '    TEST_RUNNER_NTK_UPGRADE_STEP="" ${1+"$@"} \\\n'),
}
# Where each must fail (chapter 7 with 6.1; the stricter judge of the implementation review B): the group's reset
# (UX-6) passed, so that the failures are the mutation's and not a reset's; every expected record is there exactly once,
# failed as itself (never `runStopped`, which a failed reset or an earlier half gives) and at the expected check:
# `codes` must all be among its codes, and with `only`, nothing else is. A check record of the script's that failed
# because the app could not be placed (NTK-RUNNER:upgradeInstall) is not the mismatch the mutation makes.
UA1 = f"{UT}/UpgradeUITests/testUA1_legacySchedulesAndShows"
UA2 = f"{UT}/UpgradeUITests/testUA2_upgradedListsCancelsAndRemoves"
UPGRADE_MUTATION_EXPECTED = {
    # UM-1 and UM-2 put one half's app beside the other half's framework (each half's copy of the .xctestrun names
    # its own framework folder, UG-4), so dyld stops the app at its launch (a missing symbol; seen in the 15 VM on
    # 2026-12-06): the half fails at XCTest's launch, which carries no code, before any step of the test. The check
    # that tells the mix-up is the framework check (UX-4); the half must fail with no step, precondition or stop code.
    # The 1.x half got 2.0.0: the framework check, and UA1 at the launch (so it printed no fireAt).
    "UM-1": ("A", ({"test": f"{UT}/A/legacy#upgradeFramework", "codes": (), "only": True},
                   {"test": UA1, "codes": ("NTK-RUNNER:upgradeFireAt",), "only": True})),
    # The 2.0.0 half got 1.x: the framework check, and UA2 at the launch.
    "UM-2": ("A", ({"test": f"{UT}/A/upgraded#upgradeFramework", "codes": (), "only": True},
                   {"test": UA2, "codes": (), "only": True})),
    "UM-3": ("B", ({"test": f"{UT}/B/upgraded#upgradeCopies", "codes": (), "only": True},)),
    "UM-4": ("A", ({"test": UA2, "codes": ("NTK-PRECONDITION:upgradeTiming",)},)),
    # No step named: UA1 skipped at its gate (NTK-STEP:upgradeStep in the skip) and so printed no fireAt
    # (NTK-RUNNER:upgradeFireAt), and nothing else; its 2.0.0 half was not run (6.1).
    "UM-5": ("A", ({"test": UA1, "codes": ("NTK-STEP:upgradeStep", "NTK-RUNNER:upgradeFireAt"), "only": True},
                   {"test": UA2, "codes": ("NTK-STOP:noResult",), "only": True, "kind": "runStopped"})),
}


def upgrade_mutation_caught(mutation, records):
    """(caught, why) of an upgrade mutation's run from its records (results.jsonl as dicts)."""
    by_name = {}
    for record in records:
        by_name.setdefault(record.get("test"), []).append(record)
    group, expected = UPGRADE_MUTATION_EXPECTED[mutation]
    reset = by_name.get(f"{UT}/{group}#upgradeReset", [])
    if len(reset) != 1 or reset[0].get("result") != "passed":
        return False, f"the reset of group {group} did not pass exactly once"
    for want in expected:
        name = want["test"]
        found = by_name.get(name, [])
        if len(found) != 1:
            return False, f"{len(found)} records of {name}"
        record = found[0]
        if record.get("result") != "failed":
            return False, f"{name} {record.get('result')}"
        kind = want.get("kind", "failed")
        if record.get("kind", record.get("result")) != kind:
            return False, f"{name} is {record.get('kind')}, not {kind}"
        codes = record.get("codes", [])
        missing = [c for c in want["codes"] if c not in codes]
        if missing:
            return False, f"{name} failed without {', '.join(missing)}"
        if want.get("only") and sorted(set(codes)) != sorted(set(want["codes"])):
            return False, f"{name} failed with other codes: {codes}"
    return True, "every expected record failed at its check"


def apply_upgrade_mutation(mutation, clone):
    """Writes the mutation into the clone's test_mac.sh; refuses the repository itself and a folder that is not a clone."""
    clone = pathlib.Path(clone).resolve()
    if clone == REPO or REPO in clone.parents or clone in REPO.parents:
        raise SystemExit("Refusing: an upgrade mutation goes into a throwaway clone, never the repository")
    if not (clone / ".git").is_dir():
        raise SystemExit("Refusing: not a clone (no .git folder)")
    _group, _title, path, old, new = UPGRADE_MUTATIONS[mutation]
    target = clone / path
    text = target.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SystemExit(f"BROKEN: the text to replace appears {text.count(old)} times")
    target.write_text(text.replace(old, new), encoding="utf-8")


def make_copy(base):
    for relative in COPIED:
        source = REPO / relative
        target = base / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copy2(source, target)


def run(title, path, old, new):
    base = pathlib.Path(tempfile.mkdtemp(prefix="ntk-mac-mutation."))
    try:
        make_copy(base)
        if path is not None:
            target = base / path
            text = target.read_text(encoding="utf-8")
            if text.count(old) != 1:
                return "BROKEN", f"the text to replace appears {text.count(old)} times"
            target.write_text(text.replace(old, new), encoding="utf-8")
        env = dict(os.environ)
        finished = subprocess.run([sys.executable, "-m", "unittest", "-q", "scripts/mac/tests/test_mac_ui_runner.py"],
                                  cwd=base, capture_output=True, text=True, env=env, timeout=900)
        caught = finished.returncode != 0
        if path is None:
            return ("SURVIVED (ok)" if not caught else "BASELINE FAILED"), finished.stderr[-2000:] if caught else ""
        return ("CAUGHT" if caught else "SURVIVED"), ""
    finally:
        shutil.rmtree(base, ignore_errors=True)


def in_the_vm():
    """The harness runs broken copies of the runner; it runs only in the VM (design 7: "変異は VM だけで流す")."""
    def read(name):
        return subprocess.run(["/usr/sbin/sysctl", "-n", name], capture_output=True, text=True).stdout.strip()
    return read("kern.hv_vmm_present") == "1" and read("hw.model").startswith("VirtualMac")


def upgrade_main(argv):
    """The upgrade mutations' two steps on this Mac: neither runs anything (one edits the clone, one reads records)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply-upgrade", choices=sorted(UPGRADE_MUTATIONS))
    parser.add_argument("--to")
    parser.add_argument("--judge-upgrade", choices=sorted(UPGRADE_MUTATIONS))
    parser.add_argument("--results")
    args = parser.parse_args(argv)
    if args.apply_upgrade:
        if not args.to:
            parser.error("--apply-upgrade needs --to <clone>")
        apply_upgrade_mutation(args.apply_upgrade, args.to)
        group, title, _, _, _ = UPGRADE_MUTATIONS[args.apply_upgrade]
        print(f"{args.apply_upgrade} applied ({title}); run: <clone>/scripts/mac/test_mac.sh --where vm --upgrade --group {group}")
        return 0
    if not args.results:
        parser.error("--judge-upgrade needs --results <results.jsonl>")
    import json
    records = [json.loads(line) for line in open(args.results, encoding="utf-8") if line.strip()]
    caught, why = upgrade_mutation_caught(args.judge_upgrade, records)
    print(f"{'CAUGHT' if caught else 'SURVIVED'} {args.judge_upgrade}: {why}")
    return 0 if caught else 1


def main():
    if any(a.startswith(("--apply-upgrade", "--judge-upgrade")) for a in sys.argv[1:]):
        return upgrade_main(sys.argv[1:])
    if not in_the_vm():
        print("Refusing: the mutation harness runs only in the VM (copy the files there and run it with /usr/bin/python3)")
        return 2
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="")
    args = parser.parse_args()
    wanted = [w for w in args.only.split(",") if w]
    bad = 0
    for title, path, old, new in MUTATIONS:
        if wanted and not any(w in title for w in wanted):
            continue
        verdict, detail = run(title, path, old, new)
        print(f"{verdict:16} {title}", flush=True)
        if detail:
            print(detail)
        if verdict not in ("CAUGHT", "SURVIVED (ok)"):
            bad += 1
    print(f"{bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
