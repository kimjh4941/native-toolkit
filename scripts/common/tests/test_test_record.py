"""Self-tests of scripts/common/test_record.py: which options make a full run, what a record depends on, and when it
stops counting. No test of the product runs."""

import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/common"))
import test_record as record  # noqa: E402

SCRIPT = {"android": "scripts/android/test_android.sh", "ios": "scripts/ios/test_ios.sh", "mac": "scripts/mac/test_mac.sh",
          "windows": "scripts/windows/test_windows.ps1"}


class Options(unittest.TestCase):
    def test_the_twelve_runs(self):
        self.assertEqual(len(record.RUNS), 12)
        for slot, run in record.RUNS.items():
            with self.subTest(slot):
                script, *options = run.command.replace("\\", "/").split()
                self.assertEqual(script, SCRIPT[run.runner])
                self.assertEqual(record.run_of(run.runner, options), slot)

    def test_options_that_change_nothing_are_allowed(self):
        for runner, options, slot in (("android", "--hwasan --include-host --serial emulator-5554", "android"),
                                      ("ios", "--name-each-test --udid 1", "ios"),
                                      ("mac", "--where vm --vm another --keep-vm-run --capi", "macos-vm-capi"),
                                      ("windows", "-asan", "windows-asan"), ("windows", "-IncludeDestructive", "windows")):
            with self.subTest(options):
                self.assertEqual(record.run_of(runner, options.split()), slot)

    def test_anything_else_is_not_a_full_run(self):
        for runner, options in (("android", "--serial 1"), ("android", "--serial 1 --include-host --feature Dialog"),
                                ("android", "--serial 1 --include-host --skip-unit"), ("android", "--serial 1 --include-host --baseline"),
                                ("android", "--include-host --serial"), ("ios", "--udid 1 --capi --feature Dialog"),
                                ("ios", "--udid 1 --skip-unit"), ("ios", "--udid 1 --dry-run"), ("ios", "--udid 1 --capi --name-each-test"),
                                ("ios", "--udid 1 --enumerate-udid 2 --approved list --devicectl-id 3"), ("ios", "--udid 1 --capi --capi-ui"),
                                ("mac", "--capi"), ("mac", "--where vm27"), ("mac", "--where vm --upgrade"), ("mac", "--where vm --baseline"),
                                ("mac", "--where vm --where vm26"), ("windows", "-Asan -Filter"), ("windows", "-Baseline"),
                                ("windows", "-Asan -IncludeDestructive"), ("windows", "-SkipUnitTests")):
            with self.subTest(options):
                self.assertIsNone(record.run_of(runner, options.split()))

    def test_the_runners_have_these_options(self):
        """An option that was renamed in a runner would make every run "not a full run" without a word."""
        for run in record.RUNS.values():
            text = (ROOT / SCRIPT[run.runner]).read_text(encoding="utf-8")
            for name in (*run.needs, *run.may):
                with self.subTest(runner=run.runner, option=name):
                    self.assertRegex(text, rf"\n +{name}\) " if name.startswith("--") else rf"\n    \[switch\]\${name[1:]},?\n")


