"""The public C API of one OS, read from its headers (check_api.py).

The declarations are read by the reader the contract checkers use (c_abi_contract_common.declarations). This adds
what that reader leaves out and a caller depends on: the #defines (NTK_CALL, the calling convention, is one), and
which header a declaration can be reached from. That reader drops every line of the preprocessor, so a header has
to have the shape the contract asks for (no declaration under a condition, extern "C" and one packing around all of
them), and each has to compile by itself.
"""

import re
from pathlib import Path

import c_abi_contract_common as contract
from api_common import (ADDED, BREAKING, CHANGED, NEW, REMOVED, VERSION_MACRO, Change, Surface, balanced_end, compile_alone,
                        header_problems, split_top)

KINDS = ("function", "callback", "struct", "value", "typedef")
# A type written with one of these as its last word has no parameter name after it.
TYPE_WORDS = {"void", "char", "short", "int", "long", "float", "double", "signed", "unsigned", "const", "_Bool", "bool"}
CONDITION = re.compile(r"^#\s*(ifdef|ifndef|if|elif|else|endif)\b\s*(.*)$")
INCLUDE = re.compile(r'^\s*#\s*include\s*["<](?:(?:\w+/)?NativeToolkitC/)?(\w+\.h)[">]', re.M)
# The two ways the headers of a framework include Common.h (iOS C ABI design part 1, 5.2; macOS has the same).
FRAMEWORK_INCLUDES = [(f"#if defined(__has_include) && __has_include(<{module}/NativeToolkitC/Common.h>)",
                       f"#include <{module}/NativeToolkitC/Common.h>", "#else", '#include "Common.h"', "#endif")
                      for module in ("IosLibraryCApi", "MacLibraryCApi")]
# The headers of C itself, which are no part of this API.
STANDARD = {"stdint.h", "stddef.h", "stdbool.h", "limits.h"}
DOC = re.compile(r"/\*\*(?!<).*?\*/|(?:^[ \t]*///(?!<)[^\n]*\n)+", re.S | re.M)
TRAILING_DOC = re.compile(r"/\*\*<.*?\*/|///<[^\n]*", re.S)


def types_and_names(parameters):
    """(the types, the names) of a parameter list. The types are what a caller depends on. The names are only for a
    note: two parameters of one type that change places look like nothing but new names."""
    types, names = [], []
    for parameter in split_top(parameters):
        words = parameter.replace("*", "* ").split()
        last = words[-1]
        named = len(words) > 1 and re.fullmatch(r"\w+", last) and last not in TYPE_WORDS and set(words[:-1]) - {"const", "struct"}
        names.append(words.pop() if named else "")
        types.append(" ".join(words))
    return ", ".join(types), names


def plain_value(value):
    """The value of a #define without the brackets around it, a number as a number."""
    while value.startswith("(") and balanced_end(value, 0) == len(value):
        value = value[1:-1].strip()
    match = re.fullmatch(r"(0[xX][0-9A-Fa-f]+|\d+)([uUlL]*)", value)
    return f"{int(match.group(1), 0)}{match.group(2).upper()}" if match and not re.match(r"0\d", value) else value


def conditional_macros(text):
    """NAME -> ((conditions, value), ...) of every #define but the include guard and the version."""
    found, stack = {}, []
    for line in contract.strip_comments(text).splitlines():
        line = contract.normalise(line)
        condition = CONDITION.match(line)
        if condition:
            word, rest = condition.groups()
            if word.startswith("if"):
                stack.append([f"{word} {rest}"])
            elif word == "endif":
                if stack:
                    stack.pop()
            elif stack:
                stack[-1].append(f"{word} {rest}".strip())
            continue
        define = re.match(r"^#\s*define\s+(\w+(?:\([^)]*\))?)\s*(.*)$", line)
        if define and not define.group(1).endswith("_H") and not VERSION_MACRO.match(define.group(1)):
            under = " / ".join(" > ".join(level) for level in stack if not re.match(r"ifndef \w+_H$", level[0]))
            found.setdefault(define.group(1), []).append((under, plain_value(define.group(2))))
    return {name: tuple(values) for name, values in found.items()}


def deprecated_names(label, text, problems):
    """The declarations whose comment says @deprecated. A mark that names nothing this can read is a problem."""
    names = set()
    for comment in TRAILING_DOC.findall(text):
        if "@deprecated" in comment:
            problems.append(f"{label}: @deprecated is in a comment after a declaration; put it in the one before it")
    for match in DOC.finditer(text):
        if "@deprecated" not in match.group(0):
            continue
        after = contract.strip_comments(text[match.end():]).lstrip()
        define = re.match(r"#\s*define\s+(\w+)", after)
        value = re.match(r"(NTK_\w+)\s*(?:=|,|\})", after)
        struct = re.match(r"typedef struct (\w+)\s*\{", after)
        found = None
        if define or value or struct:
            found = (define or value or struct).group(1)
        else:
            statement = after.split(";", 1)[0] + ";"
            read = contract.declarations(statement)
            named = [name for kind in ("function", "callback", "typedef") for name in read[kind]]
            closing = re.search(r"\}\s*(\w+)\s*;", after)
            field = re.match(r"^[\w\s\*]+?(\w+)\s*(?:\[[^\]]*\])?\s*;$", statement)
            opening = re.search(r"typedef struct \w+\s*\{", after)
            if len(named) == 1:
                found = named[0]
            elif field and closing and (opening is None or closing.start() < opening.start()):
                found = f"{closing.group(1)}.{field.group(1)}"
        if found:
            names.add(found)
        else:
            problems.append(f"{label}: a comment says @deprecated, and the declaration after it cannot be read")
    return names


