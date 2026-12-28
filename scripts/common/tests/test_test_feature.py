"""Self-tests of scripts/common/test_feature.py. No test script, device, simulator or VM is started."""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "common"))
import feature_names as names  # noqa: E402
import test_feature as tool  # noqa: E402

TABLE = names.load()
WINDOWS_HEADER = "windows/WindowsLibraryCApi/include/NativeToolkitC/Dialog.h"
SELF_TESTS = "scripts/common/test_scripts.sh"


def plan(*paths, **options):
    return tool.plan_for(TABLE, paths=paths, **options)


def wanted(result):
    return {os_name: result.wanted(os_name) for os_name in result.features}


def contract(os_name):
    return ("python3", f"scripts/{os_name}/check_c_abi_contract_{os_name}.py")


def names_of_headers(part):
    """The headers of the tree that a part of check_api.py collects, as paths of the repository."""
    with tempfile.TemporaryDirectory() as folder:
        part.collect(ROOT, None, Path(folder) / "headers")
        copied = {path.name: path.read_bytes() for path in (Path(folder) / "headers").iterdir()}
    listed = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--", *names.OSES], capture_output=True, check=True).stdout
    return [path for path in tool.nul_paths(listed) if f"include/{part.kept}/" in path
            and copied.get(Path(path).name) == (ROOT / path).read_bytes()]


def quiet(function, *args, **options):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        return function(*args, **options), out.getvalue()


