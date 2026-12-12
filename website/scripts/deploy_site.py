#!/usr/bin/env python3
"""Stage 0 prototype: gather the built versions listed in versions.json into one Pages site.

Usage: deploy_site.py <versions.json> <work dir> <site out dir> [--local-assets DIR]

- downloads each listed asset from the GitHub Release (gh release download), or takes it from
  --local-assets for a local run
- stops with an error when an asset is missing or its SHA-256 differs; nothing is written to the
  site dir in that case, so the live site stays as it is (plan v3, 4.2 item 3)
- puts the newest `keep_on_site` versions on the site, writes /latest/ redirect pages, the version
  list, 404.html, and stops when the site grows past `size_limit_mb` (plan v3, 4.4)
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

PREFIX = "/native-toolkit"
REPO = "https://github.com/kimjh4941/native-toolkit"


def vkey(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fail(msg: str) -> None:
    print(f"::error::{msg}")
    sys.exit(1)


def redirect_page(target: str) -> str:
    t = html.escape(target, quote=True)
    return (
        "<!doctype html><meta charset=\"utf-8\"><title>Redirecting…</title>"
        f"<link rel=\"canonical\" href=\"{t}\"><meta name=\"robots\" content=\"noindex\">"
        f"<meta http-equiv=\"refresh\" content=\"0; url={t}\">"
        f"<script>location.replace({json.dumps(target)} + location.search + location.hash)</script>"
        f"<p><a href=\"{t}\">{t}</a></p>\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("work")
    ap.add_argument("out")
    ap.add_argument("--local-assets")
    a = ap.parse_args()
    m = json.loads(Path(a.manifest).read_text())
    work = Path(a.work)
    out = Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)

    versions = sorted(m["versions"], key=lambda v: vkey(v["version"]), reverse=True)
    on_site = versions[: m["keep_on_site"]]
    off_site = versions[m["keep_on_site"]:]
    latest = m["latest"]
    if latest not in [v["version"] for v in on_site]:
        fail(f"latest {latest} is not among the versions kept on the site")

    # 1. Fetch and check every asset first. Any problem stops the job before the site is written.
    for v in on_site:
        dest = work / v["asset"]
        if a.local_assets:
            src = Path(a.local_assets) / v["asset"]
            if not src.exists():
                fail(f"missing asset {v['asset']}")
            shutil.copy(src, dest)
        else:
            r = subprocess.run(
                ["gh", "release", "download", m["release_tag"], "--pattern", v["asset"], "--dir", str(work)],
                capture_output=True, text=True,
            )
            if r.returncode != 0 or not dest.exists():
                fail(f"missing asset {v['asset']} in release {m['release_tag']}: {r.stderr.strip()}")
        got = sha256(dest)
        if got != v["sha256"]:
            fail(f"SHA-256 of {v['asset']} is {got}, the manifest says {v['sha256']}")
        print(f"ok {v['asset']} {got}")

    # 2. Unpack.
    site = work / "site"
    site.mkdir()
    for v in on_site:
        with tarfile.open(work / v["asset"]) as t:
            t.extractall(site, filter="data")
        if not (site / v["version"] / "index.html").exists():
            fail(f"{v['asset']} does not hold {v['version']}/index.html")

    # 3. /latest/: a small redirect page for every HTML page of the latest version.
    #    The latest version is built with base /native-toolkit/<version>/, so copying it to /latest/
    #    would break its asset paths (plan v3, 3.3). Deep links into the API trees fall to 404.html.
    lroot = site / latest
    n_redirect = 0
    for p in lroot.rglob("index.html"):
        rel = p.relative_to(lroot).parent.as_posix()
        if rel.startswith("api/") or rel.startswith("pagefind"):
            continue
        target = f"{PREFIX}/{latest}/" + ("" if rel == "." else rel + "/")
        dest = site / "latest" / p.relative_to(lroot)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(redirect_page(target))
        n_redirect += 1

    # 4. Version list, 404 and pages for versions that left the site.
    rows = []
    for v in versions:
        ver = v["version"]
        if v in on_site:
            rows.append(f"<li><a href=\"{PREFIX}/{ver}/\">{ver}</a>{' (latest)' if ver == latest else ''}</li>")
        else:
            asset = f"{REPO}/releases/download/{m['release_tag']}/{v['asset']}"
            rows.append(f"<li>{ver}: not on this site. <a href=\"{asset}\">Built site (archive)</a> · "
                        f"<a href=\"{REPO}/tree/{ver}/manual/{ver}\">Markdown in the tag</a></li>")
            stub = site / ver / "index.html"
            stub.parent.mkdir(parents=True, exist_ok=True)
            stub.write_text(redirect_page(f"{PREFIX}/"))
    for ver in m.get("before_website", []):
        rows.append(f"<li>{ver}: before the website. <a href=\"{REPO}/tree/{ver}/manual/{ver}\">Markdown in the tag</a></li>")
    (site / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><title>native-toolkit documentation</title>"
        "<meta name=\"viewport\" content=\"width=device-width\"><body style=\"font-family:system-ui;max-width:48rem;margin:2rem auto\">"
        "<p><strong>Prototype (stage 0).</strong> This site is a test of the documentation pipeline and will be taken down.</p>"
        f"<h1>native-toolkit documentation</h1><p><a href=\"{PREFIX}/latest/\">Latest ({latest})</a></p>"
        "<h2>Versions</h2><ul>" + "".join(rows) + "</ul></body></html>\n"
    )
    known = json.dumps([v["version"] for v in on_site])
    (site / "404.html").write_text(
        "<!doctype html><meta charset=\"utf-8\"><title>Not found</title><script>"
        f"var P={json.dumps(PREFIX)},L={json.dumps(latest)},K={known},p=location.pathname;"
        "if(p.indexOf(P+'/latest/')===0){location.replace(P+'/'+L+'/'+p.slice((P+'/latest/').length)+location.search+location.hash);}"
        "else{var v=p.slice(P.length+1).split('/')[0];if(v&&K.indexOf(v)<0&&/^\\d+\\.\\d+\\.\\d+$/.test(v)){location.replace(P+'/');}}"
        f"</script><p>Page not found. <a href=\"{PREFIX}/\">Version list</a></p>\n"
    )

    # 5. Size guard: stop instead of silently dropping versions.
    total = sum(f.stat().st_size for f in site.rglob("*") if f.is_file())
    files = sum(1 for f in site.rglob("*") if f.is_file())
    limit = m["size_limit_mb"] * 1024 * 1024
    print(json.dumps({"on_site": [v["version"] for v in on_site], "off_site": [v["version"] for v in off_site],
                      "latest_redirect_pages": n_redirect, "site_bytes": total, "site_mb": round(total / 1048576, 1),
                      "files": files, "limit_mb": m["size_limit_mb"]}, indent=1))
    if total > limit:
        fail(f"site is {total / 1048576:.1f} MB, over the {m['size_limit_mb']} MB guard")
    shutil.move(str(site), str(out))


if __name__ == "__main__":
    main()
