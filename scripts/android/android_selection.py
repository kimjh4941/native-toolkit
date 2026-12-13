#!/usr/bin/env python3
"""What scripts/android/test_android.sh runs for one feature, and whether what ran is complete.

  plan [--feature <Name>[,<Name>]] --classes <class> ... --host-state <method> ...
      Stops when the lists of test_android.sh (the sample's classes and the host-state cases) are not exactly the
      tests of the sources: a new class or case would never run. Then prints shell assignments: UI_CLASSES (the
      sample's classes to run), SKIP_SUITES (the GoogleTest suites of the other features), RUN_HOST_STATE, RUN_PROBE
      and RUN_HOST (1 or 0). Which test is of which feature: scripts/common/feature_names.py.

  summary --results <jsonl> --baseline-dir <dir> --model <m> --api <n> --fingerprint <f> [--save]
      [--feature ...] [--filter ...] [--skip-unit] [--include-host] [--no-dist]
      Prints the counts, the failures and the comparison with the baseline. Every baseline test that belongs to this
      run must have run, also in a run of one feature; a device without a baseline is compared by name with the tests
      every other baseline has. The tests of the sources (the sample's and the GoogleTest cases) are compared with
      both: each that belongs to the run must have run, and a baseline test of another feature must still be there.
      The exit status is 1 for a failure, a test that did not run or now skips, a test that is gone, and a test that
      ran although it does not belong to the run.
"""

import argparse
import json
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / folder) for folder in ("android", "common")]
import feature_names as names  # noqa: E402

SUITE_SOURCES = "android/android_library_capi_test/src/main/cpp/tests"
SAMPLE_SOURCES = "android/AndroidLibraryExample/app/src/androidTest/java"
PARTS = ("HostState", "Library", "Probe", "CApi")
SAMPLE = "com.jonghyunkim.android.nativetoolkit.example."
SAMPLE_TEMPLATE = "example.android.ExampleInstrumentedTest"  # a step of its own
LIBRARY = "com.jonghyunkim.nativetoolkit."
HOST_STATE_CLASS = SAMPLE + "NotificationHostStateUiTest"
HOST_PHASE_CLASS = SAMPLE + "HostPhaseTest"  # parts of the host cases, whose results are the Host# ones
GOOGLE_TEST = "capi-startup:com.jonghyunkim.nativetoolkit.capitest.NtkGoogleTest#run[{}]"
PERMISSION_CLASSES = (LIBRARY + "notification.NotificationPermissionRequestTest",
                      LIBRARY + "notification.ExistingPermissionHelperTest")
BASELINE_NAME = "test_android.baseline.{}-{}.json"


class Stop(Exception):
    pass


def features_of(text, table):
    """The features of --feature, or None when it was not given."""
    if text is None:
        return None
    found = text.split(",")
    if [f for f in found if f not in table["features"]]:
        raise Stop(f"--feature takes {', '.join(table['features'])} (several with commas), not {text!r}")
    return sorted(set(found))


def runs_for(owner, features, also=()):
    """Whether a test of [owner] belongs to a run of [features] (None: every feature)."""
    return features is None or any(names.belongs(owner, f, also) for f in features)


def google_tests(root=ROOT):
    """The cases of libntk_test.so as <Suite>.<Case>, from its sources."""
    found = set()
    for path in sorted((root / SUITE_SOURCES).rglob("*.cpp")):
        text = path.read_text(encoding="utf-8")
        found |= {".".join(m) for m in re.findall(r"^\s*TEST(?:_F|_P)?\(\s*(\w+)\s*,\s*(\w+)\s*\)", text, flags=re.M)}
    if not found:
        raise Stop(f"no GoogleTest case under {SUITE_SOURCES}")
    return found


def suites(root=ROOT):
    return sorted({case.split(".")[0] for case in google_tests(root)})


def sample_tests(root=ROOT):
    """{full class name: its test methods} of the sample's instrumented tests, from their sources."""
    found = {}
    for path in sorted((root / SAMPLE_SOURCES).rglob("*.kt")):
        text = path.read_text(encoding="utf-8")
        package = re.search(r"^package ([\w.]+)", text, flags=re.M)
        read = 0
        # A class starts at the head of a line, also behind its annotations.
        for part in re.split(r"(?m)^(?=[^\s/*][^\n]*?(?<!:)\bclass \w|class \w)", text)[1:]:
            name = re.match(r"[^\n]*?(?<!:)\bclass (\w+)", part).group(1)
            methods = re.findall(r"^\s*@Test\b[^\n]*?(?:\n\s*@[^\n]*)*\n?\s*fun (\w+)", part, flags=re.M)
            read += len(methods)
            if methods:
                found[f"{package.group(1) if package else ''}.{name}"] = set(methods)
        # Whatever the reading above missed stops the run: an unread test would never run.
        if read != len(re.findall(r"@(?:[\w.]+\.)?Test\b(?!\w)", re.sub(r"//[^\n]*|/\*.*?\*/", "", text, flags=re.S))):
            raise Stop(f"{path.name}: cannot read every @Test: write `@Test` at the head of a line and `fun` after it, "
                       "in a class at the head of a line")
    if not found:
        raise Stop(f"no test under {SAMPLE_SOURCES}")
    return found


