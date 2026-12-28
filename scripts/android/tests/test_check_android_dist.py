"""Break each check of the Android dist checker and confirm it notices.

Each case builds a temporary repository: the tree's C headers and version
catalog, and a dist/<release>/android/ made from the publications the build
left in android/build/m2 (scripts/android/build_android_library_aar.sh --m2, or the
publish tasks). It makes one change and asserts that the named check fails and
the others pass. The real tree and the real dist/ are never touched. Without a
build there is nothing real to break, so the cases are skipped.

Run: python3 -m unittest discover -s scripts/android/tests -p test_check_android_dist.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ('android', 'common')]
import check_android_dist  # noqa: E402
from check_c_abi_contract_android import find_ndk_tool  # noqa: E402
import dist_source  # noqa: E402

CHECKER = ROOT / "scripts" / "android" / "check_android_dist.py"
M2 = ROOT / "android" / "build" / "m2"
GROUP_DIR = "io/github/kimjh4941"
HEADERS = "android/android_library_capi/src/main/cpp/include/NativeToolkitC"
VERSIONS = "android/gradle/libs.versions.toml"
DOCS = "website/src/content/docs"


def built_release():
    folder = M2 / GROUP_DIR / "android-native-toolkit-capi"
    versions = sorted(path.name for path in folder.glob("*") if path.is_dir()) if folder.exists() else []
    return versions[-1] if versions else None


RELEASE = built_release()
# scripts/android/test_android.sh sets this after it published android/build/m2: a run without the
# fixture is then a failure, not a skip that would pass without checking anything.
REQUIRE_FIXTURE = os.environ.get("NTK_REQUIRE_DIST_FIXTURE") == "1"


def failures(output):
    return [line.strip() for line in output.splitlines() if line.strip().startswith("FAIL")]


def rewrite_zip(path, name, data):
    """Replaces (or with None removes) one entry of an archive."""
    with zipfile.ZipFile(path) as archive:
        entries = {item: archive.read(item) for item in archive.namelist()}
    if data is None:
        entries = {item: value for item, value in entries.items() if not item.startswith(name)}
    else:
        entries[name] = data
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for item, value in entries.items():
            archive.writestr(item, value)


@unittest.skipIf(RELEASE is None and not REQUIRE_FIXTURE,
                 "no android/build/m2: build the AARs with --m2 (or the publish tasks) first")
class AndroidDistCheckTest(unittest.TestCase):
    LANGUAGES = ("", "ja/", "ko/")

    def setUp(self):
        if RELEASE is None:
            self.fail("no android/build/m2, and NTK_REQUIRE_DIST_FIXTURE=1 asks for it")
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        shutil.copytree(ROOT / HEADERS, self.root / HEADERS)
        (self.root / VERSIONS).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / VERSIONS, self.root / VERSIONS)
        self.dist = self.root / "dist" / RELEASE / "android"
        shutil.copytree(M2, self.dist / "m2")
        for artifact in ("android-native-toolkit", "android-native-toolkit-capi"):
            shutil.copy(self.dist / "m2" / GROUP_DIR / artifact / RELEASE / f"{artifact}-{RELEASE}.aar",
                        self.dist / f"{artifact}-{RELEASE}.aar")
        shutil.copytree(ROOT / HEADERS, self.dist / "include" / "NativeToolkitC")
        for name in ("LICENSE", "THIRD-PARTY-NOTICES.txt"):
            shutil.copy(ROOT / name, self.root / name)
            shutil.copy(ROOT / name, self.dist / name)
        # The site's Android introduction in three languages, its release being the one checked here.
        for language in self.LANGUAGES:
            target = self.root / DOCS / f"{language}guide/android/index.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / DOCS / f"{language}guide/android/index.md", target)
        release = json.loads((ROOT / "website/release.json").read_text(encoding="utf-8"))
        release["release"] = RELEASE
        (self.root / "website/release.json").write_text(json.dumps(release), encoding="utf-8")

        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def built(self):
        """The record a full build leaves. The cases break one thing of a build that is of this tree."""
        dist_source.begin(self.root, "android", self.dist, "1")
        dist_source.end(self.root, "android", self.dist, "1")

    def run_checker(self, *extra, built=True):
        if built:
            self.built()
        finished = subprocess.run([sys.executable, str(CHECKER), RELEASE, "--root", str(self.root), *extra],
                                  capture_output=True, text=True)
        return finished.returncode, finished.stdout + finished.stderr

    def assert_only(self, prefix, *extra):
        code, output = self.run_checker(*extra)
        failed = failures(output)
        self.assertEqual(1, code, output)
        self.assertTrue(failed, output)
        for line in failed:
            self.assertTrue(line.startswith(f"FAIL {prefix}"), f"unexpected failure: {line}\n{output}")

    def assert_only_among(self, prefixes):
        """Only checks named by prefixes fail, and the first of them does."""
        code, output = self.run_checker()
        failed = failures(output)
        self.assertEqual(1, code, output)
        self.assertTrue(any(line.startswith(f"FAIL {prefixes[0]}") for line in failed), output)
        for line in failed:
            self.assertTrue(any(line.startswith(f"FAIL {p}") for p in prefixes), f"unexpected failure: {line}\n{output}")

    def capi_aar(self):
        return self.dist / f"android-native-toolkit-capi-{RELEASE}.aar"

    def rewrite_capi(self, name, data):
        """The same change in dist/ and in m2/, so that only the check under test sees it. m2/ gets a
        copy: the entries carry the time they were written, so two rewrites can differ."""
        rewrite_zip(self.capi_aar(), name, data)
        shutil.copy(self.capi_aar(), self.dist / "m2" / GROUP_DIR / "android-native-toolkit-capi" / RELEASE /
                    f"android-native-toolkit-capi-{RELEASE}.aar")

    def pom(self, artifact):
        return self.dist / "m2" / GROUP_DIR / artifact / RELEASE / f"{artifact}-{RELEASE}.pom"

    def edit(self, path, old, new):
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text, f"the case's anchor is gone from {path}")
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def test_an_intact_distribution_passes(self):
        code, output = self.run_checker()
        self.assertEqual(0, code, output)
        self.assertEqual([], failures(output))

    def test_a_source_changed_after_the_build_fails_source(self):
        self.built()
        (self.root / HEADERS).parents[1].joinpath("added.cpp").write_text("int added;\n")
        code, output = self.run_checker(built=False)
        self.assertEqual((1, 1), (code, len(failures(output))), output)
        self.assertIn("changed after the build: android/android_library_capi/src/main/cpp/added.cpp", failures(output)[0])

    def test_a_build_without_the_record_fails_source(self):
        code, output = self.run_checker(built=False)
        self.assertEqual((1, 1), (code, len(failures(output))), output)
        self.assertIn("FAIL source: ", failures(output)[0])

    def test_a_missing_licence_fails_licence(self):
        (self.dist / "THIRD-PARTY-NOTICES.txt").unlink()
        self.assert_only("licence")
        shutil.copy(ROOT / "THIRD-PARTY-NOTICES.txt", self.dist)
        self.rewrite_capi("LICENSE", b"other")
        self.assert_only("licence")
        self.rewrite_capi("LICENSE", (ROOT / "LICENSE").read_bytes())
        (self.dist / "LICENSE").unlink()
        (self.dist / "LICENSE").symlink_to("../../../LICENSE")
        self.assert_only("licence")

    def test_a_name_that_is_twice_in_an_archive_is_not_read(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with zipfile.ZipFile(self.root / "twice.zip", "w") as archive:
                archive.writestr("LICENSE", "other")
                archive.writestr("LICENSE", "right")
        self.assertIsNone(check_android_dist.zip_entries(self.root / "twice.zip"))

    def test_a_tool_that_fails_tells_no_symbols(self):
        tool = self.root / "readelf"
        tool.write_text("#!/bin/bash\necho 'Build ID: 00ff'\nexit 1\n")
        tool.chmod(0o755)
        self.assertIn("failed", check_android_dist.symbols_problem(str(tool), "a", "b"))

    def test_a_prefab_library_without_debug_symbols_fails_native(self):
        name = "prefab/modules/ntk/libs/android.arm64-v8a/libntk.so"
        with zipfile.ZipFile(self.capi_aar()) as archive:
            self.rewrite_capi(name, archive.read("jni/arm64-v8a/libntk.so"))
        self.assert_only("native")

    def test_a_path_of_the_builder_fails_paths(self):
        (self.dist / "include/notes.txt").write_text("made in /Users/somebody/toolkit")
        self.assert_only("paths")

    def test_a_missing_maven_repository_fails_files(self):
        shutil.rmtree(self.dist / "m2")
        code, output = self.run_checker()
        self.assertEqual(1, code)
        self.assertTrue(any(line.startswith("FAIL files") for line in failures(output)), output)

    def test_a_changed_shipped_header_fails_headers(self):
        self.edit(self.dist / "include/NativeToolkitC/Share.h", "#define", "#  define")
        self.assert_only("headers")

    def test_a_missing_shipped_header_fails_headers(self):
        (self.dist / "include/NativeToolkitC/Dialog.h").unlink()
        self.assert_only("headers")

    def test_a_header_changed_in_the_tree_after_the_build_fails_headers(self):
        self.edit(self.root / HEADERS / "Common.h", "#define", "#  define")
        code, output = self.run_checker()
        self.assertEqual(1, code)
        self.assertTrue(any(line.startswith("FAIL headers") for line in failures(output)), output)

    def test_another_package_name_fails_prefab(self):
        with zipfile.ZipFile(self.capi_aar()) as archive:
            package = archive.read("prefab/prefab.json").decode()
        self.rewrite_capi("prefab/prefab.json", package.replace('"ntk"', '"capi"').encode())
        self.assert_only("prefab")

    def test_a_static_stl_fails_prefab(self):
        name = "prefab/modules/ntk/libs/android.arm64-v8a/abi.json"
        with zipfile.ZipFile(self.capi_aar()) as archive:
            info = archive.read(name).decode()
        self.assertIn('"none"', info)
        self.rewrite_capi(name, info.replace('"none"', '"c++_static"').encode())
        self.assert_only("prefab")

    def test_a_missing_abi_fails_prefab_and_native(self):
        self.rewrite_capi("prefab/modules/ntk/libs/android.x86_64/", None)
        code, output = self.run_checker()
        failed = failures(output)
        self.assertEqual(1, code)
        self.assertTrue(any(line.startswith("FAIL prefab") for line in failed), output)
        self.assertTrue(any(line.startswith("FAIL native: x86_64") for line in failed), output)

    def test_another_library_in_jni_fails_native(self):
        with zipfile.ZipFile(self.capi_aar()) as archive:
            other = archive.read("jni/x86_64/libntk.so")
        self.rewrite_capi("jni/arm64-v8a/libntk.so", other)
        code, output = self.run_checker()
        self.assertEqual(1, code)
        self.assertTrue(any(line.startswith("FAIL native: arm64-v8a") for line in failures(output)), output)

    def test_another_artifact_id_fails_m2(self):
        self.edit(self.pom("android-native-toolkit-capi"), "<artifactId>android-native-toolkit-capi</artifactId>",
                  "<artifactId>ntk</artifactId>")
        self.assert_only("m2")

    def test_a_capi_pom_on_another_version_of_the_kotlin_api_fails_m2(self):
        pom = self.pom("android-native-toolkit-capi")
        text = pom.read_text(encoding="utf-8")
        changed = re.sub(r"(<artifactId>android-native-toolkit</artifactId>\s*<version>)[^<]+", r"\g<1>0.0.1", text)
        self.assertNotEqual(text, changed, "the case's anchor is gone")
        pom.write_text(changed, encoding="utf-8")
        self.assert_only("m2")

    def test_a_newer_kotlin_stdlib_fails_m2(self):
        pom = self.pom("android-native-toolkit")
        text = pom.read_text(encoding="utf-8")
        changed = re.sub(r"(<artifactId>kotlin-stdlib</artifactId>\s*<version>)[^<]+", r"\g<1>2.4.20", text)
        self.assertNotEqual(text, changed, "the case's anchor is gone")
        pom.write_text(changed, encoding="utf-8")
        self.assert_only("m2")

    def test_a_newer_kotlin_stdlib_in_the_module_metadata_fails_m2(self):
        # Gradle reads the .module file before the POM, so a POM that is right is not enough.
        metadata = self.pom("android-native-toolkit-capi").with_suffix(".module")
        text = metadata.read_text(encoding="utf-8")
        changed = re.sub(r'("module": "kotlin-stdlib",\s*"version": \{\s*"requires": ")[^"]+', r"\g<1>2.4.20", text)
        self.assertNotEqual(text, changed, "the case's anchor is gone")
        metadata.write_text(changed, encoding="utf-8")
        self.assert_only_among(("m2", "manual"))  # the manual check reads the same metadata

    def test_a_coverage_build_fails_m2(self):
        jar = io.BytesIO()
        with zipfile.ZipFile(jar, "w") as classes:
            classes.writestr("com/example/A.class", b"\xca\xfe\xba\xbe org/jacoco/agent/rt/internal/Offline")
        self.rewrite_capi("classes.jar", jar.getvalue())
        self.assert_only("m2")

    def test_a_pom_that_names_the_coverage_library_fails_m2(self):
        self.edit(self.pom("android-native-toolkit"), "</dependencies>", "<!-- org.jacoco.agent --></dependencies>")
        self.assert_only("m2")

    def test_a_library_that_registers_something_for_exit_fails_native(self):
        # A static with a destructor imports __cxa_atexit. Renaming the import malloc to atexit (same
        # length) in both copies gives such a library and keeps jni/ and Prefab alike.
        for path in ("jni/arm64-v8a/libntk.so", "prefab/modules/ntk/libs/android.arm64-v8a/libntk.so"):
            with zipfile.ZipFile(self.capi_aar()) as archive:
                library = archive.read(path)
            self.assertIn(b"\0malloc\0", library, "the case's anchor is gone")
            self.rewrite_capi(path, library.replace(b"\0malloc\0", b"\0atexit\0"))
        self.assert_only("native: arm64-v8a")

    def test_a_library_that_imports_cxa_atexit_fails_native(self):
        # The name a static with a destructor really brings in; pthread_once has its length.
        for path in ("jni/arm64-v8a/libntk.so", "prefab/modules/ntk/libs/android.arm64-v8a/libntk.so"):
            with zipfile.ZipFile(self.capi_aar()) as archive:
                library = archive.read(path)
            self.assertIn(b"\0pthread_once\0", library, "the case's anchor is gone")
            self.rewrite_capi(path, library.replace(b"\0pthread_once\0", b"\0__cxa_atexit\0"))
        self.assert_only("native: arm64-v8a")

    def assert_readelf_failing_on(self, option):
        """A readelf that fails for option alone: the checks that need its output fail, not pass."""
        real = find_ndk_tool("llvm-readelf")
        self.assertTrue(real and pathlib.Path(real).exists(), "no llvm-readelf for the case")
        fake = self.root / "readelf"
        fake.write_text(f'#!/bin/sh\nfor a in "$@"; do [ "$a" = {option} ] && exit 1; done\nexec "{real}" "$@"\n',
                        encoding="utf-8")
        fake.chmod(0o755)
        code, output = self.run_checker("--readelf", str(fake))
        failed = failures(output)
        self.assertEqual(1, code, output)
        self.assertTrue(failed, output)
        for line in failed:
            self.assertTrue(line.startswith("FAIL native: ") and f"{option} failed" in line, f"unexpected: {line}")

    def test_a_readelf_that_cannot_list_the_imports_fails_native(self):
        # Without the import list, "nothing run at exit" would hold for an empty list.
        self.assert_readelf_failing_on("--dyn-syms")

    def test_a_readelf_that_cannot_list_the_needed_libraries_fails_native(self):
        # Without the dynamic section, "no libc++_shared.so" would hold for an empty list.
        self.assert_readelf_failing_on("-dW")

    def test_a_capi_api_variant_without_dependencies_fails_m2(self):
        # A variant left with no dependencies at all must not drop out of the check.
        metadata = self.pom("android-native-toolkit-capi").with_suffix(".module")
        document = json.loads(metadata.read_text(encoding="utf-8"))
        api = [v for v in document["variants"] if v.get("attributes", {}).get("org.gradle.usage") == "java-api"]
        self.assertTrue(api and api[0].get("dependencies"), "the case's anchor is gone")
        api[0]["dependencies"] = []
        metadata.write_text(json.dumps(document), encoding="utf-8")
        self.assert_only("m2")

    def test_another_library_in_an_extra_jni_abi_fails_native(self):
        with zipfile.ZipFile(self.capi_aar()) as archive:
            library = archive.read("jni/arm64-v8a/libntk.so")
        self.rewrite_capi("jni/armeabi-v7a/libother.so", library)
        self.assert_only("native: jni/")

    def manual_index(self, language=""):
        return self.root / DOCS / f"{language}guide/android/index.md"

    def test_a_dependency_at_another_version_in_the_manual_fails_manual(self):
        self.edit(self.manual_index("ja/"), 'androidx.fragment:fragment:1.9.1', 'androidx.fragment:fragment:1.8.0')
        self.assert_only("manual")

    def test_a_dependency_missing_from_the_manual_fails_manual(self):
        self.edit(self.manual_index(), '    implementation("androidx.media:media:1.8.0")\n', '')
        self.assert_only("manual")

    def test_a_manual_without_the_marker_fails_manual(self):
        self.edit(self.manual_index("ko/"), "<!-- ntk-android-dependencies", "<!-- dependencies")
        self.assert_only("manual")

    def test_a_language_without_the_page_is_skipped(self):
        self.manual_index("ko/").unlink()
        code, output = self.run_checker()
        self.assertEqual(0, code, output)
        self.assertIn("OK   manual", output)
        self.assertIn("ko/guide/android/index.md (no page)", output)

    def test_a_translation_without_the_markers_section_is_skipped(self):
        # The section that holds the marker is not translated yet: the site shows English there.
        path = self.manual_index("ko/")
        text = path.read_text(encoding="utf-8")
        marker = text.index("<!-- ntk-android-dependencies")
        start = text.rindex("<!-- id: ", 0, marker)
        end = text.find("<!-- id: ", marker)
        path.write_text(text[:start] + (text[end:] if end >= 0 else ""), encoding="utf-8")
        code, output = self.run_checker()
        self.assertEqual(0, code, output)
        self.assertIn("OK   manual", output)
        self.assertIn("ko/guide/android/index.md (no section", output)

    def test_without_a_release_the_one_of_release_json_is_checked(self):
        # a newer dist folder must not be picked over the release the manual documents
        newer = self.root / "dist/9.9.9/android"
        newer.mkdir(parents=True)
        (newer / "android-native-toolkit-capi-9.9.9.aar").write_bytes(b"")
        self.built()
        finished = subprocess.run([sys.executable, str(CHECKER), "--root", str(self.root)], capture_output=True, text=True)
        self.assertEqual(0, finished.returncode, finished.stdout + finished.stderr)
        self.assertIn(f"Android distribution {RELEASE}", finished.stdout)

    def test_a_source_of_another_release_fails_manual(self):
        self.edit(self.root / "website/release.json", f'"release": "{RELEASE}"', '"release": "0.0.1"')
        self.assert_only("manual")

    def test_a_source_of_another_release_skips_manual_when_asked(self):
        self.edit(self.root / "website/release.json", f'"release": "{RELEASE}"', '"release": "0.0.1"')
        self.edit(self.manual_index(), '    implementation("androidx.media:media:1.8.0")\n', '')
        code, output = self.run_checker("--skip-manual")
        self.assertEqual(0, code, output)
        self.assertIn("SKIP manual", output)

    def test_an_extra_jni_abi_fails_native(self):
        # The C ABI is 64-bit only (README D-10), even when Prefab still lists two ABIs.
        with zipfile.ZipFile(self.capi_aar()) as archive:
            library = archive.read("jni/arm64-v8a/libntk.so")
        self.rewrite_capi("jni/armeabi-v7a/libntk.so", library)
        self.assert_only("native: jni/")

    def test_a_pom_without_kotlin_fails_m2(self):
        pom = self.pom("android-native-toolkit-capi")
        text = pom.read_text(encoding="utf-8")
        changed = re.sub(r"<dependency>\s*<groupId>org\.jetbrains\.kotlin</groupId>.*?</dependency>\s*", "", text, flags=re.S)
        self.assertNotEqual(text, changed, "the case's anchor is gone")
        pom.write_text(changed, encoding="utf-8")
        self.assert_only("m2")

    def test_module_metadata_without_kotlin_fails_m2(self):
        metadata = self.pom("android-native-toolkit").with_suffix(".module")
        data = json.loads(metadata.read_text(encoding="utf-8"))
        removed = 0
        for variant in data["variants"]:
            kept = [d for d in variant.get("dependencies", []) if d.get("group") != "org.jetbrains.kotlin"]
            removed += len(variant.get("dependencies", [])) - len(kept)
            if "dependencies" in variant:
                variant["dependencies"] = kept
        self.assertGreater(removed, 0, "the case's anchor is gone")
        metadata.write_text(json.dumps(data), encoding="utf-8")
        self.assert_only_among(("m2", "manual"))  # the manual check reads the same metadata

    def test_an_aar_in_m2_other_than_the_one_in_dist_fails_m2(self):
        aar = self.dist / f"android-native-toolkit-{RELEASE}.aar"
        rewrite_zip(aar, "extra.txt", b"rebuilt after publishing")
        self.assert_only("m2")

    def test_no_consumer_kotlin_version_fails_m2(self):
        self.edit(self.root / VERSIONS, "kotlinConsumer", "kotlinUser")
        self.assert_only("m2")


if __name__ == "__main__":
    unittest.main()
