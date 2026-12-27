#!/usr/bin/env python3
"""Compare the public API with the last release, and say how far the version of each library must go up.

Usage:
    python3 scripts/common/check_api.py [os ...]                  what is in the tree, against the last release
    python3 scripts/common/check_api.py [os ...] --dist <version> dist/<version>/, against the release before it;
                                                                  also that api/<version>/ is what it gives
    python3 scripts/common/check_api.py [os ...] --headers        the C and C++ headers alone, without building: after
                                                                  each change of one
    python3 scripts/common/check_api.py --write <version>         writes api/<version>/ from dist/<version>/

<os>: android, ios, macos (or mac), windows; all of them when none is named.

What it compares with is api/<version>/: the public surface of a release as text (headers and the like), of the
newest version below that has a release tag. A folder without a tag is never compared with: what it removed
would then count as no change.

  breaking   a declaration that is gone or not the same: the major version has to go up.
  added      a new declaration: at least the minor version has to go up.
  removed    also asks for a deprecation that is 6 months old, with a release in between, or for the reason in
             api/<version>/removals.json ({"<os>": {"<name>": "<reason>"}}), for what no mark could announce.

It finds changes of declarations, never of what a function does: the version it asks for is the least one
(agent-rules/coding-rules/common.md, 版と非推奨). What it cannot read is a failure, never "no change".

--headers is for the day a header changes, long before the version goes up: it shows every change, and fails when a
header cannot be read or something went away without a deprecation or a reason. That the version is not enough yet,
or a deprecation not old enough, it only says. The comparison without it is what a release has to pass.

Needs a Mac with Xcode (clang, swift-api-digester) and, for Android, JDK 21. Without --dist or --headers it builds the
libraries of Android, iOS and macOS first.

Exit status is 1 when anything fails.
"""

import argparse
import datetime
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import api_c  # noqa: E402
import api_cpp  # noqa: E402
import api_kotlin  # noqa: E402
import api_swift  # noqa: E402
from api_common import ADDED, BREAKING, REMOVED  # noqa: E402
from c_abi_contract_common import redacted  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OSES = ("android", "ios", "macos", "windows")
VERSION = re.compile(r"^\d+\.\d+\.\d+$")
DEPRECATION_MONTHS = 6
# What a person writes in the folder of a version.
REASONS = "removals.json"


class Failure(Exception):
    """Something that stops the whole run, said in one line."""


class Part:
    """One surface of one OS: its reader, its folder in api/<version>/, and the one that fills such a folder from the
    tree (dist is None) or from dist/<version>/<os>/."""

    def __init__(self, title, reader, kept, collect):
        self.title, self.reader, self.kept, self.collect = title, reader, kept, collect

    @property
    def built(self):
        """Whether the tree has to be built to read it. Headers are read as they are."""
        return self.reader not in (api_c, api_cpp)


def command(arguments, folder, what, environment=None):
    run = subprocess.run([str(part) for part in arguments], cwd=folder, capture_output=True, text=True, check=False, env=environment)
    if run.returncode != 0:
        lines = [line for line in (run.stdout + run.stderr).splitlines() if re.search(r"error|wrong|exception", line, re.I)]
        raise Failure(f"{what} failed: {redacted((lines or ['no error line'])[0].strip())[:200]}")


def headers(tree, shipped):
    def collect(root, dist, into):
        folder = dist / shipped if dist else root / tree
        found = sorted(folder.glob("*.h"))
        if not found:
            raise Failure(f"no header in {folder.relative_to(root)}")
        into.mkdir(parents=True)
        for path in found:
            shutil.copyfile(path, into / path.name)
    return collect


def only(folder, pattern, root):
    found = sorted(folder.glob(pattern))
    if len(found) != 1:
        raise Failure(f"{len(found)} files are {folder.relative_to(root)}/{pattern}, and one has to be")
    return found[0]


def gradle(root, *arguments):
    """Runs Gradle with JDK 21 when this Mac has it, as the build script does."""
    environment = dict(os.environ)
    if sys.platform == "darwin":
        java = subprocess.run(["/usr/libexec/java_home", "-v", "21"], capture_output=True, text=True, check=False)
        if java.returncode == 0:
            environment["JAVA_HOME"] = java.stdout.strip()
    command([root / "android" / "gradlew", "-q", *arguments], root / "android", f"gradlew {arguments[0]}", environment)