class Paths(unittest.TestCase):

    def test_a_feature_path_needs_that_feature_on_its_os(self):
        result = plan("ios/IosLibrary/IosLibrary/Share/IosShareManager.swift", "mac/MacLibrary/MacLibrary/Dialog/X.swift")
        self.assertEqual(wanted(result), {"ios": ["Share"], "mac": ["Dialog"]})
        self.assertEqual(result.dist, {})

    def test_a_product_path_needs_the_contract_of_its_os(self):
        """The contract reads the headers against the sources and the tests of the C ABI: any of them can break it."""
        for path in ("ios/IosLibrary/IosLibrary/Share/Domain/Model/ShareError.swift", "ios/IosLibraryCApiTests/ShareTests.swift"):
            self.assertEqual(list(plan(path).checks), [contract("ios")], path)
        self.assertEqual(list(plan("windows/WindowsLibraryCApiTest/ShareTest.cpp").checks),
                         [contract("windows"), ("python3", "scripts/windows/check_cpp_api_contract.py")])

    def test_what_another_os_copies_needs_its_contract_too(self):
        sys.path.insert(0, str(ROOT / "scripts/mac"))
        import check_c_abi_contract_mac
        source = check_c_abi_contract_mac.MAC["COPY_OF"]["source"]
        self.assertEqual(list(plan(f"{source}/Registry.swift").checks), [contract("mac"), contract("ios")])

    def test_two_features_are_one_run(self):
        result = plan("android/a/Share.kt", "android/a/dialog/X.kt")
        self.assertEqual(wanted(result), {"android": ["Dialog", "Share"]})

    def test_a_common_path_needs_every_feature(self):
        for path in ("ios/IosLibrary/IosLibrary/Common/Log.swift", "ios/IosWorkspace.xcworkspace/contents.xcworkspacedata",
                     "ios/IosLibraryExample/IosLibraryExampleUITests/Support/ShareSheet.swift",
                     "ios/IosLibraryExample/IosLibraryExample/app-icon-attachment.png"):
            self.assertEqual(wanted(plan(path, "ios/x/Share/A.swift")), {"ios": None}, path)

    def test_the_test_image_of_macos_is_not_a_document(self):
        path = "mac/MacLibraryExample/MacLibraryExample/Assets.xcassets/test-image.imageset/test.png"
        self.assertEqual(wanted(plan(path)), {"mac": None})

    def test_a_document_needs_nothing(self):
        result = plan("android/.idea/gradle.xml", "artifact/topics/feature-scoped-testing/README.md", "docs/latest/x.html",
                      "ios/IosLibraryCApi/Doxyfile")
        self.assertEqual((result.features, result.checks, len(result.nothing)), ({}, {}, 4))

    def test_no_design_document_needs_a_check(self):
        result = plan("artifact/topics/ios-c-abi/designs/2026-11-03-ios-c-abi-c-abi-design-part2.md")
        self.assertEqual((result.features, result.checks, len(result.nothing)), ({}, {}, 1))

    def test_a_public_header_adds_the_distributable_and_every_contract(self):
        result = plan("ios/IosLibraryCApi/include/NativeToolkitC/Share.h")
        self.assertEqual((wanted(result), set(result.dist)), ({"ios": ["Share"]}, {"ios"}))
        self.assertEqual({c[1].split("/")[1] for c in result.checks if c[0] == "python3"}, {*names.OSES, "common"})
        self.assertIn(("python3", "scripts/common/check_c_names.py"), result.checks)
        self.assertIn(("python3", tool.API_CHECK, "--headers", "ios"), result.checks)
        self.assertIn((SELF_TESTS, *names.OSES), result.checks)

    def test_every_header_folder_the_comparison_reads_starts_it(self):
        import check_api
        for os_name, parts in check_api.PARTS.items():
            for part in parts:
                if part.built:
                    continue
                found = names_of_headers(part)
                self.assertTrue(found, f"{os_name} {part.title}")
                for path in found:
                    name = "mac" if os_name == "macos" else os_name
                    self.assertIn(("python3", tool.API_CHECK, "--headers", name), plan(path).checks, path)

    def test_an_export_list_needs_the_distributable_and_one_feature(self):
        result = plan("ios/IosLibraryCApi/IosLibraryCApi/IosLibraryCApi.exp", "ios/x/Share/A.swift")
        self.assertEqual((wanted(result), set(result.dist)), ({"ios": ["Dialog", "Share"]}, {"ios"}))
        self.assertEqual(list(result.checks), [contract("ios")])

    def test_a_script_needs_the_self_tests_of_everyone_who_uses_it(self):
        self.assertEqual(list(plan("scripts/ios/check_c_abi_contract_ios.py").checks), [(SELF_TESTS, "ios", "mac")])
        self.assertEqual(list(plan("scripts/ios/tests/test_ios_ui_runner.py").checks), [(SELF_TESTS, "ios")])
        self.assertEqual(list(plan("scripts/common/docs_source.py", "scripts/ios/tests/x.py").checks), [(SELF_TESTS,)])

    def test_a_runner_needs_a_real_run(self):
        self.assertEqual(wanted(plan("scripts/mac/mac_ui_runner.py")), {"mac": ["Dialog"]})
        self.assertEqual(wanted(plan("scripts/mac/check_c_abi_contract_mac.py")), {})

    def test_what_every_os_chooses_with_needs_a_real_run_on_every_os(self):
        for path in ("feature_names.py", "test_feature.py", "test_features.json"):
            result = plan(f"scripts/common/{path}")
            self.assertEqual((wanted(result), list(result.checks)), ({o: ["Dialog"] for o in names.OSES}, [(SELF_TESTS,)]))
        self.assertEqual(wanted(plan("scripts/common/docs_source.py")), {})

    def test_a_distribution_script_needs_the_distributable_of_its_users(self):
        result = plan("scripts/ios/check_ios_dist.py")
        self.assertEqual((wanted(result), set(result.dist)), ({"ios": ["Dialog"], "mac": ["Dialog"]}, {"ios", "mac"}))
        result = plan("scripts/windows/nuget/x/y.nuspec")
        self.assertEqual((wanted(result), set(result.dist)), ({"windows": ["Dialog"]}, {"windows"}))

    def test_a_released_folder_is_checked_as_that_release(self):
        self.assertEqual(list(plan("dist/1.15.0/mac/x").checks), [("python3", "scripts/mac/check_mac_dist.py", "1.15.0")])

    def test_the_site(self):
        self.assertEqual(set(plan("website/src/x.mdx").checks), {("scripts/common/verify_manual.sh",), (SELF_TESTS, "website")})

    def test_a_path_without_a_rule_stops(self):
        for path in ("linux/x.c", "newfile", "scripts/linux/x.py", "scripts/new.py", "dist/latest", ".github/workflows/other.yml",
                     "README.md.bak", "android"):
            with self.assertRaises(tool.Stop, msg=path):
                plan(path)

    def test_every_tracked_path_has_a_rule(self):
        raw = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--", ":!docs", ":!manual", ":!dist"],
                             capture_output=True, check=True).stdout
        paths = tool.nul_paths(raw)
        self.assertGreater(len(paths), 2000)
        plan(*paths)


