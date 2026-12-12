"""Move manual/1.15.0 into website/src/content/docs/ (stage 1 design v2, 4.3), once.

Reads routes.toml (through resolve.py, which also checks it) and writes:
- website/src/content/docs/<page>.md, ja/<page>.md, ko/<page>.md (ja and ko: index and guide only)
- results/stage1-ledger/ledger/: resolve.py's tables and ledger.tsv, where every unit of the 15 source files
  is placed (new page and line range) or dropped with its reason

The mechanical changes are only these (design v2, 4.3), and ledger.tsv names the ones made on each unit:
  level    a heading's level (routes.toml shift)
  id       the id comment before a heading; a translation's carries the hash of the English section (3.2)
  link     links through links.tsv (relative, GitHub style)
  image    images/<os>/<feature>/x.png -> /images/<os>/<feature>/x.webp (mac -> macos; Example_Top -> overview/)
  release  dist/1.15.0/ -> dist/{{release}}/, artifact names and Maven coordinates -> {{lib.<os>}}
  title    a heading that became the front matter title
Spec pages (mode todo): the frame of [spec] and the spec-todo markers only, as unpublished drafts.

Usage: python3 -I move.py   (paths are fixed: run it from anywhere)
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import posixpath
import re
import shutil
import sys
import tomllib
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[5]
LEDGER = TOOLS.parent / "ledger"
DOCS = ROOT / "website/src/content/docs"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(ROOT / "scripts/common"))
import docs_source  # noqa: E402
import resolve  # noqa: E402
from ledger_lib import Unit, split  # noqa: E402

LANGS = ["en", "ja", "ko"]
OS_DIR = {"android": "android", "ios": "ios", "mac": "macos", "windows": "windows"}
LIB_OS = {"android": "android", "ios": "ios", "mac": "macos", "windows": "windows"}
IMG = re.compile(r'src="images/(android|ios|mac|windows)/(?:([a-z]+)/)?([A-Za-z0-9_]+)\.png"')
RELEASE_RULES = [
    (re.compile(r"dist/1\.15\.0/"), lambda m: "dist/{{release}}/"),
    (
        re.compile(r"\b(android|ios|mac|windows)-native-toolkit(-capi)?-2\.0\.0\b"),
        lambda m: f"{m.group(1)}-native-toolkit{m.group(2) or ''}-{{{{lib.{LIB_OS[m.group(1)]}}}}}",
    ),
    (
        re.compile(r"\bio\.github\.kimjh4941:android-native-toolkit(-capi)?:2\.0\.0\b"),
        lambda m: f"io.github.kimjh4941:android-native-toolkit{m.group(1) or ''}:{{{{lib.android}}}}",
    ),
]


def page_file(lang: str, page: str) -> str:
    return f"{page}.md" if lang == "en" else f"{lang}/{page}.md"


def rel_link(lang: str, here: str, page: str, anchor: str) -> str:
    if page == here:
        if not anchor:
            raise ValueError(f"{here}: a link to the top of its own page")
        return f"#{anchor}"
    path = posixpath.relpath(page_file(lang, page), posixpath.dirname(page_file(lang, here)))
    return path + (f"#{anchor}" if anchor else "")


def transform(u: Unit, lang: str, here: str, links: dict[str, tuple[str, str]], done: set[str]) -> list[str]:
    text = u.text

    def link_md(m: re.Match) -> str:
        target = m.group(1)
        if re.match(r"^(https?:|mailto:)", target):
            return m.group(0)
        page, anchor = links[target]
        new = rel_link(lang, here, page, anchor)
        if new != target:
            done.add("link")
        return f"]({new})"

    def link_href(m: re.Match) -> str:
        target = m.group(2)
        if re.match(r"^(https?:|mailto:)", target):
            return m.group(0)
        page, anchor = links[target]
        new = rel_link(lang, here, page, anchor)
        if new != target:
            done.add("link")
        return f"{m.group(1)}{new}{m.group(3)}"

    def image(m: re.Match) -> str:
        done.add("image")
        os_dir = OS_DIR[m.group(1)]
        feature = m.group(2) or "overview"
        return f'src="/images/{os_dir}/{feature}/{m.group(3)}.webp"'

    if u.type != "code":
        text = re.sub(r"\]\(([^)]*)\)", link_md, text)
        text = re.sub(r'(<a\s[^>]*?href=")([^"]*)(")', link_href, text)
    text = IMG.sub(image, text)
    for rule, fn in RELEASE_RULES:
        new = rule.sub(fn, text)
        if new != text:
            done.add("release")
            text = new
    return text.split("\n")


def yaml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def main() -> int:
    cfg = tomllib.loads((TOOLS.parent / "routes.toml").read_text(encoding="utf-8"))
    if resolve.run(TOOLS.parent / "routes.toml", LEDGER, quiet=True) != 0:
        print("resolve.py failed: fix routes.toml first")
        return 1
    src = ROOT / cfg["source"]["dir"]
    pages_cfg = {p["path"]: p for p in cfg["page"]}

    def read_tsv(name: str) -> list[dict]:
        lines = [l for l in (LEDGER / name).read_text(encoding="utf-8").splitlines() if not l.startswith("# ")]
        return list(csv.DictReader(lines, delimiter="\t", quoting=csv.QUOTE_NONE))

    plan = read_tsv("plan.tsv")
    links_by_unit: dict[str, dict[str, tuple[str, str]]] = collections.defaultdict(dict)
    for r in read_tsv("links.tsv"):
        links_by_unit[r["unit"]][r["link"]] = (r["new_page"], r["new_id"])
    markers = read_tsv("markers.tsv")

    units: dict[str, Unit] = {}
    files = {}
    for f in sorted(src.glob("*.md")):
        us = split(f.name, f.read_text(encoding="utf-8"))
        files[f.name] = us
        for u in us:
            units[u.id] = u

    # placed units per (lang, page), in source order; titles per (lang, page)
    placed: dict[tuple[str, str], list[dict]] = collections.defaultdict(list)
    titles: dict[tuple[str, str], tuple[str, str]] = {}
    for r in plan:
        for page in r["to"].split(","):
            if page == "drop":
                continue
            key = (r["lang"], page)
            if r["heading"] == "title":
                titles[key] = (units[r["unit"]].title, r["unit"])
            else:
                placed[key].append(r)

    if DOCS.exists():
        shutil.rmtree(DOCS)
    ledger_rows = ["lang\tunit\tsrc_lines\tsrc_sha256\taction\tpage\tnew_lines\tnew_sha256\tchanges\treason"]
    en_hashes: dict[str, tuple[dict[str, str], str]] = {}  # page -> ({id: hash}, intro hash)

    def write_page(lang: str, page: str) -> None:
        key = (lang, page)
        heading_text, title_unit = titles[key]
        # A feature page takes the OS after the heading's text, so that the four pages of one feature can be
        # told apart in the browser's tabs and in search; the sidebar, which groups by OS, keeps the text.
        os_label = feature_os(page)
        title = f"{heading_text} ({os_label})" if os_label else heading_text
        front = ["---", f"title: {yaml_str(title)}"]
        order = pages_cfg[page].get("order")
        if order is not None or os_label:
            front.append("sidebar:")
            if os_label:
                front.append(f"  label: {yaml_str(heading_text)}")
            if order is not None:
                front.append(f"  order: {order}")
        if lang != "en":
            front += ["translation:", f"  intro: {yaml_str(en_hashes[page][1])}"]
        front.append("---")
        out = list(front)
        prev: Unit | None = None
        records = []
        for r in placed[key]:
            u = units[r["unit"]]
            gap = int(r["gap"] or 0)
            adjacent = prev is not None and prev.file == u.file and all(
                x.type == "blank" for x in files[u.file][prev.n : u.n - 1]
            )
            out += [""] * (gap if adjacent else 1)
            done: set[str] = set()
            if u.type == "heading":
                level = int(r["level"])
                if level != u.level:
                    done.add("level")
                hid = r["id"]
                comment = f"<!-- id: {hid} -->"
                if lang != "en":
                    comment = f"<!-- id: {hid} src: {en_hashes[page][0][hid]} -->"
                done.add("id")
                out.append(comment)
                body = [f"{'#' * level} {transform_title(u, lang, page, links_by_unit[u.id], done)}"]
            else:
                body = transform(u, lang, page, links_by_unit[u.id], done)
            start = len(out) + 1
            out += body
            records.append((u, start, len(out), body, done))
            prev = u
        out.append("")
        path = DOCS / page_file(lang, page)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(out), encoding="utf-8")
        tu = units[title_unit]
        ledger_rows.append(
            f"{lang}\t{tu.id}\t{tu.start}-{tu.end}\t{tu.sha}\ttitle\t{page_file(lang, page)}\tfront matter\t{hashlib.sha256(title.encode()).hexdigest()}\ttitle{',os' if os_label else ''}\t"
        )
        for u, a, b, body, done in records:
            sha = hashlib.sha256("\n".join(body).encode()).hexdigest()
            ledger_rows.append(
                f"{lang}\t{u.id}\t{u.start}-{u.end}\t{u.sha}\tplaced\t{page_file(lang, page)}\t{a}-{b}\t{sha}\t{','.join(sorted(done))}\t"
            )
        if lang == "en":
            parsed = docs_source.parse(path)
            if parsed.errors:
                raise SystemExit(f"{path}: {parsed.errors}")
            en_hashes[page] = ({s.id: s.hash for s in parsed.sections}, parsed.intro_hash)

    guide_pages = [p for p in pages_cfg if not p.startswith("spec/")]
    for lang in LANGS:
        for page in guide_pages:
            write_page(lang, page)

    # spec pages: frame and markers, unpublished until stage 4
    for page in [p for p in pages_cfg if p.startswith("spec/")]:
        out = ["---", f"title: {yaml_str(pages_cfg[page]['title'])}", "draft: true", "---"]
        for f in cfg["spec"]["frame"]:
            out += ["", f"<!-- id: {f['id']} -->", f"{'#' * f['level']} {f['title']}"]
            for m in markers:
                if m["spec_page"] == page and m["under"] == f["id"]:
                    target = rel_link("en", page, m["guide_page"], m["guide_id"])
                    out += ["", f"<!-- spec-todo: {target} -->"]
        out.append("")
        path = DOCS / page_file("en", page)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(out), encoding="utf-8")

    # drops
    for r in plan:
        if r["to"] == "drop":
            u = units[r["unit"]]
            ledger_rows.append(f"{r['lang']}\t{u.id}\t{u.start}-{u.end}\t{u.sha}\tdropped\t\t\t\t\t{r['reason']}")
    head = "".join(
        f"# sha256 {hashlib.sha256((src / n).read_bytes()).hexdigest()}  {cfg['source']['dir']}/{n}\n" for n in sorted(files)
    )
    (LEDGER / "ledger.tsv").write_text(head + "\n".join(ledger_rows) + "\n", encoding="utf-8")
    n_pages = sum(1 for _ in DOCS.rglob("*.md"))
    print(f"pages written: {n_pages}; ledger rows: {len(ledger_rows) - 1}")
    return 0


OS_LABEL = {"android": "Android", "ios": "iOS", "macos": "macOS", "windows": "Windows"}
FEATURES = {"clipboard", "dialog", "notification", "share"}


def feature_os(page: str) -> str | None:
    parts = page.split("/")
    return OS_LABEL[parts[1]] if parts[0] == "guide" and len(parts) == 3 and parts[2] in FEATURES else None


def transform_title(u: Unit, lang: str, page: str, links: dict, done: set[str]) -> str:
    fake = Unit(u.file, u.n, "paragraph", u.start, u.end, [u.title])
    return transform(fake, lang, page, links, done)[0]


if __name__ == "__main__":
    sys.exit(main())
