"""Break each check of the C++ API contract checker and confirm it notices.

A check that cannot fail is not a check, and the ones here are easy to make
vacuous by accident: one of them silently compared the wrong operation's
documentation, because two classes both have a Close and the lookup took
whichever came first. It agreed with itself and reported OK.

Each case copies the files the checker reads into a temporary tree, makes one
small change there, and asserts that the named check fails. The real tree is
never touched.

Run: python3 -m unittest discover -s scripts/windows/tests -p test_check_cpp_api_contract.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
CHECKER = ROOT / "scripts" / "windows" / "check_cpp_api_contract.py"

# What the checker reads. Copying only these keeps a case fast; anything it
# cannot find it reports as a failure, which the clean case below would catch.
COPIED = [
    "windows/WindowsLibrary/include",
    "windows/WindowsLibraryCApi/include",
    "windows/WindowsLibrary/src/Clipboard/ClipboardCodes.h",
    "windows/WindowsLibrary/src/Notification/NotificationCodes.h",
]

CLIPBOARD_H = "windows/WindowsLibrary/include/NativeToolkit/Clipboard.h"
ERROR_H = "windows/WindowsLibrary/include/NativeToolkit/Error.h"


def run(root):
    finished = subprocess.run([sys.executable, str(CHECKER), "--root", str(root)],
                              capture_output=True, text=True)
    return finished.stdout


def failures(output):
    return [line.strip() for line in output.splitlines() if line.strip().startswith("FAIL")]


class ContractChecker(unittest.TestCase):

    def check_with(self, edits=(), removed=(), written=()):
        """Runs the checker over a copy of the tree, with those edits applied."""
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for fragment in COPIED:
                destination = root / fragment
                destination.parent.mkdir(parents=True, exist_ok=True)
                if (ROOT / fragment).is_dir():
                    shutil.copytree(ROOT / fragment, destination)
                else:
                    shutil.copy(ROOT / fragment, destination)
            for fragment in removed:
                (root / fragment).unlink()
            for fragment, text in written:
                (root / fragment).write_text(text, encoding="utf-8")
            for fragment, old, new in edits:
                path = root / fragment
                text = path.read_text(encoding="utf-8")
                self.assertIn(old, text, f"the test's own anchor is missing from {fragment}")
                path.write_text(text.replace(old, new, 1), encoding="utf-8")
            return run(root)

    def assert_catches(self, name, *edits, written=()):
        reported = failures(self.check_with(edits, written=written))
        self.assertTrue(any(name in line for line in reported),
                        f"breaking {name!r} was not reported; failures were {reported}")

    # --- the unbroken tree --------------------------------------------------

    def test_nothing_fails_when_nothing_is_wrong(self):
        output = self.check_with()
        self.assertEqual(failures(output), [], output)
        self.assertNotIn("SKIP", output, output)

    def test_a_file_it_cannot_read_fails(self):
        output = self.check_with(removed=(ERROR_H,))
        self.assertTrue(any("cannot check" in line for line in failures(output)), output)

    def test_a_design_number_in_a_header(self):
        self.assert_catches("design numbers", (CLIPBOARD_H, "Result<std::wstring> PasteText();",
                                               "Result<std::wstring> PasteText();  // CLP-141"))

    # --- the enumerations against their #define -----------------------------

    def test_an_enumerator_whose_value_moved(self):
        self.assert_catches("ClipboardError matches the C ABI",
                            (ERROR_H, "    Busy                  = 32,",
                             "    Busy                  = 33,"))

    def test_an_internal_code_whose_value_moved(self):
        self.assert_catches("ClipboardError matches its internal codes",
                            ("windows/WindowsLibrary/src/Clipboard/ClipboardCodes.h",
                             "#define CLIPBOARD_ERROR_BUSY                     32",
                             "#define CLIPBOARD_ERROR_BUSY                     33"))

    def test_an_internal_success_value_that_moved(self):
        self.assert_catches("NotificationError matches its internal codes",
                            ("windows/WindowsLibrary/src/Notification/NotificationCodes.h",
                             "#define NOTIFICATION_SUCCESS                   0",
                             "#define NOTIFICATION_SUCCESS                   9"))

    def test_an_enumerator_that_was_renamed(self):
        self.assert_catches("NotificationError matches the C ABI",
                            (ERROR_H, "    Disabled         = 21,",
                             "    DisabledRenamed  = 21,"))

    def test_an_error_enumeration_nobody_registered(self):
        self.assert_catches("every error enumeration is compared",
                            (ERROR_H, "enum class ClipboardError", "enum class CameraError\n{\n    None = 0,\n};\n\nenum class ClipboardError"))

    def test_one_with_an_attribute(self):
        self.assert_catches("every error enumeration is compared",
                            (ERROR_H, "enum class ClipboardError", "enum class [[nodiscard]] CameraError { None = 0 };\n\nenum class ClipboardError"))

    def test_one_in_a_comment_is_none(self):
        output = self.check_with([(ERROR_H, "#pragma once", "#pragma once\n/* As in:\n    enum class CameraError { None = 0 };\n*/")])
        self.assertEqual(failures(output), [])

    def test_one_that_is_indented(self):
        self.assert_catches("every error enumeration is compared",
                            (ERROR_H, "enum class ClipboardError", "    enum class CameraError { None = 0 };\n\nenum class ClipboardError"))

    # --- the documentation of the operations --------------------------------

    def test_a_retval_that_is_no_error_of_the_feature(self):
        self.assert_catches("every @retval names an error of its feature",
                            (CLIPBOARD_H, "@retval WrongThread ", "@retval NoSuchError "))

    def test_a_new_header_is_read_without_an_entry_anywhere(self):
        camera = ("windows/WindowsLibrary/include/NativeToolkit/Camera.h", "#pragma once\n\nvoid OpenCamera();\n")
        self.assert_catches("every operation is documented", written=(camera,))

    def test_an_attribute_hides_nothing(self):
        plain, marked = "    Result<void> Clear();", "    [[nodiscard]] Result<void> Clear();"
        self.assertEqual(failures(self.check_with([(CLIPBOARD_H, plain, marked)])), [])
        self.assert_catches("every operation is documented", (CLIPBOARD_H, "    /**\n     * @brief Empties the clipboard.\n", "    /*\n"),
                            (CLIPBOARD_H, plain, marked))

    def test_a_function_object_is_no_operation(self):
        plain = "    Result<void> Clear();"
        self.assertEqual(failures(self.check_with([(CLIPBOARD_H, plain, plain + "\n    std::function<void()> onActivated = nullptr;")])), [])

    def test_a_declaration_this_cannot_read(self):
        self.assert_catches("every declaration of a function can be read",
                            (CLIPBOARD_H, "    Result<void> Clear();", "    auto Clear() -> Result<void>;"))

    def test_an_operation_that_returns_result_void_and_does_not_say_how_it_fails(self):
        # Close is a member of two classes: the documentation of each is its own.
        self.assert_catches("every operation that returns a Result documents how it fails",
                            (CLIPBOARD_H, "    Result<void> Close();", "    /// Closes the session.\n    Result<void> Close();"))

    def test_an_operation_that_can_fail_but_says_nothing_about_it(self):
        self.assert_catches("every operation that returns a Result documents how it fails",
                            (CLIPBOARD_H, "     * @retval Busy           Another process kept the clipboard open.\n"
                                          "     * @retval Unknown        The clipboard refused.\n",
                             ""),
                            (CLIPBOARD_H, "     * @retval NotInitialized Closed, or moved from.\n"
                                          "     */\n    Result<void> Clear();",
                             "     */\n    Result<void> Clear();"))

    def test_an_operation_with_no_comment_at_all(self):
        self.assert_catches("every operation is documented",
                            (CLIPBOARD_H, "    /**\n     * @brief Empties the clipboard.\n", "    /*\n"))


if __name__ == "__main__":
    unittest.main()
