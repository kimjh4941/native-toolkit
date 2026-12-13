"""Verify the consistency of the documentation site's source, website/src/content/docs/ (stage 1 design v2 of
artifact/topics/manual-website, 6.1). Run through scripts/common/verify_manual.sh; Python's standard library
only, so that it runs on Windows too. Building the site and checking the built pages is separate
(`npm run check` in website/).

Checks (blocking ones decide the exit code):
  1. images               BLOCKING  every image a page shows is under website/public/ (case and all)
  2. unused images        warning   every image under website/public/images/ is shown by a page
  3. sample conformance   warning   code examples use the sample app's literals (English pages); a page
                                    whose sample screen is not found warns too
  4. links and anchors    BLOCKING  every link to a page reaches it, and every #fragment is an id of that page
  5. artifact names       BLOCKING  with the version marks replaced from website/release.json, the artifacts
                                    and Maven coordinates and the dist/<release>/ paths a page names are there;
                                    no page writes a version where a mark belongs, a mark that is not one of
                                    release.json, or a mark with its braces wrong
  6. prose style          warning   ja is です・ます体, ko is 합니다体
  7. source format        BLOCKING  docs_source reads every page: front matter, the id comment of each heading
                                    (3.1); the translations stop on what 3.2 stops on
  8. translations behind  warning   stale or missing translated sections, pages with no translation (3.2)
  9. overview features    BLOCKING  the overview's feature list of each OS links its items to the OS's feature
                                    pages, one each (a stale translated section is a note)
 10. spec markers         BLOCKING  every spec-todo marker of a spec page reaches a section of a guide page; a
                                    spec page is a draft until stage 4
 11. version notes        BLOCKING  "Version" of index.md has a heading for the release of website/release.json; a
                                    later version may stand above it while it is being made
 12. frozen versions      BLOCKING  git holds no docs/<version> or manual/<version> but those of before the site
                                    (before_website of website/versions.json)
 13. entry documents      BLOCKING  README.md, .ja and .ko do not send a reader to the frozen docs/ or name a version
                                    of the artifacts (nothing moves them at a release), and their links into the
                                    repository reach a file

Usage: verify_manual.py [--strict] [--quiet] [--root <repository root>]
Known-intentional exceptions for check 3: agent-rules/workflows/verify-manual/SAMPLE_CONFORMANCE_IGNORE.txt
"""
from __future__ import annotations

import argparse
import json
import posixpath
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_source  # noqa: E402
import translation_status  # noqa: E402

OS_LABEL = {"android": "Android", "ios": "iOS", "macos": "macOS", "windows": "Windows"}
DIST_DIR = {"android": "android", "ios": "ios", "macos": "mac", "windows": "windows"}
# The ids of the OS headings under the overview's feature-list (the Mac heading's id is mac).
OVERVIEW_OS = {"android": "android", "ios": "ios", "mac": "macos", "macos": "macos", "windows": "windows"}

# Where each OS's sample app screen lives. `{feature}` is the capitalized feature name from the page's name. A
# screen may keep its fixtures in a companion file, and a literal the manual quotes can live there (R-SA29).
SAMPLE_SOURCES = {
    "ios": [
        "ios/IosLibraryExample/IosLibraryExample/{feature}SampleView.swift",
        "ios/IosLibraryExample/IosLibraryExample/{feature}SampleSupport.swift",
    ],
    "macos": [
        "mac/MacLibraryExample/MacLibraryExample/{feature}SampleView.swift",
        "mac/MacLibraryExample/MacLibraryExample/{feature}SampleSupport.swift",
    ],
    "android": ["android/AndroidLibraryExample/app/src/main/java/com/jonghyunkim/android/nativetoolkit/example/{feature}SampleScreen.kt"],
    "windows": ["windows/WindowsLibraryExample/{feature}Page.xaml.cpp"],
}
FENCE_LANGUAGES = {"ios": {"swift"}, "macos": {"swift"}, "android": {"kotlin"}, "windows": {"cpp", "c++"}}
IDENTIFIER_LITERAL = re.compile(r'^"[A-Za-z0-9_][A-Za-z0-9_.-]*\.[A-Za-z0-9_.-]+"$')
RESOURCE_ARGUMENT = re.compile(r'\b(?:forResource|withExtension|ofType|named|imageNamed):\s*("[^"\n]+")')