def aars(root, dist):
    """The AAR of the library and the one of the C ABI."""
    if dist:
        return {"library": only(dist, "android-native-toolkit-[0-9]*.aar", root), "capi": only(dist, "android-native-toolkit-capi-[0-9]*.aar", root)}
    if root not in BUILT:
        gradle(root, ":android_library:bundleReleaseAar", ":ntk:bundleReleaseAar")
        BUILT.add(root)
    return {"library": only(root / "android/android_library/build/outputs/aar", "*-release.aar", root),
            "capi": only(root / "android/android_library_capi/build/outputs/aar", "*-release.aar", root)}


BUILT = set()


def kotlin(root, dist, into):
    into.mkdir(parents=True)
    arguments = [str(part) for name, aar in aars(root, dist).items() for part in (aar, into / f"{name}.jvm.api", into / f"{name}.source.api")]
    if any(re.search(r"[\s'\"]", argument) for argument in arguments):
        raise Failure("a path has a space or a quote in it, which Gradle would split")
    gradle(root, ":apiDump:run", "--args=" + " ".join(arguments))


def resources(root, dist, into):
    for name, aar in aars(root, dist).items():
        (into / name).mkdir(parents=True)
        with zipfile.ZipFile(aar) as archive:
            for entry in ("R.txt", "AndroidManifest.xml", "META-INF/com/android/build/gradle/aar-metadata.properties"):
                (into / name / Path(entry).name).write_bytes(archive.read(entry))


def framework(module, folder, platform):
    """The text of a Swift framework: its interfaces, its module map and its headers, for every slice it has."""
    def collect(root, dist, into):
        if dist:
            xcframework = only(dist, f"{dist.name}-native-toolkit-[0-9]*.xcframework", root)
            slices = {path.name: path / f"{module}.framework" for path in sorted(xcframework.iterdir()) if path.is_dir()}
        else:
            built = root / "build" / "api-build" / folder
            command(["xcodebuild", "build", "-quiet", "-project", f"{module}.xcodeproj", "-scheme", module, "-configuration", "Release",
                     "-destination", f"generic/platform={platform}", "-derivedDataPath", built,
                     "BUILD_LIBRARY_FOR_DISTRIBUTION=YES", "CODE_SIGNING_ALLOWED=NO"], root / folder / module, f"xcodebuild of {module}")
            products = built / "Build" / "Products" / ("Release" if platform == "macOS" else "Release-iphoneos")
            slices = {"built": products / f"{module}.framework"}
        for name, source in slices.items():
            source = source / "Versions" / "A" if (source / "Versions").is_dir() else source
            for part in ("Headers", "Modules"):
                if not (source / part).is_dir():
                    raise Failure(f"{module}, {name}: no {part}")
                for path in sorted((source / part).rglob("*")):
                    # The text only: next to it a build writes a .swiftmodule in binary, which would be read instead.
                    if path.is_file() and path.suffix in (".h", ".modulemap", ".swiftinterface") and not path.name.endswith(".private.swiftinterface"):
                        copy = into / name / f"{module}.framework" / path.relative_to(source)
                        copy.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(path, copy)
    return collect


C_TITLE = "C"
PARTS = {
    "android": [Part(C_TITLE, api_c, "NativeToolkitC", headers("android/android_library_capi/src/main/cpp/include/NativeToolkitC", "include/NativeToolkitC")),
                Part("Kotlin", api_kotlin, "kotlin", kotlin),
                Part("resources", api_kotlin.Resources, "resources", resources)],
    "ios": [Part(C_TITLE, api_c, "NativeToolkitC", headers("ios/IosLibraryCApi/include/NativeToolkitC", "include/NativeToolkitC")),
            Part("Swift", api_swift, "swift", framework("IosLibrary", "ios", "iOS"))],
    "macos": [Part(C_TITLE, api_c, "NativeToolkitC", headers("mac/MacLibraryCApi/include/NativeToolkitC", "include/NativeToolkitC")),
              Part("Swift", api_swift, "swift", framework("MacLibrary", "mac", "macOS"))],
    "windows": [Part(C_TITLE, api_c, "NativeToolkitC", headers("windows/WindowsLibraryCApi/include/NativeToolkitC", "include/NativeToolkitC")),
                Part("C++", api_cpp, "NativeToolkit", headers("windows/WindowsLibrary/include/NativeToolkit", "include/NativeToolkit"))],
}
# The folder of an OS in dist/<version>/, where it is not the name of the OS.
SHIPPED = {"macos": "mac"}


def number(version):
    return tuple(int(part) for part in version.split("."))


def git(root, *arguments):
    run = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=False)
    if run.returncode != 0:
        raise Failure(f"git {arguments[0]} failed")
    return run.stdout