def read(folder):
    """The C API of the headers in folder (.../NativeToolkitC). items: header -> what it gives by itself."""
    surface = Surface()
    folder = Path(folder)
    texts = {path.name: path.read_text(encoding="utf-8") for path in sorted(folder.glob("*.h"))} if folder.is_dir() else {}
    if not texts:
        surface.problems.append("no C header to read")
    surface.headers, surface.includes, surface.parameters = {}, {}, {}
    for name, error in compile_alone(texts, folder.parent, folder.name, ["-x", "c", "-std=c99"]).items():
        surface.problems.append(f"{name}: {error}")
    for name, text in texts.items():
        surface.problems += contract.directive_problems(name, text, FRAMEWORK_INCLUDES)
        declared = contract.declarations(text)
        surface.problems += [f"{name}: cannot read '{what}'" for what in declared["unread"]]
        own = {}
        for kind in KINDS:
            for symbol, value in declared[kind].items():
                if kind in ("function", "callback"):
                    returned, parameters = re.fullmatch(r"(.*?) \((.*)\)", value, re.S).groups()
                    types, surface.parameters[symbol] = types_and_names(parameters)
                    value = f"{returned} ({types})"
                own[(kind, symbol)] = value
        for symbol, value in conditional_macros(text).items():
            own[("macro", symbol)] = value
        surface.headers[name] = own
        surface.includes[name] = set(INCLUDE.findall(text)) - STANDARD
        surface.deprecated |= deprecated_names(name, text, surface.problems)
        missing = surface.includes[name] - set(texts)
        surface.problems += [f"{name}: includes {header}, which is not there" for header in sorted(missing)]
        for key, value in own.items():
            if surface.items.get(key, value) != value:
                surface.problems.append(f"{name}: declares {key[1]} again, and not the same way")
            surface.items[key] = value
    return surface


def reached(surface, header):
    """What a caller has that includes header alone: its own declarations, and those of what it includes."""
    seen, waiting, found = set(), [header], {}
    while waiting:
        name = waiting.pop()
        if name in seen or name not in surface.headers:
            continue
        seen.add(name)
        found.update(surface.headers[name])
        waiting += sorted(surface.includes[name])
    return found


def fields_of(struct):
    return [field for field in struct.split("; ") if field]


def field_name(field):
    return re.search(r"(\w+)\s*(?:\[[^\]]*\])*$", field).group(1)


def compare_one(kind, name, old, new):
    if old == new:
        return []
    if kind == "struct":
        before, after = fields_of(old), fields_of(new)
        if before and before[0] == "uint32_t struct_size" and after[:len(before)] == before:
            return [Change(ADDED, NEW, f"{name}.{field_name(field)}", "a field at the end") for field in after[len(before):]]
        gone = [field_name(field) for field in before if field_name(field) not in map(field_name, after)]
        return [Change(BREAKING, REMOVED, f"{name}.{field}") for field in gone] + [
            Change(BREAKING, CHANGED, name, f"the fields are not the same; now: {'; '.join(after)}")]
    return [Change(BREAKING, CHANGED, name, f"{old} -> {new}")]


def compare(old, new):
    changes = header_problems(old.headers, new.headers)
    reported = set()
    for header in sorted(set(old.headers) & set(new.headers)):
        before, after = reached(old, header), reached(new, header)
        for key, value in before.items():
            if key in reported:
                continue
            kind, name = key
            if key in after:
                found = compare_one(kind, name, value, after[key])
            elif key in new.items:
                found = [Change(BREAKING, CHANGED, name, f"no longer reached by including {header}")]
            else:
                found = [Change(BREAKING, REMOVED, name)]
            if found:
                reported.add(key)
                changes += found
    for header in set(old.headers) - set(new.headers):
        for key in old.headers[header]:
            if key not in new.items and key not in reported:
                reported.add(key)
                changes.append(Change(BREAKING, REMOVED, key[1]))
    for name, before in old.parameters.items():
        after = new.parameters.get(name, before)
        if after != before and len(after) == len(before):
            changes.append(Change(None, CHANGED, name, f"its parameters have other names: ({', '.join(before)}) -> ({', '.join(after)})"))
    return changes + [Change(ADDED, NEW, name) for kind, name in new.items if (kind, name) not in old.items]
