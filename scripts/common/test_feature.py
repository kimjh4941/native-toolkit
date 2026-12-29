#!/usr/bin/env python3
"""Run the tests of one feature, or of what changed, on every OS it concerns.

Follows artifact/topics/feature-scoped-testing (design v2, 3.3 and 3.4). This file reads what changed, calls each
OS's own test script with --feature, and puts the results together. Which tests a feature has, whether a device
may be used and whether what ran is complete are decided by those scripts.

Usage:
  scripts/common/test_feature.py plan (--feature <Name>[,<Name>] | --changed | --since <commit>)
  scripts/common/test_feature.py run  (--feature <Name>[,<Name>] | --changed | --since <commit>)
      [--ios <simulator>] [--android <adb serial>] [--mac vm|vm26] [--skip <os>]... [--with-dist]

  plan        prints what would run and why. Starts nothing. The default way to look first
  run         the same, then runs it. Every check of the targets comes before the first run
  --changed   what is not committed: staged, not staged, and new files git does not ignore
  --since     the commits since the branch point from <commit>, and what --changed reads
  --ios       a simulator of `xcrun simctl list`; an iPhone is refused (agent-rules/device-testing.md)
  --mac       the macOS 15 VM or the macOS 26 VM, already running. This Mac never runs these tests
  --skip      leaves one OS out; the result says so. An OS that is needed and has neither a target nor --skip
              fails the run: not running something never looks like passing. macOS and Windows have no script for
              the checks of the distributable: when they are needed the run fails until they were done by hand
              and --skip mac-dist or --skip windows-dist says so. Windows does not start the shell scripts among the
              checks (the self-tests, the manual), and only a Mac has the clang that compares the public headers:
              they fail the run there until they were run on a Mac or in CI and --skip sh-checks says so
  --with-dist also the checks of the distributable (smoke). What changed adds them by itself when it can matter

A feature run is not a full run. The end of `run` lists what did not run.
The exit status is 1 when a test, a check, or a needed OS is missing or failed, and 2 for a wrong call.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import feature_names as names  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PRODUCT_OSES = names.OSES
XCODE_C_ABI = "/Applications/Xcode26.6.app/Contents/Developer"
API_CHECK = "scripts/common/check_api.py"
REPRESENTATIVE = "Dialog"  # the shortest feature that goes through every layer: what a changed runner is tried with
# "the rest" of a table that names no feature: every feature of that OS.
ALL = "all"


class Stop(Exception):
    """A wrong call, or something this tool has no rule for."""


# --- What changed -------------------------------------------------------------------------------------------------


def git(root, *args):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if done.returncode != 0:
        raise Stop(f"git {' '.join(args)}: {done.stderr.decode(errors='replace').strip()}")
    return done.stdout


def nul_paths(raw):
    return [p.decode("utf-8", "surrogateescape") for p in raw.split(b"\0") if p]


def changed_paths(root, since=None):
    """Every path that differs: from HEAD, or from the branch point with [since]; with the new files git does not
    ignore. --no-renames: a renamed file is its old path and its new one, and both count."""
    base = "HEAD"
    if since is not None:
        base = git(root, "merge-base", since, "HEAD").decode().strip()
    found = set(nul_paths(git(root, "diff", "--name-only", "--no-renames", "-z", base, "--")))
    # Staged and then put back in the working tree: the index still differs.
    found |= set(nul_paths(git(root, "diff", "--name-only", "--no-renames", "-z", "--cached", base, "--")))
    found |= set(nul_paths(git(root, "ls-files", "--others", "--exclude-standard", "-z")))
    return sorted(found)


# --- What a path needs ----------------------------------------------------------------------------------------------


class Plan:
    """features: per OS, {feature or ALL: [why]}. dist: the OSes whose distributable is checked too, with why.
    checks: commands that need no device, {command: [why]}."""

    def __init__(self):
        self.features, self.dist, self.checks, self.nothing = {}, {}, {}, []

    def feature(self, os_name, feature, why):
        self.features.setdefault(os_name, {}).setdefault(feature or ALL, []).append(why)

    def check(self, command, why):
        self.checks.setdefault(tuple(command), []).append(why)

    def wanted(self, os_name):
        """None for every feature, else the features in order."""
        found = self.features.get(os_name, {})
        return None if ALL in found else sorted(found)


def self_tests(*which):
    return ("scripts/common/test_scripts.sh", *which)


def contract_checks(os_name):
    yield ("python3", f"scripts/{os_name}/check_c_abi_contract_{os_name}.py")
    if os_name == "windows":
        yield ("python3", "scripts/windows/check_cpp_api_contract.py")


def add_path(plan, path, table):
    """Adds what [path] needs; a path no rule covers stops, so that a new folder gets a rule."""
    rules, scripts = table["paths"], table["scripts"]
    top = path.split("/")[0]
    known = False

    for pattern in names.matching(path, rules["contract"]):
        known = True
        for os_name in rules["contract"][pattern]:
            for command in contract_checks(os_name):
                plan.check(command, path)
        plan.check(("python3", "scripts/common/check_c_names.py"), path)
        plan.check(self_tests(*rules["contract"][pattern]), path)
    for pattern in names.matching(path, rules["api_headers"]):
        plan.check(("python3", API_CHECK, "--headers", rules["api_headers"][pattern]), path)
    for pattern in names.matching(path, rules["also_read_by"]):  # the contract of another OS compares its copy with it
        for command in contract_checks(rules["also_read_by"][pattern]):
            plan.check(command, path)
    if names.matching(path, rules["site"]):
        plan.check(("scripts/common/verify_manual.sh",), path)
        plan.check(self_tests("website"), path)
        known = True

    if top == "scripts" and "/" in path:
        add_script(plan, path, scripts)
        return
    if top == "dist":
        parts = path.split("/")
        if len(parts) > 3 and parts[2] in PRODUCT_OSES:
            plan.check(("python3", f"scripts/{parts[2]}/check_{parts[2]}_dist.py", parts[1]), path)
            return
    if names.matching(path, rules["nothing"]):
        if not known:
            plan.nothing.append(path)
        return
    if known and top not in PRODUCT_OSES:
        return
    if path in rules["export_lists"]:
        os_name = rules["export_lists"][path]
        plan.dist.setdefault(os_name, []).append(path)
        # It changes with every new function, whose feature the source beside it names: the list itself needs one
        # feature, the contract and the distributable.
        plan.feature(os_name, REPRESENTATIVE, f"{path} (what the library exports)")
        for command in contract_checks(os_name):
            plan.check(command, path)
        return
    if top in PRODUCT_OSES and "/" in path:
        # The contract reads the headers against the sources behind them and the tests of the C ABI, and takes seconds.
        for command in contract_checks(top):
            plan.check(command, path)
        plan.feature(top, names.feature_of_path(path, table), path)
        if names.matching(path, rules["dist_layer"][top]):
            plan.dist.setdefault(top, []).append(path)
        return
    raise Stop(f"no rule for {path}: add one to scripts/common/test_features.json, under paths")


def add_script(plan, path, scripts):
    folder = path.split("/")[1]
    if folder == "common":
        plan.check(self_tests(), path)
        if path in scripts["runners"]["common"]:
            for os_name in PRODUCT_OSES:
                plan.feature(os_name, REPRESENTATIVE, f"{path} (it chooses, runs or judges tests)")
        return
    if folder not in PRODUCT_OSES:
        if path == "scripts/README.md":
            plan.nothing.append(path)
            return
        raise Stop(f"no rule for {path}: scripts/ has one folder per OS and common/")
    users = [folder, *scripts["also_used_by"].get(path, [])]
    plan.check(self_tests(*users), path)
    for os_name in PRODUCT_OSES:
        if path in scripts["runners"][os_name]:
            plan.feature(os_name, REPRESENTATIVE, f"{path} (it chooses, runs or judges tests)")
        if names.matching(path, scripts["dist"][os_name]):
            for user in users:
                plan.feature(user, REPRESENTATIVE, f"{path} (it makes or checks the distributable)")
                plan.dist.setdefault(user, []).append(path)


def plan_for(table, features=None, paths=None, with_dist=False):
    plan = Plan()
    if features is not None:
        unknown = [f for f in features if f not in table["features"]]
        if unknown or not features:
            raise Stop(f"--feature takes {', '.join(table['features'])}; given: {', '.join(features) or 'nothing'}")
        for os_name in PRODUCT_OSES:
            for feature in features:
                plan.feature(os_name, feature, "--feature")
    for path in paths or []:
        add_path(plan, path, table)
    if self_tests() in plan.checks:  # every self-test: the ones per OS would run twice
        for command in [c for c in plan.checks if c[:1] == self_tests() and c != self_tests()]:
            plan.checks[self_tests()] += plan.checks.pop(command)
    if with_dist:
        for os_name in plan.features:
            plan.dist.setdefault(os_name, []).append("--with-dist")
    return plan


# --- The commands of an OS ------------------------------------------------------------------------------------------


def commands_for(os_name, wanted, dist, target):
    """(label, environment, command) of each run. [wanted] is a list of features, or None for all of them."""
    feature = [] if wanted is None else ["--feature", ",".join(wanted)]
    extra = ["--with-dist"] if dist and wanted is not None else []
    if os_name == "android":
        return [("everything", {}, ["scripts/android/test_android.sh", "--serial", target, *feature, *extra])]
    if os_name == "ios":
        script, c_abi = ["scripts/ios/test_ios.sh", "--udid", target], {"DEVELOPER_DIR": XCODE_C_ABI}
        return [("unit tests and the sample's UI", {}, [*script, *feature]),
                ("the C ABI", c_abi, [*script, "--capi", *feature, *extra]),
                ("the C ABI's UI", c_abi, [*script, "--capi-ui", *feature])]
    if os_name == "mac":
        script = ["scripts/mac/test_mac.sh", "--where", target]
        return [("unit tests and the sample's UI", {}, [*script, *feature]),
                ("the C ABI", {}, [*script, "--capi"]), ("the C ABI's UI", {}, [*script, "--capi-ui"])]
    command = ["powershell", "-File", r"scripts\windows\test_windows.ps1"]
    return [("everything", {}, [*command, *(["-Feature", ",".join(wanted)] if wanted is not None else [])])]


# The OSes whose test script has no step for the distributable: what to do by hand when it matters. The run fails
# until it is left out on purpose with --skip <os>-dist.
DIST_BY_HAND = {
    "mac": "the distributable: build it with scripts/mac/build_mac_library_xcframework.sh into a folder outside dist/, "
           "then scripts/mac/check_mac_dist.py and scripts/mac/run_mac_capi_smoke.sh",
    "windows": "the distributable: build it with scripts/windows/build_windows_library_dll.ps1 -Package, then "
               "scripts/windows/check_windows_dist.py",
}

PLACEHOLDER = {"android": "<adb serial>", "ios": "<simulator>", "mac": "vm", "windows": ""}


def shown(env, command):
    words = [f"{k}={v}" for k, v in env.items()] + [w if re.fullmatch(r"[\w./:,=<>\\ -]+", w) else repr(w) for w in command]
    return " ".join(words)


def why(reasons, limit=3):
    unique = list(dict.fromkeys(reasons))
    return ", ".join(unique[:limit]) + (f" and {len(unique) - limit} more" if len(unique) > limit else "")


def print_plan(plan, targets, skipped):
    for os_name in PRODUCT_OSES:
        if os_name not in plan.features:
            continue
        wanted = plan.wanted(os_name)
        print(f"[{os_name}] {'every feature' if wanted is None else ', '.join(wanted)}"
              + (" and the distributable" if os_name in plan.dist and wanted is not None else "")
              + (" (--skip: will not run)" if os_name in skipped else ""))
        for feature, reasons in sorted(plan.features[os_name].items()):
            print(f"    {feature}: {why(reasons)}")
        if os_name in plan.dist:
            print(f"    distributable: {why(plan.dist[os_name])}")
            if os_name in DIST_BY_HAND:
                print(f"    by hand, then --skip {os_name}-dist: {DIST_BY_HAND[os_name]}")
        for label, env, command in commands_for(os_name, wanted, os_name in plan.dist, targets.get(os_name) or PLACEHOLDER[os_name]):
            print(f"  {label}\n    $ {shown(env, command)}")
    for command, reasons in plan.checks.items():
        print(f"[check] $ {shown({}, command)}\n    {why(reasons)}")
        if why_not(command):
            print(f"    {why_not(command)}, then --skip sh-checks")
    if plan.nothing:
        print(f"[nothing] {len(plan.nothing)} changed file(s) no test reads: {why(plan.nothing)}")
    if not plan.features and not plan.checks:
        print("Nothing to run.")


# --- Running ----------------------------------------------------------------------------------------------------------


def target_problems(targets, call=subprocess.run):
    """What is wrong with the targets, found without starting anything on them."""
    problems = []

    def output(command):
        try:
            return call(command, capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired) as error:
            return subprocess.CompletedProcess(command, 127, "", str(error))

    if targets.get("ios"):
        listed = output(["xcrun", "simctl", "list", "-j", "devices"])
        try:
            known = {d["udid"] for group in json.loads(listed.stdout)["devices"].values() for d in group}
        except (ValueError, KeyError, TypeError):
            known = None
        if listed.returncode != 0 or known is None:
            problems.append("ios: cannot list the simulators")
        elif targets["ios"] not in known:
            problems.append(f"ios: {targets['ios']} is not a simulator. An iPhone is never run from here "
                            "(agent-rules/device-testing.md): use scripts/ios/test_ios.sh --dry-run and ask its user")
        open_app = output(["pgrep", "-x", "Simulator|DeviceHub"]).returncode
        if open_app == 0:
            problems.append("ios: Simulator.app or Device Hub is open and would share the Mac's clipboard; close it and run again")
        elif open_app != 1:
            problems.append(f"ios: pgrep failed (status {open_app}); cannot tell whether Simulator.app or Device Hub is open")
    if targets.get("android"):
        adb = os.path.join(os.environ.get("ANDROID_HOME", os.path.expanduser("~/Library/Android/sdk")), "platform-tools", "adb")
        state = output([adb, "-s", targets["android"], "get-state"])
        if state.returncode != 0 or state.stdout.strip() != "device":
            problems.append(f"android: {targets['android']} is not connected")
    if targets.get("mac"):
        vm = {"vm": "ntk-macos-15-new", "vm26": "ntk-macos-26-7"}[targets["mac"]]
        listed = output(["tart", "list", "--format", "json"])
        try:
            running = {v["Name"] for v in json.loads(listed.stdout) if v.get("State") == "running"}
        except (ValueError, KeyError, TypeError):
            running = None
        if listed.returncode != 0 or running is None:
            problems.append("mac: cannot list the VMs of tart")
        elif vm not in running:
            problems.append(f"mac: the VM {vm} is not running; start it and run again (it is never started from here)")
    return problems


# The plan writes its commands as macOS and Linux start them. Windows has no python3 (or only the alias that opens
# the Microsoft Store), and does not start a shell script.
NO_SHELL = "not run: Windows does not start a shell script; run it on a Mac or in CI"
NO_XCODE = "not run: it reads the headers with the clang of Xcode; run it on a Mac"


def why_not(command, platform=sys.platform):
    """Why this OS cannot start the command, or None."""
    if platform != "darwin" and API_CHECK in command:
        return NO_XCODE
    return NO_SHELL if platform == "win32" and command[0].endswith(".sh") else None


def launched(command, platform=sys.platform):
    """The command as this OS starts it, or None when this OS cannot start it."""
    if why_not(command, platform):
        return None
    return [sys.executable, *command[1:]] if command[0] == "python3" else list(command)


def run_logged(env, command, log):
    """Runs one command, showing and keeping its output; its exit status."""
    with open(log, "wb") as out:
        try:
            process = subprocess.Popen(command, cwd=ROOT, env={**os.environ, **env}, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        except OSError as error:  # the rest still runs
            print(f"cannot start it: {error}")
            return 127
        for line in process.stdout:
            out.write(line)
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()
        return process.wait()


def left_out(log):
    """The `[not run]` lines a script wrote about itself."""
    return [line[len("[not run] "):].strip() for line in Path(log).read_text("utf-8", "replace").splitlines()
            if line.startswith("[not run] ")]


def execute(plan, targets, skipped, out, run=run_logged, platform=sys.platform):
    """Runs everything, one failure not stopping the rest; prints the table; True when nothing failed or is missing."""
    rows, missing = [], []
    steps = [("check", shown({}, c), {}, list(c)) for c in plan.checks]
    for os_name in PRODUCT_OSES:
        if os_name not in plan.features:
            continue
        if os_name in skipped:
            rows.append((os_name, "everything", "left out (--skip)"))
            missing.append(f"{os_name}: everything (--skip)")
        elif not targets.get(os_name):
            rows.append((os_name, "everything", "NOT RUN: no target" + (
                " (Windows runs on a Windows PC: the command is above)" if os_name == "windows" else "")))
            missing.append(f"{os_name}: everything (no target)")
        else:
            wanted = plan.wanted(os_name)
            steps += [(os_name, label, env, command)
                      for label, env, command in commands_for(os_name, wanted, os_name in plan.dist, targets[os_name])]
            if wanted is not None:
                missing.append(f"{os_name}: the tests of the other features")
            if os_name in plan.dist and os_name in DIST_BY_HAND:
                missing.append(f"{os_name}: {DIST_BY_HAND[os_name]}")
                rows.append((os_name, "the distributable", f"left out (--skip {os_name}-dist)" if f"{os_name}-dist" in skipped
                             else f"NOT RUN: by hand (below), then --skip {os_name}-dist"))
    out.mkdir(parents=True, exist_ok=True)
    for number, (os_name, label, env, command) in enumerate(steps, 1):
        log = out / f"{number:02d}-{os_name}.log"
        reason, command = why_not(command, platform), launched(command, platform)
        if command is None:
            # Not running it never looks like passing: it fails the run until --skip sh-checks says it was run
            # elsewhere, as the distributable of macOS and Windows does.
            print(f"\n=== {number}/{len(steps)} {os_name}: {label}\n    {reason}", flush=True)
            # --skip sh-checks excuses the checks only: an OS's own tests left out are --skip <os>, which says so.
            excused = os_name == "check" and "sh-checks" in skipped
            rows.append((os_name, label, "left out (--skip sh-checks)" if excused
                         else f"NOT RUN: {reason[len('not run: '):]}, then --skip "
                              + ("sh-checks" if os_name == "check" else os_name)))
            missing.append(f"{os_name}: {label} ({reason[len('not run: '):]})")
            continue
        print(f"\n=== {number}/{len(steps)} {os_name}: {label}\n    $ {shown(env, command)}", flush=True)
        started = time.monotonic()
        status = run(env, command, log)
        minutes = (time.monotonic() - started) / 60
        rows.append((os_name, label, f"{'passed' if status == 0 else f'FAILED ({status})'}, {minutes:.1f} min, {log}"))
        missing += [f"{os_name}: {line}" for line in left_out(log)]
    print("\n=== Result")
    for os_name, label, result in rows:
        print(f"  {os_name:8} {label}: {result}")
    if missing:
        print("This was not a full run. Not run:")
        for line in dict.fromkeys(missing):
            print(f"  {line}")
    return not any(result.startswith(("FAILED", "NOT RUN")) for _, _, result in rows)


def parse(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    parser.add_argument("action", choices=("plan", "run"))
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--feature")
    what.add_argument("--changed", action="store_true")
    what.add_argument("--since", metavar="COMMIT")
    parser.add_argument("--ios", metavar="SIMULATOR")
    parser.add_argument("--android", metavar="SERIAL")
    parser.add_argument("--mac", choices=("vm", "vm26"))
    parser.add_argument("--skip", action="append", default=[],
                        choices=(*PRODUCT_OSES, *(f"{o}-dist" for o in DIST_BY_HAND), "sh-checks"))
    parser.add_argument("--with-dist", action="store_true")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse(argv)
    try:
        table = names.load()
        features = paths = None
        if args.feature is not None:
            features = [f for f in args.feature.split(",") if f]
        else:
            paths = changed_paths(ROOT, args.since)
        plan = plan_for(table, features, paths, args.with_dist)
    except (Stop, names.TableError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    targets = {"ios": args.ios, "android": args.android, "mac": args.mac}
    targets = {o: t for o, t in targets.items() if o in plan.features and o not in args.skip}
    if sys.platform == "win32":
        targets["windows"] = "this PC"
    print_plan(plan, targets, args.skip)
    if args.action == "plan":
        return 0
    problems = target_problems(targets)
    if problems:
        print("Error: nothing was started.\n  " + "\n  ".join(problems), file=sys.stderr)
        return 2
    out = ROOT / "build" / "test_feature" / time.strftime("%Y%m%d-%H%M%S")
    return 0 if execute(plan, targets, args.skip, out) else 1


if __name__ == "__main__":
    sys.exit(main())
