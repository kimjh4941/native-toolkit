#!/usr/bin/env python3
"""Which sources a distributable was built from: SOURCE-HASH.txt in dist/<release>/{android,ios,mac}/.

dist/ is built by hand and committed. A fix that passes every test and never reaches the binaries looks right to every
other check, as long as no public declaration changed. So the build says what it read, and the checkers of the
distributables compare that with the tree.

Usage (the build scripts call it; a person needs none of these):
    python3 scripts/common/dist_source.py begin <os> <folder> <id>    before a build of everything the folder ships
    python3 scripts/common/dist_source.py end <os> <folder> <id>      after it
    python3 scripts/common/dist_source.py drop <os> <folder> <id>     before a build of a part of it, or of a debug build

<os>: android, ios or mac. <folder>: the one that holds the distributable. <id>: the process of the build, so that one
build does not end the record of another. Windows has its own
(scripts/windows/check_windows_dist.py --stamp), which hashes when the build has ended.

begin writes the file as unfinished, so that a build that fails or is stopped leaves nothing that counts. end finishes
it when the same files are still there: a source that was edited during the build may be in it or not. drop takes it
away: part of the folder is then of other sources than the rest.

The file: the hash of the list in it on the first line, then the list, a line for each file: what git would store of it,
and its path. The list is there to name what changed. The numbers of the library's version are left out, as in
test_record.py: the build writes them, and each checker compares them on its own.

Each stops the build when it fails.

What it cannot see: a source that was changed during the build and changed back before its end. A file that is in no
binary (a README next to the sources, a setting of a test target) counts all the same: building again is cheap, and a
list of what does not matter would let something through one day.
"""

import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_record  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
STAMP = "SOURCE-HASH.txt"
UNFINISHED = "unfinished build "
MARK = "written by scripts/common/dist_source.py"
NAME = "source: the distributable was built from the sources in this tree"

# What the builds read. A new file in these folders counts without being named here.
SOURCES = {
    "android": ("android/android_library", "android/android_library_capi", "android/gradle", "android/build.gradle.kts",
                "android/gradle.properties", "android/gradlew", "android/settings.gradle.kts", "scripts/android/build_android_library_aar.sh",
                "LICENSE", "THIRD-PARTY-NOTICES.txt"),
    "ios": ("ios/IosLibrary", "ios/IosLibraryCApi", "scripts/ios/build_ios_library_xcframework.sh", "LICENSE"),
    "mac": ("mac/MacLibrary", "mac/MacLibraryCApi", "scripts/mac/build_mac_library_xcframework.sh", "LICENSE"),
}
# In them, but in no release build: tests, the text of the API references, the settings of one person's IDE.
LEFT_OUT = re.compile(r"^android/android_library(_capi)?/src/(test|androidTest|debug)/|^ios/IosLibrary/IosLibrary(Tests|TestHost)/|"
                      r"^mac/MacLibrary/MacLibraryTests/|^(ios|mac)/.*\.docc/|/xcuserdata/|"
                      r"^[a-z]+/\w+/(Doxyfile|MODULE\.md|\.gitignore)$")
# What git ignores in them and no build reads: outputs, and the files of tools.
IGNORED = re.compile(r"^[a-z]+/\w+/(build|docs|\.cxx|\.gradle|\.kotlin|\.idea|DerivedData)/|/xcuserdata/|/\.DS_Store$")


class Stop(Exception):
    """What is wrong, in one line."""


def sources(root, system):
    try:
        found = test_record.stored(root, SOURCES[system], LEFT_OUT)
        # --directory: a folder that is ignored is one line; walking the outputs of every build takes seconds. It also lists
        # folders next to those asked for.
        listed = test_record.git(root, "ls-files", "-o", "-i", "-z", "--directory", "--exclude-standard", "--", *SOURCES[system])
        ignored = [path for path in sorted(filter(None, listed.split("\0"))) if path.startswith(tuple(f"{folder}/" for folder in SOURCES[system]))
                   and not IGNORED.search(path) and not LEFT_OUT.search(path)]
    except test_record.Stop as stop:
        raise Stop(str(stop)) from None
    if not found:
        raise Stop("none of the files the build reads is there")
    links = [path for path in sorted(found) if (Path(root) / path).is_symlink()]
    if links:
        raise Stop(f"{named(links)}: a link, and what it points at could change unseen")
    if ignored:
        raise Stop(f"{named(ignored)}: git ignores it, and the build may read it; move it, or let git have it")
    return found


