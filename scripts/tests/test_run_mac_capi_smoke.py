"""The macOS C ABI smoke runner's gates, run without building or launching anything.

VmGateTest: run and panel-share start nothing unless the VM gate holds (review v1 of TB-9, B-1); on a machine
whose kern.hv_vmm_present is not 1 the gate refuses whatever the environment says. It runs only "vm-check",
which evaluates the gate and does nothing else, and is skipped inside a VM.
EntitlementTest: an entitlement counts only when its value is the boolean true (B-3): false, a string, a
missing key, an empty file and a file that is not a property list are each told apart.
CommandTest: build and interface refuse before doing anything without DEVELOPER_DIR or with a --work that exists.

Run: python3 -m unittest discover -s scripts/tests
"""

import os
import pathlib
import plistlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUNNER = ROOT / "scripts" / "run_mac_capi_smoke.sh"


def run(*arguments, env=None):
    return subprocess.run(["bash", str(RUNNER), *arguments], capture_output=True, text=True,
                          env=env or dict(os.environ), timeout=60)


def in_a_vm():
    finished = subprocess.run(["/usr/sbin/sysctl", "-n", "kern.hv_vmm_present"], capture_output=True, text=True)
    return finished.stdout.strip() == "1"


@unittest.skipIf(in_a_vm(), "inside a VM the gate depends on NTK_HOST and the marker; this case is for the host")
class VmGateTest(unittest.TestCase):

    def test_the_host_is_refused(self):
        finished = run("vm-check")
        self.assertEqual(96, finished.returncode, finished.stderr)
        self.assertIn("kern.hv_vmm_present is not 1", finished.stderr)

    def test_the_runners_word_does_not_replace_the_fact(self):
        finished = run("vm-check", env={**os.environ, "NTK_HOST": "vm"})
        self.assertEqual(96, finished.returncode, finished.stderr)

    def test_run_and_panel_share_stop_at_the_gate(self):
        with tempfile.TemporaryDirectory() as work:
            (pathlib.Path(work) / "summary-build.txt").write_text("== built\n")
            for command in ("run", "panel-share"):
                with self.subTest(command=command):
                    finished = run(command, "--work", work, env={**os.environ, "NTK_HOST": "vm"})
                    self.assertEqual(96, finished.returncode, finished.stderr)
                    self.assertEqual("", finished.stdout)
                    self.assertEqual(["summary-build.txt"], os.listdir(work))


class EntitlementTest(unittest.TestCase):

    def value(self, data, key="com.apple.security.app-sandbox"):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "entitlements.plist"
            path.write_bytes(data)
            finished = run("entitlement", "--plist", str(path), "--key", key)
            self.assertEqual(0, finished.returncode, finished.stderr)
            return finished.stdout.strip()

    def test_the_values_are_told_apart(self):
        plist = plistlib.dumps({"com.apple.security.app-sandbox": True,
                                "com.apple.security.cs.disable-library-validation": False,
                                "com.apple.security.files.user-selected.read-only": "true"})
        self.assertEqual("true", self.value(plist))
        self.assertEqual("false", self.value(plist, "com.apple.security.cs.disable-library-validation"))
        self.assertEqual("invalid", self.value(plist, "com.apple.security.files.user-selected.read-only"))
        self.assertEqual("missing", self.value(plist, "com.apple.security.get-task-allow"))

    def test_a_binary_plist_reads_the_same(self):
        plist = plistlib.dumps({"com.apple.security.app-sandbox": False}, fmt=plistlib.FMT_BINARY)
        self.assertEqual("false", self.value(plist))

    def test_no_entitlements_and_not_a_plist(self):
        self.assertEqual("missing", self.value(b""))
        self.assertEqual("invalid", self.value(b"<plist><dict><key>x</key>"))


class CommandTest(unittest.TestCase):

    def test_build_needs_developer_dir_and_a_new_work_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {key: value for key, value in os.environ.items() if key != "DEVELOPER_DIR"}
            finished = run("build", "--dist", folder, "--work", str(pathlib.Path(folder) / "work"), env=env)
            self.assertEqual(2, finished.returncode)
            self.assertIn("set DEVELOPER_DIR", finished.stderr)
            finished = run("build", "--dist", folder, "--work", folder,
                           env={**os.environ, "DEVELOPER_DIR": "/Applications/Xcode26.6.app/Contents/Developer"})
            self.assertEqual(2, finished.returncode)
            self.assertIn("exists; give a new folder", finished.stderr)

    def test_an_unknown_command(self):
        self.assertEqual(2, run("launch").returncode)


if __name__ == "__main__":
    unittest.main()
