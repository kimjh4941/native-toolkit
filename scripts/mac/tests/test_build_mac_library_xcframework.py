"""The macOS build script refuses what it must refuse before building, and writes project versions only as told.

MacLibraryCApi's loose headers are copied to include/NativeToolkitC next to its
xcframework, after removing what is there. Each case copies the script, the
headers and the two projects' project.pbxproj into a temporary tree and runs
the script there. HeadersGuardTest gives an output that is or holds the headers
and asserts that the script stops before building and that the headers are
still there. ModuleCheckTest gives a module the script does not know
(UnityMacPlugin, removed in 2.0.0), the capi in debug, or a version
that is not the one Common.h declares. ProjectVersionTest runs it with a fake
xcodebuild first on PATH (it says Xcode 26.6 and fails everything else, so the
archive step fails) and reads the two project.pbxproj: --library-version moves
MARKETING_VERSION in both projects together (MP1-21), a release increments the
build number of the projects it builds only, and --keep-project-versions writes
nothing. The real tree is never touched, and nothing is built.

Run: python3 -m unittest discover -s scripts/mac/tests -p test_build_mac_library_xcframework.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
SCRIPT = "scripts/mac/build_mac_library_xcframework.sh"
HEADERS = "mac/MacLibraryCApi/include/NativeToolkitC"
PROJECTS = {"MacLibrary": "mac/MacLibrary/MacLibrary.xcodeproj/project.pbxproj",
            "MacLibraryCApi": "mac/MacLibraryCApi/MacLibraryCApi.xcodeproj/project.pbxproj"}
def declared_version():
    """The version the tree's Common.h declares: the one the script accepts."""
    text = (ROOT / HEADERS / "Common.h").read_text(encoding="utf-8")
    return [int(re.search(rf"^#define NTK_VERSION_{part} (\d+)", text, re.M).group(1)) for part in ("MAJOR", "MINOR", "PATCH")]


VERSION = ".".join(map(str, declared_version()))
OTHER_VERSION = ".".join(map(str, declared_version()[:2] + [declared_version()[2] + 1]))
FAKE_XCODEBUILD = """#!/bin/bash
# A stand-in for xcodebuild: the version, and a failure for everything else (nothing is built).
if [[ "$1" == "-version" ]]; then
  echo "Xcode 26.6"
  echo "Build version 17F113"
  exit 0
fi
echo "fake xcodebuild: $*" >&2
exit 65
"""


class ScriptTreeCase(unittest.TestCase):
    """A temporary tree with the script, the headers and the projects, and the refusal check."""

    def setUp(self):
        self.base = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.base)
        self.tree = self.base / "repo"
        self.make_tree(self.tree)

    @staticmethod
    def make_tree(tree):
        for path in (SCRIPT, "scripts/common/dist_source.py", "scripts/common/test_record.py"):
            (tree / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / path, tree / path)
        shutil.copytree(ROOT / HEADERS, tree / HEADERS)
        for path in PROJECTS.values():
            (tree / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / path, tree / path)

    def run_script(self, tree, *arguments, env=None):
        return subprocess.run(["bash", str(tree / SCRIPT), *arguments], cwd=tree, capture_output=True, text=True,
                              env=env or {**os.environ, "DEVELOPER_DIR": "/nonexistent"})

    def refuses(self, tree, *arguments, message="which is or holds the tree's headers"):
        before = sorted(path.name for path in (tree / HEADERS).iterdir())
        projects = {name: (tree / path).read_bytes() for name, path in PROJECTS.items()}
        finished = self.run_script(tree, *arguments)
        self.assertEqual(1, finished.returncode, finished.stdout + finished.stderr)
        self.assertIn(message, finished.stderr)
        self.assertNotIn("[archive]", finished.stdout)
        self.assertEqual(before, sorted(path.name for path in (tree / HEADERS).iterdir()))
        self.assertTrue(before)
        for name, path in PROJECTS.items():
            self.assertEqual(projects[name], (tree / path).read_bytes(), f"{name}'s project changed")


class HeadersGuardTest(ScriptTreeCase):

    def test_the_capi_folder_as_the_output(self):
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibraryCApi", "--output-dir", str(self.tree / "mac/MacLibraryCApi"))

    def test_a_relative_output(self):
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibrary", "-m", "MacLibraryCApi", "--output-dir", "mac/MacLibraryCApi")

    def test_an_output_inside_the_headers(self):
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibraryCApi", "--output-dir", str(self.tree / HEADERS / "out"))

    def test_an_output_path_next_to_the_headers(self):
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibraryCApi", "-o", str(self.tree / "mac/MacLibraryCApi/x.xcframework"))

    def test_a_symbolic_link_to_the_capi_folder(self):
        link = self.base / "link"
        link.symlink_to(self.tree / "mac/MacLibraryCApi")
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibraryCApi", "--output-dir", str(link))

    def test_dot_dot_through_a_missing_folder(self):
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibraryCApi", "--output-dir",
                     str(self.tree / "mac/missing/../MacLibraryCApi"), message="cannot resolve")

    def test_an_output_that_holds_the_headers(self):
        out = self.base / "out"
        tree = out / "include" / "NativeToolkitC" / "repo"
        self.make_tree(tree)
        self.refuses(tree, "-v", VERSION, "-m", "MacLibraryCApi", "--output-dir", str(out))


