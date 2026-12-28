"""Self-tests of scripts/common/dist_source.py: what a build reads, when its record is written, and when it no longer
fits the tree. The build scripts run with stand-ins for xcodebuild and Gradle; nothing is built."""

import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/common"))
import dist_source as source  # noqa: E402

BUILD = {"android": "scripts/android/build_android_library_aar.sh", "ios": "scripts/ios/build_ios_library_xcframework.sh",
         "mac": "scripts/mac/build_mac_library_xcframework.sh"}
COMMON_H = "#define NTK_VERSION_MAJOR 1\n#define NTK_VERSION 0x010000\n"


class RealTree(unittest.TestCase):
    MAIN = {"android": ("android/android_library/src/main/", "android/android_library_capi/src/main/"),
            "ios": ("ios/IosLibrary/IosLibrary/", "ios/IosLibraryCApi/IosLibraryCApi/", "ios/IosLibraryCApi/include/"),
            "mac": ("mac/MacLibrary/MacLibrary/", "mac/MacLibraryCApi/MacLibraryCApi/", "mac/MacLibraryCApi/include/")}

    def test_every_source_of_the_libraries_is_one(self):
        for system, folders in self.MAIN.items():
            found = source.sources(ROOT, system)
            for folder in folders:
                with self.subTest(folder):
                    listed = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--", folder], capture_output=True, text=True, check=True)
                    missing = {path for path in listed.stdout.splitlines() if (ROOT / path).exists()} - set(found)
                    self.assertTrue(listed.stdout)
                    self.assertFalse([path for path in missing if ".docc/" not in path])

    def test_no_test_and_nobodys_settings_are_one(self):
        for system in source.SOURCES:
            for path in source.sources(ROOT, system):
                self.assertNotRegex(path, r"Tests?/|/src/(test|androidTest)/|xcuserdata|TestHost")

    def test_the_projects_and_the_build_script_are(self):
        for system, script in BUILD.items():
            found = source.sources(ROOT, system)
            self.assertIn(script, found)
            self.assertEqual(sum(path.endswith((".pbxproj", "/build.gradle.kts")) for path in found), 3 if system == "android" else 2)

    def test_the_libraries_name_no_source_elsewhere(self):
        """A build file that takes a source from another folder makes that folder one of SOURCES."""
        gradle = [ROOT / "android/build.gradle.kts", *(ROOT / "android").glob("android_library*/build.gradle.kts"), ROOT / "android/android_library_capi/src/main/cpp/CMakeLists.txt"]
        known = source.sources(ROOT, "android")
        for path in gradle:
            if path.parent.name in ("android", "android_library", "android_library_capi", "cpp"):
                # What it names in full and is one of them already: the licence texts, the script for the coverage.
                text = re.sub(r'rootProject\.file\("([^"]+)"\)', lambda found: "" if os.path.normpath(f"android/{found[1]}") in known else found[0],
                              path.read_text(encoding="utf-8"))
                self.assertNotRegex(text, r"\.\./|srcDir|rootDir|(rootProject|project\(.*\))\.(file|projectDir)|fileTree", path.name)
        for system in ("ios", "mac"):
            for path in (ROOT / system).glob("*Library*/*Library*.xcodeproj/project.pbxproj"):
                if path.parts[-3] in ("IosLibrary", "IosLibraryCApi", "MacLibrary", "MacLibraryCApi"):
                    for other in re.findall(r"path = (?:\"?)(\.\./[^;\"]+)", path.read_text(encoding="utf-8")):
                        self.assertRegex(other, r"^\.\./(Ios|Mac)LibraryCApi\w*(Tests|TestHost|UITestApp)$")


class Tree(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.dist = self.root / "dist/1.0.0/ios"
        self.put("ios/IosLibrary/IosLibrary/A.swift", "a\n")
        self.put("ios/IosLibrary/IosLibraryTests/ATests.swift", "a\n")
        self.put("ios/IosLibrary/IosLibrary.xcodeproj/project.pbxproj", "\tMARKETING_VERSION = 1.0.0;\n\tCURRENT_PROJECT_VERSION = 1;\n\tOTHER = 1;\n")
        self.put("ios/IosLibraryCApi/include/NativeToolkitC/Common.h", COMMON_H)

    def put(self, path, text):
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text, encoding="utf-8")

    def build(self):
        source.begin(self.root, "ios", self.dist, "1")
        return source.end(self.root, "ios", self.dist, "1")

    def problem(self):
        return source.problem(self.root, "ios", self.dist)


