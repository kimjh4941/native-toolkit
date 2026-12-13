"""Tests for assemble_version.py and site_archive.py. Run: python3 -m unittest discover -s website/scripts/tests"""
import io
import json
import os
import pathlib
import subprocess
import tarfile
import tempfile
import unittest
import unittest.mock

from support import COMMIT, ROOTS, World
import assemble_version
import site_archive
from site_common import INFO_KEYS, Stop, sha256_file


def remove(name):
    return lambda folder: (folder / name).unlink()


def replace(name, old, new):
    def edit(folder):
        text = (folder / name).read_text(encoding="utf-8")
        assert old in text
        (folder / name).write_text(text.replace(old, new), encoding="utf-8")
    return edit


class Assemble(World):
    def unpacked(self, archive, version="1.2.0"):
        return site_archive.unpack(archive, version, pathlib.Path(tempfile.mkdtemp(dir=self.tmp)))

    def test_what_a_version_holds(self):
        tree = self.unpacked(self.build("1.2.0"))
        info = json.loads((tree / "build-info.json").read_text())
        site_archive.check_info(info, "1.2.0", 1, COMMIT)
        self.assertEqual(info["api"], ROOTS)
        self.assertEqual((info["api_build"]["tag"], info["api_build"]["tools"]), ("docs/1.2.0-1", {"doxygen": "1"}))
        self.assertEqual(site_archive.pages_of(tree), {
            "index.html": "en", "guide/one/index.html": "en", "guide/only-here/index.html": "en",
            "ja/index.html": "ja", "ja/guide/one/index.html": "ja", "ko/index.html": "ko", "ko/guide/one/index.html": "ko"})
        self.assertIn('url=/native-toolkit/1.2.0/api/x/swift/documentation/x/"', (tree / "api/x/swift/index.html").read_text())
        self.assertEqual((tree / "api/x/c/index.html").read_text(), "api")

    def test_the_same_input_gives_the_same_bytes(self):
        archive = self.build("1.2.0")
        with tarfile.open(archive) as tar:
            self.assertEqual(tar.getnames(), sorted(tar.getnames()))  # not the order the disk gives
        first = sha256_file(archive)
        self.assertEqual(sha256_file(self.build("1.2.0")), first)

    def test_a_revision_keeps_the_api_of_the_earlier_one(self):
        first = self.build("1.2.0", edit_api=replace("x/c/deep.html", "api", "the first api"))
        tree = self.unpacked(self.build("1.2.0", 2, api_from=first))
        self.assertEqual((tree / "api/x/c/deep.html").read_text(), "the first api")
        self.assertStops("not the one of the earlier revision", self.build, "1.2.0", 3, api_from=first, roots=ROOTS[:1])

    def test_how_the_trees_are_made_is_not_recorded(self):
        roots = [{**root, "make": {"sources": ["x"]}} for root in ROOTS]
        self.assertEqual(site_archive.read_info(self.build("1.2.0", roots=roots), "1.2.0")["api"], ROOTS)

    def test_the_second_archive_is_docc_own_output(self):
        archive = self.build("1.2.0")
        docc = archive.with_name("docc-1.2.0-1.tar.gz")
        with tarfile.open(docc) as tar:
            self.assertEqual(tar.getnames(), ["docc/X.doccarchive/data/init(x:).json"])
        build = site_archive.read_info(archive, "1.2.0")["api_build"]
        self.assertEqual(build["docc"], {"name": docc.name, "sha256": sha256_file(docc)})
        # a later revision has none, and says where the API reference came from, however many lie between
        second = self.build("1.2.0", 2, api_from=archive)
        third = self.build("1.2.0", 3, api_from=second)
        self.assertEqual([p.name for p in third.parent.iterdir()], [third.name])
        self.assertEqual(site_archive.read_info(third, "1.2.0")["api_build"], build)

    def test_an_api_reference_made_for_something_else_stops(self):
        self.assertStops("made for 1.3.0 from", self.build, "1.2.0", version_made="1.3.0")
        self.assertStops("from " + "b" * 40, self.build, "1.2.0", commit_made="b" * 40)
        self.assertStops("is a trial: made with --any-tools", self.build, "1.2.0", trial=["made with --any-tools"])
        self.assertStops("has the trees ['x/c']", self.build, "1.2.0", public_names={"x/c": 1})

    def test_a_page_that_could_not_be_published_stops_now(self):
        for name in ("migrate_2_0", "Big", "v1.2"):
            def add(site, name=name):
                (site / name).mkdir()
                (site / name / "index.html").write_text((site / "index.html").read_text())
            with self.subTest(name=name):
                self.assertStops(f"names '{name}/index.html'", self.build, "1.2.0", edit=add)

    def test_a_revision_keeps_even_the_redirect_of_docc(self):
        first = self.build("1.2.0")
        with unittest.mock.patch.object(assemble_version, "redirect_page", lambda target: "another form"):
            tree = self.unpacked(self.build("1.2.0", 2, api_from=first))
        self.assertIn("http-equiv", (tree / "api/x/swift/index.html").read_text())

    def test_the_check_of_the_pages_decides(self):
        seen = {}
        def run(command, env, **_):
            seen.update(command=command, version=env["SITE_VERSION"])
            return subprocess.CompletedProcess(command, seen["code"], "PROBLEM x", "")
        for code in (0, 1):
            seen["code"] = code
            with unittest.mock.patch.object(assemble_version.subprocess, "run", run):
                check = assemble_version.check_assembled("1.2.0")
                if code:
                    self.assertStops("found problems", check, self.tmp)
                else:
                    check(self.tmp)
        self.assertEqual((seen["version"], "--assembled" in seen["command"]), ("1.2.0", True))

    def test_the_command_checks_the_pages(self):
        tag = ["--tag", "docs/1.2.0-1", "--commit", COMMIT, "--out", str(self.tmp / "out")]
        for wrong in ([], ["--api", "x", "--api-from", "x"]):
            with self.subTest(wrong=wrong), self.assertRaises(SystemExit):
                self.said(assemble_version.main, tag + wrong)
        # the small version is not what the real source expects, so the real check must refuse it
        site, api = self.site("1.2.0"), self.api()
        with unittest.mock.patch.object(assemble_version, "api_roots", lambda: ROOTS):
            code, said = self.said(assemble_version.main, tag + ["--site", str(site), "--api", str(api)])
        self.assertEqual(code, 1)
        self.assertIn("check_site.py --assembled found problems", said)
        self.assertEqual(list((self.tmp / "out").glob("*.gz")), [])

    def linked_root(self, api):
        """A DocC root page that is a link: the tool rewrites that page, and must not write through the link."""
        (self.tmp / "outside.html").write_text("outside")
        (api / "x/swift/index.html").unlink()
        os.symlink(self.tmp / "outside.html", api / "x/swift/index.html")

    def test_what_stops(self):
        for reason, change in (
            ("x/c has no deep.html", {"edit_api": remove("x/c/deep.html")}),
            ("x/swift has no documentation/x/index.html", {"edit_api": remove("x/swift/documentation/x/index.html")}),
            ("x/swift has no data/x.json", {"edit_api": remove("x/swift/data/x.json")}),
            ("symbolic links", {"edit_api": lambda f: os.symlink("deep.html", f / "x/c/link.html")}),
            ("symbolic links", {"edit": lambda f: os.symlink("image.webp", f / "link.webp")}),
            ("symbolic links", {"edit_api": self.linked_root}),
            ("no built site", {"edit": remove("index.html")}),
            ("already has an api/", {"edit": lambda f: (f / "api").mkdir()}),
            ("0 empty version notices", {"edit": replace("ja/index.html", " hidden></div>", "></div>")}),
            ("2 canonical links", {"edit": replace("ja/index.html", "<title>", '<link rel="canonical" href="x"/><title>')}),
            ("0 og:url", {"edit": replace("ja/index.html", "og:url", "og:link")}),
            ("its language is fr", {"edit": replace("ja/index.html", 'lang="ja"', 'lang="fr"')}),
        ):
            with self.subTest(reason=reason):
                self.assertStops(reason, self.build, "1.2.0", **change)
        self.assertEqual((self.tmp / "outside.html").read_text(), "outside")
        self.assertStops("not a documentation tag", self.build, "1.2")


