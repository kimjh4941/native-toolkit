"""Is an API reference tree whole? (stage 3 design v2 of artifact/topics/manual-website, 4.2)

Dokka, DocC and Doxygen end with success when half of their input is missing, and a published API reference is never
made again for the same version. So the public names are taken from the source, or from the compiler, and looked for
in what was made. No count is kept by hand.

Each function returns what is wrong, as text; nothing wrong is an empty list. A check that found no name to look for
says so: it is not a tree without gaps.
"""
from __future__ import annotations

import json
import os
import posixpath
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
# Kotlin's comments and its strings, found together: a string may hold "//", and a raw one whole declarations.
KOTLIN_TEXT = re.compile(r'''"{3}.*?"{3,}|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])+'|/\*.*?\*/|//[^\n]*''', re.S)
ANCHOR = re.compile(r"""\s(?:id|name)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
LINK = re.compile(r"""<(?:a|img|link|script|iframe|area)\b[^>]*?\s(?:href|src)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
ELSEWHERE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#|$)", re.I)

KOTLIN_PACKAGE = re.compile(r"^package\s+([\w.]+)", re.M)
KOTLIN_TYPE = re.compile(r"^((?:@[\w.]+(?:\([^)]*\))?\s+|(?:public|internal|private|abstract|open|sealed|data|enum|annotation|value|fun|final|expect|actual)\s+)*)"
                         r"(?:class|interface|object)\s+(\w+)", re.M)
GUARD = re.compile(r"\s*#ifndef[ \t]+(\w+)[ \t]*\n\s*#define[ \t]+\1[ \t]*$", re.M)
HEADER_PAGE = re.compile(r"<title>[^<]*?([^\s<]+) File Reference</title>")
# The entry page that build_api.py gives a Doxygen tree; Doxygen also makes it a page of its own (build_api.py).
ENTRY_PAGE_FILE = "mainpage.md"
C_NAME = re.compile(r"\b(?:ntk|NTK)_\w+\b")
CPP_TYPE = re.compile(r"^\s*(?:template\s*<[^>]*>\s*)?(?:class|struct|enum class|enum)\s+(?:\[\[\w+\]\]\s+)?(\w+)\s*(?:final\s*)?(?::[^:;{]*)?\{", re.M)
HIDDEN_NAMESPACE = re.compile(r"^namespace\s+(?:\w+::)*detail\s*\{.*?^\}", re.M | re.S)


def link_targets(html: str) -> list[str]:
    """The targets of a page's links, without their #fragment."""
    return [re.split(r"[?#]", m.group(1) if m.group(1) is not None else m.group(2))[0] for m in LINK.finditer(html)]


def some(values, limit: int = 5) -> str:
    values = sorted(values)
    return ", ".join(values[:limit]) + (f" and {len(values) - limit} more" if len(values) > limit else "")


def text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def sources_present(root: Path, folder: str) -> list[str]:
    """Every file git has under the folder is in the working tree. A checkout that leaves one out takes it from the
    tools and from the checks below at once, so nothing else would notice."""
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--", folder], capture_output=True, text=True, check=True).stdout
    names = [name for name in listed.split("\0") if name]
    if not names:
        return [f"git has no file under {folder}"]
    missing = [name for name in names if not (root / name).is_file()]
    return [f"{len(missing)} files of {folder} are not in the working tree: {some(missing)}"] if missing else []


def kotlin_types(folder: Path) -> set[tuple[str, str]]:
    """(package, name) of the public types at the top of a file."""
    out = set()
    for path in folder.rglob("*.kt"):
        text = KOTLIN_TEXT.sub(lambda m: "" if m.group(0)[0] == "/" else '""', text_of(path))
        package = KOTLIN_PACKAGE.search(text)
        for m in KOTLIN_TYPE.finditer(text):
            if package and not re.search(r"\b(?:internal|private)\b", m.group(1)):
                out.add((package.group(1), m.group(2)))
    return out


def dokka_slug(name: str) -> str:
    return re.sub(r"[A-Z]", lambda m: "-" + m.group(0).lower(), name)


def check_dokka(tree: Path, module: str, sources: list[Path]) -> tuple[list[str], int]:
    problems, total = [], 0
    for folder in sources:
        types = kotlin_types(folder)
        total += len(types)
        if not types:
            problems.append(f"no public Kotlin type was read from {folder}")
        missing = [f"{package}.{name}" for package, name in types
                   if not (tree / module / package / dokka_slug(name) / "index.html").is_file()]
        if missing:
            problems.append(f"{len(missing)} public types have no page: {some(missing)}")
    index = tree / "scripts/pages.json"
    try:
        places = {page["location"] for page in json.loads(index.read_text(encoding="utf-8"))}
    except (OSError, ValueError, KeyError, TypeError) as error:
        return problems + [f"cannot read the search index scripts/pages.json: {error!r}"], total
    missing = [place for place in places if not (tree / place.split("#")[0]).is_file()]
    if missing or not places:
        problems.append(f"{len(missing)} of the {len(places)} pages of the search index are not there: {some(missing)}")
    return problems + check_links(tree), total


def check_docc(tree: Path, module: str, symbol_graphs: list[Path]) -> tuple[list[str], int]:
    """Every public symbol the compiler listed has its page's data, under the identifier the compiler gave it."""
    public: dict[str, str] = {}
    for path in symbol_graphs:
        graph = json.loads(path.read_text(encoding="utf-8"))
        if graph["module"]["name"] != module:
            continue
        for symbol in graph["symbols"]:
            identifier = symbol["identifier"]["precise"]
            # each `extension` of a type of another module is a symbol too; the type has one page, its members their own
            if symbol.get("kind", {}).get("identifier") == "swift.extension":
                continue
            # a member a type only gets from a protocol's default has a page under the type, not data of its own
            if symbol["accessLevel"] in ("public", "open") and "::SYNTHESIZED::" not in identifier:
                public[identifier] = ".".join(symbol["pathComponents"])
    if not public:
        return [f"the compiler's symbol graphs list no public symbol of {module}"], 0
    problems, documented = [], set()
    for path in sorted((tree / "data/documentation").rglob("*.json")):
        try:
            page = json.loads(path.read_text(encoding="utf-8"))
            documented.add(page.get("metadata", {}).get("externalID"))
        except (OSError, ValueError, AttributeError) as error:
            problems.append(f"{path.relative_to(tree).as_posix()} is not a page's data: {error!r}")
    missing = [name for identifier, name in public.items() if identifier not in documented]
    if missing:
        problems.append(f"{len(missing)} of the {len(public)} public symbols are not documented: {some(missing)}")
    html = {p.relative_to(tree).as_posix()[: -len("/index.html")] for p in (tree / "documentation").rglob("index.html")}
    data = {p.relative_to(tree / "data").as_posix()[: -len(".json")] for p in (tree / "data/documentation").rglob("*.json")}
    if html != data:
        problems.append(f"pages without data or data without a page: {some(html ^ data)}")
    return problems, len(public)


def header_names(folder: Path) -> set[str]:
    """The names a folder of public headers declares: ntk_* and NTK_* of the C ABI, or the types of the C++ API."""
    out = set()
    for path in folder.rglob("*.h"):
        text = COMMENT.sub("", text_of(path))
        names = set(C_NAME.findall(text))
        guard = GUARD.match(text)
        names.discard(guard.group(1) if guard else None)
        out |= names or set(CPP_TYPE.findall(HIDDEN_NAMESPACE.sub("", text)))
    return out


def check_doxygen(tree: Path, sources: list[Path]) -> tuple[list[str], int]:
    # A header's own listing (*_source.html) has every name in it, documented or not.
    words, pages, header_pages = set(), [], set()
    for path in tree.rglob("*.html"):
        if not path.name.endswith("_source.html"):
            text = path.read_text(encoding="utf-8")
            words |= set(re.findall(r"\w+", text))
            found = [name for name in HEADER_PAGE.findall(text) if name != ENTRY_PAGE_FILE]
            pages += found
            if found:
                header_pages.add(path.relative_to(tree).as_posix())
    problems, total = [], 0
    # The C++ API and the C ABI of an OS have a tree each: what the Doxyfile reads besides is in two of them.
    # Two may have one name (Clipboard.h), and a page that does not say its folder could be either: so each header of
    # this tree stands for one page only.
    headers, foreign = [path.as_posix() for folder in sources for path in folder.rglob("*")], []
    for page in sorted(pages, key=len, reverse=True):
        own = next((header for header in headers if header.endswith(f"/{page}")), None)
        if own:
            headers.remove(own)
        else:
            foreign.append(page)
    if foreign:
        problems.append(f"{len(foreign)} headers are not of this tree: {some(foreign)}")
    # The entry page lists every header: without it a reader opens an empty page (sdk-maintenance N36).
    index = tree / "index.html"
    linked = set(link_targets(index.read_text(encoding="utf-8"))) if index.is_file() else set()
    unlisted = sorted(header_pages - linked)
    if unlisted:
        problems.append(f"the entry page index.html does not link to {len(unlisted)} header pages: {some(unlisted)}")
    for folder in sources:
        names = header_names(folder)
        total += len(names)
        if not names:
            problems.append(f"no public name was read from {folder}")
        missing = names - words
        if missing:
            problems.append(f"{len(missing)} of the {len(names)} names of {folder} are not documented: {some(missing)}")
    return problems + check_links(tree) + check_anchors(tree), total


def check_anchors(tree: Path) -> list[str]:
    """Every link of Doxygen's pages to a place on a page reaches it: a name stays in the list at the top of its page
    when the description below is gone. (Dokka's pages find some of their places with JavaScript.)"""
    texts = {p.relative_to(tree).as_posix(): p.read_text(encoding="utf-8") for p in tree.rglob("*.html")}
    anchors = {page: {a or b for a, b in ANCHOR.findall(text)} for page, text in texts.items()}
    broken = set()
    for page, text in texts.items():
        for m in LINK.finditer(text):
            name, _, anchor = (m.group(1) if m.group(1) is not None else m.group(2)).replace("&amp;", "&").partition("#")
            # #index_n: the letters at the top of an index link to letters that have no entry
            if not anchor or (not name and anchor.startswith("index_")):
                continue
            place = posixpath.normpath(posixpath.join(posixpath.dirname(page), unquote(name))) if name else page
            if place in anchors and unquote(anchor) not in anchors[place]:
                broken.add(f"{page} -> {name}#{anchor}")
    return [f"{len(broken)} links lead to a place that is not on the page: {some(broken)}"] if broken else []


def check_links(tree: Path) -> list[str]:
    """Every link and image of the pages that points into the tree reaches a file."""
    files = {p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()}
    broken, pages = set(), 0
    for path in sorted(tree.rglob("*.html")):
        pages += 1
        page = path.relative_to(tree).as_posix()
        for m in LINK.finditer(path.read_text(encoding="utf-8")):
            target = m.group(1) if m.group(1) is not None else m.group(2)
            # The entry page of build_api.py leaves the tree by root addresses, for the other references and the
            # guide: check_site.py --assembled follows them. Doxygen makes no root address on any other page.
            if ELSEWHERE.match(target) or (page == "index.html" and target.startswith("/")):
                continue
            name = unquote(re.split(r"[?#]", target.replace("&amp;", "&"))[0])
            place = os.path.normpath(os.path.join(os.path.dirname(page), name)).replace(os.sep, "/")
            if place not in files and f"{place}/index.html" not in files and not (place == "." and "index.html" in files):
                broken.add(f"{page} -> {target}")
    if not pages:
        return ["there is no page"]
    return [f"{len(broken)} links and images lead nowhere: {some(broken)}"] if broken else []


def same_but_for_case(names: set[str]) -> list[str]:
    seen: dict[str, str] = {}
    return [f"{seen[name.lower()]} and {name} differ only in case" for name in sorted(names) if seen.setdefault(name.lower(), name) != name]


def check_names(tree: Path, private: list[str]) -> list[str]:
    """No path of the machine that built it, and no two names that are one on macOS and Windows."""
    files = {p.relative_to(tree).as_posix(): p for p in tree.rglob("*") if p.is_file()}
    told = [name for name, path in files.items() if any(place.encode() in path.read_bytes() for place in private)]
    problems = same_but_for_case(set(files))
    if told:
        problems.append(f"{len(told)} files name a folder of the machine that built them: {some(told)}")
    return problems
