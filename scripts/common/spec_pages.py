#!/usr/bin/env python3
"""Write and check the specification pages (website/src/content/docs/spec/), which compare the OSes.

A specification page holds no contract of its own. Its tables point to the sections of the guides, which hold the
contracts in three languages (stage 4 design v2 of artifact/topics/manual-website). One record per feature,
website/spec/<feature>.json, is what people edit; the tables are made from it and from the C headers.

  spec_pages.py write [FEATURE...]   write the tables of the pages
  spec_pages.py check                check the records and the pages (verify_manual.sh runs the same)
  spec_pages.py diff FEATURE         what changed since the record was last accepted: C functions, guide sections
  spec_pages.py accept FEATURE [--other PATTERN...]
                                     record today's guide sections, after reading the diff and correcting the record.
                                     A new C function goes into an operation; one that is no operation (a reader, a
                                     setter, a free) is named with --other, as ntk_share_result_*

The record:
  operations       [{"group", "name", "android", "ios", "macos", "windows"}], one row per operation. A cell is
                   null (the library has no such operation) or
                     "api":  {label: section id, ...}   the names of the Swift, Kotlin or C++ API, each with the
                                                         section of the OS's guide that describes it
                     "text": words, "section": id       instead of "api", when no call is needed ("Automatic")
                     "c":    {function: section id, ...} or null, when the C ABI does not have the operation
                   A row that a single OS has goes to the "One OS only" table by itself.
  behaviors        [{"group", "name", <os>: null or {"text", "sections": [ids]}}], one row per point compared. The first
                   section is what the words link to. The sections are the contract; the words are a summary.
  excluded         {os: {section id: reason}}: the guide's sections that no table points to (REASONS)
  other_functions  {os: [names]}: the C functions no operation shows (readers, setters, frees). Written by accept --other.
  reviewed         {os: {section id: hash}}: the English sections the tables point to, as they were when the record
                   was last compared with them. Written by accept. The code blocks count too: their comments
                   hold contracts ("name is NULL unless error is NONE").

What this cannot see: whether the words are right, whether a null still holds, and an API that only Swift, Kotlin
or C++ has. The review and the design of a feature look at those.
"""
from __future__ import annotations

import argparse
import difflib
import fnmatch
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import c_abi_contract_common as contract  # noqa: E402
import docs_source  # noqa: E402
import translation_status  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OSES = docs_source.OSES
OS_LABEL = {"android": "Android", "ios": "iOS", "macos": "macOS", "windows": "Windows"}
NATIVE = {"android": "Kotlin", "ios": "Swift", "macos": "Swift", "windows": "C++"}
HEADERS = {
    "android": "android/android_library_capi/src/main/cpp/include/NativeToolkitC",
    "ios": "ios/IosLibraryCApi/include/NativeToolkitC",
    "macos": "mac/MacLibraryCApi/include/NativeToolkitC",
    "windows": "windows/WindowsLibraryCApi/include/NativeToolkitC",
}
REASONS = ("setup", "migration", "example", "dev-only")
# Pages of spec/ that are about the whole library, not a feature: written by hand, with no record and no tables.
GENERAL_PAGES = ("versions",)
REQUIRED_BEHAVIORS = ("C ABI contracts", "Not verified")
NONE = "—"
MARKER = "<!-- generated: scripts/common/spec_pages.py write. Edit website/spec/{feature}.json instead. -->"
RECORD_KEYS = ("operations", "behaviors", "excluded", "other_functions", "reviewed")


@dataclass
class Paths:
    root: Path = ROOT

    @property
    def docs(self) -> Path:
        return self.root / "website/src/content/docs"

    @property
    def records(self) -> Path:
        return self.root / "website/spec"

    def guide(self, os_: str, feature: str) -> Path:
        return self.docs / "guide" / os_ / f"{feature}.md"

    def page(self, feature: str) -> Path:
        return self.docs / "spec" / f"{feature}.md"

    def header(self, os_: str, feature: str) -> Path:
        return self.root / HEADERS[os_] / f"{feature.capitalize()}.h"


