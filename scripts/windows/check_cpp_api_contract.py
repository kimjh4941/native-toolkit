#!/usr/bin/env python3
"""Check the Windows C++ API: its public headers against the code.

  errors     every error enumeration against the value the C ABI gives it,
             and against the constant the implementation uses internally
             (src/<feature>/<Feature>Codes.h), one to one, all read from source.
  retvals    every @retval of a public header names an error of its feature.
             Which errors an operation really returns is for a review.
  documented every operation has a comment, and every one that returns a
             Result a @retval. The operations are what the headers declare.
  design numbers  no design number (OP-13, N-7) in the comments of any public
             header (agent-rules/coding-rules/common.md; UTF-8 is not one).

That a declaration changed since the last release is for check_api.py; no
design document is read (2026-12-28, N31).

Each check reports OK or FAIL. A check that cannot find its subject fails: a silent vacuous pass hands out false confidence,
which is worse than having no check at all. A check whose subject is present
but which found nothing to compare also fails, for the same reason.

Usage:
    python3 scripts/windows/check_cpp_api_contract.py [--root <tree>]

--root aims every path at another copy of the repository, which is how the
self-test breaks one thing at a time without editing the real one.

Exit status is 1 when any check fails.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))  # the shared checks (scripts/README.md)
import c_abi_contract_common as common

# Every path is a fragment resolved against ROOT, so a test can aim the whole
# checker at a copy of the tree instead of editing the real one to see whether
# a check still fails when it should.
ROOT = Path(__file__).resolve().parents[2]

ERROR_HEADER = "windows/WindowsLibrary/include/NativeToolkit/Error.h"
# Every public header of the C++ API is read, one added later too.
PUBLIC_INCLUDE = "windows/WindowsLibrary/include/NativeToolkit"
NO_OPERATIONS = {
    "Error.h": "the errors, and Result",
    "Types.h": "values",
    "BuildStamp.h": "what the build was",
}
# enum in Error.h  ->  the C ABI header whose anonymous enum carries its values.
ERROR_SOURCES = {
    "DialogError": ("windows/WindowsLibraryCApi/include/NativeToolkitC/Dialog.h",
                    "NTK_DIALOG_ERROR_"),
    "ClipboardError": ("windows/WindowsLibraryCApi/include/NativeToolkitC/Clipboard.h",
                       "NTK_CLIPBOARD_ERROR_"),
    "NotificationError": ("windows/WindowsLibraryCApi/include/NativeToolkitC/Notification.h",
                          "NTK_NOTIFICATION_ERROR_"),
}
# enum in Error.h  ->  the #define the implementation reports it with.
INTERNAL_SOURCES = {
    "ClipboardError": ("windows/WindowsLibrary/src/Clipboard/ClipboardCodes.h", "CLIPBOARD_ERROR_"),
    "NotificationError": ("windows/WindowsLibrary/src/Notification/NotificationCodes.h", "NOTIFICATION_ERROR_"),
}
NO_INTERNAL_SOURCE = {
    "DialogError": "the dialogs report Win32 values, not codes of their own",
}


def at(fragment):
    return ROOT / fragment


# Public member functions that are not operations, and need no comment of their
# own. Every entry needs a reason, because this list is the one place the check
# can be silenced.
NOT_AN_OPERATION = {
    # A move-only owner declares these, and they are its lifetime.
    "Manager", "Session", "Runtime", "~Manager", "~Session", "~Runtime", "operator=",
}


class Report:
    def __init__(self, title):
        self.title = title
        self.notes = []
        self.failures = []

    def ok(self, name, detail=""):
        self.notes.append(f"  OK   {name}" + (f": {detail}" if detail else ""))

    def skip(self, name, why):
        # Not being able to look is a failure, never a pass.
        self.failures.append(f"  FAIL {name}: cannot check: {why}")

    def check(self, condition, name, detail=""):
        if condition:
            self.ok(name)
        else:
            self.failures.append(f"  FAIL {name}: {detail}")

    def dump(self):
        print(f"== {self.title}")
        for line in self.notes + self.failures:
            print(line)
        return not self.failures


# ---------------------------------------------------------------------------
# Reading the code
# ---------------------------------------------------------------------------

# A declaration ends at its semicolon and may span several lines, and its
# parameter list may contain braces, because a default argument can be "= {}".
DECLARATION = re.compile(
    r"^\s*(?:static\s+|virtual\s+)?[\w:<>,\s&*]+?\b(\w+)\s*\([^;]*\)\s*(?:const\s*)?(?:noexcept\s*)?;",
    re.S)


# What has parentheses and is no operation: a constructor, a destructor, an operator, a type, a member with a value.
NO_FUNCTION = re.compile(r"\s*(?:(?:explicit|constexpr|inline)\s+)*(?:~?\w+\s*\(|using\b|typedef\b|friend\b|struct\b|enum\b|[^(]*\boperator\b|[^(]*[={]|[\w:\s]*\bfunction<[^;]*>\s*\w+\s*[;={])")


def header_declarations():
    """(class or None, function name) for every declaration in the public headers,
    together with the text of each header for finding doc comments, and what
    looks like a function and could not be read."""
    found, unread = set(), []
    texts = {}
    for header in sorted(at(PUBLIC_INCLUDE).glob("*.h")):
        if header.name in NO_OPERATIONS:
            continue
        # An attribute ([[nodiscard]]) says nothing of the name, the type or the comment before it.
        text = re.sub(r"\[\[.*?\]\]", "", header.read_text(encoding="utf-8"), flags=re.S)
        texts[header.name] = text

        # Track which class body each declaration falls in, and whether it is
        # public: a private member is not part of the promised surface.
        current_class = None
        access = "public"
        depth = 0
        pending = ""          # a declaration that has not reached its semicolon
        for line in text.splitlines():
            class_start = re.match(r"^class\s+(\w+)\s*\{?\s*$", line)
            if class_start:
                current_class, access, pending = class_start.group(1), "private", ""
                depth = line.count("{") - line.count("}")
                continue
            if current_class:
                # The class ends when the nesting drops back to nothing, not at
                # the first closing brace: a default argument of "= {}" opens
                # and closes one of its own on a line in the middle of the body.
                was_open = depth > 0
                depth += line.count("{") - line.count("}")
                if was_open and depth <= 0:
                    current_class, access, pending = None, "public", ""
                    continue
                if re.match(r"^\s*(public|private|protected)\s*:", line):
                    access = re.match(r"^\s*(\w+)\s*:", line).group(1)
                    continue
            # What is no part of a declaration would hide the first one after it.
            if line.lstrip().startswith(("//", "*", "/*", "#")) or re.match(r"^\s*(?:namespace\b[^;]*|[{}]\s*)$", line):
                continue
            pending = (pending + " " + line).strip() if pending else line
            if ";" not in pending:
                continue
            if access == "public":
                names = DECLARATION.findall(pending)
                found |= {(current_class, name) for name in names}
                if not names and "(" in pending and not NO_FUNCTION.match(pending):
                    unread.append(f"{header.name}: {' '.join(pending.split())}")
            pending = ""
    return found, texts, unread


def class_body(text, name):
    """The text of a class, from its opening brace to the matching one."""
    start = re.search(r"^class\s+" + re.escape(name) + r"\b", text, re.M)
    if not start:
        return None
    opening = text.find("{", start.start())
    if opening < 0:
        return None
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[opening:index]
    return None


def introduction_of(texts, function_name, class_name):
    """The doc comment that introduces a declaration, or None, and what it returns.

    Scoped to the class the operation belongs to. Close is a member of both
    Manager and Session, and taking whichever came first in a concatenation
    would have compared one operation's documentation with another's row - a
    check that reads the wrong thing and agrees with it is worse than no check.

    Both /** */ blocks and runs of /// lines count.
    """
    for text in texts.values():
        scope = class_body(text, class_name) if class_name else text
        if scope is None:
            continue
        position = re.search(r"\b" + re.escape(function_name) + r"\s*\(", scope)
        if not position:
            continue
        before = scope[:position.start()]
        # Only the return type stands between the comment and the name.
        returned = re.search(r"[\w:<>,\s&*]*$", before).group(0)
        block = re.search(r"/\*\*(?:(?!\*/).)*\*/[\w:<>,\s&*]*$", before, re.S)
        if block:
            return block.group(0), returned
        lines = re.search(r"((?:[ \t]*///[^\n]*\n)+)[\w:<>,\s&*]*$", before)
        if lines:
            return lines.group(1), returned
        return None, returned
    return None, ""


def error_header():
    """Error.h without comments and attributes; empty when it is not there."""
    if not at(ERROR_HEADER).exists():
        return ""
    return re.sub(r"\[\[.*?\]\]", "", common.strip_comments(at(ERROR_HEADER).read_text(encoding="utf-8")), flags=re.S)


def enum_values(name):
    """The members of an enum class in Error.h, as name -> value."""
    text = error_header()
    body = re.search(r"enum class\s+" + re.escape(name) + r"[^{]*\{(.*?)\}", text, re.S)
    if not body:
        return {}
    return {m.group(1): int(m.group(2))
            for m in re.finditer(r"(\w+)\s*=\s*(\d+)", body.group(1))}


def defined_values(path, prefix):
    """The C ABI's constants of one family, from its anonymous enums, as
    name -> value (NTK_CLIPBOARD_ERROR_BUSY = 32 reads as BUSY -> 32)."""
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    values = {}
    for body in re.findall(r"enum\s*\{(.*?)\};", text, re.S):
        for name, value in re.findall(r"(\w+)\s*=\s*(\d+)", body):
            if name.startswith(prefix):
                values[name[len(prefix):]] = int(value)
    return values


def internal_values(path, prefix):
    """The #define constants of one family, as name -> value. The family's
    success value is spelled <FAMILY>_SUCCESS in one of them and reads as NONE."""
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    values = {}
    family = prefix.rsplit("_ERROR_", 1)[0]
    for match in re.finditer(r"^#define\s+(\w+)\s+(\d+)", text, re.M):
        name, value = match.group(1), int(match.group(2))
        if name.startswith(prefix):
            values[name[len(prefix):]] = value
        elif name == f"{family}_SUCCESS":
            values["NONE"] = value
    return values


def flatten(name):
    return name.replace("_", "").lower()


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------

def check_error_enums(rep):
    checked = 0
    text = error_header()
    declared = set(re.findall(r"^[ \t]*enum\s+(?:class|struct)\s+(\w+)", text, re.M))
    problems = [f"{enum} is not in {table}" for enum in sorted(declared) for table, known in
                (("ERROR_SOURCES", ERROR_SOURCES), ("INTERNAL_SOURCES or NO_INTERNAL_SOURCE", {**INTERNAL_SOURCES, **NO_INTERNAL_SOURCE})) if enum not in known]
    rep.check(not problems and declared, "every error enumeration is compared", "; ".join(problems) or "Error.h declares none")
    sources = [(enum, path, prefix, defined_values, "the C ABI")
               for enum, (path, prefix) in sorted(ERROR_SOURCES.items())]
    sources += [(enum, path, prefix, internal_values, "its internal codes")
                for enum, (path, prefix) in sorted(INTERNAL_SOURCES.items())]
    for enum, path, prefix, read_values, against in sources:
        members = enum_values(enum)
        defines = read_values(at(path), prefix)
        if not members or not defines:
            rep.skip(f"{enum} matches {against}",
                     f"the enum or {against} could not be read")
            continue
        checked += 1

        by_flat = {flatten(k): v for k, v in defines.items()}
        problems = []
        for member, value in members.items():
            flat = flatten(member)
            if flat not in by_flat:
                problems.append(f"{member} has no value in {against}")
            elif by_flat[flat] != value:
                problems.append(f"{member}={value} but {against} says {by_flat[flat]}")
        for name in by_flat:
            if name not in {flatten(m) for m in members}:
                problems.append(f"{prefix}{name.upper()} has no enumerator")
        rep.check(not problems, f"{enum} matches {against} ({len(members)} values)",
                  "; ".join(problems))

    if checked == 0:
        rep.check(False, "error enumerations", "nothing was compared")


def check_documented(rep):
    """Every operation is documented, and every one that can fail says how, with errors that exist. Manager::Close and
    Session::CanClose return no Result: they need a comment but no @retval."""
    declared, texts, unread = header_declarations()
    rep.check(not unread, "every declaration of a function can be read", "; ".join(unread))
    operations = sorted((klass or "", name) for klass, name in declared if name not in NOT_AN_OPERATION)
    undocumented, unexplained = [], []
    for klass, function in operations:
        comment, returned = introduction_of(texts, function, klass or None)
        name = f"{klass + '::' if klass else ''}{function}"
        if not comment:
            undocumented.append(name)
        elif re.search(r"\bResult\s*<", returned) and not re.search(r"@retval\s+\w+", comment):
            unexplained.append(name)
    rep.check(not undocumented and operations, f"every operation is documented ({len(operations)} operations)",
              f"no comment: {', '.join(undocumented)}" if undocumented else "the headers declare no operation")
    rep.check(not unexplained and operations, "every operation that returns a Result documents how it fails",
              f"no @retval: {', '.join(unexplained)}" if unexplained else "the headers declare no operation")

    problems, count = [], 0
    for header, text in texts.items():
        promised = re.findall(r"@retval\s+(\w+)", text)
        enum = f"{Path(header).stem}Error"
        members = enum_values(enum)
        problems += [f"{header} promises {name}, which is not in {enum}" for name in sorted(set(promised) - set(members))]
        count += len(promised)
    rep.check(not problems and count, f"every @retval names an error of its feature ({count})", "; ".join(problems) or "no header documents a @retval")


def check_design_numbers(rep):
    texts = {path.name: path.read_text(encoding="utf-8") for path in sorted(at(PUBLIC_INCLUDE).glob("*.h"))}
    common.check_design_numbers(texts, rep, "the public headers")


def main(argv):
    global ROOT

    arguments = list(argv[1:])
    if "--root" in arguments:
        index = arguments.index("--root")
        ROOT = Path(arguments[index + 1]).resolve()
        del arguments[index:index + 2]

    if arguments:
        print(f"unknown argument {arguments[0]}", file=sys.stderr)
        return 2

    rep = Report("C++ API contract (Windows)")
    check_error_enums(rep)
    check_documented(rep)
    check_design_numbers(rep)
    return 0 if rep.dump() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
