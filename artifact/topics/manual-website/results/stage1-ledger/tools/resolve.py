"""Resolve routes.toml against the units of manual/1.15.0 (design v2, 4.1-4.2, 3.1).

For every English unit: where it goes (page, or a drop with its reason), the new heading level and id.
ja and ko take the place of the English unit they are aligned with (the alignment is checked again here:
same sections, same unit types in the same order). Then the old anchors and every link of a placed unit
are resolved to a place on the new site.

Usage: python3 -I resolve.py <routes.toml> <out dir>
Writes to <out dir>:
  plan.tsv     one row per unit of the 15 files (blank lines too); `gap` is the number of blank lines
               before the unit in the source, so that the move script can keep tables and tight lists whole
  anchors.tsv  old file + old anchor -> new page + new id ("" = the top of the page, "-" = nowhere)
  links.tsv    every link in a placed unit -> new page + new id
  markers.tsv  spec-todo markers: spec page, frame section, the guide section they point at
Exit 1 on any error below; this checks the table only (the move script and the checker are 1c).
"""
from __future__ import annotations

import collections
import hashlib
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from align import LANGS, PAGES, SKIP, sections  # noqa: E402
from ledger_lib import Unit, anchors, github_slug, split  # noqa: E402

REASONS = {"toc", "language-links", "hr", "replaced", "unused-image"}
ID_OK = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MD_LINK = re.compile(r"\]\(([^)]*)\)")
HTML_HREF = re.compile(r"<a\s[^>]*href=\"([^\"]*)\"")
REF_DEF = re.compile(r"^\s*\[[^\]]+\]:\s", re.M)
FEATURES = {"clipboard", "dialog", "notification", "share"}


def new_id(title: str) -> str:
    """Design v2 3.1: the GitHub anchor without the repeat number, '_' to '-', repeated '-' to one."""
    s = github_slug(title).replace("_", "-")
    return re.sub(r"-{2,}", "-", s).strip("-")


def heading_paths(units: list[Unit]) -> dict[int, list[str]]:
    """{section ordinal: the paths of the section and of its ancestors, deepest first}.
    A path is the heading titles below the file's title, joined with " / ". Kept as a list, so that a
    title that itself contains " / " (Read / Inspect) is never taken for two levels."""
    stack: list[tuple[int, str]] = []
    out: dict[int, list[str]] = {0: [""]}
    for u in units:
        if u.type != "heading":
            continue
        if u.n == 1 and u.level == 1:
            out[u.section] = [""]
            continue
        while stack and stack[-1][0] >= u.level:
            stack.pop()
        stack.append((u.level, u.title))
        out[u.section] = [" / ".join(t for _, t in stack[:k]) for k in range(len(stack), 0, -1)] + [""]
    return out


def page_os(page: str) -> str | None:
    parts = page.split("/")
    return parts[1] if parts[0] == "guide" else None


def main() -> int:
    return run(Path(sys.argv[1]), Path(sys.argv[2]))