class RecordError(Exception):
    """The record or a header cannot be read, so nothing can be made from it."""


# --- reading ------------------------------------------------------------------------------------------------

def features(paths: Paths) -> list[str]:
    """Every feature a guide of any OS describes (index and migrate-* pages are not features)."""
    found = set()
    for os_ in OSES:
        for p in (paths.docs / "guide" / os_).glob("*.md"):
            if p.stem != "index" and not p.stem.startswith("migrate-"):
                found.add(p.stem)
    return sorted(found)


def _no_duplicates(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise RecordError(f"the key {k!r} is there twice")
        out[k] = v
    return out


def _is_map(value) -> bool:
    return isinstance(value, dict) and bool(value) and all(isinstance(v, str) and v for v in value.values())


def _cell_problem(cell) -> str | None:
    if cell is None:
        return None
    if not isinstance(cell, dict) or set(cell) - {"api", "text", "section", "c"}:
        return "a cell is null or an object of api, text, section and c"
    if "c" not in cell or not (cell["c"] is None or _is_map(cell["c"])):
        return "c must be there: {function: section id}, or null when the C ABI does not have the operation"
    if "api" in cell:
        return None if _is_map(cell["api"]) and "text" not in cell and "section" not in cell else (
            "api is {name: section id}, without text and section")
    if not (isinstance(cell.get("text"), str) and cell["text"] and isinstance(cell.get("section"), str)):
        return "a cell without api has text and section"
    return None


def shape_problems(record) -> list[str]:
    if not isinstance(record, dict) or tuple(record) != RECORD_KEYS:
        return [f"the record has the keys {', '.join(RECORD_KEYS)}, in this order"]
    out = []
    names = set()
    for i, row in enumerate(record["operations"]):
        where = f"operations[{i}] {row.get('name')!r}"
        if tuple(row) != ("group", "name", *OSES):
            out.append(f"{where}: the keys are group, name, {', '.join(OSES)}, in this order")
            continue
        if not row["group"] or not row["name"] or row["name"] in names:
            out.append(f"{where}: a group and a name of its own are needed")
        names.add(row["name"])
        if all(row[o] is None for o in OSES):
            out.append(f"{where}: no OS has it")
        out += [f"{where} {o}: {p}" for o in OSES if (p := _cell_problem(row[o]))]
    names = set()
    for i, row in enumerate(record["behaviors"]):
        where = f"behaviors[{i}] {row.get('name')!r}"
        if tuple(row) != ("group", "name", *OSES):
            out.append(f"{where}: the keys are group, name, {', '.join(OSES)}, in this order")
            continue
        if not row["group"] or not row["name"] or row["name"] in names:
            out.append(f"{where}: a group and a name of its own are needed")
        names.add(row["name"])
        for o in OSES:
            cell = row[o]
            if cell is not None and not (
                isinstance(cell, dict) and tuple(cell) == ("text", "sections") and isinstance(cell["text"], str) and cell["text"]
                and isinstance(cell["sections"], list) and cell["sections"] and all(isinstance(s, str) for s in cell["sections"])
            ):
                out.append(f"{where} {o}: a cell is null or {{text, sections: [ids]}}")
    for key in ("excluded", "other_functions", "reviewed"):
        kind = list if key == "other_functions" else dict
        if not isinstance(record[key], dict) or set(record[key]) - set(OSES) or not all(
            isinstance(v, kind) for v in record[key].values()):
            out.append(f"{key}: one {'list' if kind is list else 'object'} per OS")
    return out


def load(paths: Paths, feature: str) -> dict:
    path = paths.records / f"{feature}.json"
    if not path.is_file():
        raise RecordError(f"website/spec/{feature}.json is missing: every feature with a guide has a specification")
    try:
        record = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicates)
    except (json.JSONDecodeError, RecordError) as e:
        raise RecordError(f"website/spec/{feature}.json: {e}") from None
    problems = shape_problems(record)
    if problems:
        raise RecordError("\n".join(f"website/spec/{feature}.json: {p}" for p in problems))
    return record


