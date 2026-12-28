#!/usr/bin/env python3
"""The licence texts that a distributable carries (scripts/{android,ios,mac}/check_*_dist.py).

A distributable is copied out of the repository one file or one folder at a time, so each part a user copies has the
texts at its top: dist/<release>/<os>/, every AAR and every xcframework. They are the tree's, byte for byte.
THIRD-PARTY-NOTICES.txt is only where the binaries contain code of others; it says which.

The build scripts put them there. Not inside a framework: that goes into the app and is signed with it.
"""

from pathlib import Path

LICENCE, NOTICES = "LICENSE", "THIRD-PARTY-NOTICES.txt"
TEXTS = {"android": (LICENCE, NOTICES), "ios": (LICENCE,), "mac": (LICENCE,)}
NAME = "licence: every part has the tree's " + "{}"


def reader(folder):
    """What check asks for the text of a file: from a folder."""
    def read(name):
        try:
            # A link reads well here and points nowhere once the part is copied out alone.
            return None if (Path(folder) / name).is_symlink() else (Path(folder) / name).read_bytes()
        except OSError:
            return None
    return read


def check(root, system, parts, rep):
    """parts: {what a failure calls it: a function of a file's name that gives its bytes, or None}."""
    problems = []
    for name in TEXTS[system]:
        ours = reader(root)(name)
        if ours is None:
            problems.append(f"the tree has no {name}")
            continue
        for part, read in parts.items():
            theirs = read(name)
            if theirs != ours:
                problems.append(f"{part} {'has no' if theirs is None else 'has another'} {name}")
    rep.check(not problems, NAME.format(" and ".join(TEXTS[system])), "; ".join(problems))
