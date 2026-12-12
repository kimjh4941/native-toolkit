"""Break each check of the manual macOS C example checker and confirm it notices.

Each case writes a small source of its own into a temporary tree: one feature
page of guide/macos/ in three languages (manual_pages.py) whose C ABI section
(id c-abi) has two blocks. The first uses every function, one `(void)ntk_x;` a line
(coverage reads code, not comments); the second is real code. The examples are checked against Appendix A of part 2, copied into the tree; the cases with headers write them from it.
The real tree is never touched.

The compile cases need Xcode's clang and are skipped, saying so, without it.

Run: python3 -m unittest discover -s scripts/mac/tests -p test_check_manual_c_examples_mac.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
CHECKER = ROOT / "scripts" / "mac" / "check_manual_c_examples_mac.py"
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ('mac', 'ios', 'common', 'common/tests')]
import c_abi_contract_common  # noqa: E402
import check_manual_c_examples_mac  # noqa: E402
import manual_c_examples_common  # noqa: E402
import manual_pages  # noqa: E402

DESIGN = check_manual_c_examples_mac.DESIGN
INCLUDE = check_manual_c_examples_mac.INCLUDE
OS = "macos"
FEATURE = "clipboard"
CLANG = check_manual_c_examples_mac.find_clang(None) and check_manual_c_examples_mac.find_sdk()

CODE = """\
static void NTK_CALL on_result(void* user_data, ntk_share_error error, uint32_t system_code, ntk_share_result* result)
{
    (void)user_data;
    (void)error;
    (void)system_code;
    ntk_share_result_free(result);
}

