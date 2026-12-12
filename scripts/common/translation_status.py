"""The state of the site's translations (stage 1 design v2 of artifact/topics/manual-website, 3.2).

For each ja and ko page under website/src/content/docs/, compare every section's `src` with the hash of the
English section of the same id, and translation.intro with the English page's intro.

  ok       src is the English section's hash now
  stale    it is not: the English text changed after the translation (a warning; the site shows a note)
  missing  the English page has the id and the translation does not (a warning; the page lists it with a link
           to the English section)
A translated page that does not exist at all is a warning too (the site shows the English page with a note).

Stops (exit 1) on what must not be: a translated section without src, an id the English page does not have,
a translation without translation.intro, a translated spec page, a page that docs_source cannot read, an .mdx
page (not supported by the checks yet: extend docs_source and the plugins together before using one), and an
ok section whose shape is not its English section's (heading level, code blocks without their comments, images,
link targets in the site, the number of links to other sites; docs_source.shape).
Sections in another order than on the English page are a warning.

To update a stale translation, read what changed in English since it was translated:
  python3 -I scripts/common/translation_status.py --diff ja/guide/ios/clipboard.md
shows, for each stale section and a stale intro, the diff from the newest committed English text whose hash is
the recorded one to the English text now, and the hash to write when the translation follows it again. Write
that hash only after updating the translation (or deciding that the change needs none), never without the diff.

Usage:
  python3 -I scripts/common/translation_status.py                 report
  python3 -I scripts/common/translation_status.py --json <file>   also write the state for the build
  python3 -I scripts/common/translation_status.py --diff <page>   what changed in English, for a ja or ko page
"""
from __future__ import annotations

import argparse
import difflib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_source  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "website/src/content/docs"
LANGS = docs_source.LANGS