class ModuleCheckTest(ScriptTreeCase):
    # Each case also asserts that nothing was archived and that the headers and projects are untouched.

    def test_the_removed_bridge_module(self):
        # UnityMacPlugin was removed in 2.0.0: naming it stops the build instead of building nothing for it.
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibrary", "-m", "UnityMacPlugin",
                     message="Unknown module 'UnityMacPlugin'. Valid modules: MacLibrary, MacLibraryCApi")

    def test_the_capi_in_debug(self):
        self.refuses(self.tree, "-c", "debug", "-v", VERSION, "-m", "MacLibraryCApi", "--output-dir", str(self.base / "out"),
                     message="MacLibraryCApi is built in release only")

    def test_a_version_that_is_not_the_headers(self):
        # The capi's ntk_version() comes from Common.h; a framework of another version would disagree with it.
        self.refuses(self.tree, "-v", OTHER_VERSION, "-m", "MacLibrary", "-m", "MacLibraryCApi", "--output-dir", str(self.base / "out"),
                     message=f"is not the version the tree's Common.h declares ({VERSION})")

    def test_the_capi_with_an_old_xcode(self):
        fake = self.base / "bin"
        fake.mkdir()
        (fake / "xcodebuild").write_text(FAKE_XCODEBUILD.replace("Xcode 26.6", "Xcode 26.3"))
        (fake / "xcodebuild").chmod(0o755)
        env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}", "DEVELOPER_DIR": str(self.base)}
        projects = {name: (self.tree / path).read_bytes() for name, path in PROJECTS.items()}
        finished = self.run_script(self.tree, "-v", VERSION, "-m", "MacLibrary", "-m", "MacLibraryCApi",
                                   "--output-dir", str(self.base / "out"), env=env)
        self.assertEqual(1, finished.returncode, finished.stdout + finished.stderr)
        self.assertIn("MacLibraryCApi needs Xcode 26.4 or later", finished.stderr)
        self.assertNotIn("[archive]", finished.stdout)
        for name, path in PROJECTS.items():
            self.assertEqual(projects[name], (self.tree / path).read_bytes(), f"{name}'s project changed")


class RemovalGuardTest(ScriptTreeCase):
    """Review v1 of TB-9, A-1: the folders the script deletes and replaces are checked by their physical paths
    before anything is written or deleted. Each case also asserts that the sources are still there."""

    SOURCES = ("mac/MacLibrary/MacLibrary.xcodeproj/project.pbxproj", HEADERS + "/Common.h")

    def refuses_removal(self, *arguments, message="this script would delete it"):
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibrary", "-m", "MacLibraryCApi", "--keep-project-versions",
                     *arguments, message=message)
        for fragment in self.SOURCES:
            self.assertTrue((self.tree / fragment).is_file(), fragment)

    def test_the_mac_folder_as_the_build_folder(self):
        # The build root would be mac/MacLibrary: the sources.
        self.refuses_removal("--build-dir", "mac", "--output-dir", str(self.base / "out"))

    def test_the_repository_as_the_build_folder(self):
        # <build-dir>/<module> would be a new folder at the top of the repository, outside dist/ and mac/Build/.
        for folder in (".", str(self.tree)):
            with self.subTest(folder=folder):
                self.refuses_removal("--build-dir", folder, "--output-dir", str(self.base / "out"))

    def test_a_build_folder_that_holds_the_repository(self):
        # <build-dir>/MacLibrary is the folder the repository is in.
        tree = self.base / "MacLibrary" / "repo"
        self.make_tree(tree)
        self.refuses(tree, "-v", VERSION, "-m", "MacLibrary", "--keep-project-versions", "--build-dir", str(self.base),
                     "--output-dir", str(self.base / "out"), message="is or holds the repository or the home folder")
        self.assertTrue((tree / self.SOURCES[0]).is_file())

    def test_a_symbolic_link_to_the_mac_folder(self):
        link = self.base / "build-link"
        link.symlink_to(self.tree / "mac")
        self.refuses_removal("--build-dir", str(link), "--output-dir", str(self.base / "out"))

    def test_dot_dot_into_the_sources(self):
        self.refuses_removal("--build-dir", "mac/Build/../../mac", "--output-dir", str(self.base / "out"),
                             message="cannot resolve")

    def test_a_folder_of_the_repository_outside_dist_and_mac_build(self):
        self.refuses_removal("--build-dir", "scripts", "--output-dir", str(self.base / "out"))

    def test_an_output_folder_in_the_sources(self):
        self.refuses_removal("--output-dir", "mac")

    def test_an_output_that_is_not_an_xcframework(self):
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibrary", "-o", str(self.base / "out"),
                     message="does not end in .xcframework")

    def test_an_output_xcframework_in_the_sources(self):
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibrary", "-o", "mac/MacLibrary/x.xcframework",
                     message="this script would delete it")

    def test_an_existing_output_that_is_not_an_xcframework(self):
        target = self.base / "kept.xcframework"
        target.mkdir()
        (target / "notes.txt").write_text("keep\n")
        self.refuses(self.tree, "-v", VERSION, "-m", "MacLibrary", "-o", str(target), message="is not an xcframework")
        self.assertTrue((target / "notes.txt").is_file())

    def test_a_build_folder_with_files_this_script_did_not_write(self):
        build = self.base / "build"
        (build / "MacLibrary").mkdir(parents=True)
        (build / "MacLibrary" / "notes.txt").write_text("keep\n")
        self.refuses_removal("--build-dir", str(build), "--output-dir", str(self.base / "out"),
                             message="which this script did not write")
        self.assertTrue((build / "MacLibrary" / "notes.txt").is_file())


