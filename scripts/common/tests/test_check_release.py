"""Self-tests of scripts/common/check_release.py with stand-ins for the checks: whatever stops a release makes the exit
status 1, and nothing is left out without a word."""

import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/common"))
import check_release as tool  # noqa: E402

GOOD = {"one": ("the first", lambda release, name: (tool.OK, "fine")),
        "two": ("the second", lambda release, name: (tool.NOT_NEEDED, "nothing changed")),
        "three": ("the third", lambda release, name: (tool.NOTE, "large")),
        "self-tests": ("alone", lambda release, name: (tool.OK, "fine"))}


def explode(release, name):
    raise ValueError("no such file")


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def call(self, *arguments, checks=None):
        out = io.StringIO()
        with mock.patch.object(tool, "CHECKS", {**GOOD, **(checks or {})}), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = tool.main(list(arguments), root=self.root)
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue()


class Table(Case):
    def test_all_passed(self):
        code, text = self.call("1.2.0")
        self.assertEqual(code, 0, text)
        self.assertIn("All 4 checks passed for 1.2.0", text)

    def test_one_that_does_not_pass_stops_the_release_and_the_others_still_run(self):
        for name, check in (("a failure", lambda release, name: (tool.FAIL, "broken")),
                            ("a missing record", lambda release, name: (tool.MISSING, "no record")), ("a check that stops", explode)):
            for place in ("one", "self-tests"):
                with self.subTest(name, place=place):
                    code, text = self.call("1.2.0", checks={place: ("the broken", check)})
                    self.assertEqual(code, 1)
                    self.assertIn(f"NOT READY: 1 of 4 checks stop the release 1.2.0: {place}.", text)
                    self.assertRegex(text, r"(?m)^NOTE +three ")

    def test_some_of_them_never_say_ready(self):
        code, text = self.call("1.2.0", "--only", "one,two")
        self.assertEqual(code, 3)
        self.assertIn("2 checks did not run: this does not say that 1.2.0 is ready", text)
        self.assertNotIn("three", text)
        self.assertEqual(self.call("1.2.0", "--only", "one", checks={"one": ("", explode)})[0], 1)

    def test_a_wrong_call(self):
        for arguments in ((), ("1.2", ), ("1.2.0", "--only", "four"), ("1.2.0", "--only", ""), ("1.2.0", "--skip", "one")):
            with self.subTest(arguments):
                self.assertEqual(self.call(*arguments)[0], 2)


class Commands(Case):
    def run_script(self, text):
        path = self.root / "check.py"
        path.write_text(text, encoding="utf-8")
        (self.root / tool.LOGS).mkdir(parents=True, exist_ok=True)
        return tool.script("check.py", "{version}", xcode="/an/Xcode")(tool.Release(self.root, "1.2.0"), "check")

    def test_the_exit_status_decides(self):
        self.assertEqual(self.run_script("print('FAIL 0'); print('ok   all')"), (tool.OK, "ok   all"))
        self.assertEqual(self.run_script("print('OK one'); print('FAIL two'); print('end'); raise SystemExit(1)"), (tool.FAIL, "FAIL two"))
        self.assertEqual(self.run_script("raise SystemExit(1)"), (tool.FAIL, "it wrote nothing"))

    def test_a_step_that_is_skipped_is_not_the_line_shown(self):
        self.assertEqual(self.run_script("print('OK   names'); print('SKIP symbols')")[1], "OK   names")

    def test_the_version_the_xcode_and_the_log(self):
        self.assertEqual(self.run_script("import os, sys; print(sys.argv[1], os.environ['DEVELOPER_DIR'])")[1], "1.2.0 /an/Xcode")
        self.assertEqual((self.root / tool.LOGS / "check.log").read_text(encoding="utf-8"), "1.2.0 /an/Xcode\n")


