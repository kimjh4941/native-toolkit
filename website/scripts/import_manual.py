#!/usr/bin/env python3
"""Stage 0 prototype: copy a frozen manual/<version>/ into the Starlight content folder.

Only mechanical changes are made, so the prototype measures how well the current
Markdown fits Starlight:

- the UTF-8 BOM is removed
- the first H1 becomes the front matter title
- when a page has more H1s, every heading moves down one level (Starlight renders the title as the only H1)
- the language suffix moves into a folder (`clipboard.ja.md` -> `ja/clipboard.md`), and links and image paths
  are rewritten to stay GitHub-style relative links between the new files; src/plugins/site-links.mjs
  turns them into site paths at build time

Usage: import_manual.py <manual dir> <website dir> [--omit name.md ...]
"""
from __future__ import annotations

import argparse
import json
import posixpath
import re
import shutil
from pathlib import Path

LANGS = ("ja", "ko")
FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})(\s+)(.*)$")
MD_LINK = re.compile(r"\]\(([A-Za-z0-9_.-]+\.md)(#[^)\s]*)?\)")
IMG_SRC = re.compile(r'(src=")(images/[^"]+)(")')
MD_IMG = re.compile(r"(!\[[^\]]*\]\()(images/[^)\s]+)(\))")


def split_name(name: str) -> tuple[str, str]:
    stem = name[:-3]
    for lang in LANGS:
        if stem.endswith("." + lang):
            return stem[: -len(lang) - 1], lang
    return stem, "en"


def file_path(stem: str, lang: str) -> str:
    return f"{stem}.md" if lang == "en" else f"{lang}/{stem}.md"


def rel(from_file: str, to_path: str) -> str:
    """GitHub-style link from one source file to another file (relative to the file's folder)."""
    return posixpath.relpath(to_path, posixpath.dirname(from_file) or ".")


def convert(text: str, stem: str, lang: str) -> tuple[str, dict]:
    text = text.lstrip("﻿")
    lines = text.split("\n")
    in_fence = False
    h1_rows = []
    for i, line in enumerate(lines):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence and re.match(r"^#\s+", line):
            h1_rows.append(i)
    if not h1_rows:
        raise SystemExit(f"{stem}.{lang}: no H1")
    title = re.sub(r"^#\s+", "", lines[h1_rows[0]]).strip()
    del lines[h1_rows[0]]
    demote = len(h1_rows) > 1
    here = file_path(stem, lang)
    stats = {"links": 0, "images": 0, "demoted": demote}
    out = []
    in_fence = False
    for line in lines:
        if FENCE.match(line):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue
        m = HEADING.match(line)
        if m and demote:
            level = min(len(m.group(1)) + 1, 6)
            line = "#" * level + m.group(2) + m.group(3)

        def fix_link(mm: re.Match) -> str:
            t_stem, t_lang = split_name(mm.group(1))
            stats["links"] += 1
            return "](" + rel(here, file_path(t_stem, t_lang)) + (mm.group(2) or "") + ")"

        line = MD_LINK.sub(fix_link, line)

        def fix_img(mm: re.Match) -> str:
            stats["images"] += 1
            return mm.group(1) + rel(here, mm.group(2)) + mm.group(3)

        line = IMG_SRC.sub(fix_img, line)
        line = MD_IMG.sub(fix_img, line)
        out.append(line)
    body = "\n".join(out).lstrip("\n")
    front = "---\ntitle: " + json.dumps(title, ensure_ascii=False) + "\n---\n\n"
    return front + body, stats


def extract_section(text: str, heading: str) -> str:
    """Return one section (heading line to the next heading of the same or higher level)."""
    lines = text.lstrip("﻿").split("\n")
    start = next(i for i, l in enumerate(lines) if l.strip() == heading)
    level = len(heading) - len(heading.lstrip("#"))
    end = len(lines)
    in_fence = False
    for j in range(start + 1, len(lines)):
        if FENCE.match(lines[j]):
            in_fence = not in_fence
        m = None if in_fence else HEADING.match(lines[j])
        if m and len(m.group(1)) <= level:
            end = j
            break
    return "\n".join(lines[start + 1 : end]).strip() + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("manual")
    ap.add_argument("website")
    ap.add_argument("--omit", nargs="*", default=[])
    a = ap.parse_args()
    manual = Path(a.manual)
    site = Path(a.website)
    docs = site / "src/content/docs"
    if docs.exists():
        shutil.rmtree(docs)
    docs.mkdir(parents=True)
    report = {}
    for src in sorted(manual.glob("*.md")):
        if src.name in a.omit:
            report[src.name] = "omitted"
            continue
        stem, lang = split_name(src.name)
        body, stats = convert(src.read_text(encoding="utf-8"), stem, lang)
        dest = docs / ("" if lang == "en" else lang) / f"{stem}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(body, encoding="utf-8")
        report[src.name] = stats

    # An English-only spec sample, to test the "English only" notice in ja and ko.
    section = extract_section((manual / "clipboard.md").read_text(encoding="utf-8"), "#### Threads and callbacks")
    spec = docs / "spec/clipboard.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text(
        '---\ntitle: "Clipboard specification (sample)"\n---\n\n'
        "Prototype page: one section copied from the Android part of the clipboard guide. "
        "Spec pages are English only.\n\n## Threads and callbacks\n\n" + section,
        encoding="utf-8",
    )

    images = site / "public/images"
    if images.exists():
        shutil.rmtree(images)
    shutil.copytree(manual / "images", images)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
