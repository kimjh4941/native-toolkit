#!/usr/bin/env python3
"""check_vulnerabilities.py: what it reads of Gradle's tree and of OSV's answer (no network, no Gradle)."""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_vulnerabilities as c  # noqa: E402

TREE = """releaseRuntimeClasspath - Runtime classpath of /release.
+--- androidx.core:core-ktx:1.18.0
|    +--- androidx.annotation:annotation:1.8.1 -> 1.10.0 (*)
|    \\--- org.jetbrains.kotlin:kotlin-stdlib -> 2.2.21
\\--- org.jetbrains.kotlinx:kotlinx-coroutines-bom:1.9.0 (c)

(*) - Indicates repeated occurrences of a transitive dependency subtree.
"""
FOUR = {("androidx.core:core-ktx", "1.18.0"), ("androidx.annotation:annotation", "1.10.0"),
        ("org.jetbrains.kotlin:kotlin-stdlib", "2.2.21"), ("org.jetbrains.kotlinx:kotlinx-coroutines-bom", "1.9.0")}


class CheckVulnerabilities(unittest.TestCase):

    def main(self, tree, results):
        answers = [tree, json.dumps({"results": results})]
        with mock.patch.object(c, "run", side_effect=answers), contextlib.redirect_stdout(io.StringIO()) as out, \
                contextlib.redirect_stderr(io.StringIO()) as err:
            return c.main(), out.getvalue() + err.getvalue()

    def test_the_version_that_gradle_chose_is_read(self):
        self.assertEqual(c.components(TREE), FOUR)

    def test_what_cannot_be_read_is_not_left_out(self):
        for line in ("+--- a.b:c:1.0 FAILED", "+--- a.b:c", "+--- a.b:c:{strictly 1.0}"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                c.components(line)

    def test_a_vulnerability_fails_and_names_its_component(self):
        code, text = self.main(TREE, [{}, {"vulns": [{"id": "GHSA-x"}]}, {}, {}])
        self.assertEqual(code, 1)
        self.assertIn("FAIL androidx.core:core-ktx 1.18.0: https://osv.dev/GHSA-x", text)
        self.assertEqual(self.main(TREE, [{}, {}, {}, {}])[0], 0)

    def test_not_checked_is_not_a_pass(self):
        self.assertEqual(self.main(TREE, [{}])[0], 2)
        self.assertEqual(self.main("nothing here", [])[0], 2)
        with mock.patch.object(c, "run", side_effect=ValueError("offline")), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(c.main(), 2)


if __name__ == "__main__":
    unittest.main()
