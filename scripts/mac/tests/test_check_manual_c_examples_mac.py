"""Break each check of the manual macOS C example checker and confirm it notices.

The manual has no macOS C ABI section yet, so each case writes a small manual
of its own into a temporary tree: one page in three languages whose macOS
chapter has a C ABI section. Its first block lists every function in a comment
(coverage reads the block as written); the second is real code. The macOS
headers do not exist until TB-1, so the examples are checked against Appendix
A of part 2, copied into the tree; the cases with headers write them from it.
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
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ('mac', 'ios', 'common')]
import c_abi_contract_common  # noqa: E402
import check_manual_c_examples_mac  # noqa: E402
import manual_c_examples_common  # noqa: E402

DESIGN = check_manual_c_examples_mac.DESIGN
INCLUDE = check_manual_c_examples_mac.INCLUDE
VERSION = "9.9.9"
PAGE = f"manual/{VERSION}/clipboard"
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


def page(functions, comment):
    every = " ".join(sorted(functions))
    return (f"# Clipboard\n\n## macOS\n\nSwift first.\n\n### C ABI\n\n{comment}\n\n"
            f"```c\n/* {every} */\n```\n\n```c\n{CODE}```\n\n---\n\n## Android\n\nNothing here.\n")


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
        for suffix, comment in (("", "Each block in C."), (".ja", "C のブロック。"), (".ko", "C 블록.")):
            path = self.tree / f"{PAGE}{suffix}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(page(self.functions, comment), encoding="utf-8")

    def write_headers(self, names=None):
        folder = self.tree / INCLUDE / "NativeToolkitC"
        folder.mkdir(parents=True)
        for name, code in self.appendix.items():
            if names is None or name in names:
                (folder / name).write_text(code, encoding="utf-8")

    def run_checker(self, *arguments, version=VERSION):
        result = subprocess.run([sys.executable, str(CHECKER), version, "--root", str(self.tree), *arguments],
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
        return result.returncode, result.stdout + result.stderr

    def edit(self, fragment, old, new):
        path = self.tree / fragment
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text, f"the anchor is gone from {fragment}")
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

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

    def test_a_manual_without_a_macos_c_abi_section_skips(self):
        # A real manual with macOS chapters and an iOS C ABI section, neither of them a macOS one: 1.14.0, the last
        # before the macOS C ABI (manual 1.15.0 has a macOS C ABI section, so the latest manual no longer fits).
        version = "1.14.0"
        shutil.copytree(ROOT / "manual" / version, self.tree / "manual" / version, ignore=shutil.ignore_patterns("images"))
        code, output = self.run_checker(version=version)
        self.assertEqual(code, 0, output)
        self.assertIn("SKIP the manual has C examples", output)
        self.assertIn("a macOS C ABI section", output)
        code, output = self.run_checker("--require-examples", version=version)
        self.assertEqual(code, 1, output)
        self.assertIn("FAIL the manual is readable", output)

    # --- headers ------------------------------------------------------------

    def test_some_headers_written_and_others_not(self):
        self.write_headers({"Common.h", "Clipboard.h"})
        self.assertFails("headers")

    def test_no_headers_and_no_design(self):
        (self.tree / DESIGN).unlink()
        self.assertFails("headers")

    def test_an_appendix_a_that_cannot_be_read(self):
        self.edit(DESIGN, "NTK_SHARE_ERROR_NONE = 0", "NTK_SHARE_ERROR_NONE = 0 + 0")
        self.assertFails("headers")

    # --- coverage, symbols and parity ---------------------------------------

    def test_a_function_no_example_shows(self):
        for suffix in ("", ".ja", ".ko"):
            self.edit(f"{PAGE}{suffix}.md", " ntk_share_content_async ", " ")
        self.assertFails("coverage")

    def test_a_name_appendix_a_does_not_declare(self):
        for suffix in ("", ".ja", ".ko"):
            self.edit(f"{PAGE}{suffix}.md", "ntk_clipboard_cancel_detection(1)", "ntk_clipboard_cancel_all(1)")
        self.assertFails("symbols")

    def test_a_constant_appendix_a_does_not_declare(self):
        for suffix in ("", ".ja", ".ko"):
            self.edit(f"{PAGE}{suffix}.md", "NTK_CLIPBOARD_ERROR_NONE", "NTK_CLIPBOARD_ERROR_NOTHING")
        self.assertFails("symbols")

    def test_a_translation_with_other_code(self):
        self.edit(f"{PAGE}.ja.md", "ntk_clipboard_cancel_detection(1)", "ntk_clipboard_cancel_detection(2)")
        self.assertFails("parity")

    def test_a_heading_that_nearly_reads_the_chapter(self):
        for suffix in ("", ".ja", ".ko"):
            self.edit(f"{PAGE}{suffix}.md", "## macOS\n", "## macOS (Swift)\n")
        self.assertFails("the manual is readable")

    # --- compile ------------------------------------------------------------

    @unittest.skipUnless(CLANG, "Xcode's clang and macOS SDK are needed")
    def test_examples_compile_against_appendix_a(self):
        code, output = self.run_checker("--require-compile")
        self.assertEqual(code, 0, output)
        self.assertIn("OK   compile: the examples compile as plain C (2 examples)", output)

    @unittest.skipUnless(CLANG, "Xcode's clang and macOS SDK are needed")
    def test_an_example_that_does_not_compile(self):
        for suffix in ("", ".ja", ".ko"):
            self.edit(f"{PAGE}{suffix}.md", "ntk_share_result_free(NULL);", "ntk_share_result_free(NULL, 1);")
        self.assertFails("compile")

    def test_a_clang_that_does_not_exist(self):
        self.assertFails("compile", "--clang", str(self.tree / "no-clang"))


if __name__ == "__main__":
    unittest.main()