class OwnChecks(Case):
    def git(self, *arguments):
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com", *arguments], check=True, capture_output=True)

    def put(self, path, text=""):
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text, encoding="utf-8")

    def setUp(self):
        super().setUp()
        self.git("init", "-q", "-b", "feature/NTKIT-1")
        self.put("windows/WindowsLibrary/a.cpp", "a\n")
        self.put(".gitignore", "/build/\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "one")
        self.git("tag", "1.1.0")
        self.release = tool.Release(self.root, "1.2.0")

    def test_the_branch(self):
        self.assertEqual(tool.branch(self.release, "")[0], tool.OK)
        self.git("switch", "-qc", "develop")
        self.assertEqual(tool.branch(self.release, "")[0], tool.FAIL)
        self.git("switch", "-q", "--detach")
        self.assertEqual(tool.branch(self.release, "")[0], tool.FAIL)

    def test_everything_is_committed(self):
        self.assertEqual(tool.committed(self.release, "")[0], tool.OK)
        self.put("new.txt")
        self.assertEqual(tool.committed(self.release, ""), (tool.FAIL, "1 files are not committed, such as new.txt"))

    def test_the_version_of_the_site(self):
        for name, (folder, *patterns) in tool.set_release.ARTIFACTS.items():
            for pattern in patterns:
                self.put(f"dist/1.2.0/{folder}/{pattern.format('2.1.0' if name == 'ios' else '2.0.0')}")
        right = {"release": "1.2.0", "lib": {"android": "2.0.0", "ios": "2.1.0", "macos": "2.0.0", "windows": "2.0.0"}}
        self.put("website/release.json", json.dumps(right))
        self.assertEqual(tool.site_version(self.release, "")[0], tool.OK)
        for wrong in ({**right, "release": "1.1.0"}, {**right, "lib": {**right["lib"], "ios": "2.0.0"}}):
            self.put("website/release.json", json.dumps(wrong))
            self.assertEqual(tool.site_version(self.release, "")[0], tool.FAIL)

    def test_the_sanitizer_run_is_needed_when_the_libraries_changed(self):
        read = tool.record("windows-asan")
        self.assertEqual(read(self.release, "")[0], tool.NOT_NEEDED)
        self.put("windows/WindowsLibrary/a.cpp", "b\n")
        self.git("commit", "-qam", "two")
        self.assertEqual(read(self.release, "")[0], tool.MISSING)

    def test_a_run_without_a_record_is_missing_and_says_the_command(self):
        state, text = tool.record("ios-capi")(self.release, "")
        self.assertEqual(state, tool.MISSING)
        self.assertIn("scripts/ios/test_ios.sh --udid <simulator> --capi", text)

    def test_a_large_readme_is_a_note(self):
        self.put("artifact/topics/a/README.md", "x" * 21000)
        self.assertEqual(tool.small_readmes(self.release, "")[0], tool.NOTE)


class RealTree(unittest.TestCase):
    def test_every_run_of_the_tests_is_in_the_table(self):
        self.assertEqual([name for name in tool.CHECKS if name.startswith("test-")], [f"test-{slot}" for slot in tool.test_record.RUNS])

    def test_every_checker_of_the_tree_is_in_the_table(self):
        """A new check_*.py is added to the table, or named here with the reason."""
        elsewhere = {"scripts/common/check_api.py": "in the table as api", "scripts/common/check_release.py": "this tool",
                     "scripts/common/check_design_consistency.py": "for a design document while it is written",
                     "scripts/common/check_sample_app_inputs.py": "for a new sample app",
                     "scripts/common/check_vulnerabilities.py": "asks a service outside; a person looks at it in the release"}
        text = (ROOT / "scripts/common/check_release.py").read_text(encoding="utf-8")
        there = {path.relative_to(ROOT).as_posix() for path in (ROOT / "scripts").glob("*/check_*.py")} - set(elsewhere)
        shapes = re.findall(r'"(scripts/[^"]*check_[^"]*\.py)"', text)
        named = {shape.replace("{name}", os_name) for shape in shapes for os_name in tool.OSES}
        self.assertEqual(there - named, set())
        self.assertEqual({path for path in named if not (ROOT / path).is_file()}, set())

    def test_the_other_files_it_calls_are_there(self):
        for path in ("scripts/common/verify_manual.sh", "scripts/common/test_scripts.sh", "website/.nvmrc", "website/release.json"):
            self.assertTrue((ROOT / path).is_file(), path)


if __name__ == "__main__":
    unittest.main()