IMAGE_MD = re.compile(r"!\[[^\]]*\]" + docs_source.DEST)
IMAGE_HTML = re.compile(r"<img\b[^>]*?\ssrc\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s\"'=<>`]+))", re.I)
LINK_MD = re.compile(r"(?<!!)\[[^\]]*\]" + docs_source.DEST)
LINK_HTML = re.compile(r"<a\b[^>]*?\shref\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s\"'=<>`]+))", re.I)
EXTERNAL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.I)
SPEC_TODO = re.compile(r"^<!-- spec-todo: (\S+) -->$")
ARTIFACT = re.compile(r"(?:android|ios|mac|windows)-native-toolkit(?:-capi)?-[0-9]+\.[0-9]+\.[0-9]+\.(?:aar|xcframework|nupkg|dll|lib)")
MAVEN = re.compile(r"io\.github\.kimjh4941:(android-native-toolkit(?:-capi)?):([0-9]+\.[0-9]+\.[0-9]+)")
DIST_PATH = re.compile(r"dist/[0-9]+\.[0-9]+\.[0-9]+/([A-Za-z0-9_./-]*)")
# A version written where a mark belongs: the shapes the marks replace (design v2, 5.2).
LITERAL_VERSION = [
    re.compile(r"dist/[0-9]+\.[0-9]+\.[0-9]+/"),
    re.compile(r"native-toolkit(?:-capi)?-[0-9]+\.[0-9]+\.[0-9]+\."),
    re.compile(r"io\.github\.kimjh4941:android-native-toolkit(?:-capi)?:[0-9]"),
]

JA_PLAIN = re.compile(r"(?:する|できる|なる|ある|ない|行う|返す|持つ|使う|扱う|示す)。")
JA_POLITE = re.compile(r"(?:ます|です|ません|でした|ましょう|ください|下さい)。")
KO_PLAIN = re.compile(r"(?:한다|된다|없다|있다|아니다|같다)\.")
KO_POLITE = re.compile(r"(?:니다|시오)\.")


class Source:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.docs = root / "website/src/content/docs"
        self.public = root / "website/public"
        self.release = docs_source.release_values(root / "website/release.json")
        # Paths are compared as strings, not asked of the file system: macOS and Windows do not tell
        # Images/ from images/, and GitHub Pages does.
        self.public_files = {p.relative_to(self.public).as_posix() for p in self.public.rglob("*") if p.is_file()}
        self.pages: dict[str, docs_source.Page] = {
            p.relative_to(self.docs).as_posix(): docs_source.parse(p) for p in sorted(self.docs.rglob("*.md"))
        }

    @staticmethod
    def lang(rel: str) -> str:
        first = rel.split("/", 1)[0]
        return first if first in docs_source.LANGS else "en"

    @staticmethod
    def english_of(rel: str) -> str:
        return rel.split("/", 1)[1] if Source.lang(rel) != "en" else rel

    def feature_pages(self, lang: str = "en"):
        """(rel, os, feature) of the feature pages of one language."""
        for rel in self.pages:
            kind = docs_source.classify(rel)
            if kind and kind.lang == lang and kind.kind == "feature":
                yield rel, kind.os, kind.name


def text_lines(page: docs_source.Page):
    """(1-based line number, line) of the body outside code blocks, inline code removed."""
    fence = None
    for i in range(page.front_lines, len(page.lines)):
        line = page.lines[i]
        m = docs_source.FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and line.strip() == m.group(1):
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        yield i + 1, docs_source.INLINE_CODE.sub("", line)


def code_blocks(lines: list[str]):
    """(language, body) of each fenced block in lines."""
    fence, lang, body = None, "", []
    for line in lines:
        m = docs_source.FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and line.strip() == m.group(1):
                yield lang, "\n".join(body)
                fence, body = None, []
            else:
                body.append(line)
            continue
        if m:
            fence = m.group(1)
            lang = line.strip()[len(fence):].strip().split(" ")[0].lower()


def first_group(m: re.Match) -> str:
    return next(g for g in m.groups() if g is not None)


def images_of(page: docs_source.Page):
    for n, line in text_lines(page):
        for m in IMAGE_MD.finditer(line):
            yield n, first_group(m)
        for m in IMAGE_HTML.finditer(line):
            yield n, first_group(m)


def links_of(page: docs_source.Page):
    for n, line in text_lines(page):
        for m in LINK_MD.finditer(line):
            yield n, first_group(m)
        for m in LINK_HTML.finditer(line):
            yield n, first_group(m)


