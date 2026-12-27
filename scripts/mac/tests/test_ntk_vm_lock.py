"""The lock of the shared tart VMs (scripts/mac/ntk_vm_lock.py) and where scripts/mac/test_mac.sh holds it.

Every case uses a lock file in a temporary folder (never ~/.tart), starts no VM and runs no test: only the
helper, and bash running the two lock functions of test_mac.sh on their own.

Run: python3 -I -B -m unittest discover -s scripts/mac/tests -p test_ntk_vm_lock.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import json
import os
import pathlib
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
HELPER = ROOT / "scripts" / "mac" / "ntk_vm_lock.py"
SCRIPT = ROOT / "scripts" / "mac" / "test_mac.sh"
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ('mac',)]
import ntk_vm_lock  # noqa: E402


def function_body(text, name):
    match = re.search(rf"^{name}\(\) \{{\n(.*?)^\}}\n", text, re.M | re.S)
    if match is None:
        raise AssertionError(f"no function {name}")
    return match.group(1)


class Answer:
    """exists() is true once the helper answered "held" (what test_mac.sh waits for)."""

    def __init__(self, path):
        self.path = path

    def exists(self):
        return self.path.exists() and self.path.read_text() == "held\n"


def wait_for(condition, seconds=10):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.05)
    return False


class VmLock(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.dir.name)
        self.lock = str(self.root / "tart" / "ntk-vm.lock")
        self.children = []

    def tearDown(self):
        for child in self.children:
            if child.poll() is None:
                child.kill()
                child.wait()
            for stream in (child.stdout, child.stderr):
                if stream is not None:
                    stream.close()
        self.dir.cleanup()

    def hold(self, repo="native-toolkit", run_id="run-1", pid=None, name="ready"):
        """The helper and its answer file; ready() is true once it answered "held"."""
        answer = self.root / name
        child = subprocess.Popen([sys.executable, "-I", "-B", str(HELPER), "hold", "--repo", repo, "--run-id", run_id,
                                  "--pid", str(pid or os.getpid()), "--answer", str(answer),
                                  "--stop", str(self.root / f"{name}.stop"), "--lock", self.lock],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.children.append(child)
        return child, Answer(answer)

    def status(self):
        return ntk_vm_lock.status(self.lock)

    def test_held_it_goes_on_and_says_who_holds_it(self):
        child, ready = self.hold(run_id="20261201T000000Z-abc123")
        self.assertTrue(wait_for(ready.exists), child.stderr.read() if child.poll() is not None else "no ready file")
        free, owner = self.status()
        self.assertFalse(free)
        self.assertEqual((owner["version"], owner["repo"], owner["runId"], owner["pid"]),
                         (1, "native-toolkit", "20261201T000000Z-abc123", os.getpid()))
        self.assertRegex(owner["started"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(os.stat(self.lock).st_mode & 0o777, 0o600)
        (self.root / "ready.stop").touch()  # the stop file lets go, as test_mac.sh's trap does
        self.assertEqual(child.wait(10), 0)
        self.assertEqual(self.status(), (True, None))
        self.assertEqual(pathlib.Path(self.lock).read_text(), "", "the contents go with the lock")

    def test_busy_it_stops_at_once_and_names_the_holder(self):
        first, ready = self.hold(repo="unity-native-plugin", run_id="u-7")
        self.assertTrue(wait_for(ready.exists))
        second, second_ready = self.hold(run_id="run-2", name="ready2")
        self.assertEqual(second.wait(10), ntk_vm_lock.BUSY)
        message = second.stderr.read()
        self.assertIn("repo unity-native-plugin, run u-7", message)
        self.assertIn("nothing was started or logged into", message)
        self.assertFalse(second_ready.exists())
        self.assertEqual(second_ready.path.read_text(), "busy\n")
        with self.assertRaises(ntk_vm_lock.Busy) as raised:
            with ntk_vm_lock.held("native-toolkit", "run-3", path=self.lock):
                self.fail("held while another holds it")
        self.assertEqual(raised.exception.owner["repo"], "unity-native-plugin")
        done = subprocess.run([sys.executable, "-I", "-B", str(HELPER), "status", "--lock", self.lock],
                              capture_output=True, text=True, timeout=10)
        self.assertEqual(done.returncode, ntk_vm_lock.BUSY)
        self.assertEqual(json.loads(done.stdout)["runId"], "u-7")
        first.send_signal(signal.SIGTERM)
        first.wait(10)

    def test_a_stale_holder_is_taken_over(self):
        # A holder killed with -9: the kernel let the lock go; its contents stay and mean nothing.
        first, ready = self.hold(run_id="dead-run")
        self.assertTrue(wait_for(ready.exists))
        first.kill()
        first.wait(10)
        self.assertIn("dead-run", pathlib.Path(self.lock).read_text())
        second, second_ready = self.hold(run_id="next-run", name="ready2")
        self.assertTrue(wait_for(second_ready.exists), "the lock of a dead holder is taken")
        self.assertEqual(self.status()[1]["runId"], "next-run")
        second.send_signal(signal.SIGTERM)
        second.wait(10)
        # Contents written by hand with no holder: free.
        pathlib.Path(self.lock).write_text(json.dumps({"repo": "x", "runId": "y", "pid": 1}) + "\n")
        self.assertEqual(self.status(), (True, None))
        with ntk_vm_lock.held("unity-native-plugin", "z", path=self.lock):
            self.assertEqual(self.status()[1]["repo"], "unity-native-plugin")
        self.assertEqual(self.status(), (True, None))

    def test_the_holder_lets_go_when_its_shell_is_gone(self):
        """The shell that started it killed with -9 (no trap ran): the helper sees it gone and lets go."""
        shell = subprocess.Popen(["/bin/bash", "-c", "sleep 60"])
        self.children.append(shell)
        child, ready = self.hold(pid=shell.pid)
        self.assertTrue(wait_for(ready.exists))
        shell.kill()
        shell.wait(10)
        self.assertEqual(child.wait(10), 0)
        self.assertEqual(self.status(), (True, None))

    def test_names_that_are_not_names_are_refused(self):
        for repo, run_id in (("/Users/x/native-toolkit", "r"), ("", "r"), ("native-toolkit", "a b")):
            with self.subTest(repo=repo, run_id=run_id):
                with self.assertRaises(ValueError):
                    ntk_vm_lock.acquire(repo, run_id, path=self.lock)
        self.assertEqual(self.status(), (True, None))


class TestMacHoldsTheLock(unittest.TestCase):
    """test_mac.sh's two lock functions, run by bash on their own with the helper and a lock in a temporary folder."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.dir.name)
        self.lock = self.root / "ntk-vm.lock"
        text = SCRIPT.read_text(encoding="utf-8")
        # The helper with --lock pointing here: the one change to the functions under test.
        take = function_body(text, "vm_lock_take").replace('--stop "${VM_LOCK_STOP}"', f'--stop "${{VM_LOCK_STOP}}" --lock "{self.lock}"')
        self.functions = ("vm_lock_take() {\n" + take + "}\n" + "vm_lock_release() {\n" + function_body(text, "vm_lock_release")
                          + "}\n" + 'fail() { echo "Error: $*" >&2; exit 1; }\n')
        self.assertIn(f'--lock "{self.lock}"', self.functions)

    def tearDown(self):
        self.dir.cleanup()

    def run_shell(self, body, timeout=30):
        private = self.root / "private"
        private.mkdir(exist_ok=True)
        script = (f'set -euo pipefail\nROOT_DIR="{ROOT}"; PRIVATE="{private}"; RUN_ID="run-x"; VM_LOCK_PID=""; VM_LOCK_STOP=""\n'
                  + self.functions + body)
        return subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True, timeout=timeout,
                              env={"PATH": "/usr/bin:/bin", "HOME": str(self.root)})

    def test_held_the_run_goes_on_and_an_error_still_lets_go(self):
        done = self.run_shell('trap vm_lock_release EXIT\nvm_lock_take\necho GOING\n'
                              f'python3 -I -B "{HELPER}" status --lock "{self.lock}" || true\nfalse\necho NEVER\n')
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("[vm-lock] held for run-x", done.stdout)
        self.assertIn("GOING", done.stdout)
        self.assertIn('"repo": "native-toolkit"', done.stdout)
        self.assertNotIn("NEVER", done.stdout)
        self.assertEqual(ntk_vm_lock.status(str(self.lock)), (True, None), "the EXIT trap let go after a failure")

    def test_busy_the_run_stops_before_anything(self):
        with ntk_vm_lock.held("unity-native-plugin", "u-1", path=str(self.lock)):
            done = self.run_shell('trap vm_lock_release EXIT\nvm_lock_take\necho STARTED-A-VM\n')
        self.assertEqual(done.returncode, 1)
        self.assertNotIn("STARTED-A-VM", done.stdout)
        self.assertIn("repo unity-native-plugin, run u-1", done.stderr)
        self.assertIn("the shared VMs are in use by another run", done.stderr)

    def test_a_shell_killed_without_its_trap_lets_go(self):
        done = self.run_shell('vm_lock_take\nkill -9 $$\n')
        self.assertEqual(done.returncode, -9)
        self.assertTrue(wait_for(lambda: ntk_vm_lock.status(str(self.lock))[0]), "the helper let go after its shell")

    def test_the_run_takes_the_lock_before_any_vm_and_lets_go_after_the_finish(self):
        text = SCRIPT.read_text(encoding="utf-8")
        main = function_body(text, "main")
        take = main.index("  vm_lock_take\n")
        self.assertLess(main.index("trap on_exit EXIT"), take, "the trap that lets go is set first")
        for way in ("    run_vm_capi\n", "    run_vm_upgrade\n", "    run_vm\n"):
            self.assertLess(take, main.index(way), way)
        exit_body = function_body(text, "on_exit")
        self.assertLess(exit_body.index('vm_op finish "${RUN_ID}"'), exit_body.index("vm_lock_release"))
        self.assertLess(exit_body.index("vm_lock_release"), exit_body.index('rm -rf "${PRIVATE}"'))
        # Nothing but the run's ways reaches tart before the lock: tart and ssh appear only in functions main
        # calls after vm_lock_take.
        self.assertIsNone(re.search(r"\btart (list|ip|run|stop|clone|exec)\b", main))
        self.assertNotIn("vm_ssh", main)
        self.assertNotIn("vm_qualify", main)


if __name__ == "__main__":
    unittest.main()
