#!/usr/bin/env python3
"""Check the iOS C ABI against its design (iOS C ABI design part 2, 12.3).

Both sides of every comparison are read from source, never from a list kept
here, so neither can drift without the other noticing:

  functions   the public headers, the table of section 8.2 and Appendix A
              all name the same functions, as many as 8.2 says.
  signatures  every declaration in the headers - function, callback type,
              struct, enum value and typedef - against Appendix A, nothing
              this reading cannot place, no preprocessor line a header may not
              have (an #if would hide a declaration from this reading), the
              same preprocessor lines and #define values as Appendix A (the
              version lines by name only: the header declares the version), and
              the two ways a feature header includes Common.h (part 1, 5.2).
  shape       Appendix A itself: the same rules for its preprocessor lines and
              nothing unread, so that the headers TB-1 writes from it can pass.
  operations  the rows of 8.1 run without gaps, as many as 8.2 says, and each
              names its own C function, which Appendix A declares.
  swift       the Swift entry each row of 8.1 calls exists in the
              swiftinterface of TB-0, with its labels, and is static, async
              and throwing where the row says so (P2-1, P2-12). Only the rows
              8.1 lists as the receiver's own may name no entry, and each of
              those adds or removes a listener.
  behaviours  every behaviour of chapter 10 has operations of 8.1, its kind
              agrees with its functions (a completion callback, a listener or
              its removal, or neither), and the operations of each kind are
              exactly those whose functions have that shape, so that the
              counts of the kinds are read from both sides. The operations,
              the events and the functions of the bridge are as many as README
              chapter 6 counts, and every row of 8.3 has a behaviour.
  values      the error enumerations against the tables of chapter 11, and the
              shared meanings of 0 to 5 (AP-12).
  cases       every case of ClipboardError, ShareError, DialogError and
              NotificationError in the swiftinterface is in the table of
              chapter 11 of its own enumeration, the table names no case that
              is not, and the sources declare the same cases as the
              swiftinterface. Their order is not compared (P2-9 (7)).
  numbers     the errors of the iOS and the Android headers against the table
              of numbers the OSes share, and no name in it that neither
              declares (P1-7, part 1, 5.5).
  names       every function, type and constant follows the naming rules, and
              a function ends in _async exactly when it takes a completion
              (P2-3).
  ascii       the public headers are ASCII only.
  design numbers  no design number (OP-13, N-7) in the public headers' comments
                  (agent-rules/coding-rules/common.md; UTF-8 is not one).
  common      the Common.h of iOS, Android and Windows (part 1, 5.2).
  entries     H = E of part 1, 5.5: every function of the headers has a
              @c @implementation public func in the capi's Swift sources, or is
              in NOT_IMPLEMENTED_YET, never both and never neither, and nothing
              else has an entry.
  complete    NOT_IMPLEMENTED_YET is empty, so that H = E itself holds. This is
              what stops a function hiding in the list: entries takes a name
              added to it. A SKIP until --require-complete, which TB-10, TB-11
              and TB-12 ask for.
  public      E = P of part 1, 5.5: the capi declares nothing public or open
              but its entries (P1-1).
  csources    part 1, 5.5: the capi's C sources, if it has any (part 1, 5.1
              allows them for what @c cannot write), define no ntk_ function
              and name no ntk_ that the public headers do not declare: their
              own names start with ntkc_, and an ntk_ of theirs would be
              exported by the list of IosLibraryCApi.exp.
  modulemap   the module map has the form of part 1, 5.1 and names exactly the
              headers of include/NativeToolkitC (part 1, 5.5).
  compile     every public header compiles alone as C99, C11, C++ and
              Objective-C with -Wall -Wextra -Werror -pedantic (12.3), through
              both branches of its include of Common.h: as a framework and as
              the loose copy.
  layout      every struct and field of the headers has its row in the layout
              test, the rows are the _Static_assert they are written as and no
              #if hides them, every size is a multiple of 8 (rule 5 of part 1, 1.1),
              and the target does not leave the file out (12.1). compile compiles it
              for the three slices, which holds the sizes to the compiler.
  settings    the framework target has the settings of part 1, 5.4 in Release;
              Debug differs in the two that @testable import needs and nothing
              else; archiving takes Release.
  install     every case of NotificationDelegateInstallResult has its line in
              the receiver (part 1, 1.4): the compiler only warns, and a new
              case would come out as UNKNOWN.
  symbols     after a build, the symbols the library exports are the _ntk_* of
              8.2 less NOT_IMPLEMENTED_YET and nothing else, in every
              architecture it has, and it has those --architectures names
              (AP-15, part 1, 5.5).
  logs        (a table with LOG_AUDIT: macOS) every value the capi's sources
              log carries privacy:, a .public one is a shape (a count, a flag,
              a case name) and a .private one is not a value that is never
              logged, by the rules of a unit test of the library, read from
              that test's source; and nothing logs another way.
  objc        (a table with OBJC_NAMES: macOS) no source fixes an Objective-C
              runtime name: no @objc(Name) on a Swift type, no @interface
              or @implementation in Objective-C (macOS D-11).

A file that cannot be read fails its check (R-30). Four checks run only when
they can, and say so: --design-only reads Appendix A in place of the headers
(and fails once a header exists; those that need the headers or the capi's
sources do not run); symbols needs a built library; compile needs Xcode, whose
absence --require-compile makes a failure, and a --clang that does not exist
always fails; complete needs --require-complete. An argument this script does
not know is a usage error, so a misspelt option cannot turn a check into a SKIP.

Not checked here: what part 1, 5.5 compares with the distributable (no -Swift.h
and no Swift module: scripts/ios/check_ios_dist.py, TB-11); which behaviour names
which of two operations of one shape; the argument names 8.1 writes after a C
function.

What every OS checks the same way lives in c_abi_contract_common.py.

Usage:
    python3 scripts/ios/check_c_abi_contract_ios.py [--root <tree>] [--design-only]
                                                [--require-compile] [--require-complete]
                                                [--clang <clang>]
                                                [--library <binary> [--nm <nm>]
                                                 [--architectures <a,b>]
                                                 [--debug-library]]

--root aims every path at another copy of the repository, which is how the
self-test breaks one thing at a time without editing the real one.
--library takes one binary, so one slice of the xcframework per run;
--architectures says which architectures that slice must have, because a slice
that lost one has nothing left to compare. --debug-library says that the binary
is a Debug build: it is built for @testable, so it also exports Swift names
(_$s...), which are then not compared. The distributable never gets this option.

Exit status is 1 when any check fails.
"""

import contextlib
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / folder) for folder in ('ios', 'common')]  # this folder and the shared ones (scripts/README.md)
import c_abi_contract_common as common
from c_abi_contract_common import Report, appendix_headers, backticked, declarations, merged, op_range, table_rows

ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------
# What every OS this checker serves reads the same way
# ---------------------------------------------------------------------------

# The prefix every function of a header starts with. Common.h holds what
# belongs to no feature.
FEATURE_OF = {"Clipboard.h": "clipboard", "Dialog.h": "dialog", "Notification.h": "notification", "Share.h": "share"}
COMMON_FUNCTIONS = re.compile(r"^ntk_(version|last_system_code|string_\w+|bytes_\w+|string_list_\w+)$")
# The architectures of the thin binaries --architectures can be asked about:
# nm prints no heading for one, so its Mach-O header names it.
MACH_O_MAGIC = b"\xcf\xfa\xed\xfe"
MACH_O_CPU_TYPES = {0x0100000C: "arm64", 0x01000007: "x86_64"}
# The kinds of chapter 10 of iOS part 2, and which kinds each ID allows.
# Nothing only accepts: an operation that needs main completes through a
# callback (P2-2).
SYNC, COMPLETION, EVENT, REGISTRATION = ("同期の結果", "受け付けた後の完了", "イベント", "登録と解除")
# How each language compiles the headers (12.3). -pedantic is what makes -std=c99
# mean something to clang.
HEADER_LANGUAGES = (("C99", "c", "-std=c99"), ("C11", "c", "-std=c11"),
                    ("C++", "c++", "-std=c++11"), ("Objective-C", "objective-c", "-std=gnu11"))
HEADER_WARNINGS = ("-Wall", "-Wextra", "-Werror", "-pedantic")
# The OSes whose headers share the table of numbers (P1-7), and where each
# keeps them: (the folder of its public headers, the design whose Appendix A
# stands in for them until they are written). Each run compares its own errors
# and those of every other OS here, so that a name of the table none of them
# declares is stale whichever OS runs (macOS part 2, TA-1).
NUMBER_OSES = {
    "iOS": ("ios/IosLibraryCApi/include/NativeToolkitC", None),
    "Android": ("android/android_library_capi/src/main/cpp/include/NativeToolkitC", None),
    "macOS": ("mac/MacLibraryCApi/include/NativeToolkitC",
              "artifact/topics/macos-c-abi/designs/2026-11-29-macos-c-abi-c-abi-design-part2.md"),
}
WINDOWS_COMMON = "windows/WindowsLibraryCApi/include/NativeToolkitC/Common.h"
WINDOWS_INCLUDE = "windows/WindowsLibraryCApi/include/NativeToolkitC"
ANDROID_INCLUDE = NUMBER_OSES["Android"][0]

# ---------------------------------------------------------------------------
# What differs between the OSes (macOS decisions D-1): one table per OS. The
# iOS table is below; scripts/mac/check_c_abi_contract_mac.py passes its own to
# main. configure makes a table's names this module's, which is where every
# check reads them.
# ---------------------------------------------------------------------------

# The functions of the headers that have no entry yet (H = E can only hold at
# TB-10, part 2, chapter 13). `entries` fails when a function here gets an entry
# or leaves the headers, so the list shrinks as the entries come. Nothing but
# --require-complete stops a name being added: it must be empty at TB-10.
NOT_IMPLEMENTED_YET = (
)

