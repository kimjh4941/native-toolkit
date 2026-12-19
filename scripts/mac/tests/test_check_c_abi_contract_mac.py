"""Break each check of the macOS C ABI contract checker and confirm it notices.

The macOS checker is the iOS one run with the table of macOS, so these cases
are about what macOS reads its own way: 8.2 by header with short names,
chapter 11 Swift case first, chapter 10 counting its kinds, 8.1 entries
written as calls, the numbers of three OSes, the rules of handle names and
the copy of IosLibraryCApi/Common. Each case copies the files the checker
reads into a temporary tree, makes one small change there, and asserts that
the named check fails; the real tree is never touched. A case whose own
anchor text is missing fails too, so that a case cannot go quiet because the
file it edits has moved on, and every case runs against trees checked to have
no failure before it breaks them.

Until TB-1 there are no macOS headers, so most cases run with --design-only.
The cases with headers write them from Appendix A and look at the checks that
read only the headers.

Run: python3 -m unittest discover -s scripts/mac/tests -p test_check_c_abi_contract_mac.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
CHECKER = ROOT / "scripts" / "mac" / "check_c_abi_contract_mac.py"
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ('mac', 'ios', 'common')]
import c_abi_contract_common  # noqa: E402
import check_c_abi_contract_ios  # noqa: E402
import check_c_abi_contract_mac  # noqa: E402

MAC = check_c_abi_contract_mac.MAC
DESIGN = MAC["DESIGN"]
SWIFT = MAC["SWIFT_INTERFACE"]
SOURCES = {enumeration: path for _, enumeration, path in MAC["ERRORS"].values()}
NUMBERS = "scripts/common/c_abi_error_numbers.json"
WINDOWS_INCLUDE = "windows/WindowsLibraryCApi/include/NativeToolkitC"
WINDOWS_COMMON = f"{WINDOWS_INCLUDE}/Common.h"
IOS_INCLUDE = "ios/IosLibraryCApi/include/NativeToolkitC"
ANDROID_INCLUDE = "android/android_library_capi/src/main/cpp/include/NativeToolkitC"
INCLUDE = MAC["INCLUDE"]
IOS_COMMON = MAC["COPY_OF"]["source"]
MAC_COMMON = MAC["COPY_OF"]["copy"]
CLIPBOARD_ERROR = SOURCES["ClipboardError"]
XCODE = shutil.which("xcrun")


def failures(output):
    return [line.strip() for line in output.splitlines() if line.strip().startswith("FAIL")]


def reports(line, name):
    """Whether a FAIL line is of the named check: its first word."""
    return line.startswith(f"FAIL {name}:") if " " not in name else name in line


def write_copy(root, change=None):
    """MacLibraryCApi/Common as the renamed copy of IosLibraryCApi/Common; change edits {name: text} first."""
    files = {}
    for path in sorted((root / IOS_COMMON).glob("*.swift")):
        text = path.read_text(encoding="utf-8")
        for old, new in MAC["COPY_OF"]["renames"]:
            text = text.replace(old, new)
        files[path.name] = text
    if change:
        change(files)
    (root / MAC_COMMON).mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (root / MAC_COMMON / name).write_text(text, encoding="utf-8")
    return []


class MacCAbiContractChecker(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        for arguments in (("--design-only",),):
            output, code = cls.run_tree(arguments=arguments)
            if failures(output) or code != 0:
                raise AssertionError(f"the unbroken tree fails with {arguments}: {output}")

    @staticmethod
    def run_tree(edits=(), removed=(), arguments=("--design-only",), before=None):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for fragment in (DESIGN, SWIFT, NUMBERS, *SOURCES.values()):
                destination = root / fragment
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / fragment, destination)
            for folder in (IOS_INCLUDE, ANDROID_INCLUDE, WINDOWS_INCLUDE, IOS_COMMON):
                shutil.copytree(ROOT / folder, root / folder)
            for fragment in removed:
                path = root / fragment
                shutil.rmtree(path) if path.is_dir() else path.unlink()
            for fragment, old, new in edits:
                path = root / fragment
                text = path.read_text(encoding="utf-8")
                if old not in text:
                    raise AssertionError(f"the test's own anchor is missing from {fragment}: {old}")
                path.write_text(text.replace(old, new, 1), encoding="utf-8")
            extra = list(arguments)
            if before:
                extra += before(root)
            finished = subprocess.run([sys.executable, str(CHECKER), "--root", str(root), *extra],
                                      capture_output=True, text=True, encoding="utf-8")
            return finished.stdout + finished.stderr, finished.returncode

    def assert_catches(self, name, *edits, removed=(), arguments=("--design-only",), before=None):
        output, code = self.run_tree(edits, removed, arguments, before)
        reported = failures(output)
        self.assertTrue(any(reports(line, name) for line in reported),
                        f"breaking {name!r} was not reported; failures were {reported}")
        self.assertEqual(code, 1, "a failure must make the exit status 1")
        return output

    def assert_passes(self, *edits, arguments=("--design-only",), before=None):
        output, code = self.run_tree(edits, (), arguments, before)
        self.assertEqual(failures(output), [], output)
        self.assertEqual(code, 0, output)
        return output

    # --- the unbroken tree --------------------------------------------------

    def test_appendix_a_passes_and_says_what_it_read(self):
        output = self.assert_passes()
        for line in ("functions: headers, 8.2 and Appendix A agree (headers skipped: --design-only) (104 functions)",
                     "operations: 8.1 runs without gaps and names what Appendix A declares (43 operations)",
                     "behaviours: chapter 10 maps every behaviour to operations of 8.1 (BH 9, CM 4, EV 3, RG 3, PR 3;",
                     "numbers: the macOS, iOS and Android errors match",
                     "common: the Common.h of macOS, iOS, Android and Windows",
                     "OK   cross: what macOS declares under a name iOS, Android and Windows also declare means the same there",
                     "SKIP copy:"):
            self.assertIn(line, output)

    def test_a_header_written_ends_design_only(self):
        def write(root):
            (root / INCLUDE).mkdir(parents=True)
            (root / INCLUDE / "Common.h").write_text("", encoding="utf-8")
            return []
        self.assert_catches("design only: no public header exists yet", before=write)

    # --- functions: 8.2 by header -------------------------------------------

    def test_a_count_that_does_not_match_its_row(self):
        self.assert_catches("functions", (DESIGN, "| `Common.h` | 11 |", "| `Common.h` | 12 |"))

    def test_a_group_count_that_does_not_match(self):
        self.assert_catches("functions", (DESIGN, "`_free`（6）。`ntk_clipboard_snapshot_change_count`",
                                          "`_free`（5）。`ntk_clipboard_snapshot_change_count`"))

    def test_a_part_that_cannot_be_read(self):
        self.assert_catches("functions", (DESIGN, "`ntk_clipboard_change_free`（4）", "`ntk_clipboard_change_free`（4）など"))
        self.assert_catches("functions", (DESIGN, "OP-01〜OP-16 の関数", "OP-01〜OP-16 の関数ほか"))

    def test_a_short_name_with_no_whole_name_before_it(self):
        self.assert_catches("functions", (DESIGN, "`ntk_notification_content_create`、`_set_body`", "`_create`、`_set_body`"))

    def test_a_short_name_that_expands_to_no_function(self):
        self.assert_catches("functions", (DESIGN, "`_set_body`、`_set_subtitle`", "`_set_body`、`_set_subtitel`"))

    def test_the_count_of_ops_written_after_them(self):
        self.assert_catches("functions", (DESIGN, "OP-17〜OP-20 の 4 と", "OP-17〜OP-20 の 5 と"))

    def test_an_op_8_1_lacks(self):
        self.assert_catches("functions", (DESIGN, "| `Clipboard.h`（操作） | 16 | OP-01〜OP-16 の関数 |",
                                          "| `Clipboard.h`（操作） | 17 | OP-01〜OP-17 の関数 |"))

    def test_a_row_of_another_shape(self):
        self.assert_catches("functions", (DESIGN, "| `Share.h` | 5 |", "| `Share.h` | 5 | 5 |"))
        self.assert_catches("functions", (DESIGN, "| `Common.h` | 11 |", "| Common.h | 11 |"))
        self.assert_catches("functions", (DESIGN, "| `Common.h` | 11 |", "| `Common.h` | eleven |"))
        # A row with nothing in it would change no count: it fails for its shape alone.
        self.assert_catches("functions", (DESIGN, "| 計 | 104 |", "| 備考 | 0 |\n| 計 | 104 |"))

    def test_a_doubled_bar_at_either_end_of_a_row(self):
        """Stage 2a review v2 A-2: one | comes off each end and no more, so a doubled one is an empty column."""
        row = "| `Common.h` | 11 |"
        for broken in ("|" + row, row.replace("| 11 |", "| 11 ||")):
            with self.subTest(broken=broken):
                self.assert_catches("functions", (DESIGN, row, broken))
        row = "| `invalidConfiguration` | 1301 | `INVALID_PARAMETER` | 1 |"
        for broken in ("|" + row, row + "|"):
            with self.subTest(broken=broken):
                self.assert_catches("values", (DESIGN, row, broken))

    def test_a_row_after_the_total(self):
        """Stage 2a review v1 A-1: 計 is the last row; what follows it, indented or after a blank line, fails."""
        # `Share.h` with 0 and nothing reads well by itself: only its place after 計 is wrong.
        for after in ("| `Share.h` | 0 | |", " | 備考 | 0 | |", "\n| `Share.h` | 0 | |", "\n  | x |", "|---|---|---|"):
            with self.subTest(after=after):
                self.assert_catches("functions", (DESIGN, "| 計 | 104 | |", "| 計 | 104 | |\n" + after))

    def test_a_row_of_8_1_or_chapter_10_left_after_its_table(self):
        self.assert_catches("operations", (DESIGN, "| OP-43 | `ntk_share_with_service_async` |",
                                           "| OP-44 | `ntk_x` | 同期 | `x()` | - |\n\n| OP-43 | `ntk_share_with_service_async` |"))
        self.assert_catches("behaviours", (DESIGN, "| PR-03 |", "\n| PR-03 |"))

    def test_a_total_that_does_not_match(self):
        self.assert_catches("functions", (DESIGN, "| 計 | 104 |", "| 計 | 105 |"))

    def test_a_row_that_names_another_headers_function(self):
        self.assert_catches("functions", (DESIGN, "| `Share.h` | 5 |", "| `Dialog.h`（共有） | 5 |"))

    # --- operations ---------------------------------------------------------

    def test_a_claim_of_operations_that_does_not_match(self):
        self.assert_catches("operations", (DESIGN, "OP-01〜OP-43 の **43 件**", "OP-01〜OP-43 の **44 件**"))

    # --- swift: 8.1 entries -------------------------------------------------

    def test_an_entry_the_swiftinterface_lacks(self):
        self.assert_catches("swift", (DESIGN, "`cancelLoad(_:)`", "`cancelLoads(_:)`"))
        self.assert_catches("swift", (SWIFT, "func installDelegate()", "func installDelegates()"))

    def test_an_entry_written_as_a_call_with_a_wrong_label(self):
        self.assert_catches("swift", (DESIGN, "presenter: .foreground, requestBox:completion:)",
                                      "presenter: .foreground, box:completion:)"))
        self.assert_catches("swift", (DESIGN, "`MacShareManager.share(content:presenter: .foreground,",
                                      "`MacShareManager.share(content:presenting: .foreground,"))

    def test_a_manager_that_is_not_the_one_of_the_function(self):
        self.assert_catches("swift", (DESIGN, "`MacShareManager.share(content:", "`MacDialogManager.share(content:"))

    def test_a_manager_whose_selector_exists_but_is_not_of_the_function(self):
        self.assert_catches("swift", (DESIGN, "| `installDelegate()` |", "| `MacDialogManager.cancel(_:)` |"))

    def test_a_ledger_row_whose_function_is_no_registration(self):
        self.assert_catches("swift", (DESIGN, "| 同期 | `cancelLoad(_:)` |", "| 同期 | 受け口の帳簿だけ |"))

    def test_a_cell_with_no_entry(self):
        self.assert_catches("swift", (DESIGN, "| 同期 | `cancelLoad(_:)` |", "| 同期 | 無し |"))

    # --- behaviours: chapter 10 ---------------------------------------------

    def test_an_operation_no_behaviour_names(self):
        self.assert_catches("behaviours", (DESIGN, "| 登録と解除 | delegate を入れる（`NotificationSetup` の置き換え） | OP-21 |",
                                           "| 登録と解除 | delegate を入れる（`NotificationSetup` の置き換え） | OP-22 |"))

    def test_counts_of_the_kinds_that_do_not_match(self):
        self.assert_catches("behaviours", (DESIGN, "区分の数: 操作 9、", "区分の数: 操作 8、"))
        self.assert_catches("behaviours", (DESIGN, "区分の数: 操作 9、", "区分の数: 操作は 9、"))
        self.assert_catches("behaviours", (DESIGN, "区分の数: 操作 9、", "区分: 操作 9、"))

    def test_a_kind_its_prefix_does_not_allow(self):
        self.assert_catches("behaviours", (DESIGN, "| CM-04 | 完了 |", "| CM-04 | 操作 |"))

    def test_completions_that_are_not_the_operations_that_take_one(self):
        self.assert_catches("behaviours", (DESIGN, "| 通知の操作の完了 | OP-22〜OP-38 |", "| 通知の操作の完了 | OP-22〜OP-37 |"))
        self.assert_catches("behaviours", (DESIGN, "| 通知の操作の完了 | OP-22〜OP-38 |", "| 通知の操作の完了 | OP-21〜OP-38 |"))

    def test_a_reading_8_2_does_not_have(self):
        self.assert_catches("behaviours", (DESIGN, "| OP-42、OP-43 | `ntk_share_result_*` |", "| OP-42、OP-43 | `ntk_share_outcome_*` |"))
        self.assert_catches("behaviours", (DESIGN, "`ntk_clipboard_access_behavior`、真偽値", "`ntk_clipboard_access_behaviour`、真偽値"))

    def test_an_op_cell_that_cannot_be_read(self):
        self.assert_catches("behaviours", (DESIGN, "| OP-42、OP-43 | `ntk_share_result_*` |", "| OP-42 と OP-43 | `ntk_share_result_*` |"))

    def test_a_gap_in_the_ids(self):
        self.assert_catches("behaviours", (DESIGN, "| PR-03 |", "| PR-04 |"))

    def test_a_row_of_another_shape_in_chapter_10(self):
        self.assert_catches("behaviours", (DESIGN, "| OP-42、OP-43 | `ntk_share_result_*` |", "| OP-42、OP-43 |"))
        self.assert_catches("behaviours", (DESIGN, "| PR-03 |", "| XX-01 |"))

    # --- values: chapter 11, Swift case first --------------------------------

    def test_a_number_that_is_not_the_enumerations(self):
        self.assert_catches("values", (DESIGN, "| `noPresenter` | 1303 | `SHOW_FAILED` | 10 |", "| `noPresenter` | 1303 | `SHOW_FAILED` | 11 |"))

    def test_a_number_of_a_name_the_table_gives_once(self):
        self.assert_catches("values", (DESIGN, "| `notForeground` | 1304 | `NOT_FOREGROUND` | 8 |",
                                       "| `notForeground` | 1304 | `NOT_FOREGROUND` | 9 |"))

    def test_a_name_the_enumeration_lacks(self):
        self.assert_catches("values", (DESIGN, "| `detectionFailed` | 1515 | `DETECTION_FAILED` | 29 |",
                                       "| `detectionFailed` | 1515 | `DETECTION_FAIL` | 29 |"))

    def test_rows_that_cannot_be_read(self):
        row = "| `noButtons` | 1302 | `INVALID_PARAMETER` | 1 |"
        for broken in ("| noButtons | 1302 | `INVALID_PARAMETER` | 1 |", "| `noButtons` | x | `INVALID_PARAMETER` | 1 |",
                       "| `noButtons` | 1302 | INVALID_PARAMETER | 1 |", "| `noButtons` | 1302 | `INVALID_PARAMETER` | one |",
                       "| `noButtons` | 1302 | `INVALID_PARAMETER` |", "| `noButtons` | - | `INVALID_PARAMETER` | 1 |"):
            with self.subTest(broken=broken):
                self.assert_catches("values", (DESIGN, row, broken))
        self.assert_catches("values", (DESIGN, "| （main 以外からの install） | - |", "| （main 以外からの install） | 0 |"))

    def test_the_last_row_of_a_table_is_read_however_it_is_broken(self):
        """Stage 2a review v1 A-1: the note row that ends 11.2 has no case, so only the reading of the table
        can catch it. Indented, it is read (and its number compared); not a row, after a blank line, or with a
        separator before it, it fails for its shape."""
        note = "| （main 以外からの install） | - | `WRONG_THREAD` | 16 |"
        self.assert_passes((DESIGN, note, "   " + note))
        for broken in ("   " + note.replace("| 16 |", "| 999 |"), note.lstrip("|"), note.rstrip("|"),
                       "\n" + note, "|---|---|---|---|\n" + note):
            with self.subTest(broken=broken):
                self.assert_catches("values", (DESIGN, note, broken))

    def test_the_shared_names_of_0_to_5(self):
        self.assert_catches("values: 0 to 5", (DESIGN, "・`OUT_OF_MEMORY`）は全部", "）は全部"))
        self.assert_catches("values: 0 to 5", (DESIGN, "共通の 0〜5（`NONE`・`INVALID_PARAMETER`",
                                               "共通の 0〜5（`INVALID_PARAMETER`・`NONE`"))

    # --- cases ----------------------------------------------------------------

    def test_a_case_the_table_does_not_name(self):
        self.assert_catches("cases", (DESIGN, "| `unknown` | 1599 | `UNKNOWN` | 4 |\n", ""))

    def test_a_case_the_enumeration_does_not_have(self):
        self.assert_catches("cases", (DESIGN, "| `cancelled` | 1524 |", "| `canceled` | 1524 |"))
        # With every case still named, the extra one alone.
        self.assert_catches("cases", (DESIGN, "| `unknown` | 1599 | `UNKNOWN` | 4 |\n",
                                      "| `unknown` | 1599 | `UNKNOWN` | 4 |\n| `paused` | 1599 | `UNKNOWN` | 4 |\n"))

    def test_an_unknown_case_with_digits_or_underscores(self):
        """Stage 2a review v1 A-3: the first column is cases alone, so any name there the enumeration lacks fails."""
        row = "| `invalidConfiguration` | 1301 | `INVALID_PARAMETER` | 1 |\n"
        for name in ("invalidConfiguration2", "invalid_configuration"):
            with self.subTest(name=name):
                self.assert_catches("cases", (DESIGN, row, row + row.replace("invalidConfiguration", name)))

    def test_a_source_that_differs_from_the_swiftinterface(self):
        self.assert_catches("cases", (CLIPBOARD_ERROR, "    case cancelled\n", "    case cancelled\n    case paused\n"))

    def test_a_missing_source(self):
        self.assert_catches("cases", removed=(CLIPBOARD_ERROR,))

    # --- numbers ----------------------------------------------------------------

    def test_a_macos_value_the_table_does_not_give(self):
        self.assert_catches("numbers", (DESIGN, "NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST = 31", "NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST = 32"))

    def test_a_macos_name_missing_from_the_table(self):
        self.assert_catches("numbers", (NUMBERS, ',\n    "OWNERSHIP_LOST": 31', ""))

    def test_a_name_no_os_declares(self):
        self.assert_catches("numbers", (NUMBERS, '"OWNERSHIP_LOST": 31', '"OWNERSHIP_LOST": 31,\n    "NEVER_DECLARED": 32'))

    def test_another_os_whose_headers_cannot_be_read(self):
        self.assert_catches("numbers", (f"{IOS_INCLUDE}/Share.h", "NTK_SHARE_ERROR_NONE = 0", "NTK_SHARE_ERROR_NONE = 0 + 0"))
        self.assert_catches("numbers", removed=(IOS_INCLUDE,))

    # --- names --------------------------------------------------------------

    def test_a_free_that_takes_more_than_its_handle(self):
        self.assert_catches("names", (DESIGN, "void            NTK_CALL ntk_share_result_free(ntk_share_result* result);",
                                      "void            NTK_CALL ntk_share_result_free(ntk_share_result* result, int how);"))

    def test_a_function_with_the_name_of_a_type(self):
        self.assert_catches("names", (DESIGN, "typedef struct ntk_share_result ntk_share_result;",
                                      "typedef struct ntk_share_result ntk_share_result;\n"
                                      "typedef struct ntk_share_result_completed ntk_share_result_completed;"))

    # --- common and ascii ---------------------------------------------------

    def test_a_common_h_that_differs_from_the_other_oses(self):
        self.assert_catches("common", (DESIGN, "uint32_t NTK_CALL ntk_last_system_code(void);", "int32_t NTK_CALL ntk_last_system_code(void);"))
        self.assert_catches("common", removed=(f"{IOS_INCLUDE}/Common.h",))

    def test_a_header_that_is_not_ascii(self):
        self.assert_catches("ascii", (DESIGN, "uint32_t NTK_CALL ntk_version(void);", "uint32_t NTK_CALL ntk_version(void); /* é */"))

    def test_the_shape_of_a_design_number(self):
        # sdk-maintenance stage 7, Q2: a one-letter prefix and a long number are caught; UTF-8 is not a number.
        lines = c_abi_contract_common.design_number_lines("X.h", "/* N-7 */\n/* CLP-141 and NTF-63 */\n/* UTF-8 */\n")
        self.assertEqual(lines, ["X.h:1 N-7", "X.h:2 CLP-141", "X.h:2 NTF-63"])

    # --- cross: the same name on every OS (part 2, 12.3; 17.5, 2026-12-01) -----------------

    def test_a_constant_whose_number_differs_from_ios(self):
        self.assert_catches("cross", (DESIGN, "NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL = 0,", "NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL = 4,"))

    def test_a_number_another_os_gives_another_name(self):
        # 2 is iOS's LOCATION; 4 is iOS's EPHEMERAL; 1 is Android's DISMISSED.
        self.assert_catches("cross", (DESIGN, "NTK_NOTIFICATION_TRIGGER_IMMEDIATE = 3", "NTK_NOTIFICATION_TRIGGER_IMMEDIATE = 2"))
        self.assert_catches("cross", (DESIGN, "NTK_NOTIFICATION_STATUS_UNSUPPORTED = 6", "NTK_NOTIFICATION_STATUS_UNSUPPORTED = 4"))
        self.assert_catches("cross", (DESIGN, "NTK_DIALOG_ANSWER_OPEN_PANEL = 2,", "NTK_DIALOG_ANSWER_OPEN_PANEL = 1,"))

    def test_bits_in_another_order_than_ios(self):
        self.assert_catches("cross", (DESIGN, "NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS = 1u << 4,", "NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS = 1u << 5,"),
                            (DESIGN, "NTK_CLIPBOARD_PATTERN_PHONE_NUMBER = 1u << 5,", "NTK_CLIPBOARD_PATTERN_PHONE_NUMBER = 1u << 4,"))

    def test_a_typedef_of_another_type(self):
        self.assert_catches("cross", (DESIGN, "typedef int32_t ntk_share_item_kind;", "typedef uint32_t ntk_share_item_kind;"))

    def test_a_struct_under_the_name_of_another_oss_typedef_or_handle(self):
        # iOS and Android declare ntk_dialog_button as typedef int32_t; Android's ntk_clipboard_content is a handle.
        self.assert_catches("cross", (DESIGN, "typedef struct ntk_dialog_alert_button {", "typedef struct ntk_dialog_button {"),
                            (DESIGN, "} ntk_dialog_alert_button;", "} ntk_dialog_button;"),
                            (DESIGN, "    const ntk_dialog_alert_button* buttons;", "    const ntk_dialog_button* buttons;"))
        self.assert_catches("cross", (DESIGN, "typedef struct ntk_clipboard_write_content {", "typedef struct ntk_clipboard_content {"),
                            (DESIGN, "} ntk_clipboard_write_content;", "} ntk_clipboard_content;"))

    def test_a_function_that_returns_another_type(self):
        self.assert_catches("cross", (DESIGN, "int32_t         NTK_CALL ntk_share_result_completed(",
                                      "int             NTK_CALL ntk_share_result_completed("))
        self.assert_catches("cross", (DESIGN, "int32_t     NTK_CALL ntk_dialog_result_button_index(",
                                      "int32_t     NTK_CALL ntk_dialog_result_button("))

    def test_where_the_others_differ_macos_follows_ios(self):
        """Windows numbers its errors its own way: macOS agreeing with Windows against iOS fails."""
        self.assert_catches("cross", (DESIGN, "NTK_DIALOG_ERROR_CANCELED = 6,", "NTK_DIALOG_ERROR_CANCELED = 2,"))

    def test_another_os_whose_headers_cannot_be_read_for_cross(self):
        self.assert_catches("cross", removed=(WINDOWS_INCLUDE,))
        # One header alone (Codex review v1, B-1): the others still give names to compare.
        output = self.assert_catches("cross", removed=(f"{WINDOWS_INCLUDE}/Dialog.h",))
        self.assertIn("the Windows Dialog.h cannot be read", output)
        self.assert_catches("cross", removed=(f"{IOS_INCLUDE}/Share.h",))
        self.assert_catches("cross", (f"{WINDOWS_INCLUDE}/Dialog.h", "#ifdef __cplusplus\nextern \"C\" {\n#endif",
                                      "#ifdef __cplusplus\nextern \"C\" {\n#endif\nenum { NTK_DIALOG_UNREAD = 1 + 1 };"))

    # --- copy: MacLibraryCApi/Common ------------------------------------------

    def test_no_copy_is_a_skip_until_require_complete(self):
        output = self.assert_passes()
        self.assertIn("SKIP copy:", output)
        self.assert_catches("copy", arguments=("--design-only", "--require-complete"))

    def test_the_renamed_copy_passes(self):
        output = self.assert_passes(before=write_copy)
        self.assertIn("OK   copy:", output)
        self.assertIn("(10 files, 0 marked blocks)", output)
        # --require-complete also asks for an empty NOT_IMPLEMENTED_YET, which fills from TB-1 to TB-8: only the copy is
        # looked at here.
        output, _ = self.run_tree(before=write_copy, arguments=("--design-only", "--require-complete"))
        self.assertIn("OK   copy:", output)
        self.assertFalse([line for line in failures(output) if not reports(line, "complete")], output)

    def test_comments_may_differ(self):
        def change(files):
            files["Handle.swift"] = "// Written for macOS.\n" + files["Handle.swift"].replace("//", "// macOS:", 1)
        self.assert_passes(before=lambda root: write_copy(root, change))

    def test_a_line_that_differs(self):
        def change(files):
            files["MainQueue.swift"] = files["MainQueue.swift"].replace("DispatchQueue.main", "DispatchQueue.global()", 1)
        self.assertIn("DispatchQueue.main", (ROOT / IOS_COMMON / "MainQueue.swift").read_text(encoding="utf-8"))
        self.assert_catches("copy", before=lambda root: write_copy(root, change))

    def test_a_missing_and_an_extra_file(self):
        self.assert_catches("copy", before=lambda root: write_copy(root, lambda files: files.pop("Handle.swift")))
        self.assert_catches("copy", before=lambda root: write_copy(root, lambda files: files.update({"Extra.swift": "let x = 1\n"})))

    def test_a_name_left_unreplaced(self):
        def change(files):
            files["VersionCheck.swift"] = files["VersionCheck.swift"].replace("import MacLibrary", "import IosLibrary", 1)
        self.assert_catches("copy", before=lambda root: write_copy(root, change))

    def test_a_marked_block_in_registry_passes(self):
        block = ("// BEGIN macOS only (MP2-19)\nfunc startOnCallersThread() {}\n// END macOS only (MP2-19)\n")
        def change(files):
            files["Registry.swift"] += block
        output = self.assert_passes(before=lambda root: write_copy(root, change))
        self.assertIn("(10 files, 1 marked blocks)", output)

    def test_marked_blocks_that_break_the_rules(self):
        good = "// BEGIN macOS only (MP2-19)\nfunc a() {}\n// END macOS only (MP2-19)\n"
        for file, block in (("Handle.swift", good),
                            ("Registry.swift", good.replace("MP2-19", "MP2-20")),
                            ("Registry.swift", "// BEGIN macOS only (MP2-19)\nfunc a() {}\n"),
                            ("Registry.swift", "// END macOS only (MP2-19)\n"),
                            ("Registry.swift", good.replace("// BEGIN macOS only", "// BEGIN macos only")),
                            ("Registry.swift", good.replace("func a() {}", good))):
            with self.subTest(file=file, block=block):
                def change(files, file=file, block=block):
                    files[file] += block
                self.assert_catches("copy", before=lambda root, change=change: write_copy(root, change))

    def test_a_marker_of_another_form_alone(self):
        """A comment that nearly reads as a marker fails even with nothing after it: comments are not compared."""
        for line in ("// BEGIN Mac only (MP2-19)\n", "// END macOS only\n"):
            with self.subTest(line=line):
                def change(files, line=line):
                    files["Registry.swift"] += line
                self.assert_catches("copy", before=lambda root, change=change: write_copy(root, change))

    def test_a_line_hidden_in_a_nested_comment(self):
        """Stage 2a review v1 A-2: Swift block comments nest. A release inside an outer comment that an inner
        one seems to close is gone from the code, and the copy differs."""
        line = "        registration.release?(registration.userData)\n"
        self.assertIn(line, (ROOT / IOS_COMMON / "Registry.swift").read_text(encoding="utf-8"))
        hidden = "        /* Temporarily disabled:\n           /* Release ownership. */\n" + line + "        // */\n"
        self.assert_catches("copy", before=lambda root: write_copy(
            root, lambda files: files.update({"Registry.swift": files["Registry.swift"].replace(line, hidden, 1)})))

    def test_a_comment_or_a_string_that_does_not_close(self):
        """Stage 2a review v2 A-1: a copy that ends inside a block comment (outer or inner) or a string fails,
        where it would otherwise read as the same code."""
        for tail in ("/* unfinished\n", "/* outer /* inner */ still open\n", 'let s = "open\n'):
            with self.subTest(tail=tail):
                def change(files, tail=tail):
                    files["Handle.swift"] += tail
                output = self.assert_catches("copy", before=lambda root, change=change: write_copy(root, change))
                self.assertIn("does not close", output)

    def test_the_text_of_a_string_is_compared_as_written(self):
        """Stage 2a review v2 B-1: the blank lines and trailing spaces of the code go, those inside a string stay."""
        literal = 'let sample = """\nx\n\ny  \n"""\n'
        source = f"{IOS_COMMON}/Handle.swift"
        anchor = "final class HandleBuffer {\n"
        for changed in (literal.replace("x\n\ny", "x\ny"), literal.replace("y  \n", "y\n")):
            with self.subTest(changed=changed):
                def change(files, changed=changed):
                    files["Handle.swift"] = files["Handle.swift"].replace(literal, changed, 1)
                self.assert_catches("copy", (source, anchor, literal + anchor),
                                    before=lambda root, change=change: write_copy(root, change))
        def code_only(files):
            # Blank lines before it and spaces after its closing delimiter are the code's.
            files["Handle.swift"] = files["Handle.swift"].replace(literal, "\n\n" + literal[:-1] + "   \n", 1)
        self.assert_passes((source, anchor, literal + anchor), before=lambda root: write_copy(root, code_only))

    def test_comments_nested_or_in_strings_are_read_as_swift_does(self):
        """A nested comment that hides nothing passes, and a string with comment marks is code."""
        def change(files):
            files["Handle.swift"] = "/* outer /* inner */ still outer */\n" + files["Handle.swift"]
        self.assert_passes(before=lambda root: write_copy(root, change))
        def changed_string(files):
            files["Handle.swift"] += 'let marks = "/* not a comment // either"\n'
        self.assert_catches("copy", before=lambda root: write_copy(root, changed_string))

    def test_an_unmarked_addition_in_registry(self):
        self.assert_catches("copy", before=lambda root: write_copy(
            root, lambda files: files.update({"Registry.swift": files["Registry.swift"] + "func a() {}\n"})))

    def test_no_ios_common(self):
        self.assert_catches("copy", removed=(IOS_COMMON,))

    # --- with headers -------------------------------------------------------

    @staticmethod
    def write_headers(root):
        design = (ROOT / DESIGN).read_text(encoding="utf-8")
        (root / INCLUDE).mkdir(parents=True)
        for name, code in c_abi_contract_common.appendix_headers(design).items():
            (root / INCLUDE / name).write_text(code, encoding="utf-8")
        return []

    def test_headers_from_appendix_a_pass_what_reads_only_the_headers(self):
        """The capi's sources come in TB-1 and TB-2, so what needs them fails here; the headers themselves pass,
        compiled in every language when Xcode is there."""
        output, code = self.run_tree(arguments=(), before=self.write_headers)
        self.assertEqual(code, 1)
        failed = failures(output)
        for name in ("functions", "signatures", "values", "numbers", "names", "common", "compile"):
            self.assertFalse(any(reports(line, name) for line in failed), (name, failed))
        self.assertTrue(any(reports(line, "entries and public: the capi's Swift sources") for line in failed), failed)
        if XCODE:
            self.assertIn("OK   compile: the public headers compile alone in every language (12.3) (40 compiles)", output)

    def test_a_header_that_differs_from_appendix_a(self):
        def write(root):
            self.write_headers(root)
            path = root / INCLUDE / "Share.h"
            path.write_text(path.read_text(encoding="utf-8").replace("size_t* out_size);", "size_t* size);", 1), encoding="utf-8")
            return []
        output, _ = self.run_tree(arguments=(), before=write)
        self.assertTrue(any(reports(line, "signatures") for line in failures(output)), output)

    def test_a_design_number_in_a_header(self):
        def write(root):
            shutil.copytree(ROOT / INCLUDE, root / INCLUDE)
            path = root / INCLUDE / "Clipboard.h"
            path.write_text(path.read_text(encoding="utf-8").replace("#define NATIVETOOLKITC_CLIPBOARD_H",
                                                                     "#define NATIVETOOLKITC_CLIPBOARD_H /* AP-2 */", 1),
                            encoding="utf-8")
            return []
        output, _ = self.run_tree(arguments=(), before=write)
        self.assertTrue(any(reports(line, "design numbers") for line in failures(output)), output)

    @unittest.skipUnless(XCODE, "compile needs Xcode")
    def test_a_header_that_does_not_compile(self):
        def write(root):
            self.write_headers(root)
            path = root / INCLUDE / "Share.h"
            path.write_text(path.read_text(encoding="utf-8").replace("#endif\n", "#endif\nint broken = ;\n", 1), encoding="utf-8")
            return []
        output, _ = self.run_tree(arguments=(), before=write)
        self.assertTrue(any(reports(line, "compile") for line in failures(output)), output)


class Readers(unittest.TestCase):
    """The readers of the macOS design, on small inputs."""

    OPS = {"OP-01": "ntk_a_one", "OP-02": "ntk_a_two"}
    HANDLES = {"ntk_a_result", "ntk_a_result_sub", "ntk_a"}

    def cell(self, text):
        return c_abi_contract_common.function_cell(text, self.OPS, self.HANDLES)

    def test_a_short_name_takes_the_longest_handle(self):
        names, problems = self.cell("`ntk_a_result_sub_count`、`_free`（2）")
        self.assertEqual((names, problems), (["ntk_a_result_sub_count", "ntk_a_result_sub_free"], []))

    def test_ops_and_names_together(self):
        names, problems = self.cell("OP-01〜OP-02 の 2 と、`ntk_a_result_x`、`_y`（2）")
        self.assertEqual((names, problems), (["ntk_a_one", "ntk_a_two", "ntk_a_result_x", "ntk_a_result_y"], []))
        self.assertEqual(self.cell("OP-01、OP-02 の関数"), (["ntk_a_one", "ntk_a_two"], []))

    def test_what_a_cell_cannot_say(self):
        for text in ("`_free`", "`ntk_b_x`、`_y`", "OP-03 の関数", "OP-01 の 2", "の 1", "`ntk_a_result_x`（2）",
                     "`ntk_a_result_x`（each）", "`ntk_a_result_x` など", "ntk_a_result_x"):
            with self.subTest(text=text):
                self.assertTrue(self.cell(text)[1])

    def test_a_table_by_header(self):
        design = ("### 8.2 x（3）\n\n| ヘッダー | 数 | 関数 |\n|---|---|---|\n"
                  "| `A.h` | 3 | OP-01〜OP-02 と `ntk_a_result_x` |\n| 計 | 3 | |\n")
        names, total, problems = c_abi_contract_common.section_8_2_by_header(
            design, self.OPS, self.HANDLES, {"A.h": {"ntk_a_one", "ntk_a_two", "ntk_a_result_x"}})
        self.assertEqual((names, total, problems), (["ntk_a_one", "ntk_a_two", "ntk_a_result_x"], 3, []))
        _, _, problems = c_abi_contract_common.section_8_2_by_header(design, self.OPS, self.HANDLES, {"B.h": set()})
        self.assertTrue(problems)
        _, _, problems = c_abi_contract_common.section_8_2_by_header("### 8.2 x\n\nnothing\n", self.OPS, self.HANDLES)
        self.assertEqual(problems, ["### 8.2: no table with rows"])

    def test_a_table_swift_case_first(self):
        design = ("### 11.1 x\n\n| Swift の case | `errorCode` | C の名前 | 番号 |\n|---|---|---|---|\n"
                  "| `a`（note） | 1 | `NONE` | 0 |\n| （no case） | - | `OTHER`（note） | 2 |\n")
        rows, problems = c_abi_contract_common.error_mapping_rows(design, "### 11.1")
        self.assertEqual((rows, problems), ([("a", 1, "NONE", 0), (None, None, "OTHER", 2)], []))
        rows, problems = c_abi_contract_common.error_mapping_rows("### 11.1 x\n", "### 11.1")
        self.assertEqual(problems, ["### 11.1: no table with rows"])

    def test_a_strict_table(self):
        strict = c_abi_contract_common.strict_table_rows
        table = "### H\n\ntext\n\n| a | b |\n|---|---|\n| 1 | 2 |\n  | 3 | 4 |\n\nmore text\n\n## Next\n| x | y |\n"
        self.assertEqual(strict(table, "### H"), ([["1", "2"], ["3", "4"]], []))
        self.assertEqual(strict(table.replace("| 1 | 2 |", "|| 1 | 2 |"), "### H")[0][0], ["", "1", "2"])
        for broken in (table.replace("\n\nmore text", "\n\n| 5 | 6 |\nmore text"),
                       table.replace("| 1 | 2 |", "| 1 | 2"), table.replace("| 1 | 2 |", "|---|---|"),
                       table.replace("|---|---|\n", ""), table.replace("text\n\n| a", "x | y | z\n\n| a"),
                       table.replace("more text", "5 | 6 | 7")):
            with self.subTest(broken=broken):
                self.assertTrue(strict(broken, "### H")[1])
        self.assertEqual(strict("### H\n\nnothing\n", "### H")[1], ["### H: no table with rows"])
        self.assertTrue(strict("x\n", "### H")[1])

    def test_what_does_not_close_and_the_lines_compared(self):
        lexed = check_c_abi_contract_ios.swift_lexed
        for source in ("a /* x", "a /* x /* y */", 'let s = "abc', 'let s = "a\\(f(', 'let m = """\nx'):
            with self.subTest(source=source):
                self.assertIsNotNone(lexed(source)[1])
        self.assertIsNone(lexed('ok /* a */ "b" // c')[1])
        lines = check_c_abi_contract_ios.copy_lines
        self.assertNotEqual(lines('let s = """\nx\n\ny\n"""\n'), lines('let s = """\nx\ny\n"""\n'))
        self.assertNotEqual(lines('let s = """\nx  \n"""\n'), lines('let s = """\nx\n"""\n'))
        self.assertEqual(lines("a  \n\n  b\n"), lines("a\n  b\n"))
        problems = []
        lines("/* open", problems, "F.swift")
        self.assertEqual(problems, ["F.swift: line 1: a block comment does not close (1 open)"])

    def test_comments_read_as_swift_reads_them(self):
        strip = check_c_abi_contract_ios.without_comments
        for source, kept in (("a /* x /* y */ z */ b", "a  b"),
                             ("x\n/* a\n /* b */\ncall()\n// */\ny", "x\n\n\n\n\ny"),
                             ('let s = "// not /* a comment" // c', 'let s = "// not /* a comment" '),
                             ('let s = "a\\(f("/*")) b" /* c */', 'let s = "a\\(f("/*")) b" '),
                             ('let r = #"a "/*" \\(x)"# // c', 'let r = #"a "/*" \\(x)"# '),
                             ('let m = """\n/* in */\n"""\nz', 'let m = """\n/* in */\n"""\nz'),
                             ('let e = "a\\"//b" // c', 'let e = "a\\"//b" ')):
            with self.subTest(source=source):
                self.assertEqual(strip(source), kept)

    def test_calls_read_as_selectors(self):
        selector = check_c_abi_contract_ios.call_selector
        self.assertEqual(selector("M.show(.alert(a, b), presenter: .x, requestBox:completion:)", None),
                         "M.show(_:presenter:requestBox:completion:)")
        previous = ("M", None, "show(_:presenter:requestBox:completion:)", set())
        self.assertEqual(selector("show(.panel(...), ...)", previous), "show(_:presenter:requestBox:completion:)")
        self.assertIsNone(selector("hide(.panel(...), ...)", previous))
        self.assertIsNone(selector("show(.panel(...), ...)", None))
        self.assertEqual(selector("share(content:presenter: .x, anchor: .y, completion:)", None),
                         "share(content:presenter:anchor:completion:)")

    def test_shared_names_on_small_headers(self):
        own = {"A.h": "typedef int32_t ntk_a_kind;\nenum {\n    NTK_A_KIND_ONE = 0,\n    NTK_A_KIND_THREE = 3\n};\n"
                      "typedef struct ntk_a_thing { uint32_t struct_size; } ntk_a_thing;\n"
                      "int32_t NTK_CALL ntk_a_read(const ntk_a_thing* thing, size_t at);\n"}
        same = {"A.h": "typedef int32_t ntk_a_kind;\nenum {\n    NTK_A_KIND_ONE = 0,\n    NTK_A_KIND_TWO = 2\n};\n"
                       "typedef struct ntk_a_thing { double other; } ntk_a_thing;\n"
                       "int32_t NTK_CALL ntk_a_read(const ntk_a_thing* thing);\n"}
        problems, compared = c_abi_contract_common.shared_name_problems(("own", own), [("other", same)])
        # Fields and parameters are each OS's own; a number of the same enumeration the other gives no name is free.
        self.assertEqual(problems, [])
        self.assertGreater(compared, 0)
        for old, new, word in (("NTK_A_KIND_THREE = 3", "NTK_A_KIND_THREE = 2", "NTK_A_KIND_THREE = 2"),
                               ("typedef int32_t ntk_a_kind;", "typedef uint32_t ntk_a_kind;", "typedef of ntk_a_kind"),
                               ("int32_t NTK_CALL ntk_a_read", "int NTK_CALL ntk_a_read", "returns of ntk_a_read"),
                               ("typedef struct ntk_a_thing { uint32_t struct_size; } ntk_a_thing;",
                                "typedef struct ntk_a_thing ntk_a_thing;", "kind of ntk_a_thing")):
            with self.subTest(new=new):
                broken = {"A.h": own["A.h"].replace(old, new)}
                problems, _ = c_abi_contract_common.shared_name_problems(("own", broken), [("other", same)])
                self.assertTrue(any(word in p for p in problems), problems)

    def test_others_that_differ_among_themselves(self):
        own = {"A.h": "enum {\n    NTK_A_ERROR_NONE = 0,\n    NTK_A_ERROR_CANCELED = 6\n};\n"}
        first = {"A.h": "enum {\n    NTK_A_ERROR_NONE = 0,\n    NTK_A_ERROR_CANCELED = 6\n};\n"}
        second = {"A.h": "enum {\n    NTK_A_ERROR_NONE = 0,\n    NTK_A_ERROR_CANCELED = 2\n};\n"}
        self.assertEqual(c_abi_contract_common.shared_name_problems(("own", own), [("first", first), ("second", second)])[0], [])
        problems, _ = c_abi_contract_common.shared_name_problems(("own", own), [("second", second), ("first", first)])
        self.assertTrue(problems, "own follows the first that declares the name")
        problems, _ = c_abi_contract_common.shared_name_problems(("own", own), [("first", first), ("none", {})])
        self.assertEqual(problems, ["no none header was read"])

    def test_the_mac_table_is_used_only_while_configured(self):
        self.assertEqual(check_c_abi_contract_ios.OS, "iOS")
        with check_c_abi_contract_ios.configured(MAC):
            self.assertEqual(check_c_abi_contract_ios.OS, "macOS")
            self.assertEqual(check_c_abi_contract_ios.ERROR_TABLES["NTK_CLIPBOARD_ERROR_"], "### 11.3")
        self.assertEqual(check_c_abi_contract_ios.OS, "iOS")
        self.assertIs(check_c_abi_contract_ios.NOT_IMPLEMENTED_YET, check_c_abi_contract_ios.IOS["NOT_IMPLEMENTED_YET"])

    def test_a_table_that_lacks_a_name_is_refused(self):
        table = dict(MAC)
        del table["COPY_OF"]
        with self.assertRaises(ValueError):
            check_c_abi_contract_ios.configure(table)
        self.assertEqual(check_c_abi_contract_ios.OS, "iOS")


