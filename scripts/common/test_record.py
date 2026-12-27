#!/usr/bin/env python3
"""The records of the product's full test runs. The four test scripts write them; check_release.py reads them.

Usage:
    python3 scripts/common/test_record.py status              each run a release needs, and whether it still counts
    python3 scripts/common/test_record.py begin <runner> --run <id> -- <the options the runner was called with>
    python3 scripts/common/test_record.py end <runner> --run <id> [--results <file>] [--count passed=<n>]
                                              [--count skipped=<n>] [--on <where it ran>] -- <the same options>

<runner>: android, ios, mac or windows. <id>: the process of the runner, the same for both, so that of two runs at a time
the one that began last is the one recorded. A person runs only `status`; the runners call the other two.

A release needs the RUNS below. A runner calls `begin` before its first test and `end` after its last line of code that
can fail, so a record without an end is a run that failed or was stopped. When the options are not those of a full run
(--feature, --skip-unit, --baseline and the like), nothing is written.

A record counts while the files the tests depend on are the same: the folder of the OS, the runner's scripts and
baselines, and what these use of scripts/common/. The numbers of the library's version are left out: they are written
again when a distributable is built. The files are compared as git would store them, so a record of the Windows computer
counts here: copy build/test-records/windows*.json from there.

The records are in build/test-records/, which git ignores. They hold no name of a computer, a person or a path.
begin and end never fail a test run: a record that cannot be written is said and then missing.
"""

import argparse
import collections
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = Path("build/test-records")
FORMAT = 1


class Run:
    """One full run. `needs`: the options that make it this run; `may`: those that change nothing about what it says
    (True: the option takes a value). Any other option makes a run that is not a full one."""

    def __init__(self, runner, needs, may, command, must_pass=()):
        self.runner, self.needs, self.may, self.command, self.must_pass = runner, needs, may, command, must_pass


IOS = {"--udid": True}
MAC = {"--vm": True, "--keep-vm-run": False}
RUNS = {
    "android": Run("android", {"--include-host": None}, {"--serial": True, "--hwasan": False},
                   "scripts/android/test_android.sh --serial <emulator> --include-host",
                   ("Host#H-01", "Host#H-02", "Host#H-03", "Host#H-04")),
    "ios": Run("ios", {}, {**IOS, "--name-each-test": False}, "scripts/ios/test_ios.sh --udid <simulator>"),
    "ios-capi": Run("ios", {"--capi": None}, IOS, "scripts/ios/test_ios.sh --udid <simulator> --capi"),
    "ios-capi-ui": Run("ios", {"--capi-ui": None}, IOS, "scripts/ios/test_ios.sh --udid <simulator> --capi-ui"),
    **{f"macos-{vm}{suffix}": Run("mac", {"--where": vm, **option}, {**MAC, **may},
                                  " ".join([f"scripts/mac/test_mac.sh --where {vm}", *option]))
       for vm in ("vm", "vm26")
       for suffix, option, may in (("", {}, {"--name-each-test": False}), ("-capi", {"--capi": None}, {}),
                                   ("-capi-ui", {"--capi-ui": None}, {"--name-each-test": False}))},
    "windows": Run("windows", {}, {"-IncludeDestructive": False}, r"scripts\windows\test_windows.ps1"),
    "windows-asan": Run("windows", {"-Asan": None}, {}, r"scripts\windows\test_windows.ps1 -Asan"),
}
FOLDERS = {"android": ("android", "scripts/android"), "ios": ("ios", "scripts/ios"), "mac": ("mac", "scripts/mac"),
           "windows": ("windows", "scripts/windows")}
# What the runners use of scripts/common/ (tests/test_test_record.py compares it with what they name).
COMMON = ("c_abi_contract_common.py", "c_abi_error_numbers.json", "feature_names.py", "test_features.json")
# In those folders, but no test run depends on it: the self-tests, the manual's examples, the tool of check_api.py, the
# settings of an IDE.
NOT_INPUTS = re.compile(r"^scripts/[a-z]+/tests/|^android/api_dump/|^scripts/[a-z]+/check_manual_c_examples_[a-z]+\.py$|(^|/)\.idea/")