ntk_clipboard_error error = ntk_clipboard_cancel_detection(1);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_share_result_free(NULL);
}
"""


def failures(output):
    return [line.strip() for line in output.splitlines() if line.strip().startswith("FAIL")]


class MacManualChecker(unittest.TestCase):

    def setUp(self):
        self.tree = pathlib.Path(tempfile.mkdtemp(prefix="manual-c-check-mac-"))
        self.addCleanup(shutil.rmtree, self.tree, True)
        (self.tree / DESIGN).parent.mkdir(parents=True)
        shutil.copy(ROOT / DESIGN, self.tree / DESIGN)
        design = (ROOT / DESIGN).read_text(encoding="utf-8")
        self.appendix = c_abi_contract_common.appendix_headers(design)
        self.functions = set(c_abi_contract_common.declarations(
            c_abi_contract_common.appendix_code(design))["function"])
        every = "".join(f"(void){name};\n" for name in sorted(self.functions))
        manual_pages.write(self.tree, OS, FEATURE, [every, CODE])

    def write_headers(self, names=None):
        folder = self.tree / INCLUDE / "NativeToolkitC"
        folder.mkdir(parents=True)
        for name, code in self.appendix.items():
            if names is None or name in names:
                (folder / name).write_text(code, encoding="utf-8")

    def run_checker(self, *arguments):
        result = subprocess.run([sys.executable, str(CHECKER), "--root", str(self.tree), *arguments],
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
        return result.returncode, result.stdout + result.stderr

    def edit_file(self, fragment, old, new):
        path = self.tree / fragment
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text, f"the anchor is gone from {fragment}")
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def edit(self, suffix, old, new):
        """Edit the page of one language ("", ".ja" or ".ko")."""
        self.edit_file(manual_pages.path(self.tree, OS, FEATURE, suffix).relative_to(self.tree), old, new)

    def edit_all(self, old, new):
        """Edit all three languages the same way, the translations brought up to date."""
        for suffix in ("", ".ja", ".ko"):
            self.edit(suffix, old, new)
        manual_pages.rehash(self.tree, OS, FEATURE)

    def assertFails(self, check, *arguments):
        code, output = self.run_checker(*arguments)
        self.assertEqual(code, 1, output)
        self.assertTrue(any(check in line for line in failures(output)), output)

    # --- the unbroken tree --------------------------------------------------

    def test_passes_against_appendix_a(self):
        code, output = self.run_checker()
        self.assertEqual((code, failures(output)), (0, []), output)
        self.assertIn("OK   headers: the examples are checked against Appendix A of part 2 (no macOS header yet)", output)
        self.assertIn(f"coverage: every exported function appears in an example ({len(self.functions)})", output)
        self.assertEqual(len(self.functions), 104)

    def test_passes_against_the_headers(self):
        self.write_headers()
        (self.tree / DESIGN).unlink()
        code, output = self.run_checker()
        self.assertEqual((code, failures(output)), (0, []), output)
        self.assertIn("OK   headers: the examples are checked against the macOS headers", output)

    # --- headers ------------------------------------------------------------

    def test_some_headers_written_and_others_not(self):
        self.write_headers({"Common.h", "Clipboard.h"})
        self.assertFails("headers")

    def test_no_headers_and_no_design(self):
        (self.tree / DESIGN).unlink()
        self.assertFails("headers")

    def test_an_appendix_a_that_cannot_be_read(self):
        self.edit_file(DESIGN, "NTK_SHARE_ERROR_NONE = 0", "NTK_SHARE_ERROR_NONE = 0 + 0")
        self.assertFails("headers")

    # --- coverage, symbols and parity ---------------------------------------

    def test_a_function_no_example_shows(self):
        self.edit_all("(void)ntk_share_content_async;\n", "")
        self.assertFails("coverage")

    def test_a_name_appendix_a_does_not_declare(self):
        self.edit_all("ntk_clipboard_cancel_detection(1)", "ntk_clipboard_cancel_all(1)")
        self.assertFails("symbols")

    def test_a_constant_appendix_a_does_not_declare(self):
        self.edit_all("NTK_CLIPBOARD_ERROR_NONE", "NTK_CLIPBOARD_ERROR_NOTHING")
        self.assertFails("symbols")

    # --- where the examples are --------------------------------------------

    def test_another_os_folder_is_not_read_as_macos(self):
        # A C ABI section of another OS's folder must not stand in for guide/macos/.
        docs = self.tree / manual_pages.DOCS
        for lang in ("", "ja/", "ko/"):
            shutil.move(str(docs / f"{lang}guide/macos"), str(docs / f"{lang}guide/windows"))
        self.assertFails("the manual is readable")

    def test_a_block_under_the_next_heading_is_not_of_the_section(self):
        self.edit_all("Nothing here.", "```c\nntk_not_declared();\n```")
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)

    def test_a_block_in_a_section_under_c_abi_is_of_it(self):
        self.edit_all("<!-- id: next", "<!-- id: more -->\n### More\n\n```c\nntk_not_declared();\n```\n\n<!-- id: next")
        self.assertFails("symbols")

    def test_a_c_abi_heading_under_another_id(self):
        manual_pages.second(self.tree, OS)
        self.edit_all("<!-- id: c-abi", "<!-- id: c-api")
        self.assertFails("the manual is readable")
        self.assertIn("reads as the C ABI section but its id is c-api", self.run_checker()[1])

    def test_a_feature_page_without_the_section(self):
        manual_pages.second(self.tree, OS)
        self.edit_all("<!-- id: c-abi", "<!-- id: native")
        self.edit_all("## C ABI", "## Native")
        self.assertFails("the manual is readable")
        self.assertIn(f"guide/{OS}/{FEATURE}.md has no section with the id c-abi", self.run_checker()[1])

    def test_a_translation_with_a_section_english_lacks(self):
        self.edit("", "<!-- id: c-abi -->\n## C ABI", "<!-- id: native -->\n## Native")
        self.assertFails("the manual is readable")

    # --- arguments ----------------------------------------------------------

    def test_the_old_version_argument_is_a_usage_error(self):
        code, output = self.run_checker("1.15.0")
        self.assertEqual(code, 2, output)
        self.assertIn("release.json", output)

    def test_the_old_require_examples_is_a_usage_error(self):
        code, output = self.run_checker("--require-examples")
        self.assertEqual(code, 2, output)

    # --- parity -------------------------------------------------------------

    def test_an_up_to_date_translation_whose_code_differs_fails(self):
        self.edit(".ja", 'ntk_clipboard_cancel_detection(1)', 'ntk_clipboard_cancel_detection(2)')
        self.assertFails("parity")

    def test_a_stale_translation_whose_code_differs_warns(self):
        self.edit("", 'ntk_clipboard_cancel_detection(1)', 'ntk_clipboard_cancel_detection(2)')
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("WARN parity: stale translations show other code", output)

    def test_the_code_a_stale_translation_shows_is_still_checked(self):
        self.edit("", "Each block in C.", "Each block in C, as plain C.")
        self.edit(".ja", 'ntk_clipboard_cancel_detection(1)', 'ntk_clipboard_cancel_all(1)')
        self.assertFails("symbols")

    def test_a_language_without_the_page_is_skipped(self):
        manual_pages.path(self.tree, OS, FEATURE, ".ko").unlink()
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("SKIP parity: languages without the C ABI section", output)

    # --- compile ------------------------------------------------------------

    @unittest.skipUnless(CLANG, "Xcode's clang and macOS SDK are needed")
    def test_examples_compile_against_appendix_a(self):
        code, output = self.run_checker("--require-compile")
        self.assertEqual(code, 0, output)
        self.assertIn("OK   compile: the examples compile as plain C (2 examples)", output)

    @unittest.skipUnless(CLANG, "Xcode's clang and macOS SDK are needed")
    def test_an_example_that_does_not_compile(self):
        self.edit_all("ntk_share_result_free(NULL);", "ntk_share_result_free(NULL, 1);")
        self.assertFails("compile")

    def test_a_clang_that_does_not_exist(self):
        self.assertFails("compile", "--clang", str(self.tree / "no-clang"))


if __name__ == "__main__":
    unittest.main()
