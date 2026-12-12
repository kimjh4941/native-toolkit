"""Break each check of the manual Android C example checker and confirm it notices.

Each case writes a small source of its own into a temporary tree: one feature
page of guide/android/ in three languages (manual_pages.py) whose C ABI section
(id c-abi) has two blocks. The first uses every function, one `(void)ntk_x;` a line
(coverage reads code, not comments); the second is real code. The tree gets the headers of Appendix A of part 2.
The real tree is never touched.

The compile cases need the NDK's clang and are skipped, saying so, without it.

Run: python3 -m unittest discover -s scripts/android/tests -p test_check_manual_c_examples_android.py  (all of them: ./scripts/common/test_scripts.sh)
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
CHECKER = ROOT / "scripts" / "android" / "check_manual_c_examples_android.py"
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ('android', 'common', 'common/tests')]
import c_abi_contract_common  # noqa: E402
import check_manual_c_examples_android  # noqa: E402
import manual_c_examples_common  # noqa: E402
import manual_pages  # noqa: E402

DESIGN = "artifact/topics/android-c-abi/designs/2026-10-05-android-c-abi-c-abi-design-part2.md"
INCLUDE = "android/android_library_capi/src/main/cpp/include"
OS = "android"
FEATURE = "clipboard"
CLANG = check_manual_c_examples_android.find_clang(None)

CODE = """\
static void NTK_CALL on_change(void* user_data)
{
    (void)user_data;
}

ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_copy_text("Hello", NULL);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_add_change_listener(on_change, NULL, NULL, &listener);
}
"""


def failures(output):
    return [line.strip() for line in output.splitlines() if line.strip().startswith("FAIL")]


class AndroidManualChecker(unittest.TestCase):

    def setUp(self):
        self.tree = pathlib.Path(tempfile.mkdtemp(prefix="manual-c-check-android-"))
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

    def test_passes(self):
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertEqual(failures(output), [], output)
        self.assertIn(f"coverage: every exported function appears in an example ({len(self.functions)})", output)

    # --- coverage and symbols -----------------------------------------------

    def test_a_function_no_example_shows(self):
        self.edit_all("(void)ntk_share_file;\n", "")
        self.assertFails("coverage")

    def test_a_function_only_a_comment_names(self):
        self.edit_all("(void)ntk_share_file;\n", "/* ntk_share_file */\n")
        self.assertFails("coverage")

    def test_a_name_the_headers_do_not_declare(self):
        self.edit_all("ntk_clipboard_copy_text(\"Hello\"", "ntk_clipboard_copy_plain(\"Hello\"")
        self.assertFails("symbols")

    def test_missing_headers_fail_rather_than_skip(self):
        shutil.rmtree(self.tree / INCLUDE)
        self.assertFails("coverage")

    def test_one_missing_header_fails_rather_than_asking_for_less(self):
        (self.tree / INCLUDE / "NativeToolkitC" / "Share.h").unlink()
        self.assertFails("coverage")

    # --- a section that would read as absent -------------------------------

    # --- arguments ----------------------------------------------------------

    def test_an_unknown_argument_is_a_usage_error(self):
        code, output = self.run_checker("--require-compiles")
        self.assertEqual(code, 2, output)

    def test_an_option_without_its_value_is_a_usage_error(self):
        code, output = self.run_checker("--clang")
        self.assertEqual(code, 2, output)

    def test_an_option_given_twice_is_a_usage_error(self):
        code, output = self.run_checker("--clang", "a", "--clang", "b")
        self.assertEqual(code, 2, output)

    # --- where the examples are --------------------------------------------

    def test_another_os_folder_is_not_read_as_android(self):
        # A C ABI section of another OS's folder must not stand in for guide/android/.
        docs = self.tree / manual_pages.DOCS
        for lang in ("", "ja/", "ko/"):
            shutil.move(str(docs / f"{lang}guide/android"), str(docs / f"{lang}guide/windows"))
        self.assertFails("the manual is readable")

    def test_a_block_under_the_next_heading_is_not_of_the_section(self):
        self.edit_all("Nothing here.", "```c\nntk_not_declared();\n```")
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)

    def test_a_block_in_a_section_under_c_abi_is_of_it(self):
        self.edit_all("<!-- id: next", "<!-- id: more -->\n### More\n\n```c\nntk_not_declared();\n```\n\n<!-- id: next")
        self.assertFails("symbols")

    def drop_c_abi_heading(self, suffix):
        """Take the c-abi heading out of one translation, keeping the sections under it."""
        target = manual_pages.path(self.tree, OS, FEATURE, suffix)
        text = re.sub(r"<!-- id: c-abi src: [0-9a-f]{8} -->\n## C ABI\n", "", target.read_text(encoding="utf-8"))
        target.write_text(text, encoding="utf-8")

    def test_a_child_section_kept_without_its_c_abi_heading_is_checked(self):
        self.edit_all("<!-- id: next", "<!-- id: more -->\n### More\n\n```c\n(void)ntk_share_file;\n```\n\n<!-- id: next")
        self.drop_c_abi_heading(".ja")
        self.edit(".ja", "(void)ntk_share_file;\n```\n\n<!-- id: next", "ntk_not_declared();\n```\n\n<!-- id: next")
        self.assertFails("symbols")

    def test_a_child_section_kept_without_its_c_abi_heading_passes_when_its_code_is_right(self):
        self.edit_all("<!-- id: next", "<!-- id: more -->\n### More\n\n```c\n(void)ntk_share_file;\n```\n\n<!-- id: next")
        self.drop_c_abi_heading(".ja")
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)

    def exempt_report(self, exempt):
        rep = c_abi_contract_common.Report()
        manual_c_examples_common.pages(self.tree, rep, OS, exempt)
        return "\n".join(rep.lines)

    def test_an_exempt_entry_for_a_page_that_has_the_section_stops(self):
        self.assertIn("which has a c-abi section", self.exempt_report({(OS, FEATURE): "none"}))

    def test_an_exempt_entry_for_a_page_that_is_not_there_stops(self):
        self.assertIn("which is not there", self.exempt_report({(OS, "gone"): "none"}))

    def test_an_exempt_entry_of_another_os_is_not_read_here(self):
        self.assertNotIn("FAIL", self.exempt_report({("ios", "gone"): "none"}))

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
        self.edit(".ja", 'ntk_clipboard_copy_text("Hello"', 'ntk_clipboard_copy_text("Hi"')
        self.assertFails("parity")

    def test_a_stale_translation_whose_code_differs_warns(self):
        self.edit("", 'ntk_clipboard_copy_text("Hello"', 'ntk_clipboard_copy_text("Hi"')
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("WARN parity: stale translations show other code", output)

    def test_the_code_a_stale_translation_shows_is_still_checked(self):
        self.edit("", "Each block in C.", "Each block in C, as plain C.")
        self.edit(".ja", 'ntk_clipboard_copy_text("Hello"', 'ntk_clipboard_copy_plain("Hello"')
        self.assertFails("symbols")

    def test_a_language_without_the_page_is_skipped(self):
        manual_pages.path(self.tree, OS, FEATURE, ".ko").unlink()
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("SKIP parity: languages without the C ABI section", output)

    # --- compile ------------------------------------------------------------

    @unittest.skipUnless(CLANG, "the NDK's clang was not found")
    def test_the_examples_compile(self):
        code, output = self.run_checker("--require-compile")
        self.assertEqual(code, 0, output)
        self.assertRegex(output, r"OK   compile: the examples compile as plain C \(2 examples\)")

    @unittest.skipUnless(CLANG, "the NDK's clang was not found")
    def test_an_example_that_does_not_compile(self):
        self.edit_all("ntk_clipboard_copy_text(\"Hello\", NULL)", "ntk_clipboard_copy_text(\"Hello\", NULL, 1)")
        self.assertFails("compile", "--require-compile")

    @unittest.skipUnless(CLANG, "the NDK's clang was not found")
    def test_an_example_in_utf_8_compiles(self):
        self.edit_all("ntk_clipboard_copy_text(\"Hello\"", "ntk_clipboard_copy_text(\"こんにちは\"")
        code, output = self.run_checker("--require-compile")
        self.assertEqual(code, 0, output)

    def test_a_clang_given_that_does_not_exist_fails(self):
        self.assertFails("compile", "--clang", str(self.tree / "no-clang"))

    def no_ndk(self):
        empty = self.tree / "no-sdk"
        empty.mkdir()
        env = {k: v for k, v in os.environ.items() if k not in ("ANDROID_NDK_HOME", "ANDROID_NDK_ROOT")}
        env["ANDROID_HOME"] = str(empty)
        return env

    def test_no_ndk_skips_without_require_compile(self):
        code, output = self.run_checker(env=self.no_ndk())
        self.assertEqual(code, 0, output)
        self.assertTrue(re.search(r"SKIP compile", output), output)

    def test_no_ndk_fails_with_require_compile(self):
        code, output = self.run_checker("--require-compile", env=self.no_ndk())
        self.assertEqual(code, 1, output)
        self.assertIn("FAIL compile", output)

    # --- writing the examples out -------------------------------------------

    def test_a_block_the_encoding_cannot_hold_is_reported_not_raised(self):
        found = {"page": manual_c_examples_common.Example("guide/android/page.md", {"": ['int x = 0; /* \u2014 */']})}
        with tempfile.TemporaryDirectory() as work:
            written, problems = manual_c_examples_common.write_sources(found, work, "", encoding="ascii")
        self.assertEqual(written, [])
        self.assertEqual(len(problems), 1, problems)


if __name__ == "__main__":
    unittest.main()
