"""The iOS build script refuses an output that would delete the tree's public headers, and an unknown module.

IosLibraryCApi's loose headers are copied to include/NativeToolkitC next to its
xcframework, after removing what is there. Each case copies the script and the
headers into a temporary tree, runs the script there with an output that is or
holds the headers (directly, relatively, through a symbolic link or with ..),
and asserts that it stops before building and that the headers are still there.
ModuleCheckTest does the same with a module name the script does not know
(UnityIosPlugin, removed in 2.0.0), which it must refuse rather than skip.
The real tree is never touched, and nothing is built.

Run: python3 -m unittest discover -s scripts/ios/tests -p test_build_ios_library_xcframework.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
SCRIPT = "scripts/ios/build_ios_library_xcframework.sh"
HEADERS = "ios/IosLibraryCApi/include/NativeToolkitC"


class ScriptTreeCase(unittest.TestCase):
    """A temporary tree with the script and the headers, and the refusal check."""

    def setUp(self):
        self.base = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.base)
        self.tree = self.base / "repo"
        self.make_tree(self.tree)

    @staticmethod
    def make_tree(tree):
        (tree / SCRIPT).parent.mkdir(parents=True)
        shutil.copy(ROOT / SCRIPT, tree / SCRIPT)
        shutil.copytree(ROOT / HEADERS, tree / HEADERS)

    def refuses(self, tree, *arguments, message="which is or holds the tree's headers"):
        before = sorted(path.name for path in (tree / HEADERS).iterdir())
        finished = subprocess.run(["bash", str(tree / SCRIPT), "-v", "2.0.0", *arguments], cwd=tree,
                                  capture_output=True, text=True, env={**os.environ, "DEVELOPER_DIR": "/nonexistent"})
        self.assertEqual(1, finished.returncode, finished.stdout + finished.stderr)
        self.assertIn(message, finished.stderr)
        self.assertNotIn("[archive]", finished.stdout)
        self.assertEqual(before, sorted(path.name for path in (tree / HEADERS).iterdir()))
        self.assertTrue(before)


class HeadersGuardTest(ScriptTreeCase):

    def test_the_capi_folder_as_the_output(self):
        self.refuses(self.tree, "-m", "IosLibraryCApi", "--output-dir", str(self.tree / "ios/IosLibraryCApi"))

    def test_a_relative_output(self):
        self.refuses(self.tree, "-m", "IosLibrary", "-m", "IosLibraryCApi", "--output-dir", "ios/IosLibraryCApi")

    def test_an_output_inside_the_headers(self):
        self.refuses(self.tree, "-m", "IosLibraryCApi", "--output-dir", str(self.tree / HEADERS / "out"))

    def test_an_output_path_next_to_the_headers(self):
        self.refuses(self.tree, "-m", "IosLibraryCApi", "-o", str(self.tree / "ios/IosLibraryCApi/x.xcframework"))

    def test_a_symbolic_link_to_the_capi_folder(self):
        link = self.base / "link"
        link.symlink_to(self.tree / "ios/IosLibraryCApi")
        self.refuses(self.tree, "-m", "IosLibraryCApi", "--output-dir", str(link))

    def test_the_capi_folder_in_another_case(self):
        # bash's pwd -P keeps the case it was given, so only a comparison of the folders themselves stops this.
        other_case = self.tree / "ios/iosLibraryCApi"
        if not other_case.exists():
            self.skipTest("the file system is case-sensitive")
        self.refuses(self.tree, "-m", "IosLibraryCApi", "--output-dir", "ios/iosLibraryCApi")
        self.refuses(self.tree, "-m", "IosLibraryCApi", "--output-dir", str(self.tree / "IOS/IOSLIBRARYCAPI/INCLUDE/NATIVETOOLKITC/out"))

    def test_dot_dot_through_a_missing_folder(self):
        self.refuses(self.tree, "-m", "IosLibraryCApi", "--output-dir", str(self.tree / "ios/missing/../IosLibraryCApi"),
                      message="cannot resolve")

    def test_an_output_that_holds_the_headers(self):
        # The tree under <out>/include/NativeToolkitC: replacing that folder would delete the tree.
        out = self.base / "out"
        tree = out / "include" / "NativeToolkitC" / "repo"
        self.make_tree(tree)
        self.refuses(tree, "-m", "IosLibraryCApi", "--output-dir", str(out))



class ModuleCheckTest(ScriptTreeCase):
    # Each case also asserts that nothing was archived and that the headers are untouched (refuses).

    def test_the_removed_bridge_module(self):
        # UnityIosPlugin was removed in 2.0.0: naming it stops the build instead of building nothing for it.
        self.refuses(self.tree, "-m", "IosLibrary", "-m", "UnityIosPlugin",
                     message="Unknown module 'UnityIosPlugin'. Valid modules: IosLibrary, IosLibraryCApi")


class RemovalGuardTest(ScriptTreeCase):
    """The review v1 of macos-c-abi TB-9, A-1, applied to iOS: what the script deletes and replaces (the archives,
    the xcframeworks, include/NativeToolkitC) is checked by its physical path before anything is written or
    deleted, and an existing one is replaced only when it is what the script makes. Each case also asserts that
    nothing was archived and that the headers are untouched (refuses)."""

    def test_an_output_that_is_not_an_xcframework(self):
        self.refuses(self.tree, "-m", "IosLibrary", "-o", "ios/IosLibrary", message="does not end in .xcframework")

    def test_an_output_xcframework_in_the_sources(self):
        self.refuses(self.tree, "-m", "IosLibrary", "-o", "ios/IosLibrary/x.xcframework",
                     message="this script would delete it")

    def test_an_output_folder_in_the_sources(self):
        self.refuses(self.tree, "-m", "IosLibrary", "--output-dir", "scripts", message="this script would delete it")

    def test_an_output_through_a_link_into_the_sources(self):
        link = self.base / "out-link"
        link.symlink_to(self.tree / "ios")
        self.refuses(self.tree, "-m", "IosLibrary", "-o", str(link / "IosLibrary.xcframework"),
                     message="this script would delete it")

    def test_an_existing_output_that_is_not_an_xcframework(self):
        target = self.base / "kept.xcframework"
        target.mkdir()
        (target / "notes.txt").write_text("keep\n")
        self.refuses(self.tree, "-m", "IosLibrary", "-o", str(target), message="is not one this script made")
        self.assertTrue((target / "notes.txt").is_file())

    def test_the_sources_as_the_build_folder(self):
        # The archives would be ios/IosLibrary/IosLibrary-iOS.xcarchive: inside the sources.
        self.refuses(self.tree, "-m", "IosLibrary", "--output-dir", str(self.base / "out"), "--build-dir", "ios",
                     message="this script would delete it")

    def test_an_existing_archive_that_is_not_one(self):
        archive = self.base / "build" / "IosLibrary" / "IosLibrary-iOS.xcarchive"
        archive.mkdir(parents=True)
        (archive / "notes.txt").write_text("keep\n")
        self.refuses(self.tree, "-m", "IosLibrary", "--output-dir", str(self.base / "out"),
                     "--build-dir", str(self.base / "build"), message="is not one this script made")
        self.assertTrue((archive / "notes.txt").is_file())

    def test_the_folder_of_a_test_run_is_allowed_and_the_one_around_it_is_not(self):
        # test_ios.sh --capi builds the distributable there; from 2026-11-30 to 2026-12-14 this guard refused it.
        script = (ROOT / "scripts/ios/test_ios.sh").read_text(encoding="utf-8")
        self.assertIn('BUILD_ROOT="${IOS_DIR}/IosLibraryExample/build/test_ios"', script)
        self.assertIn('--output-dir "${CAPI_DIST}" --build-dir "${OUT_DIR}/capi-dist-build"', script)
        for folder, message in (("ios/IosLibraryExample/build/test_ios/run", "is not one this script made"),
                                ("ios/IosLibraryExample/build/other", "this script would delete it")):
            archive = self.tree / folder / "IosLibrary" / "IosLibrary-iOS.xcarchive"
            archive.mkdir(parents=True)
            (archive / "notes.txt").write_text("keep\n")
            self.refuses(self.tree, "-m", "IosLibrary", "--output-dir", str(self.base / "out"), "--build-dir", folder,
                         message=message)
            self.assertTrue((archive / "notes.txt").is_file())

    def test_the_dependency_is_guarded_too(self):
        # -m IosLibraryCApi builds IosLibrary first: its archives are checked as well.
        archive = self.base / "build" / "IosLibrary" / "IosLibrary-Simulator.xcarchive"
        archive.mkdir(parents=True)
        self.refuses(self.tree, "-m", "IosLibraryCApi", "--output-dir", str(self.base / "out"),
                     "--build-dir", str(self.base / "build"), message="is not one this script made")


if __name__ == "__main__":
    unittest.main()