_IOS_CAPI = "ios/IosLibraryCApi"
_IOS_PROJECT = f"{_IOS_CAPI}/IosLibraryCApi.xcodeproj"
IOS = {
    "OS": "iOS",
    "SCRIPT": "check_c_abi_contract_ios.py",
    "DESIGN": "artifact/topics/ios-c-abi/designs/2026-11-03-ios-c-abi-c-abi-design-part2.md",
    # The plan: chapters 0-7 of the topic README until 2026-12-12, when they moved to plans/ unchanged.
    "README": "artifact/topics/ios-c-abi/plans/2026-10-18-ios-c-abi-plan.md",
    # The public API after TB-0, the baseline part 2 cites (12.3).
    "SWIFT_INTERFACE": "artifact/topics/ios-c-abi/results/swiftinterface/IosLibrary-after-tb0.swiftinterface",
    "CAPI": _IOS_CAPI,
    "FRAMEWORK": "IosLibraryCApi",
    "INCLUDE": NUMBER_OSES["iOS"][0],
    "MODULE_MAP": f"{_IOS_CAPI}/IosLibraryCApi/module.modulemap",
    "LAYOUT_TEST": "ios/IosLibraryCApiTests/StructLayoutTests.m",
    "PROJECT": _IOS_PROJECT,
    "PBXPROJ": f"{_IOS_PROJECT}/project.pbxproj",
    "SCHEME": f"{_IOS_PROJECT}/xcshareddata/xcschemes/IosLibraryCApi.xcscheme",
    "RECEIVER": f"{_IOS_CAPI}/IosLibraryCApi/Notification/NotificationReceiver.swift",
    "INSTALL_RESULT": "ios/IosLibrary/IosLibrary/Notification/Domain/Model/NotificationDelegateInstallResult.swift",
    "INSTALL_ENUM": "NotificationDelegateInstallResult",
    # The other Common.h the OS's is compared with (part 1, 5.2), in the order
    # the problems name them.
    "COMMON_OTHERS": (("Windows", WINDOWS_COMMON), ("Android", f"{ANDROID_INCLUDE}/Common.h")),
    # How a feature header includes Common.h: the first branch inside the
    # framework, the second in the copy under dist/include (part 1, 5.2).
    "COMMON_INCLUDE": (
        "#if defined(__has_include) && __has_include(<IosLibraryCApi/NativeToolkitC/Common.h>)",
        "#include <IosLibraryCApi/NativeToolkitC/Common.h>",
        "#else",
        '#include "Common.h"',
        "#endif",
    ),
    # The columns of 8.1 that hold the C function and the Swift entry, the
    # Manager types an entry may name, whether an entry may be written as a
    # call rather than a selector, and where the design says how many
    # operations 8.1 has.
    "OPS_C_COLUMN": 2,
    "OPS_SWIFT_COLUMN": 1,
    "MANAGER": r"Ios\w+Manager",
    # The Manager of a row that names none, from the feature of its C function
    # ("Mac{}Manager"), or None for the one the rows above last named.
    "OWNER_BY_FEATURE": None,
    "SWIFT_CALLS": False,
    "OPS_CLAIM": r"8\.1 の (\d+) 操作",
    # Whether 8.1 is read by strict_table_rows too (the macOS design; the other
    # tables of a design written so are read by readers that use it).
    "STRICT_TABLES": False,
    # The row of 8.1 whose function the receiver answers from its own ledger,
    # with no Swift entry to call, and whether 8.1 lists those rows in a sentence.
    "LEDGER": "受け口の帳簿",
    "LEDGER_LISTED": True,
    # How 8.2 is written: "ops" for | 区分 | OP | 関数 | 数 | (section_8_2),
    # "header" for | ヘッダー | 数 | 関数 | (section_8_2_by_header).
    "FUNCTIONS_TABLE": "ops",
    # How chapter 10 is read: "bridge" checks the kinds of iOS part 2 against
    # chapter 6 of the plan and 8.3; "kinds" the kinds the design counts itself.
    "BEHAVIOURS": "bridge",
    # The kinds of chapter 10, and which kinds each ID allows.
    "KINDS_OF": {
        "BH": {COMPLETION},
        "EV": {EVENT},
        "RG": {REGISTRATION, COMPLETION, SYNC},
        "PR": {SYNC, EVENT, COMPLETION},
    },
    # How chapter 11 is written: "number" for a value first, "case" for a
    # Swift case first (error_mapping_rows).
    "ERROR_TABLE": "number",
    # Each error enumeration: its chapter 11 table, the Swift enumeration that
    # table cites, and the source declaring it.
    "ERRORS": {
        "NTK_DIALOG_ERROR_": ("### 11.1", "DialogError", "ios/IosLibrary/IosLibrary/Dialog/Domain/Model/DialogError.swift"),
        "NTK_NOTIFICATION_ERROR_": ("### 11.2", "NotificationError",
                                    "ios/IosLibrary/IosLibrary/Notification/Domain/Model/NotificationError.swift"),
        "NTK_CLIPBOARD_ERROR_": ("### 11.3", "ClipboardError", "ios/IosLibrary/IosLibrary/Clipboard/Domain/Model/ClipboardError.swift"),
        "NTK_SHARE_ERROR_": ("### 11.4", "ShareError", "ios/IosLibrary/IosLibrary/Share/Domain/Model/ShareError.swift"),
    },
    # What the third column cites like a case and is not one of the enumeration:
    # the other half of Result, and the PresenterSelection the entry never takes.
    "NOT_ERROR_CASES": {"success", "firstActiveScene"},
    # The rules of names that need the types (no function named as a type, X_free takes one X*).
    "HANDLE_NAMES": False,
    # A copy of another OS's sources the capi keeps (macOS D-1), or None.
    "COPY_OF": None,
    # The OSes whose public headers the declarations of this one are compared with by name, in the
    # order they are followed where they differ among themselves (macOS part 2, 12.3: AP-5, MP2-24;
    # check_shared_names), as (OS, the folder of its public headers, the headers it must have), or None.
    "CROSS_OS": None,
    # The audit of the capi's log lines with the rules of a unit test of the library (macOS part 2,
    # 12.1 "ログ"; check_logs), or None.
    "LOG_AUDIT": None,
    # The folders whose sources may not fix an Objective-C runtime name (macOS D-11, part 2, 12.1
    # "実行時のクラス"; check_objc_names), or None.
    "OBJC_NAMES": None,
    "NOT_IMPLEMENTED_YET": NOT_IMPLEMENTED_YET,
    # The lowest iOS the library supports (README D-15), and the SDK the
    # headers compile against.
    "CLANG_TARGET": "arm64-apple-ios18.0",
    "HEADER_SDK": "iphoneos",
    # The slices the layout test is compiled for, with their SDKs (D-11).
    "LAYOUT_SLICES": (("arm64-apple-ios18.0", "iphoneos"), ("arm64-apple-ios18.0-simulator", "iphonesimulator"),
                      ("x86_64-apple-ios18.0-simulator", "iphonesimulator")),
    # Every preprocessor line the layout test may have, so that nothing can make its
    # rows do nothing (#if 0, another #define).
    "LAYOUT_DIRECTIVES": (
        "#include <stddef.h>",
        "#include <IosLibraryCApi/NativeToolkitC/Clipboard.h>",
        "#include <IosLibraryCApi/NativeToolkitC/Dialog.h>",
        "#include <IosLibraryCApi/NativeToolkitC/Notification.h>",
        "#include <IosLibraryCApi/NativeToolkitC/Share.h>",
        '#define LAYOUT_SIZE(type, size) _Static_assert(sizeof(type) == (size), "sizeof(" #type ")")',
        '#define LAYOUT_FIELD(type, field, offset) _Static_assert(offsetof(type, field) == (offset), "offsetof(" #type ", " #field ")")',
    ),
    # Part 1, 5.4, as the project writes it. The deployment target and the strict
    # concurrency come from the project's own settings, which the target inherits.
    "FRAMEWORK_SETTINGS": {
        "BUILD_LIBRARY_FOR_DISTRIBUTION": "NO",
        "DEFINES_MODULE": "YES",
        "ENABLE_MODULE_VERIFIER": "YES",
        "EXPORTED_SYMBOLS_FILE": "IosLibraryCApi/IosLibraryCApi.exp",
        "IPHONEOS_DEPLOYMENT_TARGET": "18.0",
        "MACH_O_TYPE": "mh_dylib",
        "MODULEMAP_FILE": "IosLibraryCApi/module.modulemap",
        "MODULE_VERIFIER_SUPPORTED_LANGUAGES": "c c++ objective-c objective-c++",
        "PRODUCT_BUNDLE_IDENTIFIER": "com.jonghyunkim.nativetoolkit.IosLibraryCApi",
        "PUBLIC_HEADERS_FOLDER_PATH": "$(CONTENTS_FOLDER_PATH)/Headers/NativeToolkitC",
        "SWIFT_INSTALL_MODULE": "NO",
        "SWIFT_INSTALL_OBJC_HEADER": "NO",
        "SWIFT_VERSION": "6.0",
    },
    # All that Debug may change, and to what, for @testable import (part 1, 5.4).
    "DEBUG_ONLY": {
        "OTHER_LDFLAGS": ("$(inherited)", "-Wl,-exported_symbol,_$$s14IosLibraryCApi*"),
        "SWIFT_INSTALL_MODULE": "YES",
    },
}


def configure(profile):
    """Make the table of one OS what every check reads. A table that lacks a
    name of the iOS one, or has one it does not, is a mistake of its author."""
    if set(profile) != set(IOS):
        raise ValueError(f"the table differs from the iOS one in {', '.join(sorted(set(profile) ^ set(IOS)))}")
    globals().update(profile)
    globals()["ERROR_TABLES"] = {prefix: heading for prefix, (heading, _, _) in profile["ERRORS"].items()}
    globals()["USAGE"] = (f"usage: {profile['SCRIPT']} [--root <tree>] [--design-only] "
                          "[--require-compile] [--require-complete] [--clang <clang>] "
                          "[--library <binary> [--nm <nm>] [--architectures <a,b>] [--debug-library]]")


@contextlib.contextmanager
def configured(profile):
    """The checks with one OS's table, and the table before afterwards: for
    a test that calls them in the process the iOS tests share."""
    before = {name: globals()[name] for name in IOS}
    try:
        configure(profile)
        yield
    finally:
        configure(before)


configure(IOS)


def at(fragment):
    return ROOT / fragment


def read(fragment, rep, check_name):
    return common.read(ROOT, fragment, rep, check_name)


# ---------------------------------------------------------------------------
# Reading the swiftinterface
# ---------------------------------------------------------------------------

def swift_code(text):
    """The text with comments and string literals gone: a brace in a default
    value would throw the counting off, and a declaration in a comment is not
    one."""
    text = re.sub(r'"(?:[^"\\\n]|\\.)*"', '""', text)
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"//[^\n]*", " ", text)


def body_at(code, start):
    """The text at the top level of the body opening at code[start], with every
    nested body removed."""
    depth, kept = 0, []
    for char in code[start:]:
        if char == "{":
            depth += 1
            if depth == 1:
                continue
        elif char == "}":
            depth -= 1
            if depth == 0:
                break
        if depth == 1:
            kept.append(char)
    return "".join(kept)


def swift_bodies(code, name):
    """The top level of the type declared as name and of every extension of it, together."""
    pattern = (r"^[^\n]*\b(?:class|struct|enum|actor|protocol)\s+" + re.escape(name) + r"\b[^{\n]*\{"
               r"|^extension\s+(?:\w+\.)?" + re.escape(name) + r"\b[^{\n]*\{")
    return "\n".join(body_at(code, match.end() - 1) for match in re.finditer(pattern, code, re.M))


def enum_cases(code, name):
    """The cases of a Swift enumeration, however many a line declares."""
    cases = []
    declaration = r"^\s*(?:@\w+(?:\([^)\n]*\))?\s+)*(?:indirect\s+)?case\s+(.+)$"
    for line in re.findall(declaration, swift_bodies(code, name), re.M):
        depth, current, items = 0, [], []
        for char in line:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char == "," and depth == 0:
                items.append("".join(current))
                current = []
                continue
            if depth == 0 and char != ")":
                current.append(char)
        items.append("".join(current))
        cases.extend(m.group(0) for item in items for m in [re.match(r"\s*\w+", item)] if m)
    return [case.strip() for case in cases]


def top_level_split(text):
    """text split at its commas outside any bracket; -> is not a bracket."""
    depth, current, items = 0, [], []
    for char in text.replace("->", "→"):
        if char in "([<":
            depth += 1
        elif char in ")]>":
            depth -= 1
        elif char == "," and depth == 0:
            items.append("".join(current))
            current = []
            continue
        current.append(char)
    if "".join(current).strip():
        items.append("".join(current))
    return items


def swift_functions(body):
    """Every function of a type's top level: (selector, modifiers, what follows its parameters)."""
    found = []
    for match in re.finditer(r"^([^\n]*?)\bfunc\s+(\w+)\s*(?:<[^(\n]*>)?\(", body, re.M):
        index, depth = match.end(), 1
        while index < len(body) and depth:
            depth += {"(": 1, ")": -1}.get(body[index], 0)
            index += 1
        labels = [item.split(":")[0].split()[0] for item in top_level_split(body[match.end():index - 1])]
        rest = body[index:body.find("\n", index) if "\n" in body[index:] else len(body)]
        found.append((f"{match.group(2)}({''.join(label + ':' for label in labels)})", match.group(1), rest))
    return found


