#!/usr/bin/env python3
"""Check the Android C ABI: its public headers against the code and the tests.

What the C ABI declares is what the headers say. Both sides of every
comparison are read from source, never from a list kept here, so neither can
drift without the other noticing. A change of a declaration since the last
release is for check_api.py; no design document is read (2026-12-28, N31).

  headers     the headers of include/NativeToolkitC. A new one needs no entry here.
  declarations  every line of the headers can be read, and no preprocessor
              line a header may not have (an #if would hide a declaration
              from this reading).
  tests       the tests of the C ABI (android_library_capi_test) use every
              function the headers declare. How well is for a review.
  errors      the numbers the bridges write in Kotlin (<Feature>Bridge.kt and
              Errors.kt) are those of the headers, every error of a header has
              its constant, and ShareBridge maps every ShareDomainError. The
              other enumerations are mapped by a `when` the compiler holds to
              every entry.
  numbers     the errors of the headers against the table of numbers the OSes
              share. 0 to 5 are the same names in every feature. Android.h is
              not in the table.
  names       every function, type and constant follows the naming rules.
  ascii       the public headers are ASCII only.
  design numbers  no design number (OP-13, N-7) in the public headers' comments
                  (agent-rules/coding-rules/common.md; UTF-8 is not one).
  common      the Android Common.h against the Windows one (part 1, 5.2).
  symbols     after a build, the ntk_* symbols libntk.so exports are the
              functions of the headers, with JNI_OnLoad and nothing else.

A file that cannot be read fails its check. symbols runs only when asked, and
says so: it needs a built library. An argument this script does not know is a
usage error, so a misspelt option cannot turn a check into a SKIP.

What every OS checks the same way lives in c_abi_contract_common.py.

Usage:
    python3 scripts/android/check_c_abi_contract_android.py [--root <tree>]
                                                    [--library <libntk.so> [--nm <llvm-nm>]]

--root aims every path at another copy of the repository, which is how the
self-test breaks one thing at a time without editing the real one.

Exit status is 1 when any check fails.
"""

import glob
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / folder) for folder in ('android', 'common')]  # this folder and the shared ones (scripts/README.md)
import c_abi_contract_common as common
from c_abi_contract_common import Report, declarations, merged

ROOT = Path(__file__).resolve().parents[2]

KOTLIN = "android/android_library/src/main/java"
# The Kotlin half of the C ABI, which writes the numbers of the errors itself.
BRIDGES = "android/android_library_capi/src/main/java/com/jonghyunkim/nativetoolkit/capi/jni"
TESTS = "android/android_library_capi_test/src"
INCLUDE = "android/android_library_capi/src/main/cpp/include/NativeToolkitC"
WINDOWS_COMMON = "windows/WindowsLibraryCApi/include/NativeToolkitC/Common.h"
# The NDK the build is pinned to (part 1, AC-12). Preferred when several are installed.
NDK_VERSION = "30.0.16248370"

COMMON_FUNCTIONS = re.compile(r"^ntk_(version|last_system_code|string_\w+|bytes_\w+|string_list_\w+)$")
USAGE = ("usage: check_c_abi_contract_android.py [--root <tree>] "
         "[--library <libntk.so> [--nm <llvm-nm>]]")


def at(fragment):
    return ROOT / fragment


def read(fragment, rep, check_name):
    return common.read(ROOT, fragment, rep, check_name)


def find_ndk_tool(name, given=None, search_path=True):
    """A tool of the NDK's LLVM (clang, llvm-nm), or None. An explicit path is
    returned as given, for the caller to fail on if it does not exist. Without
    one: PATH (unless search_path is false, for a tool whose host build would
    not do, such as clang without the Android sysroot), then ANDROID_NDK_HOME /
    ANDROID_NDK_ROOT, then the SDK's ndk/ folder, preferring the pinned NDK."""
    if given:
        return given
    found = shutil.which(name) if search_path else None
    if found:
        return found
    roots = [os.environ.get("ANDROID_NDK_HOME"), os.environ.get("ANDROID_NDK_ROOT")]
    sdk = os.environ.get("ANDROID_HOME") or os.path.expanduser("~/Library/Android/sdk")
    roots += [f"{sdk}/ndk/{NDK_VERSION}"] + sorted(glob.glob(f"{sdk}/ndk/*"), reverse=True)
    for home in roots:
        if home:
            matches = sorted(glob.glob(f"{home}/toolchains/llvm/prebuilt/*/bin/{name}"))
            if matches:
                return matches[-1]
    return None


