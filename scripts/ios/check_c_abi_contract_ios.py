#!/usr/bin/env python3
"""Check the iOS C ABI: its public headers against the code and the tests.

What the C ABI declares is what the headers say. Both sides of every
comparison are read from source, never from a list kept here, so neither can
drift without the other noticing. A change of a declaration since the last
release is for check_api.py; no design document is read (2026-12-28, N31).

  headers     the headers of include/NativeToolkitC. A new one needs no entry
              here, but for its errors (cases).
  declarations  every line of the headers can be read, the preprocessor lines
              are those a header may have (an #if would hide a declaration
              from this reading), and a feature header includes Common.h in
              its two ways.
  tests       the tests of the C ABI use every function the headers declare.
              How well they test it is for a review.
  cases       every case of ClipboardError, ShareError, DialogError and
              NotificationError in the library's sources is named by one test
              of the C ABI, which holds each to its number: the compiler does
              not stop a case the receiver has not mapped. An error enumeration
              of the headers has its Swift one in ERRORS.
  numbers     the errors of the headers of the four OSes against the table
              of numbers they share, and no name in it that none of them
              declares. 0 to 5 are the same names in every feature, and a
              feature is asked for on an OS that has its header.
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
              the headers less NOT_IMPLEMENTED_YET and nothing else, in every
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

A file that cannot be read fails its check. Three checks run only when they
can, and say so: symbols needs a built library; compile needs Xcode, whose
absence --require-compile makes a failure, and a --clang that does not exist
always fails; complete needs --require-complete. An argument this script does
not know is a usage error, so a misspelt option cannot turn a check into a SKIP.

Not checked here: what the distributable has besides (scripts/ios/check_ios_dist.py),
and the names of the four OSes against each other (scripts/common/check_c_names.py).

What every OS checks the same way lives in c_abi_contract_common.py.

Usage:
    python3 scripts/ios/check_c_abi_contract_ios.py [--root <tree>]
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
from c_abi_contract_common import Report, declarations, merged

ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------
# What every OS this checker serves reads the same way
# ---------------------------------------------------------------------------

COMMON_FUNCTIONS = re.compile(r"^ntk_(version|last_system_code|string_\w+|bytes_\w+|string_list_\w+)$")
# The architectures of the thin binaries --architectures can be asked about:
# nm prints no heading for one, so its Mach-O header names it.
MACH_O_MAGIC = b"\xcf\xfa\xed\xfe"
MACH_O_CPU_TYPES = {0x0100000C: "arm64", 0x01000007: "x86_64"}
# How each language compiles the headers (12.3). -pedantic is what makes -std=c99
# mean something to clang.
HEADER_LANGUAGES = (("C99", "c", "-std=c99"), ("C11", "c", "-std=c11"),
                    ("C++", "c++", "-std=c++11"), ("Objective-C", "objective-c", "-std=gnu11"))
HEADER_WARNINGS = ("-Wall", "-Wextra", "-Werror", "-pedantic")
# The OSes whose headers share the table of numbers, and the folder of the
# public headers of each. Each run compares its own errors and those of every
# other OS here, so that a name of the table none of them declares is stale
# whichever OS runs.
NUMBER_OSES = {
    "iOS": "ios/IosLibraryCApi/include/NativeToolkitC",
    "Android": "android/android_library_capi/src/main/cpp/include/NativeToolkitC",
    "macOS": "mac/MacLibraryCApi/include/NativeToolkitC",
    "Windows": "windows/WindowsLibraryCApi/include/NativeToolkitC",
}
WINDOWS_INCLUDE = NUMBER_OSES["Windows"]
WINDOWS_COMMON = f"{WINDOWS_INCLUDE}/Common.h"
ANDROID_INCLUDE = NUMBER_OSES["Android"]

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
    "CAPI": _IOS_CAPI,
    "FRAMEWORK": "IosLibraryCApi",
    "INCLUDE": NUMBER_OSES["iOS"],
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
    # The tests of the C ABI, which name every function and every error.
    "TESTS": "ios/IosLibraryCApiTests",
    # The Swift enumeration each error enumeration of the headers is mapped from, and the source declaring it.
    "ERRORS": {
        "NTK_DIALOG_ERROR_": ("DialogError", "ios/IosLibrary/IosLibrary/Dialog/Domain/Model/DialogError.swift"),
        "NTK_NOTIFICATION_ERROR_": ("NotificationError", "ios/IosLibrary/IosLibrary/Notification/Domain/Model/NotificationError.swift"),
        "NTK_CLIPBOARD_ERROR_": ("ClipboardError", "ios/IosLibrary/IosLibrary/Clipboard/Domain/Model/ClipboardError.swift"),
        "NTK_SHARE_ERROR_": ("ShareError", "ios/IosLibrary/IosLibrary/Share/Domain/Model/ShareError.swift"),
    },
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
    globals()["USAGE"] = (f"usage: {profile['SCRIPT']} [--root <tree>] "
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
# Reading Swift
# ---------------------------------------------------------------------------

def swift_code(text):
    """The text with comments and string literals gone: a brace in a default
    value would throw the counting off, and a declaration in a comment is not
    one."""
    return common.code_only(text)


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


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------

def functions_and_tables(code):
    """The body of every function in Swift code that is swift_code already, and every table (let name = [...], its type
    with it) that the code names again. Which of two things of one name the code means, it does not know."""
    starts = [(match.start(), code.find("{", match.end()), "{}") for match in re.finditer(r"\bfunc\s+\w+", code)]
    starts += [(match.start(), match.end() - 1, "[]") for match in re.finditer(r"\blet\s+(\w+)[^=\n]*=\s*\[", code)
               if len(re.findall(rf"\b{match.group(1)}\b", code)) > 1]
    for begin, start, (opening, closing) in starts:
        depth = 0
        for index in range(start, len(code) if start >= 0 else start):
            depth += {opening: 1, closing: -1}.get(code[index], 0)
            if depth == 0:
                yield code[begin:index]
                break


def check_cases(values, rep):
    """The Swift enumerations are not @frozen from another module, so the compiler does not stop a case the receiver has
    not mapped. A test of the C ABI holds each case to its number; this holds that test to the cases."""
    name = "cases: one test of the C ABI names every case of each Swift error"
    problems, compared = [], 0
    for prefix in sorted({constant[:constant.index("_ERROR_")] + "_ERROR_" for constant in values if "_ERROR_" in constant}):
        if prefix not in ERRORS:
            problems.append(f"ERRORS of {SCRIPT} does not say which Swift enumeration {prefix}* is mapped from")
    tests = [body for path in sorted(at(TESTS).rglob("*.swift")) for body in functions_and_tables(swift_code(path.read_text(encoding="utf-8")))]
    for enumeration, path in ERRORS.values():
        source = read(path, rep, name)
        if source is None:
            continue
        cases = enum_cases(swift_code(source), enumeration)
        if not cases:
            problems.append(f"{path} declares no cases of {enumeration}")
            continue
        named = [{case for case in cases if re.search(rf"\.{case}\b", body)} for body in tests if re.search(rf"\b{enumeration}\b", body)]
        missing = set(cases) - max(named, key=len, default=set())
        if missing:
            problems.append(f"no test under {TESTS} names every case of {enumeration}; the nearest lacks .{', .'.join(sorted(missing))}")
        compared += len(cases)
    rep.check(not problems and compared > 0, f"{name} ({compared} cases)", "; ".join(problems) or "nothing was compared")


def check_shared_names(own, rep):
    """own: this OS's headers, {name: text}. Every other OS of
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
        completes = common.takes_callback(signature) and not common.is_listener(function, signature)
        if function.endswith("_async") != completes:
            problems.append(f"{function} {'takes' if completes else 'does not take'} a completion")
    rep.check(not problems and functions, name, "; ".join(problems) or "nothing was read")


