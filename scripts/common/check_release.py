#!/usr/bin/env python3
"""Run every check of a release that a machine can decide, and say in one table what passed.

Usage:
    python3 scripts/common/check_release.py <version>                    all of them, about 10 minutes
    python3 scripts/common/check_release.py <version> --only <name,...>  only those, to look again at one that failed
    python3 scripts/common/check_release.py --list                       their names

<version> is the product's (dist/<version>/). Run it on a Mac with both Xcodes, JDK 21, the Android NDK and Node, after
website/release.json and api/<version>/ are committed (agent-rules/workflows/release/workflow.md, step 3).

  OK        passed
  FAIL      did not pass; the log is in build/release-check/
  MISSING   a test run a release needs has no record, or its files changed since (scripts/common/test_record.py)
  N/A       this release does not need it, and the line says why
  NOTE      something to look at that does not stop a release

The tests of the product need devices, VMs and a Windows computer, so nothing here starts them: it reads the records
their runners wrote. What a person has to look at is in the release workflow, after this table.

Exit status: 0 when every check ran and none is FAIL or MISSING, 1 when one is, 3 when those of --only passed (that is
not a release that passed), 2 for a wrong call. There is no option to leave a check out.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2] / "website/scripts")]
import check_api  # noqa: E402
import set_release  # noqa: E402
import test_record  # noqa: E402
from test_feature import XCODE_C_ABI  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LOGS = Path("build/release-check")
OK, FAIL, MISSING, NOT_NEEDED, NOTE = "OK", "FAIL", "MISSING", "N/A", "NOTE"
STOPS = (FAIL, MISSING)
SIDE_BY_SIDE = 4
# The ASan run is needed when one of these changed since the last release (the release workflow, step 3).
ASAN_SOURCES = ("windows/WindowsLibrary", "windows/WindowsLibraryCApi")


class Release:
    """What every check gets: the tree and the version, and how it runs a command."""

    def __init__(self, root, version):
        self.root, self.version = Path(root), version
        self.records, self.lock = {}, threading.Lock()

    def git(self, *arguments):
        done = subprocess.run(["git", "-C", str(self.root), *arguments], capture_output=True, text=True, check=False)
        if done.returncode != 0:
            raise RuntimeError(f"git {arguments[0]} failed")
        return done.stdout

    def run(self, name, command, environment=None):
        """(OK or FAIL, the last line it wrote). The whole output goes to the log of that name."""
        log = self.root / LOGS / f"{name}.log"
        with log.open("w", encoding="utf-8") as out:
            done = subprocess.run([str(part) for part in command], cwd=self.root, stdin=subprocess.DEVNULL, stdout=out,
                                  stderr=subprocess.STDOUT, check=False, env={**os.environ, **(environment or {})})
        lines = [line.strip() for line in log.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
        failing = [line for line in lines if re.match(r"(?:\W*)(?:FAIL|Error|STOP|❌)", line)]
        if done.returncode:
            said = (failing or lines[-1:] or ["it wrote nothing"])[0]
        else:  # a step that this computer skips on purpose says so in the log; the line is about what passed
            said = ([line for line in lines if not line.startswith("SKIP")] or ["it wrote nothing"])[-1]
        return (OK if done.returncode == 0 else FAIL), said[:160]


# --- The checks ----------------------------------------------------------------------------------------------------


def branch(release, _):
    name = release.git("branch", "--show-current").strip()
    return (OK if re.match(r"(feature|release)/", name) else FAIL), name or "no branch"


def committed(release, _):
    lines = release.git("status", "--porcelain").splitlines()
    return (FAIL if lines else OK), f"{len(lines)} files are not committed, such as {lines[0][3:]}" if lines else "nothing is left"


def site_version(release, _):
    """website/release.json names this release and the libraries of dist/<version>/."""
    written = json.loads((release.root / "website/release.json").read_text(encoding="utf-8"))
    dist = release.root / "dist" / release.version
    there = {name: set_release.library_version(dist, folder, patterns) for name, (folder, *patterns) in set_release.ARTIFACTS.items()}
    if written != {"release": release.version, "lib": there}:
        return FAIL, f"website/release.json is not {release.version} with {there}; run website/scripts/set_release.py"
    return OK, ", ".join(f"{name} {version}" for name, version in there.items())


def script(path, *arguments, xcode=None):
    """A check that is a command: a Python script when path ends in .py. {version} becomes the version."""
    def run(release, name):
        words = [word.format(version=release.version) for word in arguments]
        first = [sys.executable, path] if path.endswith(".py") else [path]
        return release.run(name, first + words, {"DEVELOPER_DIR": xcode} if xcode else None)
    return run


def site(release, name):
    """The site's own check, with the Node its .nvmrc names."""
    wanted = (release.root / "website/.nvmrc").read_text(encoding="utf-8").strip().lstrip("v")
    return release.run(name, ["bash", "-c", f'''cd website
        if [[ "$(node --version 2>/dev/null)" == "v{wanted}" ]]; then npm run check
        else . "${{NVM_DIR:-$HOME/.nvm}}/nvm.sh" --no-use && nvm exec {wanted} npm run check; fi'''])