def swift_property_type(body, name):
    """The type a property is declared with, without its module and arguments, or None."""
    match = re.search(r"\b(?:var|let)\s+" + re.escape(name) + r"\s*:\s*(?:\w+\.)*(\w+)", body)
    return match.group(1) if match else None


# ---------------------------------------------------------------------------
# Reading the design
# ---------------------------------------------------------------------------

def call_selector(written, previous):
    """The selector of an entry 8.1 writes as a call (macOS part 2), or None.

    `show(.alert(...), presenter: .foreground, requestBox:completion:)` is
    show(_:presenter:requestBox:completion:): a value with no label is _, a
    label is kept with or without its value, and ... stands for the labels of
    the same function on the row above from there on."""
    match = re.fullmatch(r"((?:\w+\.){0,2})(\w+)\((.*)\)", written)
    if match is None:
        return None
    labels = []
    for item in top_level_split(match.group(3)):
        item = item.strip()
        named = re.fullmatch(r"((?:\w+:)+)(?:\s+\S.*)?", item)
        if item == "...":
            before = re.fullmatch(r"(\w+)\(((?:\w+:)*)\)", previous[2]) if previous else None
            if before is None or before.group(1) != match.group(2):
                return None
            labels += before.group(2).split(":")[len(labels):-1]
        elif named:
            labels += named.group(1).split(":")[:-1]
        elif item:
            labels.append("_")
    return f"{match.group(1)}{match.group(2)}({''.join(label + ':' for label in labels)})"


def swift_entries(design, problems):
    """OP -> (type, property or None, selector, the traits its cell asks for),
    or None for a row the receiver answers by itself. A row without a type
    belongs to the one last named; 同上 is the row above."""
    entries, owner, previous = {}, None, None
    for cells in table_rows(design, "### 8.1"):
        if len(cells) <= max(OPS_SWIFT_COLUMN, OPS_C_COLUMN) or not cells[0].startswith("OP-"):
            continue
        op, cell = cells[0], cells[OPS_SWIFT_COLUMN]
        written = backticked(cell)
        function = (backticked(cells[OPS_C_COLUMN]) or [""])[0]
        if OWNER_BY_FEATURE is not None:
            feature = re.match(r"ntk_([a-z]+)_", function)
            owner = OWNER_BY_FEATURE.format(feature.group(1).capitalize()) if feature else None
        if cell == "同上" and previous is not None:
            entries[op] = previous
            continue
        if not written:
            if LEDGER not in cell:
                problems.append(f"{op}: '{cell}' names no Swift entry")
            entries[op] = previous = None
            continue
        selector = re.compile(rf"(?:({MANAGER})\.)?(?:(\w+)\.)?(\w+\((?:\w+:)*\))((?: \w+)*)")
        match = selector.fullmatch(written[0])
        if match is None and SWIFT_CALLS:
            as_call = call_selector(written[0], previous)
            match = selector.fullmatch(as_call) if as_call else None
        if not match:
            problems.append(f"{op}: '{written[0]}' is not [Manager.][property.]name(labels:)")
            continue
        if OWNER_BY_FEATURE is not None and match.group(1) and match.group(1) != owner:
            problems.append(f"{op}: '{written[0]}' names {match.group(1)}, and {function} is of {owner}")
            continue
        owner = match.group(1) or owner
        if owner is None:
            problems.append(f"{op}: no row above names a Manager for {written[0]}")
            continue
        traits = set(match.group(4).split())
        if "static" in written[1:]:
            traits.add("static")
        previous = entries[op] = (owner, match.group(2), match.group(3), traits)
    return entries


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------

def check_operations(design, expected, rep):
    name = "operations: 8.1 runs without gaps and names what Appendix A declares"
    ops = common.c_functions_of_ops(design, OPS_C_COLUMN)
    problems = []
    numbers = sorted(int(op[3:]) for op in ops)
    if numbers != list(range(1, len(numbers) + 1)):
        problems.append("the operations of 8.1 are not OP-01 to OP-N without gaps")
    claimed = re.search(OPS_CLAIM, design)
    if claimed is None:
        problems.append("the design does not say how many operations 8.1 has")
    elif int(claimed.group(1)) != len(ops):
        problems.append(f"the design says '{claimed.group(0)}', 8.1 has {len(ops)}")
    named = list(ops.values())
    for function in sorted({f for f in named if named.count(f) > 1}):
        problems.append(f"8.1 names {function} twice")
    for op, function in sorted(ops.items()):
        if function not in expected["function"]:
            problems.append(f"{op} names {function}, which Appendix A does not declare")
    if STRICT_TABLES:
        problems += common.strict_table_rows(design, "### 8.1")[1]
    rep.check(not problems and ops, f"{name} ({len(ops)} operations)", "; ".join(problems) or "8.1 is empty")


def check_swift(design, functions, rep):
    name = "swift: every Swift entry of 8.1 exists in the swiftinterface"
    text = read(SWIFT_INTERFACE, rep, name)
    if text is None:
        return
    code = swift_code(text)
    problems = []
    entries = swift_entries(design, problems)
    # The rows with no entry: 8.1 lists them, and each adds or removes a
    # listener. Anything else could leave the check by writing that it has none.
    ops = common.c_functions_of_ops(design, OPS_C_COLUMN)
    own = {op for op, entry in entries.items() if entry is None}
    listed = re.search(rf"「（{LEDGER}）」の行は ((?:、?OP-\d+)+)", design)
    if not LEDGER_LISTED:
        pass
    elif listed is None:
        problems.append(f"8.1 does not list its rows of {LEDGER}")
    elif own != set(op_range(listed.group(1))):
        problems.append(f"8.1 lists {listed.group(1)} as rows of {LEDGER}, its table has {', '.join(sorted(own))}")
    compared = 0
    for op, entry in sorted(entries.items()):
        if entry is None:
            if function_shape(ops.get(op, ""), functions.get(ops.get(op, ""), "")) != REGISTRATION:
                problems.append(f"{op} says {LEDGER} but its function neither adds nor removes a listener")
            continue
        owner, member, selector, traits = entry
        body = swift_bodies(code, owner)
        if not body:
            problems.append(f"{op}: the swiftinterface declares no {owner}")
            continue
        where = owner
        if member:
            where = swift_property_type(body, member)
            if where is None:
                problems.append(f"{op}: {owner} has no property {member}")
                continue
            body = swift_bodies(code, where)
        overloads = [f for f in swift_functions(body) if f[0] == selector]
        if not overloads:
            problems.append(f"{op}: {where} has no {selector}")
            continue
        wanted = [f for f in overloads
                  if ("static" not in traits or re.search(r"\bstatic\b", f[1]))
                  and all(re.search(rf"\b{t}\b", f[2]) for t in traits - {"static"})]
        if not wanted:
            problems.append(f"{op}: {where}.{selector} is not {' '.join(sorted(traits))}")
            continue
        compared += 1
    rep.check(not problems and compared > 0, f"{name} ({compared} entries)", "; ".join(problems) or "nothing was compared")


def function_shape(function, signature):
    """The kind a function's declaration says it has; a removal is a registration's other half."""
    if common.is_listener(function, signature) or function.endswith("_listener_remove"):
        return REGISTRATION
    return COMPLETION if common.takes_callback(signature) else SYNC


def check_behaviours(design, readme, expected, rep):
    name = "behaviours: chapter 10 maps every behaviour to operations of 8.1"
    ops = common.c_functions_of_ops(design, OPS_C_COLUMN)
    functions = expected["function"]
    rows = [cells for cells in table_rows(design, "## 10.") if cells and re.match(r"^[A-Z]+-\d+$", cells[0])]
    problems, by_prefix = [], {}
    for prefix in KINDS_OF:
        numbers = [int(cells[0].split("-")[1]) for cells in rows if cells[0].startswith(prefix + "-")]
        by_prefix[prefix] = len(numbers)
        if not numbers or numbers != list(range(1, len(numbers) + 1)):
            problems.append(f"the {prefix} rows are not {prefix}-01 to {prefix}-N without gaps")

    # What chapter 6 of the plan counts: the operations of its total row, and the
    # events its row lists.
    total = re.search(r"^\| 計 \| (\d+) \| (\d+) \|", readme or "", re.M)
    if total is None:
        problems.append("chapter 6 of the plan has no total row")
    elif by_prefix.get("BH") != int(total.group(2)):
        problems.append(f"chapter 10 has {by_prefix.get('BH')} operations, chapter 6 of the plan counts {total.group(2)}")
    # The bridge: README's number of functions, the rows of 8.3, and that every
    # one of them has a behaviour.
    bridge = {cells[0] for cells in table_rows(design, "### 8.3") if re.fullmatch(r"[A-Z]{2}-\d+", cells[0])}
    if total is not None and len(bridge) != int(total.group(1)):
        problems.append(f"8.3 has {len(bridge)} functions of the bridge, chapter 6 of the plan counts {total.group(1)}")
    behaved = {b for cells in rows if len(cells) > 4 for b in re.split(r"、", cells[4]) if b != "-"}
    if behaved != bridge:
        problems.append(f"column B of chapter 10 and 8.3 differ in {', '.join(sorted(behaved ^ bridge))}")
    events = re.search(r"^\| 自発のイベント \| ([^|]+) \|", readme or "", re.M)
    if events is None:
        problems.append("chapter 6 of the plan does not list the events")
    elif by_prefix.get("EV") != len(events.group(1).split("、")):
        problems.append(f"chapter 10 has {by_prefix.get('EV')} events, chapter 6 of the plan lists {events.group(1).strip()}")

    named = {SYNC: set(), COMPLETION: set(), REGISTRATION: set()}
    for cells in rows:
        prefix = cells[0].split("-")[0]
        if prefix not in KINDS_OF:
            problems.append(f"{cells[0]} is not one of {', '.join(KINDS_OF)}")
            continue
        if len(cells) < 6:
            problems.append(f"{cells[0]} has {len(cells)} columns, not 6")
            continue
        kind = cells[3]
        if kind not in KINDS_OF[prefix]:
            problems.append(f"{cells[0]}: '{kind}' is not a kind a {prefix} row can have")
            continue
        operations = op_range(cells[5])
        if not operations:
            problems.append(f"{cells[0]} names no operation")
            continue
        missing = [op for op in operations if op not in ops]
        if missing:
            problems.append(f"{cells[0]} names {', '.join(missing)}, which 8.1 lacks")
            continue
        # An event names its listener and at most its removal, as a
        # registration does; a row of either must add a listener. A function of
        # another shape is caught below, when the kinds are counted.
        wanted = REGISTRATION if kind == EVENT else kind
        if wanted == REGISTRATION and not any(
                common.is_listener(ops[op], functions.get(ops[op], "")) for op in operations):
            problems.append(f"{cells[0]} is '{kind}' but adds no listener")
        named[wanted] |= set(operations)

    # The counts of the kinds, from both sides: the operations each kind names
    # are the operations whose functions have that shape, every one of 8.1
    # included.
    for kind, operations in named.items():
        shaped = {op for op, f in ops.items() if function_shape(f, functions.get(f, "")) == kind}
        if operations != shaped:
            problems.append(f"chapter 10 names {len(operations)} operations as '{kind}', 8.1 has {len(shaped)} of "
                            f"that shape; they differ in {', '.join(sorted(operations ^ shaped))}")

    kinds = {kind: sum(1 for cells in rows if len(cells) > 3 and cells[3] == kind)
             for kind in (SYNC, COMPLETION, EVENT, REGISTRATION)}
    summary = ", ".join(f"{prefix} {count}" for prefix, count in by_prefix.items())
    derived = ", ".join(f"{kind} {count}" for kind, count in kinds.items())
    rep.check(not problems and rows, f"{name} ({summary}; {derived})", "; ".join(problems) or "chapter 10 is empty")