class Records(Tree):
    def test_a_build_of_this_tree(self):
        self.assertIn("3 files", self.build())
        self.assertEqual(self.problem(), "")

    def test_what_changes_nothing(self):
        self.build()
        self.put("ios/IosLibrary/IosLibraryTests/ATests.swift", "b\n")
        self.put("ios/IosLibrary/IosLibrary/IosLibrary.docc/Page.md", "text\n")
        self.put("ios/IosLibrary/IosLibrary.xcodeproj/xcuserdata/someone.xcuserdatad/x.plist", "x\n")
        self.put("ios/IosLibrary/IosLibrary.xcodeproj/project.pbxproj", "\tMARKETING_VERSION = 2.0.0;\n\tCURRENT_PROJECT_VERSION = 7;\n\tOTHER = 1;\n")
        self.put("ios/IosLibraryExample/App.swift", "app\n")
        self.assertEqual(self.problem(), "")

    def test_a_change_an_addition_and_a_removal_are_named(self):
        for path, text in (("ios/IosLibrary/IosLibrary/A.swift", "b\n"), ("ios/IosLibraryCApi/New.swift", "n\n"),
                           ("ios/IosLibrary/IosLibrary.xcodeproj/project.pbxproj", "\tMARKETING_VERSION = 1.0.0;\n\tCURRENT_PROJECT_VERSION = 1;\n\tOTHER = 2;\n"),
                           ("ios/IosLibrary/IosLibrary/A.swift", None)):
            with self.subTest(path=path, text=text):
                self.build()
                if text is None:
                    (self.root / path).unlink()
                else:
                    self.put(path, text)
                self.assertEqual(self.problem(), f"changed after the build: {path}; build it again")

    def test_only_a_few_of_many_are_named(self):
        self.build()
        for number in range(5):
            self.put(f"ios/IosLibrary/IosLibrary/N{number}.swift", "n\n")
        self.assertIn("N2.swift and 2 more", self.problem())

    def test_whether_it_is_committed_does_not_matter(self):
        self.build()
        subprocess.run(["git", "-C", str(self.root), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "one"], check=True)
        self.assertEqual(self.problem(), "")

    def test_a_build_that_did_not_end(self):
        self.build()
        source.begin(self.root, "ios", self.dist, "1")
        self.assertIn("did not end", self.problem())

    def test_a_source_edited_during_the_build(self):
        source.begin(self.root, "ios", self.dist, "1")
        self.put("ios/IosLibrary/IosLibrary/A.swift", "b\n")
        with self.assertRaisesRegex(source.Stop, "A.swift changed during the build"):
            source.end(self.root, "ios", self.dist, "1")
        self.assertIn("no SOURCE-HASH.txt", self.problem())

    def test_a_begin_that_cannot_read_the_sources_leaves_no_older_record(self):
        self.build()
        self.put("ios/IosLibraryCApi/include/NativeToolkitC/Common.h", "no version\n")
        with self.assertRaisesRegex(source.Stop, "no version number"):
            source.begin(self.root, "ios", self.dist, "1")
        self.assertFalse((self.dist / source.STAMP).exists())

    def test_an_end_without_a_begin(self):
        with self.assertRaisesRegex(source.Stop, "no SOURCE-HASH.txt"):
            source.end(self.root, "ios", self.dist, "1")
        self.build()
        with self.assertRaisesRegex(source.Stop, "no begin"):
            source.end(self.root, "ios", self.dist, "1")

    def test_a_record_edited_by_hand(self):
        self.build()
        path = self.dist / source.STAMP
        self.put("ios/IosLibrary/IosLibrary/A.swift", "b\n")
        blob = source.sources(self.root, "ios")["ios/IosLibrary/IosLibrary/A.swift"]
        path.write_text(re.sub(r"\w+ (ios/IosLibrary/IosLibrary/A.swift)", rf"{blob} \1", path.read_text()))
        self.assertIn("was edited", self.problem())

    def test_a_file_of_something_else(self):
        self.dist.mkdir(parents=True)
        for text in ("", "0123\n", "0123\n# sha256 over the 3 tracked build inputs of the Windows distributables\n"):
            (self.dist / source.STAMP).write_text(text)
            self.assertIn("is not one that", self.problem())
            source.drop(self.dist)
            self.assertEqual((self.dist / source.STAMP).read_text(), text)

    def test_begin_does_not_write_over_something_else(self):
        self.dist.mkdir(parents=True)
        other = self.root / "notes.txt"
        for text, link in (("0123\n# of the Windows distributables\n", False), (f"x\n# {source.MARK}.\n", True), ("notes\n", True)):
            with self.subTest(text=text, link=link):
                path = self.dist / source.STAMP
                other.write_text(text)
                path.symlink_to(other) if link else path.write_text(text)
                with self.assertRaisesRegex(source.Stop, "did not write"):
                    source.begin(self.root, "ios", self.dist, "1")
                self.assertEqual((path.read_text(), other.read_text()), (text, text))
                path.unlink()

    def test_two_builds_at_a_time(self):
        source.begin(self.root, "ios", self.dist, "1")
        self.put("ios/IosLibrary/IosLibrary/A.swift", "b\n")
        source.begin(self.root, "ios", self.dist, "2")
        with self.assertRaisesRegex(source.Stop, "another one began"):
            source.end(self.root, "ios", self.dist, "1")
        self.assertIn("no SOURCE-HASH.txt", self.problem())

    def test_a_link_and_an_ignored_file_among_the_sources(self):
        self.put(".gitignore", "*.log\nbuild/\nlogs/\n")
        self.build()
        self.put("ios/IosLibrary/build/x.o", "o")
        self.put("ios/IosLibraryExample/x.log", "l")
        self.put("ios/IosLibrary/IosLibraryTests/x.log", "l")
        self.assertEqual(self.problem(), "")
        self.put("ios/IosLibrary/IosLibrary/policy.log", "l")
        self.assertIn("ios/IosLibrary/IosLibrary/policy.log: git ignores it", self.problem())
        (self.root / "ios/IosLibrary/IosLibrary/policy.log").unlink()
        self.put("ios/IosLibrary/IosLibrary/logs/a.swift", "l")
        self.assertIn("ios/IosLibrary/IosLibrary/logs/: git ignores it", self.problem())
        (self.root / "ios/IosLibrary/IosLibrary/logs/a.swift").unlink()
        self.put("ios/IosLibrary/IosLibrary/docs/a.log", "l")
        self.assertIn("ios/IosLibrary/IosLibrary/docs/", self.problem())
        (self.root / "ios/IosLibrary/IosLibrary/docs/a.log").unlink()
        self.put("shared/B.swift", "b\n")
        (self.root / "ios/IosLibrary/IosLibrary/B.swift").symlink_to("../../../shared/B.swift")
        self.assertIn("ios/IosLibrary/IosLibrary/B.swift: a link", self.problem())

    def test_only_the_api_reference_of_apple_is_left_out(self):
        for path, out in (("ios/IosLibrary/IosLibrary/IosLibrary.docc/A.md", True), ("android/android_library/src/main/assets/help.docc/a.json", False),
                          ("android/android_library/MODULE.md", True), ("android/android_library/src/main/assets/MODULE.md", False),
                          ("android/android_library_capi/src/debug/a.kt", True), ("mac/MacLibraryCApi/Doxyfile", True)):
            self.assertEqual(bool(source.LEFT_OUT.search(path)), out, path)

    def test_drop(self):
        self.build()
        source.drop(self.dist)
        self.assertFalse((self.dist / source.STAMP).exists())
        source.drop(self.dist)

    def test_a_tree_without_the_sources_or_without_git(self):
        self.build()
        with self.assertRaisesRegex(source.Stop, "none of the files"):
            source.sources(self.root, "mac")
        subprocess.run(["rm", "-rf", str(self.root / ".git")], check=True)
        self.assertIn("failed", self.problem())

    def test_the_command(self):
        def call(*arguments):
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                code = source.main([*map(str, arguments)], self.root)
            return code, out.getvalue() + err.getvalue()
        self.assertEqual(call("end", "ios", self.dist, 1)[0], 1)
        self.assertEqual(call("begin", "ios", self.dist, 1)[0], 0)
        self.assertIn("[source] SOURCE-HASH.txt: ", call("end", "ios", self.dist, 1)[1])
        self.assertEqual(self.problem(), "")
        self.assertEqual(call("drop", "ios", self.dist, 1), (0, ""))
        for wrong in ((), ("begin", "windows", "x", "1"), ("stamp", "ios", "x", "1"), ("begin", "ios", "x")):
            self.assertEqual(call(*wrong)[0], 2)


