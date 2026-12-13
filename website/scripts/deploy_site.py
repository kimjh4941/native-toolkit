#!/usr/bin/env python3
"""Gather the versions that website/versions.json lists into one site (stage 2 design v2, 5.2). Builds nothing.

  gather --out <folder>    Checks every row against its release, downloads the archives of the versions on the
                           site, checks them down to each file, writes the site into <folder> and says what changes
                           compared with the live one. Any problem stops before <folder> exists, so the live site
                           stays as it is. An empty versions.json is a success with nothing to publish.
  confirm --inputs <hash>  Run after the approval, in a checkout of the newest main: the files that decide the site
                           must still be those `gather` read. This stops a late approval, or an old run started
                           again, from putting an older site back.

An older version's pages get a notice and the address of the same page in the latest version; that is the only
change made to a built version, on the copy, within the contract of site_common.py. The site also gets the list of
versions, /latest/, 404.html and site-info.json.

--trial makes `gather` fail on purpose, to show that a failure leaves the live site alone (design, chapter 7):
missing-asset adds a row whose release does not exist, size-limit lowers the limit to 1 MB. The files are not
touched. A trial that does not fail is a failure of its own.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import http.client
import json
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_archive  # noqa: E402
import site_gh  # noqa: E402
import site_manifest  # noqa: E402
from site_common import (BUILD_INFO, CANONICAL, NOTICE, NOTICE_OPEN, OG_URL, ORIGIN, PREFIX, REPOSITORY, WEBSITE, WITHDRAWN,  # noqa: E402
                         Stop, asset_name, check_contract_page, https, page_url, parse_docs_tag, read_json, redirect_page,
                         sha256_file)

# Everything that decides what the site looks like. The workflow's `paths` lists the same files (a test compares).
INPUTS = (
    ".github/workflows/site-deploy.yml",
    "website/versions.json",
    "website/scripts/deploy_site.py",
    "website/scripts/site_archive.py",
    "website/scripts/site_common.py",
    "website/scripts/site_gh.py",
    "website/scripts/site_manifest.py",
)
SITE_INFO = "site-info.json"
GITHUB = f"https://github.com/{REPOSITORY}"
TRIALS = {
    "missing-asset": "there is no release docs/999.0.0-1",
    "size-limit": "over the limit of 1 MB",
}
NOTICE_TEXT = {
    "en": ("This is the documentation of {old}. The latest version is {new}.", "This page in {new}", "All versions"),
    "ja": ("これは {old} の文書です。最新の版は {new} です。", "{new} のこのページ", "版の一覧"),
    "ko": ("이 문서는 {old} 버전의 문서입니다. 최신 버전은 {new}입니다.", "{new}의 이 페이지", "버전 목록"),
}


def inputs_hash(root: Path) -> str:
    digest = hashlib.sha256()
    for name in INPUTS:
        path = root / name
        if not path.is_file():
            raise Stop(f"{name} is not in {root}")
        digest.update(f"{name}\0{sha256_file(path)}\n".encode())
    return digest.hexdigest()


# --- the rows and their releases ------------------------------------------------------------------------------

def check_release(row: dict, on_site: bool) -> None:
    release = site_gh.release(row["tag"])
    if release is None:
        raise Stop(f"there is no release {row['tag']}")
    if release["isDraft"]:
        raise Stop(f"the release {row['tag']} is not published")
    if on_site and release["name"].startswith(WITHDRAWN):
        raise Stop(f"the release {row['tag']} is withdrawn: put another revision into versions.json, or take {row['version']} off the site")
    site_gh.check_digest(release, row["asset"], row["sha256"])


def fetch(row: dict, work: Path, site: Path) -> Path:
    archive = site_gh.download(row["tag"], row["asset"], work)
    digest = sha256_file(archive)
    if digest != row["sha256"]:
        raise Stop(f"the SHA-256 of {row['asset']} is {digest}, versions.json says {row['sha256']}")
    version, revision = parse_docs_tag(row["tag"])
    tree = site_archive.unpack(archive, version, site)
    site_archive.check_info(read_json(tree / BUILD_INFO), version, revision, site_gh.tag_commit(row["tag"]))
    archive.unlink()
    return tree


# --- older versions -------------------------------------------------------------------------------------------

def mark_old_page(text: str, page: str, lang: str, old: str, new: str, in_latest: bool) -> str:
    """Contract 1: fill the notice and, when the latest version has the page, point canonical and og:url at it."""
    check_contract_page(text, page)
    sentence, this_page, all_versions = NOTICE_TEXT[lang]
    target = f"{PREFIX}/{new}/{page_url(page)}" if in_latest else f"{PREFIX}/"
    label = this_page if in_latest else all_versions
    notice = (f"{NOTICE_OPEN}{html.escape(sentence.format(old=old, new=new))} "
              f'<a href="{html.escape(target)}">{html.escape(label.format(new=new))}</a></div>')
    marked = text.replace(NOTICE, notice)
    spots = []
    if in_latest:
        for pattern in (CANONICAL, OG_URL):
            found = pattern.search(marked)
            spots.append((found.group(1), pattern))
            marked = marked[: found.start(1)] + html.escape(f"{ORIGIN}{target}") + marked[found.end(1):]
    back = marked.replace(notice, NOTICE)
    for before, pattern in spots:
        found = pattern.search(back)
        back = back[: found.start(1)] + before + back[found.end(1):]
    if back != text:
        raise Stop(f"{page}: marking it as an older version changed more than the contract allows")
    return marked


def mark_old_version(tree: Path, old: str, new: str, latest_pages: dict[str, str]) -> None:
    for page, lang in site_archive.pages_of(tree).items():
        path = tree / page
        text = path.read_bytes().decode("utf-8")
        path.write_bytes(mark_old_page(text, page, lang, old, new, page in latest_pages).encode("utf-8"))


# --- the pages outside every version --------------------------------------------------------------------------

def write_latest(site: Path, latest: str, pages: dict[str, str]) -> None:
    for page in pages:
        path = site / "latest" / page
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(redirect_page(f"{PREFIX}/{latest}/{page_url(page)}"), encoding="utf-8")


STYLE = ("<style>body{font-family:system-ui,sans-serif;line-height:1.6;max-width:46rem;margin:2rem auto;padding:0 1rem}"
         "li{margin:.4rem 0}:target{background:#fff3bf;color:#000}@media(prefers-color-scheme:dark)"
         "{body{background:#17181c;color:#e6e6e6}a{color:#9ab8ff}}</style>")


def versions_page(on_site: list[dict], off_site: list[dict], before_website: list[str]) -> str:
    rows = []
    for k, row in enumerate(on_site):
        version, address = row["version"], f"{PREFIX}/{row['version']}/"
        rows.append(f'<li id="v{version}"><strong>{version}</strong>{" (latest)" if k == 0 else ""}: <a href="{address}">English</a> · '
                    f'<a href="{address}ja/" lang="ja">日本語</a> · <a href="{address}ko/" lang="ko">한국어</a></li>')
    for row in off_site:
        reason = f" {html.escape(row['reason'])}" if row.get("on_site") is False else ""
        rows.append(f'<li id="v{row["version"]}"><strong>{row["version"]}</strong>: not on this site.{reason} '
                    f'<a href="{GITHUB}/releases/tag/{row["tag"]}">The built pages, to read offline</a> · '
                    f'<a href="{GITHUB}/tree/{row["tag"]}/website/src/content/docs">the source</a></li>')
    for version in sorted(before_website, key=site_manifest.version_key, reverse=True):
        rows.append(f'<li id="v{version}"><strong>{version}</strong>: before this site. '
                    f'<a href="{GITHUB}/tree/{version}/manual/{version}">The manual in the repository</a></li>')
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f"<title>native-toolkit documentation: all versions</title>"
            f'<link rel="canonical" href="{ORIGIN}{PREFIX}/">{STYLE}<h1>native-toolkit documentation</h1>'
            f'<p><a href="{PREFIX}/latest/">The latest version ({on_site[0]["version"]})</a></p><h2>All versions</h2>'
            f"<ul>{''.join(rows)}</ul></html>\n")


def not_found_page(on_site: list[dict]) -> str:
    """GitHub Pages serves this for every missing address. A page can only redirect by script."""
    script = (f"var b={json.dumps(PREFIX + '/')},n={json.dumps(on_site[0]['version'])},s={json.dumps([r['version'] for r in on_site])},"
              "p=location.pathname,r=p.indexOf(b)===0?p.slice(b.length).split('/'):[''],v=r.shift();"
              "if(v==='latest')location.replace(b+n+'/'+r.join('/')+location.search+location.hash);"
              "else if(/^\\d+\\.\\d+\\.\\d+$/.test(v)&&s.indexOf(v)<0)location.replace(b+'#v'+v);")
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>Page not found</title><meta name="robots" content="noindex"><script>{script}</script>{STYLE}'
            f'<h1>Page not found</h1><p><a href="{PREFIX}/latest/">The latest version</a> · '
            f'<a href="{PREFIX}/">All versions</a></p></html>\n')


# --- what changes ---------------------------------------------------------------------------------------------

def live_info(url: str) -> dict | None | str:
    """The live site's site-info.json; None when there is no site yet; the reason when it cannot be read. A live
    site that cannot be read must not keep its repair from being published."""
    try:
        with urllib.request.urlopen(url, timeout=30, context=https()) as answer:
            return json.loads(answer.read())
    except urllib.error.HTTPError as error:
        return None if error.code == 404 else str(error)
    except (OSError, ValueError, http.client.HTTPException) as error:
        return f"{type(error).__name__}: {error}"


def changes(live: dict | None | str, now: dict) -> list[str]:
    if isinstance(live, str):
        return [f"The live site could not be read ({live}): look at it before approving"]
    if live is not None and not (isinstance(live, dict) and {"versions", "latest", "inputs"} <= set(live) and isinstance(live["versions"], list)
                                 and all(isinstance(r, dict) and {"version", "tag"} <= set(r) for r in live["versions"])):
        return [f"The live {SITE_INFO} is not one this tool writes: look at the live site before approving"]
    if live is None:
        return ["There is no site yet: this publishes the first one."] + [f"Adds {r['tag']}" for r in now["versions"]]
    before = {r["version"]: r for r in live["versions"]}
    after = {r["version"]: r for r in now["versions"]}
    out = [f"Adds {after[v]['tag']}" for v in after if v not in before]
    out += [f"Revises {v}: {before[v]['tag']} -> {after[v]['tag']}" for v in after if v in before and before[v] != after[v]]
    out += [f"Takes {v} off the site" for v in before if v not in after]
    if live["latest"] != now["latest"]:
        out.append(f"The latest version changes: {live['latest']} -> {now['latest']}")
    if live["inputs"] != now["inputs"]:
        out.append("versions.json or the tools that gather the site are not those of the live site")
    return out or ["Nothing changes: the same versions from the same tools"]


# --- commands -------------------------------------------------------------------------------------------------

def gather(root: Path, out: Path, live_url: str, trial: str = "") -> dict | None:
    """Write the site to out and return its site-info; None when versions.json is empty."""
    if out.exists():
        raise Stop(f"{out} is already there")
    manifest = site_manifest.load(root / "website/versions.json")
    limit_mb = manifest["size_limit_mb"]
    if trial == "missing-asset":
        manifest["versions"].append({"version": "999.0.0", "tag": "docs/999.0.0-1", "asset": asset_name("999.0.0", 1), "sha256": "0" * 64})
    elif trial == "size-limit":
        limit_mb = 1
    on_site, off_site = site_manifest.select(manifest)
    if not on_site:
        if off_site:
            raise Stop("versions.json takes every version off the site; to take the site down, disable GitHub Pages")
        return None
    for row in on_site + off_site:
        check_release(row, row in on_site)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as directory:
        work, site = Path(directory), Path(directory) / "site"
        trees = {row["version"]: fetch(row, work, site) for row in on_site}
        latest = on_site[0]["version"]
        pages = site_archive.pages_of(trees[latest])
        for row in on_site[1:]:
            mark_old_version(trees[row["version"]], row["version"], latest, pages)
        write_latest(site, latest, pages)
        (site / "index.html").write_text(versions_page(on_site, off_site, manifest["before_website"]), encoding="utf-8")
        (site / "404.html").write_text(not_found_page(on_site), encoding="utf-8")
        files = [p for p in site.rglob("*") if p.is_file()]
        size = sum(p.stat().st_size for p in files)
        limit = limit_mb * 1024 * 1024
        if size > limit:
            raise Stop(f"the site is {size / 1048576:.1f} MB, over the limit of {limit_mb} MB: make a version smaller or lower keep_on_site")
        if size > limit * 0.8:
            print(f"::warning::the site is {size / 1048576:.1f} MB, over 80% of the limit of {limit_mb} MB")
        info = {
            "latest": latest,
            "versions": [{"version": r["version"], "tag": r["tag"], "sha256": r["sha256"]} for r in on_site],
            "inputs": inputs_hash(root),
            "commit": os.environ.get("GITHUB_SHA"),
            "run": os.environ.get("GITHUB_RUN_ID"),
            "attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
            "bytes": size,  # of everything but this file
            "files": len(files),
        }
        (site / SITE_INFO).write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8")
        report(info, changes(live_info(live_url), info), limit_mb)
        site.rename(out)
    return info


def report(info: dict, changed: list[str], limit_mb: int) -> None:
    lines = ["### What approving this changes", ""] + [f"- {line}" for line in changed]
    lines += ["", f"On the site: {', '.join(r['tag'] for r in info['versions'])}. Latest: {info['latest']}. "
              f"{info['bytes'] / 1048576:.1f} MB of {limit_mb} MB, {info['files']} files."]
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


def output(**values: str) -> None:
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.writelines(f"{key}={value}\n" for key, value in values.items())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Gather the published versions into one site.")
    commands = ap.add_subparsers(dest="command", required=True)
    g = commands.add_parser("gather")
    g.add_argument("--out", type=Path, required=True)
    g.add_argument("--root", type=Path, default=WEBSITE.parent, help=argparse.SUPPRESS)
    g.add_argument("--live", default=f"{ORIGIN}{PREFIX}/{SITE_INFO}", help="the live site-info.json to compare with")
    g.add_argument("--trial", choices=("", *TRIALS), default="")
    c = commands.add_parser("confirm")
    c.add_argument("--inputs", required=True)
    c.add_argument("--root", type=Path, default=WEBSITE.parent, help="a checkout of the newest main")
    args = ap.parse_args(argv)
    try:
        if args.command == "confirm":
            now = inputs_hash(args.root)
            if now != args.inputs:
                raise Stop("main has moved on since this site was gathered: let the newer run publish, or start a new one")
            print("main still has what this site was gathered from")
            return 0
        try:
            info = gather(args.root, args.out, args.live, args.trial)
        except Stop as stop:
            if args.trial and TRIALS[args.trial] in str(stop):
                print(f"TRIAL {args.trial}: failed for the reason it should")
            raise
        if args.trial:
            shutil.rmtree(args.out, ignore_errors=True)
            raise Stop(f"the trial {args.trial} did not fail")
    except Stop as stop:
        print(f"::error::{stop}")
        return 1
    if info is None:
        print("versions.json lists no version: nothing to publish")
    output(publish="true" if info else "false", inputs=info["inputs"] if info else "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