def check_behaviour_kinds(design, expected, listed, rep):
    """Chapter 10 of a design that counts its kinds itself (macOS part 2):
    | ID | 種類 | 振る舞い | OP | 読み取り・完了の値 |.

    Every row has an ID of KINDS_OF, a kind its prefix allows and operations
    of 8.1 written as OP-a, OP-a〜OP-b and 、; every operation of 8.1 is in a
    row; the IDs of a prefix run from 01 without a gap; the sentence
    区分の数: gives each kind as many rows as it has; the CM rows name exactly
    the operations whose functions take a completion; and an ntk_ name the
    last column reads is a function of 8.2 (X_* is the functions that start
    with X_) or a type of Appendix A. A row of another shape is a problem."""
    name = "behaviours: chapter 10 maps every behaviour to operations of 8.1"
    ops = common.c_functions_of_ops(design, OPS_C_COLUMN)
    functions = expected["function"]
    types = set(expected["typedef"]) | set(expected["struct"]) | set(expected["callback"])
    named, kinds, by_prefix = {}, {}, {prefix: [] for prefix in KINDS_OF}
    rows, problems = common.strict_table_rows(design, "## 10.")
    for cells in rows:
        where = cells[0] if cells else "an empty row"
        if len(cells) != 5:
            problems.append(f"{where} has {len(cells)} columns, not 5")
            continue
        identifier, kind, _, operations, readouts = cells
        match = re.fullmatch(r"([A-Z]+)-(\d+)", identifier)
        if match is None or match.group(1) not in KINDS_OF:
            problems.append(f"'{identifier}' is not an ID of {', '.join(KINDS_OF)}")
            continue
        by_prefix[match.group(1)].append(int(match.group(2)))
        if kind not in KINDS_OF[match.group(1)]:
            problems.append(f"{identifier}: '{kind}' is not a kind a {match.group(1)} row can have")
        kinds[kind] = kinds.get(kind, 0) + 1
        if not re.fullmatch(r"OP-\d+(?:\s*[〜～~、,]\s*OP-\d+)*", operations):
            problems.append(f"{identifier}: '{operations}' is not OP-a, OP-a〜OP-b and 、")
            continue
        missing = [op for op in op_range(operations) if op not in ops]
        if missing:
            problems.append(f"{identifier} names {', '.join(missing)}, which 8.1 lacks")
        named[identifier] = set(op_range(operations))
        for token in backticked(readouts):
            if not token.startswith("ntk_"):
                continue
            if token.endswith("_*"):
                if not any(f.startswith(token[:-1]) for f in listed):
                    problems.append(f"{identifier} reads {token}, and no function of 8.2 starts so")
            elif token not in listed and token not in types:
                problems.append(f"{identifier} reads {token}, which is neither a function of 8.2 nor a type of Appendix A")
    for prefix, numbers in by_prefix.items():
        if not numbers or numbers != list(range(1, len(numbers) + 1)):
            problems.append(f"the {prefix} rows are not {prefix}-01 to {prefix}-N without gaps")
    unnamed = sorted(set(ops) - set().union(*named.values()))
    if unnamed:
        problems.append(f"no behaviour names {', '.join(unnamed)}")
    sentence = re.search(r"区分の数: ([^。\n]+)。", design)
    parts = [re.fullmatch(r"(.+) (\d+)", part) for part in sentence.group(1).split("、")] if sentence else None
    if parts is None:
        problems.append("chapter 10 does not say 区分の数:")
    elif None in parts:
        problems.append(f"区分の数: '{sentence.group(1)}' is not 'kind N' joined by 、")
    elif {part.group(1): int(part.group(2)) for part in parts} != kinds:
        problems.append(f"区分の数 says {sentence.group(1)}, chapter 10 has {kinds}")
    completing = set().union(*(o for i, o in named.items() if i.startswith("CM-")))
    shaped = {op for op, f in ops.items() if function_shape(f, functions.get(f, "")) == COMPLETION}
    if completing != shaped:
        problems.append(f"the CM rows and the operations that take a completion differ in {', '.join(sorted(completing ^ shaped))}")
    summary = ", ".join(f"{prefix} {len(numbers)}" for prefix, numbers in by_prefix.items())
    derived = ", ".join(f"{kind} {count}" for kind, count in kinds.items())
    rep.check(not problems and rows, f"{name} ({summary}; {derived})", "; ".join(problems) or "chapter 10 is empty")


def mapping_problems(design, values):
    """Where a chapter 11 written Swift case first and the error enumerations
    differ: every C name of a row is declared with the number the row gives
    it, and a name has one number in its table."""
    problems = []
    for prefix, heading in sorted(ERROR_TABLES.items()):
        rows, unread = common.error_mapping_rows(design, heading)
        problems += unread
        numbers = {}
        for _, _, written, number in rows:
            if numbers.setdefault(written, number) != number:
                problems.append(f"{heading} gives {written} both {numbers[written]} and {number}")
            constant = prefix + written
            if constant not in values:
                problems.append(f"{heading} names {written}, which no {prefix}* is")
            elif values[constant] != number:
                problems.append(f"{heading} gives {written} {number}, the enumeration {values[constant]}")
    return problems


def shared_error_names(design):
    """Name -> 0 to 5, from the table of chapter 11 that starts with a value,
    or (a design written Swift case first) from its sentence
    共通の 0〜5（`NONE`・...）, which names them in order."""
    shared = {}
    if ERROR_TABLE == "case":
        sentence = re.search(r"共通の 0〜5（([^）]+)）", design)
        names = backticked(sentence.group(1)) if sentence else []
        return {suffix: number for number, suffix in enumerate(names)} if len(names) == len(set(names)) else {}
    for cells in table_rows(design, "## 11."):
        if len(cells) >= 2 and cells[0].isdigit():
            for suffix in backticked(cells[1]):
                shared[suffix] = int(cells[0])
    return shared


def check_values(design, values, rep):
    if ERROR_TABLE == "case":
        problems = mapping_problems(design, values)
    else:
        problems = common.error_table_problems(design, values, ERROR_TABLES)
    rep.check(not problems, "values: the errors match the tables of chapter 11", "; ".join(problems))

    name = "values: 0 to 5 mean the same in every feature (AP-12)"
    problems = []
    shared = shared_error_names(design)
    if sorted(shared.values()) != list(range(6)):
        problems.append(f"the table of chapter 11 does not give 0 to 5 once each: {shared}")
    for prefix in ERROR_TABLES:
        mine = {k[len(prefix):]: v for k, v in values.items() if k.startswith(prefix) and v < 6}
        if mine != shared:
            problems.append(f"{prefix}0..5 are {mine}, chapter 11 says {shared}")
    rep.check(not problems, name, "; ".join(problems))


def check_cases(design, rep):
    """Every case of the Swift errors against the table of its own enumeration.
    IosLibrary's enumerations are not @frozen from another module, so the
    compiler does not stop a case the receiver has not mapped (P2-13)."""
    name = "cases: every case of the Swift errors is in chapter 11 (P2-13)"
    text = read(SWIFT_INTERFACE, rep, name)
    if text is None:
        return
    code = swift_code(text)
    problems, compared = [], 0
    for heading, enumeration, path in sorted(ERRORS.values()):
        cases = enum_cases(code, enumeration)
        if not cases:
            problems.append(f"the swiftinterface declares no cases of {enumeration}")
            continue
        # The swiftinterface is a baseline somebody retakes: a case added to
        # the source must not wait for that.
        source = read(path, rep, name)
        if source is not None:
            declared = set(enum_cases(swift_code(source), enumeration))
            if declared != set(cases):
                problems.append(f"the source and the swiftinterface differ in {enumeration}: "
                                f"{', '.join(sorted(declared ^ set(cases)))}; retake the baseline")
        if ERROR_TABLE == "case":
            # The first column is the case and nothing else; what cannot be read is values' to report.
            cited = {case for case, _, _, _ in common.error_mapping_rows(design, heading)[0] if case}
        else:
            # `.case`, `case` or `Enumeration.case`; another type's case is not one.
            cited = {token.removeprefix(f"{enumeration}.").lstrip(".") for cells in table_rows(design, heading)
                     if len(cells) >= 3 and cells[0].isdigit() for token in backticked(cells[2])}
        missing = [case for case in cases if case not in cited]
        if missing:
            problems.append(f"{heading} does not name {enumeration}.{', .'.join(missing)}")
        # The other way: a name written as a case is one. Names with _ or digits
        # (struct_size, CLIPBOARD_..., a commit) and other types are not written so.
        if ERROR_TABLE == "case":
            # The column holds cases alone: every name there that is not one is stale, however it is spelt.
            stale = sorted(cited - set(cases))
        else:
            stale = sorted(token for token in cited - set(cases) - NOT_ERROR_CASES if re.fullmatch(r"[a-z][A-Za-z]*", token))
        if stale:
            problems.append(f"{heading} names .{', .'.join(stale)}, which {enumeration} does not have")
        compared += len(cases)
    rep.check(not problems and compared > 0, f"{name} ({compared} cases)", "; ".join(problems) or "nothing was compared")


def other_os_values(os_name, rep):
    """The constants of another OS's headers. A header that is missing leaves
    its feature without an error, which fails the check on the table. What
    cannot be read fails here: this run has no Appendix A to compare them with,
    and a value it cannot read would be absent from the table's comparison.
    An OS with a design and no header yet is read from that design's Appendix
    A, and fails when the design cannot be read."""
    include, design = NUMBER_OSES[os_name]
    folder = at(include)
    paths = sorted(folder.glob("*.h")) if folder.is_dir() else []
    values, unread = {}, []
    if design is not None and not paths:
        name = f"numbers: the {os_name} Appendix A reads whole (no {os_name} header yet)"
        text = read(design, rep, name)
        if text is None:
            return values
        texts = appendix_headers(text) or {}
        if not texts:
            rep.check(False, name, "no '### A.N `NativeToolkitC/X.h`' code blocks")
            return values
    else:
        name = f"numbers: the {os_name} headers read whole"
        texts = {path.name: path.read_text(encoding="utf-8") for path in paths}
    for label, text in texts.items():
        found = declarations(text)
        values.update(found["value"])
        unread += [f"{label}: '{item}'" for item in found["unread"]]
    rep.check(not unread, name, "; ".join(unread))
    return values


def check_shared_names(own, rep):
    """own: this OS's headers, {name: text}, from the headers or Appendix A. Every other OS of
    CROSS_OS is read from its public headers: each header it must have, and any other there. One
    that is missing or cannot be read fails, so that a comparison cannot go quiet with a header."""
    others, unread = [], []
    for os_name, include, required in CROSS_OS:
        folder = at(include)
        texts = {}
        for header in sorted(set(required) | ({path.name for path in folder.glob("*.h")} if folder.is_dir() else set())):
            try:
                texts[header] = (folder / header).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as error:
                unread.append(f"the {os_name} {header} cannot be read ({type(error).__name__})")
        others.append((os_name, texts))
    names = [entry[0] for entry in CROSS_OS]
    listed = " and ".join(names) if len(names) < 3 else f"{', '.join(names[:-1])} and {names[-1]}"
    name = f"cross: what {OS} declares under a name {listed} also declare means the same there (AP-5, MP2-24)"
    problems, compared = common.shared_name_problems((OS, own), others)
    problems = unread + problems
    rep.check(not problems and compared > 0, f"{name} ({compared} comparisons)",
              "; ".join(problems) or "nothing was compared")


