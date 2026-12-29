#!/usr/bin/env python3
"""Known vulnerabilities of what an app gets with the Android library.

GitHub's Dependabot alerts read the npm and NuGet files of `main`, and nothing of Gradle. This asks OSV (https://osv.dev)
about every component of android_library's releaseRuntimeClasspath, which holds those of android_library_capi too. It sends
their public names and versions and nothing else. The tools of the build (AGP, Dokka) are not in it: no app gets them.

Usage:
    python3 scripts/common/check_vulnerabilities.py

Needs the network and a JDK for Gradle (JAVA_HOME). Exit status is 1 when a component has a known vulnerability, and 2
when that could not be found out.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OSV = "https://api.osv.dev/v1/querybatch"
# A line of Gradle's tree: "+--- group:name:asked", then perhaps " -> chosen" and marks such as "(*)".
LINE = re.compile(r"^[| ]*[+\\]--- (?P<name>[\w.-]+:[\w.-]+)(?P<rest>.*)$")


def components(tree):
    """{(group:name, version)} of the output of `gradlew :module:dependencies`, each at the version Gradle chose."""
    found = set()
    for line in tree.splitlines():
        match = LINE.match(line)
        if not match:
            continue
        rest = re.sub(r" \((?:\*|c|n)\)$", "", match["rest"])
        if rest.endswith("FAILED"):
            raise ValueError(f"Gradle could not resolve it: {line.strip()}")
        version = rest.split(" -> ")[-1].lstrip(":").strip()
        if not re.fullmatch(r"[\w.+-]+", version):
            raise ValueError(f"no version read from: {line.strip()}")
        found.add((match["name"], version))
    return found


def vulnerable(asked, answer):
    """[(name, version, ids)] of OSV's answer, which has one result per question, in the same order."""
    results = answer["results"]
    if len(results) != len(asked):
        raise ValueError(f"{len(results)} answers to {len(asked)} questions")
    return [(name, version, [v["id"] for v in result["vulns"]])
            for (name, version), result in zip(asked, results) if result.get("vulns")]


def run(command, **kwargs):
    done = subprocess.run(command, capture_output=True, text=True, check=False, **kwargs)
    if done.returncode:
        raise ValueError(f"{command[0]} failed: {(done.stderr or done.stdout).strip()[-600:]}")
    return done.stdout


def main():
    try:
        asked = sorted(components(run(["./gradlew", "-q", ":android_library:dependencies", "--configuration",
                                       "releaseRuntimeClasspath"], cwd=ROOT / "android")))
        if not asked:
            raise ValueError("Gradle listed no component")
        question = {"queries": [{"package": {"ecosystem": "Maven", "name": n}, "version": v} for n, v in asked]}
        # curl, for the certificates of the system: a Python from python.org has none until they are installed.
        found = vulnerable(asked, json.loads(run(["curl", "-sS", "--fail", "--max-time", "60", "--data-binary", "@-", OSV],
                                                 input=json.dumps(question))))
    except (ValueError, KeyError, OSError) as error:
        print(f"Error: not checked: {error}", file=sys.stderr)
        return 2
    for name, version, ids in found:
        print(f"FAIL {name} {version}: " + ", ".join(f"https://osv.dev/{i}" for i in ids))
    print(f"{len(asked)} components, {len(found)} with a known vulnerability")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
