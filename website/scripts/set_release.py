#!/usr/bin/env python3
"""Move website/release.json to the version that is about to be released, at the start of the release workflow
(agent-rules/workflows/release/workflow.md, step 3).

The library version of each operating system is read from the names of the artifacts in dist/<version>/, so that the
manual and the API reference name what is really there. Nothing is written when an operating system has no artifact,
when its artifacts have more than one version, or when the version or a library would go back. Run again for the same
version it follows the artifacts, which may have been built again.

The page of the version, "Version" in src/content/docs/index.md and its translations, is written by hand;
scripts/common/verify_manual.sh stops until it has a heading for the version.

Usage: python3 -I website/scripts/set_release.py <version>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_common import VERSION, WEBSITE, Stop, read_json, version_key  # noqa: E402

# release.json's name -> (folder in dist/<version>/, the API for the platform's language, the C ABI)
ARTIFACTS = {
    "android": ("android", "android-native-toolkit-{}.aar", "android-native-toolkit-capi-{}.aar"),
    "ios": ("ios", "ios-native-toolkit-{}.xcframework", "ios-native-toolkit-capi-{}.xcframework"),
    "macos": ("mac", "mac-native-toolkit-{}.xcframework", "mac-native-toolkit-capi-{}.xcframework"),
    "windows": ("windows", "windows-native-toolkit-{}.nupkg", "windows-native-toolkit-capi-{}.nupkg"),
}


def library_version(dist: Path, folder: str, patterns: tuple[str, ...]) -> str:
    names = [p.name for p in (dist / folder).iterdir()] if (dist / folder).is_dir() else []
    found = {}
    for pattern in patterns:
        shape = re.compile(re.escape(pattern).replace(re.escape("{}"), f"({VERSION.pattern})"))
        found[pattern] = sorted(m.group(1) for m in map(shape.fullmatch, names) if m)
        if len(found[pattern]) != 1:
            raise Stop(f"{dist.name}/{folder} has {found[pattern] or 'no'} {pattern.format('<version>')}, not one")
    versions = {v for vs in found.values() for v in vs}
    if len(versions) != 1:
        raise Stop(f"the artifacts of {dist.name}/{folder} have different versions: {sorted(versions)}")
    return versions.pop()


def set_release(root: Path, version: str) -> tuple[dict, dict]:
    """(release.json before, and now)"""
    if not VERSION.fullmatch(version):
        raise Stop(f"{version!r} is not a version x.y.z")
    dist, path = root / "dist" / version, root / "website/release.json"
    if not dist.is_dir():
        raise Stop(f"there is no dist/{version}: build the artifacts first")
    before = read_json(path)
    if version_key(version) < version_key(before["release"]):
        raise Stop(f"website/release.json is at {before['release']} already")
    now = {"release": version, "lib": {name: library_version(dist, folder, patterns) for name, (folder, *patterns) in ARTIFACTS.items()}}
    back = [name for name in now["lib"] if version_key(now["lib"][name]) < version_key(before["lib"][name])]
    if back and version != before["release"]:
        raise Stop(f"the libraries of dist/{version} are older than those of {before['release']}: {back}")
    path.write_text(json.dumps(now, indent=2) + "\n", encoding="utf-8")
    return before, now


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Move website/release.json to a version.")
    ap.add_argument("version")
    args = ap.parse_args(argv)
    try:
        before, now = set_release(WEBSITE.parent, args.version)
    except Stop as stop:
        print(f"STOP {stop}", file=sys.stderr)
        return 1
    print(f"release: {before['release']} -> {now['release']}")
    for name, version in now["lib"].items():
        print(f"lib.{name}: {before['lib'][name]} -> {version}")
    print(f"next: a heading {now['release']} under \"Version\" in src/content/docs/index.md, ja/ and ko/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
