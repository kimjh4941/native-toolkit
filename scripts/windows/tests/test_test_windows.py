"""What can be checked of test_windows.ps1 without Windows: the filter of -Feature keeps exactly the UI test classes the
rule of scripts/common/feature_names.py keeps, and the script builds that filter. Running it needs a Windows PC."""

import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "common"))
import feature_names  # noqa: E402

SCRIPT = ROOT / "scripts" / "windows" / "test_windows.ps1"
BASELINE = ROOT / "scripts" / "windows" / "baselines" / "test_windows.baseline.json"
UI_TESTS = ROOT / "windows" / "WindowsLibraryExampleUITest"


def ui_classes():
    """{class: its namespace} of the test classes of the UI test project."""
    found = {}
    for path in UI_TESTS.rglob("*.cs"):
        if not {"bin", "obj"} & set(path.relative_to(UI_TESTS).parts):
            text = path.read_text(encoding="utf-8-sig")
            namespace = re.search(r"^namespace ([\w.]+)", text, re.M)
            for name in re.findall(r"\[TestClass\][^{]*?\bclass (\w+)", text):
                found[name] = namespace.group(1) if namespace else ""
    return found


class Feature(unittest.TestCase):
    def setUp(self):
        self.features = feature_names.load()["features"]
        self.classes = ui_classes()

    def test_the_classes_are_found(self):
        ran = {t.split("/")[1].split(".")[0] for t in json.loads(BASELINE.read_text(encoding="utf-8"))["outcomes"]
               if t.startswith("ui/")}
        self.assertEqual(ran - set(self.classes), set(), "the baseline has classes this reading does not find")
        self.assertGreater(len(self.classes), 5)

    def test_contains_gives_what_the_rule_gives(self):
        for wanted in self.features:
            others = [f for f in self.features if f != wanted]
            for name, namespace in self.classes.items():
                with self.subTest(wanted=wanted, name=name):
                    # ClassName of the filter is the full name: the namespace must name no other feature either.
                    kept = not any(other in f"{namespace}.{name}" for other in others)
                    own = feature_names.feature_of(name, self.features)
                    self.assertEqual(kept, own in (None, wanted))

    def test_the_script_builds_that_filter_from_the_table(self):
        text = SCRIPT.read_text(encoding="utf-8-sig")
        self.assertIn("scripts\\common\\test_features.json", text)
        self.assertIn("\"ClassName!~$_\" }) -join '&'", text)
        self.assertIn("if ($PSBoundParameters.ContainsKey('Feature')) {", text, "an empty -Feature would run everything")

    def test_what_did_not_pass_or_run_fails(self):
        text = SCRIPT.read_text(encoding="utf-8-sig")
        self.assertIn("if ($failed.Count -gt 0 -or ($missing.Count -gt 0 -and -not $Baseline) -or $noBaseline "
                      "-or -not $settingsOk -or $asanReports -gt 0) {\n    exit 1", text)
        self.assertIn("-ne 'Passed' -and $results[$_] -ne 'NotExecuted'", text)
        self.assertIn("ClipboardHistoryDestructive", " ".join(self.classes))

    def test_the_tests_of_the_baseline_are_in_the_sources(self):
        script = SCRIPT.read_text(encoding="utf-8-sig")
        class_line, method = (re.search(rf"\$text, '({start}.*)'\)", script).group(1)
                              for start in (r"\(\?m\)\^\\s\*\(\?:", r"\(\?m\)\^\\s\*\\\["))
        found = set()
        for path in UI_TESTS.rglob("*.cs"):
            if not {"bin", "obj"} & set(path.relative_to(UI_TESTS).parts):
                text = path.read_text(encoding="utf-8-sig")
                classes = list(re.finditer(class_line, text))
                for mark in re.finditer(method, text):
                    found.add(f"{[c for c in classes if c.start() < mark.start()][-1].group(1)}.{mark.group(1)}")
        tests = {re.match(r"\w+\.\w+", t[3:]).group() for t in json.loads(BASELINE.read_text(encoding="utf-8"))["outcomes"]
                 if t.startswith("ui/")}
        self.assertGreater(len(found), 80)
        self.assertEqual(tests - found, set(), "removed or renamed on purpose: take the baseline again on the Windows PC")


class Asan(unittest.TestCase):
    """-Asan (artifact/topics/memory-sanitizers/designs/2026-12-14-windows-asan-design.md): running it needs Visual
    Studio, so this holds the parts whose loss would let a memory error pass unseen."""

    def setUp(self):
        self.script = SCRIPT.read_text(encoding="utf-8-sig")
        self.props = (ROOT / "scripts" / "windows" / "asan.props").read_text(encoding="utf-8-sig")

    def test_the_build_is_instrumented_beside_the_ordinary_one(self):
        # EnableASAN only works from the command line, not from a property sheet.
        self.assertIn("@('/p:EnableASAN=true', \"/p:ForceImportBeforeCppTargets=$AsanProps\",", self.script)
        self.assertIn("<BasicRuntimeChecks>Default</BasicRuntimeChecks>", self.props, "/RTC cannot go with ASan")
        self.assertIn("<IntDir>$(IntDir)asan\\</IntDir>", self.props)
        self.assertIn("<OutDir>$(OutDir)asan\\</OutDir>", self.props)
        self.assertIn("$outDir = Join-Path $outDir 'asan'", self.script)

    def test_a_build_without_asan_stops_before_the_tests(self):
        # Such a build passes every test and reports nothing.
        self.assertIn("$_ -notmatch '/fsanitize=address'", self.script)
        self.assertIn("$records.Count -lt $projects", self.script)
        self.assertIn("-notmatch 'clang_rt\\.asan_dynamic'", self.script)
        call = self.script.index("            Assert-AsanBuild $outDir $asanRuntime")
        self.assertLess(call, self.script.index("$unitCode = (Invoke-Logged $vstest"))

    def test_a_report_or_a_run_without_results_fails(self):
        self.assertIn("-match 'ERROR: AddressSanitizer'", self.script)
        self.assertIn("$asanReports += Write-AsanReports $unitLog", self.script)
        self.assertIn("$asanReports += $reports", self.script)
        self.assertIn("Fail \"The unit tests stopped before writing their results", self.script)
        self.assertIn("if ($code -eq 0 -and $reports -eq 0) { 'Passed' }", self.script)
        self.assertIn("if ($Asan -and $unitCode -ne 0 -and", self.script)
        # The report goes to stderr: kept only when stderr is.
        self.assertIn("& $program @arguments 2>&1 |", self.script)
        self.assertIn("Tee-Object -FilePath $log", self.script)

    def test_every_unit_and_smoke_test_of_the_baseline_must_run(self):
        self.assertIn("if ($Asan -and $key.StartsWith('ui/')) { continue }", self.script)
        self.assertIn("Fail \"-Asan needs the baseline", self.script)
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))["outcomes"]
        self.assertGreater(len([t for t in baseline if t.startswith(("unit/", "smoke/"))]), 400)

    def test_it_takes_none_of_the_ui_arguments(self):
        self.assertIn("if ($Feature -or $Filter -or $SkipUnitTests -or $Baseline -or $IncludeDestructive) {", self.script)

    def test_the_defaults_stop_at_the_first_report(self):
        self.assertIn("Remove-Item Env:ASAN_OPTIONS", self.script)
        self.assertNotIn("continue_on_error", self.script)


if __name__ == "__main__":
    unittest.main()
