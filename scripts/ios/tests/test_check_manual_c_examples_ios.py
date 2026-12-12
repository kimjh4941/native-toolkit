"""Break each check of the manual iOS C example checker and confirm it notices.

Each case writes a small source of its own into a temporary tree: one feature
page of guide/ios/ in three languages (manual_pages.py) whose C ABI section
(id c-abi) has two blocks. The first uses every function, one `(void)ntk_x;` a line
(coverage reads code, not comments); the second is real code. The tree gets
the headers of Appendix A of part 2. The real tree is never touched.

The compile cases need Xcode's clang and are skipped, saying so, without it.

Run: python3 -m unittest discover -s scripts/ios/tests -p test_check_manual_c_examples_ios.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
CHECKER = ROOT / "scripts" / "ios" / "check_manual_c_examples_ios.py"
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ('ios', 'common', 'common/tests')]
import c_abi_contract_common  # noqa: E402
import check_manual_c_examples_ios  # noqa: E402
import manual_c_examples_common  # noqa: E402
import manual_pages  # noqa: E402

DESIGN = "artifact/topics/ios-c-abi/designs/2026-11-03-ios-c-abi-c-abi-design-part2.md"
INCLUDE = "ios/IosLibraryCApi/include"
OS = "ios"
FEATURE = "clipboard"
CLANG = check_manual_c_examples_ios.find_clang(None) and check_manual_c_examples_ios.find_sdk()

CODE = """\
static void NTK_CALL on_change(void* user_data, ntk_clipboard_change* change)
{
    (void)user_data;
    ntk_clipboard_change_free(change);
}

ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_cancel_load(1);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_add_change_listener(on_change, NULL, NULL, &listener);
}
"""


def failures(output):
    return [line.strip() for line in output.splitlines() if line.strip().startswith("FAIL")]


class IosManualChecker(unittest.TestCase):

    def setUp(self):
        self.tree = pathlib.Path(tempfile.mkdtemp(prefix="manual-c-check-ios-"))
        self.addCleanup(shutil.rmtree, self.tree, True)
        design = (ROOT / DESIGN).read_text(encoding="utf-8")
        for name, code in c_abi_contract_common.appendix_headers(design).items():
            path = self.tree / INCLUDE / "NativeToolkitC" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(code, encoding="utf-8")
        self.functions = set(c_abi_contract_common.declarations(
            c_abi_contract_common.appendix_code(design))["function"])
        every = "".join(f"(void){name};\n" for name in sorted(self.functions))
        manual_pages.write(self.tree, OS, FEATURE, [every, CODE])

    def run_checker(self, *arguments, env=None):
        result = subprocess.run([sys.executable, str(CHECKER), "--root", str(self.tree), *arguments],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        return result.returncode, result.stdout + result.stderr

    def edit(self, suffix, old, new):
        """Edit the page of one language ("", ".ja" or ".ko")."""
        path = manual_pages.path(self.tree, OS, FEATURE, suffix)
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text, f"the anchor is gone from {path}")
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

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

    def test_passes(self):
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertEqual(failures(output), [], output)
        self.assertIn(f"coverage: every exported function appears in an example ({len(self.functions)})", output)

    def test_another_os_folder_is_not_read_as_ios(self):
        # A C ABI section of guide/windows/ must not stand in for guide/ios/.
        shutil.move(str(manual_pages.path(self.tree, OS, FEATURE).parents[2]), str(self.tree / "moved"))
        (self.tree / manual_pages.DOCS / "guide").mkdir(parents=True)
        shutil.move(str(self.tree / "moved" / "guide" / "ios"), str(self.tree / manual_pages.DOCS / "guide" / "windows"))
        self.assertFails("the manual is readable")

    # --- coverage and symbols -----------------------------------------------

    def test_a_function_no_example_shows(self):
        self.edit_all("(void)ntk_share_content_async;\n", "")
        self.assertFails("coverage")

    def test_a_name_the_headers_do_not_declare(self):
        self.edit_all("ntk_clipboard_cancel_load(1)", "ntk_clipboard_cancel_all(1)")
        self.assertFails("symbols")

    def test_a_constant_the_headers_do_not_declare(self):
        self.edit_all("NTK_CLIPBOARD_ERROR_NONE", "NTK_CLIPBOARD_ERROR_NOTHING")
        self.assertFails("symbols")

    def test_a_name_only_a_comment_of_the_headers_has(self):
        header = self.tree / INCLUDE / "NativeToolkitC" / "Share.h"
        header.write_text(header.read_text(encoding="utf-8") + "/* ntk_clipboard_cancel_all */\n// NTK_CLIPBOARD_ERROR_NOTHING\n", encoding="utf-8")
        self.edit_all("ntk_clipboard_cancel_load(1)", "ntk_clipboard_cancel_all(1)")
        self.assertFails("symbols")

    def test_a_header_this_script_does_not_list_adds_to_coverage(self):
        (self.tree / INCLUDE / "NativeToolkitC" / "Ios.h").write_text("int NTK_CALL ntk_ios_new(void);\n", encoding="utf-8")
        self.assertFails("coverage")

    def test_a_block_under_the_next_heading_is_not_of_the_section(self):
        self.edit_all("Nothing here.", "```c\nntk_not_declared();\n```")
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)

    def test_a_block_in_a_section_under_c_abi_is_of_it(self):
        self.edit_all("<!-- id: next", "<!-- id: more -->\n### More\n\n```c\nntk_not_declared();\n```\n\n<!-- id: next")
        self.assertFails("symbols")

    def test_missing_headers_fail_rather_than_skip(self):
        shutil.rmtree(self.tree / INCLUDE)
        self.assertFails("coverage")

    def test_one_missing_header_fails_rather_than_asking_for_less(self):
        (self.tree / INCLUDE / "NativeToolkitC" / "Share.h").unlink()
        self.assertFails("coverage")

    # --- a section that would read as absent -------------------------------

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

    def test_a_page_the_source_reader_cannot_read(self):
        self.edit("", "<!-- id: next -->\n", "")
        self.assertFails("the manual is readable")

    # --- arguments ----------------------------------------------------------

    def test_an_unknown_argument_is_a_usage_error(self):
        code, output = self.run_checker("--require-compiles")
        self.assertEqual(code, 2, output)

    def test_the_old_version_argument_is_a_usage_error(self):
        code, output = self.run_checker("1.15.0")
        self.assertEqual(code, 2, output)
        self.assertIn("release.json", output)

    def test_the_old_require_examples_is_a_usage_error(self):
        code, output = self.run_checker("--require-examples")
        self.assertEqual(code, 2, output)

    def test_an_option_without_its_value_is_a_usage_error(self):
        code, output = self.run_checker("--clang")
        self.assertEqual(code, 2, output)

    def test_an_option_given_twice_is_a_usage_error(self):
        code, output = self.run_checker("--clang", "a", "--clang", "b")
        self.assertEqual(code, 2, output)

    # --- parity -------------------------------------------------------------

    def test_an_up_to_date_translation_whose_code_differs_fails(self):
        self.edit(".ja", "ntk_clipboard_cancel_load(1)", "ntk_clipboard_cancel_load(2)")
        self.assertFails("parity")

    def test_a_stale_translation_whose_code_differs_warns(self):
        self.edit("", "ntk_clipboard_cancel_load(1)", "ntk_clipboard_cancel_load(2)")
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("WARN parity: stale translations show other code", output)

    def test_the_code_a_stale_translation_shows_is_still_checked(self):
        self.edit("", "Each block in C.", "Each block in C, as plain C.")
        self.edit(".ja", "ntk_clipboard_cancel_load(1)", "ntk_clipboard_cancel_all(1)")
        self.assertFails("symbols")

    def test_a_language_without_the_section_is_skipped(self):
        # (an id English does not have stops verify_manual.sh; here it is a language without the section)
        self.edit(".ko", "<!-- id: c-abi src:", "<!-- id: other src:")
        self.edit(".ko", "## C ABI", "## Other")
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("ko/guide/ios/clipboard.md (no section)", output)

    def test_a_language_without_the_page_is_skipped(self):
        manual_pages.path(self.tree, OS, FEATURE, ".ko").unlink()
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("SKIP parity: languages without the C ABI section", output)

    def test_a_translation_not_yet_with_the_section_is_skipped(self):
        path = manual_pages.path(self.tree, OS, FEATURE, ".ko")
        text = path.read_text(encoding="utf-8")
        path.write_text(text[: text.index("<!-- id: c-abi")] + text[text.index("<!-- id: next"):], encoding="utf-8")
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("no section", output)

    # --- compile ------------------------------------------------------------

    @unittest.skipUnless(CLANG, "Xcode's clang and iOS SDK were not found")
    def test_the_examples_compile(self):
        code, output = self.run_checker("--require-compile")
        self.assertEqual(code, 0, output)
        self.assertRegex(output, r"OK   compile: the examples compile as plain C \(2 examples\)")

    @unittest.skipUnless(CLANG, "Xcode's clang and iOS SDK were not found")
    def test_an_example_that_does_not_compile(self):
        self.edit_all("ntk_clipboard_cancel_load(1)", "ntk_clipboard_cancel_load(1, 2)")
        self.assertFails("compile", "--require-compile")

    @unittest.skipUnless(CLANG, "Xcode's clang and iOS SDK were not found")
    def test_a_warning_fails_the_compile(self):
        self.edit_all("if (error == NTK_CLIPBOARD_ERROR_NONE) {", "if (error = NTK_CLIPBOARD_ERROR_NONE) {")
        self.assertFails("compile", "--require-compile")

    @unittest.skipUnless(CLANG, "Xcode's clang and iOS SDK were not found")
    def test_a_cpp_keyword_is_a_name_in_c(self):
        # It compiles only because the compiler reads C, not C++.
        self.edit_all("ntk_clipboard_listener* listener = NULL;",
                      "int class = 0;\nntk_clipboard_listener* listener = NULL;")
        code, output = self.run_checker("--require-compile")
        self.assertEqual(code, 0, output)

    @unittest.skipUnless(CLANG, "Xcode's clang and iOS SDK were not found")
    def test_the_standard_is_c99_without_extensions(self):
        # typeof is a keyword in gnu modes and a name under -std=c99.
        self.edit_all("ntk_clipboard_listener* listener = NULL;",
                      "int typeof = 0;\nntk_clipboard_listener* listener = NULL;")
        code, output = self.run_checker("--require-compile")
        self.assertEqual(code, 0, output)

    @unittest.skipUnless(CLANG, "Xcode's clang and iOS SDK were not found")
    def test_the_target_is_ios_18(self):
        # A negative array size unless the compiler is aimed at iOS 18 exactly.
        self.edit_all("ntk_clipboard_listener* listener = NULL;",
                      "int aimed[__ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__ == 180000 ? 1 : -1];\n"
                      "ntk_clipboard_listener* listener = NULL;")
        code, output = self.run_checker("--require-compile")
        self.assertEqual(code, 0, output)

    @unittest.skipUnless(CLANG, "Xcode's clang and iOS SDK were not found")
    def test_an_example_in_utf_8_compiles(self):
        self.edit_all("ntk_clipboard_listener* listener = NULL;",
                      "const char* text = \"こんにちは\";\nntk_clipboard_listener* listener = NULL;")
        code, output = self.run_checker("--require-compile")
        self.assertEqual(code, 0, output)

    def test_a_clang_given_that_does_not_exist_fails(self):
        self.assertFails("compile", "--clang", str(self.tree / "no-clang"))

    def no_xcode(self):
        empty = self.tree / "no-bin"
        empty.mkdir()
        env = dict(os.environ)
        env["PATH"] = str(empty)
        return env

    def test_no_xcode_skips_without_require_compile(self):
        code, output = self.run_checker(env=self.no_xcode())
        self.assertEqual(code, 0, output)
        self.assertTrue(re.search(r"SKIP compile", output), output)

    def test_no_xcode_fails_with_require_compile(self):
        code, output = self.run_checker("--require-compile", env=self.no_xcode())
        self.assertEqual(code, 1, output)
        self.assertIn("FAIL compile", output)

    # --- writing the examples out -------------------------------------------

    def test_a_block_the_encoding_cannot_hold_is_reported_not_raised(self):
        found = {"page": manual_c_examples_common.Example("guide/ios/page.md", {"": ['int x = 0; /* — */']})}
        with tempfile.TemporaryDirectory() as work:
            written, problems = manual_c_examples_common.write_sources(found, work, "", encoding="ascii")
        self.assertEqual(written, [])
        self.assertEqual(len(problems), 1, problems)


if __name__ == "__main__":
    unittest.main()