def record(slot):
    def read(release, _):
        if slot == "windows-asan":
            below = [tag for tag in check_api.released(release.root) if check_api.number(tag) < check_api.number(release.version)]
            last = max(below, key=check_api.number)
            if not release.git("diff", "--name-only", last, "HEAD", "--", *ASAN_SOURCES).strip():
                return NOT_NEEDED, f"the sources of the Windows libraries are those of {last}"
        with release.lock:
            counts, said = test_record.state(release.root, slot, release.records)
        return (OK, said) if counts else (MISSING, f"{said}; run {test_record.RUNS[slot].command}")
    return read


def small_readmes(release, _):
    large = [path for path in sorted((release.root / "artifact").rglob("README.md")) if path.stat().st_size > 20 * 1024]
    return (NOTE, f"over 20 KB: {', '.join(str(path.relative_to(release.root)) for path in large)}") if large else (OK, "none is over 20 KB")


OSES = ("android", "ios", "mac", "windows")
# name: (what it is, the check). In the order of the table; the last group runs alone, as it uses every processor.
CHECKS = {
    "branch": ("the branch is a feature or release branch", branch),
    "committed": ("everything is committed", committed),
    "site-version": ("website/release.json is this release and its libraries", site_version),
    **{f"dist-{name}": (f"dist/<version>/ of {name}", script(f"scripts/{name}/check_{name}_dist.py", "{version}")) for name in OSES},
    "c-android": ("the C ABI of android", script("scripts/android/check_c_abi_contract_android.py")),
    **{f"c-{name}": (f"the C ABI of {name}", script(f"scripts/{name}/check_c_abi_contract_{name}.py", "--require-compile", "--require-complete",
                                                    xcode=XCODE_C_ABI)) for name in ("ios", "mac")},
    "c-windows": ("the C ABI of windows", script("scripts/windows/check_c_abi_contract_windows.py")),
    "c-names": ("the names of the C ABI on the four OSes", script("scripts/common/check_c_names.py")),
    "cpp-windows": ("the C++ API of windows", script("scripts/windows/check_cpp_api_contract.py")),
    "api": ("the versions fit what changed in the public API", script("scripts/common/check_api.py", "--dist", "{version}")),
    **{f"examples-{name}": (f"the C examples of the manual, {name}",
                            script(f"scripts/{name}/check_manual_c_examples_{name}.py", xcode=XCODE_C_ABI)) for name in OSES},
    "manual": ("the source of the site", script("./scripts/common/verify_manual.sh")),
    "site": ("the site builds and its pages hold", site),
    **{f"test-{slot}": (f"the tests of the product, {slot}", record(slot)) for slot in test_record.RUNS},
    "readmes": ("the README files of artifact/ are small", small_readmes),
    "self-tests": ("the self-tests of the scripts", script("./scripts/common/test_scripts.sh")),
}
ALONE = ("self-tests",)


def one(release, name):
    began = time.monotonic()
    try:
        state, said = CHECKS[name][1](release, name)
    except Exception as error:  # whatever it is, a check that could not run did not pass
        state, said = FAIL, f"{type(error).__name__}: {error}".splitlines()[0][:160]
    seconds = round(time.monotonic() - began)
    print(f"[{state}] {name}" + (f" ({seconds} s)" if seconds else ""), flush=True)
    return state, said


def check(root, version, names):
    """{name: (state, line)} of the named checks, in the order of the table."""
    release = Release(root, version)
    (release.root / LOGS).mkdir(parents=True, exist_ok=True)
    results = {}
    with ThreadPoolExecutor(SIDE_BY_SIDE) as pool:
        together = [name for name in names if name not in ALONE]
        results.update(zip(together, pool.map(lambda name: one(release, name), together)))
    results.update({name: one(release, name) for name in names if name in ALONE})
    return {name: results[name] for name in names}


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description="Every check of a release that a machine can decide.")
    parser.add_argument("version", nargs="?")
    parser.add_argument("--only", metavar="NAME,...")
    parser.add_argument("--list", action="store_true")
    given = parser.parse_args(argv)
    if given.list:
        for name, (title, _) in CHECKS.items():
            print(f"{name:<22} {title}")
        return 0
    if not check_api.VERSION.match(given.version or ""):
        parser.error("the version has to be x.y.z")
    names = list(CHECKS)
    if given.only is not None:
        wanted = given.only.split(",")
        unknown = [name for name in wanted if name not in CHECKS]
        if unknown:
            parser.error(f"no check is named {', '.join(unknown) or 'nothing'}; --list names them")
        names = [name for name in CHECKS if name in wanted]
    results = check(root, given.version, names)
    print()
    for name, (state, said) in results.items():
        print(f"{state:<8} {name:<22} {said}")
    stopped = [name for name, (state, _) in results.items() if state in STOPS]
    print()
    if stopped:
        print(f"NOT READY: {len(stopped)} of {len(results)} checks stop the release {given.version}: {', '.join(stopped)}. Logs: {LOGS}/")
        return 1
    if len(results) != len(CHECKS):
        print(f"These passed, and {len(CHECKS) - len(results)} checks did not run: this does not say that {given.version} is ready.")
        return 3
    print(f"All {len(results)} checks passed for {given.version}. A person still looks at the rest of the table in the release workflow, step 3.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
