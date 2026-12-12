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
  logs        part 2, 12.1 "ログ": the capi's log lines by the rules of
              LibraryLogAuditTests (MacLibraryTests/Common), read from that
              file: its lists and its pattern of a call, with the capi's own
              call (CApiLog.<feature>.<level>) and what LOG_AUDIT adds for the
              capi, each with its reason. print, NSLog, os_log and dump fail.
  objc        D-11: no @objc(Name) in the Swift of MacLibraryCApi and
              MacLibrary, no class written in Objective-C there.
  cross       what the macOS headers (or Appendix A) declare under a name the
              iOS, Android or Windows headers also declare means the same
              there (AP-5, MP2-24; c_abi_contract_common.shared_name_problems):
              the kind of the declaration, a constant's number, a typedef's
              type, what a function or a callback returns, and in an
              enumeration that shares a prefix with another OS's, the same
              name for the same number. Where those OSes differ among
              themselves, macOS follows the first that declares the name,
              iOS first. No table lets a name differ. Each OS has a list of
              the headers it must have; one missing or unreadable fails. The parameters of a
              function are not compared: twelve functions and two callbacks
              are declared per OS on purpose (part 2, chapter 16; 2026-12-01).

Usage:
    python3 scripts/mac/check_c_abi_contract_mac.py [--root <tree>] [--design-only]
                                                [--require-compile] [--require-complete]
                                                [--clang <clang>]
                                                [--library <binary> [--nm <nm>]
                                                 [--architectures <a,b>]]

The options mean what they mean for check_c_abi_contract_ios.py. Exit status
is 1 when any check fails.
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / folder) for folder in ('mac', 'ios', 'common')]  # this folder and the shared ones (scripts/README.md)
import check_c_abi_contract_ios as engine
from check_c_abi_contract_ios import NUMBER_OSES, WINDOWS_COMMON, WINDOWS_INCLUDE

# The functions of the headers that have no entry yet. TB-1 listed every function it
# declared without an entry, TB-2 took out Common.h's, TB-3 Clipboard.h's, TB-4 Dialog.h's, TB-5 the
# content builder of Notification.h, TB-6 the rest of Notification.h, and TB-7 Share.h: empty since TB-7 (part 2, 13;
# TB-8 makes --require-complete the rule).
NOT_IMPLEMENTED_YET = ()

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
    "SWIFT_INTERFACE": "artifact/topics/macos-c-abi/results/swiftinterface/MacLibrary-after-2-tb0b.swiftinterface",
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
    # Part 2, 12.3: iOS first, as macOS follows it where the others differ among themselves (2026-12-01).
    # Each with the public headers it must have: one missing or unreadable fails (Codex review v1, B-1).
    "CROSS_OS": (("iOS", NUMBER_OSES["iOS"][0], ("Clipboard.h", "Common.h", "Dialog.h", "Notification.h", "Share.h")),
                 ("Android", NUMBER_OSES["Android"][0],
                  ("Android.h", "Clipboard.h", "Common.h", "Dialog.h", "Notification.h", "Share.h")),
                 ("Windows", WINDOWS_INCLUDE, ("Clipboard.h", "Common.h", "Dialog.h", "Notification.h"))),
    # Part 2, 12.1 "ログ" (and 4.2): the capi's sources by the rules of LibraryLogAuditTests, read from it.
    "LOG_AUDIT": {
        "rules": "mac/MacLibrary/MacLibraryTests/Common/LibraryLogAuditTests.swift",
        "sources": f"{_CAPI}/MacLibraryCApi",
        # The capi logs through the loggers of CApiLog (part 1, 5.15), which the test's pattern does not read.
        "call": r"(?:^|[^A-Za-z_])CApiLog\.\w+\.(?:debug|info|notice|error|warning|fault|critical|trace|log)\(",
        # What the capi logs .public besides the test's list, each read at every place it is logged
        # (2b, 2026-11-30). The capi turns a caller's text into a handle or a library value at once, so a
        # name here holds a number, a flag or a case of the capi's own.
        "names": {
            "function": "#function: the name of the capi's own function (mac.md: 関数名)",
            "reason": "a StaticString the capi writes",
            "error": "a C error number (ntk_*_error, Int32), never a Swift Error",
            "value": "a C enumeration's value, a C error number or a Bool",
            "code": "the errorCode of a library error (Int)",
            "result": "String(describing:) of NotificationInstallResult, a case name",
            "kind": "a C enumeration's value (the kind of a trigger, a result, an item)",
            "scopeKind": "ntk_clipboard_scope_kind, a C enumeration's value",
            "bits": "a bit set of C constants",
            "fields": "the bit set of calendar fields of a trigger",
            "patterns": "ntk_clipboard_patterns, a bit set of C constants",
            "options": "the bit set of permission options",
            "seconds": "the interval of a listener, a setting like the test's interval",
            "badge": "the badge count",
            "requestID": "an id the capi made",
            "state": "a case of the capi's RegistrationState",
            "currentState": "a case of the capi's RegistrationState",
            "expected": "a case of the capi's RegistrationState",
            "desired": "a case of the capi's RegistrationState",
            "succeeded": "a flag",
            "subscribed": "a flag",
            "completed": "a flag of a share's result",
            "isLaunch": "a flag",
            "isRemoved": "a flag",
            "isHandedOver": "a flag",
            "isDiscarded": "a flag",
            "isCompleted": "a flag",
            "isDelivering": "a flag",
            "isCategoryNotReadBack": "a flag of a library error",
            "callbackDepth": "a count",
            "holdLimit": "a count",
            "matchingTypeCount": "a count",
            "minimumSize": "a size the capi knows",
            "size": "a struct_size",
            "step": "the struct_size of an array's element",
            "stride": "a MemoryLayout stride",
            "offset": "a byte offset into a struct",
            "capiVersion": "the version of the framework",
            "capi": "the version of the framework",
            "library": "the version MacLibrary's bundle gives",
        },
        "expressions": {
            "behavior.rawValue": "a case of ClipboardAccessBehavior, the library's own enumeration",
            "error.rawValue": "the C number of the capi's EntryError",
            "raw.repeats != 0": "a flag",
            "request.name": "the name of a CancellableKind, which the capi writes",
            "cancellable.name": "the name of a CancellableKind, which the capi writes",
            "cancellable?.name": "the name of a CancellableKind, which the capi writes",
        },
        "calls": {
            "eventKind(": "returns a case name",
            "NotificationMapping.error(for:": "returns a C error number",
        },
        # Never logged, not even .private, besides the test's list.
        "secrets": {
            "localizedDescription": "mac.md 秘密の値を伏せる: the system's localizedDescription",
        },
        # Measured 28 files and 449 logged values at 2b; the floors sit under that.
        "floors": (26, 420),
    },
    # D-11 (part 2, 12.1 "実行時のクラス"): the capi and the library it calls.
    "OBJC_NAMES": (_CAPI, _LIBRARY),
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
