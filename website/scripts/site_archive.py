"""Pack a built version into its archive, and open an archive without trusting it (stage 2 design v2, 5.1-5.2).

An archive holds one folder, native-toolkit/<version>/, so that unpacking it and running
`python3 -m http.server` next to it shows the version at its real address."""
from __future__ import annotations

import gzip
import json
import re
import tarfile
import zlib
from pathlib import Path

from site_common import BUILD_FILES, BUILD_INFO, BUILD_PAGES, CONTRACT, INFO_KEYS, LANGUAGES, PREFIX, Stop, read_json, sha256_file

PAGE = re.compile(r"(?:[a-z0-9-]+/)*index\.html")
MAX_BYTES = 500 * 1024 * 1024  # one unpacked version; 1.15.0 is 84 MB


def root_of(version: str) -> str:
    return f"{PREFIX.strip('/')}/{version}"


def pack(tree: Path, folder: str, out: Path) -> None:
    """tree becomes the one folder in out: root_of(version) for a version. The same tree gives the same bytes."""
    with out.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped, \
            tarfile.open(fileobj=zipped, mode="w") as tar:
        for path in sorted(p for p in tree.rglob("*") if p.is_file()):
            entry = tarfile.TarInfo(f"{folder}/{path.relative_to(tree).as_posix()}")
            entry.size, entry.mode = path.stat().st_size, 0o644
            with path.open("rb") as content:
                tar.addfile(entry, content)


def read_info(archive: Path, version: str) -> dict:
    """build-info.json of an archive, without unpacking the rest."""
    try:
        with tarfile.open(archive) as tar:
            member = tar.extractfile(f"{root_of(version)}/{BUILD_INFO}")
            return json.loads(member.read()) if member else {}
    except (tarfile.TarError, KeyError, EOFError, OSError, ValueError, zlib.error) as error:
        raise Stop(f"{archive.name} has no readable {root_of(version)}/{BUILD_INFO}: {error}") from error


def check_info(info: dict, version: str, revision: int, commit: str) -> None:
    if not isinstance(info, dict) or not INFO_KEYS <= set(info):
        raise Stop(f"the {BUILD_INFO} of {version} does not have all of the keys {sorted(INFO_KEYS)}")
    if (info["version"], info["revision"], info["tag"]) != (version, revision, f"docs/{version}-{revision}"):
        raise Stop(f"the archive of docs/{version}-{revision} says it is {info['tag']} ({info['version']}, revision {info['revision']})")
    if type(info["revision"]) is not int or type(info["contract"]) is not int or info["contract"] != CONTRACT:
        raise Stop(f"docs/{version}-{revision} was built for contract {info['contract']!r}, this tool knows {CONTRACT}")
    if info["commit"] != commit:
        raise Stop(f"docs/{version}-{revision} was built from {info['commit']}, but the tag names {commit}")


def unpack(archive: Path, version: str, site: Path, max_bytes: int = MAX_BYTES) -> Path:
    """Write the archive's files under site/<version>/ and check them against the version's own list. Only plain
    files under native-toolkit/<version>/ are taken; anything else stops."""
    root, target = f"{root_of(version)}/", site / version
    seen: set[str] = set()
    total = 0
    try:
        with tarfile.open(archive) as tar:
            for member in tar:
                if member.isdir():
                    continue
                name = member.name
                parts = name.split("/")
                if not name.startswith(root) or ".." in parts or "." in parts or "" in parts:
                    raise Stop(f"{archive.name} has a file outside {root}: {name!r}")
                if not member.isreg():
                    raise Stop(f"{archive.name} has something that is not a plain file: {name!r}")
                if name in seen:
                    raise Stop(f"{archive.name} has {name!r} twice")
                seen.add(name)
                total += member.size
                if total > max_bytes:
                    raise Stop(f"{archive.name} unpacks to more than {max_bytes} bytes")
                path = target / name[len(root):]
                path.parent.mkdir(parents=True, exist_ok=True)
                content = tar.extractfile(member)
                path.write_bytes(content.read() if content else b"")
    except (tarfile.TarError, EOFError, OSError, zlib.error) as error:
        raise Stop(f"cannot unpack {archive.name}: {error}") from error
    check_files(target, f"{archive.name}")
    return target


def check_files(tree: Path, name: str) -> None:
    """The files of a built version are exactly those of its build-files.json, byte for byte."""
    try:
        info = json.loads((tree / BUILD_INFO).read_text(encoding="utf-8"))
        listed = json.loads((tree / BUILD_FILES).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Stop(f"{name}: cannot read its records: {error}") from error
    if sha256_file(tree / BUILD_FILES) != info.get("files_sha256"):
        raise Stop(f"{name}: {BUILD_FILES} is not the one {BUILD_INFO} names")
    present = {p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()} - {BUILD_INFO, BUILD_FILES}
    if present != set(listed):
        extra, missing = sorted(present - set(listed)), sorted(set(listed) - present)
        raise Stop(f"{name}: files that {BUILD_FILES} does not list: {extra[:3]}, files it lists that are not there: {missing[:3]}")
    for path, digest in listed.items():
        if sha256_file(tree / path) != digest:
            raise Stop(f"{name}: {path} is not the file that was built")


def pages_of(tree: Path) -> dict[str, str]:
    """{path: language} of the pages the contract covers. The list comes out of the archive, so it is checked like
    the archive's own names before anything is written by it."""
    listed = read_json(tree / BUILD_PAGES)
    pages = listed.get("pages") if isinstance(listed, dict) else None
    if not isinstance(pages, list) or not pages:
        raise Stop(f"{tree.name}: {BUILD_PAGES} has no list of pages")
    out: dict[str, str] = {}
    for page in pages:
        if not isinstance(page, dict) or set(page) != {"path", "lang"}:
            raise Stop(f"{tree.name}: {BUILD_PAGES} has {page!r}, not a path and a language")
        path, lang = page["path"], page["lang"]
        if not isinstance(path, str) or not PAGE.fullmatch(path) or path.startswith("api/") or not (tree / path).is_file():
            raise Stop(f"{tree.name}: {BUILD_PAGES} names {path!r}, not a page of the version")
        if lang not in LANGUAGES or path in out:
            raise Stop(f"{tree.name}: {BUILD_PAGES} has {path} {'twice' if path in out else f'in the language {lang!r}'}")
        out[path] = lang
    return out