# --- 1, 2. images --------------------------------------------------------------------------------------------

def check_images(src: Source):
    findings, used = [], set()
    for rel, page in src.pages.items():
        for n, url in images_of(page):
            if EXTERNAL.match(url):
                findings.append(f"{rel}:{n} an image from another site: {url}")
                continue
            if not url.startswith("/images/"):
                findings.append(f"{rel}:{n} an image not written from the site's root (/images/...): {url}")
                continue
            used.add(url)
            if url.lstrip("/") not in src.public_files:
                findings.append(f"{rel}:{n} no file website/public{url}")
    return findings, used


def check_unused_images(src: Source, used: set[str]):
    folder = src.public / "images"
    return [f"website/public/{p.relative_to(src.public).as_posix()} is shown by no page"
            for p in sorted(folder.rglob("*")) if p.is_file() and "/" + p.relative_to(src.public).as_posix() not in used]


# --- 3. sample conformance -----------------------------------------------------------------------------------

def load_ignores(root: Path) -> set[str]:
    f = root / "agent-rules/workflows/verify-manual/SAMPLE_CONFORMANCE_IGNORE.txt"
    if not f.is_file():
        return set()
    out = set()
    for line in f.read_text(encoding="utf-8").split("\n"):
        line = line.split("#", 1)[0].strip()
        if line:
            out.add(line)
            out.add(line.strip('"'))
    return out


def check_sample_conformance(src: Source):
    findings, notes = [], []
    ignores = load_ignores(src.root)
    for rel, os_dir, feature in src.feature_pages():
        name = feature.replace("-", " ").title().replace(" ", "")
        candidates = [src.root / t.format(feature=name) for t in SAMPLE_SOURCES[os_dir]]
        sources = [c for c in candidates if c.is_file()]
        if not sources:
            findings.append(f"{rel}: no sample screen to compare with ({', '.join(str(c.relative_to(src.root)) for c in candidates)})")
            continue
        sample = "\n".join(c.read_text(encoding="utf-8") for c in sources)
        where = " / ".join(c.name for c in sources)
        for lang, block in code_blocks(src.pages[rel].lines):
            if lang not in FENCE_LANGUAGES[os_dir]:
                continue
            checked = {m for m in re.findall(r'"[^"\n]+"', block) if IDENTIFIER_LITERAL.match(m)}
            checked |= set(RESOURCE_ARGUMENT.findall(block))
            for lit in sorted(checked):
                if lit in ignores or lit.strip('"') in ignores:
                    continue
                if lit not in sample:
                    findings.append(f"{rel}: literal not in {where}: {lit}")
            for label in sorted(set(re.findall(r"^\s+([a-zA-Z][a-zA-Z0-9]*):", block, flags=re.M))):
                if f"{label}:" in ignores or label in ignores:
                    continue
                if f"{label}:" not in sample:
                    findings.append(f"{rel}: argument label not in {where}: {label}:")
    return findings, notes


# --- 4. links and anchors ------------------------------------------------------------------------------------

def target_page(src: Source, rel: str, path: str) -> str | None:
    """The page a relative .md link of page rel reaches: the page of rel's language, else the English page
    (the site shows the English page in its place)."""
    joined = posixpath.normpath(posixpath.join(posixpath.dirname(rel), path))
    if joined.startswith("../") or joined == "..":
        return None
    if joined in src.pages:
        return joined
    lang = Source.lang(rel)
    if lang != "en" and joined.startswith(f"{lang}/") and joined.split("/", 1)[1] in src.pages:
        return joined.split("/", 1)[1]
    return None


def check_links(src: Source):
    findings = []
    ids = {rel: {s.id for s in page.sections} for rel, page in src.pages.items()}
    for rel, page in src.pages.items():
        for n, url in links_of(page):
            if EXTERNAL.match(url):
                continue
            path, _, frag = url.partition("#")
            path = path.split("?", 1)[0]
            if path == "":
                target = rel
            elif path.endswith(".md"):
                target = target_page(src, rel, path)
                if target is None:
                    findings.append(f"{rel}:{n} {url}: no page {path}")
                    continue
            else:
                findings.append(f"{rel}:{n} {url}: a link in the site must name a page's .md file")
                continue
            if frag and frag not in ids[target]:
                findings.append(f"{rel}:{n} {url}: no id {frag} on {target}")
    return findings


