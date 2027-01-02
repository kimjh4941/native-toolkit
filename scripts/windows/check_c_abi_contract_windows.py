#!/usr/bin/env python3
"""Check the Windows C ABI: its public headers against the code and the tests.

What the C ABI declares is what the headers say. Both sides of every
comparison are read from source, never from a list kept here, so neither can
drift without the other noticing. A change of a declaration since the last
release is for check_api.py; no design document is read (2026-12-28, N31).

  headers     the headers of include/NativeToolkitC. A new one needs no entry
              here, but for its enumerations (values).
  declarations  every line of the headers can be read, and no preprocessor
              line a header may not have (an #if would hide a declaration
              from this reading).
  functions   the .def exports the functions of the headers and nothing else.
  tests       the tests of the C ABI use every function the headers declare.
              How well they test it is for a review.
  values      every enumeration of the C ABI against the C++ enum class it
              mirrors (MIRRORS).
  numbers     the errors of the headers against the table of numbers the OSes
              share. 0 to 5 are the same names in every feature.
  names       every function, type and constant follows the naming rules.
  ascii       the public headers are ASCII only.
  design numbers  no design number (OP-13, N-7) in the public headers' comments
                  (agent-rules/coding-rules/common.md; UTF-8 is not one).

A file that cannot be read fails its check: a check that skips because its
subject is missing reports agreement it never checked.

What every OS checks the same way lives in c_abi_contract_common.py; this file
keeps what only Windows has, the .def and the C++ API the C ABI mirrors.

Usage:
    python3 scripts/windows/check_c_abi_contract_windows.py [--root <tree>]

--root aims every path at another copy of the repository, which is how the
self-test breaks one thing at a time without editing the real one.

Exit status is 1 when any check fails.
"""

import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / folder) for folder in ('windows', 'common')]  # this folder and the shared ones (scripts/README.md)
import c_abi_contract_common as common
from c_abi_contract_common import Report, declarations, merged

ROOT = Path(__file__).resolve().parents[2]

DEF = "windows/WindowsLibraryCApi/WindowsLibraryCApi.def"
INCLUDE = "windows/WindowsLibraryCApi/include/NativeToolkitC"
CPP_INCLUDE = "windows/WindowsLibrary/include/NativeToolkit"
TESTS = "windows/WindowsLibraryCApiTest"
# Which C++ enum class each C enumeration mirrors. The C value is the C++
# declaration order, so the two must agree name for name.
MIRRORS = {
    "NTK_DIALOG_ERROR_": ("Error.h", "DialogError"),
    "NTK_NOTIFICATION_ERROR_": ("Error.h", "NotificationError"),
    "NTK_CLIPBOARD_ERROR_": ("Error.h", "ClipboardError"),
    "NTK_DIALOG_ALERT_BUTTONS_": ("Dialog.h", "AlertButtons"),
    "NTK_DIALOG_ALERT_ICON_": ("Dialog.h", "AlertIcon"),
    "NTK_DIALOG_ALERT_DEFAULT_BUTTON_": ("Dialog.h", "AlertDefaultButton"),
    "NTK_DIALOG_ALERT_RESULT_": ("Dialog.h", "AlertResult"),
    "NTK_NOTIFICATION_SETTING_": ("Notification.h", "NotificationSetting"),
    "NTK_NOTIFICATION_SCENARIO_": ("Notification.h", "Scenario"),
    "NTK_NOTIFICATION_AUDIO_KIND_": ("Notification.h", "AudioKind"),
    "NTK_NOTIFICATION_DURATION_": ("Notification.h", "Duration"),
    "NTK_NOTIFICATION_LOGO_CROP_": ("Notification.h", "LogoCrop"),
}
# C enumerations with no C++ enum class to mirror. Every entry needs a reason:
# this is the one place the check can be silenced.
NOT_MIRRORED = {
    # The copy flags are bits; C++ has WriteOptions, a struct of two bools.
    # Checked below as bits instead.
    "NTK_CLIPBOARD_WRITE_",
}
COMMON_FUNCTIONS = re.compile(r"^ntk_(version|last_system_code|string_\w+|bytes_\w+|string_list_\w+)$")


def at(fragment):
    return ROOT / fragment


def read(fragment, rep, check_name):
    """The file's text, or None and a failure of the check that needed it."""
    return common.read(ROOT, fragment, rep, check_name)


# ---------------------------------------------------------------------------
# Reading the C++ enum classes
# ---------------------------------------------------------------------------

