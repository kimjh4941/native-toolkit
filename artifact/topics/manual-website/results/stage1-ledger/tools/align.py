"""Align manual/<version>/<page>.ja.md and .ko.md with the English page, unit by unit (design v2, 4.4).

Sections are matched by heading ordinal (the three languages have the same headings in the same order).
Inside a section the units are matched in order, after removing blanks and horizontal rules
(hr are dropped from the site anyway). For each matched pair it checks:

- same unit type, and the same heading level for headings
- the same image paths
- the same code after removing comments (ledger_lib.code_only), and the same fence language
- the same set of backticked names (a warning only: a translation may add or drop one)

Usage: python3 -I align.py <manual dir> <out dir>
Writes <out dir>/alignment.tsv (one row per English unit and language) and
<out dir>/code-diff.md (the code blocks that differ even without comments), and prints a summary.
Exit 1 when a section cannot be aligned (type sequence, level, image or fence language differs).
"""
from __future__ import annotations

import difflib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import Unit, code_body, code_only, images, split, ticked_names  # noqa: E402

PAGES = ["index", "clipboard", "dialog", "notification", "share"]
LANGS = ["ja", "ko"]
SKIP = {"blank", "hr"}


def sections(units: list[Unit]) -> dict[int, list[Unit]]:
    out: dict[int, list[Unit]] = {}
    for u in units:
        if u.type not in SKIP:
            out.setdefault(u.section, []).append(u)
    return out


def main() -> int:
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    dst.mkdir(parents=True, exist_ok=True)
    rows = ["en_unit\ten_lines\tlang\tunit\tlines\ttype\tcheck"]
    fatal: list[str] = []
    warns: list[str] = []
    code_diffs: list[tuple[str, str, Unit, Unit, list[str]]] = []
    counts = {"pairs": 0, "code": 0, "code_same_raw": 0, "code_same_without_comments": 0, "code_diff": 0}
    for page in PAGES:
        en = split(f"{page}.md", (src / f"{page}.md").read_text(encoding="utf-8"))
        en_s = sections(en)
        for lang in LANGS:
            name = f"{page}.{lang}.md"
            tr = split(name, (src / name).read_text(encoding="utf-8"))
            tr_s = sections(tr)
            if sorted(en_s) != sorted(tr_s):
                fatal.append(f"{name}: sections {len(tr_s)} != {len(en_s)}")
                continue
            for sec, eus in en_s.items():
                tus = tr_s[sec]
                et = [u.type for u in eus]
                tt = [u.type for u in tus]
                if et != tt:
                    fatal.append(f"{name}: section {sec} ({eus[0].lines[0][:50]}) types differ: {et} / {tt}")
                    continue
                for e, t in zip(eus, tus):
                    counts["pairs"] += 1
                    check = "ok"
                    if e.type == "heading" and e.level != t.level:
                        fatal.append(f"{t.id} line {t.start}: heading level {t.level} != {e.level}")
                        check = "level"
                    if images(e) != images(t):
                        fatal.append(f"{t.id} line {t.start}: images {images(t)} != {images(e)}")
                        check = "image"
                    if e.type == "code":
                        counts["code"] += 1
                        if e.lang != t.lang:
                            fatal.append(f"{t.id} line {t.start}: fence {t.lang!r} != {e.lang!r}")
                            check = "fence"
                        elif e.text == t.text:
                            counts["code_same_raw"] += 1
                            check = "code-same"
                        else:
                            a, b = code_only(code_body(e), e.lang), code_only(code_body(t), t.lang)
                            if a == b:
                                counts["code_same_without_comments"] += 1
                                check = "code-comments"
                            else:
                                counts["code_diff"] += 1
                                check = "code-diff"
                                diff = list(difflib.unified_diff(a, b, "en", lang, lineterm="", n=0))
                                code_diffs.append((page, lang, e, t, diff))
                    elif e.type not in ("heading",) and ticked_names(e) != ticked_names(t):
                        miss = sorted(ticked_names(e) - ticked_names(t))
                        extra = sorted(ticked_names(t) - ticked_names(e))
                        warns.append(f"{t.id}\t{t.start}\t{e.id}\t{e.start}\tmissing={miss}\textra={extra}")
                        if check == "ok":
                            check = "names"
                    rows.append(f"{e.id}\t{e.start}-{e.end}\t{lang}\t{t.id}\t{t.start}-{t.end}\t{t.type}\t{check}")
    (dst / "alignment.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (dst / "names-warnings.tsv").write_text(
        "unit\tline\ten_unit\ten_line\tdifference\n" + "\n".join(warns) + ("\n" if warns else ""), encoding="utf-8"
    )
    out = ["# Code blocks that differ from English without comments", ""]
    out.append(f"{len(code_diffs)} of {counts['code']} translated code blocks. Diff of the code lines only (en → translation).")
    out.append("")
    for page, lang, e, t, diff in code_diffs:
        out.append(f"## {t.id} (line {t.start}) ↔ {e.id} (line {e.start}), {e.lang or 'no language'}")
        out.append("")
        out.append("```diff")
        out.extend(diff[2:])
        out.append("```")
        out.append("")
    (dst / "code-diff.md").write_text("\n".join(out), encoding="utf-8")
    print(counts)
    print(f"names warnings: {len(warns)}")
    for f in fatal:
        print("FATAL", f)
    return 1 if fatal else 0


if __name__ == "__main__":
    sys.exit(main())
