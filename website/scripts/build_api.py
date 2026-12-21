#!/usr/bin/env python3
"""Make the API reference of a version: Dokka, DocC and Doxygen, for the trees of api-roots.json (stage 3 design v2
of artifact/topics/manual-website, chapter 4). It needs a Mac, because DocC does.

  make --version <product version> --out <new folder> [--only <path> ...] [--any-tools]
  get-doxygen --into <folder>      fetch the Doxygen of api-tools.json, compare its SHA-256 and print where it is

<out> gets api/<path>/ for each tree, docc/<module>.doccarchive (what DocC made before it was turned into pages) and
api-info.json, the record that assemble_version.py puts into the built version.

Nothing is left out quietly. A tool that is missing, has another version than api-tools.json, or fails stops the
whole run, and so does a tree that is not whole (api_checks.py). To look at one tree at home, use --only, with
--any-tools if the versions differ; the record then says it is a trial, and assemble_version.py refuses it.

  cd website && python3 -I scripts/build_api.py make --version 1.16.0 --only ios/swift --out /tmp/api
  (cd /tmp/api && mkdir -p native-toolkit/1.16.0 && mv api native-toolkit/1.16.0/ && python3 -m http.server)
  http://localhost:8000/native-toolkit/1.16.0/api/ios/swift/documentation/ioslibrary/
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import api_checks  # noqa: E402
from site_common import API_INFO, PREFIX, VERSION, WEBSITE, Stop, api_roots, https, read_json, sha256_file  # noqa: E402

ROOT = WEBSITE.parent
SOURCE_WARNING = re.compile(r"^(/[^:\n]*|[^\s:][^:\n]*\.\w+):\d+: (?:warning|error): (.*)$")


def run(*command: str | Path, cwd: Path | None = None, stdin: str | None = None) -> str:
    """The command's output, both streams together. A failure stops, with the end of what it said."""
    try:
        result = subprocess.run([str(part) for part in command], cwd=cwd or ROOT, input=stdin, text=True, errors="replace",
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except OSError as error:
        raise Stop(f"cannot run {command[0]}: {error}") from error
    if result.returncode:
        raise Stop(f"{Path(str(command[0])).name} failed ({result.returncode}):\n" + "\n".join(result.stdout.splitlines()[-40:]))
    return result.stdout


# --- the tools -------------------------------------------------------------------------------------------------
def found(pattern: str, text: str, what: str) -> str:
    m = re.search(pattern, text, re.M)
    if not m:
        raise Stop(f"cannot tell the version of {what}: {text.strip()[:200]!r}")
    return m.group(1)


def use_xcode(wanted: str, any_version: bool) -> str:
    """Choose the wanted Xcode if DEVELOPER_DIR does not name one: a runner has several, and its default moves."""
    if not os.environ.get("DEVELOPER_DIR"):
        for name in (f"Xcode_{wanted}.app", f"Xcode{wanted}.app"):
            folder = Path("/Applications") / name / "Contents/Developer"
            if folder.is_dir():
                os.environ["DEVELOPER_DIR"] = str(folder)
                break
    return checked("Xcode", found(r"^Xcode ([\d.]+)$", run("xcodebuild", "-version"), "Xcode"), wanted, any_version)


def checked(tool: str, version: str, wanted: str, any_version: bool) -> str:
    if version != wanted and not any_version:
        raise Stop(f"{tool} is {version}, website/api-tools.json asks for {wanted}")
    return version


def tools(kinds: set[str], pins: dict, any_version: bool) -> dict[str, str]:
    used = {}
    if "docc" in kinds:
        used["xcode"] = use_xcode(pins["xcode"], any_version)
    if "doxygen" in kinds:
        used["doxygen"] = checked("Doxygen", found(r"^(\d+\.\d+\.\d+)", run("doxygen", "--version"), "Doxygen"),
                                  pins["doxygen"]["version"], any_version)
        # Without dot, Doxygen leaves the graphs out, says so in a line of its log and ends with success.
        used["graphviz"] = found(r"graphviz version ([\d.]+)", run("dot", "-V"), "Graphviz")
    return used  # Gradle brings Dokka and the JDK (make_dokka)


def get_doxygen(pin: dict, into: Path) -> Path:
    into.mkdir(parents=True, exist_ok=True)
    archive = into / pin["url"].rsplit("/", 1)[1]
    try:
        with urllib.request.urlopen(pin["url"], context=https(), timeout=120) as answer, archive.open("wb") as out:
            shutil.copyfileobj(answer, out)
    except OSError as error:
        raise Stop(f"cannot fetch {pin['url']}: {error}") from error
    if sha256_file(archive) != pin["sha256"]:
        raise Stop(f"{pin['url']} is {sha256_file(archive)}, website/api-tools.json says {pin['sha256']}")
    program = into / "doxygen"
    with zipfile.ZipFile(archive) as opened, opened.open(pin["member"]) as content, program.open("wb") as out:
        shutil.copyfileobj(content, out)
    program.chmod(0o755)
    return program


# --- the three kinds -------------------------------------------------------------------------------------------
def make_dokka(make: dict, lib: str, tree: Path, work: Path, used: dict[str, str]) -> int:
    """android/gradle/ names the versions of Gradle, Dokka and Kotlin, but of the JDK only the maker and 21."""
    project, module = ROOT / make["project"], make["module"]
    work.mkdir(parents=True)
    (work / "jdk.gradle").write_text("println 'made with JDK ' + System.getProperty('java.runtime.version') + ', ' + System.getProperty('java.vendor')\n")
    said = run("./gradlew", "--no-daemon", "--no-configuration-cache", "--init-script", work / "jdk.gradle",
        f"-PlibraryVersion={lib}", f":{module}:clean", f":{module}:dokkaGeneratePublicationHtml", cwd=project)
    # Dokka then leaves every link to Kotlin's and Android's own reference out, and ends with success.
    if "Failed to download package-list" in said:
        raise Stop("Dokka could not fetch the list of pages of another reference, so the links to it are missing: run it again")
    used["jdk"] = found(r"^made with JDK (.+)$", said, "the JDK")
    shutil.copytree(project / module / "build/dokka/html", tree)
    if lib not in re.findall(r"[\d.]+", (tree / "index.html").read_text(encoding="utf-8")):
        raise Stop(f"Dokka's first page does not show the version {lib}")
    return whole(*api_checks.check_dokka(tree, module, [ROOT / s for s in make["sources"]]))


def make_docc(make: dict, address: str, tree: Path, archives: Path, work: Path) -> int:
    module = make["module"]
    run("xcodebuild", "docbuild", "-project", ROOT / make["project"], "-scheme", module,
        "-destination", f"generic/platform={make['platform']}", "-derivedDataPath", work,
        "CODE_SIGNING_ALLOWED=NO", "BUILD_LIBRARY_FOR_DISTRIBUTION=NO")
    built = [p for p in work.rglob("*.doccarchive") if p.name == f"{module}.doccarchive"]
    if len(built) != 1:
        raise Stop(f"xcodebuild made {len(built)} {module}.doccarchive, not one")
    archives.mkdir(parents=True, exist_ok=True)
    shutil.copytree(built[0], archives / built[0].name)
    tree.parent.mkdir(parents=True, exist_ok=True)  # docc makes only the last folder
    run("xcrun", "docc", "process-archive", "transform-for-static-hosting", built[0], "--output-path", tree,
        "--hosting-base-path", address)
    graphs = [p for p in work.rglob("*.symbols.json") if "swift" in p.parts]
    return whole(*api_checks.check_docc(tree, module, graphs))


BRIEF = re.compile(r"@file\b[^\n]*\n\s*\*\s*@brief\s+(.*?)(?=\n\s*\*\s*(?:\n|@)|\*/)", re.S)


def header_brief(text: str) -> str:
    """The first sentence of the @brief that follows a header's @file, or nothing."""
    m = BRIEF.search(text)
    if not m:
        return ""
    brief = re.sub(r"\s*\n\s*\*\s*", " ", m.group(1)).strip()
    return re.split(r"(?<=\.)\s", brief, maxsplit=1)[0]


def entry_page(root: dict, roots: list[dict], version: str) -> str:
    """The page a tree opens with (Doxygen's main page; N36 of artifact/topics/sdk-maintenance): what it is, every
    header with its brief, and links to the other references of the same OS and to its guide. Doxygen leaves the
    page empty otherwise, and the Doxyfile may not change after the product's tag. The links are root addresses
    inside the version; check_site.py --assembled follows them."""
    make = root["make"]
    if not make.get("about"):
        raise Stop(f"{root['path']}: api-roots.json has no about for the entry page")
    guide = WEBSITE / "src/content/docs/guide" / make["os"] / "index.md"
    if not guide.is_file():
        raise Stop(f"{root['path']}: no guide for {make['os']} ({guide.relative_to(ROOT)}) to link to")
    rows = []
    for source in make["sources"]:
        for header in sorted((ROOT / source).rglob("*.h")):
            brief = header_brief(header.read_text(encoding="utf-8")).replace("|", "\\|")
            # By its path under the folder (NativeToolkitC/Clipboard.h): two headers may have one name.
            rows.append(f'| @ref {header.relative_to(ROOT / source).as_posix()} "{header.name}" | {brief} |')
    if not rows:
        raise Stop(f"{root['path']}: no header to list on the entry page")
    base = f"{PREFIX}/{version}"
    links = [f'- <a href="{base}/api/{other["path"]}/{other["entry"]}">{other["label"]}</a>: the other API reference'
             for other in roots if other["make"]["os"] == make["os"] and other["path"] != root["path"]]
    links.append(f'- <a href="{base}/guide/{make["os"]}/">The {root["label"].split(" (")[0]} guide</a>: how to use each '
                 "feature, with examples")
    return "\n".join([f"# {root['label']} API reference", "", make["about"], "", "@section headers The headers", "",
                      "| Header | What it declares |", "|---|---|", *rows, "", "@section elsewhere Elsewhere", "",
                      *links, ""])


def make_doxygen(make: dict, lib: str, tree: Path, work: Path, entry: str) -> int:
    """With the Doxyfile next to the headers, and these settings over it. They are kept here because this file may
    change after the product's tag, and a Doxyfile may not. `entry` is the main page (entry_page)."""
    folder = ROOT / make["folder"]
    work.mkdir(parents=True)
    log = work / "warnings.txt"
    # With EXTRACT_ALL, Doxygen also gives the file an empty page of its own, which only its search finds; no setting
    # leaves it out. STRIP_FROM_PATH keeps this machine's folder out of that page's title.
    page = work / api_checks.ENTRY_PAGE_FILE
    page.write_text(entry, encoding="utf-8")
    settings = [f'OUTPUT_DIRECTORY = "{work}"', f'INPUT += "{page}"', f'USE_MDFILE_AS_MAINPAGE = "{page}"',
                f'STRIP_FROM_PATH += "{work}"', f"PROJECT_NUMBER = {lib}", "GENERATE_HTML = YES", "HTML_OUTPUT = html",
                "GENERATE_LATEX = NO", "HAVE_DOT = YES", "QUIET = YES", "WARNINGS = YES", "WARN_IF_UNDOCUMENTED = YES",
                "WARN_IF_DOC_ERROR = YES", "WARN_AS_ERROR = NO", "FULL_PATH_NAMES = YES", 'WARN_FORMAT = "$file:$line: $text"',
                f'WARN_LOGFILE = "{log}"', *make.get("settings", [])]
    said = ""
    # With EXTRACT_ALL, which the C ABI's pages are made with, Doxygen does not say what has no documentation. So it
    # reads the headers once more without it, for what it says.
    for more in ([], ["EXTRACT_ALL = NO", "GENERATE_HTML = NO", "HAVE_DOT = NO"]):
        said += run("doxygen", "-", cwd=folder, stdin="\n".join([(folder / "Doxyfile").read_text(encoding="utf-8"), *settings, *more, ""]))
        said += "\n" + (log.read_text(encoding="utf-8") if log.is_file() else "") + "\n"
        log.unlink(missing_ok=True)
    errors = [line for line in said.splitlines() if re.match(r"\s*error:", line)]
    if errors:
        raise Stop(f"Doxygen ended with success, but said: {errors[:3]}")
    shutil.copytree(work / "html", tree)
    problems, count = api_checks.check_doxygen(tree, [ROOT / s for s in make["sources"]])
    return whole(problems + compare_gaps(gaps_of(said), known_gaps(make), make.get("known_gaps")), count)


def gaps_of(said: str) -> set[str]:
    """What Doxygen says about the headers, without line numbers: `<path>: <what>`. Its remarks about the settings
    depend on how it was compiled, and are left out."""
    gaps, last = [], False
    for line in said.splitlines():
        m = SOURCE_WARNING.match(line)
        if m:
            path = Path(m.group(1))
            name = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()
            gaps.append(f"{name}: {m.group(2).strip()}")
        elif last and line.startswith(" ") and line.strip():  # the parameters a message goes on to name
            gaps[-1] += f" {line.strip()}"
        last = bool(m) or (last and line.startswith(" "))
    return set(gaps)


def known_gaps(make: dict) -> set[str]:
    if "known_gaps" not in make:
        return set()
    lines = (WEBSITE / make["known_gaps"]).read_text(encoding="utf-8").splitlines()
    return {line for line in lines if line and not line.startswith("#")}


def compare_gaps(gaps: set[str], known: set[str], name: str | None) -> list[str]:
    problems = []
    if gaps - known:
        problems.append("Doxygen finds the documentation of the headers wanting:\n  " + "\n  ".join(sorted(gaps - known)))
    if known - gaps:
        problems.append(f"these are mended, take them out of website/{name}:\n  " + "\n  ".join(sorted(known - gaps)))
    return problems


def whole(problems: list[str], count: int) -> int:
    if problems:
        raise Stop("\n".join(problems))
    return count


# --- all of them ----------------------------------------------------------------------------------------------
def make_all(version: str, out: Path, only: list[str], any_tools: bool) -> dict:
    if not VERSION.fullmatch(version):
        raise Stop(f"{version!r} is not a version x.y.z")
    if out.exists() and any(out.iterdir()):
        raise Stop(f"{out} is not empty: what an earlier run left could be taken for this one's")
    roots = api_roots()
    unknown = set(only) - {r["path"] for r in roots}
    if unknown:
        raise Stop(f"api-roots.json has no {sorted(unknown)}")
    chosen = [r for r in roots if not only or r["path"] in only]
    release = read_json(WEBSITE / "release.json")
    trial = []
    if release["release"] != version:
        trial.append(f"website/release.json documents {release['release']}")
    if len(chosen) != len(roots):
        trial.append("only some of the trees")
    for root in chosen:
        for folder in root["make"]["sources"]:
            whole(api_checks.sources_present(ROOT, folder), 0)
    pins = read_json(WEBSITE / "api-tools.json")
    used = tools({r["kind"] for r in chosen}, pins, any_tools)
    if any_tools:
        trial.append("made with --any-tools")
    changed = run("git", "status", "--porcelain", "--", *(i for r in chosen for i in r["make"]["inputs"])).splitlines()
    if changed:
        trial.append(f"changes that are not committed: {api_checks.some(line[3:] for line in changed)}")
    commit = run("git", "rev-parse", "HEAD").strip()

    names = {}
    with tempfile.TemporaryDirectory(prefix="build-api-") as directory:
        work = Path(directory).resolve()
        # What must not be in a page: where this machine keeps the repository, its tools' output and its user.
        private = [f"{place}/" for place in {str(ROOT), str(work), str(Path.home())}]
        for root in chosen:
            path, make, tree = root["path"], root["make"], out / "api" / root["path"]
            lib, build = release["lib"][make["os"]], work / path.replace("/", "-")
            print(f"{path} ({root['kind']})", flush=True)
            try:
                if root["kind"] == "dokka":
                    names[path] = make_dokka(make, lib, tree, build, used)
                elif root["kind"] == "docc":
                    names[path] = make_docc(make, f"{PREFIX.strip('/')}/{version}/api/{path}", tree, out / "docc", build)
                elif root["kind"] == "doxygen":
                    names[path] = make_doxygen(make, lib, tree, build, entry_page(root, roots, version))
                else:
                    raise Stop(f"no way to make a {root['kind']!r}")
                whole(api_checks.check_names(tree, private), 0)
            except Stop as stop:
                raise Stop(f"{path}: {stop}") from stop
    info = {"version": version, "commit": commit, "tools": used, "public_names": names, "trial": trial}
    (out / API_INFO).write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8")
    return info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Make the API reference of a version.")
    commands = ap.add_subparsers(dest="command", required=True)
    make = commands.add_parser("make")
    make.add_argument("--version", required=True)
    make.add_argument("--out", required=True, type=Path)
    make.add_argument("--only", action="append", default=[])
    make.add_argument("--any-tools", action="store_true")
    commands.add_parser("get-doxygen").add_argument("--into", required=True, type=Path)
    args = ap.parse_args(argv)
    try:
        if args.command == "get-doxygen":
            print(get_doxygen(read_json(WEBSITE / "api-tools.json")["doxygen"], args.into.resolve()))
        else:
            print(json.dumps(make_all(args.version, args.out.resolve(), args.only, args.any_tools), indent=1))
    except Stop as stop:
        print(f"STOP {stop}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
