"""The copy of the mutation harness (scripts/mac/tests/mac_ui_runner_mutations.py) holds what the self-tests read.

The harness copies `COPIED` into a temporary folder and runs scripts/mac/tests/test_mac_ui_runner.py there. When
the self-tests began to read more (the capi profile, the table of removed tests), the list stayed as it was
and the harness's baseline failed in the VM (stage 3 of the macOS C ABI); a folder the self-tests only glob
would not even fail, it would just check nothing. This case runs those self-tests in a child Python, the way
the harness does (`-m unittest scripts/mac/tests/test_mac_ui_runner.py` from the repository's root), with an audit
hook installed before anything is imported, records every file and folder they open or list in the
repository, and checks that each one is in `COPIED`. Nothing of the harness runs: only its list is read.

The child keeps the self-tests' guards (subprocess, os.kill) inside it: this module never imports them, so
other modules of a discover run are not affected by this one (review of the stage 3 fix: B-3).

Run: python3 -m unittest discover -s scripts/mac/tests -p test_mac_ui_runner_mutations.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import json
import pathlib
import posix
import signal
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import mac_ui_runner_mutations as harness  # noqa: E402

CHILD_TIMEOUT = 600

# The child: the hook first, then the self-tests as the harness runs them. A path is taken when it is absolute, or
# relative and found from the working folder at the time of the call. Only a name opened by shutil.rmtree's walk on
# descriptors (`_rmtree_safe_fd`, `_rmtree_safe_fd_step` from 3.13) is relative to a descriptor (dir_fd) and is
# counted apart; every other relative path, shutil's copies included, is taken from the working folder, and one not
# found there is reported as unresolved, never dropped (review of the stage 3 fix, v2 B-1).
CHILD = r'''
import json, os, sys
out, root = sys.argv[1], sys.argv[2]
seen, unresolved, removal = set(), set(), [0]
def hook(event, args):
    if event not in ("open", "os.scandir", "os.listdir") or not args:
        return
    path = args[0]
    if path is None:
        path = "."
    if not isinstance(path, (str, bytes, os.PathLike)):
        return  # a descriptor itself
    path = os.fsdecode(path)
    if not os.path.isabs(path):
        caller = sys._getframe(1).f_code
        if caller.co_filename.endswith(os.sep + "shutil.py") and caller.co_name.startswith("_rmtree_safe_fd"):
            removal[0] += 1
            return
        absolute = os.path.join(os.getcwd(), path)
        if not os.path.lexists(absolute):
            unresolved.add(path)
            return
        path = absolute
    seen.add(os.path.normpath(path))
sys.addaudithook(hook)
os.chdir(root)
sys.path.insert(0, root)
import unittest
program = unittest.main(module=None, argv=["python -m unittest", "-q", "scripts/mac/tests/test_mac_ui_runner.py"], exit=False)
runner = sys.modules.get("mac_ui_runner")
with open(out, "w", encoding="utf-8") as f:
    json.dump({"ok": program.result.wasSuccessful(), "seen": sorted(seen), "unresolved": sorted(unresolved),
               "removal": removal[0], "auditTree": list(getattr(runner, "AUDIT_TREE_PATHS", ()))}, f)
'''


def _plain_popen():
    """subprocess.Popen itself. In a discover run, test_mac_ui_runner (imported first) has replaced it with its guard
    for its own cases; the one child here is those same cases, which install the same guard in the child before any
    of them runs, so the parent's guard is passed over for this call only."""
    return next(c for c in subprocess.Popen.__mro__ if c.__module__ == "subprocess" and c.__name__ == "Popen")


def _stop_own_child(process):
    """Stops the child this module started, and everything it started, and reaps it (review v2 B-2). In a discover run
    test_mac_ui_runner has replaced os.kill and os.killpg with guards that raise, so Popen.kill cannot. The child was
    started in a session of its own, so its process group is its own PID, and that group cannot be another's while
    the child is not reaped yet: posix.killpg (the function the guard stands in front of) signals only that group."""
    try:
        posix.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.communicate()


