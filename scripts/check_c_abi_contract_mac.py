#!/usr/bin/env python3
"""Check the macOS C ABI against its design (macOS C ABI design part 2, 12.3).

The checks are those of check_c_abi_contract_ios.py, run with the table of
macOS below (decisions D-1): this file holds only what differs between the
two OSes. See that file for what each check compares. What macOS reads its
own way:

  functions   8.2 is written | ヘッダー | 数 | 関数 |, with names that start
              with _ short for the handle of the last whole name
              (c_abi_contract_common.section_8_2_by_header). A part of a row
              that cannot be read, or a count that does not match, fails.
  swift       8.1 writes some entries as a call (`show(.alert(...),
              presenter: .foreground, requestBox:completion:)`); they are
              compared as their selectors. 8.1 has no sentence listing the
              rows of the receiver's own ledger.
  behaviours  chapter 10 counts its kinds itself (区分の数:) and has five
              columns: every operation of 8.1 is in a row, the CM rows are the
              operations that take a completion, and the names the last column
              reads are functions of 8.2 or types of Appendix A.
  values      chapter 11 is written Swift case first (| Swift の case |
              errorCode | C の名前 | 番号 |): every C name is declared with
              its number, and 0 to 5 are the names of the sentence 共通の 0〜5.
  cases       the first column of chapter 11 against the cases of
              ClipboardError, ShareError, DialogError and
              NotificationDomainError, both ways.
  numbers     the macOS errors, from the headers or with --design-only from
              Appendix A, and those of iOS and Android against the table of
              numbers; a name none of them declares is stale.
  names       also: no function has the name of a type, and X_free takes one
              X* alone.
  common      the Common.h of macOS, iOS, Android and Windows.
  copy        MacLibraryCApi/Common is IosLibraryCApi/Common with the names
              replaced, the code compared without comments; Registry.swift
              may have blocks marked // BEGIN macOS only (MP2-19) and
              // END macOS only (MP2-19) (part 2, MP2-19), which are left out
              of the comparison. A marker of another form or in another file
              fails. Until TB-2 writes the copy this says SKIP;
              --require-complete makes its absence a failure.

Usage:
    python3 scripts/check_c_abi_contract_mac.py [--root <tree>] [--design-only]
                                                [--require-compile] [--require-complete]
                                                [--clang <clang>]
                                                [--library <binary> [--nm <nm>]
                                                 [--architectures <a,b>]]

The options mean what they mean for check_c_abi_contract_ios.py. Exit status
is 1 when any check fails.
"""

import sys

import check_c_abi_contract_ios as engine
from check_c_abi_contract_ios import NUMBER_OSES, WINDOWS_COMMON

