"""Break each check of the manual Windows C example checker and confirm it notices.

Each case copies the files the checker reads into a temporary tree, makes one
small change there, and asserts that the named check fails. The real tree is
never touched. A case whose own anchor text is missing fails too, so a case
cannot go quiet because the file it edits has moved on.

The compile check is not exercised here: it needs Visual Studio, and a case
that silently passes without it would be worse than no case at all. Run
`python scripts/windows/check_manual_c_examples_windows.py` on Windows for that one.

Run: python3 -m unittest discover -s scripts/windows/tests -p test_check_manual_c_examples_windows.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
CHECKER = ROOT / "scripts" / "windows" / "check_manual_c_examples_windows.py"
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ("windows", "common")]
import check_manual_c_examples_windows  # noqa: E402

DEF = "windows/WindowsLibraryCApi/WindowsLibraryCApi.def"
INCLUDE = "windows/WindowsLibraryCApi/include"
DOCS = "website/src/content/docs"


def page(feature, lang=""):
    return f"{DOCS}/{lang + '/' if lang else ''}guide/windows/{feature}.md"


PAGES = [page(feature, lang) for feature in ("dialog", "clipboard", "notification") for lang in ("", "ja", "ko")]


class CheckerCase(unittest.TestCase):
    def setUp(self):
        self.tree = pathlib.Path(tempfile.mkdtemp(prefix="manual-c-check-"))
        self.addCleanup(shutil.rmtree, self.tree, True)
        for fragment in PAGES + [DEF]:
            target = self.tree / fragment
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / fragment, target)
        shutil.copytree(ROOT / INCLUDE, self.tree / INCLUDE)

    def run_checker(self, *arguments):
        # --require-compile is left off: the compile check reports SKIP without
        # Visual Studio, and these cases are about the other three.
        result = subprocess.run(
            [sys.executable, str(CHECKER), "--root", str(self.tree), *arguments],
            capture_output=True, text=True, encoding="utf-8", errors="replace")
        return result.returncode, result.stdout + result.stderr

    def edit(self, fragment, old, new):
        path = self.tree / fragment
        text = path.read_text(encoding="utf-8-sig")
        self.assertIn(old, text, f"the anchor is gone from {fragment}")
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def assertFails(self, check):
        code, output = self.run_checker()
        self.assertEqual(code, 1, output)
        self.assertRegex(output, rf"FAIL {check}", output)


class CleanTree(CheckerCase):
    def test_passes(self):
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertNotIn("FAIL", output)


class Coverage(CheckerCase):
    def test_a_new_export_that_no_example_shows(self):
        self.edit(DEF, "ntk_version", "ntk_version_two\n    ntk_version")
        self.assertFails("coverage")

    def test_an_example_that_drops_a_function(self):
        self.edit(page("clipboard"),
                  "ntk_clipboard_clear(session)", "ntk_clipboard_session_free(session)")
        self.assertFails("coverage")


class Symbols(CheckerCase):
    def test_a_function_the_headers_do_not_declare(self):
        self.edit(page("dialog"),
                  "ntk_dialog_show_alert(&request", "ntk_dialog_show_alert_box(&request")
        self.assertFails("symbols")

    def test_a_constant_the_headers_do_not_declare(self):
        self.edit(page("clipboard"),
                  "NTK_CLIPBOARD_WRITE_SENSITIVE", "NTK_CLIPBOARD_WRITE_SECRET")
        self.assertFails("symbols")


class Parity(CheckerCase):
    def test_an_up_to_date_translation_whose_code_differs(self):
        # Inside a C block, so that the C++ examples above it are not the ones
        # being edited: only the C ABI section is compared.
        self.edit(page("clipboard", "ja"),
                  'ntk_clipboard_copy_text(session, "Hello from native-toolkit"',
                  'ntk_clipboard_copy_text(session, "Hello"')
        self.assertFails("parity")

    def test_an_up_to_date_translation_missing_a_block(self):
        path = self.tree / page("dialog", "ko")
        text = path.read_text(encoding="utf-8-sig")
        start = text.index("```c\n", text.index("<!-- id: c-abi"))
        end = text.index("```", start + 5) + 3
        path.write_text(text[:start] + text[end:], encoding="utf-8")
        self.assertFails("parity")

    def test_a_stale_translation_whose_code_differs_warns(self):
        self.edit(page("clipboard"),
                  'ntk_clipboard_copy_text(session, "Hello from native-toolkit"',
                  'ntk_clipboard_copy_text(session, "Hello"')
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("WARN parity: stale translations show other code", output)


class MissingFiles(CheckerCase):
    def test_a_missing_def_fails_rather_than_skips(self):
        (self.tree / DEF).unlink()
        self.assertFails("coverage")

    def test_missing_headers_fail_rather_than_skip(self):
        shutil.rmtree(self.tree / INCLUDE)
        self.assertFails("symbols")

    def test_a_missing_translation_is_skipped(self):
        (self.tree / page("clipboard", "ko")).unlink()
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("SKIP parity: languages without the C ABI section", output)

    def test_a_missing_source_fails(self):
        shutil.rmtree(self.tree / "website")
        self.assertFails("the manual is readable")

    def test_a_feature_page_without_the_section_fails(self):
        self.edit(page("dialog"), "<!-- id: c-abi -->", "<!-- id: c-api -->")
        self.assertFails("the manual is readable")
        output = self.run_checker()[1]
        self.assertIn("guide/windows/dialog.md has no section with the id c-abi", output)
        self.assertIn("reads as the C ABI section but its id is c-api", output)


class Options(CheckerCase):
    @unittest.skipIf(check_manual_c_examples_windows.find_msbuild(), "MSBuild is here: the examples compile instead")
    def test_require_compile_fails_when_msbuild_is_absent(self):
        code, output = self.run_checker("--require-compile")
        self.assertEqual(code, 1, output)
        self.assertIn("FAIL compile", output)
        self.assertNotIn("SKIP compile", output)

    def test_without_require_compile_an_absent_msbuild_skips(self):
        if check_manual_c_examples_windows.find_msbuild():
            self.skipTest("MSBuild is here: the examples compile instead")
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("SKIP compile", output)

    def test_the_old_version_argument_is_a_usage_error(self):
        code, output = self.run_checker("1.15.0")
        self.assertEqual(code, 2, output)
        self.assertIn("release.json", output)

    def test_an_unknown_argument_is_a_usage_error(self):
        code, output = self.run_checker("--require-compiles")
        self.assertEqual(code, 2, output)

    def test_the_sources_are_compiled_as_utf_8(self):
        # A stale translation's block is compiled with its Japanese or Korean
        # comments. Only a Windows PC with MSBuild compiles, so this is also
        # checked where the compile step is skipped.
        self.assertIn("<AdditionalOptions>/utf-8 ", check_manual_c_examples_windows.PROJECT)


if __name__ == "__main__":
    unittest.main()
