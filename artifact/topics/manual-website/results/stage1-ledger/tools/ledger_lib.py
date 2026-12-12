"""Shared parsing for the one-time move of manual/1.15.0 into website/ (stage 1 design v2, chapter 4).

Not used by any checker: this is the record of how the move was made.

- split(): every line of a manual file belongs to exactly one unit
- github_slug(): the anchors GitHub (and the manual's own links) use
- code_only(): a code block without its comments, for comparing languages (design v2, 3.3)
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field

FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")  # a closing #'s needs a space before it
LIST_ITEM = re.compile(r"^([-*+]|\d+[.)])[ \t]+")
HR = re.compile(r"^(-{3,}|\*{3,}|_{3,})[ \t]*$")
TABLE_SEP = re.compile(r"^\|?[ \t]*:?-{3,}:?[ \t]*(\|[ \t]*:?-{3,}:?[ \t]*)*\|?[ \t]*$")


@dataclass
class Unit:
    file: str
    n: int
    type: str  # heading paragraph item table_row table_sep code html hr quote blank
    start: int  # 1-based, inclusive
    end: int
    lines: list[str]
    section: int = 0  # ordinal of the heading this unit is under (0: before the first heading)
    level: int = 0  # heading level, for headings
    title: str = ""  # heading text, for headings
    lang: str = ""  # code fence language, for code
    children: list[tuple[int, int]] = field(default_factory=list)  # nested list item line ranges

    @property
    def id(self) -> str:
        return f"{self.file}#{self.n}"

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    @property
    def sha(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()


def split(name: str, text: str) -> list[Unit]:
    text = text.lstrip("﻿")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    units: list[Unit] = []
    i = 0
    section = 0

    def add(kind: str, a: int, b: int, **kw) -> Unit:
        u = Unit(name, len(units) + 1, kind, a + 1, b + 1, lines[a : b + 1], section, **kw)
        units.append(u)
        return u

    while i < len(lines):
        line = lines[i]
        m = FENCE.match(line)
        if m:
            fence = m.group(2)
            j = i + 1
            while j < len(lines) and not re.match(rf"^\s*{re.escape(fence[0])}{{{len(fence)},}}\s*$", lines[j]):
                j += 1
            if j >= len(lines):
                raise ValueError(f"{name}:{i + 1}: unclosed code fence")
            add("code", i, j, lang=m.group(3).strip().lower())
            i = j + 1
            continue
        if line.strip() == "":
            add("blank", i, i)
            i += 1
            continue
        h = HEADING.match(line)
        if h:
            section += 1
            add("heading", i, i, level=len(h.group(1)), title=h.group(2))
            i += 1
            continue
        if HR.match(line):
            add("hr", i, i)
            i += 1
            continue
        if line.startswith(">"):
            j = i
            while j + 1 < len(lines) and lines[j + 1].startswith(">"):
                j += 1
            add("quote", i, j)
            i = j + 1
            continue
        if line.lstrip().startswith("|"):
            add("table_sep" if TABLE_SEP.match(line.strip()) else "table_row", i, i)
            i += 1
            continue
        if LIST_ITEM.match(line):
            j = i
            children = []
            while j + 1 < len(lines) and lines[j + 1].strip() and (lines[j + 1].startswith((" ", "\t"))):
                j += 1
                if LIST_ITEM.match(lines[j].lstrip()):
                    children.append((j + 1, j + 1))
                elif children:
                    children[-1] = (children[-1][0], j + 1)
            add("item", i, j, children=children)
            i = j + 1
            continue
        if line.lstrip().startswith("<!--"):
            # CommonMark HTML block type 2: ends at the line with -->, not at a blank line
            j = i
            while "-->" not in lines[j][lines[j].find("<!--") + 4 if j == i else 0 :]:
                j += 1
                if j >= len(lines):
                    raise ValueError(f"{name}:{i + 1}: unclosed HTML comment")
            add("html", i, j)
            i = j + 1
            continue
        if line.lstrip().startswith("<"):
            j = i
            while j + 1 < len(lines) and lines[j + 1].strip():
                j += 1
            add("html", i, j)
            i = j + 1
            continue
        j = i
        while (
            j + 1 < len(lines)
            and lines[j + 1].strip()
            and not HEADING.match(lines[j + 1])
            and not FENCE.match(lines[j + 1])
            and not LIST_ITEM.match(lines[j + 1])
            and not lines[j + 1].lstrip().startswith(("|", ">", "<"))
            and not HR.match(lines[j + 1])
        ):
            j += 1
        add("paragraph", i, j)
        i = j + 1
    covered = sum(u.end - u.start + 1 for u in units)
    if covered != len(lines):
        raise ValueError(f"{name}: units cover {covered} of {len(lines)} lines")
    return units


# --- anchors -------------------------------------------------------------------

def github_slug(title: str) -> str:
    """The anchor GitHub makes from a heading (github-slugger): lower case, punctuation removed,
    spaces to '-'. Letters and numbers of every script are kept."""
    # inline HTML is removed outside code spans only (`dist/<version>/` keeps <version>)
    parts = title.split("`")
    for k in range(0, len(parts), 2):
        p = re.sub(r"<[^>]+>", "", parts[k])
        p = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", p)
        parts[k] = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", p)
    s = "".join(parts).lower()
    out = []
    for ch in s:
        cat = unicodedata.category(ch)
        if ch in " -_" or cat[0] in ("L", "N") or cat == "Mn" or cat == "Mc":
            out.append("-" if ch == " " else ch)
    return "".join(out)


def anchors(units: list[Unit]) -> dict[int, str]:
    """{heading section ordinal: GitHub anchor}, with -1, -2 for repeats, as GitHub does."""
    seen: dict[str, int] = {}
    result = {}
    for u in units:
        if u.type != "heading":
            continue
        base = github_slug(u.title)
        slug = base
        if base in seen:
            seen[base] += 1
            slug = f"{base}-{seen[base]}"
            while slug in seen:
                seen[base] += 1
                slug = f"{base}-{seen[base]}"
        seen.setdefault(slug, 0)
        result[u.section] = slug
    return result


# --- code comparison --------------------------------------------------------------

SLASH_LANGS = {"c", "cpp", "c++", "kotlin", "kt", "swift", "java", "groovy", "gradle", "kts", "objc", "js", "ts"}
HASH_LANGS = {"cmake", "sh", "bash", "shell", "powershell", "ps1", "yaml", "toml", "properties", "python"}
XML_LANGS = {"xml", "html", "plist"}


def _strip(code: str, line_comment: str | None, block: tuple[str, str] | None, quotes: str = "\"'") -> str:
    out = []
    i = 0
    n = len(code)
    quote = None
    while i < n:
        ch = code[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(code[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in quotes:
            quote = ch
            out.append(ch)
            i += 1
            continue
        if block and code.startswith(block[0], i):
            j = code.find(block[1], i + len(block[0]))
            i = n if j < 0 else j + len(block[1])
            continue
        if line_comment and code.startswith(line_comment, i):
            j = code.find("\n", i)
            i = n if j < 0 else j
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def code_only(body: str, lang: str) -> list[str]:
    """The code lines without comments and blank lines, trailing spaces removed.
    An unknown language is compared as it is."""
    if lang in SLASH_LANGS:
        body = _strip(body, "//", ("/*", "*/"))
    elif lang in HASH_LANGS:
        body = _strip(body, "#", None, quotes='"')
    elif lang in XML_LANGS:
        body = _strip(body, None, ("<!--", "-->"), quotes="")  # text like Don't is not a string in XML
    return [line.rstrip() for line in body.split("\n") if line.strip()]


def code_body(u: Unit) -> str:
    return "\n".join(u.lines[1:-1])


IMG_SRC = re.compile(r'src="([^"]+)"')
TICKED = re.compile(r"`([^`\n]+)`")


def images(u: Unit) -> list[str]:
    return IMG_SRC.findall(u.text)


def ticked_names(u: Unit) -> set[str]:
    """Names in backticks that look like code (no spaces, ASCII), for checking a translated unit."""
    return {t for t in TICKED.findall(u.text) if t.isascii() and " " not in t.strip()}
