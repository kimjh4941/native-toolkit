#!/usr/bin/env python3
"""Turn the coverage of one library into two text files: what ran, and the functions that never ran.

Called by the --coverage of scripts/ios/test_ios.sh, scripts/mac/test_mac.sh and scripts/android/test_android.sh. It
reads what the OS's own tool measured (the JSON of `xcrun xccov view --report --json`, or the XML of JaCoCo) and has no
threshold: it says where a test is missing and never fails a run because of a number.

    python3 -I scripts/common/coverage_report.py xccov  --target IosLibrary.framework --name IosLibrary --out <dir> <report.json>
    python3 -I scripts/common/coverage_report.py jacoco --name android_library --out <dir> <report.xml>

It writes <dir>/<name>-files.txt (each file with its lines, the least covered first) and <dir>/<name>-not-run.txt (each
function that never ran, as file:line), and prints the total. What the compiler makes of an argument of Swift (an
implicit closure: a text of a log, a right side of ??) is not in the second list; its lines count in the first.

--also <report.json> (xccov) names the report of other tests that run the same target: a function that ran there is not in
the second list. The lines are of the first report alone, as a report says how many ran and not which.
"""

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


class CoverageError(Exception):
    pass


def shown_path(path):
    """The part of an absolute path from the OS's folder on, so that no name of a user is written."""
    match = re.search(r"/((?:ios|mac)/(?:Ios|Mac)Library.*)$", path)
    return match.group(1) if match else Path(path).name


def read_xccov(text, target):
    """[(file, covered lines, lines, [(line, function)...])] of one target of an xccov report."""
    report = json.loads(text)
    targets = [entry for entry in report.get("targets", []) if entry.get("name") == target]
    if len(targets) != 1:
        names = ", ".join(sorted(entry.get("name", "?") for entry in report.get("targets", []))) or "none"
        raise CoverageError(f"the report has {len(targets)} targets named {target} (it has: {names})")
    files = []
    for entry in targets[0]["files"]:
        never = [(function["lineNumber"], function["name"]) for function in entry.get("functions", [])
                 if function["executionCount"] == 0 and function["executableLines"] > 0
                 and not function["name"].startswith("implicit closure ")]
        files.append((shown_path(entry["path"]), entry["coveredLines"], entry["executableLines"], sorted(never)))
    return files


def counter(element, kind):
    for entry in element.findall("counter"):
        if entry.get("type") == kind:
            return int(entry.get("covered")), int(entry.get("missed"))
    return 0, 0


def read_jacoco(text):
    """The same, of a JaCoCo report. Its functions are those of the classes that the source file holds."""
    # The report names a DTD that is not there to be read; ElementTree does not fetch it.
    root = ET.fromstring(text)
    files = []
    for package in root.iter("package"):
        never = {}
        for clazz in package.findall("class"):
            name = clazz.get("name").rsplit("/", 1)[-1]
            for method in clazz.findall("method"):
                covered, missed = counter(method, "INSTRUCTION")
                if covered == 0 and missed > 0:
                    never.setdefault(clazz.get("sourcefilename"), []).append(
                        (int(method.get("line", "0")), f"{name}.{method.get('name')}"))
        for source in package.findall("sourcefile"):
            covered, missed = counter(source, "LINE")
            files.append((f"{package.get('name')}/{source.get('name')}", covered, covered + missed,
                          sorted(never.get(source.get("name"), []))))
    return files


def without_run(files, others):
    """[files] without the functions that ran in one of [others], reports of the same target."""
    never = set.intersection(*({(entry[0], *function) for entry in other for function in entry[3]} for other in others))
    return [(*entry[:3], [function for function in entry[3] if (entry[0], *function) in never]) for entry in files]


def percent(covered, lines):
    return 100.0 * covered / lines if lines else 100.0


def write(files, name, out, others=False):
    lines = sum(entry[2] for entry in files)
    if not lines:
        # Coverage that was not switched on gives an empty report, which must not look like a result.
        raise CoverageError(f"{name}: the report has no line of code")
    covered = sum(entry[1] for entry in files)
    if not covered:
        raise CoverageError(f"{name}: no line ran, so the coverage was not measured")
    ran = "ran in its own tests" if others else "ran"
    total = f"{name}: {percent(covered, lines):.1f}% of the lines {ran} ({covered} of {lines}, {len(files)} files)"
    notes = ["The lines are of the library's own tests alone. The list of functions counts the C ABI's tests too."] if others else []
    rows = [f"{percent(entry[1], entry[2]):6.1f}%  {entry[1]:5d}/{entry[2]:<5d}  {entry[0]}"
            for entry in sorted(files, key=lambda entry: (percent(entry[1], entry[2]), entry[0]))]
    never = [f"{entry[0]}:{line}  {function}" for entry in sorted(files) for line, function in entry[3]]
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}-files.txt").write_text("\n".join([total, *notes, ""] + rows) + "\n", encoding="utf-8")
    (out / f"{name}-not-run.txt").write_text("\n".join([f"{name}: {len(never)} functions never ran", ""] + never) + "\n",
                                             encoding="utf-8")
    print(f"[coverage] {total}; {len(never)} functions never ran")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("kind", choices=["xccov", "jacoco"])
    parser.add_argument("report", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--target", help="xccov only: the target in the report, such as IosLibrary.framework")
    parser.add_argument("--also", type=Path, action="append", default=[], help="xccov only: a report of other tests of the target")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if (args.kind == "xccov") != bool(args.target):
        parser.error("--target goes with xccov, and xccov needs it")
    if args.also and args.kind != "xccov":
        parser.error("--also goes with xccov")
    try:
        text = args.report.read_text(encoding="utf-8")
        files = read_xccov(text, args.target) if args.kind == "xccov" else read_jacoco(text)
        if args.also:
            files = without_run(files, [read_xccov(path.read_text(encoding="utf-8"), args.target) for path in args.also])
        write(files, args.name, args.out, bool(args.also))
    except (OSError, ValueError, KeyError, ET.ParseError, CoverageError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
