"""Read the documentation site's Markdown source (website/src/content/docs/).

Shared by the checkers and the translation tools, so that all of them read a page, its sections and its
version marks the same way (stage 1 design v2 of artifact/topics/manual-website, 3.1, 3.2 and 5.2).

- A heading carries its id in an HTML comment on the line right before it:
      <!-- id: copy-sensitive -->                  (English)
      <!-- id: copy-sensitive src: 3f2a9c1b -->    (a translation: the hash of the English section it follows)
- A section's own part is its heading line and what follows, up to the next heading's id comment (or the next
  heading), without trailing blank lines. Child sections are not part of it.
- The intro is the title and the text before the first heading.
- Version marks {{release}} and {{lib.<os>}} take their values from website/release.json.

The hash a translation records (HASH_VERSION 1): the first 8 hex digits of the SHA-256 of the section's own part,
its lines joined with "\n", exactly as written (version marks unreplaced, no id comment, no child section).
Any change of those bytes, a re-wrap or a trailing space included, makes the translation stale; the update tool
shows the English diff since the hash last matched, so a change that needs no new translation is confirmed by
writing the new hash after reading that diff. The intro hash is the same over the English page's front matter
title followed by its intro lines.

What this reads is a restricted Markdown, and what it does not read stops the checks instead of being passed:
headings start at column 0 (no indented heading, none inside a list or a quote), and the front matter holds
only the keys below with JSON values.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

HASH_VERSION = 1
FENCE = re.compile(r"^ {0,3}(`{3,}(?!.*`)|~{3,})")  # CommonMark: indented 3 at most; a ``` info has no backtick
HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
NESTED_HEADING = re.compile(r"^(?:\s+|(?:\s*>\s*)+|\s*(?:[-*+]|\d+[.)])\s+)#{1,6}[ \t]")
ID_COMMENT = re.compile(r"^<!-- id: ([^ ]+)(?: src: ([0-9a-f]{8}))? -->$")
ANY_ID_COMMENT = re.compile(r"^\s*<!--\s*id:")
MARK = re.compile(r"\{\{(release|lib\.[a-z]+)\}\}")
# Anything that looks like a mark (letters, digits, dots, spaces between {{ }}) must be a known one, so that a
# typo such as {{relese}} or {{lib.iOS}} stops the build instead of reaching the page. {{1, 2}} in C++ is not one.
MARK_LIKE = re.compile(r"\{\{\s*([A-Za-z][A-Za-z0-9_.]*)\s*\}\}")
FRONT_KEYS = {"title": str, "description": str, "draft": bool, "sidebar": {"label": str, "order": int}, "translation": {"intro": str}}


def short_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


@dataclass
class Section:
    id: str
    src: str | None
    level: int
    title: str
    comment_line: int  # 0-based index in Page.lines
    heading_line: int
    end_line: int  # exclusive: the next section's comment line, or the end of the page
    own: list[str] = field(default_factory=list)

    @property
    def hash(self) -> str:
        return short_hash("\n".join(self.own))


@dataclass
class Page:
    path: Path
    front: dict
    front_lines: int  # number of lines of the front matter block, fences included (0 when none)
    lines: list[str]  # the whole file
    sections: list[Section]
    errors: list[str]

    @property
    def intro(self) -> list[str]:
        start = self.front_lines
        end = self.sections[0].comment_line if self.sections else len(self.lines)
        body = self.lines[start:end]
        while body and not body[0].strip():
            body = body[1:]
        while body and not body[-1].strip():
            body = body[:-1]
        return body

    @property
    def intro_hash(self) -> str:
        return short_hash("\n".join([str(self.front.get("title", ""))] + self.intro))


def parse_front(lines: list[str]) -> tuple[dict, int, list[str]]:
    """The front matter this site writes: `key: value` and one level of nesting by two spaces, the keys of
    FRONT_KEYS only, and every value JSON (strings in double quotes, integers, true/false)."""
    if not lines or lines[0] != "---":
        return {}, 0, []
    errors: list[str] = []
    out: dict = {}
    parent: dict | None = None
    parent_spec: dict | None = None
    for i in range(1, len(lines)):
        line = lines[i]
        if line == "---":
            return out, i + 1, errors
        m = re.match(r"^( {0,2})([A-Za-z_][A-Za-z0-9_]*):(?: (.*))?$", line)
        if not m:
            errors.append(f"front matter line {i + 1}: {line!r}")
            continue
        indent, key, value = m.groups()
        target = out if not indent else parent
        spec = FRONT_KEYS if not indent else parent_spec
        if target is None or not isinstance(spec, dict) or key not in spec:
            errors.append(f"front matter line {i + 1}: key {key!r} is not one this site uses")
            continue
        if value is None:
            if not isinstance(spec[key], dict):
                errors.append(f"front matter line {i + 1}: {key} needs a value")
                continue
            target[key] = {}
            parent, parent_spec = target[key], spec[key]
            continue
        try:
            v = json.loads(value)
        except json.JSONDecodeError:
            errors.append(f"front matter line {i + 1}: {value!r} is not a JSON value")
            continue
        if isinstance(spec[key], dict) or type(v) is not spec[key]:
            errors.append(f"front matter line {i + 1}: {key} has the wrong kind of value")
            continue
        target[key] = v
    return out, 0, ["front matter is not closed"]


def parse(path: Path, text: str | None = None) -> Page:
    text = path.read_text(encoding="utf-8") if text is None else text
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    front, front_lines, errors = parse_front(lines)
    sections: list[Section] = []
    fence: str | None = None
    pending: tuple[int, str, str | None] | None = None  # the id comment waiting for its heading
    for i in range(front_lines, len(lines)):
        line = lines[i]
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and line.strip() == m.group(1):
                fence = None
            continue
        if m:
            fence = m.group(1)
            if pending:
                errors.append(f"line {pending[0] + 1}: id comment not followed by a heading")
                pending = None
            continue
        c = ID_COMMENT.match(line)
        if c:
            if pending:
                errors.append(f"line {pending[0] + 1}: id comment not followed by a heading")
            pending = (i, c.group(1), c.group(2))
            continue
        if ANY_ID_COMMENT.match(line):
            errors.append(f"line {i + 1}: malformed id comment {line!r}")
            continue
        if NESTED_HEADING.match(line):
            errors.append(f"line {i + 1}: an indented or nested heading (not supported): {line.strip()!r}")
            continue
        h = HEADING.match(line)
        if h:
            if not pending or pending[0] != i - 1:
                errors.append(f"line {i + 1}: heading without an id comment right before it")
                comment = i
                sid, src = "", None
            else:
                comment, sid, src = pending
            sections.append(Section(sid, src, len(h.group(1)), h.group(2), comment, i, 0))
            pending = None
            continue
        if pending:
            errors.append(f"line {pending[0] + 1}: id comment not followed by a heading")
            pending = None
    if pending:
        errors.append(f"line {pending[0] + 1}: id comment not followed by a heading")
    for k, s in enumerate(sections):
        s.end_line = sections[k + 1].comment_line if k + 1 < len(sections) else len(lines)
        own = lines[s.heading_line : s.end_line]
        while own and not own[-1].strip():
            own = own[:-1]
        s.own = own
    seen: dict[str, int] = {}
    for s in sections:
        if not s.id:
            continue
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", s.id):
            errors.append(f"line {s.comment_line + 1}: id {s.id!r} is not lower case letters, digits and '-'")
        if s.id in seen:
            errors.append(f"line {s.comment_line + 1}: id {s.id!r} also on line {seen[s.id] + 1}")
        seen[s.id] = s.comment_line
    return Page(path, front, front_lines, lines, sections, errors)


OSES = ("android", "ios", "macos", "windows")
VERSION = re.compile(r"^\d+\.\d+\.\d+$")


def release_values(release_json: Path) -> dict[str, str]:
    """The values of website/release.json: {"release": "x.y.z", "lib": {one "x.y.z" for each OS}}."""
    data = json.loads(release_json.read_text(encoding="utf-8"))
    if set(data) != {"release", "lib"} or set(data["lib"]) != set(OSES):
        raise ValueError(f"{release_json}: keys must be release and lib.{{{', '.join(OSES)}}}")
    values = {"release": data["release"]}
    for os_name, version in data["lib"].items():
        values[f"lib.{os_name}"] = version
    for k, v in values.items():
        if not isinstance(v, str) or not VERSION.match(v):
            raise ValueError(f"{release_json}: {k} is not a version x.y.z: {v!r}")
    return values


def apply_release(text: str, values: dict[str, str]) -> str:
    """Replace the version marks. An unknown mark is an error, not left as text."""

    def one(m: re.Match) -> str:
        if m.group(1) not in values or m.group(0) != "{{" + m.group(1) + "}}":
            raise KeyError(f"unknown version mark {m.group(0)}")
        return values[m.group(1)]

    return MARK_LIKE.sub(one, text)