# ---------------------------------------------------------------------------
# Reading the Kotlin sources
# ---------------------------------------------------------------------------

def kotlin_sources():
    """path -> text with comments removed: a declaration in a comment is not one."""
    return {path: common.strip_comments(path.read_text(encoding="utf-8"))
            for path in sorted(at(KOTLIN).rglob("*.kt"))}


def kotlin_numbers(file, rep, check_name):
    """NAME -> number of the constants of a file of the bridges, or None and a failure. A constant that is neither a
    number nor a text is None in it: this does not compute."""
    text = read(f"{BRIDGES}/{file}", rep, check_name)
    if text is None:
        return None
    written = re.findall(r"\bconst val ([A-Z][A-Z0-9_]*)[^=\n]*=\s*([^\n;]*)", common.code_only(text))
    return {name: int(value) if value.strip().isdecimal() else None for name, value in written if value.strip() != '""'}


def kotlin_declarations(sources, name):
    """(text, index) of every class, object or interface declared as name."""
    pattern = re.compile(r"^[ \t]*(?:[a-z]+\s+)*(?:class|object|interface)\s+" + re.escape(name) + r"\b", re.M)
    return [(text, match.start()) for text in sources.values() for match in pattern.finditer(text)]


def members(text, start):
    """The text at the top level of the body of the declaration at start: the
    members of that type, with every nested body (functions, nested types)
    removed."""
    index, parens = start, 0
    while index < len(text):
        char = text[index]
        if char == "(":
            parens += 1
        elif char == ")":
            parens -= 1
        elif char == "{" and parens == 0:
            break
        elif char == "\n" and parens == 0 and re.match(r"\s*(?:[a-z]+\s+)*(?:class|object|interface|fun|val)\b",
                                                         text[index + 1:]):
            return ""                     # a declaration without a body
        index += 1
    depth, kept = 0, []
    for char in text[index:]:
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


def kotlin_order(sources, name, problems):
    """The entries of an enum class, or the subclasses of a sealed class
    declared in its file, in declaration order."""
    found = kotlin_declarations(sources, name)
    if len(found) != 1:
        problems.append(f"{len(found)} Kotlin types are named {name}")
        return None
    text, start = found[0]
    body = members(text, start)
    if re.search(r"\benum\s+class\s+" + re.escape(name) + r"\b", text):
        # The entries end at the first ; outside parentheses; each is a name,
        # perhaps with arguments over several lines.
        entries, depth, current = [], 0, []
        for char in body:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            if depth == 0 and char in ",;":
                entries.append("".join(current))
                current = []
                if char == ";":
                    break
                continue
            current.append(char)
        else:
            entries.append("".join(current))
        return [m.group(1) for entry in entries for m in [re.match(r"\s*([A-Z][A-Z0-9_]*)\b", entry)] if m]
    pattern = r"\b(?:data\s+)?(?:class|object)\s+(\w+)\b[^{};]*?:\s*" + re.escape(name) + r"\(\)"
    return re.findall(pattern, text, re.S)


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------

def check_errors(values, sources, rep):
    name = "errors: the bridges write the numbers of the headers"
    problems, compared = [], 0
    shared = dict(kotlin_numbers("Errors.kt", rep, name) or {})
    if shared != {error: number for number, error in enumerate(common.SHARED_ERRORS)}:
        problems.append(f"Errors.kt has {shared}, not {', '.join(common.SHARED_ERRORS)} as 0 to {len(common.SHARED_ERRORS) - 1}")
    prefixes = sorted({constant[:constant.index("_ERROR_")] + "_ERROR_" for constant in values if "_ERROR_" in constant} - {"NTK_ANDROID_ERROR_"})
    for prefix in prefixes:
        file = f"{prefix.split('_')[1].capitalize()}Bridge.kt"
        own = kotlin_numbers(file, rep, name)
        if own is None:
            continue
        for constant, number in sorted(values.items()):
            if not constant.startswith(prefix):
                continue
            error = constant[len(prefix):]
            written = own.get(error, shared.get(error))
            if written != number:
                has = f"{error} = {written}" if written is not None else f"{error}, which is no plain number" if error in own else f"no {error}"
                problems.append(f"{constant} = {number}, and {file} has {has}")
            compared += 1
    rep.check(not problems and compared > 0, f"{name} ({compared} errors)", "; ".join(problems) or "nothing was compared")

    name = "errors: ShareBridge maps every ShareDomainError"
    problems = []
    cases = kotlin_order(sources, "ShareDomainError", problems)
    bridge = read(f"{BRIDGES}/ShareBridge.kt", rep, name)
    if bridge is None:
        return
    mapped = set(re.findall(r"\bis\s+ShareDomainError\.(\w+)\s*->", common.code_only(bridge)))
    problems += [f"{case} is not mapped, and comes out as UNKNOWN" for case in cases or () if case not in mapped]
    rep.check(not problems and cases, f"{name} ({len(cases or ())} errors)", "; ".join(problems) or "ShareDomainError declares nothing this check could read")