if __name__ == "__main__":
    unittest.main()


class ThreadContractTable(unittest.TestCase):
    """TB-8 (part 2, 13 "全関数"): the table of `ThreadContractTests` (main を待たない) names every function of the public
    headers, each once, and nothing else. The unit test checks the same against the headers in the VM
    (`testTheTableIsEveryFunction`); this holds it here, where the tests do not run."""

    HEADERS = ROOT / "mac" / "MacLibraryCApi" / "include" / "NativeToolkitC"
    TESTS = ROOT / "mac" / "MacLibraryCApiTests" / "ThreadContractTests.swift"

    def header_functions(self):
        names = set()
        for header in sorted(self.HEADERS.glob("*.h")):
            names |= set(re.findall(r"NTK_CALL\s+(ntk_[a-z0-9_]+)\s*\(", header.read_text(encoding="utf-8")))
        return names

    def table_names(self):
        text = self.TESTS.read_text(encoding="utf-8")
        body = text.split("private func everyFunction() -> [Call] {", 1)[1].split("\n    }\n", 1)[0]
        return re.findall(r'(?:sync|cancelledLoad|cancelledDialog)\("(ntk_[a-z0-9_]+)"|name: "(ntk_[a-z0-9_]+)"', body)

    def test_every_function_of_the_headers_is_in_the_table_once(self):
        names = [a or b for a, b in self.table_names()]
        functions = self.header_functions()
        self.assertEqual(len(functions), 104)
        self.assertEqual(len(names), len(set(names)), "a name twice")
        self.assertEqual(set(names), functions)
        self.assertIn("XCTAssertEqual(names.count, 104)", self.TESTS.read_text(encoding="utf-8"))


