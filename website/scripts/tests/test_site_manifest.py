"""Tests for site_manifest.py. Run: python3 -m unittest discover -s website/scripts/tests"""
import json
import pathlib
import tempfile
import unittest

from support import World
import site_manifest
from site_common import Stop

ROW = {"version": "1.2.0", "tag": "docs/1.2.0-1", "asset": "site-1.2.0-1.tar.gz", "sha256": "0" * 64}


def row(version, **more):
    return {"version": version, "tag": f"docs/{version}-1", "asset": f"site-{version}-1.tar.gz", "sha256": "0" * 64, **more}


def manifest(*rows, **change):
    return {"schema": 1, "keep_on_site": 3, "size_limit_mb": 700, "versions": list(rows), "before_website": ["1.0.0"], **change}


class Validate(unittest.TestCase):
    def test_what_is_right_passes(self):
        for good in (manifest(), manifest(ROW), manifest(row("1.2.0", on_site=False, reason="wrong errors")),
                     manifest(row("1.2.0", tag="docs/1.2.0-12", asset="site-1.2.0-12.tar.gz"))):
            site_manifest.validate(good)

    def test_what_is_wrong_stops_with_its_reason(self):
        for reason, bad in (
            ("exactly the keys", {**manifest(), "latest": "1.2.0"}),
            ("exactly the keys", []),
            ("schema 2", manifest(schema=2)),
            ("schema True", manifest(schema=True)),
            ("keep_on_site must be", manifest(keep_on_site=0)),
            ("keep_on_site must be", manifest(keep_on_site=11)),
            ("keep_on_site must be", manifest(keep_on_site=True)),
            ("keep_on_site must be", manifest(keep_on_site="3")),
            ("size_limit_mb must be", manifest(size_limit_mb=901)),
            ("must be lists", manifest(versions={})),
            ("not a version", manifest(before_website=["1.0"])),
            ("not a version", manifest(before_website=["01.0.0"])),
            ("listed twice", manifest(before_website=["1.0.0", "1.0.0"])),
            ("listed twice", manifest(ROW, ROW)),
            ("listed twice", manifest(row("1.0.0"))),
            ("which came after 1.2.0", manifest(ROW, before_website=["1.0.0", "1.10.0"])),
            ("a row must have", manifest({**ROW, "note": "x"})),
            ("a row must have", manifest({k: v for k, v in ROW.items() if k != "sha256"})),
            ("must be text", manifest({**ROW, "sha256": 0})),
            ("not a documentation tag", manifest({**ROW, "tag": "1.2.0"})),
            ("not a documentation tag", manifest({**ROW, "tag": "docs/1.2.0-0"})),
            ("has the tag", manifest({**ROW, "version": "1.3.0"})),
            ("the archive of", manifest({**ROW, "asset": "site-1.2.0-2.tar.gz"})),
            ("64 hexadecimal", manifest({**ROW, "sha256": "0" * 63})),
            ("and a reason", manifest(row("1.2.0", on_site=False))),
            ("and a reason", manifest(row("1.2.0", on_site=True, reason="x"))),
            ("and a reason", manifest(row("1.2.0", reason="x"))),
        ):
            with self.subTest(reason=reason, bad=bad), self.assertRaises(Stop) as caught:
                site_manifest.validate(bad)
            self.assertIn(reason, str(caught.exception))

    def test_a_key_twice_stops(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "versions.json"
            path.write_text(json.dumps(manifest(ROW))[:-1] + ', "versions": []}')  # a merge by hand that kept both
            with self.assertRaises(Stop) as caught:
                site_manifest.load(path)
        self.assertIn("['versions'] more than once", str(caught.exception))

    def test_the_real_file_is_valid(self):
        site_manifest.load()


class Select(unittest.TestCase):
    def select(self, *rows, keep=3):
        on_site, off_site = site_manifest.select(manifest(*rows, keep_on_site=keep))
        return [r["version"] for r in on_site], [r["version"] for r in off_site]

    def test_the_newest_by_number_not_by_text(self):
        self.assertEqual(self.select(row("1.9.0"), row("1.10.0"), row("1.2.0"), row("1.11.0")), (["1.11.0", "1.10.0", "1.9.0"], ["1.2.0"]))

    def test_a_version_taken_off_leaves_its_place_to_the_next(self):
        off = {"on_site": False, "reason": "x"}
        self.assertEqual(self.select(row("1.5.0"), row("1.4.0", **off), row("1.3.0"), row("1.2.0"), row("1.1.0")),
                         (["1.5.0", "1.3.0", "1.2.0"], ["1.4.0", "1.1.0"]))
        self.assertEqual(self.select(row("1.5.0", **off), row("1.4.0")), (["1.4.0"], ["1.5.0"]))  # 1.4.0 is the latest

    def test_nothing(self):
        self.assertEqual(self.select(), ([], []))


class Add(World):
    def add(self, tag):
        return site_manifest.add(self.root / "website/versions.json", tag)

    def rows(self):
        return json.loads((self.root / "website/versions.json").read_text())["versions"]

    def test_a_new_version_and_then_its_revision(self):
        first, second, other = self.published("1.2.0"), self.published("1.2.0", 2), self.published("1.10.0")
        self.add("docs/1.2.0-1")
        self.add("docs/1.10.0-1")
        self.assertEqual(self.rows(), [other, first])
        self.assertEqual(self.add("docs/1.2.0-2"), "1.2.0: docs/1.2.0-1 -> docs/1.2.0-2")
        self.assertEqual(self.rows(), [other, second])

    def test_a_reason_is_written_as_it_is(self):
        off = row("1.1.0", on_site=False, reason="@")
        self.manifest(versions=[off], before_website=["1.0.0"])
        new = self.published("1.2.0")
        self.add("docs/1.2.0-1")
        self.assertEqual(self.rows(), [new, off])

    def test_what_stops(self):
        self.published("1.2.0", draft=True)
        self.assertStops("still a draft", self.add, "docs/1.2.0-1")
        self.assertStops("there is no release", self.add, "docs/1.3.0-1")
        self.published("1.4.0")
        state = self.state()
        state["releases"]["docs/1.4.0-1"]["name"] = "[withdrawn] Docs 1.4.0"
        self.save(state)
        self.assertStops("is withdrawn", self.add, "docs/1.4.0-1")
        self.published("1.5.0")
        self.tag("docs/1.5.0-1", "b" * 40)
        self.assertStops("but the tag names", self.add, "docs/1.5.0-1")
        wrong = self.published("1.6.0")
        self.answer(wrong["asset"], digest="sha256:" + "0" * 64)
        self.assertStops("GitHub says", self.add, "docs/1.6.0-1")
        self.environment(FAKE_GH_DOWN="1")
        self.assertStops("cannot ask GitHub", self.add, "docs/1.5.0-1")
        self.assertEqual(self.rows(), [])


if __name__ == "__main__":
    unittest.main()
