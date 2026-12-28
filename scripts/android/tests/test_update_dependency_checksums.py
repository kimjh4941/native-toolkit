"""Self-tests of scripts/android/update_dependency_checksums.py, without a build, and of the file it writes."""

import contextlib
import io
import re
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/android"))
import update_dependency_checksums as tool  # noqa: E402

A, B = "a" * 64, "b" * 64


def component(module, *files):
    group, name, version = module.split(":")
    inside = "".join(f'<artifact name="{file}"><sha256 value="{value}" origin="x"/></artifact>' for file, value in files)
    return f'<component group="{group}" name="{name}" version="{version}">{inside}</component>'


def document(*components):
    return tool.EMPTY.replace("<components/>", f"<components>{''.join(components)}</components>")


class Checksums(unittest.TestCase):

    def test_what_is_compared(self):
        before = tool.checksums(document(component("g:n:1", ("n.jar", A), ("n.pom", A)), component("g:old:1", ("o.jar", A))))
        after = tool.checksums(document(component("g:n:1", ("n.jar", B), ("n.pom", A), ("n.module", B)), component("g:n:2", ("n.jar", B))))
        self.assertEqual(tool.compare(before, after), (["g:n:1 n.jar"], ["g:n:2"], ["g:old:1"]))

    def test_only_one_sha256_can_be_read(self):
        for inside in ("", '<md5 value="1"/>', f'<sha256 value="{A}"/><sha1 value="1"/>', f'<sha256 value="{A}"><also-trust value="{B}"/></sha256>'):
            with self.assertRaises(ValueError, msg=inside):
                tool.checksums(f'<component group="g" name="n" version="1"><artifact name="n.jar">{inside}</artifact></component>')


class Command(unittest.TestCase):

    def run_with(self, kept, written, codes=(0, 0)):
        """(exit status, what it printed, the file afterwards), with builds that write [written] and end with [codes]."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / tool.FILE
        path.parent.mkdir(parents=True)
        if kept is not None:
            path.write_text(kept, encoding="utf-8")
        homes, answers = [], list(codes)

        def gradle(home, *arguments):
            self.assertEqual(list(home.iterdir()), [], "not an empty cache")
            homes.append(home)
            if "--write-verification-metadata" in arguments:
                self.assertEqual(path.read_text(encoding="utf-8"), tool.EMPTY)
                path.write_text(written, encoding="utf-8")
            return answers.pop(0)
        said = io.StringIO()
        with unittest.mock.patch.multiple(tool, ROOT=Path(folder.name), gradle=gradle), contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
            code = tool.main([])
        self.assertTrue(homes and not any(home.exists() for home in homes))
        return code, said.getvalue(), path.read_text(encoding="utf-8") if path.exists() else None

    def test_a_new_version_is_written(self):
        old, new = document(component("g:n:1", ("n.jar", A))), document(component("g:n:2", ("n.jar", B)))
        code, said, after = self.run_with(old, new)
        self.assertEqual((code, after), (0, new))
        self.assertIn("added: 1\n  g:n:2\nremoved: 1\n  g:n:1\n", said)

    def test_the_file_stays_when_something_is_wrong(self):
        old = document(component("g:n:1", ("n.jar", A)))
        other = document(component("g:n:1", ("n.jar", B)))
        self.assertIn("the same version has another checksum", self.run_with(old, other)[1])
        for kept, written, codes in ((old, other, (0, 0)), (old, old, (1,)), (old, old, (0, 1)), (old, document(), (0, 0)), (None, old, (1,))):
            code, _, after = self.run_with(kept, written, codes)
            self.assertEqual((code, after), (1, kept), codes)


class File(unittest.TestCase):

    def test_the_file_in_the_tree(self):
        text = (ROOT / tool.FILE).read_text(encoding="utf-8")
        head = lambda document: re.sub(r"\s+", " ", document.split("<components")[0])  # noqa: E731
        self.assertEqual(head(text), head(tool.EMPTY), "the configuration is not that of the script")
        modules = {module for module, _ in tool.checksums(text)}
        self.assertGreater(len(modules), 300)
        versions = (ROOT / "android/gradle/libs.versions.toml").read_text(encoding="utf-8")
        for name, module in (("agp", "com.android.tools.build:gradle"), ("kotlin", "org.jetbrains.kotlin:kotlin-gradle-plugin"), ("androidxMedia", "androidx.media:media")):
            version = re.search(rf'^{name} = "([^"]+)"', versions, re.M)[1]
            self.assertIn(f"{module}:{version}", modules)

    def test_nothing_turns_it_off(self):
        for path in ("android/gradle.properties", "scripts/android/test_android.sh", "scripts/android/build_android_library_aar.sh", "scripts/common/check_api.py", "website/scripts/build_api.py"):
            self.assertNotIn("dependency-verification", (ROOT / path).read_text(encoding="utf-8").replace("dependency.verification", "dependency-verification"), path)


if __name__ == "__main__":
    unittest.main()