# --- 5. artifact names ---------------------------------------------------------------------------------------

def check_artifacts(src: Source):
    findings = []
    release = src.release["release"]
    dist = src.root / "dist" / release
    if not dist.is_dir():
        return [f"dist/{release} does not exist, so artifact names cannot be verified"]
    paths = {p.relative_to(dist).as_posix() for p in dist.rglob("*")}  # as strings: see Source.public_files
    names = {path.rsplit("/", 1)[-1] for path in paths}
    for rel, page in src.pages.items():
        for i, line in enumerate(page.lines, start=1):
            for pat in LITERAL_VERSION:
                for m in pat.finditer(line):
                    findings.append(f"{rel}:{i} a version written where a mark belongs: {m.group(0)}")
            try:
                text = docs_source.apply_release(line, src.release)
            except KeyError as e:
                findings.append(f"{rel}:{i} {e.args[0]}")
                continue
            for m in docs_source.BROKEN_MARK.finditer(text):
                findings.append(f"{rel}:{i} a version mark with its braces wrong, near {m.group(0)!r}")
            for name in sorted(set(ARTIFACT.findall(text))):
                if name not in names:
                    findings.append(f"{rel}:{i} names {name}, which is not in dist/{release}/")
            for artifact, version in MAVEN.findall(text):
                if f"android/m2/io/github/kimjh4941/{artifact}/{version}" not in paths:
                    findings.append(f"{rel}:{i} names {artifact}:{version}, which is not in dist/{release}/android/m2/")
            # a dist/ path of another release is a version written where a mark belongs (above)
            for inside in DIST_PATH.findall(docs_source.MARK_LIKE.sub("", text)):
                inside = inside.rstrip("/.")
                if inside and inside not in paths:
                    findings.append(f"{rel}:{i} names dist/{release}/{inside}, which is not there")
    return findings


# --- 6. prose style ------------------------------------------------------------------------------------------

def check_prose_style(src: Source):
    findings = []
    rules = {"ja": (r"[^。]{0,20}。", JA_PLAIN, JA_POLITE), "ko": (r"[^.]{0,20}\.", KO_PLAIN, KO_POLITE)}
    for rel, page in src.pages.items():
        lang = Source.lang(rel)
        if lang not in rules:
            continue
        segment, plain, polite = rules[lang]
        for n, line in text_lines(page):
            if line.lstrip().startswith(("#", "|", "<!--")):
                continue
            for seg in re.findall(segment, line):
                if plain.search(seg) and not polite.search(seg):
                    findings.append(f"{rel}:{n} plain form: {seg.strip()}")
    return findings


# --- 7, 8. source format and translations --------------------------------------------------------------------

def check_format(src: Source):
    findings = [f"{rel}: {e}" for rel, page in src.pages.items() if Source.lang(rel) == "en" for e in page.errors]
    _, errors, _ = translation_status.status(src.docs)
    findings += [e for e in errors if not any(e == f for f in findings)]
    return findings


def check_translations(src: Source):
    state, _, warnings = translation_status.status(src.docs)
    findings = list(warnings)
    for rel, p in state["pages"].items():
        stale = [sid for sid, v in p["sections"].items() if v == "stale"]
        if stale:
            findings.append(f"{rel}: sections changed in English since translated: {', '.join(stale)}")
        if p["intro"] != "ok":
            findings.append(f"{rel}: the intro changed in English since translated")
        if p["missing"]:
            findings.append(f"{rel}: sections not translated: {', '.join(m['id'] for m in p['missing'])}")
    findings += [f"{rel}: no translation (the site shows the English page)" for rel in state["untranslated"]]
    return findings


# --- 9. overview features ------------------------------------------------------------------------------------

def overview_links(src: Source, rel: str, section) -> set[str]:
    """The feature pages the top-level items of one OS's feature list link to, as English paths."""
    linked = set()
    for line in section.own[1:]:
        if not line.startswith("- "):
            continue
        for m in LINK_MD.finditer(line):
            target = target_page(src, rel, first_group(m).partition("#")[0])
            kind = docs_source.classify(target) if target else None
            if kind and kind.kind == "feature":
                linked.add(Source.english_of(target))
    return linked