# The numbers of the library's version, and the only files they are left out of.
C_VERSION = (r"^(#define (?:NTK|NATIVETOOLKIT)_VERSION(?:_MAJOR|_MINOR|_PATCH)? +)\S+", )
XCODE_VERSION = (r"^(\s*(?:MARKETING_VERSION|CURRENT_PROJECT_VERSION) = )[^;]+", )
RC_VERSION = (r"^(\s*(?:FILEVERSION|PRODUCTVERSION)\s+)[\d, ]+", r'^(\s*VALUE "(?:FileVersion|ProductVersion)",\s*)"[^"]*"')
VERSIONED = {
    "android/gradle.properties": (r"^(libraryVersion=).*", ),
    "android/android_library_capi/src/main/cpp/include/NativeToolkitC/Common.h": C_VERSION,
    "ios/IosLibrary/IosLibrary.xcodeproj/project.pbxproj": XCODE_VERSION,
    "ios/IosLibraryCApi/IosLibraryCApi.xcodeproj/project.pbxproj": XCODE_VERSION,
    "ios/IosLibraryCApi/include/NativeToolkitC/Common.h": C_VERSION,
    "mac/MacLibrary/MacLibrary.xcodeproj/project.pbxproj": XCODE_VERSION,
    "mac/MacLibraryCApi/MacLibraryCApi.xcodeproj/project.pbxproj": XCODE_VERSION,
    "mac/MacLibraryCApi/include/NativeToolkitC/Common.h": C_VERSION,
    "windows/WindowsLibrary/include/NativeToolkit/BuildStamp.h": C_VERSION,
    "windows/WindowsLibraryCApi/include/NativeToolkitC/Common.h": C_VERSION,
    "windows/WindowsLibraryCApi/WindowsLibraryCApi.rc": RC_VERSION,
}


class Stop(Exception):
    """A record that cannot be written or read, said in one line."""


def run_of(runner, options):
    """The name of the full run these options make, or None."""
    given, rest = {}, list(options)
    known = {name: value for run in RUNS.values() if run.runner == runner for name, value in run.may.items()}
    known.update({name: wanted is not None for run in RUNS.values() if run.runner == runner for name, wanted in run.needs.items()})
    if runner == "windows":  # PowerShell does not mind the case of an option
        rest = [next((name for name in known if name.lower() == option.lower()), option) for option in rest]
    while rest:
        name = rest.pop(0)
        if name not in known or name in given or (known[name] and not rest):
            return None
        given[name] = rest.pop(0) if known[name] else None
    for slot, run in RUNS.items():
        if run.runner == runner and all(name in given and given[name] == value for name, value in run.needs.items()) \
                and set(given) <= set(run.needs) | set(run.may):
            return slot
    return None


def git(root, *arguments, environment=None):
    done = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, check=False, env=environment)
    if done.returncode != 0:
        raise Stop(f"git {arguments[0]} failed: {done.stderr.decode(errors='replace').strip().splitlines()[-1:]}")
    return done.stdout.decode("utf-8", "surrogateescape")


def without_version(path, content):
    """The text of one of VERSIONED without the numbers. A rule that finds nothing is an error: the number moved."""
    text = content.decode("utf-16" if content.startswith(b"\xff\xfe") else "utf-8").replace("\r\n", "\n")
    for rule in VERSIONED[path]:
        text, count = re.subn(rule, r"\1", text, flags=re.MULTILINE)
        if not count:
            raise Stop(f"no version number in {path}, where one has to be")
    return text.encode("utf-8")