def dump(record: dict) -> str:
    """The record as it is stored: one line per cell, so that a change of one OS is one line of the diff."""
    def one(value) -> str:
        return json.dumps(value, ensure_ascii=False)

    def rows(items) -> str:
        return ",\n".join(
            "    {\n" + ",\n".join(f"      {one(k)}: {one(v)}" for k, v in row.items()) + "\n    }" for row in items)

    def per_os(items) -> str:
        blocks = []
        for o, v in items.items():
            if not v:
                blocks.append(f"    {one(o)}: {one(v)}")
            elif isinstance(v, dict):
                blocks.append(f"    {one(o)}: {{\n" + ",\n".join(f"      {one(k)}: {one(x)}" for k, x in v.items()) + "\n    }")
            else:
                blocks.append(f"    {one(o)}: [\n" + ",\n".join(f"      {one(x)}" for x in v) + "\n    ]")
        return ",\n".join(blocks)

    parts = [f'  "{k}": [\n{rows(record[k])}\n  ]' for k in ("operations", "behaviors")]
    parts += [f'  "{k}": {{\n{per_os(record[k])}\n  }}' for k in ("excluded", "other_functions", "reviewed")]
    return "{\n" + ",\n".join(parts) + "\n}\n"


def header(paths: Paths, os_: str, feature: str) -> dict | None:
    """The functions and the error values of a C header; None when the OS has no header of the feature."""
    path = paths.header(os_, feature)
    rel = path.relative_to(paths.root).as_posix()
    if not path.parent.is_dir():
        raise RecordError(f"{path.parent.relative_to(paths.root).as_posix()} is missing")
    if not path.is_file():
        return None
    found = contract.declarations(path.read_text(encoding="utf-8"))
    if found["unread"]:
        raise RecordError(f"{rel}: declarations this tool cannot read: {', '.join(list(found['unread'])[:3])}")
    prefix = f"NTK_{feature.upper()}_ERROR_"
    errors = {n[len(prefix):]: v for n, v in found["value"].items() if n.startswith(prefix)}
    if not found["function"] or not errors:
        raise RecordError(f"{rel}: no functions or no {prefix}* values found")
    # A value or a function declared in a form the parser passes over (a #define, a named typedef enum) is in the
    # text and not in what it found.
    code = contract.strip_comments(path.read_text(encoding="utf-8"))
    missed = {n for n in re.findall(rf"(?<![A-Za-z0-9_]){prefix}[A-Za-z0-9_]+", code) if n[len(prefix):] not in errors}
    missed |= set(re.findall(rf"(?<![A-Za-z0-9_])(ntk_{feature}_[a-z0-9_]+)\s*\(", code)) - {n for k in ("function", "callback", "typedef") for n in found[k]}
    if missed:
        raise RecordError(f"{rel}: names this tool does not read as a value or a function: {', '.join(sorted(missed))}")
    return {"functions": sorted(found["function"]), "errors": errors}


@dataclass
class Feature:
    name: str
    record: dict
    headers: dict  # os -> header() or None
    guides: dict  # os -> Page, for the OSes that have a guide of the feature


def read(paths: Paths, feature: str) -> Feature:
    record = load(paths, feature)
    guides = {o: docs_source.parse(paths.guide(o, feature)) for o in OSES if paths.guide(o, feature).is_file()}
    return Feature(feature, record, {o: header(paths, o, feature) for o in OSES}, guides)


# --- the page -----------------------------------------------------------------------------------------------

def _link(f: Feature, os_: str, text: str, section: str) -> str:
    return f"[{text}](../guide/{os_}/{f.name}.md#{section})"


def _names(f: Feature, os_: str, names: dict | None) -> str:
    return "<br>".join(_link(f, os_, f"`{n}`", s) for n, s in names.items()) if names else NONE


def _api(f: Feature, os_: str, cell) -> str:
    if cell is None:
        return NONE
    return _names(f, os_, cell["api"]) if "api" in cell else _link(f, os_, cell["text"], cell["section"])


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]


