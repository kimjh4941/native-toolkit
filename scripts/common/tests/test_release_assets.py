"""Self-tests of scripts/common/release_assets.py and dist_symbols.py, in a repository made for them."""

import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/common"))
import dist_symbols  # noqa: E402
import release_assets as assets  # noqa: E402

BINARIES = {"ios": ("a-1.0.0.xcframework/ios-arm64/Lib.framework/Lib", "a-1.0.0.xcframework/ios-arm64_x86_64-simulator/Lib.framework/Lib"),
            "mac": ("a-1.0.0.xcframework/macos-arm64_x86_64/Lib.framework/Versions/A/Lib",)}


def uuid_of(path):
    """The stand-in for dwarfdump: a binary or a dSYM of these tests holds its UUID as text."""
    path = Path(path)
    return {(line, "arm64") for file in ([path] if path.is_file() else path.rglob("DWARF/*")) for line in file.read_text().split("\n")[:1]}


class ReleaseAssets(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.put(".gitignore", "*.log\n/build/\n")
        for system in assets.SYSTEMS:
            self.put(f"dist/1.0.0/{system}/include/A.h", f"// {system}\n")
        for system, binaries in BINARIES.items():
            for number, path in enumerate(binaries):
                self.put(f"dist/1.0.0/{system}/{path}", f"{system}-{number}\ncode")
                slice_id = path.split("/")[1]
                self.put(f"build/symbols/1.0.0/{system}/{slice_id}/Lib.framework.dSYM/Contents/Resources/DWARF/Lib", f"{system}-{number}\nlines")
        framework = self.root / "dist/1.0.0/mac/a-1.0.0.xcframework/macos-arm64_x86_64/Lib.framework"
        (framework / "Versions/Current").symlink_to("A")
        (framework / "Lib").symlink_to("Versions/Current/Lib")
        self.put("dist/1.0.0/android/run.sh", "x").chmod(0o755)
        self.git("init", "-q")
        self.commit()
        for name, stand_in in (("uuids", uuid_of), ("has_lines", lambda dsym: "lines" in next(dsym.rglob("DWARF/*")).read_text())):
            patch = mock.patch.object(dist_symbols, name, stand_in)
            patch.start()
            self.addCleanup(patch.stop)

    def put(self, path, text):
        path = self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def git(self, *arguments):
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com", *arguments], check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def run_it(self, *arguments):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = assets.main(list(arguments), self.root)
        return code, out.getvalue()

    def made(self):
        code, output = self.run_it("make", "1.0.0")
        self.assertEqual(code, 0, output)
        return self.root / "build/release-assets/1.0.0"

    def stops(self, words, *arguments):
        code, output = self.run_it(*(arguments or ("make", "1.0.0")))
        self.assertEqual(code, 1, output)
        self.assertIn(words, output)
        if not arguments:
            self.assertFalse((self.root / "build/release-assets/1.0.0").exists())

    def test_the_whole_set(self):
        folder = self.made()
        names = [f"native-toolkit-1.0.0-{name}.zip" for name in ("android", "ios", "mac", "windows", "symbols-ios", "symbols-mac")]
        self.assertEqual(sorted(path.name for path in folder.iterdir()), sorted([*names, "SHA256SUMS"]))
        self.assertEqual(sorted(re.findall(r"  (\S+)", (folder / "SHA256SUMS").read_text())), sorted(names))
        with zipfile.ZipFile(folder / "native-toolkit-1.0.0-mac.zip") as archive:
            link = archive.getinfo("native-toolkit-1.0.0-mac/a-1.0.0.xcframework/macos-arm64_x86_64/Lib.framework/Versions/Current")
            self.assertEqual((link.external_attr >> 16, archive.read(link)), (0o120777, b"A"))
        with zipfile.ZipFile(folder / "native-toolkit-1.0.0-android.zip") as archive:
            self.assertEqual(archive.getinfo("native-toolkit-1.0.0-android/run.sh").external_attr >> 16, 0o100755)

    @unittest.skipUnless(shutil.which("unzip"), "no unzip")
    def test_a_macos_framework_is_whole_after_unzip(self):
        subprocess.run(["unzip", "-q", str(self.made() / "native-toolkit-1.0.0-mac.zip"), "-d", str(self.root / "out")], check=True)
        framework = self.root / "out/native-toolkit-1.0.0-mac/a-1.0.0.xcframework/macos-arm64_x86_64/Lib.framework"
        self.assertEqual((os.readlink(framework / "Lib"), (framework / "Lib").read_text()), ("Versions/Current/Lib", "mac-0\ncode"))

    def test_the_same_commit_gives_the_same_bytes_whatever_else_is_there(self):
        first = (self.made() / "SHA256SUMS").read_text()
        self.put("dist/1.0.0/android/build.log", "ignored")
        self.assertEqual((self.made() / "SHA256SUMS").read_text(), first)

    def test_what_is_not_committed_stops_it(self):
        self.put("dist/1.0.0/ios/new", "x")
        self.stops("dist/1.0.0/ has changes that are not committed")

    def test_a_missing_os_stops_it(self):
        self.git("rm", "-rq", "dist/1.0.0/windows")
        self.commit()
        self.stops("dist/1.0.0/windows/ is not committed")

    def test_symbols_that_are_not_those_of_the_binaries(self):
        dsym = self.root / "build/symbols/1.0.0/ios/ios-arm64/Lib.framework.dSYM"
        dwarf = dsym / "Contents/Resources/DWARF/Lib"
        dwarf.write_text("other\n")
        self.stops("is of another build than the committed binary")
        dwarf.write_text("ios-0\ncode")
        self.stops("ios-arm64/Lib.framework.dSYM has no line numbers")
        for path in ("/Users/somebody/x", str(self.root / "a.swift"), str(Path.home() / "a.swift")):
            dwarf.write_text(f"ios-0\nlines {path}")
            self.stops("ios-arm64/Lib.framework.dSYM/Contents/Resources/DWARF/Lib names a path of the machine that built it")
        dwarf.rename(self.root / "build/elsewhere")
        dwarf.symlink_to(self.root / "build/elsewhere")
        self.stops("has a symbolic link")
        shutil.rmtree(dsym)
        self.stops("no ios-arm64/Lib.framework.dSYM")
        shutil.rmtree(self.root / "build/symbols/1.0.0/ios")
        self.stops("no debug symbols in build/symbols/1.0.0/ios/")

    def test_symbols_of_nothing_that_ships(self):
        self.put("build/symbols/1.0.0/mac/macos-arm64_x86_64/Old.framework.dSYM/Contents/Resources/DWARF/Old", "x")
        self.stops("macos-arm64_x86_64/Old.framework.dSYM in build/symbols/1.0.0/mac/ belongs to no committed framework")

    def test_check_wants_the_same_files(self):
        self.stops("run make first", "check", "1.0.0", "--from", str(self.root))
        folder = self.made()
        got = self.root / "got"
        shutil.copytree(folder, got)
        self.assertEqual(self.run_it("check", "1.0.0", "--from", str(got))[0], 0)
        (got / "native-toolkit-1.0.0-ios.zip").write_bytes(b"x")
        (got / "native-toolkit-1.0.0-mac.zip").unlink()
        (got / "extra.zip").write_bytes(b"x")
        self.stops("no native-toolkit-1.0.0-mac.zip; extra.zip is not of this release; native-toolkit-1.0.0-ios.zip has other bytes",
                   "check", "1.0.0", "--from", str(got))
        (folder / "notes.md").write_text("x")
        self.stops("was changed after make", "check", "1.0.0", "--from", str(got))
        (folder / "notes.md").unlink()
        (folder / "native-toolkit-1.0.0-ios.zip").write_bytes(b"x")
        self.stops("was changed after make", "check", "1.0.0", "--from", str(got))

    def test_usage(self):
        for arguments in ((), ("make",), ("make", "x"), ("make", "../1.0.0"), ("check", "1.0.0"), ("check", "1.0.0", "--to", "x")):
            self.assertEqual(self.run_it(*arguments)[0], 2, arguments)


@unittest.skipUnless(shutil.which("xcrun") and sys.platform == "darwin", "needs the Xcode command line tools")
class Symbols(unittest.TestCase):
    def test_a_real_one_keeps_its_uuid_and_its_lines_without_the_home_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder).resolve()
            (folder / "crash.c").write_text("int crash(int x) {\n    return x + 1;\n}\n")
            library = folder / "Lib"
            subprocess.run(["xcrun", "clang", "-g", "-c", "-o", str(folder / "crash.o"), str(folder / "crash.c")], check=True)
            subprocess.run(["xcrun", "clang", "-dynamiclib", "-o", str(library), str(folder / "crash.o")], check=True)
            subprocess.run(["xcrun", "dsymutil", str(library), "-o", str(folder / "Lib.framework.dSYM")], check=True, capture_output=True)
            target = folder / "out/Lib.framework.dSYM"
            dist_symbols.copy(folder / "Lib.framework.dSYM", target, dist_symbols.builder_folders(folder))
            self.assertEqual(dist_symbols.uuids(target), dist_symbols.uuids(library))
            self.assertFalse((target / "Contents/Resources/Relocations").exists())
            self.assertTrue(dist_symbols.has_lines(target))
            shutil.copy(library, folder / "Lib.framework.dSYM/Contents/Resources/DWARF/Lib")  # the UUID is right, the lines are missing
            with self.assertRaisesRegex(dist_symbols.Stop, "has no line numbers"):
                dist_symbols.copy(folder / "Lib.framework.dSYM", folder / "other/Lib.framework.dSYM", ["/x/y"])
            data = (target / "Contents/Resources/DWARF/Lib").read_bytes()
            self.assertNotIn(str(folder).encode(), data)
            address = next(line.split()[0] for line in subprocess.run(["nm", str(library)], capture_output=True, text=True, check=True).stdout.splitlines()
                           if line.endswith(" _crash"))
            told = subprocess.run(["xcrun", "atos", "-o", str(target / "Contents/Resources/DWARF/Lib"), f"0x{address}"], capture_output=True, text=True, check=True)
            self.assertIn("(crash.c:1)", told.stdout)

    def test_what_is_not_one(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(dist_symbols.Stop, "built without debug symbols"):
                dist_symbols.copy(Path(folder) / "none", Path(folder) / "x.dSYM", ["/Users/x"])
            with self.assertRaisesRegex(dist_symbols.Stop, "not a path"):
                dist_symbols.without(["/"], b"x")


if __name__ == "__main__":
    unittest.main()