def run_child():
    with tempfile.TemporaryDirectory(prefix="ntk-mutation-copy.") as folder:
        out = pathlib.Path(folder) / "reads.json"
        process = _plain_popen()([sys.executable, "-I", "-B", "-c", CHILD, str(out), str(ROOT)], cwd=folder,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
        try:
            _, stderr = process.communicate(timeout=CHILD_TIMEOUT)
        except subprocess.TimeoutExpired:
            _stop_own_child(process)
            raise
        if process.returncode != 0 or not out.is_file():
            raise AssertionError(f"the child stopped ({process.returncode}): {stderr[-2000:]}")
        return json.loads(out.read_text(encoding="utf-8")), stderr


def within(relative, prefixes):
    return any(relative == p or relative.startswith(p + "/") for p in prefixes)


def holds(relative, prefixes):
    """A folder above an entry: it is there in the copy as well (the import system lists scripts/ and scripts/tests)."""
    return any(p.startswith(relative + "/") for p in prefixes)


class CopiedFiles(unittest.TestCase):

    def test_every_listed_path_exists(self):
        self.assertEqual([p for p in harness.COPIED if not (ROOT / p).exists()], [])

    def test_every_mutation_finds_its_text_once(self):
        # The harness takes long and runs only in the VM: a mutation whose text moved would only be found there.
        broken = {}
        for title, relative, old, _ in harness.MUTATIONS:
            if relative is not None:
                found = (ROOT / relative).read_text(encoding="utf-8").count(old)
                if found != 1:
                    broken[title] = found
        self.assertEqual(broken, {}, "each mutation must replace one place of the files as they are now")

    def test_every_path_the_self_tests_read_is_copied(self):
        reads, stderr = run_child()
        self.assertTrue(reads["ok"], f"the self-tests failed in the child: {stderr[-2000:]}")
        self.assertEqual(reads["unresolved"], [], "relative paths that are neither found from the working folder "
                                                  "nor shutil's removal")
        self.assertGreater(reads["removal"], 0, "the self-tests remove temporary folders; the count must see them")
        root = str(ROOT)
        relative = {p[len(root) + 1:] for p in reads["seen"] if p.startswith(root + "/")}
        # Read by the self-tests only where the copy cannot have them, each behind its own check: the records under
        # artifact/ only when that folder is there (prerequisite_status), and the audited tree only in a git checkout
        # (test_the_repository_table_is_bound_to_the_tree skips first in the copy).
        on_purpose = ("artifact",) + tuple(reads["auditTree"])
        self.assertIn("mac/MacLibrary/MacLibrary", on_purpose)
        missing = sorted(p for p in relative if "__pycache__" not in p.split("/")
                         and not within(p, harness.COPIED) and not within(p, on_purpose) and not holds(p, harness.COPIED))
        self.assertEqual(missing, [], "the self-tests read these, but the mutation harness does not copy them (COPIED)")
        # The check sees what it must: the files and globs that were missing before stage 3.
        for path in ("mac/MacLibraryCApi/MacLibraryCApi.xcodeproj/project.pbxproj", "mac/MacLibraryCApiUITestApp",
                     "scripts/mac/baselines/test_mac.baseline.removed.json"):
            self.assertIn(path, relative)

    def test_a_child_over_its_time_is_stopped_with_the_guards_on(self):
        # The guards of test_mac_ui_runner as a discover run has them (os.kill and os.killpg raise): the child, a
        # Python that would sleep for a minute, is still stopped with its group and reaped at once (review v2 B-2).
        def refuse(*args, **kwargs):
            raise AssertionError("os.kill / os.killpg reached")
        global CHILD, CHILD_TIMEOUT
        saved = CHILD, CHILD_TIMEOUT
        CHILD, CHILD_TIMEOUT = "import time\ntime.sleep(60)\n", 1
        started = time.monotonic()
        try:
            with unittest.mock.patch("os.kill", refuse), unittest.mock.patch("os.killpg", refuse):
                with self.assertRaises(subprocess.TimeoutExpired):
                    run_child()
        finally:
            CHILD, CHILD_TIMEOUT = saved
        self.assertLess(time.monotonic() - started, 30)

    def test_a_path_outside_the_list_is_found(self):
        self.assertTrue(within("mac/MacLibraryCApiUITestApp/DialogRows.swift", harness.COPIED))
        self.assertFalse(within("mac/MacLibraryCApiUITestAppX/DialogRows.swift", harness.COPIED))
        self.assertFalse(within("mac/MacLibraryCApi/MacLibraryCApi.xcodeproj/other", harness.COPIED))
        self.assertTrue(holds("scripts/mac/tests", harness.COPIED))
        self.assertFalse(holds("scripts/mac/tests/fixtures/mac_ui_runner/x.json", harness.COPIED))


class UpgradeMutations(unittest.TestCase):
    """The upgrade test's mutations UM-1 to UM-5 (the upgrade test design, chapter 7): the texts they replace are in
    test_mac.sh exactly once, they go only into a clone, and the judge needs every expected failure."""

    def test_each_text_to_replace_is_in_the_script_once(self):
        self.assertEqual(sorted(harness.UPGRADE_MUTATIONS), ["UM-1", "UM-2", "UM-3", "UM-4", "UM-5"])
        self.assertEqual(sorted(harness.UPGRADE_MUTATION_EXPECTED), sorted(harness.UPGRADE_MUTATIONS))
        for mutation, (group, _title, path, old, new) in harness.UPGRADE_MUTATIONS.items():
            self.assertIn(group, ("A", "B", "C"))
            self.assertEqual((ROOT / path).read_text().count(old), 1, mutation)
            self.assertNotEqual(old, new)

    def test_a_mutation_goes_into_a_clone_only(self):
        with self.assertRaises(SystemExit):
            harness.apply_upgrade_mutation("UM-2", ROOT)
        with self.assertRaises(SystemExit):
            harness.apply_upgrade_mutation("UM-2", ROOT / "scripts")
        with tempfile.TemporaryDirectory() as d:
            clone = pathlib.Path(d)
            with self.assertRaises(SystemExit):
                harness.apply_upgrade_mutation("UM-2", clone)        # not a clone
            (clone / ".git").mkdir()
            (clone / "scripts" / "mac").mkdir(parents=True)
            (clone / "scripts" / "mac" / "test_mac.sh").write_text((ROOT / "scripts" / "mac" / "test_mac.sh").read_text())
            harness.apply_upgrade_mutation("UM-2", clone)
            text = (clone / "scripts" / "mac" / "test_mac.sh").read_text()
            self.assertIn('  : vm_upgrade_place "${upgraded_app}" || placed=0\n', text)
            with self.assertRaises(SystemExit):
                harness.apply_upgrade_mutation("UM-2", clone)        # applied once only

    def test_the_judge_needs_every_expected_failure_at_its_check(self):
        """The stricter judge (implementation review B): the group's reset passed; each expected record failed as
        itself (never runStopped) at the check the table names, and UM-5 only for the missing step."""
        ut = harness.UT
        ua1 = f"{ut}/UpgradeUITests/testUA1_legacySchedulesAndShows"
        ua2 = f"{ut}/UpgradeUITests/testUA2_upgradedListsCancelsAndRemoves"

        def rec(name, result="failed", codes=(), kind=None):
            record = {"test": name, "result": result, "codes": list(codes)}
            if kind:
                record["kind"] = kind
            return record

        def reset(group="A", result="passed"):
            return rec(f"{ut}/{group}#upgradeReset", result)

        stopped = ["NTK-STOP:noResult"]
        caught = harness.upgrade_mutation_caught
        legacy_framework, upgraded_framework = f"{ut}/A/legacy#upgradeFramework", f"{ut}/A/upgraded#upgradeFramework"
        # UM-1 and UM-2: the half fails at XCTest's launch (dyld), with no code of a step (the 15 VM's records).
        fire_at = ["NTK-RUNNER:upgradeFireAt"]
        um1 = [reset(), rec(legacy_framework), rec(ua1, codes=fire_at, kind="failed")]
        self.assertTrue(caught("UM-1", um1)[0])
        self.assertFalse(caught("UM-1", um1[1:])[0])                                      # no reset record
        self.assertFalse(caught("UM-1", [reset(result="failed")] + um1[1:])[0])           # a failed reset
        self.assertFalse(caught("UM-1", [reset(), rec(legacy_framework), rec(ua1, "passed")])[0])
        self.assertFalse(caught("UM-1", [reset(), rec(legacy_framework), rec(ua1, codes=stopped, kind="runStopped")])[0])
        self.assertFalse(caught("UM-1", [reset(), rec(legacy_framework),
                                         rec(ua1, codes=["NTK-STEP:notificationRoot"] + fire_at)])[0])   # a later step
        self.assertFalse(caught("UM-1", [reset(), rec(legacy_framework), rec(ua1)])[0])   # UA1 always lacks fireAt here
        self.assertFalse(caught("UM-1", [reset(), rec(legacy_framework, codes=["NTK-RUNNER:upgradeInstall"]),
                                         rec(ua1, codes=fire_at)])[0])                    # not placed is not the mismatch
        self.assertFalse(caught("UM-1", [reset(), rec(ua1, codes=fire_at)])[0])           # no framework record
        um2 = [reset(), rec(upgraded_framework), rec(ua2)]
        self.assertTrue(caught("UM-2", um2)[0])
        self.assertFalse(caught("UM-2", [reset(), rec(upgraded_framework), rec(ua2, codes=stopped, kind="runStopped")])[0])
        self.assertFalse(caught("UM-2", [reset(), rec(upgraded_framework), rec(ua2, codes=["NTK-STEP:notificationList"])])[0])
        self.assertFalse(caught("UM-2", [reset(), rec(upgraded_framework),
                                         rec(ua2, codes=["NTK-PRECONDITION:upgradeTiming"])])[0])
        self.assertFalse(caught("UM-2", [reset(), rec(ua2)])[0])                         # no framework record
        self.assertTrue(caught("UM-3", [reset("B"), rec(f"{ut}/B/upgraded#upgradeCopies")])[0])
        self.assertFalse(caught("UM-3", [reset("B"), rec(f"{ut}/B/upgraded#upgradeCopies", "passed")])[0])
        self.assertFalse(caught("UM-3", [reset(), rec(f"{ut}/B/upgraded#upgradeCopies")])[0])   # another group's reset
        self.assertTrue(caught("UM-4", [reset(), rec(ua2, codes=["NTK-PRECONDITION:upgradeTiming"])])[0])
        self.assertFalse(caught("UM-4", [reset(), rec(ua2, codes=["NTK-STEP:notificationRoot"])])[0])
        self.assertFalse(caught("UM-4", [reset(), rec(ua2, codes=stopped, kind="runStopped")])[0])
        um5 = [reset(), rec(ua1, codes=["NTK-STEP:upgradeStep", "NTK-RUNNER:upgradeFireAt"], kind="failed"),
               rec(ua2, codes=stopped, kind="runStopped")]
        self.assertTrue(caught("UM-5", um5)[0])
        # A runStopped UA1 (a failed reset stops both halves) is not the skip at the gate.
        self.assertFalse(caught("UM-5", [reset(result="failed"), rec(ua1, codes=stopped, kind="runStopped"),
                                         rec(ua2, codes=stopped, kind="runStopped")])[0])
        self.assertFalse(caught("UM-5", [reset(), rec(ua1, codes=stopped, kind="runStopped"),
                                         rec(ua2, codes=stopped, kind="runStopped")])[0])
        # Another failure of UA1 (a step, not the gate) is not the missing variable either.
        self.assertFalse(caught("UM-5", [reset(), rec(ua1, codes=["NTK-STEP:notificationRoot", "NTK-RUNNER:upgradeFireAt"]),
                                         um5[2]])[0])
        self.assertFalse(caught("UM-5", [reset(), rec(ua1, codes=["NTK-STEP:upgradeStep", "NTK-RUNNER:upgradeFireAt",
                                                                  "NTK-STEP:legacyApp"]), um5[2]])[0])
        self.assertFalse(caught("UM-5", [reset(), rec(ua1, codes=["NTK-RUNNER:upgradeFireAt"]), um5[2]])[0])
        self.assertFalse(caught("UM-5", um5 + [um5[1]])[0])   # exactly once
        self.assertFalse(caught("UM-5", um5[:2] + [rec(ua2, codes=["NTK-STEP:openScreen"])])[0])   # its 2.0.0 half ran

if __name__ == "__main__":
    unittest.main()
