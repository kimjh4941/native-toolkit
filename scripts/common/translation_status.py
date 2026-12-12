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
page (not supported by the checks yet: extend docs_source and the plugins together before using one).

Usage:
  python3 -I scripts/common/translation_status.py                 report
  python3 -I scripts/common/translation_status.py --json <file>   also write the state for the build
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_source  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "website/src/content/docs"
LANGS = ("ja", "ko")


def status(docs: Path = DOCS) -> tuple[dict, list[str]]:
    errors: list[str] = []
    pages: dict[str, dict] = {}
    english = {}
    for p in sorted(docs.rglob("*.mdx")):
        errors.append(f"{p.relative_to(docs).as_posix()}: .mdx is not supported by the checks")
    for p in sorted(docs.rglob("*.md")):
        rel = p.relative_to(docs).as_posix()
        if rel.split("/", 1)[0] in LANGS:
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
            en_hash = {s.id: s.hash for s in en.sections}
            sections = {}
            for s in page.sections:
                if s.id not in en_hash:
                    errors.append(f"{rel}:{s.comment_line + 1}: id {s.id} is not on the English page")
                elif s.src is None:
                    errors.append(f"{rel}:{s.comment_line + 1}: id {s.id} has no src")
                else:
                    sections[s.id] = "ok" if s.src == en_hash[s.id] else "stale"
            for sid in en_hash:
                sections.setdefault(sid, "missing")
            titles = {s.id: s.title for s in en.sections}
            intro = (page.front.get("translation") or {}).get("intro")
            if intro is None:
                errors.append(f"{rel}: no translation.intro in the front matter")
            intro_state = "ok" if intro == en.intro_hash else "stale"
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
    return {"pages": pages, "untranslated": untranslated}, errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, help="write the state here (for the build)")
    args = ap.parse_args()
    state, errors = status()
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
    for e in errors:
        print("ERROR", e)
    if errors:
        return 1
    if args.json:
        args.json.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
