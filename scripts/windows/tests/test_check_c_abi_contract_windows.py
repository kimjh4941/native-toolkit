"""Break each check of the Windows C ABI contract checker and confirm it notices.

Each case copies the files the checker reads into a temporary tree, makes one
small change there, and asserts that the named check fails. The real tree is
never touched. A case whose own anchor text is missing fails too, so a case
cannot go quiet because the file it edits has moved on.

Run: python3 -m unittest discover -s scripts/windows/tests -p test_check_c_abi_contract_windows.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
CHECKER = ROOT / "scripts" / "windows" / "check_c_abi_contract_windows.py"

DEF = "windows/WindowsLibraryCApi/WindowsLibraryCApi.def"
C_DIALOG = "windows/WindowsLibraryCApi/include/NativeToolkitC/Dialog.h"
C_NOTIFICATION = "windows/WindowsLibraryCApi/include/NativeToolkitC/Notification.h"
C_CLIPBOARD = "windows/WindowsLibraryCApi/include/NativeToolkitC/Clipboard.h"
CPP_ERROR = "windows/WindowsLibrary/include/NativeToolkit/Error.h"
CPP_NOTIFICATION = "windows/WindowsLibrary/include/NativeToolkit/Notification.h"

TESTS = "windows/WindowsLibraryCApiTest"
NUMBERS = "scripts/common/c_abi_error_numbers.json"
COPIED = [DEF, NUMBERS, "windows/WindowsLibraryCApi/include", "windows/WindowsLibrary/include", TESTS]


def failures(output):
    return [line.strip() for line in output.splitlines() if line.strip().startswith("FAIL")]


class CAbiContractChecker(unittest.TestCase):

    def check_with(self, edits=(), removed=(), written=()):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for fragment in COPIED:
                if fragment in removed:
                    continue
                destination = root / fragment
                destination.parent.mkdir(parents=True, exist_ok=True)
                if (ROOT / fragment).is_dir():
                    shutil.copytree(ROOT / fragment, destination)
                else:
                    shutil.copy(ROOT / fragment, destination)
            for fragment, old, new in edits:
                path = root / fragment
                text = path.read_text(encoding="utf-8")
                self.assertIn(old, text, f"the test's own anchor is missing from {fragment}")
                path.write_text(text.replace(old, new, 1), encoding="utf-8")
            for fragment, text in written:
                (root / fragment).write_text(text, encoding="utf-8")
            finished = subprocess.run([sys.executable, str(CHECKER), "--root", str(root)],
                                      capture_output=True, text=True, encoding="utf-8")
            return finished.stdout, finished.returncode

    def assert_catches(self, name, *edits, removed=(), written=()):
        output, code = self.check_with(edits, removed, written)
        reported = failures(output)
        self.assertTrue(any(name in line for line in reported),
                        f"breaking {name!r} was not reported; failures were {reported}")
        self.assertEqual(code, 1, "a failure must make the exit status 1")
        return output

    # --- the unbroken tree --------------------------------------------------

    def test_nothing_fails_when_nothing_is_wrong(self):
        output, code = self.check_with()
        self.assertEqual(failures(output), [], output)
        self.assertEqual(code, 0, output)

    def test_a_missing_file_fails_rather_than_skips(self):
        self.assert_catches("functions", removed=(DEF,))

    # --- functions ----------------------------------------------------------

    def test_an_export_the_headers_do_not_declare(self):
        self.assert_catches("functions", (DEF, "\tntk_clipboard_clear\n", "\tntk_clipboard_clear\n\tntk_clipboard_undesigned\n"))

    def test_a_function_missing_from_the_def(self):
        self.assert_catches("functions", (DEF, "\tntk_notification_set_badge\n", ""))

    def test_a_function_the_def_names_twice(self):
        self.assert_catches("functions", (DEF, "\tntk_clipboard_clear\n", "\tntk_clipboard_clear\n\tntk_clipboard_clear\n"))

    # --- headers and tests --------------------------------------------------

    def test_a_folder_without_headers(self):
        self.assert_catches("headers", removed=("windows/WindowsLibraryCApi/include",))

    def test_a_new_header_is_read_without_an_entry_anywhere(self):
        header = "#pragma once\n#include \"Common.h\"\nNTK_API void NTK_CALL ntk_camera_open(void);\n"
        camera = ("windows/WindowsLibraryCApi/include/NativeToolkitC/Camera.h", header)
        self.assert_catches("functions", written=(camera,))
        self.assert_catches("tests", written=(camera,))

    def test_a_function_no_test_uses(self):
        self.assert_catches("tests", (C_CLIPBOARD, "ntk_clipboard_clear(", "ntk_clipboard_clear_all("))

    def test_a_folder_without_tests(self):
        self.assert_catches("tests", removed=(TESTS,))

    # --- declarations -------------------------------------------------------

    def test_an_initializer_outside_the_grammar(self):
        self.assert_catches("declarations", (C_CLIPBOARD, "NTK_CLIPBOARD_ERROR_BUSY = 32,", "NTK_CLIPBOARD_ERROR_BUSY = 1u << 1 | 1,"))

    def test_a_declaration_of_no_kind(self):
        self.assert_catches("declarations", (C_CLIPBOARD, "NTK_CLIPBOARD_ERROR_BUSY = 32,", "NTK_CLIPBOARD_ERROR_BUSY = 32,\n    OTHER_THING = 4,"))

    def test_a_declaration_inside_an_if(self):
        self.assert_catches("declarations", (C_NOTIFICATION, "ntk_notification_manager* manager, int32_t value);",
                                           "ntk_notification_manager* manager, int32_t value);\n#if defined(NTK_EXPERIMENTAL)\n#endif"))

    # --- values -------------------------------------------------------------

    def test_a_c_value_the_cpp_enum_disagrees_with(self):
        self.assert_catches("every C enumeration matches",
                            (CPP_ERROR, "    Busy                  = 32,", "    Busy                  = 30,"))

    def test_a_cpp_enumerator_the_c_abi_lacks(self):
        self.assert_catches("every C enumeration matches",
                            (CPP_NOTIFICATION, "    Circle,  ///< \"circle\"", "    Circle,  ///< \"circle\"\n    Square,"))

    def test_an_enumeration_nobody_registered(self):
        self.assert_catches("every C enumeration matches",
                            (C_CLIPBOARD, "NTK_CLIPBOARD_ERROR_NONE = 0,", "NTK_CLIPBOARD_MODE_PLAIN = 0,\n    NTK_CLIPBOARD_ERROR_NONE = 0,"))

    def test_copy_flags_that_are_not_the_two_bits(self):
        self.assert_catches("copy flags", (C_CLIPBOARD, "NTK_CLIPBOARD_WRITE_SENSITIVE = 3", "NTK_CLIPBOARD_WRITE_SENSITIVE = 4"))

    def test_a_deprecated_cpp_value_is_read(self):
        self.assert_catches("every C enumeration matches", (CPP_ERROR, "remove the comparison.\")]] = 11,", "remove the comparison.\")]] = 13,"))

    # --- the table of numbers -------------------------------------------------

    def test_a_number_the_table_does_not_give(self):
        """The C and the C++ value move together, so only the table can tell."""
        output = self.assert_catches("numbers", (C_CLIPBOARD, "NTK_CLIPBOARD_ERROR_WRONG_APARTMENT = 44", "NTK_CLIPBOARD_ERROR_WRONG_APARTMENT = 45"),
                                     (CPP_ERROR, "    WrongApartment        = 44,", "    WrongApartment        = 45,"))
        self.assertEqual(len(failures(output)), 1, output)

    def test_a_windows_name_the_table_lacks(self):
        self.assert_catches("numbers", (NUMBERS, ',\n    "WRONG_APARTMENT": 44', ""))

    def test_a_shared_error_a_feature_lacks(self):
        self.assert_catches("numbers", (C_DIALOG, "    NTK_DIALOG_ERROR_NOT_INITIALIZED = 2,", ""))

    def test_a_missing_table_fails(self):
        self.assert_catches("numbers", removed=(NUMBERS,))

    # --- names and ASCII ----------------------------------------------------

    def test_a_function_named_against_the_rules(self):
        self.assert_catches("names", (C_DIALOG, "ntk_dialog_show_pick_folders(", "ntk_dialog_showPickFolders("))

    def test_a_constant_in_the_wrong_header(self):
        self.assert_catches("names", (C_DIALOG, "NTK_DIALOG_ERROR_SYSTEM_ERROR = 12", "NTK_DIALOG_ERROR_SYSTEM_ERROR = 12,\n    NTK_CLIPBOARD_STRAY = 6"))

    def test_a_header_that_is_not_ascii(self):
        self.assert_catches("ascii", (C_CLIPBOARD, "/** The one clipboard session of the process. */",
                                      "/** The one clipboard session of the process — only one. */"))

    def test_a_design_number_in_a_header(self):
        self.assert_catches("design numbers", (C_CLIPBOARD, "/** The one clipboard session of the process. */",
                                               "/** The one clipboard session of the process (OP-13). */"))


if __name__ == "__main__":
    unittest.main()