def stored(root, wanted, left_out):
    """{path: what git would store of it} for the files of these paths, committed or not, that `left_out` does not match.
    The numbers of the library's version are not part of it. scripts/common/dist_source.py uses this too."""
    root = Path(root)
    wanted = [path for path in wanted if (root / path).exists()]
    if not wanted:  # git would take no path for every path
        return {}
    with tempfile.TemporaryDirectory(prefix="ntk-record-") as scratch:
        # An index and an object folder of its own: what the user staged stays, and nothing is added to the repository.
        environment = {**os.environ, "GIT_INDEX_FILE": str(Path(scratch) / "index"), "GIT_OBJECT_DIRECTORY": scratch}
        real = root / git(root, "rev-parse", "--git-path", "index").strip()
        environment["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = str((root / git(root, "rev-parse", "--git-path", "objects").strip()).resolve())
        if real.exists():
            shutil.copy2(real, environment["GIT_INDEX_FILE"])
        git(root, "-c", "core.safecrlf=false", "add", "-A", "--", *wanted, environment=environment)
        listed = git(root, "ls-files", "-s", "-z", "--", *wanted, environment=environment)
    found = {}
    for line in filter(None, listed.split("\0")):
        about, path = line.split("\t", 1)
        if not left_out.search(path):
            found[path] = about.split()[1]
    for path in VERSIONED:
        if path in found:
            found[path] = hashlib.sha1(without_version(path, (root / path).read_bytes())).hexdigest()
    return found


def inputs(root, runner):
    """What the tests of a runner depend on, as stored() gives it."""
    return stored(root, (*FOLDERS[runner], *(f"scripts/common/{name}" for name in COMMON)), NOT_INPUTS)


def differences(before, now):
    return sorted(path for path in before.keys() | now.keys() if before.get(path) != now.get(path))


def counted(path):
    """How many tests passed, failed and were skipped, from the lines a runner wrote, and the names of those that passed."""
    counts, passed = collections.Counter(), set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        if "result" in entry:
            counts[entry["result"]] += 1
            if entry["result"] == "passed":
                passed.add(entry["test"])
        elif isinstance(entry.get("tests"), int):  # one variant of the macOS C ABI's tests
            counts["passed" if entry["status"] == "PASS" else "failed"] += entry["tests"]
        else:  # one step of the iOS C ABI's checks
            counts[{"PASS": "passed", "SKIP": "skipped"}.get(entry["status"], "failed")] += 1
    return counts, passed


def write(root, slot, record):
    folder = Path(root) / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    scratch = folder / f"{slot}.json.new"
    scratch.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(scratch, folder / f"{slot}.json")


def read(root, slot):
    path = Path(root) / FOLDER / f"{slot}.json"
    if not path.exists():
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        if record["format"] == FORMAT and record["run"] == slot and isinstance(record["inputs"], dict):
            return record
    except (ValueError, KeyError, TypeError):
        pass
    raise Stop(f"{FOLDER}/{slot}.json cannot be read")


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def begin(root, runner, options, process):
    slot = run_of(runner, options)
    if slot is None:
        return "[record] not a full run: nothing is recorded for a release"
    # From here on an older record of this run is gone: what counts is the last run, also when it fails.
    path = Path(root) / FOLDER / f"{slot}.json"
    path.unlink(missing_ok=True)
    write(root, slot, {"format": FORMAT, "run": slot, "process": process, "commit": git(root, "rev-parse", "HEAD").strip(), "began": now(),
                       "ended": None, "inputs": inputs(root, runner)})
    return f"[record] {slot}: begun"


def end(root, runner, options, process, counts, passed, where=""):
    slot = run_of(runner, options)
    if slot is None:
        return "[record] not a full run: nothing is recorded for a release"
    record = read(root, slot)
    if record is None or record["ended"] or record["process"] != process:
        raise Stop(f"{slot}: there is no begin of this run, or another one began after it")
    changed = differences(record["inputs"], inputs(root, runner))
    if changed:
        raise Stop(f"{slot}: {len(changed)} files changed while the tests ran, such as {changed[0]}; it does not count")
    if counts["failed"] or not counts["passed"] or set(counts) - {"passed", "failed", "skipped"}:
        raise Stop(f"{slot}: the results do not say that it passed ({dict(counts)}); it does not count")
    missing = [name for name in RUNS[slot].must_pass if not any(test.startswith(name) for test in passed)]
    if missing:
        raise Stop(f"{slot}: {', '.join(missing)} did not pass; it does not count")
    latest = read(root, slot)  # reading the files took a moment: another run may have begun in it
    if latest is None or latest["process"] != process or latest["ended"]:
        raise Stop(f"{slot}: another run began after this one")
    record.update(ended=now(), passed=counts["passed"], skipped=counts["skipped"], where=where)
    write(root, slot, record)
    return f"[record] {slot}: {counts['passed']} passed, {counts['skipped']} skipped; it counts for a release until its files change"


def state(root, slot, cache=None):
    """(whether the run counts, one line about it)."""
    run = RUNS[slot]
    record = read(root, slot)
    if record is None:
        return False, "no record"
    if not record["ended"]:
        return False, f"begun {record['began']}, and it did not pass or was stopped"
    cache = {} if cache is None else cache
    if run.runner not in cache:
        cache[run.runner] = inputs(root, run.runner)
    changed = differences(record["inputs"], cache[run.runner])
    said = f"{record['passed']} passed, {record['skipped']} skipped, {record['ended'][:10]}, {record['commit'][:8]}"
    if record.get("where"):
        said += f", {record['where']}"
    if changed:
        return False, f"{len(changed)} files changed since ({said}), such as {changed[0]}"
    return True, said


def status(root):
    cache, missing = {}, 0
    for slot, run in RUNS.items():
        try:
            counts, text = state(root, slot, cache)
        except Stop as stop:
            counts, text = False, str(stop)
        missing += not counts
        print(f"{'OK     ' if counts else 'MISSING'} {slot:<16} {text}" + ("" if counts else f"\n{'':25}{run.command}"))
    return 1 if missing else 0


def main(argv=None, root=ROOT):
    argv = list(sys.argv[1:] if argv is None else argv)
    options = argv[argv.index("--") + 1:] if "--" in argv else []
    parser = argparse.ArgumentParser(description="The records of the product's full test runs.")
    parser.add_argument("action", choices=("status", "begin", "end"))
    parser.add_argument("runner", nargs="?", choices=sorted(FOLDERS))
    parser.add_argument("--run", type=int)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--count", action="append", default=[])
    parser.add_argument("--on", default="")
    given = parser.parse_args(argv[:argv.index("--")] if "--" in argv else argv)
    if given.action == "status":
        return status(root)
    if not given.runner or given.run is None:
        parser.error(f"{given.action} needs the runner and --run")
    try:
        if given.action == "begin":
            print(begin(root, given.runner, options, given.run))
            return 0
        counts, passed = counted(given.results) if given.results else (collections.Counter(), set())
        for pair in given.count:
            name, _, value = pair.partition("=")
            counts[name] += int(value)
        print(end(root, given.runner, options, given.run, counts, passed, given.on))
        return 0
    except (Stop, OSError, ValueError, KeyError) as error:
        print(f"[record] NOT recorded: {error if isinstance(error, Stop) else type(error).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
