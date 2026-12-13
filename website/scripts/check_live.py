#!/usr/bin/env python3
"""Read the published site over HTTP and check that it is the one just published and that it opens (stage 2
design v2, 5.3). What to look at comes from the site itself: site-info.json names the versions, and each version's
build-info.json and build-pages.json name its API reference trees and its pages, so that an old version is asked
only for what it was built with.

When this fails after a deployment the new site is already live: go to "戻す" in
agent-rules/workflows/publish-site/workflow.md.

Usage (from website/): python3 -I scripts/check_live.py [--base https://kimjh4941.github.io]
                           [--run <id> --attempt <n>] [--wait <seconds>]
--run and --attempt wait until the site says it was published by that run. --base reads a local copy instead.
"""
from __future__ import annotations

import argparse
import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_common import BUILD_INFO, BUILD_PAGES, HTML_LANG, NOTICE_OPEN, ORIGIN, PREFIX, https, page_url  # noqa: E402

IMAGE = re.compile(r'<img[^>]*\ssrc="(/native-toolkit/[^"]+)"')


class Live:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        self.context = https()
        self.problems: list[str] = []
        self.deadline = 0.0  # until then an answer that is not right yet is asked for again (Pages caches)
        self.asked = 0

    def get(self, path: str) -> tuple[int, str]:
        """(status, text) of an address; status 0 when there was no answer."""
        self.asked += 1
        request = urllib.request.Request(self.base + path, headers={"Cache-Control": "no-cache"})
        for pause in (2, 5, None):
            try:
                with urllib.request.urlopen(request, timeout=30, context=self.context) as answer:
                    return answer.status, answer.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError as error:
                return error.code, error.read().decode("utf-8", errors="replace")
            except (OSError, http.client.HTTPException):
                if pause is None:
                    return 0, ""
                time.sleep(pause)
        return 0, ""

    def opens(self, path: str, right=lambda text: "") -> str:
        """The text of an address. right(text) says what is wrong with it, or nothing."""
        while True:
            status, text = self.get(path)
            wrong = f"status {status}" if status != 200 else right(text)
            if wrong and time.monotonic() < self.deadline:
                time.sleep(10)
                continue
            if wrong:
                self.problems.append(f"{path}: {wrong}")
            return text if status == 200 else ""


def has(part: str):
    return lambda text: "" if part in text else f"does not have {part!r}"


def page_is_right(lang: str, version: str, latest: str):
    def right(text: str) -> str:
        found = HTML_LANG.search(text)
        if not found or found.group(1) != lang:
            return f"its language is {found.group(1) if found else 'not given'}, not {lang}"
        if version == latest:
            return "says that it is an older version, and it is the latest" if NOTICE_OPEN in text else ""
        if NOTICE_OPEN not in text:
            return f"no notice that {latest} is the latest version"
        notice = text.split(NOTICE_OPEN, 1)[1].split("</div>", 1)[0]
        return "" if f'href="{PREFIX}/{latest}/' in notice or f'href="{PREFIX}/"' in notice else "its notice leads nowhere"
    return right


def wait_for(live: Live, run: str, attempt: str, seconds: int) -> dict | None:
    """site-info.json once it names the run; the last one read when the time is over."""
    live.deadline = end = time.monotonic() + seconds
    while True:
        status, text = live.get(f"{PREFIX}/site-info.json?run={run}-{attempt}-{int(time.time())}")
        try:
            info = json.loads(text) if status == 200 else None
        except ValueError:
            info = None
        if info and (not run or (str(info.get("run")), str(info.get("attempt"))) == (run, attempt)):
            return info
        if time.monotonic() >= end:
            live.problems.append(f"site-info.json is not the one of run {run}, attempt {attempt}: "
                                 f"{json.dumps(info)[:200] if info else f'status {status}'}")
            return info
        time.sleep(10)


def check_version(live: Live, version: str, latest: str) -> None:
    base = f"{PREFIX}/{version}/"
    info, listed = live.opens(base + BUILD_INFO), live.opens(base + BUILD_PAGES)
    if not info or not listed:
        return
    pages = json.loads(listed)["pages"]
    for lang in sorted({p["lang"] for p in pages}):
        own = [p["path"] for p in pages if p["lang"] == lang]
        guides = [p for p in own if "/clipboard/" in f"/{p}"] or own
        for page in {min(own, key=len), guides[0]}:
            text = live.opens(base + page_url(page), page_is_right(lang, version, latest))
            image = IMAGE.search(text)
            if image:
                live.opens(image.group(1))
    live.opens(base + "pagefind/pagefind.js")
    for root in json.loads(info)["api"]:
        for name in (root["entry"], root["deep"], root.get("data")):
            if name is not None:
                live.opens(f"{base}api/{root['path']}/{name}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check the published documentation site.")
    ap.add_argument("--base", default=ORIGIN)
    ap.add_argument("--run", default="")
    ap.add_argument("--attempt", default="")
    ap.add_argument("--wait", type=int, default=0)
    args = ap.parse_args(argv)
    live = Live(args.base)
    info = wait_for(live, args.run, args.attempt, args.wait)
    if info and not live.problems:
        latest = info["latest"]
        live.opens(f"{PREFIX}/", has(f'id="v{latest}"'))
        live.opens(f"{PREFIX}/latest/", has(f"{PREFIX}/{latest}/"))
        for version in (row["version"] for row in info["versions"]):
            check_version(live, version, latest)
        status, text = live.get(f"{PREFIX}/no-such-page/")
        if status != 404 or "Page not found" not in text:
            live.problems.append(f"a missing page answers {status}, not the site's 404 page")
    print(f"{args.base}: {', '.join(r['tag'] for r in info['versions']) if info else 'no site'}; "
          f"addresses asked {live.asked}, problems {len(set(live.problems))}")
    for problem in dict.fromkeys(live.problems):
        print(f"PROBLEM {problem}")
    return 1 if live.problems else 0


if __name__ == "__main__":
    sys.exit(main())
