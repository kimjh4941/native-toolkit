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
from urllib.parse import urlsplit

HASH_VERSION = 1
LANGS = ("ja", "ko")  # the translations, each a folder; English is the root
OSES = ("android", "ios", "macos", "windows")
FENCE = re.compile(r"^ {0,3}(`{3,}(?!.*`)|~{3,})")  # CommonMark: indented 3 at most; a ``` info has no backtick
HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
NESTED_HEADING = re.compile(r"^(?:\s+|(?:\s*>\s*)+|\s*(?:[-*+]|\d+[.)])\s+)#{1,6}[ \t]")
ID_COMMENT = re.compile(r"^<!-- id: ([^ ]+)(?: src: ([0-9a-f]{8}))? -->$")
ANY_ID_COMMENT = re.compile(r"^\s*<!--\s*id:")
REFERENCE_DEFINITION = re.compile(r"^ {0,3}\[[^\]]+\]:\s*\S")
MARK = re.compile(r"\{\{(release|lib\.[a-z]+)\}\}")
# Anything that looks like a mark (letters, digits, dots, spaces between {{ }}) must be a known one, so that a
# typo such as {{relese}} or {{lib.iOS}} stops the build instead of reaching the page. {{1, 2}} in C++ is not one.
MARK_LIKE = re.compile(r"\{\{\s*([A-Za-z][A-Za-z0-9_.]*)\s*\}\}")
# What is left of a mark with its braces wrong ({{lib.ios}, {lib.ios}}, {{lib.ios}}}) once the marks are replaced.
BROKEN_MARK = re.compile(r"\{\s*(?:release|lib\.[A-Za-z]+)\b|\b(?:release|lib\.[A-Za-z]+)\s*\}")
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
    fence_line = 0
    pending: tuple[int, str, str | None] | None = None  # the id comment waiting for its heading
    for i in range(front_lines, len(lines)):
        line = lines[i]
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and line.strip() == m.group(1):
                fence = None
            continue
        if m:
            fence, fence_line = m.group(1), i
            if pending:
                errors.append(f"line {pending[0] + 1}: id comment not followed by a heading")
                pending = None
            continue
        if REFERENCE_DEFINITION.match(line):
            errors.append(f"line {i + 1}: a reference-style link definition (not supported; write the link inline)")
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
    if fence:
        errors.append(f"line {fence_line + 1}: a code block that is not closed")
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


VERSION = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass
class Kind:
    lang: str          # "en", or one of LANGS
    kind: str          # overview, os-index, migrate, feature, spec
    os: str | None     # one of OSES for the guide pages
    name: str | None   # the page's name in its folder (clipboard, migrate-2-0, share)


def classify(rel: str) -> Kind | None:
    """What a page is, from its path under website/src/content/docs/; None for a place the site does not have
    (an unknown language or OS folder, a page outside guide/<os>/ and spec/), which the checks stop on."""
    parts = rel.split("/")
    lang = "en"
    if parts[0] in LANGS:
        lang, parts = parts[0], parts[1:]
    if not parts[-1].endswith(".md"):
        return None
    if parts == ["index.md"]:
        return Kind(lang, "overview", None, None)
    if len(parts) == 2 and parts[0] == "spec":
        return Kind(lang, "spec", None, parts[1][:-3])
    if len(parts) == 3 and parts[0] == "guide" and parts[1] in OSES:
        name = parts[2][:-3]
        kind = "os-index" if name == "index" else "migrate" if name.startswith("migrate-") else "feature"
        return Kind(lang, kind, parts[1], name)
    return None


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


# --- the shape of a section, for comparing a translation with English (3.2, 3.3) -------------------------------

SLASH_LANGS = {"c", "cpp", "c++", "kotlin", "kt", "swift", "java", "groovy", "gradle", "kts", "objc", "js", "ts"}
HASH_LANGS = {"cmake", "sh", "bash", "shell", "powershell", "ps1", "yaml", "toml", "properties", "python"}
XML_LANGS = {"xml", "html", "plist"}
# A link's destination, bare or in <...>, with an optional title ("t", 't' or (t)) after it (CommonMark).
DEST = r"\(\s*(?:<([^<>\n]*)>|([^()\s<>]*))(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^()]*\)))?\s*\)"
LINK = re.compile(r"\]" + DEST)
RAW_URL = re.compile(r"<(?:a|img)\b[^>]*?\s(?:href|src)\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s\"'=<>`]+))", re.I)
IMAGE = re.compile(r"!\[[^\]]*\]" + DEST)


def destinations(pattern: re.Pattern, text: str) -> list[str]:
    """The destinations LINK or IMAGE finds in text."""
    return [m.group(1) if m.group(1) is not None else m.group(2) for m in pattern.finditer(text)]
NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:(?:\.|::|->)[A-Za-z_][A-Za-z0-9_]*)*(?:\([^()`]*\))?$")
INLINE_CODE = re.compile(r"(`+)(?:(?!\1).)+?\1")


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
    """A code block's lines without comments and blank lines, trailing spaces removed (3.3: a translation may
    translate the comments, nothing else). The comment syntax comes from the block's language; a block of
    another or no language is compared as it is. Known limit: in the `#` languages, a `#` inside an unquoted
    word (`${x#y}`, a URL's #frag) also starts a comment; review this before such a block is written. A
    language whose comments this cannot read must be compared as it is, not given another's rule."""
    if lang in SLASH_LANGS:
        body = _strip(body, "//", ("/*", "*/"))
    elif lang in HASH_LANGS:
        # cmake has no single-quoted strings; the shells, Python, YAML, TOML and PowerShell do
        body = _strip(body, "#", None, quotes='"' if lang == "cmake" else "\"'")
    elif lang in XML_LANGS:
        body = _strip(body, None, ("<!--", "-->"), quotes="")  # text like Don't is not a string in XML
    return [line.rstrip() for line in body.split("\n") if line.strip()]


@dataclass
class Shape:
    level: int
    code: list[tuple[str, tuple[str, ...]]]  # (language, lines without comments), in order
    images: list[str]  # in order
    links: list[str]  # targets in the site outside code, sorted (a translation may reorder a sentence)
    hosts: list[str]  # the hosts of links to other sites, sorted: a translation may use the page of the
                      # same site in its language (developer.apple.com/jp/...), not another site
    names: set[str] = field(default_factory=set)  # inline code that reads as a name (`loadItem`, `Foo.bar()`):
                      # a translation keeps every one and may add more (it may name in code what English says in words)


def shape(section: Section) -> Shape:
    """What a translation must keep of its English section while the two hashes match."""
    return shape_of(section.level, section.own[1:])


def shape_of(level: int, lines: list[str]) -> Shape:
    """The shape of some lines of body text (a section without its heading line, or a page's intro)."""
    code: list[tuple[str, tuple[str, ...]]] = []
    text: list[str] = []
    fence: str | None = None
    lang = ""
    body: list[str] = []
    names: set[str] = set()
    for line in lines:
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and line.strip() == m.group(1):
                code.append((lang, tuple(code_only("\n".join(body), lang))))
                fence, body = None, []
            else:
                body.append(line)
            continue
        if m:
            fence = m.group(1)
            lang = line.strip()[len(fence):].strip().split(" ")[0].lower()
            continue
        names.update(c for c in (m.group(0).strip("`").strip() for m in INLINE_CODE.finditer(line)) if NAME.match(c))
        text.append(INLINE_CODE.sub("", line))
    if fence:  # an unclosed block runs to the end, as in CommonMark
        code.append((lang, tuple(code_only("\n".join(body), lang))))
    joined = "\n".join(text)
    images = destinations(IMAGE, joined) + [next(g for g in m.groups() if g is not None) for m in RAW_URL.finditer(joined) if m.group(0).lower().startswith("<img")]
    links = destinations(LINK, joined) + [next(g for g in m.groups() if g is not None) for m in RAW_URL.finditer(joined)]
    outside = [u for u in links if re.match(r"^[a-z][a-z0-9+.-]*:|^//", u, re.I)]
    inside = [u for u in links if u not in outside]
    hosts = [(urlsplit(u).hostname or urlsplit(u).scheme or u).lower() for u in outside]
    return Shape(level, code, images, sorted(inside), sorted(hosts), names)


def shape_differences(en: Section, tr: Section) -> list[str]:
    """How a translated section differs in shape from its English section (empty when it keeps it)."""
    return shape_compare(shape(en), shape(tr))


def shape_compare(a: Shape, b: Shape) -> list[str]:
    """How shape b (a translation) differs from shape a (English)."""
    out = []
    if a.level != b.level:
        out.append(f"heading level {b.level}, English {a.level}")
    if [l for l, _ in a.code] != [l for l, _ in b.code]:
        out.append(f"code blocks {[l for l, _ in b.code]}, English {[l for l, _ in a.code]}")
    else:
        for k, ((lang, x), (_, y)) in enumerate(zip(a.code, b.code)):
            if x != y:
                first = next((i for i in range(max(len(x), len(y))) if i >= len(x) or i >= len(y) or x[i] != y[i]), 0)
                out.append(f"code block {k + 1} ({lang or 'no language'}) differs without comments, from line {first + 1}")
    if a.images != b.images:
        out.append(f"images {b.images}, English {a.images}")
    if a.links != b.links:
        out.append(f"link targets {sorted(set(b.links) - set(a.links)) or 'fewer'}, English {sorted(set(a.links) - set(b.links)) or 'fewer'}")
    if a.hosts != b.hosts:
        out.append(f"links to other sites {b.hosts}, English {a.hosts}")
    if a.names - b.names:
        out.append(f"inline code names English has and the translation lacks: {sorted(a.names - b.names)}")
    return out