def preprocessor_lines(text):
    return [line for _, _, line in common.directive_lines(common.strip_comments(text))]


def include_problems(label, text):
    """The feature header includes Common.h the way of part 1, 5.2, once, and nothing else."""
    lines = preprocessor_lines(text)
    size = len(COMMON_INCLUDE)
    found = sum(1 for index in range(len(lines) - size + 1) if tuple(lines[index:index + size]) == COMMON_INCLUDE)
    problems = []
    if found != 1 or lines.count(COMMON_INCLUDE[3]) != 1:
        problems.append(f"{label} does not include Common.h in the form of part 1, 5.2")
    # What a header needs of the system comes with Common.h: another include would be the caller's to have.
    others = [line for line in lines if re.match(r"#\s*(?:include|import)\b", line) and line not in COMMON_INCLUDE]
    if others or found == 1 and lines.count(COMMON_INCLUDE[1]) != 1:
        problems.append(f"{label} includes {', '.join(others) or COMMON_INCLUDE[1] + ' twice'} besides Common.h in that form")
    return problems


def shape_problems(label, text):
    """What is wrong with the preprocessor lines of a public header."""
    blocks = (COMMON_INCLUDE,) if label != "Common.h" else ()
    problems = common.directive_problems(label, text, blocks)
    return problems + (include_problems(label, text) if label != "Common.h" else [])