LOG_AUDIT = MAC["LOG_AUDIT"]
LOG_RULES = LOG_AUDIT["rules"]
CAPI_SOURCES = LOG_AUDIT["sources"]
LIBRARY_SOURCES = "mac/MacLibrary/MacLibrary"
SNAPSHOT_FILE = f"{CAPI_SOURCES}/Clipboard/ClipboardHandles.swift"
SNAPSHOT_LOG = 'CApiLog.clipboard.debug("[makeSnapshot] items: \\(snapshot.itemTypes.count, privacy: .public)")'
# The line the snapshot's log is on, read from the file, so that the expected places follow the source (6044c685 moved it).
SNAPSHOT_LINE = next(n for n, line in enumerate((ROOT / SNAPSHOT_FILE).read_text(encoding="utf-8").splitlines(), 1)
                     if SNAPSHOT_LOG in line)


def run_in_tree(function, edits=(), added=(), removed=(), table=None):
    """The lines one check writes on a copy of the files it reads (the capi's sources, LibraryLogAuditTests and
    MacLibrary's sources), after edits (fragment, old, new), added files (fragment, text) and removed paths.
    The checks run in this process with the macOS table (or the one given) and the copy as the root."""
    engine = check_c_abi_contract_ios
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        for folder in (CAPI_SOURCES, f"{MAC['CAPI']}/include", LIBRARY_SOURCES):
            shutil.copytree(ROOT / folder, root / folder)
        (root / LOG_RULES).parent.mkdir(parents=True)
        shutil.copy(ROOT / LOG_RULES, root / LOG_RULES)
        for fragment in removed:
            path = root / fragment
            shutil.rmtree(path) if path.is_dir() else path.unlink()
        for fragment, old, new in edits:
            path = root / fragment
            text = path.read_text(encoding="utf-8")
            if old not in text:
                raise AssertionError(f"the test's own anchor is missing from {fragment}: {old}")
            path.write_text(text.replace(old, new, 1), encoding="utf-8")
        for fragment, text in added:
            (root / fragment).parent.mkdir(parents=True, exist_ok=True)
            (root / fragment).write_text(text, encoding="utf-8")
        saved = engine.ROOT
        with engine.configured(table or MAC):
            engine.ROOT = root
            try:
                rep = c_abi_contract_common.Report()
                function(rep)
            finally:
                engine.ROOT = saved
        return rep.lines