FAKE_XCODEBUILD = r"""#!/bin/bash
[[ "$1" == "-version" ]] && { echo "Xcode 26.6"; exit 0; }
[[ "$*" == *-showBuildSettings* ]] && { echo "    CURRENT_PROJECT_VERSION = 1"; exit 0; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    -scheme) scheme="$2" ;;
    -archivePath) archive="$2" ;;
    -output) mkdir -p "$2"; touch "$2/Info.plist"; exit 0 ;;
  esac
  shift
done
[[ "$FAKE_FAILS" == "$scheme" ]] && exit 65
[[ -n "$FAKE_EDITS" ]] && echo edited >> "$FAKE_EDITS"
mkdir -p "$archive"
touch "$archive/Info.plist"
framework="$archive/Products/Library/Frameworks/$scheme.framework"
mkdir -p "$framework/Versions/A"
for link in Versions/Current "$scheme" Resources Modules Headers; do ln -sfn A "$framework/$link"; done
mkdir -p "$archive/dSYMs/$scheme.framework.dSYM/Contents/Resources/DWARF"
printf 'at %s/sources %s' "$HOME" "$(basename "$archive")" > "$archive/dSYMs/$scheme.framework.dSYM/Contents/Resources/DWARF/$scheme"
exit 0
"""
FAKE_XCRUN = """#!/bin/bash
[[ "$1" == "size" ]] && { echo "	Section __debug_line: 1"; exit 0; }
echo "UUID: 00000000-0000-0000-0000-000000000000 (arm64) x"
"""
FAKE_GRADLE = r"""#!/bin/bash
[[ -n "$FAKE_FAILS" ]] && exit 1
[[ -n "$FAKE_EDITS" ]] && echo edited >> "$FAKE_EDITS"
mkdir -p android_library/build/outputs/aar android_library_capi/build/outputs/aar build/m2
touch android_library/build/outputs/aar/android_library-{release,debug}.aar android_library_capi/build/outputs/aar/ntk-{release,debug}.aar
exit 0
"""