def check_async_names(functions, rep):
    name = "names: a function ends in _async exactly when it takes a completion (P2-3)"
    problems = []
    for function, signature in sorted(functions.items()):
        completes = function_shape(function, signature) == COMPLETION
        if function.endswith("_async") != completes:
            problems.append(f"{function} {'takes' if completes else 'does not take'} a completion")
    rep.check(not problems and functions, name, "; ".join(problems) or "nothing was read")


def preprocessor_lines(text):
    return [line for _, _, line in common.directive_lines(common.strip_comments(text))]


def include_problems(label, text):
    """The feature header includes Common.h the way of part 1, 5.2, once."""
    lines = preprocessor_lines(text)
    size = len(COMMON_INCLUDE)
    found = sum(1 for index in range(len(lines) - size + 1) if tuple(lines[index:index + size]) == COMMON_INCLUDE)
    if found != 1 or lines.count(COMMON_INCLUDE[3]) != 1:
        return [f"{label} does not include Common.h in the form of part 1, 5.2"]
    return []


def shape_problems(label, text):
    """What a public header and its text in Appendix A must both hold to."""
    blocks = (COMMON_INCLUDE,) if label in FEATURE_OF else ()
    problems = common.directive_problems(label, text, blocks)
    return problems + (include_problems(label, text) if label in FEATURE_OF else [])


# The value of a version line. Appendix A sits in a closed design and keeps the
# version it was written for; the header is where the version is declared, and
# `common` checks that its three parts make NTK_VERSION.
VERSION_LINE = re.compile(r"#define\s+(NTK_VERSION(?:_MAJOR|_MINOR|_PATCH)?)\s+\S+")


def without_version_values(lines):
    return [f"#define {m.group(1)}" if (m := VERSION_LINE.fullmatch(line)) else line for line in lines]


def against_appendix_problems(label, text, appendix):
    """The preprocessor of a header against Appendix A: a #include or a #define
    with its value the declarations do not show. The version lines are compared
    by name only."""
    wanted = appendix.get(label)
    if wanted is None:
        return []
    if without_version_values(preprocessor_lines(text)) != without_version_values(preprocessor_lines(wanted)):
        return [f"{label} and Appendix A differ in their preprocessor lines"]
    return []


def check_appendix_shape(appendix, rep):
    name = "shape: the headers of Appendix A have the form of part 1, 5.2"
    problems = [p for label, text in appendix.items() for p in shape_problems(label, text)]
    for label, text in appendix.items():
        problems += [f"{label}: cannot read '{item}'" for item in declarations(text)["unread"]]
    rep.check(not problems, name, "; ".join(problems))


def check_common(own, rep):
    """own: this OS's Common.h, from its header or Appendix A."""
    oses = [OS] + [os_name for os_name, _ in reversed(COMMON_OTHERS)]
    name = (f"common: the Common.h of {', '.join(oses[:-1])} and {oses[-1]} share their declarations "
            "(part 1, 5.2)")
    others = {os_name: read(path, rep, name) for os_name, path in COMMON_OTHERS}
    if None in others.values():
        return
    if own is None:
        rep.check(False, name, f"no {OS} Common.h")
        return
    problems = common.common_header_problems({**others, OS: own})
    rep.check(not problems, name, "; ".join(problems))


def capi_swift_code(rep, check_name):
    """{relative path: code without comments and strings} of the capi's Swift
    sources, anywhere under the module, or None and a failure when there are none."""
    paths = sorted(at(CAPI).rglob("*.swift"))
    if not paths:
        rep.check(False, check_name, f"no Swift sources under {CAPI}")
        return None
    return {str(p.relative_to(ROOT)): swift_code(p.read_text(encoding="utf-8")) for p in paths}


ENTRY = re.compile(r"@c\s+@implementation\s+public\s+func\s+(\w+)\s*\(")
# `open` also names methods (UIApplication.open), so only a declaration counts.
PUBLIC = re.compile(r"\bpublic\b|\bopen\s+(?:[\w@]+\s+)*?(?:class|func|var|let|subscript|init)\b")


def entry_names(sources):
    """The functions the sources define as entries of the C ABI."""
    return {name for code in sources.values() for name in ENTRY.findall(code)}


def check_entries(sources, functions, rep):
    """H = E of part 1, 5.5, less what is not implemented yet."""
    name = "entries: every function of the headers has its entry or is listed as not implemented yet"
    entries = entry_names(sources)
    listed, declared = set(NOT_IMPLEMENTED_YET), set(functions)
    problems = []
    if len(listed) != len(NOT_IMPLEMENTED_YET):
        problems.append("NOT_IMPLEMENTED_YET names a function twice")
    for label, names in (("has an entry but is not in the headers", entries - declared),
                         ("has an entry and is still in NOT_IMPLEMENTED_YET; take it out", entries & listed),
                         ("is in the headers, with no entry and not in NOT_IMPLEMENTED_YET", declared - entries - listed),
                         ("is in NOT_IMPLEMENTED_YET but not in the headers", listed - declared)):
        problems += [f"{function} {label}" for function in sorted(names)]
    rep.check(not problems and entries,
              f"{name} ({len(entries)} of {len(declared)}, {len(listed)} not implemented yet)",
              "; ".join(problems) or "no entries")


def check_complete(require, rep):
    """H = E itself: what TB-10, TB-11 and TB-12 ask for with --require-complete.
    Apart from the file, `entries` accepts any name added to the list."""
    name = "complete: every function of the headers has its entry"
    missing = len(NOT_IMPLEMENTED_YET)
    if missing and not require:
        rep.skip(name, f"{missing} functions are not implemented yet; --require-complete makes that a failure")
    else:
        rep.check(not missing, name, f"{missing} functions are not implemented yet, such as {', '.join(NOT_IMPLEMENTED_YET[:3])}")


def check_public(sources, rep):
    """E = P of part 1, 5.5: every public declaration of the capi is an entry."""
    name = "public: the capi declares nothing public but its entries (P1-1)"
    problems = []
    for path, code in sorted(sources.items()):
        spans = [match.span() for match in ENTRY.finditer(code)]
        for match in PUBLIC.finditer(code):
            if not any(start <= match.start() < end for start, end in spans):
                line = code[match.start():].split("\n", 1)[0].strip()
                problems.append(f"{path}: '{line}' is public and not an entry")
    rep.check(not problems, name, "; ".join(problems))


# A C source of the capi, and how it would define a function: a return type from the head of a line,
# on that line or the ones before the name, then the name, its parameters and a body (a call inside
# `if (...) {` does not start a line with a type).
C_SOURCE_SUFFIXES = (".c", ".h", ".m", ".mm", ".cc", ".cpp")
C_DEFINITION = re.compile(r"^[ \t]*(?:\w+[\s*]+)+(ntk_\w+)\s*\([^;{}]*\)\s*\{", re.M)


def check_c_sources(texts, rep):
    """Part 1, 5.5: the capi's C sources define nothing that starts with ntk_."""
    name = "csources: the capi's C sources define no ntk_ function and name no ntk_ the headers lack (part 1, 5.5)"
    known = {token for text in texts.values() for token in re.findall(r"\bntk_\w+", common.strip_comments(text))}
    paths = sorted(path for path in at(CAPI).rglob("*") if path.suffix in C_SOURCE_SUFFIXES
                   and at(INCLUDE) not in path.parents and not any(part.endswith(".xcodeproj") for part in path.parts))
    problems = []
    for path in paths:
        code = common.strip_comments(path.read_text(encoding="utf-8"))
        relative = path.relative_to(ROOT)
        for function in sorted(set(C_DEFINITION.findall(code))):
            problems.append(f"{relative} defines {function}")
        for token in sorted(set(re.findall(r"\bntk_\w+", code)) - known):
            problems.append(f"{relative} names {token}, which no public header declares (internal names start with ntkc_)")
    rep.check(not problems, f"{name} ({len(paths)} C sources)", "; ".join(problems))


def check_module_map(text, header_names, rep):
    """The module map names the headers there are, in the one form of part 1, 5.1."""
    name = "modulemap: the module map names the headers of include/NativeToolkitC (part 1, 5.5)"
    code = re.sub(r"\s+", " ", common.strip_comments(text)).strip()
    match = re.fullmatch(rf'framework module {FRAMEWORK} \{{((?: header "NativeToolkitC/[\w.]+")+) export \* \}}', code)
    if match is None:
        rep.check(False, name, f"not the form of part 1, 5.1: {code}")
        return
    named = re.findall(r'header "NativeToolkitC/([\w.]+)"', match.group(1))
    problems = []
    for label, names in (("the module map names twice", {n for n in named if named.count(n) > 1}),
                         ("is in the module map but not in include/NativeToolkitC", set(named) - set(header_names)),
                         ("is in include/NativeToolkitC but not in the module map", set(header_names) - set(named))):
        problems += [f"{header} {label}" for header in sorted(names)]
    rep.check(not problems, f"{name} ({len(named)} headers)", "; ".join(problems))


def xcrun(*arguments):
    """What xcrun prints, or None without Xcode."""
    tool = shutil.which("xcrun")
    if tool is None:
        return None
    result = subprocess.run([tool, *arguments], capture_output=True, text=True)
    return result.stdout.strip() or None if result.returncode == 0 else None


def compile_problems(clang, sdks, names):
    """Every public header alone, in every language, through both branches of its
    include of Common.h, and the layout test for every slice. The first error of
    each that fails."""
    source = at(INCLUDE)
    with tempfile.TemporaryDirectory(prefix=f"c-abi-headers-{OS.lower()}-") as directory:
        work = Path(directory)
        headers = work / f"{FRAMEWORK}.framework" / "Headers" / "NativeToolkitC"
        headers.mkdir(parents=True)
        runs = []
        for header in names:
            shutil.copy(source / header, headers / header)
            as_framework = work / f"framework-{header}.tu"
            as_framework.write_text(f"#include <{FRAMEWORK}/NativeToolkitC/{header}>\n", encoding="utf-8")
            as_copy = work / f"copy-{header}.tu"
            as_copy.write_text(f'#include "{header}"\n', encoding="utf-8")
            runs += [(header, "framework", as_framework, ("-F", str(work))), (header, "copy", as_copy, ("-I", str(source)))]

        def run(item):
            what, target, sdk, language, standard, search, unit = item
            result = subprocess.run([clang, "-target", target, "-isysroot", sdks[sdk], "-x", language, standard,
                                     *HEADER_WARNINGS, "-fsyntax-only", *search, str(unit)],
                                    capture_output=True, text=True)
            if result.returncode == 0:
                return None
            errors = [line for line in result.stderr.splitlines() if "error:" in line]
            first = errors[0].replace(directory, "") if errors else result.stderr.strip()
            return f"{what}: {first}"

        items = [(f"{header} ({layout}) as {label}", CLANG_TARGET, HEADER_SDK, language, standard, search, unit)
                 for header, layout, unit, search in runs for label, language, standard in HEADER_LANGUAGES]
        # A missing layout test is the layout check's to report.
        if at(LAYOUT_TEST).exists():
            items += [(f"{Path(LAYOUT_TEST).name} for {target}", target, sdk, "objective-c", "-std=gnu11",
                       ("-F", str(work)), at(LAYOUT_TEST)) for target, sdk in LAYOUT_SLICES]
        with ThreadPoolExecutor(max_workers=8) as pool:
            return len(items), [problem for problem in pool.map(run, items) if problem]


