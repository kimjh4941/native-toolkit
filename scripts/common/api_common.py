"""What the readers of the public API share (check_api.py).

A reader (api_c.py, api_cpp.py, ...) turns the files of one public surface into a Surface, and compares two of
them into a list of Change. It never guesses: what it cannot read goes to Surface.problems, and check_api.py
fails when there is any, so that a part it did not read cannot pass for a part that did not change.
"""

import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

# What a change asks of the version of the library (agent-rules/coding-rules/common.md, 版と非推奨).
BREAKING, ADDED = "breaking", "added"
# What happened. Only a removal asks for a deprecation first; a change asks for the major version alone.
REMOVED, CHANGED, NEW = "removed", "changed", "new"

STRING = re.compile(r'"(?:[^"\\\n]|\\.)*"')
# The numbers of the version itself: they change with every release, and are not the API.
VERSION_MACRO = re.compile(r"^(?:NTK|NATIVETOOLKIT)_VERSION(?:_(?:MAJOR|MINOR|PATCH))?$")


@dataclass(frozen=True)
class Change:
    level: str   # BREAKING or ADDED
    what: str    # REMOVED, CHANGED or NEW
    name: str    # the name a deprecation, or a reason in removals.json, is written for
    detail: str = ""

    def __str__(self):
        return f"{self.what} {self.name}" + (f": {self.detail}" if self.detail else "")


@dataclass
class Surface:
    items: dict = field(default_factory=dict)       # id -> what is compared
    problems: list = field(default_factory=list)    # what could not be read
    deprecated: set = field(default_factory=set)    # the names that carry a deprecation

    # Kinds of items a reader works out from the declarations, and does not count as one.
    derived = frozenset({"order", "pure", "traits"})

    @property
    def count(self):
        """How many declarations were read. A reader that learns to read more counts more of an old release."""
        return sum(key[0] not in self.derived for key in self.items)


def without_strings(text):
    """text as long as before, with nothing left in its strings: a bracket or a comma in one means nothing."""
    return STRING.sub(lambda match: '"' + "_" * (len(match.group(0)) - 2) + '"', text)


def balanced_end(text, start, opening="(", closing=")"):
    """The index just after the bracket that closes the one at start, or None."""
    text, depth = without_strings(text), 0
    for index in range(start, len(text)):
        if text[index] == opening:
            depth += 1
        elif text[index] == closing:
            depth -= 1
            if depth == 0:
                return index + 1
    return None


def split_top(text, separator=","):
    """text split at the separators that are in no bracket and no string."""
    parts, depth, begin, plain = [], 0, 0, without_strings(text)
    for index, char in enumerate(plain):
        if char in "([{<":
            depth += 1
        elif char in ")]}>" and plain[index - 1:index + 1] != "->":
            depth -= 1
        elif char == separator and depth == 0:
            parts.append(text[begin:index])
            begin = index + 1
    return [part.strip() for part in parts + [text[begin:]] if part.strip()]


def compile_alone(headers, include, folder, language):
    """What clang says of each header included by itself: a caller may include only that one. header -> its error."""
    def one(name):
        source = f'#include "{folder}/{name}"\n'
        try:
            run = subprocess.run(["xcrun", "clang", *language, "-Wno-everything", "-fsyntax-only", "-I", str(include), "-"],
                                 input=source, capture_output=True, text=True, check=False)
        except OSError as error:
            return f"cannot run clang ({type(error).__name__})"
        if run.returncode == 0:
            return None
        return "clang cannot read it by itself: " + next(
            (line.split("error:", 1)[1].strip() for line in run.stderr.splitlines() if "error:" in line), "no error line")
    with ThreadPoolExecutor(4) as pool:
        return {name: error for name, error in zip(headers, pool.map(one, headers)) if error}


def header_problems(old_headers, new_headers):
    """The changes of the list of headers itself: a header that went away breaks every #include of it."""
    changes = [Change(BREAKING, REMOVED, name, "the header is gone") for name in sorted(set(old_headers) - set(new_headers))]
    return changes + [Change(ADDED, NEW, name, "a new header") for name in sorted(set(new_headers) - set(old_headers))]