# The functions of the headers that have no entry yet. TB-1 lists here every
# function it declares without an entry, and TB-8 empties it (part 2, 13).
NOT_IMPLEMENTED_YET = (
    "ntk_version",
    "ntk_last_system_code",
    "ntk_string_data",
    "ntk_string_size",
    "ntk_string_free",
    "ntk_bytes_data",
    "ntk_bytes_size",
    "ntk_bytes_free",
    "ntk_string_list_count",
    "ntk_string_list_at",
    "ntk_string_list_free",
    "ntk_clipboard_copy_async",
    "ntk_clipboard_append_async",
    "ntk_clipboard_read_async",
    "ntk_clipboard_read_data_async",
    "ntk_clipboard_get_snapshot_async",
    "ntk_clipboard_clear_async",
    "ntk_clipboard_create_pasteboard_async",
    "ntk_clipboard_remove_pasteboard_async",
    "ntk_clipboard_detect_patterns_async",
    "ntk_clipboard_detect_values_async",
    "ntk_clipboard_detect_metadata_async",
    "ntk_clipboard_get_access_behavior_async",
    "ntk_clipboard_check_foreground_change_async",
    "ntk_clipboard_cancel_load",
    "ntk_clipboard_add_change_listener_async",
    "ntk_clipboard_listener_remove",
    "ntk_clipboard_read_result_change_count",
    "ntk_clipboard_read_result_item_count",
    "ntk_clipboard_read_result_type_count",
    "ntk_clipboard_read_result_type_at",
    "ntk_clipboard_read_result_data",
    "ntk_clipboard_read_result_free",
    "ntk_clipboard_snapshot_change_count",
    "ntk_clipboard_snapshot_item_count",
    "ntk_clipboard_snapshot_type_count",
    "ntk_clipboard_snapshot_type_at",
    "ntk_clipboard_snapshot_matching_count",
    "ntk_clipboard_snapshot_matching_at",
    "ntk_clipboard_snapshot_free",
    "ntk_clipboard_change_scope_kind",
    "ntk_clipboard_change_scope_name",
    "ntk_clipboard_change_count",
    "ntk_clipboard_change_free",
    "ntk_dialog_show_alert_async",
    "ntk_dialog_show_open_panel_async",
    "ntk_dialog_show_save_panel_async",
    "ntk_dialog_cancel",
    "ntk_dialog_result_answer_kind",
    "ntk_dialog_result_button",
    "ntk_dialog_result_button_title",
    "ntk_dialog_result_suppression_checked",
    "ntk_dialog_result_path_count",
    "ntk_dialog_result_path_at",
    "ntk_dialog_result_directory",
    "ntk_dialog_result_save_path",
    "ntk_dialog_result_free",
    "ntk_notification_request_permission_async",
    "ntk_notification_get_authorization_status_async",
    "ntk_notification_has_permission_async",
    "ntk_notification_open_settings_async",
    "ntk_notification_show_async",
    "ntk_notification_update_async",
    "ntk_notification_schedule_async",
    "ntk_notification_cancel_scheduled_async",
    "ntk_notification_cancel_all_scheduled_async",
    "ntk_notification_get_scheduled_async",
    "ntk_notification_get_delivered_async",
    "ntk_notification_remove_delivered_async",
    "ntk_notification_remove_all_delivered_async",
    "ntk_notification_register_category_async",
    "ntk_notification_remove_category_async",
    "ntk_notification_set_badge_count_async",
    "ntk_notification_get_launch_response_async",
    "ntk_notification_add_interaction_listener",
    "ntk_notification_add_settings_request_listener",
    "ntk_notification_listener_remove",
    "ntk_notification_content_create",
    "ntk_notification_content_set_body",
    "ntk_notification_content_set_subtitle",
    "ntk_notification_content_set_category",
    "ntk_notification_content_add_user_info",
    "ntk_notification_content_set_badge",
    "ntk_notification_content_free",
    "ntk_notification_list_count",
    "ntk_notification_list_identifier_at",
    "ntk_notification_list_title_at",
    "ntk_notification_list_body_at",
    "ntk_notification_list_date_millis_at",
    "ntk_notification_list_free",
    "ntk_notification_interaction_notification_id",
    "ntk_notification_interaction_action_id",
    "ntk_notification_interaction_user_text",
    "ntk_notification_interaction_user_info_json",
    "ntk_notification_interaction_is_launch",
    "ntk_notification_interaction_free",
    "ntk_notification_settings_request_notification_id",
    "ntk_notification_settings_request_free",
    "ntk_share_content_async",
    "ntk_share_with_service_async",
    "ntk_share_result_completed",
    "ntk_share_result_service_name",
    "ntk_share_result_free",
)

_CAPI = "mac/MacLibraryCApi"
_PROJECT = f"{_CAPI}/MacLibraryCApi.xcodeproj"
_LIBRARY = "mac/MacLibrary/MacLibrary"

