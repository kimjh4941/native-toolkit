"""What the publishing tools share (stage 2 design v2 of artifact/topics/manual-website): the site's addresses,
the records inside a built version, and the contract between a built version and deploy_site.py.

A version is built once and kept; deploy_site.py puts it on the site for years after. What the two sides rely on
is therefore a contract with a number, written into build-info.json. Contract 1:

- build-pages.json lists the pages it covers (path, language): every content page. The API reference, 404.html
  and the search index are outside it.
- Each of these pages has exactly one NOTICE (empty), one canonical link and one og:url. Those three places are
  all that deploy_site.py may change, and only on the copy of a version that is not the latest.
- The notice's class is styled by the built version itself.
- The records: build-info.json has at least INFO_KEYS (more may be added), and files_sha256 is the hash of
  build-files.json, which maps every other file to its SHA-256.

A change to any of this is contract 2, next to contract 1 and not in its place: built versions keep theirs.
scripts/tests/fixtures/ holds a small version and its archive, made once; never regenerate them.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import ssl
from collections import Counter
from pathlib import Path

WEBSITE = Path(__file__).resolve().parents[1]
ORIGIN = "https://kimjh4941.github.io"
PREFIX = "/native-toolkit"
REPOSITORY = "kimjh4941/native-toolkit"
LANGUAGES = ("en", "ja", "ko")

VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
DOCS_TAG = re.compile(rf"docs/({VERSION.pattern})-([1-9][0-9]*)")

WITHDRAWN = "[withdrawn]"  # how the title of a release that must not be used begins

CONTRACT = 1
NOTICE = '<div class="ntk-version-notice" data-ntk-version-notice data-pagefind-ignore hidden></div>'
NOTICE_OPEN = '<div class="ntk-version-notice" data-ntk-version-notice data-pagefind-ignore>'
CANONICAL = re.compile(r'<link rel="canonical" href="([^"]*)"\s*/?>')
OG_URL = re.compile(r'<meta property="og:url" content="([^"]*)"\s*/?>')
HTML_LANG = re.compile(r'<html[^>]*\slang="([^"]+)"')

# The records a built version carries. build-files.json does not list itself nor build-info.json, which holds
# its hash.
BUILD_INFO = "build-info.json"
BUILD_FILES = "build-files.json"
BUILD_PAGES = "build-pages.json"
API_INFO = "api-info.json"  # the record build_api.py leaves for assemble_version.py
INFO_KEYS = {"version", "revision", "contract", "tag", "commit", "api", "api_source", "node", "runner", "files", "files_sha256"}


class Stop(Exception):
    """A check that failed; its text is the reason shown to the person."""


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in version.split("."))


def parse_docs_tag(tag: str) -> tuple[str, int]:
    m = DOCS_TAG.fullmatch(tag)
    if not m:
        raise Stop(f"{tag!r} is not a documentation tag (docs/<version>-<revision>, such as docs/1.16.0-1)")
    return m.group(1), int(m.group(2))


def asset_name(version: str, revision: int) -> str:
    return f"site-{version}-{revision}.tar.gz"


def docc_name(version: str, revision: int) -> str:
    """The second file of a release whose API reference was made for it: DocC's own output, from which the pages
    can be made for another address without the Xcode of that day."""
    return f"docc-{version}-{revision}.tar.gz"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def no_key_twice(pairs: list[tuple]) -> dict:
    """JSON lets a later key win without a word, which a merge by hand can bring about."""
    twice = sorted(key for key, n in Counter(key for key, _ in pairs).items() if n > 1)
    if twice:
        raise ValueError(f"{twice} more than once in one object")
    return dict(pairs)


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_key_twice)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise Stop(f"cannot read {path.name}: {error}") from error


def https() -> ssl.SSLContext:
    """Certificates are always verified. Python from python.org comes to macOS without any authority to verify
    them with; the system's own list is used then."""
    context = ssl.create_default_context()
    system = Path("/etc/ssl/cert.pem")
    if not context.cert_store_stats()["x509_ca"] and system.is_file():
        context.load_verify_locations(system)
    return context


def api_roots(website: Path = WEBSITE) -> list[dict]:
    return read_json(website / "api-roots.json")["roots"]


def published_roots(roots: list[dict]) -> list[dict]:
    """The rows as a built version records them: without how the trees are made."""
    return [{key: value for key, value in root.items() if key != "make"} for root in roots]


def page_url(path: str) -> str:
    """The address of a page inside its version, from its file: guide/ios/index.html -> guide/ios/."""
    return path[: -len("index.html")] if path == "index.html" or path.endswith("/index.html") else path


def only_one(pattern: re.Pattern, text: str, what: str, page: str) -> re.Match:
    found = list(pattern.finditer(text))
    if len(found) != 1:
        raise Stop(f"{page}: {len(found)} {what}, contract {CONTRACT} needs exactly one")
    return found[0]


def check_contract_page(text: str, page: str, version: str | None = None) -> None:
    """Contract 1 on one page as it was built; with version, also that the page names its own address."""
    count = text.count(NOTICE)
    if count != 1 or text.count("data-ntk-version-notice") != 1:
        raise Stop(f"{page}: {count} empty version notices, contract {CONTRACT} needs exactly one")
    for pattern, what in ((CANONICAL, "canonical links"), (OG_URL, "og:url")):
        address = only_one(pattern, text, what, page).group(1)
        if version and address != f"{ORIGIN}{PREFIX}/{version}/{page_url(page)}":
            raise Stop(f"{page}: its {what} say {address}, not its own address")


def redirect_page(target: str) -> str:
    shown = html.escape(target)
    script = json.dumps(target).replace("<", "\\u003c")  # so that nothing in it can end the script element
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Redirecting</title>'
            f'<link rel="canonical" href="{ORIGIN}{shown}"><meta http-equiv="refresh" content="0; url={shown}">'
            f"<script>location.replace({script} + location.search + location.hash)</script>"
            f'<p><a href="{shown}">{shown}</a></p></html>\n')