def check_overview(src: Source):
    """Each OS heading under feature-list links its top-level items to the OS's feature pages, one each. On a
    translation an ok section must match too (its shape is the English one); a stale one is a note, since
    check 8 already warns on it."""
    findings, notes = [], []
    features = {os_dir: set() for os_dir in docs_source.OSES}
    for rel, os_dir, _ in src.feature_pages("en"):
        features[os_dir].add(rel)
    state, _, _ = translation_status.status(src.docs)
    for lang in ("en",) + docs_source.LANGS:
        rel = "index.md" if lang == "en" else f"{lang}/index.md"
        page = src.pages.get(rel)
        if page is None:
            continue
        listed, in_list = {}, False
        for s in page.sections:
            if s.level == 2:
                in_list = s.id == "feature-list"
            elif in_list and s.level == 3 and s.id in OVERVIEW_OS:
                listed[OVERVIEW_OS[s.id]] = (s, overview_links(src, rel, s))
        if lang != "en" and rel not in state["pages"]:
            continue
        for os_dir in docs_source.OSES:
            if os_dir not in listed:
                findings.append(f"{rel}: no {OS_LABEL[os_dir]} section under feature-list")
                continue
            s, linked = listed[os_dir]
            if linked == features[os_dir]:
                continue
            gaps = []
            if features[os_dir] - linked:
                gaps.append("not linked: " + ", ".join(sorted(features[os_dir] - linked)))
            if linked - features[os_dir]:
                gaps.append("linked but not a feature page of the OS: " + ", ".join(sorted(linked - features[os_dir])))
            message = f"{rel}:{s.heading_line + 1}: the {OS_LABEL[os_dir]} feature list differs from guide/{os_dir}/ ({'; '.join(gaps)})"
            if lang != "en" and state["pages"][rel]["sections"].get(s.id) == "stale":
                notes.append(message + " (the section is stale)")
            else:
                findings.append(message)
    return findings, notes


# --- 10. spec markers ----------------------------------------------------------------------------------------

def check_spec_markers(src: Source):
    findings = []
    for rel, page in src.pages.items():
        if not rel.startswith("spec/"):
            continue
        # Until stage 4 of artifact/topics/manual-website writes the specification, its pages are drafts that
        # are not published (design v2, 2.4); stage 4 drops this rule.
        if page.front.get("draft") is not True:
            findings.append(f"{rel}: a specification page without draft: true would be published before stage 4")
        for i, line in enumerate(page.lines, start=1):
            m = SPEC_TODO.match(line.strip())
            if not m:
                if "spec-todo" in line:
                    findings.append(f"{rel}:{i} a spec-todo marker not of the form <!-- spec-todo: <page>.md#<id> -->")
                continue
            path, _, frag = m.group(1).partition("#")
            target = target_page(src, rel, path)
            if target is None or not target.startswith("guide/"):
                findings.append(f"{rel}:{i} spec-todo {m.group(1)}: no guide page {path}")
            elif not frag or frag not in {s.id for s in src.pages[target].sections}:
                findings.append(f"{rel}:{i} spec-todo {m.group(1)}: no id {frag or '(none)'} on {target}")
    return findings


def check_version_notes(src: Source):
    page = src.pages.get("index.md")
    inside, found = False, []
    for section in page.sections if page else []:
        if section.level <= 2:
            inside = section.id == "version"
        elif inside:
            found.append(section.title.strip())
    release = src.release["release"]
    return [] if release in found else [f'index.md: "Version" has no heading {release}, the release of website/release.json; it has {found}']


def check_frozen(src: Source):
    """Asked of git: on GitHub Actions neither folder is in the working tree."""
    listed = subprocess.run(["git", "-C", str(src.root), "ls-files", "-z", "--", "docs", "manual"], capture_output=True, text=True)
    if listed.returncode:
        return [f"cannot ask git what it holds: {listed.stderr.strip()}"]
    frozen = set(json.loads((src.root / "website/versions.json").read_text(encoding="utf-8"))["before_website"]) | {"latest"}
    folders = {tuple(name.split("/")[:2]) for name in listed.stdout.split("\0") if name.count("/") > 1}
    return [f"{top}/{folder}/ is new: since the site, the manual is website/src/content/docs/ and the API reference is not committed"
            for top, folder in sorted(folders) if folder not in frozen]