def known_tests(root=ROOT):
    """Every test of the sources that has a result of its own, named as in the results."""
    sample = {f"{name}#{m}" for name, methods in sample_tests(root).items() if name != HOST_PHASE_CLASS for m in methods}
    return sample | {GOOGLE_TEST.format(case) for case in google_tests(root)}


def is_gone(test, known):
    """Whether [known] should have a test of the baseline and does not. The other kinds (unit tests, the library's,
    the cases of the scripts) are in every run or are written in the script."""
    if re.match(r"capi-startup:.*\.NtkGoogleTest#run\[", test) or test.startswith(SAMPLE):
        return test not in known
    return False


def list_problems(classes, host_state, tests):
    """What the lists of test_android.sh lack or have too many of, against [tests] of the sources."""
    problems = []
    wanted = {name: methods for name, methods in tests.items() if name not in (HOST_PHASE_CLASS, SAMPLE_TEMPLATE)}
    cases = wanted.pop(HOST_STATE_CLASS, set())
    for what, listed, there in (("UI_CLASSES", {SAMPLE + c for c in classes}, set(wanted)), ("HOST_STATE_CASES", set(host_state), cases)):
        problems += [f"{t} is in the sources and not in {what} of test_android.sh: it would never run" for t in sorted(there - listed)]
        problems += [f"{t} is in {what} of test_android.sh and not in the sources" for t in sorted(listed - there)]
    return problems


def unnamed_runs(prefix, features, table):
    return any(runs_for(None if not owners else owners[0], features, owners)
               for case, owners in table["unnamed"].items() if case.startswith(prefix))


def make_plan(features, classes, table, all_suites):
    return {
        "UI_CLASSES": [c for c in classes if runs_for(names.feature_of(c, table["features"]), features, also_of(c, table))],
        "SKIP_SUITES": [s for s in all_suites if not runs_for(names.feature_of(s, table["features"]), features)],
        "RUN_HOST_STATE": runs_for(names.feature_of(HOST_STATE_CLASS.split(".")[-1], table["features"]), features),
        "RUN_PROBE": unnamed_runs("Probe#", features, table),
        "RUN_HOST": unnamed_runs("Host#", features, table),
    }


def also_of(name, table):
    """The other features a class touches (test_features.json lists it by class or by test: the class then runs whole)."""
    return {f for test, others in table["also"]["android"].items() if test.split("/")[0] == name for f in others}


def belongs_to_run(test, run, table):
    """Whether a test of the results or of a baseline belongs to this run."""
    features, part = run["features"], run["filter"]
    if test.startswith("unit:"):
        return not part and not run["skip_unit"]
    for prefix, name in (("Host#", None), ("Probe#", "Probe")):
        if test.startswith(prefix):
            if prefix == "Host#" and (not run["include_host"] or part):
                return False
            if part and part != name:
                return False
            # The probe is one block (each case leaves the next one its state): with one of its cases, all run.
            return unnamed_runs(prefix, features, table)
    if test.startswith("capi-"):
        if part and part != "CApi":
            return False
        if test.startswith(("capi-smoke", "capi-dist-selftest")):
            return run["dist"]
        suite = re.search(r"NtkGoogleTest#run\[(\w+)\.", test)
        return runs_for(names.feature_of(suite.group(1), table["features"]) if suite else None, features)
    name = test.split("#")[0]
    if name == HOST_STATE_CLASS:
        return (not part or part == "HostState") and runs_for(names.feature_of(name.split(".")[-1], table["features"]), features)
    if name in PERMISSION_CLASSES:
        return not part or part == "Library"
    if part:
        return False
    if name.startswith(SAMPLE):
        simple = name.split(".")[-1]
        return runs_for(names.feature_of(simple, table["features"]), features, also_of(simple, table))
    return True  # the library's instrumented tests and the sample's template: every run has them


def load_baselines(folder):
    return {p.name: json.loads(p.read_text(encoding="utf-8"))["results"] for p in sorted(Path(folder).glob(BASELINE_NAME.format("*", "*")))}