MAC = {
    "OS": "macOS",
    "SCRIPT": "check_c_abi_contract_mac.py",
    "DESIGN": NUMBER_OSES["macOS"][1],
    # Part 2 counts its behaviours itself; nothing is read from a README.
    "README": None,
    # The public API after TB-0 and its review v1, the baseline part 2 cites (12.3).
    "SWIFT_INTERFACE": "artifact/topics/macos-c-abi/results/swiftinterface/MacLibrary-after-2-tb0-review-v1.swiftinterface",
    "CAPI": _CAPI,
    "FRAMEWORK": "MacLibraryCApi",
    "INCLUDE": NUMBER_OSES["macOS"][0],
    "MODULE_MAP": f"{_CAPI}/MacLibraryCApi/module.modulemap",
    "LAYOUT_TEST": "mac/MacLibraryCApiTests/StructLayoutTests.m",
    "PROJECT": _PROJECT,
    "PBXPROJ": f"{_PROJECT}/project.pbxproj",
    "SCHEME": f"{_PROJECT}/xcshareddata/xcschemes/MacLibraryCApi.xcscheme",
    "RECEIVER": f"{_CAPI}/MacLibraryCApi/Notification/NotificationReceiver.swift",
    "INSTALL_RESULT": f"{_LIBRARY}/Notification/Domain/Model/NotificationInstallResult.swift",
    "INSTALL_ENUM": "NotificationInstallResult",
    "COMMON_OTHERS": (("Windows", WINDOWS_COMMON), ("Android", f"{NUMBER_OSES['Android'][0]}/Common.h"),
                      ("iOS", f"{NUMBER_OSES['iOS'][0]}/Common.h")),
    # Part 1, 5.2 (MP1-3).
    "COMMON_INCLUDE": (
        "#if defined(__has_include) && __has_include(<MacLibraryCApi/NativeToolkitC/Common.h>)",
        "#include <MacLibraryCApi/NativeToolkitC/Common.h>",
        "#else",
        '#include "Common.h"',
        "#endif",
    ),
    # | OP | C の関数 | 同期 / 非同期 | Swift の口 | 取り消し |
    "OPS_C_COLUMN": 1,
    "OPS_SWIFT_COLUMN": 3,
    "MANAGER": r"Mac\w+Manager",
    # OP-21 to OP-41 name no Manager: each row's is that of its function's feature.
    "OWNER_BY_FEATURE": "Mac{}Manager",
    "SWIFT_CALLS": True,
    # 基本情報: **公開 OP**: OP-01〜OP-43 の **43 件**
    "OPS_CLAIM": r"OP-01〜OP-\d+ の \*\*(\d+) 件\*\*",
    "STRICT_TABLES": True,
    "LEDGER": "受け口の帳簿",
    "LEDGER_LISTED": False,
    "FUNCTIONS_TABLE": "header",
    "BEHAVIOURS": "kinds",
    "KINDS_OF": {
        "BH": {"操作"},
        "CM": {"完了"},
        "EV": {"イベント"},
        "RG": {"登録と解除"},
        "PR": {"追加"},
    },
    "ERROR_TABLE": "case",
    "ERRORS": {
        "NTK_DIALOG_ERROR_": ("### 11.1", "DialogError", f"{_LIBRARY}/Dialog/Domain/DialogError.swift"),
        "NTK_NOTIFICATION_ERROR_": ("### 11.2", "NotificationDomainError",
                                    f"{_LIBRARY}/Notification/Domain/Error/NotificationDomainError.swift"),
        "NTK_CLIPBOARD_ERROR_": ("### 11.3", "ClipboardError", f"{_LIBRARY}/Clipboard/Domain/Error/ClipboardError.swift"),
        "NTK_SHARE_ERROR_": ("### 11.4", "ShareError", f"{_LIBRARY}/Share/Domain/Error/ShareError.swift"),
    },
    # The first column holds cases only.
    "NOT_ERROR_CASES": set(),
    "HANDLE_NAMES": True,
    "COPY_OF": {
        "source": "ios/IosLibraryCApi/IosLibraryCApi/Common",
        "copy": f"{_CAPI}/MacLibraryCApi/Common",
        "renames": (("IosLibraryCApi", "MacLibraryCApi"), ("IosLibrary", "MacLibrary"), ("iOS", "macOS")),
        # File -> (the ID its marked blocks carry, why macOS differs there).
        "allowed": {
            "Registry.swift": ("MP2-19", "Dialog starts on the caller's thread and its cancel waits for the "
                                         "library's completion, without changing the state (part 2, 5.3)"),
        },
    },
    "NOT_IMPLEMENTED_YET": NOT_IMPLEMENTED_YET,
    # The lowest macOS the library supports (part 1, 1.2).
    "CLANG_TARGET": "arm64-apple-macos15.0",
    "HEADER_SDK": "macosx",
    "LAYOUT_SLICES": (("arm64-apple-macos15.0", "macosx"), ("x86_64-apple-macos15.0", "macosx")),
    "LAYOUT_DIRECTIVES": (
        "#include <stddef.h>",
        "#include <MacLibraryCApi/NativeToolkitC/Clipboard.h>",
        "#include <MacLibraryCApi/NativeToolkitC/Dialog.h>",
        "#include <MacLibraryCApi/NativeToolkitC/Notification.h>",
        "#include <MacLibraryCApi/NativeToolkitC/Share.h>",
        '#define LAYOUT_SIZE(type, size) _Static_assert(sizeof(type) == (size), "sizeof(" #type ")")',
        '#define LAYOUT_FIELD(type, field, offset) _Static_assert(offsetof(type, field) == (offset), "offsetof(" #type ", " #field ")")',
    ),
    # Part 1, 5.4: iOS part 1, 5.4 with the differences of macOS (MP1-4, MP1-3).
    "FRAMEWORK_SETTINGS": {
        "BUILD_LIBRARY_FOR_DISTRIBUTION": "NO",
        "DEFINES_MODULE": "YES",
        "ENABLE_MODULE_VERIFIER": "YES",
        "EXPORTED_SYMBOLS_FILE": "MacLibraryCApi/MacLibraryCApi.exp",
        "LD_RUNPATH_SEARCH_PATHS": ("@executable_path/../Frameworks", "@loader_path/../Frameworks", "@loader_path/../../.."),
        "MACOSX_DEPLOYMENT_TARGET": "15.0",
        "MACH_O_TYPE": "mh_dylib",
        "MODULEMAP_FILE": "MacLibraryCApi/module.modulemap",
        "MODULE_VERIFIER_SUPPORTED_LANGUAGES": "c c++ objective-c objective-c++",
        "PRODUCT_BUNDLE_IDENTIFIER": "com.jonghyunkim.nativetoolkit.MacLibraryCApi",
        "PUBLIC_HEADERS_FOLDER_PATH": "$(CONTENTS_FOLDER_PATH)/Headers/NativeToolkitC",
        "SWIFT_INSTALL_MODULE": "NO",
        "SWIFT_INSTALL_OBJC_HEADER": "NO",
        "SWIFT_VERSION": "6.0",
    },
    "DEBUG_ONLY": {
        "OTHER_LDFLAGS": ("$(inherited)", "-Wl,-exported_symbol,_$$s14MacLibraryCApi*"),
        "SWIFT_INSTALL_MODULE": "YES",
    },
}


def main(argv):
    return engine.main(argv, MAC)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