def check_compile(names, clang, require, rep):
    name = "compile: the public headers compile alone in every language (12.3)"
    if clang and not Path(clang).exists():
        rep.check(False, name, f"cannot run {clang}")
        return
    compiler = clang or xcrun("--find", "clang")
    wanted = dict.fromkeys([HEADER_SDK, *(sdk for _, sdk in LAYOUT_SLICES)])
    sdks = {sdk: xcrun("--sdk", sdk, "--show-sdk-path") for sdk in wanted}
    if compiler is None or None in sdks.values():
        if require:
            rep.check(False, name, f"Xcode's clang and {OS} SDK were not found and --require-compile was given")
        else:
            rep.skip(name, f"Xcode's clang and {OS} SDK were not found; install Xcode")
        return
    if not names:
        rep.check(False, name, f"no headers under {INCLUDE}")
        return
    count, problems = compile_problems(compiler, sdks, names)
    rep.check(not problems, f"{name} ({count} compiles)", "; ".join(problems))


def check_layout(structs, rep):
    """The layout test against the struct declarations of the headers. The numbers
    are the test's to compare with the compiler: a row that is not there compares nothing."""
    name = "layout: every struct and field of the headers is in the layout test, with a size that is a multiple of 8 (12.1)"
    text = read(LAYOUT_TEST, rep, name)
    if text is None:
        return
    code = common.strip_comments(text)
    rows = re.findall(r"^\s*LAYOUT_SIZE\((\w+), (\d+)\);", code, re.M)
    sizes = [struct for struct, _ in rows]
    fields = re.findall(r"^\s*LAYOUT_FIELD\((\w+), (\w+), \d+\);", code, re.M)
    problems, wanted = [], set()
    # Rule 5 of part 1, 1.1: `compile` holds the numbers to the compiler, so this holds the structs.
    problems += [f"{struct}: sizeof {size} is not a multiple of 8" for struct, size in rows if int(size) % 8]
    for struct, body in structs.items():
        for field in body.split("; "):
            match = re.search(r"(\w+)(?:\[\w*\])?$", field)
            if match:
                wanted.add((struct, match.group(1)))
            else:
                problems.append(f"{struct}: cannot read the field '{field}'")
    allowed = [re.sub(r"^#\s*", "#", common.normalise(line)) for line in LAYOUT_DIRECTIVES]
    if preprocessor_lines(text) != allowed:
        problems.append(f"the preprocessor lines of the layout test are not {', '.join(LAYOUT_DIRECTIVES)}")
    project = read(PBXPROJ, rep, name)
    if project is not None and Path(LAYOUT_TEST).name in project:
        problems.append(f"the project names {Path(LAYOUT_TEST).name}: it must not leave it out of the target")
    for label, names in (("has no LAYOUT_SIZE row", set(structs) - set(sizes)),
                         ("has a LAYOUT_SIZE row and is not in the headers", set(sizes) - set(structs)),
                         ("has more than one LAYOUT_SIZE row", {s for s in sizes if sizes.count(s) > 1})):
        problems += [f"{struct} {label}" for struct in sorted(names)]
    for label, names in (("has no LAYOUT_FIELD row", wanted - set(fields)),
                         ("has a LAYOUT_FIELD row and is not in the headers", set(fields) - wanted),
                         ("has more than one LAYOUT_FIELD row", {f for f in fields if fields.count(f) > 1})):
        problems += [f"{struct}.{field} {label}" for struct, field in sorted(names)]
    rep.check(not problems and structs, f"{name} ({len(structs)} structs, {len(wanted)} fields)",
              "; ".join(problems) or "the headers declare no structs")


def build_settings(body):
    """The settings of a buildSettings block: KEY -> text, or a tuple for a list."""
    settings = {}
    for key, value in re.findall(r'^\s*("[^"\n]+"|[^\s=]+) = (\(.*?\)|[^;\n]*);', body, re.M | re.S):
        key = key.strip('"')
        if value.startswith("("):
            settings[key] = tuple(item.strip('"') for item in re.findall(r'"[^"]*"|[^\s,]+', value[1:-1]))
        else:
            settings[key] = value.strip('"')
    return settings


def project_configurations(text):
    """(kind, name) of each configuration list -> {configuration: settings}."""
    blocks = {identifier: (name, build_settings(body)) for identifier, body, name in re.findall(
        r"(\w{24}) /\* \w+ \*/ = \{\s*isa = XCBuildConfiguration;\s*buildSettings = \{(.*?)\n\t\t\t\};\s*name = (\w+);",
        text, re.S)}
    lists = {}
    for kind, name, members in re.findall(
            r'/\* Build configuration list for (\w+) "(\w+)" \*/ = \{\s*isa = XCConfigurationList;\s*buildConfigurations = \((.*?)\);',
            text, re.S):
        lists[(kind, name)] = dict(blocks[i] for i in re.findall(r"\b\w{24}\b", members) if i in blocks)
    return lists


def check_settings(rep):
    """The Debug difference of part 1, 5.4 is safe only while it stays in Debug."""
    name = "settings: the framework target has part 1, 5.4 in Release and Debug differs only for @testable (part 1, 5.4)"
    text, scheme = read(PBXPROJ, rep, name), read(SCHEME, rep, name)
    if text is None or scheme is None:
        return
    # A configuration with an xcconfig is not one this reading finds, so it fails below.
    lists = project_configurations(text)
    target = lists.get(("PBXNativeTarget", FRAMEWORK), {})
    project = lists.get(("PBXProject", FRAMEWORK), {})
    if not {"Debug", "Release"} <= set(target) or not {"Debug", "Release"} <= set(project):
        rep.check(False, name, "the project does not have Debug and Release for the framework target and itself")
        return
    problems = []
    release, debug = target["Release"], target["Debug"]
    effective = {**project["Release"], **release}
    for key, value in FRAMEWORK_SETTINGS.items():
        if effective.get(key) != value:
            problems.append(f"Release has {key} = {effective.get(key)}, part 1, 5.4 says {value}")
    conditional = sorted(key for key in {*release, *debug} if "[" in key)
    if conditional:
        problems.append(f"settings by condition cannot be compared: {', '.join(conditional)}")
    differing = {key for key in {*release, *debug} if release.get(key) != debug.get(key)}
    for key in sorted(differing - set(DEBUG_ONLY)):
        problems.append(f"{key} differs between Debug and Release")
    for key, value in DEBUG_ONLY.items():
        if debug.get(key) != value:
            problems.append(f"Debug has {key} = {debug.get(key)}, not {value}")
        if key not in FRAMEWORK_SETTINGS and key in release:
            problems.append(f"Release has {key}, which is for Debug")
    if not re.search(r'<ArchiveAction\s+buildConfiguration = "Release"', scheme):
        problems.append("the scheme does not archive Release")
    rep.check(not problems, name, "; ".join(problems))


def check_install_result(rep):
    """Every case of the library's result has a line of its own in the receiver."""
    name = f"install: every case of {INSTALL_ENUM} is mapped (part 1, 1.4)"
    source, receiver = read(INSTALL_RESULT, rep, name), read(RECEIVER, rep, name)
    if source is None or receiver is None:
        return
    cases = enum_cases(swift_code(source), INSTALL_ENUM)
    missing = [case for case in cases if not re.search(rf"\bcase \.{case}\s*:", swift_code(receiver))]
    rep.check(cases and not missing, f"{name} ({len(cases)} cases)",
              f"the receiver has no case for {', '.join(missing)}" if cases else "no cases were read")


# ---------------------------------------------------------------------------
# The capi's log lines (macOS part 2, 12.1 "ログ") and its runtime names (D-11)
# ---------------------------------------------------------------------------

# The lists of the unit test whose rules the capi's logs follow, each a Swift array of string literals,
# and its pattern of a log call. Every one must be read: a rule that went missing would pass everything.
LOG_RULE_LISTS = ("roots", "skippedFiles", "harmlessNames", "harmlessExpressions", "harmlessSuffixes",
                  "secretNameParts", "harmlessCalls", "secretNames")
LOG_CALL_START = re.compile(r"static var callStart: Regex<Substring> \{ /(.+)/ \}")
# Other ways to log, which the audit would not read (mac.md "ログ": os.Logger only).
OTHER_LOGS = re.compile(r"(?<![\w.])(?:NSLog|os_log|print|debugPrint|dump)\s*\(")


def swift_string_list(text, name):
    """The string literals of `static let <name> ... = [ ... ]`, or None when it cannot be read. Comments
    inside the array are skipped; a literal is read with its escapes."""
    match = re.search(rf"\bstatic let {name}\b[^=\n]*=\s*\[", text)
    if match is None:
        return None
    found, i = [], match.end()
    while i < len(text):
        if text[i] == "]":
            return found
        if text.startswith("//", i):
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
            continue
        if text[i] == '"':
            value, i = [], i + 1
            while i < len(text) and text[i] not in '"\n':
                if text[i] == "\\" and i + 1 < len(text):
                    value.append(text[i + 1])
                    i += 2
                    continue
                value.append(text[i])
                i += 1
            if i >= len(text) or text[i] != '"':
                return None
            found.append("".join(value))
        elif not text[i].isspace() and text[i] != ",":
            return None
        i += 1
    return None


def log_rules(text):
    """{list name: values, "callStart": its pattern} read from the unit test, and the problems."""
    rules, problems = {}, []
    for name in LOG_RULE_LISTS:
        values = swift_string_list(text, name)
        if values is None:
            problems.append(f"cannot read the list {name}")
        rules[name] = set(values or ())
    match = LOG_CALL_START.search(text)
    if match is None:
        problems.append("cannot read callStart")
    else:
        rules["callStart"] = match.group(1)
    if not problems:
        for name in LOG_RULE_LISTS:
            if name != "skippedFiles" and not rules[name]:
                problems.append(f"the list {name} is empty")
    return rules, problems


def log_interpolated(line):
    """The expressions inside \\(...) of a line, parentheses matched (LibraryLogAuditTests.interpolatedExpressions)."""
    found, index = [], 0
    while True:
        start = line.find("\\(", index)
        if start < 0:
            return found
        depth, cursor = 1, start + 2
        while cursor < len(line) and depth > 0:
            if line[cursor] == "(":
                depth += 1
            if line[cursor] == ")":
                depth -= 1
                if depth == 0:
                    break
            cursor += 1
        if depth != 0 or cursor >= len(line):
            index = start + 2
            continue
        found.append(line[start + 2:cursor])
        index = cursor + 1


def log_paren_balance(text):
    """Open parentheses minus closed ones outside string literals (LibraryLogAuditTests.parenBalance)."""
    depth, in_string, previous = 0, False, " "
    for char in text:
        if char == '"' and previous != "\\":
            in_string = not in_string
        if not in_string:
            if char == "(":
                depth += 1
            if char == ")":
                depth -= 1
        previous = char
    return depth


def log_interpolations(sources, call):
    """(root, file, line, expression) of every \\(...) inside a log call, followed across its continuation
    lines; a comment line is not a call (LibraryLogAuditTests.interpolations)."""
    found = []
    for name, root, lines in sources:
        in_call, depth = False, 0
        for number, line in enumerate(lines, 1):
            if not in_call:
                if line.strip(" \t").startswith("//"):
                    continue
                match = call.search(line)
                if match is None:
                    continue
                in_call = True
                depth = log_paren_balance(line[match.end() - 1:])
            else:
                depth += log_paren_balance(line)
            found += [(root, name, number, expression) for expression in log_interpolated(line)]
            if depth <= 0:
                in_call = False
    return found


def log_last_component(expression):
    parts = [part for part in expression.split(".") if part]
    return parts[-1] if parts else expression


