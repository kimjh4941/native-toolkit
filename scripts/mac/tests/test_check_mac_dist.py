"""Break each check of the macOS dist checker and confirm it notices.

Each case copies a built distributable (the two xcframeworks and
include/NativeToolkitC/, as scripts/mac/build_mac_library_xcframework.sh
writes them) and the files of the tree the checker reads into a temporary
folder, makes one change, and asserts that the named check fails and the
others pass (part 2 of the macOS C ABI design, 12.6). The changes keep the
rest of the contract, so that a check passing by accident is caught. The real
tree and the real dist/ are never touched; nothing is signed with a key (the
signature cases sign ad hoc, codesign -s -). The build is found in
NTK_MAC_DIST (a folder, such as the --output-dir of the build script) or in the
highest dist/<release>/mac/ that has one. Without a build there is nothing real
to break, so the cases are skipped, unless NTK_REQUIRE_DIST_FIXTURE=1.

Run: python3 -m unittest discover -s scripts/mac/tests -p test_check_mac_dist.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import io
import os
import pathlib
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ('mac', 'ios', 'common')]
import c_abi_contract_common as common  # noqa: E402
import check_mac_dist  # noqa: E402
import dist_source  # noqa: E402

CHECKER = ROOT / "scripts" / "mac" / "check_mac_dist.py"
TREE = ("LICENSE", check_mac_dist.HEADERS_IN_TREE, check_mac_dist.MODULE_MAP_IN_TREE)
LIBRARY, CAPI = check_mac_dist.LIBRARY, check_mac_dist.CAPI


def built_dist():
    """The folder of a built distributable, or None."""
    given = os.environ.get("NTK_MAC_DIST")
    if given:
        return pathlib.Path(given)
    release = check_mac_dist.default_release(ROOT)
    return ROOT / "dist" / release / "mac" if release else None


DIST = built_dist()
VERSION = check_mac_dist.capi_versions(DIST)[0] if DIST and DIST.is_dir() and check_mac_dist.capi_versions(DIST) else None
# NTK_REQUIRE_DIST_FIXTURE=1 asks for a build; so does naming one in NTK_MAC_DIST, which is then a failure when
# it is not there rather than a skip.
REQUIRE_FIXTURE = os.environ.get("NTK_REQUIRE_DIST_FIXTURE") == "1" or bool(os.environ.get("NTK_MAC_DIST"))


def failures(output):
    return [line.strip() for line in output.splitlines() if line.strip().startswith("FAIL")]


class BuilderPathReadingTest(unittest.TestCase):
    """What the paths check takes for the builder's machine, read without a build."""

    def matches(self, data):
        return any(pattern.search(data) for pattern in check_mac_dist.BUILDER_PATHS)

    def test_a_home_folder_as_text_and_as_a_json_escape(self):
        self.assertTrue(self.matches(b'"filePath": "/Users/someone/src/A.swift"'))
        self.assertTrue(self.matches(b'"filePath": "\\/Users\\/someone\\/src\\/A.swift"'))
        self.assertTrue(self.matches(b"/private/tmp/build/x"))
        self.assertTrue(self.matches(b"/var/folders/ab/cd/T/x"))

    def test_the_bundle_ids_and_the_os_paths_are_not_the_builder(self):
        self.assertFalse(self.matches(b"com.jonghyunkim.nativetoolkit.MacLibrary"))
        self.assertFalse(self.matches(b"/System/Library/Frameworks/AppKit.framework/Versions/C/AppKit"))
        self.assertFalse(self.matches(b"/usr/lib/swift/libswiftCore.dylib @loader_path/../../.."))
        # A doc comment that names the folder in general is not a path of a machine.
        self.assertFalse(self.matches(b"the folder /Users/ holds the homes"))