class RealTree(unittest.TestCase):
    def test_every_runner_says_which_run_it_is(self):
        for runner, path in SCRIPT.items():
            text = (ROOT / path).read_text(encoding="utf-8")
            self.assertEqual(text.count("""'--run', "$PID\"""" if runner == "windows" else '--run "$$" --'), 1, path)

    def test_the_name_of_a_simulator_is_not_recorded(self):
        text = (ROOT / SCRIPT["ios"]).read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"record end ios .*--on (.*)", text), ['"simulator-${LABEL##*-}"'] * 3)

    def test_the_runners_begin_and_end_a_record(self):
        for runner, path in SCRIPT.items():
            text = (ROOT / path).read_text(encoding="utf-8")
            begins, ends = (len(re.findall(rf"^\s*(?:record {word} {runner}\b|Write-Record '{word}')", text, re.M)) for word in ("begin", "end"))
            self.assertEqual((begins, ends), (3, 3) if runner == "ios" else (1, 1), path)

    def test_the_last_thing_a_runner_does_is_the_end_of_the_record(self):
        for runner in ("android", "ios"):
            last = (ROOT / SCRIPT[runner]).read_text(encoding="utf-8").rstrip().splitlines()[-1]
            self.assertTrue(last.startswith(f"record end {runner} "), last)

    def test_the_version_numbers_are_where_they_are_left_out(self):
        for path in record.VERSIONED:
            with self.subTest(path):
                content = (ROOT / path).read_bytes()
                without = record.without_version(path, content)
                self.assertNotEqual(without, content)
                self.assertNotRegex(without.decode("utf-8"), r"(?i)version[^\n]*\b2\.\d+\.\d+")

    def test_what_the_runners_use_of_the_common_scripts(self):
        """A common script that a runner's scripts import or name is an input, or is known not to change a result."""
        no_input = {"test_feature.py", "test_record.py", "test_scripts.sh",  # it calls the runners, it reads the results, it is named
                    "dist_source.py",  # it writes and compares which sources a distributable is from
                    "dist_licence.py", "dist_symbols.py",  # the licence texts and the debug symbols of a distributable; no test runs them
                    "coverage_report.py",  # --coverage makes no record
                    "docs_source.py",  # check_android_dist.py reads the manual with it, not the libraries
                    "check_api.py", "check_c_names.py",  # they read the headers, after a change or at a release
                    "check_design_consistency.py", "verify_manual.sh"}  # named in comments
        common = {path.name for path in (ROOT / "scripts/common").iterdir() if path.is_file()}
        files = [path for folder in ("android", "ios", "mac", "windows") for path in (ROOT / "scripts" / folder).iterdir() if path.is_file()]
        files += [ROOT / "scripts/common" / name for name in record.COMMON if name.endswith(".py")]
        used = set()
        for path in files:
            if record.NOT_INPUTS.search(path.relative_to(ROOT).as_posix()):
                continue
            text = path.read_text(encoding="utf-8")
            used |= {name for name in common if re.search(rf"\b{re.escape(name)}\b|^(?:import|from) {re.escape(name.removesuffix('.py'))}\b", text, re.M)}
        self.assertLessEqual(set(record.COMMON), common)
        self.assertEqual(used - no_input, set(record.COMMON))

    def test_the_inputs_of_the_real_tree(self):
        found = record.inputs(ROOT, "mac")
        self.assertIn("scripts/mac/test_mac.sh", found)
        self.assertIn("scripts/common/feature_names.py", found)
        self.assertTrue(any(path.startswith("mac/MacLibrary/") for path in found))
        self.assertFalse([path for path in found if "/tests/" in path and path.startswith("scripts/") or path.startswith(("ios/", "scripts/ios/"))])


