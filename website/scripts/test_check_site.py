#!/usr/bin/env python3
"""Self-test of check_site.py: copy the built site, put one fault at a time into the copy, and expect
check_site.py to fail saying what the fault is (a failure for another reason is a miss). Run after a build,
from website/: python3 -I scripts/test_check_site.py
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WEBSITE = Path(__file__).resolve().parents[1]
CHECK = WEBSITE / "scripts/check_site.py"
PAGE = "guide/ios/clipboard/index.html"
SPEC = "ja/spec/clipboard/index.html"
VERSION = json.loads((WEBSITE / "release.json").read_text(encoding="utf-8"))["release"]


def run(dist: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(CHECK), "--dist", str(dist)], capture_output=True, text=True)


def edit(path: str, fn):
    def apply(dist: Path) -> None:
        p = dist / path
        old = p.read_text(encoding="utf-8")
        new = fn(old)
        assert new != old, path
        p.write_text(new, encoding="utf-8")
    return apply


def sub(pattern: str, repl: str, path: str = PAGE):
    return edit(path, lambda t: re.sub(pattern, repl, t, count=1))


def outside(href_pattern: str, link: str):
    """Put a file next to the build folder, where a link must not reach, and link it from PAGE."""
    def apply(dist: Path) -> None:
        (dist.parent / "outside.txt").write_text("x", encoding="utf-8")
        sub(href_pattern, link)(dist)
    return apply


def no_notice_style(dist: Path) -> None:
    for style in (dist / "_astro").glob("*.css"):
        style.write_text(style.read_text(encoding="utf-8").replace("ntk-version-notice", "ntk-x"), encoding="utf-8")


# name -> (the fault, what check_site.py must say about it)
FAULTS = {
    "a page missing": (lambda d: (d / "ko/guide/ios/dialog/index.html").unlink(), "expected, not built"),
    "a page not expected": (lambda d: shutil.copytree(d / "guide/ios/dialog", d / "spec/sensors"), "built, not expected"),
    "a link to no page": (sub(r'href="/native-toolkit/([0-9.]+)/guide/android/clipboard/', r'href="/native-toolkit/\1/guide/android/clipbord/', "index.html"), "reaches no file"),
    "an anchor not on the target page": (sub(r'href="#([a-z0-9-]+)"', r'href="#\1-x"'), "no id"),
    "a link out of the version": (sub(r'href="/native-toolkit/[0-9.]+/guide/', 'href="/native-toolkit/9.9.9/guide/'), "leaves /native-toolkit/"),
    "a relative link out of the build": (outside(r'href="#[a-z0-9-]+"', 'href="../../../../outside.txt"'), "leaves /native-toolkit/"),
    "an absolute link climbing out of the version": (outside(r'href="#[a-z0-9-]+"', f'href="/native-toolkit/{VERSION}/../../outside.txt"'), "leaves /native-toolkit/"),
    "an image missing": (lambda d: (d / "images/ios/clipboard").rename(d / "images/ios/clipboard-x"), "reaches no file"),
    "an id twice": (sub(r'<h2 id="setup">', '<h2 id="iosclipboardmanager">'), "ids more than once"),
    "a heading id not the source's": (sub(r'<h3 id="threading">', '<h3 id="threads">'), "heading ids"),
    "a second h1": (sub(r"</main>", "<h1>x</h1></main>"), "2 h1"),
    "a version mark left": (sub(r"(<div class=\"sl-markdown-content\">)", r"\1<p>{{release}}</p>"), "version marks left"),
    "an image path in another case": (sub(r'src="/native-toolkit/([0-9.]+)/images/ios/clipboard/', r'src="/native-toolkit/\1/images/iOS/Clipboard/'), "reaches no file"),
    "a page path in another case": (sub(r'href="/native-toolkit/([0-9.]+)/guide/android/clipboard/', r'href="/native-toolkit/\1/guide/Android/clipboard/', "index.html"), "reaches no file"),
    "a mark with a brace missing": (sub(r"(<div class=\"sl-markdown-content\">)", r"\1<p>{{lib.ios}</p>"), "version marks left"),
    "an anchor to the theme, not the content": (sub(r'href="#([a-z0-9-]+)"', 'href="#starlight__sidebar"'), "no id starlight__sidebar"),
    "the favicon missing": (lambda d: (d / "favicon.svg").unlink(), "favicon.svg reaches no file"),
    "an API root not in the list": (sub(r'href="/native-toolkit/([0-9.]+)/api/ios/c/"', r'href="/native-toolkit/\1/api/ios/objc/"'), "reaches no file"),
    "a link with the site's origin": (sub(r'href="/native-toolkit/([0-9.]+)/api/ios/c/"', r'href="https://kimjh4941.github.io/native-toolkit/\1/api/ios/c/"'), "carries the site's origin"),
    "a root address that is not the list of versions": (sub(r'href="/native-toolkit/"', 'href="/native-toolkit/versions/"'), "leaves /native-toolkit/"),
    "no place for the version notice": (sub(r' data-ntk-version-notice', ''), "0 empty version notices"),
    "a canonical link to another page": (sub(r'(<link rel="canonical" href=")[^"]*', r'\1https://example.com/x'), "not its own address"),
    "a Japanese specification to the English guide": (sub(r'(<td><a href="/native-toolkit/[0-9.]+/)ja/guide/', r'\1guide/', SPEC), "is the guide in en, not in ja"),
    "a Japanese specification to the Korean guide": (sub(r'(<td><a href="/native-toolkit/[0-9.]+/)ja/guide/', r'\1ko/guide/', SPEC), "is the guide in ko, not in ja"),
    "no link to the specification under the title": (sub(r'<p class="ntk-compare".*?</p>', ''), "no link to the specification"),
    "no search": (lambda d: (d / "pagefind/pagefind.js").unlink(), "there is no search"),
    "no style for the version notice": (no_notice_style, "ntk-version-notice"),
    "a second canonical link": (sub(r'<title>', '<link rel="canonical" href="https://example.com/"/><title>'), "2 canonical links"),
}


def main() -> int:
    dist = WEBSITE / "dist"
    if run(dist).returncode != 0:
        print("check_site.py fails on the build itself: fix that first")
        return 1
    missed = 0
    with tempfile.TemporaryDirectory() as tmp:
        clean = Path(tmp) / "clean"
        shutil.copytree(dist, clean)
        if run(clean).returncode != 0:
            print("check_site.py fails on an unchanged copy: the test would prove nothing")
            return 1
        shutil.rmtree(clean)
        for name, (fault, said) in FAULTS.items():
            copy = Path(tmp) / "dist"
            if copy.exists():
                shutil.rmtree(copy)
            shutil.copytree(dist, copy)
            fault(copy)
            r = run(copy)
            problems = [l for l in r.stdout.splitlines() if l.startswith("PROBLEM")]
            caught = r.returncode == 1 and any(said in l for l in problems) and "Traceback" not in r.stderr
            missed += not caught
            shown = next((l for l in problems if said in l), problems[0] if problems else r.stderr.strip()[-200:])
            print(f"{'CAUGHT' if caught else 'MISSED'} {name}: {shown[:120]}")
            (Path(tmp) / "outside.txt").unlink(missing_ok=True)
    print(f"missed {missed}")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