def run(routes_path: Path, dst: Path, quiet: bool = False) -> int:
    dst.mkdir(parents=True, exist_ok=True)
    cfg = tomllib.loads(routes_path.read_text(encoding="utf-8"))
    root = Path(__file__).resolve().parents[6]
    src = root / cfg["source"]["dir"]
    errors: list[str] = []
    pages = {p["path"]: p for p in cfg["page"]}
    mode = cfg["spec"]["mode"]
    if mode not in ("move", "todo"):
        errors.append(f"[spec] mode {mode!r}: move or todo")
    frame = {f["id"]: f for f in cfg["spec"]["frame"]}

    def check_to(where: str, to) -> list[str]:
        tos = to if isinstance(to, list) else [to]
        for t in tos:
            if t != "drop" and t not in pages:
                errors.append(f"{where}: page {t!r} is not in [[page]]")
        return tos

    plan_rows = ["lang\tunit\tlines\tgap\ttype\tsection\tto\theading\tlevel\tid\treason"]
    anchor_rows = ["old_file\told_anchor\tnew_page\tnew_id"]
    marker_rows = ["spec_page\tunder\tguide_page\tguide_id\tsource_section"]
    amap: dict[tuple[str, str], tuple[str, str]] = {}
    placed: list[tuple[Unit, str]] = []  # (unit, its page) for every placed unit of the 3 languages
    placed_en: dict[str, tuple] = {}  # en unit id -> (tos, heading action, level, id, reason)
    anchor_to: dict[str, tuple[str, str]] = {}  # en heading unit id -> (new page or "-", new id or "")
    used_units: set[str] = set()
    unit_rules = {u["unit"]: u for u in cfg.get("unit", [])}
    hand_ids = {u["unit"]: u["id"] for u in cfg.get("id", [])}
    ids_on_page: dict[str, dict[str, str]] = collections.defaultdict(dict)
    for p in pages:
        if p.startswith("spec/"):
            for fid in frame:
                ids_on_page[p][fid] = "frame"
    counts = collections.Counter()
    hashes = []

    def gaps(units: list[Unit]) -> dict[str, int]:
        out, run = {}, 0
        for u in units:
            if u.type == "blank":
                run += 1
            else:
                out[u.id], run = run, 0
        return out

    en_units: dict[str, list[Unit]] = {}
    known_by_file: dict[str, set[str]] = {}
    heading_at: dict[tuple[str, str], str] = {}  # (file, section path) -> heading unit id
    for page in PAGES:
        name = f"{page}.md"
        text = (src / name).read_text(encoding="utf-8")
        hashes.append(f"{hashlib.sha256(text.encode()).hexdigest()}  {name}")
        units = split(name, text)
        en_units[page] = units
        gap = gaps(units)
        paths = heading_paths(units)
        known = {ps[0] for ps in paths.values()}
        known_by_file[name] = known
        routes = [r for r in cfg["route"] if r["file"] == name]
        for r in routes:
            if r["section"] not in known:
                errors.append(f"route {name} / {r['section']!r}: no such section")

        def route_for(sec: int, skip_spec: bool) -> dict | None:
            for path in paths[sec]:  # deepest first
                for r in routes:
                    if r["section"] == path and not (skip_spec and str(r["to"]).startswith("spec/")):
                        return r
            return None

        for u in units:
            rule = unit_rules.get(u.id)
            route = route_for(u.section, skip_spec=(mode == "todo"))
            spec_route = route_for(u.section, skip_spec=False)
            reason = level = hid = action = ""
            section_path = paths[u.section][0]
            if rule:
                used_units.add(u.id)
                tos = check_to(u.id, rule["to"])
                reason = rule.get("reason", "")
                if u.type == "heading":
                    action = rule.get("heading", "drop")
                    if action not in ("title", "drop"):
                        errors.append(f"[[unit]] {u.id}: heading must be title or drop (a kept heading needs a route)")
                    if action == "title":
                        level = "title"
                    if tos != ["drop"] and action == "drop":
                        errors.append(f"[[unit]] {u.id}: a dropped heading cannot go to a page")
            elif u.type in ("hr", "blank"):
                tos, reason = ["drop"], u.type
            elif route is None:
                errors.append(f"{u.id} (line {u.start}): no route")
                continue
            else:
                tos = check_to(f"route {name} / {route['section']}", route["to"])
                is_root = u.type == "heading" and section_path == route["section"]
                if tos == ["drop"]:
                    reason = route.get("reason", "")
                if u.type == "heading":
                    action = route.get("heading", "keep") if is_root else "keep"
                    if tos == ["drop"]:
                        action = "drop"
                    elif action == "drop":
                        # the heading goes, its content stays: links to it go to the top of that page
                        anchor_to[u.id] = (tos[0], "")
                        tos, reason = ["drop"], route.get("reason", "")
                    elif action == "title":
                        level = "title"
                    elif action == "keep":
                        shift = route.get("shift", 0)
                        lv = u.level + shift
                        if not 2 <= lv <= 6:
                            errors.append(f"{u.id} (line {u.start}): level {lv}")
                        level = str(lv)
                        hid = (route.get("id") if is_root and route.get("id") else None) or hand_ids.pop(u.id, None) or new_id(u.title)
                    else:
                        errors.append(f"route {route['section']}: heading {action!r}")
                    if is_root and route.get("anchor"):
                        if route["anchor"] not in pages:
                            errors.append(f"route {route['section']}: anchor page {route['anchor']!r} is not in [[page]]")
                        anchor_to[u.id] = (route["anchor"], "")
                if tos[0].startswith("spec/") and is_root and route.get("under") not in frame:
                    errors.append(f"route {route['section']}: spec route without a frame section in `under`")
            # spec-todo markers: every spec route in todo mode, and every [[marker]]
            if (
                mode == "todo"
                and u.type == "heading"
                and spec_route is not None
                and str(spec_route["to"]).startswith("spec/")
                and section_path == spec_route["section"]
            ):
                if spec_route.get("under") not in frame:
                    errors.append(f"route {spec_route['section']}: spec route without a frame section in `under`")
                marker_rows.append(f"{spec_route['to']}\t{spec_route.get('under')}\t{tos[0]}\t{hid}\t{name} / {section_path}")
            if tos == ["drop"]:
                if reason not in REASONS | {"blank"}:
                    errors.append(f"{u.id} (line {u.start}): drop without a known reason ({reason!r})")
                if reason == "replaced":
                    src_rule = rule or route
                    if not (src_rule.get("target") and src_rule.get("keeps")):
                        errors.append(f"{u.id}: replaced without target/keeps")
            if hid:
                if not ID_OK.match(hid):
                    errors.append(f"{u.id} (line {u.start}): id {hid!r}")
                for t in tos:
                    if hid in ids_on_page[t]:
                        errors.append(f"{t}: id {hid!r} for {u.id} and {ids_on_page[t][hid]}")
                    ids_on_page[t][hid] = u.id
            placed_en[u.id] = (tos, action, level, hid, reason)
            if u.type == "heading" and u.id not in anchor_to:
                anchor_to[u.id] = ("-", "") if tos == ["drop"] else (tos[0], hid)
            plan_rows.append(
                f"en\t{u.id}\t{u.start}-{u.end}\t{gap.get(u.id, '')}\t{u.type}\t{section_path}\t{','.join(tos)}\t{action}\t{level}\t{hid}\t{reason}"
            )
            if u.type != "blank":
                counts[tos[0] if len(tos) == 1 else "title*"] += 1
            if tos != ["drop"]:
                placed.append((u, tos[0]))
        old = anchors(units)
        for u in units:
            if u.type == "heading":
                heading_at[(name, paths[u.section][0])] = u.id
                anchor_rows.append(f"{name}\t{old[u.section]}\t{anchor_to[u.id][0]}\t{anchor_to[u.id][1]}")
                amap[(name, old[u.section])] = anchor_to[u.id]

    for m in cfg.get("marker", []):
        if m["section"] not in known_by_file.get(m["file"], set()):
            errors.append(f"[[marker]] {m['file']} / {m['section']!r}: no such section")
        if m["page"] not in pages or m.get("under") not in frame:
            errors.append(f"[[marker]] {m['section']}: page or under")
        place = anchor_to.get(heading_at.get((m["file"], m["section"]), ""), ("-", ""))
        if place[0] == "-" or not place[1]:
            errors.append(f"[[marker]] {m['section']}: the section has no place with an id in the guide")
        marker_rows.append(f"{m['page']}\t{m['under']}\t{place[0]}\t{place[1]}\t{m['file']} / {m['section']}  (stays in the guide: {m['why']})")
    for name in hand_ids:
        errors.append(f"[[id]] {name}: not a kept heading")
    for name in unit_rules:
        if name not in used_units:
            errors.append(f"[[unit]] {name}: no such unit")

    # ja and ko follow the aligned English unit; the alignment is checked again, not assumed
    lost = collections.Counter()
    for page in PAGES:
        en_s = sections(en_units[page])
        for lang in LANGS:
            name = f"{page}.{lang}.md"
            text = (src / name).read_text(encoding="utf-8")
            hashes.append(f"{hashlib.sha256(text.encode()).hexdigest()}  {name}")
            units = split(name, text)
            gap = gaps(units)
            tr_s = sections(units)
            pair = {}
            if sorted(en_s) != sorted(tr_s):
                errors.append(f"{name}: sections differ from English")
                continue
            for sec, eus in en_s.items():
                tus = tr_s[sec]
                if [(u.type, u.level) for u in eus] != [(u.type, u.level) for u in tus]:
                    errors.append(f"{name}: section {sec} is not aligned with English (run align.py)")
                    continue
                for e, t in zip(eus, tus):
                    pair[t.id] = e
            old = anchors(units)
            for u in units:
                if u.type in SKIP:
                    plan_rows.append(f"{lang}\t{u.id}\t{u.start}-{u.end}\t{gap.get(u.id, '')}\t{u.type}\t\tdrop\t\t\t\t{u.type}")
                    continue
                if u.id not in pair:
                    continue  # reported above
                e = pair[u.id]
                tos, action, level, hid, reason = placed_en[e.id]
                if tos[0].startswith("spec/"):
                    tos, reason = ["drop"], "merged-into-english-spec"
                    lost[lang] += 1
                plan_rows.append(
                    f"{lang}\t{u.id}\t{u.start}-{u.end}\t{gap.get(u.id, '')}\t{u.type}\t{e.id}\t{','.join(tos)}\t{action}\t{level}\t{hid}\t{reason}"
                )
                if u.type == "heading":
                    # the English heading's place, also for a section moved to the English spec page
                    anchor_rows.append(f"{name}\t{old[u.section]}\t{anchor_to[e.id][0]}\t{anchor_to[e.id][1]}")
                    amap[(name, old[u.section])] = anchor_to[e.id]
                if tos != ["drop"]:
                    placed.append((u, tos[0]))

    # every link of a placed unit must reach a place on the new site; a form not understood stops
    link_rows = ["unit\tline\tlink\tnew_page\tnew_id"]
    links = collections.Counter()
    for u, at in placed:
        if REF_DEF.search(u.text) and u.type != "code":
            errors.append(f"{u.id} (line {u.start}): reference-style link definition")
        if u.type == "code":
            continue
        targets = MD_LINK.findall(u.text) + HTML_HREF.findall(u.text)
        for target in targets:
            if re.match(r"^(https?:|mailto:)", target):
                links["external"] += 1
                continue
            m = re.fullmatch(r"([A-Za-z0-9_.-]*\.md)?(?:#([^\s\"]+))?", target)
            if not m or not (m.group(1) or m.group(2)):
                errors.append(f"{u.id} (line {u.start}): link ({target}) is not a form the move understands")
                continue
            file = m.group(1) or u.file
            if m.group(2):
                where = amap.get((file, m.group(2)))
            else:
                feature = file.split(".")[0]
                if feature == "index":
                    where = ("index", "")
                elif feature in FEATURES and page_os(at):
                    # one source file is four pages now: a link from a page of one OS means that OS
                    where = (f"guide/{page_os(at)}/{feature}", "")
                    if where[0] not in pages:
                        where = None
                else:
                    where = None
            if where is None or where[0] == "-":
                errors.append(f"{u.id} (line {u.start}): link ({target}) reaches nothing ({where})")
                continue
            links["to a section" if where[1] else "to a page top"] += 1
            link_rows.append(f"{u.id}\t{u.start}\t{target}\t{where[0]}\t{where[1]}")

    # images not used by any page: listed in the table, and really unused
    used_images = set()
    for p in src.glob("*.md"):
        used_images |= set(re.findall(r"images/[^\"\s)]+", p.read_text(encoding="utf-8")))
    all_images = {str(p.relative_to(src)) for p in (src / "images").rglob("*.png")}
    unused = set(cfg.get("images", {}).get("unused", []))
    if unused != all_images - used_images:
        errors.append(f"[images] unused {sorted(unused)} != {sorted(all_images - used_images)}")
    if used_images - all_images:
        errors.append(f"missing images {sorted(used_images - all_images)}")

    header = "".join(f"# sha256 {h}\n" for h in hashes)
    (dst / "plan.tsv").write_text(header + "\n".join(plan_rows) + "\n", encoding="utf-8")
    (dst / "anchors.tsv").write_text("\n".join(anchor_rows) + "\n", encoding="utf-8")
    (dst / "links.tsv").write_text("\n".join(link_rows) + "\n", encoding="utf-8")
    (dst / "markers.tsv").write_text("\n".join(marker_rows) + "\n", encoding="utf-8")

    if not quiet:
        print(f"spec mode: {mode}")
        print("English units (not blank) by destination:")
        for to, n in sorted(counts.items()):
            print(f"  {to}\t{n}")
        print("ja/ko units merged into the English spec:", dict(lost))
        print("links in placed units (3 languages):", dict(links))
        print("spec-todo markers:", len(marker_rows) - 1)
    for e in errors:
        print("ERROR", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