class Records(unittest.TestCase):
    OPTIONS = ["--serial", "secret-serial", "--include-host"]

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.put("android/gradle.properties", "libraryVersion=1.0.0\nother=1\n")
        self.put("android/android_library_capi/src/main/cpp/include/NativeToolkitC/Common.h", "#define NTK_VERSION_MAJOR 1\n#define NTK_VERSION 0x010000\n")
        self.put("android/Library.kt", "class Library\n")
        self.put("scripts/android/test_android.sh", "run\n")
        self.put("scripts/android/tests/test_it.py", "self-test\n")
        self.put("scripts/common/feature_names.py", "names\n")
        self.put("scripts/common/check_api.py", "api\n")
        self.put(".gitignore", "/build/\n")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "one")
        self.results = self.root / "build/results.jsonl"
        self.write_results()

    def put(self, path, text):
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text, encoding="utf-8")

    def git(self, *arguments):
        return subprocess.run(["git", "-C", str(self.root), *arguments], check=True, capture_output=True, text=True).stdout

    def write_results(self, host=("H-01_a", "H-02_b", "H-03_c", "H-04_d"), more=()):
        self.put("build/results.jsonl", "".join(json.dumps(line) + "\n" for line in (
            {"test": "unit:A#a", "result": "passed"}, {"test": "unit:A#b", "result": "skipped"},
            *({"test": f"Host#{name}", "result": "passed"} for name in host), *more)))

    def call(self, *arguments, options=None, process=1):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = record.main([*arguments, "--run", str(process), "--", *(self.OPTIONS if options is None else options)], root=self.root)
        return code, out.getvalue()

    def begin(self, **options):
        self.assertEqual(self.call("begin", "android", **options)[0], 0)

    def end(self, **options):
        return self.call("end", "android", "--results", str(self.results), "--on", "phone-35", **options)

    def state(self):
        return record.state(self.root, "android")

    def full(self):
        self.begin()
        code, text = self.end()
        self.assertEqual(code, 0, text)

    def test_a_run_that_passed_counts(self):
        self.assertEqual(self.state(), (False, "no record"))
        self.full()
        counts, text = self.state()
        self.assertTrue(counts)
        self.assertRegex(text, r"^5 passed, 1 skipped, \d{4}-\d\d-\d\d, [0-9a-f]{8}, phone-35$")

    def test_the_record_names_no_device_and_no_path(self):
        self.full()
        text = (self.root / "build/test-records/android.json").read_text(encoding="utf-8")
        self.assertNotIn("secret-serial", text)
        self.assertNotIn(str(self.root), text)

    def test_a_run_that_did_not_end_takes_the_older_record_away(self):
        self.full()
        self.begin()
        counts, text = self.state()
        self.assertFalse(counts)
        self.assertIn("did not pass or was stopped", text)

    def test_a_part_of_the_tests_leaves_the_record_as_it_is(self):
        self.full()
        for options in (["--serial", "1", "--include-host", "--feature", "Dialog"], ["--serial", "1"]):
            self.begin(options=options)
            self.assertIn("not a full run", self.end(options=options)[1])
        self.assertTrue(self.state()[0])

    def test_a_change_of_what_the_tests_depend_on_ends_the_record(self):
        for path in ("android/Library.kt", "android/New.kt", "scripts/android/test_android.sh", "scripts/common/feature_names.py", "android/gradle.properties"):
            with self.subTest(path):
                self.full()
                old = (self.root / path).read_text(encoding="utf-8") if (self.root / path).exists() else None
                self.put(path, (old or "") + "changed\n")
                counts, text = self.state()
                self.assertFalse(counts)
                self.assertIn("1 files changed since", text)
                self.assertIn(path, text)
                if old is None:
                    (self.root / path).unlink()
                else:
                    self.put(path, old)
                self.assertTrue(self.state()[0])

    def test_a_file_that_is_gone_ends_the_record(self):
        self.full()
        (self.root / "android/Library.kt").unlink()
        self.assertFalse(self.state()[0])

    def test_other_changes_and_a_commit_leave_it(self):
        self.full()
        self.put("scripts/common/check_api.py", "another\n")
        self.put("scripts/android/tests/test_it.py", "another\n")
        self.put("ios/Library.swift", "another\n")
        self.put("android/.idea/name.xml", "another\n")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "two")
        self.assertTrue(self.state()[0])

    def test_the_version_of_the_library_is_left_out(self):
        self.full()
        self.put("android/gradle.properties", "libraryVersion=2.3.4\nother=1\n")
        self.put("android/android_library_capi/src/main/cpp/include/NativeToolkitC/Common.h", "#define NTK_VERSION_MAJOR 2\n#define NTK_VERSION 0x020304\n")
        self.assertTrue(self.state()[0])

    def test_a_version_that_moved_is_an_error(self):
        self.full()
        self.put("android/gradle.properties", "other=1\n")
        code, text = self.call("begin", "android")
        self.assertEqual(code, 1)
        self.assertIn("no version number in android/gradle.properties", text)
        self.assertEqual(self.state(), (False, "no record"))  # a run began, and nobody can say what it is of

    def test_line_ends_as_windows_checks_them_out_are_no_change(self):
        self.full()
        self.git("config", "core.autocrlf", "true")
        for path in ("android/Library.kt", "android/gradle.properties"):
            (self.root / path).write_bytes((self.root / path).read_bytes().replace(b"\n", b"\r\n"))
        self.assertTrue(self.state()[0], self.state()[1])

    def test_a_change_during_the_run_is_not_recorded(self):
        self.begin()
        self.put("android/Library.kt", "changed\n")
        code, text = self.end()
        self.assertEqual(code, 1)
        self.assertIn("changed while the tests ran", text)
        self.assertFalse(self.state()[0])

    def test_results_that_do_not_say_it_passed(self):
        failed = ({"test": "unit:A#c", "result": "failed"}, )
        unknown = ({"test": "unit:A#c", "result": "crashed"}, )
        for name, options in (("failed", {"more": failed}), ("unknown", {"more": unknown}), ("host", {"host": ("H-01_a", "H-02_b", "H-03_c")})):
            with self.subTest(name):
                self.write_results(**options)
                self.begin()
                self.assertEqual(self.end()[0], 1)
                self.assertFalse(self.state()[0])
        self.put("build/results.jsonl", "")
        self.begin()
        self.assertEqual(self.end()[0], 1)

    def test_of_two_runs_at_a_time_the_last_to_begin_counts(self):
        self.begin(process=1)
        self.begin(process=2)
        code, text = self.end(process=1)
        self.assertEqual(code, 1)
        self.assertIn("another one began after it", text)
        self.assertFalse(self.state()[0])
        self.assertEqual(self.end(process=2)[0], 0)
        self.assertTrue(self.state()[0])

    def test_a_run_that_begins_while_another_ends(self):
        self.begin(process=1)
        real = record.inputs

        def meanwhile(root, runner):
            found = real(root, runner)
            with unittest.mock.patch.object(record, "inputs", real):
                self.begin(process=2)
            return found
        with unittest.mock.patch.object(record, "inputs", meanwhile):
            self.assertEqual(self.end(process=1)[0], 1)
        self.assertFalse(self.state()[0])

    def test_an_end_needs_its_begin(self):
        self.assertEqual(self.end()[0], 1)
        self.full()
        self.assertEqual(self.end()[0], 1)

    def test_a_record_that_cannot_be_read_does_not_count(self):
        self.full()
        self.put("build/test-records/android.json", "{}")
        with self.assertRaises(record.Stop):
            self.state()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(record.main(["status"], root=self.root), 1)
        self.assertIn("cannot be read", out.getvalue())

    def test_the_user_s_index_and_objects_stay(self):
        self.put("android/Library.kt", "changed\n")
        self.put("android/New.kt", "new\n")
        before = self.git("status", "--porcelain"), self.git("count-objects")
        self.begin()
        self.assertEqual((self.git("status", "--porcelain"), self.git("count-objects")), before)

    def test_the_lines_of_the_c_abi_s_runs(self):
        self.put("build/results.jsonl", '{"status": "PASS", "step": "a"}\n{"status": "FAIL", "step": "b"}\n{"status": "SKIP", "step": "c"}\n')
        self.assertEqual(record.counted(self.results)[0], {"passed": 1, "failed": 1, "skipped": 1})
        self.put("build/results.jsonl", '{"status": "PASS", "tests": 315, "names": [], "variant": "asan"}\n{"status": "FAIL", "tests": 2, "names": [], "variant": "tsan"}\n')
        self.assertEqual(record.counted(self.results)[0], {"passed": 315, "failed": 2})

    def test_counts_given_as_numbers(self):
        self.put("windows/A.cpp", "a\n")
        self.call("begin", "windows", options=[])
        code, text = self.call("end", "windows", "--count", "passed=7", "--count", "skipped=2", options=[])
        self.assertEqual(code, 0, text)
        self.assertIn("7 passed, 2 skipped", record.state(self.root, "windows")[1])
        self.call("begin", "windows", options=[])
        self.assertEqual(self.call("end", "windows", "--count", "passed=0", options=[])[0], 1)


if __name__ == "__main__":
    unittest.main()