def check_common(android_common, rep):
    name = "common: the Android Common.h shares the Windows declarations (part 1, 5.2)"
    windows = read(WINDOWS_COMMON, rep, name)
    if windows is None:
        return
    if android_common is None:
        rep.check(False, name, "no Android Common.h")
        return
    problems = common.common_header_problems({"Windows": windows, "Android": android_common})
    rep.check(not problems, name, "; ".join(problems))


def exported_symbols(output):
    """The names in llvm-nm output, without symbol versions (name@@VERSION)."""
    names = set()
    for line in output.splitlines():
        line = line.strip()
        if not line or line.endswith(":"):
            continue                      # a blank line or a file heading
        names.add(line.split()[-1].split("@")[0])
    return names


def check_symbols(library, nm, listed, rep):
    name = "symbols: libntk.so exports the functions of the headers and JNI_OnLoad only"
    if library is None:
        rep.skip(name, "no --library (run after the build)")
        return
    if not Path(library).exists():
        rep.check(False, name, f"cannot read {library}")
        return
    tool = find_ndk_tool("llvm-nm", nm)
    if tool is None:
        rep.check(False, name, "no llvm-nm (give --nm or set ANDROID_NDK_HOME)")
        return
    if not Path(tool).exists():
        rep.check(False, name, f"cannot run {tool}")
        return
    try:
        finished = subprocess.run([tool, "-D", "--defined-only", str(library)], capture_output=True, text=True)
    except OSError as error:
        rep.check(False, name, f"cannot run {tool}: {error}")
        return
    if finished.returncode != 0:
        rep.check(False, name, f"{tool} failed: {finished.stderr.strip()}")
        return
    exported = exported_symbols(finished.stdout)
    wanted = set(listed) | {"JNI_OnLoad"}
    problems = []
    if exported - wanted:
        problems.append(f"exported but not in the headers: {', '.join(sorted(exported - wanted))}")
    if wanted - exported:
        problems.append(f"in the headers but not exported: {', '.join(sorted(wanted - exported))}")
    rep.check(not problems, f"{name} ({len(exported)} symbols)", "; ".join(problems))


def parse_arguments(argv):
    """{option: value} for the options; None on a usage error."""
    with_value = {"--root", "--library", "--nm"}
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
        else:
            print(f"unknown argument {argument}\n{USAGE}", file=sys.stderr)
            return None
    return parsed


def main(argv):
    global ROOT
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parsed = parse_arguments(argv[1:])
    if parsed is None:
        return 2
    if "--root" in parsed:
        ROOT = Path(parsed["--root"]).resolve()
    library = parsed.get("--library")
    nm = parsed.get("--nm")

    rep = Report("C ABI contract (Android)")
    if not at(KOTLIN).is_dir():
        rep.check(False, "the Kotlin sources", f"cannot read {KOTLIN}")
    texts = common.public_headers(ROOT, INCLUDE, rep)
    headers = {label: declarations(text) for label, text in texts.items()}
    declared = merged(headers)
    common.check_declarations(texts, rep)
    common.check_tested(ROOT, declared["function"], TESTS, rep)
    check_errors(declared["value"], kotlin_sources(), rep)
    common.check_error_numbers(ROOT, {"Android": texts}, rep, other_features=("android",))
    common.check_names(headers, common.features(texts), COMMON_FUNCTIONS, rep,
                       "names: every function, type and constant follows the naming rules")
    common.check_ascii(texts, rep, "the public headers")
    common.check_design_numbers(texts, rep, "the public headers")
    check_common(texts.get("Common.h"), rep)
    check_symbols(library, nm, declared["function"], rep)
    return 0 if rep.dump() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