def _heading(level: int, ident: str, title: str) -> list[str]:
    return [f"<!-- id: {ident} -->", f"{'#' * level} {title}", ""]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def generated(f: Feature) -> str:
    """What follows the marker: the four sections of tables."""
    here = [o for o in OSES if o in f.guides]
    ops = f.record["operations"]
    shared = [r for r in ops if len(here) == 1 or sum(r[o] is not None for o in here) > 1]
    single = [r for r in ops if r not in shared]
    out: list[str] = []
    if here != list(OSES):
        missing = " and ".join(OS_LABEL[o] for o in OSES if o not in here)
        out += [f"The library does not offer this feature on {missing}.", ""]

    out += _heading(2, "operations-by-os", "Operations by OS")
    out += [f"What to call on each OS. {NONE} means that the library does not have the operation there. "
            "Two names on one row need not behave the same: the sections they link to hold the contract.", ""]
    for group in dict.fromkeys(r["group"] for r in shared):
        rows = [r for r in shared if r["group"] == group]
        out += _heading(3, _slug(group), group)
        out += _table(["Operation"] + [f"{OS_LABEL[o]} ({NATIVE[o]})" for o in here],
                      [[r["name"]] + [_api(f, o, r[o]) for o in here] for r in rows])
    if single:
        out += _heading(3, "one-os-only", "One OS only")
        out += _table(["Operation", "OS", "API", "C function"], [
            [r["name"], OS_LABEL[o], _api(f, o, r[o]), _names(f, o, r[o]["c"])]
            for r in single for o in here if r[o] is not None])

    out += _heading(2, "c-functions-by-os", "C functions by OS")
    out += ["The same operations in the C ABI. The functions that read a handle, fill a struct or free something are "
            "in the sections linked here and in the API reference. A function with the same name can take other arguments "
            "on another OS.", ""]
    out += _table(["Operation"] + [OS_LABEL[o] for o in here],
                  [[r["name"]] + [_names(f, o, r[o] and r[o]["c"]) for o in here]
                   for r in shared if any(r[o] and r[o]["c"] for o in here)])

    out += _heading(2, "behavior-by-os", "Behavior by OS")
    out += ["Each cell is a summary of the section it links to. **The section is the contract**: where the two differ, "
            f"the section is right. {NONE} means that the point does not arise there, or that the guide does not "
            "mention it.", ""]

    def behavior(os_, cell):
        if cell is None:
            return NONE
        titles = {s.id: s.title for s in f.guides[os_].sections}
        more = [_link(f, os_, titles.get(s, s), s) for s in cell["sections"][1:]]
        return " · ".join([_link(f, os_, cell["text"], cell["sections"][0])] + more)

    for group in dict.fromkeys(r["group"] for r in f.record["behaviors"]):
        out += _heading(3, f"behavior-{_slug(group)}", group)
        out += _table(["Point"] + [OS_LABEL[o] for o in here],
                      [[r["name"]] + [behavior(o, r[o]) for o in here] for r in f.record["behaviors"] if r["group"] == group])

    out += _heading(2, "declared-error-values", "Declared error values")
    with_c = [o for o in OSES if f.headers[o]]
    out += [f"The numbers of `NTK_{f.name.upper()}_ERROR_*` in the C header of each OS. **The same name can have "
            "another number on another OS**, so compare names, not numbers. A header also declares values that its OS "
            "never returns: the error tables of the guides say which are returned, and when.", ""]
    values: dict[str, list[int]] = {}
    for o in with_c:
        for name, number in f.headers[o]["errors"].items():
            values.setdefault(name, []).append(number)
    order = sorted(values, key=lambda n: (values[n][0], n))
    out += _table(["Name"] + [OS_LABEL[o] for o in with_c], [
        [f"`{n}`"] + [str(f.headers[o]["errors"].get(n, NONE)) for o in with_c] for n in order])
    return "\n".join(out).rstrip("\n") + "\n"