def status(docs: Path = DOCS) -> tuple[dict, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    pages: dict[str, dict] = {}
    english = {}
    for p in sorted(docs.rglob("*.mdx")):
        errors.append(f"{p.relative_to(docs).as_posix()}: .mdx is not supported by the checks")
    for p in sorted(docs.rglob("*.md")):
        rel = p.relative_to(docs).as_posix()
        kind = docs_source.classify(rel)
        if kind is None:
            errors.append(f"{rel}: not a place the site has (a language of {LANGS}, the overview, guide/<os>/ of {docs_source.OSES}, spec/)")
            continue
        if kind.lang != "en":
            continue
        english[rel] = docs_source.parse(p)
        errors += [f"{rel}: {e}" for e in english[rel].errors]
    for lang in LANGS:
        for p in sorted((docs / lang).rglob("*.md")):
            rel = p.relative_to(docs).as_posix()
            en_rel = rel.split("/", 1)[1]
            if en_rel.startswith("spec/"):
                errors.append(f"{rel}: spec pages are English only")
                continue
            page = docs_source.parse(p)
            errors += [f"{rel}: {e}" for e in page.errors]
            en = english.get(en_rel)
            if en is None:
                errors.append(f"{rel}: no English page {en_rel}")
                continue
            en_by_id = {s.id: s for s in en.sections}
            en_hash = {s.id: s.hash for s in en.sections}
            sections = {}
            for s in page.sections:
                if s.id not in en_hash:
                    errors.append(f"{rel}:{s.comment_line + 1}: id {s.id} is not on the English page")
                elif s.src is None:
                    errors.append(f"{rel}:{s.comment_line + 1}: id {s.id} has no src")
                else:
                    sections[s.id] = "ok" if s.src == en_hash[s.id] else "stale"
                    if sections[s.id] == "ok":
                        for d in docs_source.shape_differences(en_by_id[s.id], s):
                            errors.append(f"{rel}:{s.heading_line + 1}: {s.id} matches its English hash but not its shape: {d}")
            order = [s.id for s in page.sections if s.id in en_hash]
            if order != [sid for sid in en_hash if sid in set(order)]:
                warnings.append(f"{rel}: sections in another order than on the English page")
            for sid in en_hash:
                sections.setdefault(sid, "missing")
            titles = {s.id: s.title for s in en.sections}
            intro = (page.front.get("translation") or {}).get("intro")
            if intro is None:
                errors.append(f"{rel}: no translation.intro in the front matter")
            # the sidebar of each language lists the pages in the order English gives
            order = (page.front.get("sidebar") or {}).get("order")
            en_order = (en.front.get("sidebar") or {}).get("order")
            if order != en_order:
                errors.append(f"{rel}: sidebar.order {order}, English {en_order}")
            intro_state = "ok" if intro == en.intro_hash else "stale"
            if intro_state == "ok":
                for d in docs_source.shape_compare(docs_source.shape_of(0, en.intro), docs_source.shape_of(0, page.intro)):
                    errors.append(f"{rel}: the intro matches its English hash but not its shape: {d}")
            pages[rel] = {
                "english": en_rel,
                "intro": intro_state,
                "sections": sections,
                "missing": [{"id": sid, "title": titles[sid]} for sid, v in sections.items() if v == "missing"],
                "stale": intro_state != "ok" or any(v != "ok" for v in sections.values()),
            }
    untranslated = [
        f"{lang}/{rel}" for lang in LANGS for rel in english if not rel.startswith("spec/") and f"{lang}/{rel}" not in pages
    ]
    return {"pages": pages, "untranslated": untranslated}, errors, warnings


def english_history(en_rel: str, docs: Path = DOCS, root: Path = ROOT) -> list[tuple[str, str]]:
    """(commit, text) of the English page, newest first, as committed (renames followed); empty outside git."""
    path = (docs / en_rel).relative_to(root).as_posix()
    found = subprocess.run(
        ["git", "-C", str(root), "log", "--follow", "--format=%H", "--name-only", "--", path],
        capture_output=True, text=True,
    )
    if found.returncode != 0:  # not in a repository: no history, so the English text now is shown whole
        return []
    log = found.stdout.split("\n")
    out = []
    commit = None
    for line in log:
        if len(line) == 40 and all(c in "0123456789abcdef" for c in line):
            commit = line
        elif line and commit:
            shown = subprocess.run(["git", "-C", str(root), "show", f"{commit}:{line}"], capture_output=True, text=True)
            if shown.returncode == 0:
                out.append((commit, shown.stdout))
            commit = None
    return out


def diff(rel: str, docs: Path = DOCS, root: Path = ROOT, out=None) -> int:
    """Print, for each stale part of a translated page, the English diff since it was translated, the
    translation as it is, and the hash to write; and the sections not translated yet. 1 when the state has
    errors (printed too) or rel is not a translated page."""
    out = out or sys.stdout
    state, errors, _ = status(docs)
    for e in errors:
        print("ERROR", e, file=out)
    if rel not in state["pages"]:
        print(f"{rel}: not a translated page", file=out)
        return 1
    page_state = state["pages"][rel]
    en_rel = page_state["english"]
    en = docs_source.parse(docs / en_rel)
    tr = docs_source.parse(docs / rel)
    history = [(c, docs_source.parse(docs / en_rel, text)) for c, text in english_history(en_rel, docs, root)]
    parts = []
    intro = (tr.front.get("translation") or {}).get("intro")
    intro_lines = lambda pg: [str(pg.front.get("title", ""))] + pg.intro  # noqa: E731
    if page_state["intro"] != "ok":
        parts.append(("the intro (translation.intro)", intro, en.intro_hash, intro_lines, intro_lines(tr)))
    by_id = {s.id: s for s in tr.sections}
    for s in en.sections:
        if page_state["sections"].get(s.id) == "stale":
            parts.append((f"{s.id} ({s.title})", by_id[s.id].src, s.hash,
                          lambda pg, sid=s.id: next((x.own for x in pg.sections if x.id == sid), None), by_id[s.id].own))
    if not parts and not page_state["missing"]:
        print(f"{rel}: nothing is stale or missing", file=out)
    for name, old_hash, new_hash, lines_of, translated in parts:
        now = lines_of(en)
        then = next(((c, lines_of(pg)) for c, pg in history
                     if lines_of(pg) is not None and docs_source.short_hash("\n".join(lines_of(pg))) == old_hash), None)
        print(f"=== {name}: recorded {old_hash}, English now {new_hash}", file=out)
        if then is None:
            print("--- no committed English text has the recorded hash: the English text now, whole", file=out)
            print("\n".join(now), file=out)
        else:
            print(f"--- English at {then[0][:10]} (when translated) -> now", file=out)
            out.writelines(difflib.unified_diff([l + "\n" for l in then[1]], [l + "\n" for l in now], "then", "now", n=2))
        print(f"--- the translation now ({rel})", file=out)
        print("\n".join(translated), file=out)
        print(f"write {new_hash} once the translation follows the English text now", file=out)
        print(file=out)
    for m in page_state["missing"]:
        print(f"=== {m['id']} ({m['title']}): not translated yet; translate it and write src "
              f"{next(s.hash for s in en.sections if s.id == m['id'])}", file=out)
    return 1 if errors else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, help="write the state here (for the build)")
    ap.add_argument("--diff", metavar="PAGE", help="a ja or ko page, as ja/guide/ios/clipboard.md")
    args = ap.parse_args()
    if args.diff:
        return diff(args.diff)
    state, errors, warnings = status()
    counts = {"ok": 0, "stale": 0, "missing": 0}
    for page in state["pages"].values():
        for v in page["sections"].values():
            counts[v] += 1
    stale_pages = [rel for rel, p in state["pages"].items() if p["stale"]]
    print(f"translated pages {len(state['pages'])}, sections {counts}, pages with a stale or missing part {len(stale_pages)}")
    for rel in stale_pages:
        print(f"  {rel}")
    print(f"pages with no translation: {len(state['untranslated'])}")
    for rel in state["untranslated"]:
        print(f"  {rel}")
    for w in warnings:
        print("WARNING", w)
    for e in errors:
        print("ERROR", e)
    if errors:
        return 1
    if args.json:
        args.json.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
