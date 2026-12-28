#!/usr/bin/env python3
"""Writes android/gradle/verification-metadata.xml anew: the SHA-256 of every file Gradle downloads for the build of
android/. With it, a dependency, a plugin or a tool of the build that is not what it was stops the build.

  ./scripts/android/update_dependency_checksums.py

Run it after changing a version in android/gradle/libs.versions.toml, of a plugin or of Gradle, and look at what it
says before committing. It takes about fifteen minutes and downloads everything (about 2 GB), into a temporary folder that
it removes: written from the cache of this machine, the file lacks what Gradle had read before, and the build fails on
a machine with an empty cache.

It writes nothing and fails when a file of an unchanged version has another checksum: a published version never changes.

Not covered: android_library_capi_smoke and android_library_kotlin_consumer, builds of their own that only test. The
first record of a version trusts what the repositories serve on that day."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILE = "android/gradle/verification-metadata.xml"
# What the scripts and the site run, between them: a tool that only one of these tasks asks for is found by running it.
TASKS = (":android_library:lintRelease", ":ntk:lintRelease", ":android_library:testDebugUnitTest", ":app:testDebugUnitTest",
         ":ntk:testDebugUnitTest", ":app:assembleDebug", ":app:assembleDebugAndroidTest", ":android_library:assembleDebugAndroidTest",
         ":testShareTarget:assembleDebug", ":releaseProbe:assembleFullRelease", ":android_library_capi_test:assembleAndroidTest",
         ":apiDump:build", ":android_library:dokkaGeneratePublicationHtml",
         ":android_library:publishReleasePublicationToMavenRepository", ":ntk:publishReleasePublicationToMavenRepository")
# What only the measurement of the coverage asks for (scripts/android/test_android.sh --coverage): JaCoCo.
COVERAGE_TASKS = ("-PntkCoverage=true", ":android_library:testDebugUnitTest", ":ntk:testDebugUnitTest",
                  ":android_library:assembleDebugAndroidTest", ":android_library_capi_test:assembleAndroidTest",
                  ":android_library:ntkCoverageReport", ":ntk:ntkCoverageReport")
# The configuration of the file; change it here. Sources and documentation are not run, and Android Studio asks for them
# one by one.
EMPTY = """<?xml version="1.0" encoding="UTF-8"?>
<verification-metadata xmlns="https://schema.gradle.org/dependency-verification" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="https://schema.gradle.org/dependency-verification https://schema.gradle.org/dependency-verification/dependency-verification-1.4.xsd">
   <configuration>
      <verify-metadata>true</verify-metadata>
      <verify-signatures>false</verify-signatures>
      <trusted-artifacts>
         <trust file=".*-javadoc[.]jar" regex="true"/>
         <trust file=".*-sources[.]jar" regex="true"/>
      </trusted-artifacts>
   </configuration>
   <components/>
</verification-metadata>
"""


def checksums(text):
    """(group:name:version, file) -> its SHA-256."""
    found = {}
    for group, name, version, body in re.findall(r'<component group="([^"]*)" name="([^"]*)" version="([^"]*)">(.*?)</component>', text, re.S):
        for file, inside in re.findall(r'<artifact name="([^"]*)">(.*?)</artifact>', body, re.S):
            values = re.findall(r'<sha256 value="([0-9a-f]{64})"', inside)
            if len(values) != 1 or len(re.findall(r"<(?!!--)\w", inside)) != 1:
                raise ValueError(f"{group}:{name}:{version} {file} has not one SHA-256 alone")
            found[f"{group}:{name}:{version}", file] = values[0]
    return found


def compare(before, after):
    """(changed files, added modules, removed modules)."""
    changed = [f"{module} {file}" for module, file in sorted(before.keys() & after.keys()) if before[module, file] != after[module, file]]
    old, new = {module for module, _ in before}, {module for module, _ in after}
    return changed, sorted(new - old), sorted(old - new)


def gradle(home, *arguments):
    environment = {**os.environ, "GRADLE_USER_HOME": str(home)}
    # The second build adds to the file that the first one wrote.
    return any(subprocess.run(["./gradlew", "--no-daemon", "-q", *arguments, *tasks], cwd=ROOT / "android", env=environment).returncode
               for tasks in (TASKS, COVERAGE_TASKS))


def main(argv):
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(argv)
    path = ROOT / FILE
    kept = path.read_text(encoding="utf-8") if path.exists() else None
    home = Path(tempfile.mkdtemp(prefix="ntk-gradle-"))
    done = False
    try:
        path.write_text(EMPTY, encoding="utf-8")
        print("[checksums] building everything with an empty cache (about fifteen minutes)", flush=True)
        if gradle(home, "--rerun-tasks", "--write-verification-metadata", "sha256"):
            print("FAIL the build failed", file=sys.stderr)
            return 1
        written = checksums(path.read_text(encoding="utf-8"))
        changed, added, removed = compare(checksums(kept) if kept else {}, written)
        if changed:
            print("FAIL the same version has another checksum. Find out why before anything else:\n  " + "\n  ".join(changed), file=sys.stderr)
            return 1
        print("[checksums] building again, against the new file", flush=True)
        if not written or gradle(home):
            print("FAIL the build does not pass against the new file", file=sys.stderr)
            return 1
        done = True
        for what, modules in (("added", added), ("removed", removed)):
            print(f"{what}: {len(modules)}" + "".join(f"\n  {module}" for module in (modules if kept else [])))
        print(f"OK   {FILE}: {len(written)} files")
        return 0
    finally:
        if not done:
            path.unlink() if kept is None else path.write_text(kept, encoding="utf-8")
        shutil.rmtree(home, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
