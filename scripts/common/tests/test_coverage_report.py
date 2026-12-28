"""coverage_report.py: the two lists it makes of xccov's JSON and of JaCoCo's XML, and that a report without a measurement fails."""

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
import coverage_report as c  # noqa: E402

RUNNERS = ("scripts/ios/test_ios.sh", "scripts/mac/test_mac.sh", "scripts/android/test_android.sh")


def function(name, line, count, lines=3):
    return {"name": name, "lineNumber": line, "executionCount": count, "executableLines": lines}


def xccov(*functions, covered=6, lines=10, path="/Users/someone/work/ios/IosLibrary/IosLibrary/A.swift", target="IosLibrary.framework"):
    file = {"path": path, "coveredLines": covered, "executableLines": lines, "functions": list(functions)}
    return {"targets": [{"name": target, "files": [file]}, {"name": "IosLibraryTests.xctest", "files": []}]}


JACOCO = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE report PUBLIC "-//JACOCO//DTD Report 1.1//EN" "report.dtd">
<report name="x"><package name="com/example">
<class name="com/example/A" sourcefilename="A.kt">
<method name="ran" desc="()V" line="4"><counter type="INSTRUCTION" missed="1" covered="5"/></method>
<method name="never" desc="()V" line="9"><counter type="INSTRUCTION" missed="7" covered="0"/></method>
<method name="empty" desc="()V" line="12"><counter type="INSTRUCTION" missed="0" covered="0"/></method></class>
<class name="com/example/A$Inner" sourcefilename="A.kt">
<method name="inside" desc="()V" line="7"><counter type="INSTRUCTION" missed="2" covered="0"/></method></class>
<sourcefile name="A.kt"><counter type="INSTRUCTION" missed="10" covered="5"/><counter type="LINE" missed="3" covered="1"/></sourcefile>
</package></report>"""


class CoverageReport(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def run_it(self, kind, report, *more):
        path = self.folder / "report"
        path.write_text(report if isinstance(report, str) else json.dumps(report), encoding="utf-8")
        said, wrong = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(wrong):
            code = c.main([kind, str(path), "--name", "lib", "--out", str(self.folder / "out"), *more])
        return code, said.getvalue(), wrong.getvalue()

    def lists(self):
        return [(self.folder / "out" / f"lib-{name}.txt").read_text(encoding="utf-8") for name in ("files", "not-run")]

    def test_xccov(self):
        code, said, _ = self.run_it("xccov", xccov(function("ran()", 3, 2), function("never()", 8, 0),
                                                   function("implicit closure #1 in ran()", 4, 0), function("none()", 9, 0, 0)),
                                    "--target", "IosLibrary.framework")
        self.assertEqual(code, 0)
        self.assertIn("lib: 60.0% of the lines ran (6 of 10, 1 files); 1 functions never ran", said)
        files, never = self.lists()
        self.assertIn("  60.0%      6/10     ios/IosLibrary/IosLibrary/A.swift", files)
        self.assertEqual(never.splitlines()[2:], ["ios/IosLibrary/IosLibrary/A.swift:8  never()"])
        self.assertNotIn("someone", files + never)

    def test_a_function_that_other_tests_ran_is_not_listed(self):
        other = self.folder / "other"
        other.write_text(json.dumps(xccov(function("one()", 8, 1), function("two()", 9, 0))), encoding="utf-8")
        code, _, _ = self.run_it("xccov", xccov(function("one()", 8, 0), function("two()", 9, 0)),
                                 "--target", "IosLibrary.framework", "--also", str(other))
        self.assertEqual(code, 0)
        files = self.lists()[0]
        self.assertIn("60.0% of the lines ran in its own tests (6 of 10, 1 files)\nThe lines are of the library's own tests alone.", files)
        self.assertEqual(self.lists()[1].splitlines()[2:], ["ios/IosLibrary/IosLibrary/A.swift:9  two()"])

    def test_jacoco(self):
        code, said, _ = self.run_it("jacoco", JACOCO)
        self.assertEqual(code, 0)
        self.assertIn("lib: 25.0% of the lines ran (1 of 4, 1 files); 2 functions never ran", said)
        self.assertEqual(self.lists()[1].splitlines()[2:], ["com/example/A.kt:7  A$Inner.inside", "com/example/A.kt:9  A.never"])

    def test_no_measurement_is_not_a_result(self):
        for report, message in ((xccov(covered=0), "no line ran"), (xccov(covered=0, lines=0), "no line of code"),
                                (xccov(target="Other.framework"), "0 targets named"), ("{", "Error"), ("{}", "0 targets named")):
            code, _, wrong = self.run_it("xccov", report, "--target", "IosLibrary.framework")
            self.assertEqual(code, 1, wrong)
            self.assertIn(message, wrong)
        self.assertEqual(self.run_it("jacoco", "<report/>")[0], 1)
        self.assertEqual(self.run_it("jacoco", "<report>")[0], 1)
        self.assertFalse((self.folder / "out").exists())

    def test_the_runners_call_it(self):
        """Each runner has --coverage, stops before it starts anything when it is given with others, and its run makes no record."""
        import test_record
        for runner, options in zip(RUNNERS, (["--udid", "x"], ["--where", "vm"], ["--serial", "x"])):
            text = (ROOT / runner).read_text(encoding="utf-8")
            self.assertRegex(text, r"\n\s+--coverage\) COVERAGE=1; shift ;;", runner)
            self.assertIn("coverage_report.py", text, runner)
            for more in (["--baseline"], ["--feature", "Share"], ["--skip-unit"]):
                ran = subprocess.run(["bash", str(ROOT / runner), *options, *more, "--coverage"], capture_output=True, text=True, timeout=60)
                self.assertNotEqual(ran.returncode, 0, (runner, more))
                self.assertIn("Error: --coverage takes no other option but", ran.stderr, (runner, more))
                self.assertEqual(ran.stdout, "", (runner, more))
            self.assertIsNone(test_record.run_of(runner.split("/")[1], [*options, "--coverage"]), runner)


if __name__ == "__main__":
    unittest.main()