def released(root):
    """version -> the date of its tag, of every product release this clone knows."""
    found = {}
    for line in git(root, "for-each-ref", "--format=%(refname:short) %(creatordate:short)", "refs/tags").splitlines():
        name, _, date = line.partition(" ")
        if VERSION.match(name):
            found[name] = datetime.date.fromisoformat(date)
    if not found:
        raise Failure("no release tag in this clone; fetch the tags first (git fetch --tags)")
    return found


def kept_versions(root):
    folder = root / "api"
    return sorted((path.name for path in folder.iterdir() if VERSION.match(path.name)), key=number) if folder.is_dir() else []


def base_version(root, tags, below=None):
    """The release to compare with. The newest one below has to be there: an older one would hide what changed since."""
    wanted = max((version for version in tags if below is None or number(version) < number(below)), key=number, default=None)
    if wanted is None:
        raise Failure(f"no release before {below}")
    if wanted not in kept_versions(root):
        raise Failure(f"api/{wanted}/ is not there, and {wanted} is the last release")
    return wanted


def same_as_tag(root, version):
    """What differs between api/<version>/ and the same folder in the tag of that release."""
    recorded = git(root, "ls-tree", "-r", "--name-only", version, "--", f"api/{version}").splitlines()
    if not recorded:
        return []  # 1.15.0 was released before this folder was made
    folder = root / "api" / version
    here = {str(path.relative_to(root)) for path in folder.rglob("*") if path.is_file()}
    problems = [f"{path} is not what the tag has" for path in sorted(here ^ set(recorded))]
    for path in sorted(here & set(recorded)):
        blob = subprocess.run(["git", "-C", str(root), "show", f"{version}:{path}"], capture_output=True, check=False)
        if blob.returncode != 0 or blob.stdout != (root / path).read_bytes():
            problems.append(f"{path} is not what the tag has")
    return problems


def load(path, otherwise):
    if not path.exists():
        return otherwise
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise Failure(f"{path.name} of {path.parent.name} is not JSON") from error


def library_version(folder):
    """The version of the library of an OS, from the C headers in its folder."""
    try:
        text = (folder / "NativeToolkitC" / "Common.h").read_text(encoding="utf-8")
        return ".".join(re.search(rf"^#define NTK_VERSION_{part} (\d+)$", text, re.M).group(1) for part in ("MAJOR", "MINOR", "PATCH"))
    except (OSError, AttributeError) as error:
        raise Failure(f"cannot read the version of the library in the Common.h of {folder.name}") from error


