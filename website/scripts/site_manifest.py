#!/usr/bin/env python3
"""The list of published documentation, website/versions.json (stage 2 design v2, 4.1).

Each version has one row, for the revision in use: the docs tag, the archive attached to that tag's release and
the archive's SHA-256. Earlier revisions stay in their releases and in git. The versions on the site are the
newest `keep_on_site` rows without "on_site": false, and the newest of those is the latest; neither is written
down, so the file cannot contradict itself.

Usage (from website/):
  python3 -I scripts/site_manifest.py check
  python3 -I scripts/site_manifest.py add docs/<version>-<revision>

`add` downloads the archive, hashes it, compares with the digest GitHub shows and with the tag's commit, and
writes the row: nobody copies a hash by hand. Commit the change on a branch cut from main
(agent-rules/workflows/publish-site/workflow.md). Needs `gh` for add.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_archive  # noqa: E402
import site_gh  # noqa: E402
from site_common import VERSION, WEBSITE, WITHDRAWN, Stop, asset_name, parse_docs_tag, read_json, sha256_file, version_key  # noqa: E402

KEYS = {"schema", "keep_on_site", "size_limit_mb", "versions", "before_website"}
ROW_KEYS = {"version", "tag", "asset", "sha256", "on_site", "reason"}
MAX_KEEP = 10
MAX_SIZE_MB = 900  # GitHub Pages takes 1 GB; no value in the file may ask for more


def validate(manifest) -> None:
    """Stop on anything the publishing tools would have to guess about."""
    if not isinstance(manifest, dict) or set(manifest) != KEYS:
        raise Stop(f"versions.json must have exactly the keys {sorted(KEYS)}")
    if type(manifest["schema"]) is not int or manifest["schema"] != 1:
        raise Stop(f"versions.json: schema {manifest['schema']!r}, this tool reads 1")
    for key, top in (("keep_on_site", MAX_KEEP), ("size_limit_mb", MAX_SIZE_MB)):
        value = manifest[key]
        if type(value) is not int or not 1 <= value <= top:
            raise Stop(f"versions.json: {key} must be a whole number from 1 to {top}, not {value!r}")
    if not isinstance(manifest["versions"], list) or not isinstance(manifest["before_website"], list):
        raise Stop("versions.json: versions and before_website must be lists")
    seen = set()
    for version in manifest["before_website"]:
        if not isinstance(version, str) or not VERSION.fullmatch(version):
            raise Stop(f"versions.json: before_website has {version!r}, not a version")
        if version in seen:
            raise Stop(f"versions.json: {version} is listed twice")
        seen.add(version)
    for row in manifest["versions"]:
        if not isinstance(row, dict) or not {"version", "tag", "asset", "sha256"} <= set(row) <= ROW_KEYS:
            raise Stop(f"versions.json: a row must have version, tag, asset and sha256, and may have on_site and reason: {row!r}")
        for key in ("version", "tag", "asset", "sha256"):
            if not isinstance(row[key], str):
                raise Stop(f"versions.json: {key} must be text: {row!r}")
        version, revision = parse_docs_tag(row["tag"])
        if row["version"] != version:
            raise Stop(f"versions.json: the row of {row['version']} has the tag {row['tag']}")
        if row["asset"] != asset_name(version, revision):
            raise Stop(f"versions.json: the archive of {row['tag']} is {asset_name(version, revision)}, not {row['asset']}")
        if not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]):
            raise Stop(f"versions.json: the sha256 of {row['tag']} is not 64 hexadecimal digits")
        if version in seen:
            raise Stop(f"versions.json: {version} is listed twice")
        seen.add(version)
        if "on_site" in row or "reason" in row:
            if row.get("on_site") is not False or not isinstance(row.get("reason"), str) or not row["reason"].strip():
                raise Stop(f"versions.json: {version} taken off the site needs \"on_site\": false and a reason")


    if manifest["versions"] and manifest["before_website"]:
        first = min((row["version"] for row in manifest["versions"]), key=version_key)
        last = max(manifest["before_website"], key=version_key)
        if version_key(last) > version_key(first):
            raise Stop(f"versions.json: before_website has {last}, which came after {first}")


def load(path: Path = WEBSITE / "versions.json") -> dict:
    manifest = read_json(path)
    validate(manifest)
    return manifest


def newest_first(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda row: version_key(row["version"]), reverse=True)


def select(manifest: dict) -> tuple[list[dict], list[dict]]:
    """(rows on the site, rows off it), newest first. The first row on the site is the latest version."""
    rows = newest_first(manifest["versions"])
    offered = [row for row in rows if row.get("on_site") is not False]
    on_site = offered[: manifest["keep_on_site"]]
    return on_site, [row for row in rows if row not in on_site]


def write(path: Path, manifest: dict) -> None:
    validate(manifest)
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def add(path: Path, tag: str) -> str:
    version, revision = parse_docs_tag(tag)
    manifest = load(path)
    asset = asset_name(version, revision)
    release = site_gh.release(tag)
    if release is None:
        raise Stop(f"there is no release {tag}")
    if release["isDraft"]:
        raise Stop(f"the release {tag} is still a draft")
    if release["name"].startswith(WITHDRAWN):
        raise Stop(f"the release {tag} is withdrawn: {release['name']}")
    with tempfile.TemporaryDirectory() as directory:
        archive = site_gh.download(tag, asset, Path(directory))
        digest = sha256_file(archive)
        site_gh.check_digest(release, asset, digest)
        info = site_archive.read_info(archive, version)
    site_archive.check_info(info, version, revision, site_gh.tag_commit(tag))
    row = {"version": version, "tag": tag, "asset": asset, "sha256": digest}
    old = next((r for r in manifest["versions"] if r["version"] == version), None)
    manifest["versions"] = newest_first([r for r in manifest["versions"] if r is not old] + [row])
    write(path, manifest)
    return f"{version}: {old['tag']} -> {tag}" if old else f"{version}: added, {tag}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check or extend website/versions.json.")
    ap.add_argument("--manifest", type=Path, default=WEBSITE / "versions.json")
    commands = ap.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    commands.add_parser("add").add_argument("tag")
    args = ap.parse_args(argv)
    try:
        if args.command == "add":
            print(add(args.manifest, args.tag))
        on_site, off_site = select(load(args.manifest))
    except Stop as stop:
        print(f"STOP {stop}", file=sys.stderr)
        return 1
    print(f"on the site: {', '.join(r['tag'] for r in on_site) or 'nothing yet'}; "
          f"latest: {on_site[0]['version'] if on_site else '-'}; off the site: {', '.join(r['tag'] for r in off_site) or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