class LogAudit(unittest.TestCase):
    """Part 2, 12.1 "ログ": `logs` audits the capi's log lines with the rules of LibraryLogAuditTests. Each case
    breaks one rule once in a copy and asserts the check fails naming it; the unbroken copy passes."""

    def check(self, *edits, added=(), removed=(), table=None):
        return run_in_tree(check_c_abi_contract_ios.check_logs, edits, added, removed, table)

    def assert_passes(self, *edits, added=(), table=None):
        lines = self.check(*edits, added=added, table=table)
        self.assertEqual(len(lines), 1, lines)
        self.assertTrue(lines[0].startswith("  OK   logs:"), lines)
        return lines[0]

    def assert_catches(self, detail, *edits, added=(), removed=(), table=None):
        lines = self.check(*edits, added=added, removed=removed, table=table)
        failed = [line for line in lines if line.startswith("  FAIL logs:")]
        self.assertTrue(failed, lines)
        self.assertIn(detail, failed[0])
        return failed[0]

    def snapshot(self, new):
        return (SNAPSHOT_FILE, SNAPSHOT_LOG, new)

    def test_the_sources_pass_and_say_what_was_read(self):
        line = self.assert_passes()
        self.assertRegex(line, r"\((\d+) files, (\d+) values, rules of LibraryLogAuditTests\.swift\)")

    def test_an_interpolation_without_privacy(self):
        for value in ("\\(snapshot.itemTypes.count)", "\\(snapshot.itemTypes.count, privacy: .sensitive)"):
            with self.subTest(value=value):
                self.assert_catches(f"Clipboard/ClipboardHandles.swift:{SNAPSHOT_LINE} {value[2:-1]} (no privacy)",
                                    self.snapshot(f'CApiLog.clipboard.debug("[makeSnapshot] items: {value}")'))

    def test_a_users_value_logged_public(self):
        for value in ("snapshot.itemTypes", "utType", "identifier", "type.rawValue", "pasteboard.name.rawValue",
                      "scopeName"):
            with self.subTest(value=value):
                self.assert_catches(f"{value}, privacy: .public (public but not a count, a flag or a case name)",
                                    self.snapshot(f'CApiLog.clipboard.debug("[x] \\({value}, privacy: .public)")'))

    def test_a_value_never_logged_even_private(self):
        for value in ("content.title", "userText", "String(describing: path)", "fileURL", "expandedPath",
                      "error.localizedDescription"):
            with self.subTest(value=value):
                self.assert_catches(f"{value}, privacy: .private (a value that is never logged)",
                                    self.snapshot(f'CApiLog.clipboard.debug("[x] \\({value}, privacy: .private)")'))

    def test_a_users_value_private_passes(self):
        self.assert_passes(self.snapshot('CApiLog.clipboard.debug("[x] \\(utType, privacy: .private)")'))

    def test_a_continuation_line_of_a_call(self):
        self.assert_catches(f"Clipboard/ClipboardHandles.swift:{SNAPSHOT_LINE + 2} identifier, privacy: .public",
                            self.snapshot('CApiLog.clipboard.debug(\n            "[makeSnapshot] items: "\n'
                                          '            + "\\(identifier, privacy: .public)")'))

    def test_the_tests_own_form_of_a_call(self):
        self.assert_catches("identifier, privacy: .public",
                            self.snapshot('logger.debug("[x] \\(identifier, privacy: .public)")'))

    def test_a_comment_is_not_a_call(self):
        self.assert_passes(self.snapshot('// CApiLog.clipboard.debug("[x] \\(title)")'))

    def test_logging_another_way(self):
        for call in ("print", "NSLog", "os_log", "debugPrint", "dump"):
            with self.subTest(call=call):
                self.assert_catches(f"Clipboard/ClipboardHandles.swift: logs with {call}, which the audit does not read",
                                    self.snapshot(f'{call}("[x] \\(snapshot)")'))

    def test_a_root_that_contributes_nothing(self):
        self.assert_catches("the root Share contributed no logged value", removed=(f"{CAPI_SOURCES}/Share",))

    def test_floors_above_what_is_found(self):
        line = self.assert_passes()
        files, values = map(int, re.search(r"\((\d+) files, (\d+) values", line).groups())
        for floors, detail in (((files + 1, 0), "source files, fewer than"), ((0, values + 1), "logged values, fewer than")):
            with self.subTest(floors=floors):
                self.assert_catches(detail, table={**MAC, "LOG_AUDIT": {**LOG_AUDIT, "floors": floors}})

    def test_the_rules_are_read_from_the_test(self):
        # Without "count" in the test's list, the capi's counts fail: the list is the test's, not a copy.
        self.assert_catches("count, privacy: .public (public but not a count",
                            (LOG_RULES, '"count", "changeCount"', '"changeCount"'))

    def test_rules_that_cannot_be_read(self):
        for old, new, detail in (("static let harmlessNames:", "static let harmlessNamez:", "cannot read the list harmlessNames"),
                                 ("static var callStart:", "static var callStartX:", "cannot read callStart"),
                                 ('"path", "url", "title"', 'path, "url", "title"', "cannot read the list secretNameParts")):
            with self.subTest(old=old):
                self.assert_catches(detail, (LOG_RULES, old, new))
        self.assert_catches(f"cannot read {LOG_RULES}", removed=(LOG_RULES,))

    def test_an_addition_of_the_table_without_a_reason(self):
        names = {**LOG_AUDIT["names"], "function": ""}
        self.assert_catches("the table's names 'function' has no reason",
                            table={**MAC, "LOG_AUDIT": {**LOG_AUDIT, "names": names}})

    def test_without_the_tables_additions_the_capi_fails(self):
        # What the table adds is what the capi needs: none of it is idle.
        for kind in ("names", "expressions", "calls"):
            with self.subTest(kind=kind):
                self.assert_catches("public but not a count",
                                    table={**MAC, "LOG_AUDIT": {**LOG_AUDIT, kind: {}}})

    def test_every_addition_of_the_table_is_needed(self):
        # Each addition taken out alone makes the real sources fail (read in place; nothing is written).
        for kind in ("names", "expressions", "calls"):
            for value in LOG_AUDIT[kind]:
                with self.subTest(kind=kind, value=value):
                    smaller = {k: v for k, v in LOG_AUDIT[kind].items() if k != value}
                    table = {**MAC, "LOG_AUDIT": {**LOG_AUDIT, kind: smaller}}
                    with check_c_abi_contract_ios.configured(table):
                        rep = c_abi_contract_common.Report()
                        check_c_abi_contract_ios.check_logs(rep)
                    self.assertTrue(rep.failed, f"{value} is not needed")