def months_before(day, months):
    index = day.year * 12 + day.month - 1 - months
    year, month = divmod(index, 12)
    last = (datetime.date(year + month // 11, (month + 1) % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return datetime.date(year, month + 1, min(day.day, last))


def marked_since(name, marks):
    """The release that marked name as deprecated, or None. A mark on a class covers its members."""
    owners = [name] + [name[:match.start()] for match in re.finditer(r"::|\.", name)]
    return next((marks[owner] for owner in owners if owner in marks), None)


def removal_problem(name, marks, tags, target, today):
    """Why name may not be removed yet, or None."""
    since = marked_since(name, marks)
    if since is None:
        return f"removed without a deprecation; if no mark could announce it, write why in {REASONS}"
    if since not in tags:
        return f"its deprecation says {since}, which is no release"
    if tags[since] > months_before(today, DEPRECATION_MONTHS):
        return f"deprecated in {since}, on {tags[since]}: less than {DEPRECATION_MONTHS} months ago"
    if not any(number(since) < number(tag) and (target is None or number(tag) < number(target)) for tag in tags):
        return f"deprecated in {since}, and there was no release since"
    return None


def required(level, base):
    major, minor, _ = number(base)
    return {BREAKING: f"{major + 1}.0.0", ADDED: f"{major}.{minor + 1}.0"}.get(level, base)


class Run:
    def __init__(self, root, today=None, headers_only=False):
        self.root, self.today, self.headers_only = Path(root), today or datetime.date.today(), headers_only
        self.failed = False

    def fail(self, text):
        self.failed = True
        print(f"  FAIL {text}")

    def library(self, os_name, base, folder, target, tags):
        """Compares one OS, whose surfaces of today are in folder; gives what it read there, or None."""
        old_folder = self.root / "api" / base
        recorded = load(old_folder / "versions.json", {}).get("os", {}).get(os_name)
        if recorded is None:
            self.fail(f"api/{base}/versions.json does not name {os_name}")
            return None
        before, after = recorded["library"], library_version(folder / os_name)
        print(f"== {os_name}: {before} ({base}) -> {after}")
        marks = load(old_folder / "deprecated.json", {}).get(os_name, {})
        reasons = load(self.root / "api" / target / REASONS, {}).get(os_name, {}) if target else {}
        changes, new_marks, surfaces = [], [], {}
        parts = [part for part in PARTS[os_name] if not (self.headers_only and part.built)]
        for part in parts:
            old, new = part.reader.read(old_folder / os_name / part.kept), part.reader.read(folder / os_name / part.kept)
            # More is a reader that learned to read more since; fewer is a part of the release that went unread.
            if old.count < recorded["declarations"].get(part.title, 0) or part.title not in recorded["declarations"]:
                old.problems.append(f"{old.count} declarations read, and versions.json says {recorded['declarations'].get(part.title)}")
            for when, surface in ((base, old), ("now", new)):
                for problem in surface.problems:
                    self.fail(f"{part.title}, {when}: {problem}")
            if old.problems or new.problems:
                continue
            try:
                found = part.reader.compare(old, new)
            except ValueError as error:
                self.fail(f"{part.title}: {error}")
                continue
            surfaces[part.title] = new
            changes += found
            new_marks += sorted(new.deprecated - old.deprecated)
            count = {level: sum(change.level == level for change in found) for level in (BREAKING, ADDED)}
            print(f"  {part.title}: {old.count} -> {new.count} declarations, {count[BREAKING]} breaking, {count[ADDED]} added")
            unseen = getattr(part.reader, "UNSEEN", None)
            if unseen:
                print(f"    not seen: {unseen}")
        if len(surfaces) < len(parts):
            return None
        for level, title in ((BREAKING, "breaking"), (ADDED, "added"), (None, "note")):
            for change in changes:
                if change.level == level:
                    print(f"    {title}: {change}")
        for name in new_marks:
            print(f"    added: deprecated {name}")
        removed = {change.name for change in changes if change.what == REMOVED}
        for name in sorted(removed):
            if str(reasons.get(name, "")).strip():
                print(f"    reason for {name}: {reasons[name]}")
                continue
            problem = removal_problem(name, marks, tags, target, self.today)
            if problem and self.headers_only and marked_since(name, marks):
                print(f"    not yet: {name}: {problem}")
            elif problem:
                self.fail(f"{name}: {problem}")
        for name in sorted(set(reasons) - removed if not self.headers_only else ()):  # it may be of a part not read
            self.fail(f"{REASONS} names {name}, which is not removed")
        levels = {change.level for change in changes}
        level = BREAKING if BREAKING in levels else ADDED if ADDED in levels or new_marks else None
        least = required(level, before)
        if number(after) < number(least) and self.headers_only:
            print(f"  At the release the version has to be {least} or more; it is {after}")
        elif number(after) < number(least):
            self.fail(f"the version has to be {least} or more, and is {after}")
        else:
            print(f"  OK   the version is enough ({level or 'no change of a declaration'}: {least} or more)")
        return surfaces


def target_of(root, tags):
    """The version being prepared, when its folder is already there (removals.json can come first)."""
    last = max(tags, key=number)
    return next((version for version in reversed(kept_versions(root)) if number(version) > number(last)), None)


def snapshot(root, version, oses, into, headers_only=False):
    """Fills into/<os>/ with the text of every surface: of dist/<version>/, or of the tree when version is None."""
    if version and not (root / "dist" / version).is_dir():
        raise Failure(f"dist/{version}/ is not there")

    def one(os_name):
        for part in (part for part in PARTS[os_name] if not (headers_only and part.built)):
            part.collect(root, root / "dist" / version / SHIPPED.get(os_name, os_name) if version else None, into / os_name / part.kept)
    with ThreadPoolExecutor(len(OSES)) as pool:
        list(pool.map(one, oses))


def describe(root, version, folder, surfaces):
    """What versions.json and deprecated.json of a version say: {file name: text}."""
    tags = released(root)
    before = max((kept for kept in kept_versions(root) if kept in tags and number(kept) < number(version)), key=number, default=None)
    # The first folder has none before it: a person wrote there which release each mark came with.
    old_marks = load(root / "api" / (before or version) / "deprecated.json", {})
    versions, marks = {"product": version, "os": {}}, {}
    for os_name, read in surfaces.items():
        versions["os"][os_name] = {"library": library_version(folder / os_name), "declarations": {title: surface.count for title, surface in read.items()}}
        names = set().union(*(surface.deprecated for surface in read.values()))
        marks[os_name] = {name: old_marks.get(os_name, {}).get(name, version) for name in sorted(names)}
    return {name: json.dumps(content, indent=2, ensure_ascii=False) + "\n" for name, content in (("versions.json", versions), ("deprecated.json", marks))}


def tree_differences(left, right):
    names = [{str(path.relative_to(folder)) for path in folder.rglob("*") if path.is_file()} - {REASONS} for folder in (left, right)]
    return sorted((names[0] ^ names[1]) | {name for name in names[0] & names[1] if not filecmp.cmp(left / name, right / name, shallow=False)})


def write_command(root, version):
    folder = root / "api" / version
    tags = released(root)
    if version in tags and git(root, "ls-tree", "--name-only", version, "--", f"api/{version}/"):
        raise Failure(f"{version} is released with its api/{version}/; it is not written again")
    with tempfile.TemporaryDirectory() as temporary:
        fresh = Path(temporary) / version
        snapshot(root, version, OSES, fresh)
        surfaces = {}
        for os_name in OSES:
            surfaces[os_name] = {part.title: part.reader.read(fresh / os_name / part.kept) for part in PARTS[os_name]}
            for title, surface in surfaces[os_name].items():
                if surface.problems:
                    raise Failure(f"{os_name}, {title}: {surface.problems[0]}")
        for name, text in describe(root, version, fresh, surfaces).items():
            (fresh / name).write_text(text, encoding="utf-8")
        if (folder / REASONS).exists():
            shutil.copyfile(folder / REASONS, fresh / REASONS)
        if folder.exists():
            shutil.rmtree(folder)
        shutil.copytree(fresh, folder)
    print(f"wrote api/{version}/")
    kept = [name for name in kept_versions(root) if name in tags]
    if len(kept) > 2:
        print(f"only the 2 newest releases are needed; these can go: {', '.join('api/' + name + '/' for name in kept[:-2])}")


def compare_command(root, oses, version, today=None, headers_only=False):
    tags = released(root)
    base = base_version(root, tags, version)
    run = Run(root, today, headers_only)
    for problem in same_as_tag(root, base):
        run.fail(problem)
    target = version or target_of(root, tags)
    with tempfile.TemporaryDirectory() as temporary:
        now = Path(temporary) / "now"
        snapshot(root, version, oses, now, headers_only)
        surfaces = {os_name: run.library(os_name, base, now, target, tags) for os_name in oses}
        if version:
            check_written(root, run, version, oses, now, surfaces)
    return not run.failed


def check_written(root, run, version, oses, now, surfaces):
    """api/<version>/ has to be what dist/<version>/ gives; of the OSes named only, when not all are."""
    folder = root / "api" / version
    print(f"== api/{version}/")
    if not (folder / "versions.json").is_file():
        return run.fail(f"it is not there; write it with --write {version}")
    if None in surfaces.values():
        return run.fail("it cannot be compared with what could not be read")
    differences = [f"{os_name}/{name}" for os_name in oses for name in tree_differences(now / os_name, folder / os_name)]
    for name, text in describe(root, version, now, surfaces).items():
        kept, fresh = load(folder / name, {}), json.loads(text)
        if name == "versions.json":
            kept, fresh = kept.get("os", {}), fresh["os"]
        differences += [f"{name}: {os_name}" for os_name in oses if kept.get(os_name) != fresh[os_name]]
    if differences:
        return run.fail(f"it is not what dist/{version}/ gives ({', '.join(differences[:5])}); write it again")
    return print(f"  OK   it is what dist/{version}/ gives")


def main(argv=None, root=ROOT, today=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("os", nargs="*", help=", ".join(OSES))
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--dist", metavar="VERSION")
    action.add_argument("--write", metavar="VERSION")
    action.add_argument("--headers", action="store_true")
    arguments = parser.parse_args(argv)
    oses = ["macos" if name == "mac" else name for name in arguments.os] or list(OSES)
    for name in oses:
        if name not in OSES:
            parser.error(f"no OS {name}; one of {', '.join(OSES)}")
    for version in (arguments.dist, arguments.write):
        if version and not VERSION.match(version):
            parser.error(f"{version} is not a version (1.16.0)")
    if arguments.write and arguments.os:
        parser.error("--write writes every OS")
    try:
        if arguments.write:
            write_command(root, arguments.write)
            return 0
        passed = compare_command(root, oses, arguments.dist, today, arguments.headers)
    except Failure as failure:
        print(f"FAIL {failure}")
        return 1
    print("\nPASS" if passed else "\nFAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