def compare(results, baselines, own, run, table, save=False, known=None):
    """(lines to print, whether coverage was lost) of the results against the baseline named [own], or against the
    names every other baseline has, and against [known], the tests of the sources."""
    lines = []
    current = {r["test"]: r["result"] for r in results}
    strays = sorted(t for t, result in current.items() if result != "failed" and not belongs_to_run(t, run, table))
    for t in strays:
        lines.append(f"  OUTSIDE {t}: it ran and does not belong to this run")
    if strays:
        lines.append(f"[scope] FAILED: {len(strays)} test(s) ran outside this run: what chooses and what checks disagree")
    unrun = sorted(t for t in (known or set()) - current.keys() if belongs_to_run(t, run, table))
    if unrun:
        lines += [f"  NOT RUN {t}: it is in the sources and belongs to this run" for t in unrun]
        lines.append(f"[scope] FAILED: {len(unrun)} test(s) of the sources did not run")
    wrong = bool(strays or unrun)

    def in_scope(test):
        # A test that is gone counts in every run: it must not wait for a run of its own feature to be missed.
        return belongs_to_run(test, run, table) or (known is not None and is_gone(test, known))

    if own in baselines:
        base = {t: r for t, r in baselines[own].items() if in_scope(t)}
        changed = sorted(t for t in current.keys() & base.keys() if current[t] != base[t])
        added, removed = sorted(current.keys() - baselines[own].keys()), sorted(base.keys() - current.keys())
        lines.append(f"[baseline] {own}: changed={len(changed)}, added={len(added)}, removed={len(removed)}, "
                     f"{len(baselines[own]) - len(base)} of its tests do not belong to this run")
        lines += [f"  CHANGED {t}: {base[t]} -> {current[t]}" for t in changed]
        lines += [f"  ADDED {t}: {current[t]}" for t in added]
        lines += [f"  REMOVED {t}: {base[t]}" for t in removed]
        lost = removed + [t for t in changed if base[t] == "passed" and current[t] == "skipped"]
    elif baselines:
        common = set.intersection(*(set(b) for b in baselines.values()))
        lost = sorted(t for t in common - current.keys() if in_scope(t))
        lines.append(f"[baseline] none for this device; compared by name with {', '.join(baselines)}: not run={len(lost)}")
        lines += [f"  REMOVED {t}" for t in lost]
    elif save:
        lost = []
    else:
        lines.append("[baseline] FAILED: there is no baseline, so a test that did not run would not be seen")
        return lines, True
    if lost and not save:
        lines.append(f"[baseline] FAILED: {len(lost)} test(s) of the baseline did not run or now skip")
    return lines, wrong or (bool(lost) and not save)


def not_run(run, table, results=()):
    """What this run left out, for the reader (scripts/common/test_feature.py repeats it)."""
    lines = [f"{r['test']}: it skips here{': ' + r['message'] if r.get('message') else ''}" for r in results if r["result"] == "skipped"]
    if run["filter"]:
        return [f"everything but {run['filter']} (--filter)", *lines]
    if run["skip_unit"]:
        lines.append("the unit tests (--skip-unit)")
    if not run["dist"]:
        lines.append("the smoke from the Maven repository and the distribution checker's self-test (--with-dist)")
    if not run["include_host"] and unnamed_runs("Host#", run["features"], table):
        lines.append("the cases that update the sample or reboot the device, H-01 to H-04 (--include-host)")
    return lines


def summary(args, table):
    results = [json.loads(line) for line in Path(args.results).read_text(encoding="utf-8").splitlines() if line.strip()]
    run = {"features": features_of(args.feature, table), "filter": args.filter, "skip_unit": args.skip_unit,
           "include_host": args.include_host, "dist": not args.no_dist}
    counts = {}
    for r in results:
        counts[r["result"]] = counts.get(r["result"], 0) + 1
    print(f"[summary] {len(results)} results: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    for r in results:
        if r["result"] == "failed":
            print(f"  FAILED {r['test']}: {r['message']}")
    own = BASELINE_NAME.format(args.model, args.api)
    lines, lost = compare(results, load_baselines(args.baseline_dir), own, run, table, args.save, known_tests())
    print("\n".join(lines))
    for line in not_run(run, table, results):
        print(f"[not run] {line}")
    failed = bool(counts.get("failed")) or lost or not results
    if args.save:
        if failed:
            print("[baseline] not saved: the run has failures")
        else:
            path = Path(args.baseline_dir) / own
            path.write_text(json.dumps({"model": args.model, "api": int(args.api), "fingerprint": args.fingerprint,
                                        "results": dict(sorted((r["test"], r["result"]) for r in results))},
                                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"[baseline] saved {own}")
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    p = actions.add_parser("plan")
    p.add_argument("--feature")
    p.add_argument("--classes", nargs="+", required=True)
    p.add_argument("--host-state", nargs="+", required=True)
    p = actions.add_parser("summary")
    for name in ("results", "baseline-dir", "model", "api", "fingerprint"):
        p.add_argument(f"--{name}", required=True)
    p.add_argument("--feature")
    p.add_argument("--filter", default="", choices=("", *PARTS))
    for name in ("skip-unit", "include-host", "no-dist", "save"):
        p.add_argument(f"--{name}", action="store_true")
    args = parser.parse_args(argv)
    try:
        table = names.load()
        if args.action == "summary":
            return summary(args, table)
        features = features_of(args.feature, table)
        problems = list_problems(args.classes, args.host_state, sample_tests())
        if problems:
            raise Stop("the lists of test_android.sh and the sources differ:\n  " + "\n  ".join(problems))
        plan = make_plan(features, args.classes, table, suites())
    except (Stop, names.TableError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    print(f"UI_CLASSES=({' '.join(shlex.quote(c) for c in plan['UI_CLASSES'])})")
    print(f"SKIP_SUITES={shlex.quote(','.join(plan['SKIP_SUITES']))}")
    for name in ("RUN_HOST_STATE", "RUN_PROBE", "RUN_HOST"):
        print(f"{name}={int(plan[name])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
