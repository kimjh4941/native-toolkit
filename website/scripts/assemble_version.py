#!/usr/bin/env python3
"""Put one version of the documentation together: the built pages, the API reference trees and the records, packed
into one archive (stage 2 design v2, 5.1).

The API reference comes from build_api.py (--api <its output folder>), made for this version from this commit; what
DocC made before its pages is packed into a second archive, docc-<version>-<revision>.tar.gz. `--api-from <archive>`
takes the trees of an earlier revision instead, byte for byte, because a documentation revision never changes the API
reference; the record of how they were made comes along, and there is no second archive.

Stops when the API reference was made for another version, from another commit or as a trial, when a tree, its entry
page or its deep page is missing, when a file is a symbolic link (GitHub Pages refuses them), when a page breaks the
contract of site_common.py, or when check_site.py --assembled finds a problem.

Usage (from website/):
  python3 -I scripts/assemble_version.py --tag docs/<version>-<revision> --commit <sha>
      (--api <folder> | --api-from <archive>) --out <folder> [--site dist]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_archive  # noqa: E402
from site_common import (API_INFO, BUILD_FILES, BUILD_INFO, BUILD_PAGES, CONTRACT, HTML_LANG, LANGUAGES, PREFIX,  # noqa: E402
                         WEBSITE, Stop, api_roots, asset_name, check_contract_page, docc_name, parse_docs_tag,
                         published_roots, read_json, redirect_page, sha256_file)

OUTSIDE_CONTRACT = ("api/", "pagefind/", "_astro/")


def place_api(source: Path, tree: Path, roots: list[dict], version: str, made_before: bool) -> None:
    """Copy each API tree into tree/api/, and nothing else that lies in source. The index.html at the root of a
    DocC tree asks for its scripts at the root of the host whatever --hosting-base-path says, and shows nothing;
    it is replaced by a redirect to the entry. The trees of an earlier revision have that already."""
    for root in roots:
        folder = source / root["path"]
        for name in (root["entry"] + "index.html", root["deep"], root.get("data")):
            if name and not (folder / name).is_file():
                raise Stop(f"the API reference {root['path']} has no {name}")
        placed = tree / "api" / root["path"]
        shutil.copytree(folder, placed, symlinks=True)
        if root["kind"] == "docc" and not made_before:
            (placed / "index.html").write_text(redirect_page(f"{PREFIX}/{version}/api/{root['path']}/{root['entry']}"), encoding="utf-8")


def list_pages(tree: Path) -> list[dict]:
    """The content pages with their languages, each checked against the contract."""
    pages = []
    for path in sorted(tree.rglob("*.html")):
        name = path.relative_to(tree).as_posix()
        if name.startswith(OUTSIDE_CONTRACT) or name == "404.html":
            continue
        html = path.read_text(encoding="utf-8")
        check_contract_page(html, name)
        lang = HTML_LANG.search(html)
        if not lang or lang.group(1) not in LANGUAGES:
            raise Stop(f"{name}: its language is {lang.group(1) if lang else 'not given'}, not one of {LANGUAGES}")
        pages.append({"path": name, "lang": lang.group(1)})
    if not any(p["path"] == "index.html" for p in pages):
        raise Stop("the built site has no index.html")
    return pages


def made_for(api: Path, version: str, commit: str, roots: list[dict]) -> dict:
    """The record of build_api.py, if what it made is what this version needs."""
    info = read_json(api / API_INFO)
    if info["version"] != version or info["commit"] != commit:
        raise Stop(f"the API reference was made for {info['version']} from {info['commit']}, not for {version} from {commit}")
    if info["trial"]:
        raise Stop(f"the API reference is a trial: {'; '.join(info['trial'])}")
    if set(info["public_names"]) != {root["path"] for root in roots}:
        raise Stop(f"the API reference has the trees {sorted(info['public_names'])}")
    return info


def node_version() -> str | None:
    try:
        return subprocess.run(["node", "--version"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def assemble(site: Path, tag: str, commit: str, out: Path, roots: list[dict], api: Path | None = None,
             api_from: Path | None = None, check=None) -> Path:
    version, revision = parse_docs_tag(tag)
    if not (site / "index.html").is_file():
        raise Stop(f"no built site in {site}")
    for folder in (site, api):
        links = [p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_symlink()] if folder else []
        if links:
            raise Stop(f"symbolic links, which GitHub Pages refuses: {links[:3]}")
    out.mkdir(parents=True, exist_ok=True)
    archive = out / asset_name(version, revision)
    with tempfile.TemporaryDirectory() as directory:
        tree = Path(directory) / version
        shutil.copytree(site, tree, symlinks=True)
        if (tree / "api").exists():
            raise Stop("the built site already has an api/ folder")
        if api_from:
            earlier = site_archive.unpack(api_from, version, Path(directory) / "earlier")
            trees, source = earlier / "api", f"the archive {api_from.name}"
            api_build = read_json(earlier / BUILD_INFO).get("api_build")
        else:
            api_build = {"tag": tag, **made_for(api, version, commit, roots)}
            trees, source = api / "api", f"made for {tag}"
            packed = Path(directory) / docc_name(version, revision)
            site_archive.pack(api / "docc", "docc", packed)
            api_build["docc"] = {"name": packed.name, "sha256": sha256_file(packed)}
        place_api(trees, tree, roots, version, made_before=bool(api_from))
        if api_from:
            same_files(trees, tree / "api")
        pages = list_pages(tree)
        if check:
            check(tree)
        (tree / BUILD_PAGES).write_text(json.dumps({"pages": pages}, indent=1) + "\n", encoding="utf-8")
        site_archive.pages_of(tree)  # what deploy_site.py will ask, while it can still be mended
        files = {p.relative_to(tree).as_posix(): sha256_file(p) for p in sorted(tree.rglob("*")) if p.is_file()}
        (tree / BUILD_FILES).write_text(json.dumps(files, indent=0, sort_keys=True) + "\n", encoding="utf-8")
        info = {
            "version": version, "revision": revision, "contract": CONTRACT, "tag": tag, "commit": commit,
            "api": published_roots(roots), "api_source": source, "api_build": api_build, "node": node_version(), "runner": " ".join(filter(None, (os.environ.get("ImageOS"), os.environ.get("ImageVersion")))) or None,
            "files": len(files), "files_sha256": sha256_file(tree / BUILD_FILES),
        }
        (tree / BUILD_INFO).write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8")
        site_archive.check_files(tree, tag)
        site_archive.pack(tree, site_archive.root_of(version), archive)
        if not api_from:
            shutil.move(packed, out / packed.name)
    return archive


def same_files(a: Path, b: Path) -> None:
    def hashes(tree: Path) -> dict[str, str]:
        return {p.relative_to(tree).as_posix(): sha256_file(p) for p in tree.rglob("*") if p.is_file()}
    if hashes(a) != hashes(b):
        raise Stop("the API reference is not the one of the earlier revision: api-roots.json lists other trees")


def check_assembled(version: str):
    def check(tree: Path) -> None:
        result = subprocess.run([sys.executable, "-I", str(WEBSITE / "scripts/check_site.py"), "--assembled", "--dist", str(tree)],
                                env={**os.environ, "SITE_VERSION": version}, capture_output=True, text=True)
        print(result.stdout, end="")
        if result.returncode:
            raise Stop(f"check_site.py --assembled found problems {result.stderr.strip()}")
    return check


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Assemble one version of the documentation.")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--site", type=Path, default=WEBSITE / "dist")
    ap.add_argument("--out", type=Path, required=True)
    which = ap.add_mutually_exclusive_group(required=True)
    which.add_argument("--api", type=Path)
    which.add_argument("--api-from", type=Path)
    args = ap.parse_args(argv)
    try:
        version, _ = parse_docs_tag(args.tag)
        archive = assemble(args.site, args.tag, args.commit, args.out, api_roots(), args.api, args.api_from,
                           check_assembled(version))
    except Stop as stop:
        print(f"STOP {stop}", file=sys.stderr)
        return 1
    print(f"{archive} {archive.stat().st_size} bytes sha256 {sha256_file(archive)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