def check_common(own, rep):
    """own: this OS's Common.h."""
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
    name = "symbols: the library exports the functions of the headers less what is not implemented yet, and nothing else"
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
            problems.append(f"{where}exported but not an implemented function of the headers: {', '.join(sorted(exported - wanted))}")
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


def check_copy(rep):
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
        rep.check(False, name, f"cannot read {copy}")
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
    flags = {"--require-compile", "--require-complete", "--debug-library"}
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

    rep = Report(f"C ABI contract ({OS})")
    texts = common.public_headers(ROOT, INCLUDE, rep)
    headers = {label: declarations(text) for label, text in texts.items()}
    declared = merged(headers)
    common.check_declarations(texts, rep, shape_problems)
    common.check_tested(ROOT, declared["function"], TESTS, rep)
    check_cases(declared["value"], rep)
    others = {other: {path.name: path.read_text(encoding="utf-8") for path in sorted(at(folder).glob("*.h"))}
              for other, folder in NUMBER_OSES.items() if other != OS}
    common.check_error_numbers(ROOT, {OS: texts, **others}, rep, other_features=("android",), every_os=True)
    common.check_names(headers, common.features(texts), COMMON_FUNCTIONS, rep,
                       "names: every function, type and constant follows the naming rules", HANDLE_NAMES)
    check_async_names(declared["function"], rep)
    if CROSS_OS is not None:
        check_shared_names(texts, rep)
    common.check_ascii(texts, rep, "the public headers")
    common.check_design_numbers(texts, rep, "the public headers")
    check_common(texts.get("Common.h"), rep)
    if COPY_OF is not None:
        check_copy(rep)
    sources = capi_swift_code(rep, "entries and public: the capi's Swift sources")
    if sources is not None:
        check_entries(sources, declared["function"], rep)
        check_public(sources, rep)
    check_c_sources(texts, rep)
    module_map = read(MODULE_MAP, rep, "modulemap: the module map")
    if module_map is not None:
        check_module_map(module_map, sorted(texts), rep)
    check_compile(sorted(texts), parsed.get("--clang"), parsed.get("--require-compile", False), rep)
    check_layout(declared["struct"], rep)
    check_settings(rep)
    check_install_result(rep)
    if LOG_AUDIT is not None:
        check_logs(rep)
    if OBJC_NAMES is not None:
        check_objc_names(rep)
    check_complete(parsed.get("--require-complete", False), rep)
    check_symbols(library, nm, parsed.get("--architectures"), set(declared["function"]) - set(NOT_IMPLEMENTED_YET), rep,
                  parsed.get("--debug-library", False))
    return 0 if rep.dump() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