class BuilderPathFormsTest(unittest.TestCase):
    """The readings of c_abi_contract_common.builder_paths_in (review v1 of TB-9, A-3 and B-2), on files in a
    temporary folder: no build is needed."""

    PATH = "/Users/someone/src/A.swift"

    def hits(self, files):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            for name, data in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes(data)
            return common.builder_paths_in(root)[1]

    @staticmethod
    def zipped(entries, compress=True):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED) as archive:
            for name, data in entries.items():
                archive.writestr(name, data)
        return buffer.getvalue()

    def test_json_with_every_slash_escaped(self):
        self.assertEqual(["a.json"], self.hits({"a.json": b'{"filePath":"\\u002fUsers\\u002fsomeone\\u002fA.swift"}'}))

    def test_json_with_mixed_escapes(self):
        self.assertEqual(["a.json"], self.hits({"a.json": b'{"filePath":"\\/Users/someone\\u002FA.swift"}'}))

    def test_utf16_text_with_and_without_a_bom(self):
        for codec, bom in (("utf-16-le", b"\xff\xfe"), ("utf-16-be", b"\xfe\xff"), ("utf-16-le", b"")):
            with self.subTest(codec=codec, bom=bool(bom)):
                self.assertEqual(["a.txt"], self.hits({"a.txt": bom + self.PATH.encode(codec)}))

    def test_utf16_json_with_escapes(self):
        data = b"\xff\xfe" + '{"p": "\\/Users\\/someone\\/A.swift"}'.encode("utf-16-le")
        self.assertEqual(["a.json"], self.hits({"a.json": data}))

    def test_a_utf16_string_in_a_binary(self):
        data = b"\xcf\xfa\xed\xfe" + bytes(64) + self.PATH.encode("utf-16-le") + bytes(8)
        self.assertEqual(["a.bin"], self.hits({"a.bin": data}))

    def test_binary_plists_ascii_and_not(self):
        for path in (self.PATH, "/Users/s\u00f6meone/A.swift", "/Users/\u30b8\u30e7\u30f3/A.swift"):
            with self.subTest(path=path):
                data = plistlib.dumps({"BuildPath": path}, fmt=plistlib.FMT_BINARY)
                self.assertEqual(["Build.plist"], self.hits({"Build.plist": data}))

    def test_a_windows_home_folder(self):
        self.assertEqual(["a.txt"], self.hits({"a.txt": b"C:\\Users\\someone\\src"}))
        self.assertEqual(["b.json"], self.hits({"b.json": b'{"p": "C:\\\\Users\\\\someone"}'}))

    def test_an_entry_of_a_compressed_zip(self):
        data = self.zipped({"res/notes.json": b'{"p": "\\/Users\\/someone"}'})
        self.assertEqual(["a.aar!res/notes.json"], self.hits({"a.aar": data}))

    def test_a_nested_zip(self):
        data = self.zipped({"classes.jar": self.zipped({"x/Build.plist": plistlib.dumps({"p": self.PATH},
                                                                                         fmt=plistlib.FMT_BINARY)})})
        self.assertEqual(["a.aar!classes.jar!x/Build.plist"], self.hits({"a.aar": data}))

    def test_a_zip_nested_deeper_than_read_fails(self):
        data = b"no path here"
        for level in range(common._NESTED_DEPTH + 1):
            data = self.zipped({f"level{level}.zip" if level else "notes.txt": data})
        hits = self.hits({"a.zip": data})
        self.assertEqual(1, len(hits), hits)
        self.assertIn("nested deeper", hits[0])

    def test_a_zip_that_cannot_be_read_fails(self):
        data = bytearray(self.zipped({"notes.txt": b"x" * 4096}, compress=True))
        start = data.index(b"notes.txt") + len(b"notes.txt")
        data[start:start + 40] = b"\xff" * 40
        hits = self.hits({"a.zip": bytes(data)})
        self.assertTrue(hits and "cannot read" in hits[0], hits)

    def test_a_symbolic_link_whose_text_names_a_home_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            (root / "link").symlink_to(self.PATH)
            self.assertEqual(["link (a symbolic link)"], common.builder_paths_in(root)[1])

    XML = ('<?xml version="1.0" encoding="UTF-16"?>\n<plist version="1.0"><dict><key>BuildPath</key>'
           '<string>&#47;Users&#47;builder&#47;src&#47;A.swift</string></dict></plist>')

    def test_a_utf16_xml_plist_with_character_references(self):
        # Review v2, A-3: Codex's example, with and without a BOM, LE and BE.
        for codec, bom in (("utf-16-le", b"\xff\xfe"), ("utf-16-be", b"\xfe\xff"), ("utf-16-le", b"")):
            with self.subTest(codec=codec, bom=bool(bom)):
                self.assertEqual(["Build.plist"], self.hits({"Build.plist": bom + self.XML.encode(codec)}))

    def test_xml_character_references_of_every_form(self):
        for reference in ("&#47;", "&#x2F;", "&#x2f;", "&sol;"):
            with self.subTest(reference=reference):
                xml = self.XML.replace("&#47;", reference).replace('encoding="UTF-16"', 'encoding="UTF-8"')
                self.assertEqual(["Build.plist"], self.hits({"Build.plist": xml.encode("utf-8")}))

    def test_xml_that_is_not_a_plist(self):
        # Not well formed: read as text, its references undone.
        self.assertEqual(["notes.xml"], self.hits({"notes.xml": b"<notes>&#47;Users&#47;builder&#47;src"}))
        self.assertEqual(["notes.xml"], self.hits({"notes.xml": "<notes>&#x2f;Users&#x2f;builder".encode("utf-16-le")}))

    def test_a_report_prints_no_part_of_a_builder_path(self):
        text = common.redacted("cannot read /Users/someone/ConfidentialProject/build/x.h; C:\\Users\\b\\Secret\\y")
        for part in ("someone", "ConfidentialProject", "Secret", "x.h"):
            self.assertNotIn(part, text)

    def test_what_is_not_a_builder_path(self):
        files = {"a.txt": b"the folder /Users/ holds the homes; com.jonghyunkim.nativetoolkit; /usr/lib/swift",
                 "b.txt": "the folder /Users/ holds".encode("utf-16-le"),
                 "c.plist": plistlib.dumps({"k": "/System/Library/Frameworks"}, fmt=plistlib.FMT_BINARY)}
        self.assertEqual([], self.hits(files))

    def test_a_report_prints_no_builder_path(self):
        text = common.redacted("missing in /Users/someone/x and C:\\Users\\someone\\y and /private/tmp/abc")
        self.assertNotIn("someone", text)
        self.assertNotIn("abc", text)


