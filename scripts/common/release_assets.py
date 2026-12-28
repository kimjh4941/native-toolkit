#!/usr/bin/env python3
"""The files a GitHub Release of the product carries: the distributables, the debug symbols and their checksums.

Usage:
    python3 scripts/common/release_assets.py make <release>                   writes build/release-assets/<release>/
    python3 scripts/common/release_assets.py check <release> --from <folder>  what was downloaded, against it

make writes:
    native-toolkit-<release>-<os>.zip           dist/<release>/<os>/, for android, ios, mac and windows
    native-toolkit-<release>-symbols-<os>.zip   build/symbols/<release>/<os>/ (scripts/common/dist_symbols.py), for ios
                                                and mac. Android's are in its C ABI's AAR (prefab/)
    SHA256SUMS                                  of the zips, as `shasum -a 256 -c SHA256SUMS` reads it

It takes the distributables from the commit that is checked out, not from the folder: the folder also holds what git
ignores (the log of a build). It stops when dist/<release>/ has anything that is not committed, when an OS is missing, and
when the symbols are not those of the committed binaries (every architecture's UUID), have no line numbers, or still name
a path of the machine that built them. Each zip is read back and compared before it counts.

The same commit gives the same bytes on the same machine: order, dates and permissions are fixed. A symbolic link stays
one (a macOS framework is made of them).

check wants exactly the files of make, byte for byte. A Release that cannot be changed takes no file after it is
published, so the release workflow attaches them to a draft, downloads them, checks them and then publishes.
"""

import hashlib
import io
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_abi_contract_common import builder_paths_in  # noqa: E402
import dist_symbols  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SYSTEMS = ("android", "ios", "mac", "windows")
WITH_SYMBOLS = ("ios", "mac")
SUMS = "SHA256SUMS"
FILE, EXECUTABLE, LINK = 0o100644, 0o100755, 0o120000
RELEASE = re.compile(r"\d+\.\d+\.\d+")
# <name>-<version>.xcframework/<slice>/<framework>.framework/.../<framework>. macOS has it behind a link too, which is not it.
BINARY = re.compile(r"[^/]+\.xcframework/([^/]+)/(\w+)\.framework/(?:Versions/A/)?\2")


class Stop(Exception):
    """What is wrong, in one line."""


def git(root, *arguments, text=None):
    done = subprocess.run(["git", "-C", str(root), *arguments], input=text, capture_output=True, check=False)
    if done.returncode != 0:
        raise Stop(f"git {arguments[0]} failed")
    return done.stdout


def committed(root, folder):
    """{path in the folder: (mode, bytes)} of a folder of the commit that is checked out."""
    entries = []
    for line in filter(None, git(root, "ls-tree", "-r", "-z", "HEAD", "--", f"{folder}/").split(b"\0")):
        about, _, path = line.partition(b"\t")
        mode, kind, blob = about.split()
        if kind != b"blob":
            raise Stop(f"{path.decode()} is not a file")
        entries.append((path.decode("utf-8")[len(folder) + 1:], int(mode, 8), blob))
    answer = git(root, "cat-file", "--batch", text=b"".join(blob + b"\n" for _, _, blob in entries))
    files, at = {}, 0
    for path, mode, blob in entries:
        end = answer.index(b"\n", at)
        size = int(answer[at:end].split()[2])
        files[path] = (mode, answer[end + 1:end + 1 + size])
        at = end + 1 + size + 1
    return files


def on_disk(folder):
    return {str(path.relative_to(folder)): (FILE, path.read_bytes()) for path in sorted(folder.rglob("*"))
            if path.is_file() and path.name != ".DS_Store"}