class ProjectVersionTest(ScriptTreeCase):

    def setUp(self):
        super().setUp()
        fake = self.base / "bin"
        fake.mkdir()
        (fake / "xcodebuild").write_text(FAKE_XCODEBUILD)
        (fake / "xcodebuild").chmod(0o755)
        self.env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}", "DEVELOPER_DIR": str(self.base)}

    def versions(self, name):
        text = (self.tree / PROJECTS[name]).read_text(encoding="utf-8")
        return (sorted(set(re.findall(r"MARKETING_VERSION = ([^;]+);", text))),
                sorted(set(re.findall(r"CURRENT_PROJECT_VERSION = ([^;]+);", text))))

    def run_until_the_archive(self, *arguments):
        finished = self.run_script(self.tree, *arguments, "--output-dir", str(self.base / "out"), env=self.env)
        # The fake xcodebuild fails the archive: the script ends there, after the project step.
        self.assertNotEqual(0, finished.returncode, finished.stdout + finished.stderr)
        self.assertIn("[archive]", finished.stdout, finished.stdout + finished.stderr)
        return finished

    def test_a_version_moves_both_projects_together(self):
        library_build = self.versions("MacLibrary")[1]
        capi_build = self.versions("MacLibraryCApi")[1]
        self.run_until_the_archive("-c", "debug", "-v", "9.8.7", "-m", "MacLibrary")
        self.assertEqual(["9.8.7"], self.versions("MacLibrary")[0])
        self.assertEqual(["9.8.7"], self.versions("MacLibraryCApi")[0])
        # A debug build increments no build number.
        self.assertEqual(library_build, self.versions("MacLibrary")[1])
        self.assertEqual(capi_build, self.versions("MacLibraryCApi")[1])

    def test_a_release_increments_the_build_number_of_what_it_builds(self):
        library_marketing, library_build = self.versions("MacLibrary")
        capi = self.versions("MacLibraryCApi")
        self.assertEqual(1, len(library_build), library_build)
        self.run_until_the_archive("-v", library_marketing[0], "-m", "MacLibrary")
        self.assertEqual([str(int(library_build[0]) + 1)], self.versions("MacLibrary")[1])
        self.assertEqual(capi, self.versions("MacLibraryCApi"))

    def test_a_build_folder_of_an_earlier_run_is_replaced_and_marked(self):
        # What the script writes there (DerivedData, the archive) may be replaced; the new one carries the mark.
        build = self.base / "build"
        (build / "MacLibrary" / "DerivedData").mkdir(parents=True)
        (build / "MacLibrary" / "MacLibrary-macOS.xcarchive").mkdir()
        self.run_until_the_archive("-c", "debug", "-v", VERSION, "-m", "MacLibrary", "--keep-project-versions",
                                   "--build-dir", str(build))
        self.assertTrue((build / "MacLibrary" / ".ntk-xcframework-build-root").is_file())
        self.assertFalse((build / "MacLibrary" / "DerivedData").exists())

    def test_keep_project_versions_writes_nothing(self):
        projects = {name: (self.tree / path).read_bytes() for name, path in PROJECTS.items()}
        self.run_until_the_archive("-v", "9.8.7", "-m", "MacLibrary", "--keep-project-versions")
        for name, path in PROJECTS.items():
            self.assertEqual(projects[name], (self.tree / path).read_bytes(), f"{name}'s project changed")


if __name__ == "__main__":
    unittest.main()
