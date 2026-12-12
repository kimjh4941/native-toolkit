"""Check the move of manual/1.15.0 into website/src/content/docs/ (stage 1 design v2, 4.5).

Written apart from move.py and resolve.py and not importing them: it reads the source, the ledger
(ledger/ledger.tsv) and the new pages, and checks:

1. Every unit of the 15 source files (3 languages) is placed once, dropped once with a known reason, or is a
   heading that became page titles; the source files are the ones the ledger was made from (SHA-256).
2. Each placed range, read from the new page, is the source unit with the mechanical changes made again here:
   heading levels, links (compared apart), images, version marks (put back with the 1.15.0 values).
   Compared line range by line range, so a missing copy of a repeated paragraph is found.
3. Every line of a new page is front matter, an id comment right before a heading, a blank line, a placed
   range, or (spec pages only) the frame and its spec-todo markers.
4. Headings: ids (docs_source rules), levels 2-6 without a jump of more than one, the same shift of level on
   the whole page; ja/ko pages have the English page's ids in the same order, src = the English section's hash,
   translation.intro = the English intro hash; the unit types placed on a ja/ko page are the English page's.
5. Links: each link of a placed unit points where the old one did. A link to a section reaches a heading with
   the same text as the old target heading (in the same language); a link to a page top reaches the page that
   now holds the old section's content or title; a link to a whole feature file reaches that feature on the
   same OS. Images exist under website/public.

Usage: python3 -I check_move.py    Exit 1 with the problems listed.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import tomllib
import os
import posixpath
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[5]
LEDGER = TOOLS.parent / "ledger" / "ledger.tsv"
DOCS = ROOT / "website/src/content/docs"
PUBLIC = ROOT / "website/public"
SRC = ROOT / "manual/1.15.0"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(ROOT / "scripts/common"))
import docs_source  # noqa: E402
from ledger_lib import anchors, split  # noqa: E402

VALUES = {"release": "1.15.0", "lib.android": "2.0.0", "lib.ios": "2.0.0", "lib.macos": "2.0.0", "lib.windows": "2.0.0"}
# spec mode "todo" (decided 2026-12-12): nothing is merged into the English spec, so that reason is not allowed
REASONS = {"toc", "language-links", "hr", "replaced", "unused-image", "blank"}
OS_NAME = {"android": "Android", "ios": "iOS", "macos": "macOS", "windows": "Windows"}
FEATURES = {"clipboard", "dialog", "notification", "share"}
TOC_ONLY = re.compile(r"^\s*(?:[-*+]\s+)?(?:\[[^\]]*\]\(#[^)]*\)\s*)+$")
LANG_LINE = re.compile(
    r"^(?:Language|言語|언어):$|^- .*(?:\(this page\)|（このページ）|\(이 페이지\)|（이 페이지）)$"
    r"|^- [^\[]*\[[a-z]+(?:\.(?:ja|ko))?\.md\]\([a-z]+(?:\.(?:ja|ko))?\.md\)$"
)
LINK_MD = re.compile(r"\]\(([^)]*)\)")
LINK_HREF = re.compile(r'(<a\s[^>]*?href=")([^"]*)(")')
IMG = re.compile(r'src="([^"]+)"')
EXTERNAL = re.compile(r"^(https?:|mailto:)")
# Where a version mark may stand (design v2, 5.2), and the literal forms that must have become marks
MARK_OK = re.compile(
    r"dist/\{\{release\}\}/"
    r"|\b(?:android|ios|mac|windows)-native-toolkit(?:-capi)?-\{\{lib\.(?:android|ios|macos|windows)\}\}"
    r"|\bio\.github\.kimjh4941:android-native-toolkit(?:-capi)?:\{\{lib\.android\}\}"
)
MARK_OS = re.compile(r"\b(android|ios|mac|windows)-native-toolkit(?:-capi)?-\{\{lib\.([a-z]+)\}\}")
LITERAL = re.compile(
    r"dist/1\.15\.0/|\b(?:android|ios|mac|windows)-native-toolkit(?:-capi)?-2\.0\.0\b"
    r"|\bio\.github\.kimjh4941:android-native-toolkit(?:-capi)?:2\.0\.0\b"
)

problems: list[str] = []
# For testing the checker only: skip the ledger's hash of the new lines, so that a fault must be found by the
# other checks (scratchpad mutation test). Never set in use.
SKIP_SHA = os.environ.get("CHECK_MOVE_SKIP_NEW_SHA") == "1"


def bad(msg: str) -> None:
    problems.append(msg)


def skeleton(text: str) -> tuple[str, list[str], list[str]]:
    """The text with link targets and image paths taken out, and those targets in order."""
    links: list[str] = []
    imgs: list[str] = []

    def md(m):
        links.append(m.group(1))
        return "](@)"

    def href(m):
        links.append(m.group(2))
        return f"{m.group(1)}@{m.group(3)}"

    def img(m):
        imgs.append(m.group(1))
        return 'src="@"'

    t = LINK_MD.sub(md, text)
    t = LINK_HREF.sub(href, t)
    t = IMG.sub(img, t)
    return t, links, imgs


def lang_of(rel: str) -> str:
    return rel.split("/", 1)[0] if rel.split("/", 1)[0] in ("ja", "ko") else "en"


def page_of(rel: str) -> str:
    """website-relative file (ja/guide/ios/share.md) -> page (guide/ios/share)."""
    p = rel[:-3]
    return p.split("/", 1)[1] if lang_of(rel) != "en" else p


def main() -> int:
    text = LEDGER.read_text(encoding="utf-8").splitlines()
    heads = [l for l in text if l.startswith("# sha256 ")]
    rows = list(csv.DictReader([l for l in text if not l.startswith("# ")], delimiter="\t", quoting=csv.QUOTE_NONE))

    # 1. the source, and one entry per unit
    for h in heads:
        sha, name = h.split()[2], h.split()[3]
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != sha:
            bad(f"{name}: changed since the ledger was made")
    units = {}
    files = {}
    for f in sorted(SRC.glob("*.md")):
        us = split(f.name, f.read_text(encoding="utf-8"))
        files[f.name] = us
        for u in us:
            units[u.id] = u
    entries = collections.defaultdict(list)
    for r in rows:
        entries[r["unit"]].append(r)
        u = units.get(r["unit"])
        if u is None:
            bad(f"ledger: unknown unit {r['unit']}")
            continue
        if r["src_sha256"] != u.sha or r["src_lines"] != f"{u.start}-{u.end}":
            bad(f"{u.id}: ledger source lines or hash differ")
    for uid, u in units.items():
        es = entries.get(uid, [])
        kinds = {e["action"] for e in es}
        if not es:
            bad(f"{uid} (line {u.start}): not in the ledger")
        elif kinds == {"title"}:
            if u.type != "heading":
                bad(f"{uid}: a title from a {u.type}")
        elif len(es) != 1:
            bad(f"{uid}: {len(es)} entries {sorted(kinds)}")
        elif es[0]["action"] == "dropped":
            reason = es[0]["reason"]
            if reason not in REASONS:
                bad(f"{uid}: drop reason {reason!r}")
            if (u.type == "blank") != (reason == "blank") or (u.type == "hr") != (reason == "hr"):
                bad(f"{uid}: {u.type} dropped as {reason}")

    # the shape of what is dropped as a table of contents or as language links
    for uid, es in entries.items():
        if len(es) == 1 and es[0]["action"] == "dropped" and uid in units:
            u, reason = units[uid], es[0]["reason"]
            if reason == "toc" and u.type != "heading" and not all(TOC_ONLY.match(l) for l in u.lines):
                bad(f"{uid} (line {u.start}): dropped as toc but is not a list of #links")
            if reason == "language-links" and not all(LANG_LINE.match(l.strip()) for l in u.lines):
                bad(f"{uid} (line {u.start}): dropped as language-links but is not one")

    # ja and ko follow English: align them again here (by section, then by position), and require the same fate
    def lang_file(name: str) -> str:
        m = re.match(r"^[a-z]+\.(ja|ko)\.md$", name)
        return m.group(1) if m else "en"

    def to_lang(page_file: str, lang: str) -> str:
        return page_file if lang == "en" else f"{lang}/{page_file}"

    fate = {}
    for r in rows:
        fate.setdefault(r["unit"], set()).add((r["action"], page_of(r["page"]) if r["page"] else "", r["reason"]))
    for name in files:
        if lang_file(name) == "en":
            continue
        en_name = re.sub(r"\.(ja|ko)\.md$", ".md", name)
        secs = collections.defaultdict(lambda: ([], []))
        for k, us in ((0, files[en_name]), (1, files[name])):
            for u in us:
                if u.type not in ("blank", "hr"):
                    secs[u.section][k].append(u)
        for sec, (eus, tus) in secs.items():
            if [(u.type, u.level) for u in eus] != [(u.type, u.level) for u in tus]:
                bad(f"{name}: section {sec} is not aligned with {en_name}")
                continue
            for e, tr in zip(eus, tus):
                if fate.get(e.id) != fate.get(tr.id):
                    bad(f"{tr.id} (line {tr.start}): {sorted(fate.get(tr.id, []))} but English {e.id} {sorted(fate.get(e.id, []))}")

    # read the new pages
    pages: dict[str, docs_source.Page] = {}
    for p in sorted(DOCS.rglob("*.md")):
        rel = str(p.relative_to(DOCS))
        pages[rel] = docs_source.parse(p)
        for e in pages[rel].errors:
            bad(f"{rel}: {e}")
    for r in rows:
        if r["action"] in ("placed", "title") and r["page"] not in pages:
            bad(f"{r['unit']}: placed on {r['page']}, which does not exist")
    for rel in pages:
        if lang_of(rel) == "en" and not rel.startswith("spec/"):
            for lang in ("ja", "ko"):
                if f"{lang}/{rel}" not in pages:
                    bad(f"{lang}/{rel}: missing")
    routes = tomllib.loads((TOOLS.parent / "routes.toml").read_text(encoding="utf-8"))
    order_of = {p["path"]: p.get("order") for p in routes["page"]}
    frame = [(f["id"], f["level"], f["title"]) for f in routes["spec"]["frame"]]
    markers = list(csv.DictReader((TOOLS.parent / "ledger" / "markers.tsv").read_text(encoding="utf-8").splitlines(), delimiter="\t"))

    def ancestors(u) -> list:
        """The headings above unit u in its file, outermost first (the unit itself if it is a heading)."""
        stack = []
        for x in files[u.file][: u.n]:
            if x.type == "heading":
                while stack and stack[-1].level >= x.level:
                    stack.pop()
                stack.append(x)
        return stack

    def belongs(u, page: str) -> str | None:
        """Why unit u cannot be on page, or None. The rule comes from the source's own headings, not the routes."""
        parts = page.split("/")
        base = u.file.split(".")[0]
        anc = ancestors(u)
        if parts[0] == "guide" and parts[2] in FEATURES:
            if base != parts[2]:
                return f"from {u.file}, not {parts[2]}"
            chapter = [x.title for x in anc if x.level == 2]
            if u.n != 1 and chapter != [OS_NAME[parts[1]]]:
                return f"in chapter {chapter}, not {OS_NAME[parts[1]]}"
        elif parts[0] == "guide":
            if base != "index":
                return f"from {u.file}, not index"
            os_heads = [x.title for x in anc if x.level == 3 and x.title in OS_NAME.values()]
            if os_heads != [OS_NAME[parts[1]]]:
                return f"under {os_heads}, not {OS_NAME[parts[1]]}"
            in_migrate = any(x.level >= 4 and ("2.0.0" in x.title or "1.x" in x.title) for x in anc)
            if (parts[2] == "migrate-2-0") != in_migrate:
                return "migration content on the wrong page"
        elif page == "index":
            if base != "index" or any(x.level == 3 and x.title in OS_NAME.values() for x in anc):
                return "not overview content"
        else:
            return "units are not placed on spec pages in stage 1"
        return None
    ids = {rel: {s.id: s for s in pg.sections} for rel, pg in pages.items()}
    by_page = collections.defaultdict(list)
    titles = collections.defaultdict(list)
    for r in rows:
        if r["action"] == "placed":
            by_page[r["page"]].append(r)
        elif r["action"] == "title":
            titles[r["page"]].append(r)

    # old anchors -> heading units (per source file, in its language)
    old_anchor = {}
    for name, us in files.items():
        heading_by_section = {u.section: u for u in us if u.type == "heading"}
        for sec, a in anchors(us).items():
            old_anchor[(name, a)] = heading_by_section[sec]
    placed_page = {r["unit"]: r["page"] for r in rows if r["action"] == "placed"}
    placed_at = {r["unit"]: (r["page"], int(r["new_lines"].split("-")[0])) for r in rows if r["action"] == "placed"}
    title_pages = collections.defaultdict(set)
    for r in rows:
        if r["action"] == "title":
            title_pages[r["unit"]].add(r["page"])

    def source_of_section_on(h, page_rel: str) -> bool:
        """Does page_rel hold the old heading h's section: as its title, or its first placed unit?"""
        if page_rel in title_pages.get(h.id, set()):
            return True
        if placed_page.get(h.id) == page_rel:
            return True
        for u in files[h.file][h.n :]:
            if u.type == "heading" and u.level <= h.level:
                break
            if u.id in placed_page:
                return placed_page[u.id] == page_rel
        return False

    for rel, pg in pages.items():
        lang = lang_of(rel)
        page = page_of(rel)
        is_spec = page.startswith("spec/")
        covered = [False] * len(pg.lines)
        for i in range(pg.front_lines):
            covered[i] = True
        for i, line in enumerate(pg.lines):
            if not line.strip():
                covered[i] = True
        for s in pg.sections:
            covered[s.comment_line] = True
        # title and the rest of the front matter
        os_label = OS_NAME[page.split("/")[1]] if page.startswith("guide/") and page.split("/")[-1] in FEATURES else None
        if not is_spec:
            ts = titles.get(rel, [])
            if len(ts) != 1:
                bad(f"{rel}: {len(ts)} title entries")
            else:
                tu = units[ts[0]["unit"]]
                want = f"{tu.title} ({os_label})" if os_label else tu.title
                if lang_file(tu.file) != lang or belongs(tu, page):
                    bad(f"{rel}: title from {tu.id} ({belongs(tu, page) or 'another language'})")
                if want != pg.front.get("title"):
                    bad(f"{rel}: title {pg.front.get('title')!r} is not {want!r}")
            want_front = {"title": pg.front.get("title")}
            sidebar = {}
            if os_label:
                sidebar["label"] = units[ts[0]["unit"]].title if len(ts) == 1 else None
            if order_of.get(page) is not None:
                sidebar["order"] = order_of[page]
            if sidebar:
                want_front["sidebar"] = sidebar
            if lang != "en":
                want_front["translation"] = {"intro": (pg.front.get("translation") or {}).get("intro")}
            if pg.front != want_front:
                bad(f"{rel}: front matter {pg.front} is not {want_front}")
        elif pg.front != {"title": pg.front.get("title"), "draft": True} or not isinstance(pg.front.get("title"), str):
            bad(f"{rel}: a spec page's front matter must be its title and draft: true, not {pg.front}")
        # placed ranges
        shifts = set()
        last_line = pg.front_lines
        prev_u = None
        for r in by_page.get(rel, []):
            u = units[r["unit"]]
            a, b = (int(x) for x in r["new_lines"].split("-"))
            if a <= last_line:
                bad(f"{rel}: {u.id} placed over or before the previous unit")
            why = belongs(u, page)
            if why or lang_file(u.file) != lang:
                bad(f"{rel}: {u.id} does not belong here ({why or 'another language'})")
            # the source's order, from one file
            if prev_u is not None and (prev_u.file != u.file or prev_u.n >= u.n):
                bad(f"{rel}: {u.id} after {prev_u.id}: not the source's order")
            # blank lines: as many as in the source between units that were next to each other there, else 1 or more
            gap_lines = pg.lines[last_line : a - 1 - (1 if u.type == "heading" else 0)]
            if any(l.strip() for l in gap_lines):
                bad(f"{rel}:{a}: text between {prev_u.id if prev_u else 'the front matter'} and {u.id}")
            if prev_u is not None and prev_u.file == u.file and prev_u.n < u.n:
                between = files[u.file][prev_u.n : u.n - 1]
                if all(x.type == "blank" for x in between):
                    if len(gap_lines) != len(between):
                        bad(f"{rel}:{a}: {len(gap_lines)} blank lines before {u.id}, the source has {len(between)}")
                elif not gap_lines:
                    bad(f"{rel}:{a}: no blank line before {u.id}, which was not next to {prev_u.id}")
            elif not gap_lines:
                bad(f"{rel}:{a}: no blank line before {u.id}")
            prev_u = u
            last_line = b
            if b > len(pg.lines):
                bad(f"{rel}: {u.id} placed at {a}-{b}, past the end of the page ({len(pg.lines)} lines)")
                continue
            new = pg.lines[a - 1 : b]
            for i in range(a - 1, b):
                covered[i] = True
            if not SKIP_SHA and hashlib.sha256("\n".join(new).encode()).hexdigest() != r["new_sha256"]:
                bad(f"{rel}:{a}: {u.id} lines differ from the ledger")
            raw = "\n".join(new)
            if "{{" in MARK_OK.sub("", raw):
                bad(f"{rel}:{a}: {u.id} a version mark where none belongs")
            for m in MARK_OS.finditer(raw):
                if {"mac": "macos"}.get(m.group(1), m.group(1)) != m.group(2):
                    bad(f"{rel}:{a}: {m.group(0)} takes another OS's version")
            if LITERAL.search(raw):
                bad(f"{rel}:{a}: {u.id} a version written as a number where a mark belongs")
            new_text = docs_source.apply_release(raw, VALUES)
            if u.type == "heading":
                m = re.match(r"^(#{2,6}) (.*)$", new_text)
                if not m or m.group(2) != u.title:
                    bad(f"{rel}:{a}: heading {new_text!r} is not {u.title!r}")
                    continue
                shifts.add(len(m.group(1)) - u.level)
                src_sk, src_links, src_imgs = skeleton(u.title)
                new_sk, new_links, new_imgs = skeleton(m.group(2))
            else:
                src_sk, src_links, src_imgs = skeleton(u.text)
                new_sk, new_links, new_imgs = skeleton(new_text)
                if u.type == "code":  # links are not rewritten inside code
                    src_sk, new_sk = u.text, new_text
                    src_links = new_links = []
                    src_imgs = new_imgs = []
            if src_sk != new_sk:
                bad(f"{rel}:{a}: {u.id} text differs from the source (line {u.start})")
            # images
            if len(src_imgs) != len(new_imgs):
                bad(f"{rel}:{a}: {u.id} image count differs")
            for s_img, n_img in zip(src_imgs, new_imgs):
                m = re.fullmatch(r"images/(android|ios|mac|windows)/(?:([a-z]+)/)?(\w+)\.png", s_img)
                os_dir = {"mac": "macos"}.get(m.group(1), m.group(1)) if m else None
                want = f"/images/{os_dir}/{m.group(2) or 'overview'}/{m.group(3)}.webp" if m else None
                if n_img != want:
                    bad(f"{rel}:{a}: image {n_img} is not {want}")
                elif not (PUBLIC / n_img.lstrip("/")).is_file():
                    bad(f"{rel}:{a}: image {n_img} is not in website/public")
            # links
            if len(src_links) != len(new_links):
                bad(f"{rel}:{a}: {u.id} link count differs")
                continue
            for old, newl in zip(src_links, new_links):
                if EXTERNAL.match(old):
                    if newl != old:
                        bad(f"{rel}:{a}: external link changed")
                    continue
                target_rel, _, anchor = newl.partition("#")
                target_file = rel if not target_rel else posixpath.normpath(posixpath.join(posixpath.dirname(rel), target_rel))
                if target_file not in pages:
                    bad(f"{rel}:{a}: link {newl} reaches no page")
                    continue
                if lang_of(target_file) != lang:
                    bad(f"{rel}:{a}: link {newl} leaves the language")
                old_file, _, old_anchor_name = old.partition("#")
                old_file = old_file.rsplit("/", 1)[-1] or u.file
                if old_anchor_name:
                    h = old_anchor.get((old_file, old_anchor_name))
                    if h is None:
                        bad(f"{rel}:{a}: old link {old} reached nothing in the source")
                        continue
                    if anchor:
                        s = ids[target_file].get(anchor)
                        if s is None:
                            bad(f"{rel}:{a}: link {newl}: no id {anchor}")
                        elif docs_source.apply_release(s.title, VALUES) != h.title:
                            bad(f"{rel}:{a}: link {newl} reaches {s.title!r}, the old one {h.title!r}")
                        elif placed_at.get(h.id) != (target_file, s.heading_line + 1):
                            bad(f"{rel}:{a}: link {newl} reaches another {h.title!r} than where {h.id} was placed {placed_at.get(h.id)}")
                    elif not source_of_section_on(h, target_file):
                        bad(f"{rel}:{a}: link {newl} (page top) does not hold the old section {h.title!r}")
                else:
                    if anchor:
                        bad(f"{rel}:{a}: a file link {old} became {newl}")
                    feature = old_file.split(".")[0]
                    tp = page_of(target_file)
                    want = "index" if feature == "index" else f"guide/{page.split('/')[1]}/{feature}" if page.startswith("guide/") else None
                    if tp != want:
                        bad(f"{rel}:{a}: file link {old} -> {tp}, expected {want}")
        if len(shifts) > 1:
            bad(f"{rel}: heading levels shift by {sorted(shifts)}")
        # heading structure
        levels = [s.level for s in pg.sections]
        prev = 1
        for s in pg.sections:
            if not 2 <= s.level <= 6 or s.level > prev + 1:
                bad(f"{rel}:{s.heading_line + 1}: heading level {s.level} after {prev}")
            prev = s.level
        # spec pages: the frame of routes.toml and the markers of markers.tsv, nothing else
        if is_spec:
            if pg.front.get("draft") is not True:
                bad(f"{rel}: a spec page must stay a draft in stage 1")
            if [(s.id, s.level, s.title) for s in pg.sections] != frame:
                bad(f"{rel}: the headings are not the frame of routes.toml")
            found = []
            for i, line in enumerate(pg.lines):
                m = re.fullmatch(r"<!-- spec-todo: (\S+) -->", line)
                if m:
                    covered[i] = True
                    target_rel, _, anchor = m.group(1).partition("#")
                    t = posixpath.normpath(posixpath.join(posixpath.dirname(rel), target_rel))
                    if t not in pages or anchor not in ids[t]:
                        bad(f"{rel}:{i + 1}: spec-todo {m.group(1)} reaches nothing")
                    under = [s.id for s in pg.sections if s.heading_line < i]
                    found.append((under[-1] if under else "", page_of(t), anchor))
            want = [(m["under"], m["guide_page"], m["guide_id"]) for m in markers if m["spec_page"] == page]
            if sorted(found) != sorted(want):
                bad(f"{rel}: spec-todo markers {len(found)} are not the {len(want)} of markers.tsv")
            for s in pg.sections:
                covered[s.heading_line] = True
        for i, c in enumerate(covered):
            if not c:
                bad(f"{rel}:{i + 1}: line not accounted for: {pg.lines[i][:60]!r}")
        # translations
        if lang != "en":
            en = pages.get(page + ".md")
            if en is None:
                bad(f"{rel}: no English page")
                continue
            if [s.id for s in pg.sections] != [s.id for s in en.sections]:
                bad(f"{rel}: ids differ from the English page")
            for s, e in zip(pg.sections, en.sections):
                if s.src != e.hash:
                    bad(f"{rel}:{s.comment_line + 1}: src {s.src} is not the English hash {e.hash}")
                if s.level != e.level:
                    bad(f"{rel}:{s.heading_line + 1}: level differs from English")
            intro = (pg.front.get("translation") or {}).get("intro")
            if intro != en.intro_hash:
                bad(f"{rel}: translation.intro {intro} is not the English intro hash {en.intro_hash}")
            en_types = [units[r["unit"]].type for r in by_page.get(page + ".md", [])]
            tr_types = [units[r["unit"]].type for r in by_page.get(rel, [])]
            if en_types != tr_types:
                bad(f"{rel}: the units placed are not the English page's kinds in order")
        elif any(s.src for s in pg.sections):
            bad(f"{rel}: an English page with src hashes")

    # a translation of a spec page must not exist
    for rel in pages:
        if lang_of(rel) != "en" and page_of(rel).startswith("spec/"):
            bad(f"{rel}: spec pages are not translated")

    n_placed = sum(1 for r in rows if r["action"] == "placed")
    print(f"pages {len(pages)}, units {len(units)}, placed {n_placed}, problems {len(problems)}")
    for p in problems:
        print("PROBLEM", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