class Features(unittest.TestCase):

    def test_a_named_feature_runs_on_every_os(self):
        result = tool.plan_for(TABLE, features=["Share"])
        self.assertEqual(wanted(result), {o: ["Share"] for o in names.OSES})
        self.assertEqual(result.dist, {})
        self.assertEqual(set(tool.plan_for(TABLE, features=["Share"], with_dist=True).dist), set(names.OSES))

    def test_an_unknown_feature_stops(self):
        for wrong in (["share"], ["Share", "Camera"], []):
            with self.assertRaises(tool.Stop):
                tool.plan_for(TABLE, features=wrong)


class Changed(unittest.TestCase):

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        self.git("config", "diff.renames", "true")
        for name in ("Dialog/kept.txt", "Dialog/moved.txt", "staged.txt", "unstaged.txt", "deleted.txt", "both.txt"):
            self.write(name, name * 20)
        self.write(".gitignore", "ignored\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def test_everything_that_is_not_committed(self):
        self.write("staged.txt", "1")
        self.git("add", "staged.txt")
        self.write("unstaged.txt", "1")
        (self.root / "deleted.txt").unlink()
        self.write("new file\nline 日本.txt", "1")
        self.write("ignored", "1")
        (self.root / "Share").mkdir()
        self.git("mv", "Dialog/moved.txt", "Share/moved.txt")
        original = (self.root / "both.txt").read_text()
        self.write("both.txt", "staged only")
        self.git("add", "both.txt")
        self.write("both.txt", original)
        self.assertEqual(tool.changed_paths(self.root), sorted([
            "staged.txt", "unstaged.txt", "deleted.txt", "new file\nline 日本.txt", "Dialog/moved.txt", "Share/moved.txt", "both.txt"]))

    def test_since_reads_the_commits_of_this_branch_and_what_is_not_committed(self):
        self.git("branch", "other")
        self.git("checkout", "-qb", "work")
        self.write("committed.txt", "1")
        self.git("add", "-A")
        self.git("commit", "-qm", "work")
        self.git("checkout", "-q", "other")
        self.write("theirs.txt", "1")
        self.git("add", "-A")
        self.git("commit", "-qm", "theirs")
        self.git("checkout", "-q", "work")
        self.write("new.txt", "1")
        self.assertEqual(tool.changed_paths(self.root, "other"), ["committed.txt", "new.txt"])
        self.assertEqual(tool.changed_paths(self.root), ["new.txt"])

    def test_an_unknown_commit_stops(self):
        with self.assertRaises(tool.Stop):
            tool.changed_paths(self.root, "nothing")


class Targets(unittest.TestCase):

    def problems(self, targets, **answers):
        calls = []

        def call(command, **_):
            calls.append(command)
            for word, (status, out) in answers.items():
                if any(word in part for part in command):
                    return subprocess.CompletedProcess(command, status, out, "")
            raise AssertionError(command)
        return tool.target_problems(targets, call), calls

    SIMULATORS = json.dumps({"devices": {"iOS-26": [{"udid": "SIM"}]}})

    def test_a_simulator_with_simulator_app_closed(self):
        self.assertEqual(self.problems({"ios": "SIM"}, simctl=(0, self.SIMULATORS), pgrep=(1, ""))[0], [])

    def test_an_iphone_is_refused(self):
        found, calls = self.problems({"ios": "PHONE"}, simctl=(0, self.SIMULATORS), pgrep=(1, ""))
        self.assertIn("is not a simulator", found[0])
        self.assertEqual([c[:2] for c in calls], [["xcrun", "simctl"], ["pgrep", "-x"]])

    def test_simulator_app_open_or_unknown_is_refused(self):
        self.assertIn("is open", self.problems({"ios": "SIM"}, simctl=(0, self.SIMULATORS), pgrep=(0, "12"))[0][0])
        self.assertIn("cannot tell", self.problems({"ios": "SIM"}, simctl=(0, self.SIMULATORS), pgrep=(3, ""))[0][0])
        self.assertIn("cannot list", self.problems({"ios": "SIM"}, simctl=(0, "?"), pgrep=(1, ""))[0][0])

    def test_android(self):
        self.assertEqual(self.problems({"android": "E"}, adb=(0, "device\n"))[0], [])
        self.assertTrue(self.problems({"android": "E"}, adb=(0, "offline\n"))[0])
        self.assertTrue(self.problems({"android": "E"}, adb=(1, ""))[0])

    def test_the_vm_of_the_target_must_run(self):
        def vms(state):
            return json.dumps([{"Name": "ntk-macos-15-new", "State": state}, {"Name": "ntk-macos-26-7", "State": "stopped"}])
        self.assertEqual(self.problems({"mac": "vm"}, tart=(0, vms("running")))[0], [])
        self.assertIn("not running", self.problems({"mac": "vm"}, tart=(0, vms("stopped")))[0][0])
        self.assertIn("ntk-macos-26-7", self.problems({"mac": "vm26"}, tart=(0, vms("running")))[0][0])
        self.assertIn("cannot list", self.problems({"mac": "vm"}, tart=(1, ""))[0][0])


class Execute(unittest.TestCase):

    def execute(self, plan, targets, skipped=(), statuses=(), text="", platform="darwin"):
        out = Path(self.enterContext(tempfile.TemporaryDirectory()))
        commands, statuses = [], list(statuses)

        def run(env, command, log):
            commands.append((env, command))
            Path(log).write_text(text)
            return statuses.pop(0) if statuses else 0
        passed, printed = quiet(tool.execute, plan, targets, skipped, out, run, platform=platform)
        return passed, printed, commands

    def test_a_python_check_starts_with_the_python_that_runs_this(self):
        # Windows has no python3, or only the alias that opens the Microsoft Store.
        for platform in ("darwin", "linux", "win32"):
            _, _, commands = self.execute(plan(WINDOWS_HEADER), {}, ["sh-checks", "windows", "windows-dist"],
                                          platform=platform)
            self.assertIn(({}, [sys.executable, "scripts/windows/check_c_abi_contract_windows.py"]), commands, platform)
            self.assertFalse(any(c[0] == "python3" for _, c in commands), platform)

    def test_windows_does_not_start_a_shell_script_and_the_run_says_so(self):
        checks = plan("scripts/windows/tests/x.py")
        passed, printed, commands = self.execute(checks, {}, platform="win32")
        self.assertFalse(passed, "a self-test that did not run must not look like a pass")
        self.assertFalse(any(c[0].endswith(".sh") for _, c in commands))
        self.assertIn("NOT RUN: Windows does not start a shell script; run it on a Mac or in CI, then --skip sh-checks",
                      printed)
        passed, printed, _ = self.execute(checks, {}, ["sh-checks"], platform="win32")
        self.assertTrue(passed)
        self.assertIn("left out (--skip sh-checks)", printed)
        self.assertIn("Windows does not start a shell script", printed.split("Not run:")[1])
        _, _, commands = self.execute(checks, {})
        self.assertIn(({}, [SELF_TESTS, "windows"]), commands, "macOS and Linux still start it")

    def test_only_a_mac_compares_the_public_headers(self):
        comparison = [sys.executable, tool.API_CHECK, "--headers", "windows"]
        left = ["windows", "windows-dist"]
        for platform in ("linux", "win32"):
            passed, printed, commands = self.execute(plan(WINDOWS_HEADER), {}, left, platform=platform)
            self.assertFalse(passed)
            self.assertNotIn(({}, comparison), commands)
            self.assertIn("NOT RUN: it reads the headers with the clang of Xcode; run it on a Mac, then --skip sh-checks", printed)
            self.assertTrue(self.execute(plan(WINDOWS_HEADER), {}, [*left, "sh-checks"], platform=platform)[0])
        self.assertIn(({}, comparison), self.execute(plan(WINDOWS_HEADER), {}, left)[2])

    def test_skipping_the_shell_checks_does_not_leave_an_os_out(self):
        # An OS's own tests are a shell script too: on Windows they do not start, and only --skip <os> leaves them out.
        passed, printed, commands = self.execute(tool.plan_for(TABLE, features=["Dialog"]), {"android": "E"},
                                                 ["ios", "mac", "windows", "sh-checks"], platform="win32")
        self.assertFalse(passed)
        self.assertEqual(commands, [])
        self.assertIn("then --skip android", printed)
        self.assertNotIn("left out (--skip sh-checks)", printed)

    def test_one_failure_does_not_stop_the_rest(self):
        passed, printed, commands = self.execute(tool.plan_for(TABLE, features=["Share"]),
                                                 {"ios": "SIM", "mac": "vm", "android": "E"}, ["windows"], [0, 1])
        self.assertFalse(passed)
        self.assertEqual(len(commands), 7)
        self.assertEqual(printed.count("FAILED (1)"), 1)

    def test_an_os_without_a_target_fails_and_a_skipped_one_is_listed(self):
        plan_share = tool.plan_for(TABLE, features=["Share"])
        passed, printed, commands = self.execute(plan_share, {"android": "E"}, ["windows", "mac"])
        self.assertFalse(passed)
        self.assertIn("ios      everything: NOT RUN: no target", printed)
        self.assertEqual(len(commands), 1)
        passed, printed, _ = self.execute(plan_share, {"android": "E"}, ["windows", "mac", "ios"])
        self.assertTrue(passed)
        for line in ("windows: everything (--skip)", "ios: everything (--skip)", "android: the tests of the other features"):
            self.assertIn(line, printed)

    def test_what_a_script_did_not_run_is_repeated(self):
        _, printed, _ = self.execute(tool.plan_for(TABLE, features=["Share"]), {"android": "E"}, ["windows", "mac", "ios"],
                                     text="x\n[not run] smoke: not changed\n x [not run] no\n")
        self.assertIn("  android: smoke: not changed\n", printed)
        self.assertNotIn("android: no", printed)

    def test_a_failed_check_fails(self):
        self.assertFalse(self.execute(plan("scripts/ios/tests/x.py"), {}, statuses=[1])[0])
        self.assertTrue(self.execute(plan("scripts/ios/tests/x.py"), {})[0])

    def test_every_feature_is_the_script_without_feature(self):
        _, printed, commands = self.execute(plan("android/gradle.properties"), {"android": "E"})
        self.assertEqual(commands[-1], ({}, ["scripts/android/test_android.sh", "--serial", "E"]))
        self.assertNotIn("other features", printed)

    def test_the_distributable(self):
        _, _, commands = self.execute(plan("ios/IosLibraryCApi/include/NativeToolkitC/Share.h"), {"ios": "SIM"})
        product = [c for _, c in commands if c[0].endswith("test_ios.sh")]
        self.assertEqual(["--with-dist" in c for c in product], [False, True, False])
        self.assertTrue(all(c[-2:] == ["--feature", "Share"] or "--with-dist" in c for c in product))
        header = plan("mac/MacLibraryCApi/include/NativeToolkitC/Share.h")
        passed, printed, commands = self.execute(header, {"mac": "vm"})
        self.assertFalse(any("--with-dist" in c for _, c in commands))
        self.assertIn("mac: the distributable: build it", printed)
        self.assertFalse(passed, "the distributable was needed and nothing checked it")
        passed, printed, _ = self.execute(header, {"mac": "vm"}, ["mac-dist"])
        self.assertTrue(passed)
        self.assertIn("mac: the distributable: build it", printed)

    def test_the_real_runner_keeps_the_output_and_the_status(self):
        log = Path(self.enterContext(tempfile.TemporaryDirectory())) / "log"
        code = "import sys; sys.stdout.buffer.write(b'a\\n[not run] b\\n'); sys.exit(3)"
        script = f"import sys; sys.path.insert(0, {str(ROOT / 'scripts/common')!r}); import test_feature as t; " \
                 f"sys.exit(t.run_logged({{'X': '1'}}, [sys.executable, '-c', {code!r}], {str(log)!r}))"
        done = subprocess.run([sys.executable, "-c", script], capture_output=True)
        self.assertEqual((done.returncode, done.stdout), (3, b"a\n[not run] b\n"))
        self.assertEqual(tool.left_out(log), ["b"])

    def test_a_command_that_cannot_start_fails_and_the_rest_goes_on(self):
        log = Path(self.enterContext(tempfile.TemporaryDirectory())) / "log"
        self.assertEqual(quiet(tool.run_logged, {}, ["/nowhere/command"], log)[0], 127)


class Main(unittest.TestCase):

    def test_nothing_starts_when_a_target_is_wrong(self):
        started = []
        saved = tool.target_problems, tool.execute
        tool.target_problems, tool.execute = lambda targets: ["ios: no"], lambda *a: started.append(a)
        self.addCleanup(lambda: (setattr(tool, "target_problems", saved[0]), setattr(tool, "execute", saved[1])))
        status, printed = quiet(tool.main, ["run", "--feature", "Share", "--ios", "X"])
        self.assertEqual((status, started), (2, []))
        self.assertIn("nothing was started", printed)

    def test_plan_starts_nothing(self):
        saved = tool.target_problems
        tool.target_problems = lambda targets: self.fail("plan looked at a target")
        self.addCleanup(lambda: setattr(tool, "target_problems", saved))
        status, printed = quiet(tool.main, ["plan", "--feature", "Share,Dialog", "--skip", "windows"])
        self.assertEqual(status, 0)
        self.assertIn("--feature Dialog,Share", printed)
        self.assertIn("--skip: will not run", printed)

    def test_the_names_written_twice_agree(self):
        runner = (ROOT / "scripts/ios/ios_ui_runner.py").read_text(encoding="utf-8")
        xcode = __import__("re").search(r'^CAPI_UI_XCODE = "([\d.]+)"', runner, flags=8).group(1)
        self.assertEqual(tool.XCODE_C_ABI, f"/Applications/Xcode{xcode}.app/Contents/Developer")
        mac = (ROOT / "scripts/mac/test_mac.sh").read_text(encoding="utf-8")
        self.assertIn('VM_NAME="ntk-macos-15-new"; [[ "${WHERE}" == vm26 ]] && VM_NAME="ntk-macos-26-7"', mac)

    def test_wrong_calls(self):
        for arguments in (["run"], ["plan", "--feature", "Share", "--changed"], ["plan", "--feat", "Share"],
                          ["run", "--feature", "Share", "--mac", "mac"], ["run", "--feature", "Share", "--skip", "linux"]):
            with self.assertRaises(SystemExit, msg=arguments) as stopped, contextlib.redirect_stderr(io.StringIO()):
                tool.main(arguments)
            self.assertEqual(stopped.exception.code, 2)
        self.assertEqual(quiet(tool.main, ["plan", "--feature", "share"])[0], 2)


if __name__ == "__main__":
    unittest.main()