ENTRY_DOCUMENTS = ("README.md", "README.ja.md", "README.ko.md")
# what is of one version: the frozen documentation, the folder, name or coordinate of an artifact, a command's argument.
# The documentation of the past is linked as docs/README.md, which says what it is.
OF_ONE_VERSION = re.compile(r"""docs/(?:latest|<version>/manual|\d+\.)|\bmanual/\d+\.|\bdist/["']?\d+\.|-\d+\.\d+\.\d+\.[a-z]"""
                            r"""|[\w-]:\d+\.\d+\.\d+|\s(?:-v|-r|--version)[ =]+["']?\d+\.""")


def check_entry_documents(src: Source):
    listed = subprocess.run(["git", "-C", str(src.root), "ls-files", "-z"], capture_output=True, text=True, encoding="utf-8")
    if listed.returncode:
        return [f"cannot ask git what it holds: {listed.stderr.strip()}"]
    held = set(listed.stdout.split("\0"))
    held |= {str(folder) for name in held for folder in PurePosixPath(name).parents}
    findings = []
    for name in ENTRY_DOCUMENTS:
        path = src.root / name
        if not path.is_file():
            findings.append(f"{name} is not there")
            continue
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        # as GitHub makes them: lower case, no punctuation, a hyphen for a space
        headings = {re.sub(r"[^\w\- ]", "", line.lstrip("#").strip().lower()).replace(" ", "-") for line in lines if re.match(r"#+ ", line)}
        for i, line in enumerate(lines, start=1):
            for m in OF_ONE_VERSION.finditer(line):
                findings.append(f"{name}:{i} {m.group(0).strip()!r} is of one version: point to the site, write <version>, or to website/release.json")
            for target in re.findall(r"\]\(<?([^)>\s]+)", line) + re.findall(r"^\[[^\]]+\]:\s+<?([^>\s]+)", line):
                if re.match(r"[a-z]+:", target):
                    continue
                file, _, anchor = target.partition("#")
                if file and posixpath.normpath(file) not in held:
                    findings.append(f"{name}:{i} links to {file}, which git does not hold")
                elif not file and anchor not in headings:
                    findings.append(f"{name}:{i} links to #{anchor}, which no heading has")
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify website/src/content/docs/.")
    ap.add_argument("--strict", action="store_true", help="treat warnings as blocking too")
    ap.add_argument("--quiet", action="store_true", help="print the summary only")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2], help=argparse.SUPPRESS)
    args = ap.parse_args()
    try:
        src = Source(args.root.resolve())
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    image_findings, used = check_images(src)
    checks = [
        ("images", "BLOCKING", lambda: (image_findings, [])),
        ("unused images", "warning", lambda: (check_unused_images(src, used), [])),
        ("sample conformance", "warning", lambda: check_sample_conformance(src)),
        ("links and anchors", "BLOCKING", lambda: (check_links(src), [])),
        ("artifact names", "BLOCKING", lambda: (check_artifacts(src), [])),
        ("prose style (ja/ko)", "warning", lambda: (check_prose_style(src), [])),
        ("source format", "BLOCKING", lambda: (check_format(src), [])),
        ("translations behind", "warning", lambda: (check_translations(src), [])),
        ("overview features", "BLOCKING", lambda: check_overview(src)),
        ("spec markers", "BLOCKING", lambda: (check_spec_markers(src), [])),
        ("version notes", "BLOCKING", lambda: (check_version_notes(src), [])),
        ("frozen versions", "BLOCKING", lambda: (check_frozen(src), [])),
        ("entry documents", "BLOCKING", lambda: (check_entry_documents(src), [])),
    ]
    print(f"Verifying website/src/content/docs (release {src.release['release']})\n")
    blocking, warned = [], []
    for index, (name, level, fn) in enumerate(checks, start=1):
        findings, notes = fn()
        findings = list(dict.fromkeys(findings))
        is_blocking = level == "BLOCKING" or args.strict
        if findings:
            (blocking if is_blocking else warned).append(name)
        status = ("FAIL" if is_blocking else "WARN") if findings else "OK"
        print(f"[{index}/{len(checks)}] {name:<22} {status}" + (f" ({len(findings)})" if findings else ""))
        if not args.quiet:
            for f in findings:
                print(f"          {f}")
            for n in dict.fromkeys(notes):
                print(f"          note: {n}")
    print()
    print(f"Blocking failures: {len(blocking)}" + (f" ({', '.join(blocking)})" if blocking else ""))
    print(f"Warnings:          {len(warned)}" + (f" ({', '.join(warned)})" if warned else ""))
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