def listing(files):
    return "".join(f"{blob} {path}\n" for path, blob in sorted(files.items()))


def write(folder, first, system, files):
    (Path(folder) / STAMP).write_text(f"{first}\n# sha256 of the list below: the {len(files)} files the {system} build read, {MARK}.\n"
                                      f"{listing(files)}", encoding="utf-8")


def read(folder):
    """(the first line, {path: blob}) of a folder's file."""
    try:
        first, _, rest = (Path(folder) / STAMP).read_text(encoding="utf-8").partition("\n")
    except FileNotFoundError:
        raise Stop(f"no {STAMP}: it was built in parts, or before 1.16.0; build all of it again") from None
    except (OSError, UnicodeDecodeError) as error:
        raise Stop(f"{STAMP} cannot be read ({type(error).__name__})") from None
    lines = rest.splitlines()
    if not lines or MARK not in lines[0]:
        raise Stop(f"{STAMP} is not one that scripts/common/dist_source.py wrote")
    files = {}
    for line in lines[1:]:
        blob, _, path = line.partition(" ")
        files[path] = blob
    return first, files


def digest(files):
    return hashlib.sha256(listing(files).encode("utf-8")).hexdigest()


def begin(root, system, folder, build):
    Path(folder).mkdir(parents=True, exist_ok=True)
    drop(folder)
    path = Path(folder) / STAMP
    if path.is_symlink() or path.exists():
        raise Stop(f"there is a {STAMP} that this script did not write")
    files = sources(root, system)
    write(folder, UNFINISHED + build, system, files)
    return f"[source] the build reads {len(files)} files"


def end(root, system, folder, build):
    first, files = read(folder)
    if first != UNFINISHED + build:
        drop(folder)  # the folder now holds what both of them wrote
        raise Stop("there is no begin of this build, or another one began after it")
    changed = test_record.differences(files, sources(root, system))
    if changed:
        drop(folder)
        raise Stop(f"{named(changed)} changed during the build; build it again")
    write(folder, digest(files), system, files)
    return f"[source] {STAMP}: {digest(files)[:12]}, {len(files)} files"


def drop(folder):
    """Takes the file away. One that something else wrote (dist/<release>/windows/ has the same name) is left."""
    path = Path(folder) / STAMP
    if path.is_file() and not path.is_symlink() and MARK in path.read_text(encoding="utf-8", errors="replace"):
        path.unlink()


def named(paths):
    return ", ".join(paths[:3]) + (f" and {len(paths) - 3} more" if len(paths) > 3 else "")


def problem(root, system, folder):
    """What is wrong with a distributable's sources, or "" when they are the tree's."""
    try:
        first, files = read(folder)
        if first.startswith(UNFINISHED):
            return "the build did not end; build it again"
        if first != digest(files):
            return f"{STAMP} was edited: its first line is not the hash of its list"
        changed = test_record.differences(files, sources(root, system))
    except Stop as stop:
        return str(stop)
    return f"changed after the build: {named(changed)}; build it again" if changed else ""


def check(root, system, folder, rep):
    """The check of a checker: rep is the Report of c_abi_contract_common.py."""
    wrong = problem(root, system, folder)
    rep.check(not wrong, NAME, wrong)


def main(argv, root=ROOT):
    if len(argv) != 4 or argv[0] not in ("begin", "end", "drop") or argv[1] not in SOURCES:
        print("usage: dist_source.py begin|end|drop android|ios|mac <folder> <id>", file=sys.stderr)
        return 2
    action, system, folder, build = argv
    try:
        if action == "drop":
            drop(folder)
        else:
            print((begin if action == "begin" else end)(root, system, folder, build))
        return 0
    except (Stop, OSError, UnicodeError) as error:
        print(f"[source] {STAMP} NOT written: {error if isinstance(error, Stop) else type(error).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