@unittest.skipIf(VERSION is None and not REQUIRE_FIXTURE,
                 "no built macOS distributable: set NTK_MAC_DIST or build into dist/<release>/mac/ first")
class MacDistCheckTest(unittest.TestCase):
    def setUp(self):
        if VERSION is None:
            self.fail(f"no built macOS distributable in {DIST}, and NTK_MAC_DIST or NTK_REQUIRE_DIST_FIXTURE=1 asks for it")
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for fragment in TREE:
            source, target = ROOT / fragment, self.root / fragment
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                shutil.copytree(source, target, dirs_exist_ok=True)
            else:
                shutil.copy(source, target)
        self.dist = self.root / "dist-mac"
        # ditto, as a user would copy it: the versioned frameworks keep their links.
        self.tool("ditto", str(DIST), str(self.dist))
        # The tree is ahead of the newest build while a version is being made. The cases ask what the checker says of
        # one broken thing, so the copy of the tree starts from the headers of the build; that the build has today's
        # headers is what the checker itself says at a release.
        headers = self.root / check_mac_dist.HEADERS_IN_TREE
        shutil.rmtree(headers)
        shutil.copytree(self.dist / "include/NativeToolkitC", headers)
        # The build scripts put it there since 1.16.0.
        for folder in (self.dist, *self.dist.glob("*.xcframework")):
            shutil.copy(ROOT / "LICENSE", folder / "LICENSE")

        self.tool("git", "init", "-q", str(self.root))

    def built(self):
        """The record a full build leaves. The cases break one thing of a build that is of this tree."""
        dist_source.begin(self.root, "mac", self.dist, "1")
        dist_source.end(self.root, "mac", self.dist, "1")

    def run_checker(self, *arguments, built=True):
        if built:
            self.built()
        finished = subprocess.run([sys.executable, str(CHECKER), "--dist", str(self.dist), "--root", str(self.root),
                                   *arguments], capture_output=True, text=True)
        return finished.returncode, finished.stdout + finished.stderr

    def assert_only_among(self, *prefixes):
        """Only checks named by prefixes fail, and the first of them does."""
        code, output = self.run_checker()
        failed = failures(output)
        self.assertEqual(1, code, output)
        self.assertTrue(any(line.startswith(f"FAIL {prefixes[0]}") for line in failed), output)
        for line in failed:
            self.assertTrue(any(line.startswith(f"FAIL {p}") for p in prefixes), f"unexpected failure: {line}\n{output}")
        return output

    def framework(self, module):
        name = check_mac_dist.XCFRAMEWORK_NAME[module]
        return self.dist / f"{name}-{VERSION}.xcframework" / check_mac_dist.SLICE / f"{module}.framework"

    def contents(self, module):
        return self.framework(module) / "Versions" / "A"

    def binary(self, module):
        return self.contents(module) / module

    def edit_plist(self, path, change):
        with open(path, "rb") as handle:
            value = plistlib.load(handle)
        change(value)
        with open(path, "wb") as handle:
            plistlib.dump(value, handle)

    def append(self, path, text):
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text)

    def tool(self, *command):
        subprocess.run(list(command), check=True, capture_output=True)

    def replace_link_with_copy(self, link):
        """A top-level link replaced by a real copy of its target, as rsync -aL does."""
        target = link.resolve()
        link.unlink()
        if target.is_dir():
            shutil.copytree(target, link, symlinks=False)
        else:
            shutil.copy(target, link)

    # --- the unbroken copy -----------------------------------------------------

    def test_nothing_fails_when_nothing_is_wrong(self):
        code, output = self.run_checker()
        self.assertEqual(0, code, output)
        self.assertEqual([], failures(output))
        self.assertEqual(23, output.count("  OK   "), output)
        self.assertIn("(104 symbols, 2 architectures)", output)

    def test_an_unknown_argument_is_a_usage_error(self):
        self.assertEqual(2, self.run_checker("--strict")[0])

    # --- licence and coverage ---------------------------------------------------

    def test_a_missing_or_other_licence_fails_licence(self):
        (self.dist / "LICENSE").unlink()
        self.assert_only_among("licence")
        shutil.copy(ROOT / "LICENSE", self.dist / "LICENSE")
        self.append(next(self.dist.glob("*-capi-*.xcframework")) / "LICENSE", "x")
        self.assert_only_among("licence")

    def test_a_build_for_coverage_fails_coverage(self):
        """A section of that name is enough: the case adds one to a small library and puts it in the place of the capi."""
        counted = self.root / "counted.dylib"
        (self.root / "counted.c").write_text("__attribute__((section(\"__DATA,__llvm_prf_cnts\"), used)) static int x;\nint y(void) { return 1; }\n")
        self.tool("xcrun", "clang", "-dynamiclib", "-o", str(counted), str(self.root / "counted.c"))
        self.assertEqual(["__llvm_prf_cnts"], common.coverage_sections(counted))
        report = common.Report()
        with mock.patch.object(check_mac_dist, "binary", lambda *_: counted):
            check_mac_dist.check_coverage(self.dist, VERSION, report)
        self.assertTrue(report.failed)

    # --- source ----------------------------------------------------------------

    def test_a_source_changed_after_the_build(self):
        self.built()
        module_map = check_mac_dist.MODULE_MAP_IN_TREE
        (self.root / module_map).with_name("Added.swift").write_text("// added\n")
        code, output = self.run_checker(built=False)
        self.assertEqual((1, 1), (code, len(failures(output))), output)
        self.assertIn(f"changed after the build: {pathlib.PurePath(module_map).with_name('Added.swift')}", failures(output)[0])

    def test_a_build_without_the_record(self):
        code, output = self.run_checker(built=False)
        self.assertEqual((1, 1), (code, len(failures(output))), output)
        self.assertIn("FAIL source: ", failures(output)[0])

    # --- files -----------------------------------------------------------------

    def test_no_loose_headers(self):
        shutil.rmtree(self.dist / "include")
        self.assert_only_among("files", "headers")

    def test_a_debug_capi(self):
        name = check_mac_dist.XCFRAMEWORK_NAME[CAPI]
        self.tool("ditto", str(self.dist / f"{name}-{VERSION}.xcframework"), str(self.dist / f"{name}-{VERSION}-debug.xcframework"))
        self.assert_only_among("files")

    def test_the_bridge_in_the_folder(self):
        # The 1.x bridge next to the 2.0.0 pair (D-2): any xcframework of that name, a copy of the library here.
        self.tool("ditto", str(self.framework(LIBRARY).parent.parent), str(self.dist / "unity-mac-native-toolkit-1.3.0.xcframework"))
        self.assert_only_among("files")

    # --- slices ----------------------------------------------------------------

    def test_a_capi_without_x86_64(self):
        path = self.binary(CAPI)
        self.tool("lipo", "-remove", "x86_64", "-output", str(path), str(path))
        self.assert_only_among("slices", "symbols")

    def test_an_xcframework_that_lists_another_slice(self):
        def add(value):
            extra = dict(value["AvailableLibraries"][0])
            extra["LibraryIdentifier"] = "ios-arm64_x86_64-maccatalyst"
            value["AvailableLibraries"].append(extra)
        self.edit_plist(self.framework(LIBRARY).parent.parent / "Info.plist", add)
        self.assert_only_among("slices")

    # --- symbols ---------------------------------------------------------------

    def test_a_function_the_library_does_not_export(self):
        self.append(self.root / check_mac_dist.HEADERS_IN_TREE / "Share.h", "\nvoid NTK_CALL ntk_share_extra(void);\n")
        self.assert_only_among("symbols", "headers")

    # --- swift -----------------------------------------------------------------

    def test_a_swift_header_in_the_capi(self):
        (self.contents(CAPI) / "Headers" / "MacLibraryCApi-Swift.h").write_text("/* */\n")
        self.assert_only_among("swift")

    def test_a_swift_module_in_the_capi(self):
        module = self.contents(CAPI) / "Modules" / "MacLibraryCApi.swiftmodule"
        module.mkdir()
        (module / "arm64-apple-macos.swiftinterface").write_text("// swift-interface-format-version: 1.0\n")
        self.assert_only_among("swift")

    def test_an_interface_maclibrary_lost(self):
        (self.contents(LIBRARY) / "Modules" / "MacLibrary.swiftmodule" / "x86_64-apple-macos.swiftinterface").unlink()
        self.assert_only_among("swift")

    # --- modules ---------------------------------------------------------------

    def test_a_module_map_that_is_not_the_trees(self):
        self.append(self.contents(CAPI) / "Modules" / "module.modulemap", "\n")
        self.assert_only_among("modules")

    # --- dependencies, exit, install, rpath ------------------------------------

    def test_a_dependency_on_a_bundled_swift_library(self):
        self.tool("install_name_tool", "-change", "/usr/lib/swift/libswiftCore.dylib", "@rpath/libswiftCore.dylib",
                  str(self.binary(CAPI)))
        self.assert_only_among("dependencies")

    def test_a_library_embedded_in_the_capi(self):
        # 1.x's UnityMacPlugin held its own MacLibrary.framework (plan 1.4); the capi must not (D-9).
        self.tool("ditto", str(self.framework(LIBRARY)), str(self.contents(CAPI) / "Frameworks" / "MacLibrary.framework"))
        output = self.assert_only_among("dependencies", "swift", "signable", "links")
        self.assertIn("it embeds", output)

    def test_an_import_that_runs_at_exit(self):
        # The symbol table is what nm reads: rename one import of the same length in it.
        path = self.binary(CAPI)
        data = path.read_bytes()
        self.assertIn(b"\x00_objc_release\x00", data)
        path.write_bytes(data.replace(b"\x00_objc_release\x00", b"\x00___cxa_atexit\x00"))
        self.assert_only_among("exit")

    def test_an_install_name_that_is_not_rpath(self):
        self.tool("install_name_tool", "-id", "@executable_path/../Frameworks/MacLibrary.framework/MacLibrary",
                  str(self.binary(LIBRARY)))
        self.assert_only_among("install")

    def test_a_capi_without_the_run_path_to_its_siblings(self):
        # MP1-4: without it, a capi in Contents/PlugIns cannot find MacLibrary.
        self.tool("install_name_tool", "-delete_rpath", "@loader_path/../../..", str(self.binary(CAPI)))
        self.assert_only_among("rpath")

    def test_an_absolute_run_path(self):
        self.tool("install_name_tool", "-add_rpath", "/opt/build/Products/Release", str(self.binary(LIBRARY)))
        self.assert_only_among("rpath")

    # --- layout and signable ---------------------------------------------------

    def test_a_top_level_link_copied_as_a_folder(self):
        # What the rsync -aL of 1.x did to every link; codesign then calls the bundle ambiguous.
        self.replace_link_with_copy(self.framework(CAPI) / "Resources")
        output = self.assert_only_among("layout", "signable")
        self.assertIn("is a copy, not a symbolic link", output)

    def test_the_binary_copied_as_a_file(self):
        self.replace_link_with_copy(self.framework(LIBRARY) / LIBRARY)
        self.assert_only_among("layout", "signable")

    def test_versions_current_copied_as_a_folder(self):
        self.replace_link_with_copy(self.framework(LIBRARY) / "Versions" / "Current")
        self.assert_only_among("layout", "signable")

    def test_a_link_to_the_wrong_place(self):
        link = self.framework(CAPI) / "Modules"
        link.unlink()
        link.symlink_to("Versions/A/Modules")
        self.assert_only_among("layout", "links")

    def test_a_capi_whose_top_has_no_headers(self):
        (self.framework(CAPI) / "Headers").unlink()
        self.assert_only_among("layout")

    # --- version ---------------------------------------------------------------

    def test_versions_that_differ(self):
        self.edit_plist(self.contents(LIBRARY) / "Resources" / "Info.plist",
                        lambda value: value.update(CFBundleShortVersionString="1.3.0"))
        self.assert_only_among("version")

    def test_a_header_version_that_is_not_the_librarys(self):
        common = self.root / check_mac_dist.HEADERS_IN_TREE / "Common.h"
        text = common.read_text(encoding="utf-8")
        self.assertIn("#define NTK_VERSION_PATCH 0\n", text)
        common.write_text(text.replace("#define NTK_VERSION_PATCH 0\n", "#define NTK_VERSION_PATCH 1\n"), encoding="utf-8")
        self.assert_only_among("version", "headers")

    def test_a_lower_minimum_macos(self):
        self.edit_plist(self.contents(CAPI) / "Resources" / "Info.plist",
                        lambda value: value.update(LSMinimumSystemVersion="14.0"))
        self.assert_only_among("version")

    def test_the_old_bundle_id(self):
        self.edit_plist(self.contents(LIBRARY) / "Resources" / "Info.plist",
                        lambda value: value.update(CFBundleIdentifier="mac.library.MacLibrary.MacLibrary"))
        self.assert_only_among("version")

    # --- signature -------------------------------------------------------------

    def test_a_framework_signed_ad_hoc_by_codesign(self):
        # Ad hoc (-s -): no key and no certificate is used. It seals the bundle and replaces the linker's
        # signature: what a signed distributable would look like, without anyone's identity.
        self.tool("codesign", "-s", "-", "-f", str(self.framework(CAPI)))
        output = self.assert_only_among("signature")
        self.assertIn("_CodeSignature", output)

    def test_a_binary_signed_ad_hoc_by_codesign_not_the_linker(self):
        self.tool("codesign", "-s", "-", "-f", str(self.binary(LIBRARY)))
        output = self.assert_only_among("signature")
        self.assertIn("is signed, and not by the linker", output)

    # --- headers ---------------------------------------------------------------

    def test_loose_headers_that_differ(self):
        self.append(self.dist / "include" / "NativeToolkitC" / "Dialog.h", "\n")
        self.assert_only_among("headers")

    def test_a_subfolder_only_the_loose_headers_have(self):
        extra = self.dist / "include" / "NativeToolkitC" / "extra"
        extra.mkdir()
        (extra / "Other.h").write_text("/* */\n")
        self.assert_only_among("headers")

    def test_framework_headers_that_differ(self):
        (self.contents(CAPI) / "Headers" / "NativeToolkitC" / "Share.h").unlink()
        self.assert_only_among("headers")

    # --- paths -----------------------------------------------------------------

    def test_an_interface_that_names_a_home_folder(self):
        interface = self.contents(LIBRARY) / "Modules" / "MacLibrary.swiftmodule" / "arm64-apple-macos.private.swiftinterface"
        self.append(interface, "// built in /Users/someone/src\n")
        output = self.assert_only_among("paths")
        self.assertNotIn("/Users/someone", output)

    def test_an_abi_descriptor_with_escaped_paths(self):
        # What library evolution writes and the build script removes (*.abi.json, JSON escapes).
        descriptor = self.contents(LIBRARY) / "Modules" / "MacLibrary.swiftmodule" / "arm64-apple-macos.abi.json"
        descriptor.write_text('{"filePath": "\\/Users\\/someone\\/src\\/A.swift"}\n', encoding="utf-8")
        output = self.assert_only_among("paths")
        self.assertNotIn("someone", output)

    def test_any_user_name_after_users(self):
        # The check names no user: whoever built it, the path fails.
        for name in ("a", "build-agent", "x_y.z"):
            with self.subTest(name=name):
                info = self.contents(CAPI) / "Resources" / "Notes.txt"
                info.write_text(f"/Users/{name}/Library\n", encoding="utf-8")
                self.assert_only_among("paths")
                info.write_text(f"\\/Users\\/{name}\\/Library\n", encoding="utf-8")
                self.assert_only_among("paths")
                info.unlink()

    def test_a_source_info_file_that_names_a_home_folder(self):
        sourceinfo = self.contents(LIBRARY) / "Modules" / "MacLibrary.swiftmodule" / "arm64-apple-macos.swiftsourceinfo"
        sourceinfo.write_bytes(b"\x00\x01SOURCEINFO\x00/Users/someone/src/A.swift\x00")
        self.assert_only_among("paths")

    def test_loose_headers_as_an_absolute_link_to_the_tree(self):
        # Review v1, A-2: the same bytes, read through a link to the builder's tree.
        shutil.rmtree(self.dist / "include" / "NativeToolkitC")
        (self.dist / "include" / "NativeToolkitC").symlink_to(self.root / check_mac_dist.HEADERS_IN_TREE)
        output = self.assert_only_among("links", "headers", "paths")
        self.assertIn("FAIL links", output)
        self.assertIn("FAIL headers", output)

    def test_a_header_as_a_relative_link(self):
        header = self.dist / "include" / "NativeToolkitC" / "Share.h"
        header.unlink()
        header.symlink_to("../../" + check_mac_dist.XCFRAMEWORK_NAME[CAPI] + f"-{VERSION}.xcframework/"
                          + check_mac_dist.SLICE + "/MacLibraryCApi.framework/Headers/NativeToolkitC/Share.h")
        self.assert_only_among("links", "headers")

    def test_a_loose_header_as_a_broken_link(self):
        # Review v2, B-5: the links are checked first, and a check that then reads through the link fails under its
        # role, with no traceback and no path.
        header = self.dist / "include" / "NativeToolkitC" / "Clipboard.h"
        header.unlink()
        header.symlink_to("Missing.h")
        output = self.assert_only_among("links", "headers")
        self.assertIn("broken", output)
        self.assertNotIn("Traceback", output)
        self.assertNotIn(str(self.root), output)

    def test_an_early_error_names_no_path(self):
        finished = subprocess.run([sys.executable, str(CHECKER), "--root", str(self.root)], capture_output=True, text=True)
        self.assertEqual(1, finished.returncode)
        self.assertIn("under <root>", finished.stderr)
        self.assertNotIn(str(self.root), finished.stdout + finished.stderr)

    def test_a_link_out_of_the_distributable(self):
        (self.contents(LIBRARY) / "Resources" / "Notes").symlink_to("../../../../../../../outside")
        output = self.assert_only_among("links", "signable")
        self.assertIn("out of the distributable", output)

    def test_a_broken_link_in_a_framework(self):
        (self.contents(CAPI) / "Resources" / "Missing").symlink_to("Nothing")
        output = self.assert_only_among("links", "signable")
        self.assertIn("broken", output)

    def test_a_resource_with_a_utf16_home_folder(self):
        (self.contents(CAPI) / "Resources" / "Notes.txt").write_bytes(b"\xff\xfe" + "/Users/someone/src".encode("utf-16-le"))
        self.assert_only_among("paths")

    def test_a_binary_plist_resource_with_a_home_folder(self):
        (self.contents(LIBRARY) / "Resources" / "Build.plist").write_bytes(
            plistlib.dumps({"BuildRoot": "/Users/someone/src"}, fmt=plistlib.FMT_BINARY))
        self.assert_only_among("paths")

    def test_a_utf16_xml_plist_resource_with_character_references(self):
        (self.contents(LIBRARY) / "Resources" / "Build.plist").write_bytes(
            b"\xff\xfe" + BuilderPathFormsTest.XML.encode("utf-16-le"))
        self.assert_only_among("paths")

    def test_a_zip_resource_with_a_home_folder(self):
        (self.contents(LIBRARY) / "Resources" / "Extra.zip").write_bytes(
            BuilderPathFormsTest.zipped({"notes.json": b'{"p": "\\u002fUsers\\u002fsomeone"}'}))
        output = self.assert_only_among("paths")
        self.assertIn("Extra.zip!notes.json", output)

    def test_a_binary_that_names_a_home_folder(self):
        # A path inside the Mach-O (as strings would print it): here a run path, which the rpath check also fails.
        self.tool("install_name_tool", "-add_rpath", "/Users/someone/DerivedData/Build/Products/Release",
                  str(self.binary(CAPI)))
        output = self.assert_only_among("paths", "rpath")
        self.assertIn("FAIL paths", output)
        self.assertIn("MacLibraryCApi.framework/Versions/A/MacLibraryCApi", output)
        # Review v1, B-5: the rpath check's message does not print the path either.
        self.assertNotIn("someone", output)
        self.assertNotIn(str(self.root), output)


if __name__ == "__main__":
    unittest.main()
