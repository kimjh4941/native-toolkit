#!/usr/bin/env python3
"""Check the built site (stage 1 design v2 of artifact/topics/manual-website, 6.2). Run by `npm run check`
after `astro build`; Python's standard library only.

Fails (exit 1) when:
- no page was built, or the built pages are not the expected set: every English page that is not a draft, once
  for each language (a language without the page gets Starlight's fallback copy), and 404.html
- a link, an image, a script or a style sheet of a page does not reach a built file, or its #fragment is not an
  id of the target page
- a link leaves the version's prefix (/native-toolkit/<version>/), except to the list of versions at
  /native-toolkit/ itself
- a link to the API reference is not one of the entries of api-roots.json. Their trees are not in dist/, so only
  --assembled can follow these links
- a page has an id twice or more than one h1
- the headings of a page's content do not carry exactly the ids of its source's id comments, in order
- a version mark ({{...}}) is left in a page
- a specification page under /ja/ or /ko/ links to the English guide where that language has the section, or a
  guide page does not link to the specification of its feature in its own language
- what publishing relies on later is missing: the places of contract 1 (scripts/site_common.py), each page's own
  address in them, the notice's style, the search index

--assembled checks a whole version, the API reference included, as scripts/assemble_version.py puts it together:
the entries are followed like any link, each tree's deep page and data file are there, and no page of a tree
names a root address outside the version (DocC and Dokka pages are made for one base path), and the links of the
entry page that build_api.py gives a Doxygen tree reach files of the version.

Usage: python3 -I scripts/check_site.py [--dist dist] [--assembled]   (from website/)
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import posixpath
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

HERE = Path(__file__).resolve().parent
WEBSITE = HERE.parent
sys.path[:0] = [str(HERE), str(WEBSITE.parent / "scripts/common")]
import docs_source  # noqa: E402
from site_common import ORIGIN, PREFIX, api_roots, check_contract_page, Stop  # noqa: E402

DOCS = WEBSITE / "src/content/docs"
LANGS = ("",) + tuple(f"{lang}/" for lang in docs_source.LANGS)
SKIP_SOURCES = ("_astro/", "pagefind/")
ROOT_ADDRESS = re.compile(r'(?:href|src)="(/(?!/)[^"]*)"')


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.content_ids: list[str] = ["_top"]  # what a #fragment may name: the content's ids and the page's top
        self.refs: list[str] = []
        self.content_refs: list[str] = []  # the links inside the markdown content
        self.compare_refs: list[str] = []  # the links of PageTitle.astro to the specification
        self.in_compare = False
        self.h1 = 0
        self.content_headings: list[str] = []
        self.depth = 0  # div depth inside the markdown content, 0 outside
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
            if self.depth:
                self.content_ids.append(a["id"])
        if tag == "a" and a.get("href"):
            self.refs.append(a["href"])
            if self.depth:
                self.content_refs.append(a["href"])
            if self.in_compare:
                self.compare_refs.append(a["href"])
        if tag == "p":
            self.in_compare = "ntk-compare" in (a.get("class") or "").split()
        if tag in ("img", "script") and a.get("src"):
            self.refs.append(a["src"])
        if tag == "link" and a.get("href") and {"stylesheet", "icon"} & set((a.get("rel") or "").lower().split()):
            self.refs.append(a["href"])
        if tag == "h1":
            self.h1 += 1
        if tag == "div":
            if self.depth:
                self.depth += 1
            elif "sl-markdown-content" in (a.get("class") or "").split():
                self.depth = 1
        if self.depth and re.fullmatch(r"h[2-6]", tag):
            self.content_headings.append(a.get("id") or "")

    def handle_endtag(self, tag):
        if tag == "div" and self.depth:
            self.depth -= 1
        if tag == "p":
            self.in_compare = False

    def handle_data(self, data):
        self.text.append(data)


def expected_pages() -> dict[str, Path]:
    """Built page -> the source its headings come from (the language's own page, else English)."""
    out = {"404.html": None}
    sources = {p.relative_to(DOCS).as_posix() for p in DOCS.rglob("*.md")}  # as strings, case and all
    for p in sorted(DOCS.rglob("*.md")):
        rel = p.relative_to(DOCS).as_posix()
        if rel.split("/", 1)[0] in docs_source.LANGS:
            continue
        if docs_source.parse(p).front.get("draft"):
            continue
        stem = rel[:-3]
        path = "" if stem == "index" else (stem[:-5] if stem.endswith("/index") else stem + "/")
        for lang in LANGS:
            own = DOCS / f"{lang}{rel}"
            out[f"{lang}{path}index.html"] = own if f"{lang}{rel}" in sources else p
    return out


def spec_problems(rel: str, page: Page, prefix: str, published: set[str]) -> list[str]:
    """What src/components/MarkdownContent.astro and PageTitle.astro have to do to the links of one page: a
    specification links to the guides of its own language (to the English one where the section is not translated),
    and a guide has the link to its specification under its title. The sidebar has links of the same kind on every
    page, so only those two places are read."""
    out = []
    here = f"{prefix}{rel[:-len('index.html')]}"
    m = re.fullmatch(r"(?:(ja|ko)/)?spec/([a-z0-9-]+)/index\.html", rel)
    if m:
        lang = m.group(1) or ""
        for url in sorted(set(page.content_refs)):
            to = urlsplit(urljoin(here, url))
            g = re.fullmatch(re.escape(prefix) + r"(?:(ja|ko)/)?(guide/[a-z]+/[a-z0-9-]+)/", to.path)
            if not g:
                continue
            own = DOCS / lang / f"{g.group(2)}.md"
            has = own.is_file() and (not to.fragment or unquote(to.fragment) in {s.id for s in docs_source.parse(own).sections})
            want = lang if has else ""
            if (g.group(1) or "") != want:
                out.append(f"{rel}: {url} is the guide in {g.group(1) or 'en'}, not in {want or 'en'}")
    m = re.fullmatch(r"((?:ja/|ko/)?)guide/[a-z]+/([a-z0-9-]+)/index\.html", rel)
    if m and m.group(2) in published and [urljoin(here, u) for u in page.compare_refs] != [f"{prefix}{m.group(1)}spec/{m.group(2)}/"]:
        out.append(f"{rel}: no link to the specification of {m.group(2)} under the title")
    return out


def entry_page_problems(root: Path, files: set[str], roots: list[dict], prefix: str) -> list[str]:
    """The entry page that build_api.py gives a Doxygen tree links, by root addresses, to the other references of its
    OS and to its guide (sdk-maintenance N36). Only a whole version has their files."""
    problems = []
    for r in roots:
        name = f"api/{r['path']}/index.html"
        if r["kind"] != "doxygen" or name not in files:
            continue
        for url in sorted(set(ROOT_ADDRESS.findall((root / name).read_text(encoding="utf-8", errors="replace")))):
            if url.startswith(prefix):
                place = unquote(urlsplit(url).path[len(prefix):])
                if place not in files and (place.rstrip("/") + "/index.html").lstrip("/") not in files:
                    problems.append(f"{name}: {url} reaches no file")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dist", type=Path, default=WEBSITE / "dist")
    ap.add_argument("--assembled", action="store_true", help="the folder holds the API reference too")
    args = ap.parse_args()
    root = args.dist.resolve()
    version = os.environ.get("SITE_VERSION") or json.loads((WEBSITE / "release.json").read_text(encoding="utf-8"))["release"]
    prefix = f"{PREFIX}/{version}/"
    roots = api_roots()
    unplaced = set() if args.assembled else {f"api/{r['path']}/{r['entry']}" for r in roots}
    skip = SKIP_SOURCES + (("api/",) if args.assembled else ())
    problems: list[str] = []

    built = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.html")
                   if not p.relative_to(root).as_posix().startswith(skip))
    if not built:
        print(f"no page built under {root}")
        return 1
    expected = expected_pages()
    for rel in sorted(set(expected) - set(built)):
        problems.append(f"{rel}: expected, not built")
    for rel in sorted(set(built) - set(expected)):
        problems.append(f"{rel}: built, not expected (a draft or a page without an English source?)")

    # Paths are compared as strings, not asked of the file system: macOS and Windows do not tell Images/
    # from images/, and GitHub Pages does.
    files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    cache: dict[Path, Page] = {}

    def parse(p: Path) -> Page:
        if p not in cache:
            pg = Page()
            pg.feed(p.read_text(encoding="utf-8"))
            cache[p] = pg
        return cache[p]

    # What deploy_site.py and check_live.py rely on later, when this version cannot be built again.
    if "pagefind/pagefind.js" not in files:
        problems.append("pagefind/pagefind.js: there is no search")
    styles = {url[len(prefix):] for rel in built for url in parse(root / rel).refs if url.startswith(prefix) and url.endswith(".css")}
    if not any("ntk-version-notice" in (root / s).read_text(encoding="utf-8") for s in styles & files):
        problems.append("no style sheet of the pages has the class ntk-version-notice (contract 1, scripts/site_common.py)")

    published = {p.stem for p in (DOCS / "spec").glob("*.md") if not docs_source.parse(p).front.get("draft")}
    refs = 0
    for rel in built:
        page_path = root / rel
        pg = parse(page_path)
        dup = [i for i, n in collections.Counter(pg.ids).items() if n > 1]
        if dup:
            problems.append(f"{rel}: ids more than once: {dup}")
        if pg.h1 > 1:
            problems.append(f"{rel}: {pg.h1} h1")
        if rel != "404.html":
            try:
                check_contract_page(page_path.read_text(encoding="utf-8"), rel, version)
            except Stop as stop:
                problems.append(str(stop))
        text = "".join(pg.text)
        left = docs_source.MARK_LIKE.findall(text) + docs_source.BROKEN_MARK.findall(text)
        if left:
            problems.append(f"{rel}: version marks left: {sorted(set(left))}")
        src = expected.get(rel)
        if src is not None:
            want = [s.id for s in docs_source.parse(src).sections]
            if pg.content_headings != want:
                problems.append(f"{rel}: heading ids {pg.content_headings[:6]}... are not the source's {want[:6]}... ({src.relative_to(DOCS)})")
        problems += spec_problems(rel, pg, prefix, published)
        for url in pg.refs:
            if url.startswith(ORIGIN + "/"):
                problems.append(f"{rel}: {url} carries the site's origin, so the version cannot be read offline")
                url = url[len(ORIGIN):]
            parts = urlsplit(url)
            if parts.scheme or parts.netloc:
                continue
            refs += 1
            path = unquote(parts.path)
            # Resolve the path as the browser does, in the site's own terms: `..` cannot climb out of the
            # version's prefix, and a file of the build folder outside it is not a page of the site.
            if path.startswith("/"):
                if path == f"{PREFIX}/":  # the list of versions, outside every version
                    continue
                if not path.startswith(prefix):
                    problems.append(f"{rel}: {url} leaves {prefix}")
                    continue
                inside = path[len(prefix):]
                if inside in unplaced:
                    continue
                joined = posixpath.normpath(inside) if inside else ""
            elif path == "":
                joined = rel
            else:
                joined = posixpath.normpath(posixpath.join(posixpath.dirname(rel), path))
            if joined == ".." or joined.startswith("../") or joined.startswith("/"):
                problems.append(f"{rel}: {url} leaves {prefix}")
                continue
            joined = "" if joined == "." else joined
            if path.endswith("/") or (joined + "/index.html").lstrip("/") in files:
                joined = (joined + "/index.html").lstrip("/")
            target = root / joined
            if joined not in files:
                problems.append(f"{rel}: {url} reaches no file")
                continue
            if parts.fragment and target.suffix == ".html" and unquote(parts.fragment) not in parse(target).content_ids:
                problems.append(f"{rel}: {url}: no id {parts.fragment} there")

    if args.assembled:
        for r in roots:
            for name in (r["deep"], r.get("data")):
                if name and f"api/{r['path']}/{name}" not in files:
                    problems.append(f"api/{r['path']}: no {name}")
        for name in sorted(f for f in files if f.startswith("api/") and f.endswith(".html")):
            html = (root / name).read_text(encoding="utf-8", errors="replace")
            out = sorted({a for a in ROOT_ADDRESS.findall(html) if not a.startswith(prefix)})
            if out:
                problems.append(f"{name}: root addresses outside {prefix}: {out[:3]}")
        problems += entry_page_problems(root, files, roots, prefix)

    print(f"pages {len(built)} (expected {len(expected)}), references checked {refs}, problems {len(problems)}")
    for p in problems:
        print("PROBLEM", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