class Unpack(World):
    def archive(self, *entries):
        """A tar.gz of (name, type) entries, each holding one byte."""
        path = self.tmp / "made.tar.gz"
        with tarfile.open(path, "w:gz") as tar:
            for name, kind in entries:
                entry = tarfile.TarInfo(name)
                entry.type, entry.linkname = kind, "x"
                entry.size = 1 if kind == tarfile.REGTYPE else 0
                tar.addfile(entry, io.BytesIO(b"x"))
        return path

    def stops(self, reason, archive, **more):
        self.assertStops(reason, site_archive.unpack, archive, "1.2.0", self.tmp / "site", **more)

    def test_only_plain_files_under_the_version(self):
        good = ("native-toolkit/1.2.0/a", tarfile.REGTYPE)
        for name in ("native-toolkit/1.3.0/a", "/native-toolkit/1.2.0/a", "native-toolkit/1.2.0/../../a", "a",
                     "native-toolkit/1.2.0/./a", "native-toolkit/1.2.0//a"):
            with self.subTest(name=name):
                self.stops("a file outside", self.archive(good, (name, tarfile.REGTYPE)))
        for kind in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE):
            with self.subTest(kind=kind):
                self.stops("not a plain file", self.archive(good, ("native-toolkit/1.2.0/b", kind)))
        self.stops("twice", self.archive(good, good))
        self.stops("more than 1 bytes", self.archive(good, ("native-toolkit/1.2.0/b", tarfile.REGTYPE)), max_bytes=1)
        self.stops("cannot read its records", self.archive(good))
        (self.tmp / "cut.tar.gz").write_bytes(self.build("1.2.0").read_bytes()[:300])
        self.stops("cannot unpack", self.tmp / "cut.tar.gz")
        spoiled = bytearray(self.build("1.2.0").read_bytes())
        spoiled[200:220] = bytes(20)
        (self.tmp / "cut.tar.gz").write_bytes(spoiled)
        self.stops("cut.tar.gz", self.tmp / "cut.tar.gz")

    def test_files_that_are_not_those_that_were_built(self):
        for reason, change in (
            ("does not list: ['extra']", lambda t: (t / "extra").write_text("x")),
            ("not there: ['image.webp']", lambda t: (t / "image.webp").unlink()),
            ("image.webp is not the file", lambda t: (t / "image.webp").write_text("imagE\n")),
            ("not the one build-info.json names", lambda t: (t / "build-files.json").write_text("{}")),
        ):
            with self.subTest(reason=reason):
                folder = pathlib.Path(tempfile.mkdtemp(dir=self.tmp))
                tree = site_archive.unpack(self.build("1.2.0"), "1.2.0", folder)
                change(tree)
                self.assertStops(reason, site_archive.check_files, tree, "x")

    def test_info_of_another_build(self):
        info = site_archive.read_info(self.build("1.2.0"), "1.2.0")
        for reason, args in (("says it is", ("1.2.0", 2, COMMIT)), ("but the tag names", ("1.2.0", 1, "b" * 40))):
            with self.subTest(reason=reason), self.assertRaises(Stop) as caught:
                site_archive.check_info(info, *args)
            self.assertIn(reason, str(caught.exception))
        site_archive.check_info({**info, "more": 1}, "1.2.0", 1, COMMIT)  # a later tool may record more
        for key in INFO_KEYS:
            with self.subTest(without=key):
                self.assertStops("does not have all of the keys", site_archive.check_info,
                                 {k: v for k, v in info.items() if k != key}, "1.2.0", 1, COMMIT)
        for contract in (2, True, "1"):
            with self.subTest(contract=contract):
                self.assertStops(f"contract {contract!r}", site_archive.check_info, {**info, "contract": contract}, "1.2.0", 1, COMMIT)

    def test_the_list_of_pages_is_not_trusted(self):
        tree = site_archive.unpack(self.build("1.2.0"), "1.2.0", self.tmp / "site")
        page = {"path": "guide/one/index.html", "lang": "en"}
        for reason, listed in (
            ("has no list", []), ("has no list", {"pages": []}), ("not a path and a language", {"pages": ["index.html"]}),
            ("not a page of the version", {"pages": [{**page, "path": "../1.2.0/index.html"}]}),
            ("not a page of the version", {"pages": [{**page, "path": "/index.html"}]}),
            ("not a page of the version", {"pages": [{**page, "path": "</script>/index.html"}]}),
            ("not a page of the version", {"pages": [{**page, "path": "api/x/c/index.html"}]}),
            ("not a page of the version", {"pages": [{**page, "path": "none/index.html"}]}),
            ("in the language 'fr'", {"pages": [{**page, "lang": "fr"}]}), ("twice", {"pages": [page, page]}),
        ):
            with self.subTest(listed=listed):
                (tree / "build-pages.json").write_text(json.dumps(listed))
                self.assertStops(reason, site_archive.pages_of, tree)


if __name__ == "__main__":
    unittest.main()
