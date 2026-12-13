#!/usr/bin/env python3
"""Which feature a path, a test class or a GoogleTest suite belongs to, from its name.

The rule (artifact/topics/feature-scoped-testing, design v2, chapter 2): a name is split into words; with exactly
one feature word it belongs to that feature, with none or several it is common. A run for one feature leaves out
only what belongs to *another* feature, so a name that does not follow the rule costs time and loses nothing.

What a name cannot tell is in test_features.json, next to this file:
  features      the feature names
  common_paths  files that serve every feature's tests, whatever feature their names carry
  also          tests of one feature that go through another one, per OS
  unnamed       Android host cases and release probe cases, whose names carry no feature
  touches       the sources above, with the identifiers of the other feature they use (read by the self-test
                test_feature_names.py, which fails when a source starts to use another feature and is not listed)
  platform      identifiers of the platforms that contain a feature word and are not about the feature
The rest of the file is read by test_feature.py: what a changed file needs.

This module starts nothing and reads only that file.
"""

import json
import re
from pathlib import Path

TABLE_FILE = Path(__file__).resolve().parent / "test_features.json"
OSES = ("android", "ios", "mac", "windows")
COMMON = None

KEYS = {"about", "features", "common_paths", "also", "unnamed", "touches", "platform", "paths", "scripts"}


class TableError(Exception):
    pass


def load(path=TABLE_FILE):
    """The table; an unknown or missing key stops, so that a misspelled one is not simply ignored."""
    table = json.loads(Path(path).read_text(encoding="utf-8"))
    if set(table) != KEYS:
        raise TableError(f"{path}: the keys are {sorted(table)}, expected {sorted(KEYS)}")
    features = table["features"]
    if not features or any(len(words(f)) != 1 or not f[0].isupper() for f in features) \
            or len({f.lower() for f in features}) != len(features):
        raise TableError(f"{path}: every feature is one capitalized word, each once: {features}")
    for os_name, tests in table["also"].items():
        if os_name not in OSES:
            raise TableError(f"{path}: also names the OS {os_name}")
        for test, others in tests.items():
            if not others or not set(others) <= set(features):
                raise TableError(f"{path}: also, {test}: {others}")
    for case, owners in table["unnamed"].items():
        if not isinstance(owners, list) or not set(owners) <= set(features):
            raise TableError(f"{path}: unnamed, {case}: {owners}")
    return table


def words(name):
    """`NotificationHTTPTest_2` -> notification, http, test, 2. A run of capitals is one word."""
    return [w.lower() for w in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)]


def feature_of(name, features):
    """The feature of a path, class or suite name, or None for a common one."""
    present = set(words(name))
    found = [f for f in features if f.lower() in present]
    return found[0] if len(found) == 1 else COMMON


def matches(path, pattern):
    """Whether [path] matches [pattern]: `*` stays inside one folder, `**` crosses folders, `**/` may be empty."""
    out = ""
    for part in re.split(r"(\*\*/|\*\*|\*)", pattern):
        out += {"**/": r"(?:.*/)?", "**": r".*", "*": r"[^/]*"}.get(part) or re.escape(part)
    return re.fullmatch(out, path, flags=re.S) is not None


def matching(path, patterns):
    """The patterns (a list, or the keys of a dict) that [path] matches."""
    return [p for p in patterns if matches(path, p)]


def feature_of_path(path, table):
    return COMMON if matching(path, table["common_paths"]) else feature_of(path, table["features"])


def belongs(owner, feature, also=()):
    """Whether a test of [owner] runs for [feature]: common ones do, and those that also touch it."""
    return owner is COMMON or owner == feature or feature in also