def page_text(f: Feature, current: str) -> str:
    """The page with its hand-written head (up to the marker) kept and everything after it made again."""
    marker = MARKER.format(feature=f.name)
    if current.count(marker) != 1:
        raise RecordError(f"spec/{f.name}.md: the marker line is needed exactly once: {marker}")
    return current.split(marker)[0] + marker + "\n\n" + generated(f)


# --- the sections the tables point to -----------------------------------------------------------------------

def cited_sections(f: Feature, os_: str) -> list[str]:
    return list(dict.fromkeys(s for r in f.record["behaviors"] if r[os_] for s in r[os_]["sections"]))


def operation_sections(cell) -> list[str]:
    return [] if cell is None else [*cell.get("api", {}).values(), *([cell["section"]] if "section" in cell else []),
                                    *(cell["c"] or {}).values()]


def section_hashes(f: Feature, os_: str) -> dict[str, str]:
    """Every section of the guide that a table points to, and its hash of today."""
    by_id = {s.id: s for s in f.guides[os_].sections}
    ids = cited_sections(f, os_) + [s for r in f.record["operations"] for s in operation_sections(r[os_])]
    return {sid: by_id[sid].hash for sid in dict.fromkeys(ids) if sid in by_id}


# --- checks -------------------------------------------------------------------------------------------------

def _has_body(section) -> bool:
    return any(l.strip() for l in section.own[1:])


def record_problems(f: Feature) -> list[str]:
    """Where the record does not fit the guides and the headers of today."""
    out: list[str] = []
    rec = f.record
    where = f"website/spec/{f.name}.json"
    for os_ in OSES:
        label = f"{where}: {os_}"
        page, head = f.guides.get(os_), f.headers[os_]
        if (page is None) != (head is None):
            out.append(f"{label}: {'a C header but no guide' if page is None else 'a guide but no C header'}")
            continue
        cells = [(r["name"], r[os_]) for r in rec["operations"] + rec["behaviors"] if r[os_] is not None]
        if page is None:
            if cells or rec["excluded"].get(os_) or rec["other_functions"].get(os_) or rec["reviewed"].get(os_):
                out.append(f"{label}: no guide and no C header, but the record describes the OS")
            continue
        sections = {s.id: s for s in page.sections}
        used: set[str] = set()

        def point(row, names: dict | None, kind: str):
            for name, sid in (names or {}).items():
                used.add(sid)
                if sid not in sections:
                    out.append(f"{label}: {row!r}: no section {sid} in the guide")
                    continue
                text = "\n".join(sections[sid].own)
                words = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", name)
                lost = [w for w in words if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(w)}(?![A-Za-z0-9_])", text)]
                if lost:
                    out.append(f"{label}: {row!r}: the section {sid} does not name {kind} {' '.join(lost)}")

        shown: set[str] = set()
        for row in rec["operations"]:
            cell = row[os_]
            if cell is None:
                continue
            point(row["name"], cell.get("api"), "the API")
            if "section" in cell:
                point(row["name"], {"": cell["section"]}, "")
            point(row["name"], cell["c"], "the C function")
            shown |= set(cell["c"] or {})
        for sid in cited_sections(f, os_):
            used.add(sid)
            if sid not in sections:
                out.append(f"{label}: the behaviors point to no section {sid} in the guide")

        # The C functions: each is in an operation, or was seen and accepted.
        declared, other = set(head["functions"]), rec["other_functions"].get(os_, [])
        for fn in sorted(shown - declared):
            out.append(f"{label}: the operations name {fn}, which the header does not declare")
        for fn in sorted(set(other) - declared):
            out.append(f"{label}: other_functions has {fn}, which the header does not declare")
        for fn in sorted(set(other) & shown):
            out.append(f"{label}: {fn} is in an operation and in other_functions")
        for fn in sorted(declared - shown - set(other)):
            out.append(f"{label}: {fn} is new: put it in an operation, or accept it with --other (spec_pages.py diff {f.name})")

        # The sections: each with a body is in a table, or is excluded with a reason.
        excluded = rec["excluded"].get(os_, {})
        for sid, reason in excluded.items():
            if sid not in sections:
                out.append(f"{label}: excluded has {sid}, which the guide does not have")
            elif sid in used:
                out.append(f"{label}: excluded has {sid}, which a table points to")
            elif not _has_body(sections[sid]):
                out.append(f"{label}: excluded has {sid}, which has no text of its own and needs no entry")
            if reason not in REASONS:
                out.append(f"{label}: excluded {sid}: the reason is one of {', '.join(REASONS)}")
        if "c-abi" in excluded:
            out.append(f"{label}: c-abi holds contracts and cannot be excluded")
        for sid, s in sections.items():
            if sid not in used and sid not in excluded and _has_body(s):
                out.append(f"{label}: no table points to the section {sid} ({s.title}): add it to a row, or exclude it")

        # The contracts: the record was compared with the English text of today.
        reviewed, today = rec["reviewed"].get(os_, {}), section_hashes(f, os_)
        for sid, now in today.items():
            if reviewed.get(sid) != now:
                was = "never compared" if sid not in reviewed else "changed since it was compared"
                out.append(f"{label}: the section {sid} was {was} with the record (spec_pages.py diff {f.name})")
        for sid in reviewed:
            if sid not in today:
                out.append(f"{label}: reviewed has {sid}, which no table points to (spec_pages.py accept {f.name})")
    rows = {r["name"]: r for r in rec["behaviors"]}
    for name in REQUIRED_BEHAVIORS:
        if name not in rows:
            out.append(f"{where}: the behaviors need the row {name!r}")
    if "C ABI contracts" in rows:
        for os_ in f.guides:
            cell = rows["C ABI contracts"][os_]
            if cell is None or "c-abi" not in cell["sections"]:
                out.append(f"{where}: {os_}: the row 'C ABI contracts' must point to c-abi")
    return out