def log_harmless(raw, rules):
    """LibraryLogAuditTests.isHarmless with the rules given."""
    expression = raw.strip(" \t")
    if expression.startswith("self."):
        expression = expression[5:]
    if "ClipboardLog." in expression:
        return True
    described = re.fullmatch(r"String\(describing: (.*)\)", expression)
    if described:
        return log_harmless(described.group(1), rules)
    # A choice between two literals logs one of the literals, whatever the condition reads.
    if re.fullmatch(r'.* \? "[^"]*" : "[^"]*"', expression):
        return True
    if any(call in expression for call in rules["harmlessCalls"]):
        return True
    left = expression.split("??")[0]
    if len(left) < len(expression):
        return log_harmless(left, rules)
    if expression in rules["harmlessExpressions"]:
        return True
    if any(expression.endswith(suffix) for suffix in rules["harmlessSuffixes"]):
        return True
    return log_last_component(expression) in rules["harmlessNames"]


def log_last_name(raw):
    """LibraryLogAuditTests.lastName."""
    expression = raw.strip(" \t")
    described = re.fullmatch(r"String\(describing: (.*)\)", expression)
    if described:
        expression = described.group(1)
    return log_last_component(expression.split("??")[0].strip(" \t"))


def log_problem(interpolation, rules):
    """Why an interpolation is not allowed, or None (LibraryLogAuditTests.problem)."""
    match = re.fullmatch(r"(.*), privacy: \.(public|private)", interpolation)
    if match is None:
        return "no privacy"
    expression = match.group(1)
    if match.group(2) == "private":
        name = log_last_name(expression)
        lowered = name.lower()
        secret = name in rules["secretNames"] or any(part in lowered for part in rules["secretNameParts"])
        return "a value that is never logged" if secret else None
    return None if log_harmless(expression, rules) else "public but not a count, a flag or a case name"


def log_sources(base, rules):
    """(file name, root, lines) of the Swift sources under each root of the rules."""
    found = []
    for root in sorted(rules["roots"]):
        for path in sorted((base / root).rglob("*.swift")) if (base / root).is_dir() else ():
            if path.name not in rules["skippedFiles"]:
                found.append((path.name, root, path.read_text(encoding="utf-8").split("\n")))
    return found


def check_logs(rep):
    """Part 2, 12.1 "ログ": the capi's log lines by the rules of the library's log audit, read from that
    test (its lists and its pattern of a call), with the capi's own call and what the table adds for the
    capi, each with its reason. Every root of the rules must contribute, above the floors."""
    audit = LOG_AUDIT
    name = f"logs: every value {FRAMEWORK} logs carries privacy and is a shape, or private and not a secret (12.1)"
    text = read(audit["rules"], rep, name)
    if text is None:
        return
    rules, problems = log_rules(text)
    for kind in ("names", "expressions", "calls", "secrets"):
        problems += [f"the table's {kind} '{value}' has no reason" for value, why in audit[kind].items() if not why]
    if problems:
        rep.check(False, name, f"{audit['rules']}: " + "; ".join(problems))
        return
    rules["harmlessNames"] |= set(audit["names"])
    rules["harmlessExpressions"] |= set(audit["expressions"])
    rules["harmlessCalls"] |= set(audit["calls"])
    rules["secretNames"] |= set(audit["secrets"])
    try:
        call = re.compile(f"(?:{rules['callStart']})|(?:{audit['call']})")
    except re.error as error:
        rep.check(False, name, f"the pattern of a call does not compile: {error}")
        return
    base = at(audit["sources"])
    sources = log_sources(base, rules)
    found = log_interpolations(sources, call)
    problems = [f"{root}/{file}:{line} {expression} ({why})"
                for root, file, line, expression in found if (why := log_problem(expression, rules))]
    for file, root, lines in sources:
        code = swift_code("\n".join(lines))
        problems += [f"{root}/{file}: logs with {match.group(0).rstrip('(').strip()}, which the audit does not read"
                     for match in OTHER_LOGS.finditer(code)]
    contributed = {root for root, _, _, _ in found}
    problems += [f"the root {root} contributed no logged value" for root in sorted(rules["roots"] - contributed)]
    files_floor, values_floor = audit["floors"]
    if len(sources) < files_floor:
        problems.append(f"found {len(sources)} source files, fewer than {files_floor}")
    if len(found) < values_floor:
        problems.append(f"found {len(found)} logged values, fewer than {values_floor}")
    rep.check(not problems, f"{name} ({len(sources)} files, {len(found)} values, rules of {Path(audit['rules']).name})",
              "; ".join(problems))


# @objc(Name) on a type, past the attributes and modifiers between them. On a method (a class func too) it
# names a selector, which belongs to its class and meets no other plug-in's.
OBJC_NAMED = re.compile(r"@objc\s*\(([^)]*)\)\s*(?:@\w+(?:\([^)]*\))?\s*|(?:public|internal|private|fileprivate|"
                        r"package|open|final|nonisolated)\s+)*(class|protocol|enum|actor)\b(?!\s+(?:func|var|let|subscript)\b)")
OBJC_CLASS = re.compile(r"^\s*@(?:interface|implementation)\b[^\n]*", re.M)
OBJC_SUFFIXES = (".h", ".m", ".mm")


def check_objc_names(rep):
    """D-11: no Objective-C runtime name is fixed, so two copies of the library in one process (another
    plug-in, the editor) cannot meet on a class name. A Swift class keeps the module in its runtime name
    unless @objc(Name) replaces it; a class written in Objective-C has a global name."""
    name = "objc: no type fixes its Objective-C runtime name (D-11)"
    problems, swift_files, objc_files = [], 0, 0
    for folder in OBJC_NAMES:
        paths = sorted(at(folder).rglob("*")) if at(folder).is_dir() else []
        swift = [path for path in paths if path.suffix == ".swift"]
        if not swift:
            problems.append(f"no Swift sources under {folder}")
        for path in swift:
            code = without_comments(path.read_text(encoding="utf-8"))
            for match in OBJC_NAMED.finditer(code):
                line = code.count("\n", 0, match.start()) + 1
                problems.append(f"{path.relative_to(ROOT)}:{line} names a {match.group(2)} @objc({match.group(1)})")
        objc = [path for path in paths if path.suffix in OBJC_SUFFIXES]
        for path in objc:
            code = common.strip_comments(path.read_text(encoding="utf-8"))
            problems += [f"{path.relative_to(ROOT)}: '{match.group(0).strip()}'" for match in OBJC_CLASS.finditer(code)]
        swift_files, objc_files = swift_files + len(swift), objc_files + len(objc)
    rep.check(not problems, f"{name} ({swift_files} Swift files, {objc_files} Objective-C files)", "; ".join(problems))


def exported_symbols(output):
    """architecture -> the names in nm output. A fat binary has a heading per
    architecture; any other has one section, named after nothing."""
    sections, current = {}, ""
    for line in output.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.endswith(":"):
            heading = re.search(r"\(for architecture (\w+)\):$", line)
            current = heading.group(1) if heading else ""
            # The heading alone is a section: an architecture that exports
            # nothing prints no line after it.
            if heading:
                sections.setdefault(current, set())
            continue
        sections.setdefault(current, set()).add(line.split()[-1])
    return sections


def thin_architecture(library):
    """The architecture in the Mach-O header of a binary with one, or None."""
    with open(library, "rb") as binary:
        header = binary.read(8)
    if header[:4] != MACH_O_MAGIC:
        return None
    return MACH_O_CPU_TYPES.get(int.from_bytes(header[4:8], "little"))


def check_symbols(library, nm, architectures, implemented, rep, debug=False):
    name = "symbols: the library exports the _ntk_* of 8.2 less what is not implemented yet, and nothing else (AP-15)"
    if debug:
        name += ", but for the Swift names of a Debug build"
    if library is None:
        rep.skip(name, "no --library (run after the build)")
        return
    if not Path(library).exists():
        rep.check(False, name, f"cannot read {library}")
        return
    tool = nm or shutil.which("nm")
    if tool is None:
        rep.check(False, name, "no nm (give --nm)")
        return
    if not Path(tool).exists():
        rep.check(False, name, f"cannot run {tool}")
        return
    try:
        # -arch all: without it, nm lists only the host's slice of a fat binary.
        finished = subprocess.run([tool, "-arch", "all", "-gU", str(library)], capture_output=True, text=True)
    except OSError as error:
        rep.check(False, name, f"cannot run {tool}: {error}")
        return
    if finished.returncode != 0:
        rep.check(False, name, f"{tool} failed: {finished.stderr.strip()}")
        return
    sections = exported_symbols(finished.stdout)
    wanted = {f"_{function}" for function in implemented}
    problems = [] if sections else ["nm listed nothing"]
    if architectures is not None:
        has = {thin_architecture(library) if a == "" else a for a in sections}
        if has != set(architectures.split(",")):
            problems.append(f"the library has the architectures {sorted(map(str, has))}, not {architectures}")
    for architecture, exported in sorted(sections.items()):
        where = f"{architecture}: " if architecture else ""
        if debug:
            exported = {symbol for symbol in exported if not symbol.startswith("_$s")}
        if exported - wanted:
            problems.append(f"{where}exported but not an implemented function of 8.2: {', '.join(sorted(exported - wanted))}")
        if wanted - exported:
            problems.append(f"{where}implemented but not exported: {', '.join(sorted(wanted - exported))}")
    rep.check(not problems, f"{name} ({len(wanted)} symbols, {len(sections)} architectures)", "; ".join(problems))


COPY_MARK = re.compile(r"^\s*//\s*(BEGIN|END)\b.*\bonly\b.*$", re.I)


# Stands for a newline inside a string literal when copy_lines compares: it keeps the string's own
# lines, blank or ending in spaces, apart from the normalising of the code's lines.
STRING_NEWLINE = "\x00"


def without_comments(text):
    """Swift text with its comments gone and its string literals kept (swift_lexed)."""
    return swift_lexed(text)[0]


def swift_lexed(text, mark_string_newlines=False):
    """Swift text with its comments gone and its string literals kept, and a problem (or None) when
    the text ends inside a block comment, a string literal or an interpolation.

    The text is read as Swift reads it: a block comment ends at the */ that
    closes its own /* however deep they nest; // and /* inside a string
    literal (single-line, multi-line between three quotes, or raw with #) are
    the string's; an interpolation \\( ... ) inside a string is code again, with strings of
    its own. The newlines of a block comment are kept, so the lines stay
    where they were. mark_string_newlines writes STRING_NEWLINE for a newline inside a string."""
    out, i, n = [], 0, len(text)
    opened = []  # where each open comment, string and interpolation started, for the problem
    # What is open: ("string", the closing delimiter, the escape that starts an
    # interpolation) or ("code", the depth of the parentheses of an
    # interpolation). The bottom is the file's code.
    stack = [("code", None)]
    while i < n:
        kind = stack[-1][0]
        if kind == "code":
            if text.startswith("//", i):
                end = text.find("\n", i)
                i = n if end < 0 else end
                continue
            if text.startswith("/*", i):
                start = i
                depth, i = 1, i + 2
                while i < n and depth:
                    if text.startswith("/*", i):
                        depth, i = depth + 1, i + 2
                    elif text.startswith("*/", i):
                        depth, i = depth - 1, i + 2
                    else:
                        if text[i] == "\n":
                            out.append("\n")
                        i += 1
                if depth:
                    line = text.count("\n", 0, start) + 1
                    return "".join(out), f"line {line}: a block comment does not close ({depth} open)"
                continue
            opening = re.compile(r'(#*)("""|")').match(text, i)
            if opening:
                hashes, quote = opening.group(1), opening.group(2)
                out.append(opening.group(0))
                stack.append(("string", quote + hashes, "\\" + hashes))
                opened.append(i)
                i = opening.end()
                continue
            char = text[i]
            if stack[-1][1] is not None:
                if char == "(":
                    stack[-1] = ("code", stack[-1][1] + 1)
                elif char == ")":
                    if stack[-1][1] == 0:
                        stack.pop()
                        opened.pop()
                        out.append(char)
                        i += 1
                        continue
                    stack[-1] = ("code", stack[-1][1] - 1)
            out.append(char)
            i += 1
            continue
        _, closing, escape = stack[-1]
        if text.startswith(closing, i):
            out.append(closing)
            stack.pop()
            opened.pop()
            i += len(closing)
        elif text.startswith(escape + "(", i):
            out.append(escape + "(")
            stack.append(("code", 0))
            opened.append(i)
            i += len(escape) + 1
        elif text.startswith(escape, i) and i + len(escape) < n:
            out.append(text[i:i + len(escape) + 1])
            i += len(escape) + 1
        else:
            out.append(STRING_NEWLINE if mark_string_newlines and text[i] == "\n" else text[i])
            i += 1
    if len(stack) > 1:
        line = text.count("\n", 0, opened[-1]) + 1
        what = "a string literal" if stack[-1][0] == "string" else "an interpolation"
        return "".join(out), f"line {line}: {what} does not close"
    return "".join(out), None


