"""Break each check of the Android C ABI contract checker and confirm it notices.

Each case copies the files the checker reads into a temporary tree, makes one
small change there, and asserts that the named check fails. The real tree is
never touched. A case whose own anchor text is missing fails too, so a case
cannot go quiet because the file it edits has moved on.

Run: python3 -m unittest discover -s scripts/android/tests -p test_check_c_abi_contract_android.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
CHECKER = ROOT / "scripts" / "android" / "check_c_abi_contract_android.py"
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ('android', 'common')]
import c_abi_contract_common  # noqa: E402
import check_c_abi_contract_android  # noqa: E402

KOTLIN = "android/android_library/src/main/java"
INCLUDE = "android/android_library_capi/src/main/cpp/include/NativeToolkitC"
WINDOWS_COMMON = "windows/WindowsLibraryCApi/include/NativeToolkitC/Common.h"
BRIDGES = check_c_abi_contract_android.BRIDGES
TESTS = check_c_abi_contract_android.TESTS
NUMBERS = "scripts/common/c_abi_error_numbers.json"
COMMON = f"{INCLUDE}/Common.h"
CLIPBOARD = f"{INCLUDE}/Clipboard.h"
SHARE = f"{INCLUDE}/Share.h"
KOTLIN_PACKAGE = f"{KOTLIN}/com/jonghyunkim/nativetoolkit"
SHARE_ERROR = f"{KOTLIN_PACKAGE}/share/domain/error/ShareDomainError.kt"


# A header of a feature nobody has yet.
CAMERA = """#ifndef NATIVETOOLKITC_CAMERA_H
#define NATIVETOOLKITC_CAMERA_H
typedef int32_t ntk_camera_error;
enum {
    NTK_CAMERA_ERROR_NONE = 0
};
ntk_camera_error NTK_CALL ntk_camera_open(void);
#endif
"""


# The version lines of the real Common.h of Android and Windows, which the tree copies as they are.
def version_line(fragment, name, value):
    return re.search(rf"#define {name} {value}", (ROOT / fragment).read_text(encoding="utf-8")).group(0)


WINDOWS_VERSION = version_line(WINDOWS_COMMON, "NTK_VERSION", "0x[0-9A-Fa-f]{6}")
VERSION = version_line(COMMON, "NTK_VERSION", "0x[0-9A-Fa-f]{6}")
MAJOR = version_line(COMMON, "NTK_VERSION_MAJOR", r"\d+")
PATCH = version_line(COMMON, "NTK_VERSION_PATCH", r"\d+")


def failures(output):
    return [line.strip() for line in output.splitlines() if line.strip().startswith("FAIL")]


class AndroidCAbiContractChecker(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Red before anything is broken would make every assert_catches of that
        # check pass whatever it breaks.
        output, code = cls().run_checker()
        if failures(output) or code != 0:
            raise AssertionError(f"the unbroken tree fails: {output}")

    def run_checker(self, edits=(), removed=(), arguments=(), before=None):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for fragment in (WINDOWS_COMMON, NUMBERS):
                destination = root / fragment
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / fragment, destination)
            for fragment in (KOTLIN, BRIDGES, INCLUDE, TESTS):
                shutil.copytree(ROOT / fragment, root / fragment)
            for fragment in removed:
                (root / fragment).unlink()
            for fragment, old, new in edits:
                path = root / fragment
                text = path.read_text(encoding="utf-8")
                self.assertIn(old, text, f"the test's own anchor is missing from {fragment}")
                path.write_text(text.replace(old, new, 1), encoding="utf-8")
            extra = list(arguments)
            if before:
                extra += before(root)
            finished = subprocess.run([sys.executable, str(CHECKER), "--root", str(root), *extra],
                                      capture_output=True, text=True, encoding="utf-8")
            return finished.stdout, finished.returncode

    def assert_catches(self, name, *edits, removed=(), arguments=(), before=None):
        output, code = self.run_checker(edits, removed, arguments, before)
        reported = failures(output)
        self.assertTrue(any(name in line for line in reported),
                        f"breaking {name!r} was not reported; failures were {reported}")
        self.assertEqual(code, 1, "a failure must make the exit status 1")

    def assert_passes(self, *edits, arguments=(), before=None):
        output, code = self.run_checker(edits, (), arguments, before)
        self.assertEqual(failures(output), [], output)
        self.assertEqual(code, 0, output)
        return output

    # --- the unbroken tree --------------------------------------------------

    def test_nothing_fails_when_nothing_is_wrong(self):
        output = self.assert_passes()
        self.assertIn("SKIP symbols", output)

    def test_a_missing_common_h_fails(self):
        self.assert_catches("headers", removed=(COMMON,))

    def test_no_headers_fail(self):
        def remove(root):
            shutil.rmtree(root / INCLUDE)
            return []
        for name in ("headers", "declarations", "tests", "errors", "numbers", "common"):
            self.assert_catches(name, before=remove)

    def test_a_new_header_is_read_without_an_entry_anywhere(self):
        def write(root):
            (root / INCLUDE / "Camera.h").write_text(CAMERA, encoding="utf-8")
            return []
        for name, detail in (("tests", "ntk_camera_open"), ("numbers", "NTK_CAMERA_ERROR_NONE belongs to no feature")):
            reported = [line for line in failures(self.run_checker(before=write)[0]) if name in line and detail in line]
            self.assertTrue(reported, name)

    def test_a_missing_windows_common_h_fails(self):
        self.assert_catches("common", removed=(WINDOWS_COMMON,))

    def test_missing_kotlin_sources_fail(self):
        def remove(root):
            shutil.rmtree(root / KOTLIN)
            return []
        self.assert_catches("the Kotlin sources", before=remove)

    def test_an_unknown_argument_is_a_usage_error(self):
        output, code = self.run_checker(arguments=("--libary", "x"))
        self.assertEqual(code, 2, output)

    def test_an_option_without_its_value_is_a_usage_error(self):
        output, code = self.run_checker(arguments=("--library",))
        self.assertEqual(code, 2, output)

    def test_an_option_given_twice_is_a_usage_error(self):
        output, code = self.run_checker(arguments=("--library", "a", "--library", "b"))
        self.assertEqual(code, 2, output)

    # --- tests --------------------------------------------------------------

    def test_a_function_no_test_uses(self):
        self.assert_catches("tests", (CLIPBOARD, "ntk_clipboard_error NTK_CALL ntk_clipboard_clear(void);",
                                      "ntk_clipboard_error NTK_CALL ntk_clipboard_clear(void);\n"
                                      "ntk_clipboard_error NTK_CALL ntk_clipboard_untested(void);"))

    def test_a_function_only_a_comment_or_a_string_of_a_test_names(self):
        declared = (CLIPBOARD, "ntk_clipboard_error NTK_CALL ntk_clipboard_clear(void);",
                    "ntk_clipboard_error NTK_CALL ntk_clipboard_clear(void);\nntk_clipboard_error NTK_CALL ntk_clipboard_untested(void);")

        def write(text):
            def prepare(root):
                (root / TESTS / "Extra.cpp").write_text(text, encoding="utf-8")
                return []
            return prepare
        self.assert_catches("tests", declared, before=write('// ntk_clipboard_untested();\nconst char* s = "ntk_clipboard_untested()";\n'))
        self.assert_catches("tests", declared, before=write('const char* s = R"x(\n " ntk_clipboard_untested() )" )x";\n'))
        self.assert_catches("tests", declared, before=write('const auto s = LR"(\n " ntk_clipboard_untested(); )";\n'))
        self.assert_passes(declared, before=write('val a = """C:\\"""\nntk_clipboard_untested()\nval b = """x"""\n'))
        self.assert_passes(declared, before=write("void f() { ntk_clipboard_untested(); }\n"))
        self.assert_passes(declared, before=write("char q = '\"'; void f() { ntk_clipboard_untested(); }  // it's \"\n"))

    def test_no_tests_fail(self):
        def remove(root):
            shutil.rmtree(root / TESTS)
            return []
        self.assert_catches("tests", before=remove)

    # --- declarations -------------------------------------------------------

    def test_a_declaration_inside_an_if(self):
        self.assert_catches("declarations", (CLIPBOARD, "ntk_clipboard_error NTK_CALL ntk_clipboard_clear(void);",
                                           "#if defined(NTK_EXPERIMENTAL)\nntk_clipboard_error NTK_CALL ntk_clipboard_clear(void);\n#endif"))

    def test_an_initializer_outside_the_grammar(self):
        # 3 in C. Reading the 1u << 1 of it would say 2, which the table agrees with.
        self.assert_catches("declarations", (f"{INCLUDE}/Dialog.h", "NTK_DIALOG_ERROR_NOT_INITIALIZED = 2", "NTK_DIALOG_ERROR_NOT_INITIALIZED = 1u << 1 | 1"))

    def test_a_declaration_of_no_kind(self):
        self.assert_catches("declarations", (SHARE, "#ifdef __cplusplus\n}", "ntk_share_error ntk_share_undesigned(void);\n#ifdef __cplusplus\n}"))

    def test_another_packing(self):
        self.assert_catches("declarations", (CLIPBOARD, "#pragma pack(push, 8)", "#pragma pack(push, 4)"))

    def test_a_struct_outside_the_packing(self):
        self.assert_catches("declarations", (CLIPBOARD, "#pragma pack(push, 8)\n", ""), (CLIPBOARD, "#pragma pack(pop)\n", ""))

    # --- errors -------------------------------------------------------------

    def test_a_bridge_that_writes_another_number(self):
        self.assert_catches("the bridges write the numbers", (f"{BRIDGES}/ShareBridge.kt", "NO_SHARE_TARGET = 8", "NO_SHARE_TARGET = 18"))

    def test_a_bridge_number_this_cannot_read(self):
        self.assert_catches("which is no plain number", (f"{BRIDGES}/ShareBridge.kt", "NO_SHARE_TARGET = 8", "NO_SHARE_TARGET = 8 + 1"))
        self.assert_catches("the bridges write the numbers", (f"{BRIDGES}/Errors.kt", "OUT_OF_MEMORY = 5", "OUT_OF_MEMORY = 5 + 1"))

    def test_a_header_number_that_moved(self):
        self.assert_catches("the bridges write the numbers", (SHARE, "NTK_SHARE_ERROR_NO_SHARE_TARGET = 8,", "NTK_SHARE_ERROR_NO_SHARE_TARGET = 18,"))

    def test_an_error_no_bridge_writes(self):
        self.assert_catches("the bridges write the numbers", (SHARE, "NTK_SHARE_ERROR_NO_SHARE_TARGET = 8,",
                                                              "NTK_SHARE_ERROR_NO_SHARE_TARGET = 8,\n    NTK_SHARE_ERROR_NEW = 99,"))

    def test_a_shared_number_that_moved(self):
        self.assert_catches("the bridges write the numbers", (f"{BRIDGES}/Errors.kt", "OUT_OF_MEMORY = 5", "OUT_OF_MEMORY = 6"))

    def test_a_feature_without_its_bridge(self):
        self.assert_catches("the bridges write the numbers", removed=(f"{BRIDGES}/DialogBridge.kt",))

    def test_a_kotlin_error_the_bridge_does_not_map(self):
        self.assert_catches("ShareBridge maps every", (SHARE_ERROR, "    public data object EmptyIdList : ShareDomainError()\n",
                                                       "    public data object EmptyIdList : ShareDomainError()\n    public data object NewOne : ShareDomainError()\n"))

    def test_a_kotlin_error_only_a_comment_maps(self):
        self.assert_catches("ShareBridge maps every", (f"{BRIDGES}/ShareBridge.kt", "is ShareDomainError.EmptyIdList", "// is ShareDomainError.EmptyIdList"))

    # --- the table of numbers the OSes share -------------------------------

    def test_a_header_number_the_table_disagrees_with(self):
        self.assert_catches("numbers", (NUMBERS, '"NO_SHARE_TARGET": 8', '"NO_SHARE_TARGET": 18'))

    def test_a_header_value_the_table_lacks(self):
        self.assert_catches("numbers", (NUMBERS, '    "INVALID_CHOOSER_ACTION": 16,\n', ""))

    def test_a_new_android_value_taking_a_number_ios_uses(self):
        self.assert_catches("numbers", (SHARE, "NTK_SHARE_ERROR_INVALID_CHOOSER_ACTION = 16",
                                        "NTK_SHARE_ERROR_INVALID_CHOOSER_ACTION = 16,\n    NTK_SHARE_ERROR_NEW = 17"))

    def test_a_shared_error_a_feature_lacks(self):
        self.assert_catches("numbers", (SHARE, "NTK_SHARE_ERROR_NOT_SUPPORTED = 3", "NTK_SHARE_ERROR_NOT_OFFERED = 3"))

    def test_a_table_that_moved_a_shared_number(self):
        self.assert_catches("numbers", (NUMBERS, '"NOT_SUPPORTED": 3', '"NOT_SUPPORTED": 33'))

    def test_a_feature_of_the_table_without_a_header_is_not_on_this_os(self):
        shared = ", ".join(f'"{name}": {number}' for number, name in enumerate(c_abi_contract_common.SHARED_ERRORS))
        self.assert_passes((NUMBERS, '  "share": {', f'  "camera": {{{shared}}},\n  "share": {{'))

    def test_a_missing_table_fails(self):
        self.assert_catches("numbers", removed=(NUMBERS,))

    def test_a_table_that_gives_a_number_two_names(self):
        self.assert_catches("numbers", (NUMBERS, '"NO_SHARE_TARGET": 8', '"NO_SHARE_TARGET": 8,\n    "OTHER_TARGET": 8'))

    def test_a_name_only_ios_has_is_a_gap_here(self):
        output = self.assert_passes()
        self.assertIn("OK   numbers", output)
        self.assertIn('"WRONG_THREAD"', (ROOT / NUMBERS).read_text(encoding="utf-8"))

    def test_android_h_is_not_in_the_table(self):
        self.assertNotIn("android", (ROOT / NUMBERS).read_text(encoding="utf-8"))
        self.assert_passes()

    # --- names and ASCII ----------------------------------------------------

    def test_a_function_named_against_the_rules(self):
        self.assert_catches("names", (CLIPBOARD, "ntk_clipboard_has_clip(", "ntk_clipboard_hasClip("))

    def test_a_constant_in_the_wrong_header(self):
        self.assert_catches("names", (SHARE, "NTK_SHARE_ERROR_NONE = 0,", "NTK_SHARE_ERROR_NONE = 0,\n    NTK_CLIPBOARD_STRAY = 99,"))

    def test_a_header_that_is_not_ascii(self):
        self.assert_catches("ascii", (CLIPBOARD, "#define NATIVETOOLKITC_CLIPBOARD_H", "#define NATIVETOOLKITC_CLIPBOARD_H /* — */"))

    def test_a_design_number_in_a_header(self):
        # A one-letter prefix is a number too (sdk-maintenance stage 7, Q2).
        self.assert_catches("design numbers", (CLIPBOARD, "#define NATIVETOOLKITC_CLIPBOARD_H", "#define NATIVETOOLKITC_CLIPBOARD_H /* N-7 */"))

    def test_utf_8_is_not_a_design_number(self):
        self.assert_passes((CLIPBOARD, "#define NATIVETOOLKITC_CLIPBOARD_H", "#define NATIVETOOLKITC_CLIPBOARD_H /* UTF-8 */"))

    # --- Common.h across the OSes ---------------------------------------

    def test_an_android_declaration_that_differs(self):
        self.assert_catches("common", (COMMON, "size_t         NTK_CALL ntk_bytes_size(const ntk_bytes* b);",
                                       "uint32_t       NTK_CALL ntk_bytes_size(const ntk_bytes* b);"))

    def test_an_incomplete_type_only_windows_has(self):
        self.assert_catches("common", (WINDOWS_COMMON, "typedef struct ntk_bytes ntk_bytes;", "typedef struct ntk_bytes ntk_bytes;\ntypedef struct ntk_extra ntk_extra;"))

    def test_a_windows_version_that_is_not_its_parts(self):
        self.assert_catches("common", (WINDOWS_COMMON, WINDOWS_VERSION, "#define NTK_VERSION 0x7F7F7F"))

    def test_a_version_part_defined_in_two_branches(self):
        self.assert_catches("common", (COMMON, PATCH + "\n",
                                       f"#if BAD_ABI\n{PATCH}\n#else\n#define NTK_VERSION_PATCH 99\n#endif\n"))

    def test_a_calling_convention_redefined_after_the_block(self):
        self.assert_catches("common", (COMMON, MAJOR + "\n", f"#undef NTK_CALL\n#define NTK_CALL __attribute__((stdcall))\n{MAJOR}\n"))

    def test_a_shared_declaration_that_differs(self):
        self.assert_catches("common", (WINDOWS_COMMON, "size_t      NTK_CALL ntk_string_size(const ntk_string* s);",
                                       "uint32_t    NTK_CALL ntk_string_size(const ntk_string* s);"))

    def test_an_incomplete_type_only_one_side_has(self):
        self.assert_catches("common", (COMMON, "typedef struct ntk_bytes ntk_bytes;", "typedef struct ntk_bytes ntk_bytes;\ntypedef struct ntk_extra ntk_extra;"))

    def test_a_version_part_that_is_missing(self):
        self.assert_catches("common", (COMMON, PATCH + "\n", ""))

    def test_a_version_that_is_not_its_parts(self):
        self.assert_catches("common", (COMMON, VERSION, "#define NTK_VERSION 0x7F7F7F"))

    def test_a_calling_convention_that_is_not_empty(self):
        self.assert_catches("common", (COMMON, "#else\n#define NTK_CALL\n", "#else\n#define NTK_CALL __attribute__((cdecl))\n"))

    def test_a_system_code_on_android(self):
        self.assert_catches("common", (COMMON, VERSION, VERSION + "\n#define NTK_SYSTEM_CODE_E_OUTOFMEMORY 0x8007000E"))

    def test_a_windows_constant_that_is_not_allowed(self):
        self.assert_catches("common", (WINDOWS_COMMON, WINDOWS_VERSION, WINDOWS_VERSION + "\n#define NTK_STRAY 1"))

    # --- symbols ------------------------------------------------------------

    @staticmethod
    def fake_nm(extra=(), dropped=()):
        """A stand-in for llvm-nm that prints the functions of the headers as defined dynamic symbols."""
        def prepare(root):
            code = "\n".join(path.read_text(encoding="utf-8") for path in sorted((root / INCLUDE).glob("*.h")))
            names = sorted(set(c_abi_contract_common.declarations(code)["function"]) - set(dropped))
            names += ["JNI_OnLoad", *extra]
            listing = root / "symbols.txt"
            listing.write_text("".join(f"0000000000001000 T {n}\n" for n in names), encoding="utf-8")
            library = root / "libntk.so"
            library.write_bytes(b"\x7fELF")
            nm = root / "fake_nm.py"
            nm.write_text(textwrap.dedent(f"""\
                #!{sys.executable}
                import sys
                sys.stdout.write(open({str(listing)!r}).read())
                """), encoding="utf-8")
            nm.chmod(nm.stat().st_mode | stat.S_IXUSR)
            return ["--library", str(library), "--nm", str(nm)]
        return prepare

    def test_symbols_that_match_the_headers(self):
        output = self.assert_passes(before=self.fake_nm())
        self.assertIn("OK   symbols", output)

    def test_an_exported_symbol_the_headers_lack(self):
        self.assert_catches("symbols", before=self.fake_nm(extra=("ntk_internal_helper",)))

    def test_a_function_the_library_does_not_export(self):
        self.assert_catches("symbols", before=self.fake_nm(dropped=("ntk_share_file",)))

    def test_versioned_symbols_and_headings_are_read_as_names(self):
        def prepare(root):
            arguments = self.fake_nm()(root)
            listing = root / "symbols.txt"
            lines = listing.read_text(encoding="utf-8").splitlines()
            listing.write_text("libntk.so:\n" + "".join(line + "@@LIBNTK_2\n" for line in lines), encoding="utf-8")
            return arguments
        output = self.assert_passes(before=prepare)
        self.assertIn("OK   symbols", output)

    def test_an_nm_that_does_not_exist(self):
        def prepare(root):
            arguments = self.fake_nm()(root)
            arguments[-1] = str(root / "no-nm")
            return arguments
        self.assert_catches("symbols", before=prepare)

    def test_a_library_that_is_missing(self):
        self.assert_catches("symbols", arguments=("--library", os.devnull + ".missing"))


class HeaderShape(unittest.TestCase):
    """directive_problems against one header, broken one way at a time."""

    @classmethod
    def setUpClass(cls):
        cls.clipboard = (ROOT / CLIPBOARD).read_text(encoding="utf-8")
        cls.common = (ROOT / COMMON).read_text(encoding="utf-8")

    def problems(self, old, new, text=None, label="Clipboard.h"):
        text = text or self.clipboard
        self.assertIn(old, text)
        return c_abi_contract_common.directive_problems(label, text.replace(old, new, 1))

    def test_the_headers_have_the_shape(self):
        self.assertEqual(c_abi_contract_common.directive_problems("Clipboard.h", self.clipboard), [])
        self.assertEqual(c_abi_contract_common.directive_problems("Common.h", self.common), [])

    def test_extra_whitespace_in_a_pragma_is_read_not_raised(self):
        self.assertEqual(self.problems("#pragma pack(push, 8)", "#  pragma  pack( push,8 )"), [])

    def test_a_guard_that_is_never_closed(self):
        text = self.clipboard.rstrip()
        self.assertTrue(text.endswith("#endif"))
        self.assertNotEqual(c_abi_contract_common.directive_problems("Clipboard.h", text[:-len("#endif")]), [])

    def test_no_extern_c(self):
        text = re.sub(r"#ifdef __cplusplus\n.*?#endif\n", "", self.clipboard, flags=re.S)
        self.assertNotEqual(c_abi_contract_common.directive_problems("Clipboard.h", text), [])

    def test_a_declaration_after_extern_c_closes(self):
        text = self.clipboard.rstrip()
        cut = text.rindex("#endif")
        text = text[:cut] + "int NTK_CALL ntk_clipboard_late(void);\n" + text[cut:]
        self.assertTrue(any("outside extern" in p for p in c_abi_contract_common.directive_problems("Clipboard.h", text)))

    def test_a_pop_inside_a_struct(self):
        problems = self.problems("#pragma pack(pop)\n", "")
        self.assertNotEqual(problems, [])
        text = self.clipboard.replace("#pragma pack(pop)\n", "", 1)
        first_field = re.search(r"typedef struct \w+ \{\n", text).end()
        text = text[:first_field] + "#pragma pack(pop)\n" + text[first_field:]
        self.assertTrue(any("inside a struct" in p for p in c_abi_contract_common.directive_problems("Clipboard.h", text)))


class KotlinReading(unittest.TestCase):

    def test_enum_entries_over_several_lines(self):
        source = "enum class E(val value: Int) {\n    A(\n        1\n    ),\n    B(2);\n\n    fun f() {}\n}\n"
        problems = []
        order = check_c_abi_contract_android.kotlin_order({"E.kt": source}, "E", problems)
        self.assertEqual((order, problems), (["A", "B"], []))

    def test_enum_entries_without_a_semicolon(self):
        problems = []
        order = check_c_abi_contract_android.kotlin_order({"E.kt": "enum class E {\n    A,\n    B\n}\n"}, "E", problems)
        self.assertEqual(order, ["A", "B"])


if __name__ == "__main__":
    unittest.main()