def check(paths: Paths = Paths()) -> list[str]:
    """What is wrong. A missing or draft page is wrong too: the site would go out without the specification of a
    feature whose guides it publishes."""
    problems: list[str] = []
    names = features(paths)
    pages = {p.stem for p in (paths.docs / "spec").glob("*.md")}
    for name in GENERAL_PAGES:
        if name in names:
            problems.append(f"{name}: a feature has the name of a general page of the specification (GENERAL_PAGES)")
        elif name in pages and docs_source.parse(paths.page(name)).front.get("draft") is True:
            problems.append(f"spec/{name}.md is a draft: the site would not have it")
    for extra in sorted({p.stem for p in paths.records.glob("*.json")} | (pages - set(GENERAL_PAGES))):
        if extra not in names:
            problems.append(f"{extra}: a specification of a feature that no guide describes")
    for name in names:
        path = paths.page(name)
        if not path.is_file():
            problems.append(f"spec/{name}.md is missing: every feature with a guide has a specification")
            continue
        text = path.read_text(encoding="utf-8")
        if docs_source.parse(path, text).front.get("draft") is True:
            problems.append(f"spec/{name}.md is a draft: the site would not have the specification of {name}")
            continue
        try:
            f = read(paths, name)
            found = record_problems(f)
            # A record that does not fit makes a page that does not either; say the cause only.
            if not found and page_text(f, text) != text:
                found = [f"spec/{name}.md: the tables are not those of the record and the headers (spec_pages.py write {name})"]
            problems += found
        except RecordError as e:
            problems += str(e).split("\n")
    return problems


# --- diff and accept ----------------------------------------------------------------------------------------