def packed(top, files):
    """The bytes of a zip with files under one folder named top."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for path, (mode, data) in sorted(files.items()):
            if mode not in (FILE, EXECUTABLE, LINK):
                raise Stop(f"{path} has a mode a zip is not made for")
            entry = zipfile.ZipInfo(f"{top}/{path}", (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (mode | (0o777 if mode == LINK else 0)) << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, data, compresslevel=9)
    data = buffer.getvalue()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        back = {entry.filename: (entry.external_attr >> 16, archive.read(entry)) for entry in archive.infolist()}
    if back != {f"{top}/{path}": (mode | (0o777 if mode == LINK else 0), content) for path, (mode, content) in files.items()}:
        raise Stop(f"{top}.zip does not hold what went into it")
    return data


def symbols(root, release, system, scratch):
    """The files of the symbols, when they are those of the committed binaries."""
    folder = root / "build/symbols" / release / system
    again = f"build dist/{release}/{system}/ again on this machine: the build writes them"
    if not folder.is_dir():
        raise Stop(f"no debug symbols in build/symbols/{release}/{system}/; {again}")
    links = sorted(str(path.relative_to(folder)) for path in folder.rglob("*") if path.is_symlink())
    if links or folder.is_symlink():
        raise Stop(f"build/symbols/{release}/{system}/ has a symbolic link ({', '.join(links) or 'itself'}); {again}")
    wanted, binaries = set(), 0
    for path, (mode, data) in committed(root, f"dist/{release}/{system}").items():
        found = BINARY.fullmatch(path)
        if not found or mode == LINK:
            continue
        binaries += 1
        slice_id, framework = found.groups()
        binary = scratch / "binary"
        binary.write_bytes(data)
        dsym = folder / slice_id / f"{framework}.framework.dSYM"
        if not dsym.is_dir():
            raise Stop(f"no {slice_id}/{framework}.framework.dSYM; {again}")
        try:
            if dist_symbols.uuids(binary) != dist_symbols.uuids(dsym):
                raise Stop(f"{slice_id}/{framework}.framework.dSYM is of another build than the committed binary; {again}")
            if not dist_symbols.has_lines(dsym):
                raise Stop(f"{slice_id}/{framework}.framework.dSYM has no line numbers; {again}")
        except dist_symbols.Stop as stop:
            raise Stop(str(stop)) from None
        wanted.add(f"{slice_id}/{framework}.framework.dSYM")
    if not binaries:
        raise Stop(f"dist/{release}/{system}/ has no framework")
    files = on_disk(folder)
    others = sorted({"/".join(path.split("/")[:2]) for path in files} - wanted)
    if others:
        raise Stop(f"{', '.join(others)} in build/symbols/{release}/{system}/ belongs to no committed framework; remove it")
    here = [name.encode("utf-8") for name in dist_symbols.builder_folders(root=root)]
    hits = sorted({*builder_paths_in(folder)[1], *(path for path, (_, data) in files.items() if any(name in data for name in here))})
    if hits:
        raise Stop(f"{', '.join(hits)} names a path of the machine that built it")
    return files


def make(root, release):
    if git(root, "status", "--porcelain", "--untracked-files=all", "--", f"dist/{release}"):
        raise Stop(f"dist/{release}/ has changes that are not committed")
    target = root / "build/release-assets" / release
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    try:
        made = {}
        for system in SYSTEMS:
            files = committed(root, f"dist/{release}/{system}")
            if not files:
                raise Stop(f"dist/{release}/{system}/ is not committed")
            made[f"native-toolkit-{release}-{system}"] = files
        for system in WITH_SYMBOLS:
            made[f"native-toolkit-{release}-symbols-{system}"] = symbols(root, release, system, target)
        (target / "binary").unlink(missing_ok=True)
        for name, files in made.items():
            (target / f"{name}.zip").write_bytes(packed(name, files))
        (target / SUMS).write_text(sums(target), encoding="utf-8")
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)  # a part of the set would look like the set
        raise
    return target


def sums(folder):
    return "".join(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n" for path in sorted(folder.glob("*.zip")))


def check(root, release, folder):
    made = root / "build/release-assets" / release
    if not (made / SUMS).is_file():
        raise Stop(f"no {made.relative_to(root)}/; run make first")
    ours = {path.name for path in made.iterdir() if path.name != ".DS_Store"}
    if (made / SUMS).read_text(encoding="utf-8") != sums(made) or ours != {SUMS, *(path.name for path in made.glob("*.zip"))}:
        raise Stop(f"{made.relative_to(root)}/ was changed after make; run make again")
    ours, theirs = ({path.name: path.read_bytes() for path in place.iterdir() if path.name != ".DS_Store"} for place in (made, folder))
    problems = [f"no {name}" for name in sorted(set(ours) - set(theirs))] + [f"{name} is not of this release" for name in sorted(set(theirs) - set(ours))]
    problems += [f"{name} has other bytes" for name in sorted(set(ours) & set(theirs)) if ours[name] != theirs[name]]
    if problems:
        raise Stop("; ".join(problems))
    return len(ours)


def main(argv, root=ROOT):
    makes = len(argv) == 2 and argv[0] == "make"
    checks = len(argv) == 4 and argv[0] == "check" and argv[2] == "--from"
    if not (makes or checks) or not RELEASE.fullmatch(argv[1]):
        print("usage: release_assets.py make <release> | check <release> --from <folder>", file=sys.stderr)
        return 2
    try:
        if makes:
            target = make(root, argv[1])
            print((target / SUMS).read_text(encoding="utf-8"), end="")
            print(f"[assets] {target.relative_to(root)}/")
        else:
            print(f"[assets] {check(root, argv[1], Path(argv[3]))} files are those of {argv[1]}")
        return 0
    except (Stop, OSError, UnicodeError) as error:
        print(f"[assets] FAILED: {error if isinstance(error, Stop) else type(error).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
