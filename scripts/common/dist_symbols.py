#!/usr/bin/env python3
"""The debug symbols of the iOS and macOS distributables: build/symbols/<release>/<os>/<slice>/<name>.framework.dSYM.

They turn the addresses of a crash report into functions and lines. dist/ does not have them: they are several times
as large as the libraries, and only a crash needs them. A release attaches them (scripts/common/release_assets.py).

Usage (the build scripts call it; a person needs none of these):
    python3 scripts/common/dist_symbols.py <target> <dSYM>    copies one dSYM to <target>, for others to read

What the copy leaves out or changes:
    Resources/Relocations   only the linker's own tools read it
    the home folder and     a dSYM names every source by its path on the machine that built it, some hundred times. They
    the repository's        become other characters of the same length, so nothing else moves. Compiler settings that map
                            paths leave those of the embedded modules, and they would change how the shipped binaries
                            are built.
The UUIDs stay: they say which binary the symbols are of.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Stop(Exception):
    """What is wrong, in one line."""


def builder_folders(home=None, root=ROOT):
    """The folders whose names say who built it. macOS names /tmp and /var with and without /private."""
    found = {str(path).rstrip("/") for folder in (home or Path.home(), root) for path in (Path(folder), Path(folder).resolve())}
    return sorted(found | {path.removeprefix("/private") for path in found}, key=len, reverse=True)


def without(folders, data):
    """data with each of the folders replaced by a made-up one of the same length."""
    for folder in folders:
        old = folder.encode("utf-8")
        if len(old) < 2 or not old.startswith(b"/"):
            raise Stop("a folder of the builder is not a path to replace")
        data = data.replace(old, b"/" + b"x" * (len(old) - 1))
    return data


def copy(source, target, folders):
    source, target = Path(source), Path(target)
    if not (source / "Contents/Resources/DWARF").is_dir():
        raise Stop(f"{source.name} is not a dSYM: the archive was built without debug symbols")
    if target.suffix != ".dSYM":
        raise Stop(f"{target.name} is not the name of a dSYM")
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target, ignore=lambda folder, names: ["Relocations"] if Path(folder).name == "Resources" else [])
    for path in target.rglob("*"):
        if path.is_file():
            data = path.read_bytes()
            changed = without(folders, data)
            if changed != data:
                path.write_bytes(changed)
    if uuids(source) != uuids(target):
        raise Stop(f"{source.name}: the copy has other UUIDs")
    if not has_lines(target):
        raise Stop(f"{source.name} has no line numbers")


def uuids(path):
    """{(uuid, architecture)} of a Mach-O file or of a dSYM."""
    done = subprocess.run(["xcrun", "dwarfdump", "--uuid", str(path)], capture_output=True, text=True, check=False)
    found = set(re.findall(r"^UUID: ([0-9A-F-]{36}) \((\w+)\)", done.stdout, re.M))
    if done.returncode != 0 or not found:
        raise Stop(f"{Path(path).name}: no UUID could be read")
    return found


def has_lines(dsym):
    """Whether every architecture of every binary in a dSYM has a table of lines. The UUID alone is in the library too."""
    files = [path for path in (Path(dsym) / "Contents/Resources/DWARF").glob("*") if path.is_file()]
    for path in files:
        done = subprocess.run(["xcrun", "size", "-m", str(path)], capture_output=True, text=True, check=False)
        parts = done.stdout.split("(for architecture ")
        parts = parts[1:] or parts  # a file of one architecture has no such line
        if done.returncode != 0 or not all(re.search(r"Section __debug_line: [1-9]", part) for part in parts):
            return False
    return bool(files)


def main(argv):
    if len(argv) != 2:
        print("usage: dist_symbols.py <target.dSYM> <dSYM>", file=sys.stderr)
        return 2
    try:
        copy(argv[1], argv[0], builder_folders())
        return 0
    except (Stop, OSError) as error:
        print(f"[symbols] NOT copied: {error if isinstance(error, Stop) else type(error).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