def diff(paths: Paths, feature: str, out=None) -> int:
    out = out or sys.stdout
    f = read(paths, feature)
    quiet = True
    for os_ in f.guides:
        shown = {fn for r in f.record["operations"] if r[os_] for fn in (r[os_]["c"] or {})}
        known = shown | set(f.record["other_functions"].get(os_, []))
        declared = set(f.headers[os_]["functions"]) if f.headers[os_] else set()
        for mark, names in (("+", declared - known), ("-", known - declared)):
            for fn in sorted(names):
                quiet = False
                print(f"{os_}: {mark} {fn}", file=out)
        rel = paths.guide(os_, feature).relative_to(paths.docs).as_posix()
        history = None
        by_id = {s.id: s for s in f.guides[os_].sections}
        for sid, today in section_hashes(f, os_).items():
            now, old = by_id[sid], f.record["reviewed"].get(os_, {}).get(sid)
            if old == today:
                continue
            quiet = False
            rows = [r["name"] for r in f.record["behaviors"] if r[os_] and sid in r[os_]["sections"]]
            rows += [r["name"] for r in f.record["operations"] if sid in operation_sections(r[os_])]
            print(f"\n=== {os_}: {sid} ({now.title}); rows: {', '.join(rows)}", file=out)
            then = None
            if old:
                if history is None:
                    history = [docs_source.parse(paths.docs / rel, t) for _, t in
                               translation_status.english_history(rel, paths.docs, paths.root)]
                then = next((s.own for pg in history for s in pg.sections if s.id == sid and s.hash == old), None)
            if then is None:
                print("--- " + ("never compared" if not old else f"no committed text has the recorded hash {old}")
                      + ": the section now, whole", file=out)
                print("\n".join(now.own), file=out)
            else:
                out.writelines(difflib.unified_diff([l + "\n" for l in then], [l + "\n" for l in now.own], "then", "now", n=2))
    if quiet:
        print(f"{feature}: nothing changed since the record was accepted", file=out)
    return 0


def accepted(f: Feature, other: list[str] = ()) -> dict:
    """The record with reviewed as the guides are today, and other_functions as before plus what `other` names. A new
    function that neither a row nor `other` names stops this: accepting must not make an operation disappear."""
    rec = dict(f.record)
    rec["other_functions"], rec["reviewed"] = {}, {}
    unplaced, matched = [], set()
    for os_ in f.guides:
        shown = {fn for r in rec["operations"] if r[os_] for fn in (r[os_]["c"] or {})}
        before = set(f.record["other_functions"].get(os_, []))
        rec["other_functions"][os_] = []
        for fn in f.headers[os_]["functions"] if f.headers[os_] else []:
            hits = {p for p in other if fnmatch.fnmatchcase(fn, p)}
            if fn in shown:
                continue
            matched |= hits
            if fn in before or hits:
                rec["other_functions"][os_].append(fn)
            else:
                unplaced.append(f"{os_}: {fn}")
        rec["reviewed"][os_] = section_hashes(f, os_)
    if unplaced:
        raise RecordError("not accepted. Put each in an operation, or name it with --other when it is none:\n  " + "\n  ".join(unplaced))
    if set(other) - matched:
        raise RecordError(f"not accepted: --other {' '.join(sorted(set(other) - matched))} names no function outside the operations")
    return rec


def write(paths: Paths, names: list[str]) -> None:
    for name in names:
        f = read(paths, name)
        path = paths.page(name)
        text = page_text(f, path.read_text(encoding="utf-8"))
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path.relative_to(paths.root)}")


def main(argv=None, paths: Paths = Paths()) -> int:
    ap = argparse.ArgumentParser(description="Write and check the specification pages.")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("write").add_argument("features", nargs="*")
    sub.add_parser("check")
    sub.add_parser("diff").add_argument("feature")
    accept = sub.add_parser("accept")
    accept.add_argument("feature")
    accept.add_argument("--other", nargs="+", default=[], metavar="PATTERN")
    args = ap.parse_args(argv)
    try:
        if args.command == "write":
            write(paths, args.features or sorted(p.stem for p in paths.records.glob("*.json")))
        elif args.command == "diff":
            return diff(paths, args.feature)
        elif args.command == "accept":
            diff(paths, args.feature)
            f = read(paths, args.feature)
            (paths.records / f"{args.feature}.json").write_text(dump(accepted(f, args.other)), encoding="utf-8")
            print(f"\naccepted: website/spec/{args.feature}.json")
        else:
            problems = check(paths)
            for p in problems:
                print("PROBLEM", p)
            print(f"{len(problems)} problems")
            return 1 if problems else 0
    except RecordError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