def cpp_enum(text, name):
    """name -> value of an enum class, counting implicit values in order."""
    body = re.search(r"enum class\s+" + re.escape(name) + r"\b[^{]*\{(.*?)\};", text, re.S)
    if not body:
        return None
    members, next_value = {}, 0
    for item in re.sub(r"\[\[.*?\]\]", "", common.strip_comments(body.group(1)), flags=re.S).split(","):
        match = re.match(r"\s*(\w+)\s*(?:=\s*(\d+))?\s*$", item)
        if not match:
            continue
        value = int(match.group(2)) if match.group(2) else next_value
        members[match.group(1)] = value
        next_value = value + 1
    return members


def flatten(name):
    return name.replace("_", "").lower()


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------

def check_functions(functions, rep):
    name = "functions: the .def exports the functions of the headers"
    text = read(DEF, rep, name)
    if text is None:
        return
    lines = [line.strip() for line in text.splitlines()]
    exported = [line for line in lines if line and not line.startswith((";", "LIBRARY", "EXPORTS"))]
    problems = [f"the .def names {function} twice" for function in sorted({f for f in exported if exported.count(f) > 1})]
    problems += [f"the .def but not the headers: {function}" for function in sorted(set(exported) - set(functions))]
    problems += [f"the headers but not the .def: {function}" for function in sorted(set(functions) - set(exported))]
    rep.check(not problems and exported, f"{name} ({len(exported)} functions)", "; ".join(problems) or "the .def exports nothing")


def check_values(values, rep):
    # Every C enumeration against the C++ enum class it mirrors.
    name = "values: every C enumeration matches its C++ enum class"
    cpp_texts = {}
    for label in sorted({header for header, _ in MIRRORS.values()}):
        text = read(f"{CPP_INCLUDE}/{label}", rep, name)
        if text is None:
            return
        cpp_texts[label] = text
    problems, compared = [], 0
    prefixes = {prefix for prefix in MIRRORS} | NOT_MIRRORED
    for constant in values:
        if not any(constant.startswith(p) for p in prefixes):
            problems.append(f"{constant} belongs to no enumeration this check knows")
    for prefix, (header, enum) in sorted(MIRRORS.items()):
        mine = {k[len(prefix):]: v for k, v in values.items() if k.startswith(prefix)}
        theirs = cpp_enum(cpp_texts[header], enum)
        if not mine or theirs is None:
            problems.append(f"{prefix}* or {enum} could not be read")
            continue
        compared += 1
        theirs_flat = {flatten(k): v for k, v in theirs.items()}
        for member, value in mine.items():
            flat = flatten(member)
            if flat not in theirs_flat:
                problems.append(f"{prefix}{member} has no {enum} counterpart")
            elif theirs_flat[flat] != value:
                problems.append(f"{prefix}{member}={value} but {enum} says {theirs_flat[flat]}")
        for member in theirs_flat:
            if member not in {flatten(m) for m in mine}:
                problems.append(f"{enum} has {member}, which the C ABI lacks")
    rep.check(not problems and compared > 0, f"{name} ({compared} enumerations)", "; ".join(problems))

    # The copy flags are bits of the two WriteOptions fields.
    flags = {k: v for k, v in values.items() if k.startswith("NTK_CLIPBOARD_WRITE_")}
    rep.check(flags == {"NTK_CLIPBOARD_WRITE_DEFAULT": 0, "NTK_CLIPBOARD_WRITE_EXCLUDE_HISTORY": 1,
                        "NTK_CLIPBOARD_WRITE_EXCLUDE_ROAMING": 2, "NTK_CLIPBOARD_WRITE_SENSITIVE": 3},
              "values: the copy flags are the two WriteOptions bits and both", str(flags))


def main(argv):
    global ROOT
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    arguments = list(argv[1:])
    if "--root" in arguments:
        index = arguments.index("--root")
        ROOT = Path(arguments[index + 1]).resolve()
        del arguments[index:index + 2]

    rep = Report("C ABI contract (Windows)")
    texts = common.public_headers(ROOT, INCLUDE, rep)
    headers = {label: declarations(text) for label, text in texts.items()}
    declared = merged(headers)
    common.check_declarations(texts, rep)
    check_functions(declared["function"], rep)
    common.check_tested(ROOT, declared["function"], TESTS, rep)
    check_values(declared["value"], rep)
    common.check_error_numbers(ROOT, {"Windows": texts}, rep)
    common.check_names(headers, common.features(texts), COMMON_FUNCTIONS, rep, "names: every function, type and constant follows the naming rules")
    common.check_ascii(texts, rep, "the public headers")
    common.check_design_numbers(texts, rep, "the public headers")
    return 0 if rep.dump() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