class BuildScripts(unittest.TestCase):
    """Which builds leave a record, asked of the real scripts in a copy of what they read."""

    MODULES = {"android": ("android_library", "android_library_capi"), "ios": ("IosLibrary", "IosLibraryCApi"), "mac": ("MacLibrary", "MacLibraryCApi")}

    def tree(self, system):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve() / "repo"
        paths = [*source.sources(ROOT, system), "scripts/common/dist_source.py", "scripts/common/test_record.py", "scripts/common/dist_symbols.py", ".gitignore", "android/.gitignore",
                 *(f"android/{module}/.gitignore" for module in self.MODULES["android"])]
        for path in paths:
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_bytes((ROOT / path).read_bytes())
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        bin_folder = root.parent / "bin"
        bin_folder.mkdir()
        for path, text in ((bin_folder / "xcodebuild", FAKE_XCODEBUILD), (bin_folder / "xcrun", FAKE_XCRUN), (root / "android/gradlew", FAKE_GRADLE)):
            path.parent.mkdir(exist_ok=True)
            path.write_text(text)
            path.chmod(0o755)
        header = {"android": "android/android_library_capi/src/main/cpp/include", "ios": "ios/IosLibraryCApi/include", "mac": "mac/MacLibraryCApi/include"}[system]
        text = (root / header / "NativeToolkitC/Common.h").read_text(encoding="utf-8")
        version = ".".join(re.search(rf"#define NTK_VERSION_{part} (\d+)", text)[1] for part in ("MAJOR", "MINOR", "PATCH"))
        return root, version

    def run_build(self, system, root, version, *options, **environment):
        where = [] if "-o" in options else ["-r", "9.9.9"] if system == "android" else ["--output-dir", f"dist/9.9.9/{system}"]
        done = subprocess.run(["bash", str(root / BUILD[system]), "-v", version, *where, *options], cwd=root, capture_output=True, text=True,
                              env={**os.environ, "PATH": f"{root.parent / 'bin'}:{os.environ['PATH']}",
                                   "FAKE_FAILS": "", "FAKE_EDITS": "", **environment}, check=False)
        return done.returncode, done.stdout + done.stderr

    def both(self, system):
        return [part for module in self.MODULES[system] for part in ("-m", module)] + (["--m2"] if system == "android" else [])

    def test_a_full_build_leaves_one_and_any_other_takes_it_away(self):
        for system, (library, capi) in self.MODULES.items():
            root, version = self.tree(system)
            folder = root / "dist/9.9.9" / system
            others = [["-m", library]]
            if system == "android":
                others += [["-m", library, "-m", capi], ["-m", library, "-b", "debug"], ["-m", library, "-o", "dist/9.9.9/android/x.aar"]]
            else:
                others += [["-m", capi], ["-m", library, "-c", "debug"]]
            for other in others:
                with self.subTest(system=system, other=other):
                    code, output = self.run_build(system, root, version, *self.both(system))
                    self.assertEqual(code, 0, output)
                    self.assertEqual(source.problem(root, system, folder), "", output)
                    code, output = self.run_build(system, root, version, *other)
                    self.assertEqual(code, 0, output)
                    self.assertFalse((folder / source.STAMP).exists(), output)

    def test_a_full_build_carries_the_licence_and_leaves_its_symbols(self):
        slices = {"ios": ("ios-arm64", "ios-arm64_x86_64-simulator"), "mac": ("macos-arm64_x86_64",)}
        for system, modules in self.MODULES.items():
            with self.subTest(system):
                root, version = self.tree(system)
                code, output = self.run_build(system, root, version, *self.both(system))
                self.assertEqual(code, 0, output)
                folder = root / "dist/9.9.9" / system
                licence = (ROOT / "LICENSE").read_bytes()
                self.assertEqual((folder / "LICENSE").read_bytes(), licence)
                if system == "android":
                    self.assertEqual((folder / "THIRD-PARTY-NOTICES.txt").read_bytes(), (ROOT / "THIRD-PARTY-NOTICES.txt").read_bytes())
                    continue
                self.assertEqual([path.read_bytes() for path in folder.glob("*.xcframework/LICENSE")], [licence] * 2)
                symbols = sorted(str(path.relative_to(root / "build/symbols/9.9.9" / system)) for path in (root / "build/symbols").glob("*/*/*/*"))
                self.assertEqual(symbols, sorted(f"{name}/{module}.framework.dSYM" for name in slices[system] for module in modules))
                # Each is of the archive of its own module and slice, without the home folder.
                for path in (root / "build/symbols").rglob("DWARF/*"):
                    text = path.read_text()
                    self.assertRegex(text, "^at /x+/sources ")
                    self.assertIn(path.name, text)
                    self.assertEqual("simulator" in text.lower(), "simulator" in str(path.relative_to(root)))
                # The same folder, written another way.
                shutil.rmtree(root / "build/symbols")
                code, output = self.run_build(system, root, version, *self.both(system), "--output-dir", f"./dist/../dist/9.9.9/{system}")
                self.assertEqual(code, 0, output)
                self.assertEqual(len(list((root / "build/symbols/9.9.9" / system).glob("*/*"))), len(symbols))
                # Somewhere else, or not a release: none.
                code, output = self.run_build(system, root, version, "-m", modules[0], "--output-dir", f"{system}/Build/9.9.8/{system}")
                self.assertEqual(code, 0, output)
                self.assertEqual([path.name for path in (root / "build/symbols").iterdir()], ["9.9.9"])

    def test_a_build_that_fails_or_whose_source_was_edited(self):
        edited = {"android": "android/android_library/src/main/AndroidManifest.xml", "ios": "ios/IosLibrary/IosLibrary/IosLibrary.h",
                  "mac": "mac/MacLibrary/MacLibrary/MacLibrary.h"}
        for system in self.MODULES:
            with self.subTest(system):
                root, version = self.tree(system)
                folder = root / "dist/9.9.9" / system
                code, output = self.run_build(system, root, version, *self.both(system), FAKE_FAILS=self.MODULES[system][1])
                self.assertNotEqual(code, 0, output)
                self.assertIn("did not end", source.problem(root, system, folder))
                code, output = self.run_build(system, root, version, *self.both(system), FAKE_EDITS=str(root / edited[system]))
                self.assertNotEqual(code, 0, output)
                self.assertIn(f"{edited[system]} changed during the build", output)
                self.assertFalse((folder / source.STAMP).exists())


if __name__ == "__main__":
    unittest.main()