def copy_lines(text, problems=None, label=""):
    """The lines of code to compare: comments gone, and the code's blank lines and trailing spaces
    with them; a string literal's text exactly as written (its newlines are STRING_NEWLINE, so its
    blank lines and spaces stay). What swift_lexed reports goes to problems."""
    code, problem = swift_lexed(text, mark_string_newlines=True)
    if problem and problems is not None:
        problems.append(f"{label}: {problem}")
    return [line.rstrip() for line in code.split("\n") if line.strip()]


def marked_blocks(label, text, problems):
    """The text without the blocks marked // BEGIN <OS> only (<ID>) to
    // END <OS> only (<ID>), and the IDs of those blocks. A marker of another
    form, a block that does not close, or one inside another is a problem."""
    kept, ids, open_id = [], [], None
    for number, line in enumerate(text.splitlines(), 1):
        if not COPY_MARK.match(line):
            if open_id is None:
                kept.append(line)
            continue
        marker = re.fullmatch(rf"\s*// (BEGIN|END) {re.escape(OS)} only \(([\w-]+)\)\s*", line)
        if marker is None:
            problems.append(f"{label}:{number}: '{line.strip()}' is not // BEGIN {OS} only (ID) or // END {OS} only (ID)")
        elif marker.group(1) == "BEGIN" and open_id is None:
            open_id = marker.group(2)
        elif marker.group(1) == "END" and open_id == marker.group(2):
            ids.append(open_id)
            open_id = None
        else:
            problems.append(f"{label}:{number}: '{line.strip()}' does not close or open a block here")
    if open_id is not None:
        problems.append(f"{label}: the block {open_id} does not close")
    return "\n".join(kept), ids


def check_copy(require, rep):
    """The capi's copy of another OS's sources (macOS D-1): the same files,
    each the same code (comments aside) once the names are replaced, but for
    the blocks the table allows a file, marked and with their reason."""
    source, copy = COPY_OF["source"], COPY_OF["copy"]
    name = f"copy: {copy} is {source} with the names replaced (D-1)"
    originals = sorted(at(source).glob("*.swift")) if at(source).is_dir() else []
    if not originals:
        rep.check(False, name, f"cannot read {source}")
        return
    if not at(copy).is_dir():
        if require:
            rep.check(False, name, f"no {copy} and --require-complete was given")
        else:
            rep.skip(name, f"no {copy} yet (TB-2 writes it); --require-complete makes that a failure")
        return
    copies = {path.name: path for path in sorted(at(copy).glob("*.swift"))}
    problems, marked = [], 0
    for label, names in (("is not copied", {p.name for p in originals} - set(copies)),
                         ("is in the copy and not in the source", set(copies) - {p.name for p in originals})):
        problems += [f"{file} {label}" for file in sorted(names)]
    for file, (identifier, reason) in sorted(COPY_OF["allowed"].items()):
        if not reason or not re.fullmatch(r"[\w-]+", identifier):
            problems.append(f"the allowance of {file} has no ID or no reason")
    for original in originals:
        if original.name not in copies:
            continue
        wanted = original.read_text(encoding="utf-8")
        for old, new in COPY_OF["renames"]:
            wanted = wanted.replace(old, new)
        text, ids = marked_blocks(original.name, copies[original.name].read_text(encoding="utf-8"), problems)
        allowed = COPY_OF["allowed"].get(original.name, (None, None))[0]
        for identifier in ids:
            if identifier != allowed:
                problems.append(f"{original.name} has a block {identifier}, which the table does not allow it")
        marked += len(ids)
        a = copy_lines(wanted, problems, f"{source}/{original.name}")
        b = copy_lines(text, problems, f"{copy}/{original.name}")
        if a != b:
            first = next((index for index, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            got = b[first] if first < len(b) else "(the end)"
            problems.append(f"{original.name} differs from the source at '{got.strip().replace(STRING_NEWLINE, chr(92) + 'n')}'")
    rep.check(not problems, f"{name} ({len(copies)} files, {marked} marked blocks)", "; ".join(problems))


def parse_arguments(argv):
    """{option: value} for the options with a value, and the flags; None on a usage error."""
    with_value = {"--root", "--library", "--nm", "--architectures", "--clang"}
    flags = {"--design-only", "--require-compile", "--require-complete", "--debug-library"}
    parsed, rest = {}, list(argv)
    while rest:
        argument = rest.pop(0)
        if argument in with_value:
            if argument in parsed:
                print(f"{argument} given twice\n{USAGE}", file=sys.stderr)
                return None
            if not rest or rest[0].startswith("--"):
                print(f"{argument} needs a value\n{USAGE}", file=sys.stderr)
                return None
            parsed[argument] = rest.pop(0)
        elif argument in flags:
            parsed[argument] = True
        else:
            print(f"unknown argument {argument}\n{USAGE}", file=sys.stderr)
            return None
    for option in ("--nm", "--architectures", "--debug-library"):
        if option in parsed and "--library" not in parsed:
            print(f"{option} needs --library\n{USAGE}", file=sys.stderr)
            return None
    return parsed


def main(argv, profile=None):
    """profile: the table of the OS to check, the iOS one by default."""
    global ROOT
    if profile is not None:
        configure(profile)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parsed = parse_arguments(argv[1:])
    if parsed is None:
        return 2
    if "--root" in parsed:
        ROOT = Path(parsed["--root"]).resolve()
    library = parsed.get("--library")
    nm = parsed.get("--nm")
    design_only = parsed.get("--design-only", False)

    rep = Report(f"C ABI contract ({OS})")
    design = read(DESIGN, rep, "the C ABI design")
    readme = read(README, rep, "the plan") if README else None
    if design is None:
        return 0 if rep.dump() else 1
    appendix = appendix_headers(design)
    if not appendix:
        rep.check(False, "Appendix A", "no '### A.N `NativeToolkitC/X.h`' code blocks")
        return 0 if rep.dump() else 1
    expected = merged({h: declarations(code) for h, code in appendix.items()})

    texts = None
    if design_only:
        # Anywhere under the module, not only where 5.1 puts them: a header
        # written elsewhere must not leave this mode reading the appendix.
        present = sorted(str(p.relative_to(ROOT)) for p in at(CAPI).rglob("*.h"))
        rep.check(not present, "design only: no public header exists yet",
                  f"{', '.join(present)} exist; drop --design-only so they are checked")
    else:
        texts = {}
        for label in appendix:
            text = read(f"{INCLUDE}/{label}", rep, f"the public header {label}")
            if text is not None:
                texts[label] = text
        for path in sorted(at(INCLUDE).glob("*.h")):
            rep.check(path.name in appendix, f"the public header {path.name}", "Appendix A does not have it")
    headers = {h: declarations(t) for h, t in texts.items()} if texts is not None else None

    ops = common.c_functions_of_ops(design, OPS_C_COLUMN)
    reader = None
    if FUNCTIONS_TABLE == "header":
        declared_in = {h: set(declarations(code)["function"]) for h, code in appendix.items()}
        handles = set(expected["typedef"])
        def reader(text, found):
            return common.section_8_2_by_header(text, found, handles, declared_in)
    listed = common.check_functions(design, ops, expected, headers, rep, reader)
    if headers is None:
        rep.skip("signatures: the headers declare what Appendix A does", "--design-only")
    else:
        problems = [p for label, text in texts.items() for p in shape_problems(label, text)]
        problems += [p for label, text in texts.items() for p in against_appendix_problems(label, text, appendix)]
        common.check_signatures(expected, merged(headers), rep, problems)
    check_appendix_shape(appendix, rep)
    check_operations(design, expected, rep)
    check_swift(design, expected["function"], rep)
    if BEHAVIOURS == "kinds":
        check_behaviour_kinds(design, expected, listed, rep)
    else:
        check_behaviours(design, readme, expected, rep)
    values = merged(headers)["value"] if headers is not None else expected["value"]
    check_values(design, values, rep)
    check_cases(design, rep)
    values_by_os = {OS: values}
    for other in NUMBER_OSES:
        if other != OS:
            values_by_os[other] = other_os_values(other, rep)
    common.check_error_numbers(ROOT, values_by_os, rep, other_features=("android",), every_os=True)
    named = headers if headers is not None else {h: declarations(c) for h, c in appendix.items()}
    common.check_names(named, FEATURE_OF, COMMON_FUNCTIONS, rep,
                       "names: every function, type and constant follows the naming rules", HANDLE_NAMES)
    check_async_names(merged(named)["function"], rep)
    if CROSS_OS is not None:
        check_shared_names(texts if texts is not None else appendix, rep)
    if texts is not None:
        common.check_ascii(texts, rep, "the public headers")
        common.check_design_numbers(texts, rep, "the public headers")
    else:
        common.check_ascii(appendix, rep, "the headers of Appendix A")
    check_common(texts.get("Common.h") if texts is not None else appendix.get("Common.h"), rep)
    if COPY_OF is not None:
        check_copy(parsed.get("--require-complete", False), rep)
    if headers is None:
        for check in ("entries", "public", "csources", "modulemap", "compile", "layout", "settings", "install"):
            rep.skip(f"{check}: needs the headers and the capi's sources", "--design-only")
        for check, wanted in (("logs", LOG_AUDIT), ("objc", OBJC_NAMES)):
            if wanted is not None:
                rep.skip(f"{check}: needs the capi's sources", "--design-only")
    else:
        sources = capi_swift_code(rep, "entries and public: the capi's Swift sources")
        if sources is not None:
            check_entries(sources, merged(headers)["function"], rep)
            check_public(sources, rep)
        check_c_sources(texts, rep)
        present = sorted(path.name for path in at(INCLUDE).glob("*.h"))
        module_map = read(MODULE_MAP, rep, "modulemap: the module map")
        if module_map is not None:
            check_module_map(module_map, present, rep)
        check_compile(present, parsed.get("--clang"), parsed.get("--require-compile", False), rep)
        check_layout(merged(headers)["struct"], rep)
        check_settings(rep)
        check_install_result(rep)
        if LOG_AUDIT is not None:
            check_logs(rep)
        if OBJC_NAMES is not None:
            check_objc_names(rep)
    check_complete(parsed.get("--require-complete", False), rep)
    check_symbols(library, nm, parsed.get("--architectures"), listed - set(NOT_IMPLEMENTED_YET), rep,
                  parsed.get("--debug-library", False))
    return 0 if rep.dump() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