class LogAuditAgreesWithTheUnitTest(unittest.TestCase):
    """The port of LibraryLogAuditTests in check_c_abi_contract_ios.py reads as the Swift test does: the test's own
    expectations, and its sources with its floors. The Swift test runs only on the VM; this runs here."""

    RULES_TEXT = (ROOT / LOG_RULES).read_text(encoding="utf-8")
    # Offenders the port finds in MacLibrary that LibraryLogAuditTests would report too, until MacLibrary is fixed.
    # Take an entry out when it is fixed: the case below fails while one is listed and not found. (924cac46 added
    # `granted` to the test's list, which closed the one entry of 9de385d4.)
    KNOWN_LIBRARY_OFFENDERS: set = set()

    def test_the_expectations_of_the_rules(self):
        rules, problems = check_c_abi_contract_ios.log_rules(self.RULES_TEXT)
        self.assertEqual(problems, [])
        cases = re.findall(r'#expect\(Self\.problem\("((?:[^"\\]|\\.)*)"\) (==|!=) (nil|"[^"]*")\)', self.RULES_TEXT)
        self.assertGreaterEqual(len(cases), 15)
        for written, operator, expected in cases:
            interpolation = re.sub(r"\\(.)", r"\1", written)
            with self.subTest(interpolation=interpolation):
                got = check_c_abi_contract_ios.log_problem(interpolation, rules)
                if expected == "nil":
                    self.assertEqual(got is None, operator == "==", got)
                else:
                    self.assertEqual(got == expected.strip('"'), operator == "==", got)

    def test_the_library_as_the_unit_test_reads_it(self):
        rules, _ = check_c_abi_contract_ios.log_rules(self.RULES_TEXT)
        sources = check_c_abi_contract_ios.log_sources(ROOT / LIBRARY_SOURCES, rules)
        found = check_c_abi_contract_ios.log_interpolations(sources, re.compile(rules["callStart"]))
        files_floor = int(re.search(r"Self\.sources\.count >= (\d+)", self.RULES_TEXT).group(1))
        values_floor = int(re.search(r"found\.count >= (\d+)", self.RULES_TEXT).group(1))
        self.assertGreaterEqual(len(sources), files_floor)
        self.assertGreaterEqual(len(found), values_floor)
        self.assertEqual({root for root, *_ in found}, rules["roots"])
        offenders = {(root, file, expression) for root, file, _, expression in found
                     if check_c_abi_contract_ios.log_problem(expression, rules)}
        self.assertEqual(offenders, self.KNOWN_LIBRARY_OFFENDERS)


