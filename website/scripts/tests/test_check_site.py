"""Tests for the specification links of check_site.py: what MarkdownContent.astro and PageTitle.astro have to do.

Run: python3 -m unittest discover -s website/scripts/tests -p test_check_site.py
"""

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import check_site  # noqa: E402

PREFIX = "/native-toolkit/1.16.0/"
GUIDE = "guide/ios/clipboard"


class SpecificationLinks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        page = pathlib.Path(folder.name) / "ja" / f"{GUIDE}.md"
        page.parent.mkdir(parents=True)
        page.write_text('---\ntitle: "x"\n---\n\n<!-- id: copy src: 00000000 -->\n## Copy\n', encoding="utf-8")
        before = check_site.DOCS
        check_site.DOCS = pathlib.Path(folder.name)
        self.addCleanup(setattr, check_site, "DOCS", before)

    def problems(self, rel, *refs, compare=(), sidebar=()):
        page = check_site.Page()
        links = lambda urls: "".join(f'<a href="{u}">x</a>' for u in urls)
        page.feed(f'<nav><p>{links(sidebar)}</p></nav><h1>T</h1><p class="ntk-compare">{links(compare)}</p>'
                  f'<div class="x"><div class="sl-markdown-content"><div><p>{links(refs)}</p></div></div></div><p>{links(sidebar)}</p>')
        return check_site.spec_problems(rel, page, PREFIX, {"clipboard"})

    def test_a_translated_section_linked_in_english(self):
        for url in (f"{PREFIX}{GUIDE}/#copy", f"{PREFIX}{GUIDE}/"):
            self.assertEqual(len(self.problems("ja/spec/clipboard/index.html", url)), 1, url)

    def test_the_guide_of_another_language(self):
        for rel, url in (("ja/spec/clipboard/", f"{PREFIX}ko/{GUIDE}/#copy"), ("ja/spec/clipboard/", f"../../../{GUIDE}/#copy"),
                         ("ja/spec/clipboard/", f"{PREFIX}ja/{GUIDE}/#not-translated"), ("spec/clipboard/", f"{PREFIX}ja/{GUIDE}/#copy"),
                         ("ko/spec/clipboard/", f"{PREFIX}ja/{GUIDE}/#copy")):
            self.assertEqual(len(self.problems(f"{rel}index.html", url)), 1, (rel, url))
        self.assertEqual(self.problems("ja/spec/clipboard/index.html", f"../../{GUIDE}/#copy"), [])
        self.assertEqual(self.problems("ja/spec/clipboard/index.html", sidebar=(f"{PREFIX}{GUIDE}/",)), [])

    def test_links_that_are_right(self):
        self.assertEqual(self.problems("ja/spec/clipboard/index.html", f"{PREFIX}ja/{GUIDE}/#copy", f"{PREFIX}{GUIDE}/#not-translated",
                                       f"{PREFIX}guide/ios/other/#copy", f"{PREFIX}spec/clipboard/"), [])
        self.assertEqual(self.problems("spec/clipboard/index.html", f"{PREFIX}{GUIDE}/#copy"), [])
        self.assertEqual(self.problems("ko/spec/clipboard/index.html", f"{PREFIX}{GUIDE}/#copy"), [])

    def test_a_guide_links_to_its_specification_in_its_language(self):
        for lang in ("", "ja/"):
            rel = f"{lang}{GUIDE}/index.html"
            here = f"{PREFIX}{lang}spec/clipboard/"
            self.assertEqual(self.problems(rel, compare=(here,), sidebar=(here,)), [])
            self.assertEqual(len(self.problems(rel)), 1)
            self.assertEqual(len(self.problems(rel, here, sidebar=(here,))), 1)
        self.assertEqual(len(self.problems(f"ja/{GUIDE}/index.html", compare=(f"{PREFIX}spec/clipboard/",))), 1)

    def test_pages_without_a_specification(self):
        for rel in ("guide/ios/index.html", "guide/ios/migrate-2-0/index.html", "guide/ios/share/index.html", "index.html"):
            self.assertEqual(self.problems(rel), [], rel)


if __name__ == "__main__":
    unittest.main()