class ObjcNames(unittest.TestCase):
    """D-11 (part 2, 12.1 "実行時のクラス"): `objc` fails on a type whose Objective-C runtime name is fixed, in the
    capi or in MacLibrary, and on a class written in Objective-C there."""

    CAPI_FILE = f"{CAPI_SOURCES}/Common/CApiLog.swift"
    LIBRARY_FILE = f"{LIBRARY_SOURCES}/Notification/Presentation/Delegate/NotificationDelegateProxy.swift"

    def check(self, *edits, added=(), removed=()):
        return run_in_tree(check_c_abi_contract_ios.check_objc_names, edits, added, removed)

    def assert_passes(self, *edits, added=()):
        lines = self.check(*edits, added=added)
        self.assertEqual(len(lines), 1, lines)
        self.assertTrue(lines[0].startswith("  OK   objc:"), lines)
        return lines[0]

    def assert_catches(self, detail, *edits, added=(), removed=()):
        lines = self.check(*edits, added=added, removed=removed)
        self.assertTrue(lines[0].startswith("  FAIL objc:"), lines)
        self.assertIn(detail, lines[0])

    def test_the_sources_pass(self):
        self.assertRegex(self.assert_passes(), r"\(\d+ Swift files, \d+ Objective-C files\)")

    def test_a_type_with_a_fixed_name(self):
        for written, kind in (("@objc(NTKCApiLog) final class CApiLog: NSObject {", "class"),
                              ("@objc(NTKCApiLog)\n@MainActor\npublic final class CApiLog: NSObject {", "class"),
                              ("@objc(NTKCApiLog) enum CApiLog: Int {", "enum"),
                              ("@objc(NTKCApiLog) protocol CApiLog {", "protocol")):
            with self.subTest(written=written):
                self.assert_catches(f"{self.CAPI_FILE}:", (self.CAPI_FILE, "enum CApiLog {", written))
                self.assert_catches(f"names a {kind} @objc(NTKCApiLog)", (self.CAPI_FILE, "enum CApiLog {", written))

    def test_a_type_with_a_fixed_name_in_the_library(self):
        self.assert_catches(f"{self.LIBRARY_FILE}:",
                            (self.LIBRARY_FILE, "final class NotificationDelegateProxy",
                             "@objc(NTKNotificationDelegateProxy) final class NotificationDelegateProxy"))

    def test_a_selector_or_a_comment_passes(self):
        self.assert_passes((self.LIBRARY_FILE, "@objc func applicationDidBecomeActive",
                            "@objc(ntkDidBecomeActive:) func applicationDidBecomeActive"))
        self.assert_passes((self.CAPI_FILE, "enum CApiLog {", "@objc(x:) class func f() {}\nenum CApiLog {"))
        self.assert_passes((self.CAPI_FILE, "enum CApiLog {", "// @objc(NTKCApiLog) final class\nenum CApiLog {"))

    def test_a_class_written_in_objective_c(self):
        for fragment in (f"{CAPI_SOURCES}/Common/Extra.m", f"{LIBRARY_SOURCES}/Common/Extra.h"):
            with self.subTest(fragment=fragment):
                self.assert_catches(f"{fragment}: '@interface NTKExtra : NSObject'",
                                    added=((fragment, "/* @implementation in a comment */\n@interface NTKExtra : NSObject\n@end\n"),))

    def test_a_folder_without_swift(self):
        self.assert_catches(f"no Swift sources under {LIBRARY_SOURCES}", removed=(LIBRARY_SOURCES,))
