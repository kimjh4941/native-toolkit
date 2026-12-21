"""Tests for api_checks.py: each fault a real tool passed over with success, next to the tree that is whole.
Run: python3 -m unittest discover -b -s website/scripts/tests"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import api_checks  # noqa: E402


# An entry page that links to the two header pages of the Doxygen tests.
LISTED = '<a name="x"></a><a href="b_8h.html">B.h</a><a href="c_8h.html">A.h</a>'

class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="api-checks-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.tree, self.source = self.tmp / "tree", self.tmp / "source"

    def write(self, files, under=None):
        for name, text in files.items():
            path = (under or self.tree) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text if isinstance(text, str) else json.dumps(text), encoding="utf-8")

    def assertProblem(self, reason, problems):
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(reason, problems[0])


class Sources(Case):
    def test_a_file_that_was_not_checked_out(self):
        self.write({"a/A.h": "x", "a/図.h": "x", "b/B.h": "x"}, self.tmp)
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        subprocess.run(["git", "-C", str(self.tmp), "add", "."], check=True)
        self.assertEqual(api_checks.sources_present(self.tmp, "a"), [])
        self.assertProblem("git has no file under c", api_checks.sources_present(self.tmp, "c"))
        (self.tmp / "b/B.h").unlink()
        self.assertEqual(api_checks.sources_present(self.tmp, "a"), [])
        (self.tmp / "a/図.h").unlink()
        self.assertProblem("1 files of a are not in the working tree: a/図.h", api_checks.sources_present(self.tmp, "a"))


class Dokka(Case):
    KOTLIN = '''\ufeffpackage com.example.clip

/*
class Commented
*/
// class Commented2
@Suppress("x")
public data class ClipItem(val a: Int) {
    class Nested
}
internal class Hidden
private object Hidden2
internal data class Hidden3(val a: Int)
enum class Kind { A }
sealed interface Result
fun interface Listener { fun on() }
object URLBox
val text = """
class Fake
"""
val url = "https://example.com"; val quote = '"'; val raw = """
class Fake2
""" /*
class Commented3 */
class Last
'''

    def setUp(self):
        super().setUp()
        self.write({"com/A.kt": self.KOTLIN}, self.source)
        self.pages = [f"lib/com.example.clip/{name}/index.html" for name in ("-clip-item", "-kind", "-result", "-listener", "-u-r-l-box", "-last")]
        self.write({name: '<a href="../../../index.html#x">x</a>' for name in self.pages})
        self.write({"index.html": '<img src="images/logo.svg">', "images/logo.svg": "x", "lib/member.html": "x",
                    "scripts/pages.json": [{"location": name} for name in (*self.pages, "lib/member.html#member")]})

    def check(self):
        return api_checks.check_dokka(self.tree, "lib", [self.source])

    def test_whole(self):
        self.assertEqual(self.check(), ([], 6))

    def test_a_type_without_a_page(self):
        (self.tree / self.pages[4]).unlink()
        self.write({"scripts/pages.json": [{"location": self.pages[0]}]})
        self.assertProblem("1 public types have no page: com.example.clip.URLBox", self.check()[0])

    def test_a_member_without_its_page(self):
        (self.tree / "lib/member.html").unlink()
        self.assertProblem("1 of the 7 pages of the search index are not there: lib/member.html#member", self.check()[0])

    def test_no_index(self):
        for index in ("[]", "{", '[{"name": "x"}]', '[1]'):
            with self.subTest(index=index):
                self.write({"scripts/pages.json": index})
                self.assertProblem("search index", self.check()[0])
        (self.tree / "scripts/pages.json").unlink()
        self.assertProblem("cannot read the search index", self.check()[0])

    def test_no_name_is_not_no_gap(self):
        self.write({"com/A.kt": "package com.example.clip\ninternal class Hidden\n"}, self.source)
        self.assertProblem("no public Kotlin type was read", self.check()[0])

    def test_an_image_that_is_not_there(self):
        (self.tree / "images/logo.svg").unlink()
        self.assertProblem("index.html -> images/logo.svg", self.check()[0])


def symbol(name, access="public", identifier=None):
    return {"accessLevel": access, "identifier": {"precise": identifier or f"s:{name}"}, "pathComponents": ["Box", name]}


class Docc(Case):
    def setUp(self):
        super().setUp()
        self.graph([symbol("a"), symbol("b(x:)", "open"), symbol("hidden", "internal"), symbol("count", identifier="s:count::SYNTHESIZED::s:Box")])
        for name in ("box", "box/a", "box/b(x:)"):
            self.page(name, f"s:{name.split('/')[-1]}")

    def graph(self, symbols, module="Lib", name="Lib.symbols.json"):
        self.write({name: {"module": {"name": module}, "symbols": symbols}}, self.source)

    def page(self, name, identifier):
        self.write({f"data/documentation/lib/{name}.json": {"metadata": {"externalID": identifier}},
                    f"documentation/lib/{name}/index.html": "x"})

    def check(self):
        return api_checks.check_docc(self.tree, "Lib", sorted(self.source.glob("*.json")))

    def test_whole(self):
        self.assertEqual(self.check(), ([], 2))
        self.graph([symbol("z")], module="Other", name="Other.symbols.json")
        self.assertEqual(self.check(), ([], 2))

    def test_extensions_of_another_modules_type_have_one_page(self):
        self.graph([symbol("a"), symbol("b(x:)"), *({**symbol("View", identifier=f"s:e:{n}"), "kind": {"identifier": "swift.extension"}} for n in "12")])
        self.assertEqual(self.check(), ([], 2))
        self.graph([symbol("a"), {**symbol("new"), "kind": {"identifier": "swift.method"}}])
        self.assertProblem("not documented: Box.new", self.check()[0])

    def test_a_member_that_is_not_documented(self):
        shutil.rmtree(self.tree / "documentation/lib/box/a")
        (self.tree / "data/documentation/lib/box/a.json").unlink()
        self.assertProblem("1 of the 2 public symbols are not documented: Box.a", self.check()[0])

    def test_data_that_says_nothing(self):
        self.write({"data/documentation/lib/box/a.json": "{}"})
        self.assertProblem("not documented: Box.a", self.check()[0])
        self.write({"data/documentation/lib/box/a.json": ""})
        self.assertIn("is not a page's data", self.check()[0][0])

    def test_data_and_pages_belong_together(self):
        shutil.rmtree(self.tree / "documentation/lib/box/a")
        self.assertProblem("without a page: documentation/lib/box/a", self.check()[0])
        self.write({"documentation/lib/box/a/index.html": "x", "documentation/lib/box/c/index.html": "x"})
        self.assertProblem("without a page: documentation/lib/box/c", self.check()[0])

    def test_no_symbol_is_not_no_gap(self):
        for symbols, module in (([symbol("a", "internal")], "Lib"), ([symbol("a")], "Other")):
            with self.subTest(module=module):
                self.graph(symbols, module)
                self.assertProblem("list no public symbol of Lib", self.check()[0])


class Doxygen(Case):
    def setUp(self):
        super().setUp()
        self.c, self.cpp = self.source / "c", self.source / "cpp"
        self.write({"A.h": "﻿/* ntk_commented */\n#define NTK_MAX 1\nNTK_API int ntk_open(void); // ntk_commented2\n"}, self.c)
        self.write({"B.h": "namespace Kit {\nclass Session;\nclass Box final : public Base {\n};\nstruct Item {\n};\nenum class Kind : int {\n A };\n}\n"
                           "namespace Kit::detail {\nstruct Hidden {\n};\n}\n"}, self.cpp)
        self.write({"a_8h.html": '<a href="index.html#x">NTK_API NTK_MAX</a><a href="#a1">ntk_open</a><img src="a.png"/><a href="#index_n">n</a><p id="a1">',
                    "b.html": "Box Item Kind", "index.html": '<a name="x"></a><a href="https://example.com/z#q">z</a><a href="a_8h_source.html">s</a>',
                    "a_8h_source.html": "NTK_MAX ntk_open Box", "a.png": "x"})

    def check(self):
        return api_checks.check_doxygen(self.tree, [self.cpp, self.c])

    def test_whole(self):
        self.assertEqual(self.check(), ([], 6))

    def test_an_include_guard_is_not_a_name(self):
        self.write({"C.h": "/** @file */\n#ifndef NTK_C_H\n#define NTK_C_H\nint ntk_open(void);\n#endif // NTK_C_H\n"}, self.c)
        self.assertEqual(self.check(), ([], 6))
        self.write({"C.h": "#ifndef NTK_C_H\n#define NTK_C_H 2\n#endif\n"}, self.c)
        self.assertProblem("not documented: NTK_C_H", self.check()[0])

    def test_only_the_listing_names_it(self):
        self.write({"a_8h.html": "NTK_API NTK_MAX"})
        self.assertProblem("1 of the 3 names of", self.check()[0])
        self.assertProblem("not documented: ntk_open", self.check()[0])

    def test_each_folder_of_headers_counts_for_itself(self):
        # the C ABI's folder is not read: what is left still has enough names
        self.write({"a_8h.html": "x"})
        self.assertProblem("3 of the 3 names of", self.check()[0])
        shutil.rmtree(self.c)
        self.assertProblem(f"no public name was read from {self.c}", self.check()[0])

    def test_a_header_of_another_tree(self):
        title = "<title>Kit (Windows, C): {} File Reference</title>"
        self.write({"b_8h.html": title.format("cpp/B.h"), "c_8h.html": title.format("A.h"), "index.html": LISTED})
        self.assertEqual(self.check(), ([], 6))
        self.write({"b_8h.html": title.format("other/B.h"), "c_8h.html": title.format("AA.h")})
        self.assertProblem("2 headers are not of this tree: AA.h, other/B.h", self.check()[0])

    def test_a_header_of_another_tree_with_the_same_name(self):
        title = "<title>Kit (Windows, C): {} File Reference</title>"
        self.write({"b_8h.html": title.format("B.h"), "c_8h.html": title.format("B.h"), "index.html": LISTED})
        self.assertProblem("1 headers are not of this tree: B.h", self.check()[0])
        self.write({"B.h": "struct Item {\n};\n"}, self.c)  # now there are two, one of them named with its folder
        self.write({"c_8h.html": title.format("c/B.h"), "index.html": LISTED})
        self.assertEqual(self.check()[0], [])

    def test_a_header_that_is_not_called_h(self):
        self.write({"E.hpp": "struct Item {\n};\n"}, self.cpp)
        self.write({"e_8hpp.html": "<title>Kit (Windows, C++): E.hpp File Reference</title>",
                    "index.html": '<a name="x"></a><a href="e_8hpp.html">E.hpp</a>'})
        self.assertEqual(self.check(), ([], 6))

    def test_the_entry_page_lists_every_header(self):
        title = "<title>Kit (Windows, C): {} File Reference</title>"
        self.write({"b_8h.html": title.format("cpp/B.h"), "c_8h.html": title.format("A.h"), "index.html": '<a name="x"></a>'})
        self.assertProblem("the entry page index.html does not link to 2 header pages: b_8h.html, c_8h.html", self.check()[0])
        self.write({"index.html": '<a name="x"></a><a href="b_8h.html">B.h</a>'})
        self.assertProblem("does not link to 1 header pages: c_8h.html", self.check()[0])
        self.write({"index.html": LISTED})
        self.assertEqual(self.check(), ([], 6))
        # two headers of one name: each page must be linked
        self.write({"B.h": "struct Item {\n};\n"}, self.c)
        self.write({"d_8h.html": title.format("c/B.h")})
        self.assertProblem("does not link to 1 header pages: d_8h.html", self.check()[0])
        (self.tree / "d_8h.html").unlink()
        (self.c / "B.h").unlink()
        # Doxygen also makes the entry page's own file a page; it is not a header of another tree
        self.write({"mainpage_8md.html": "<title>Kit (Windows, C): mainpage.md File Reference</title>"})
        self.assertEqual(self.check(), ([], 6))

    def test_a_part_of_a_name_is_not_the_name(self):
        self.write({"a_8h.html": "NTK_API NTK_MAX ntk_open_file"})
        self.assertProblem("not documented: ntk_open", self.check()[0])

    def test_a_description_that_is_not_there(self):
        page = self.tree / "a_8h.html"
        page.write_text(page.read_text().replace('<p id="a1">', ""))
        self.assertProblem("1 links lead to a place that is not on the page: a_8h.html -> #a1", self.check()[0])
        page.write_text(page.read_text().replace('"#a1"', '"b.html#a1"'))
        self.assertProblem("a_8h.html -> b.html#a1", self.check()[0])

    def test_a_graph_that_is_not_there(self):
        (self.tree / "a.png").unlink()
        self.assertProblem("a_8h.html -> a.png", self.check()[0])


class LinksAndNames(Case):
    def test_links(self):
        self.write({"a/b.html": '<a class="x" href="../c%20d.html?e=1#f">1</a><a href="mailto:x@y">2</a><a href="//h/x">3</a>'
                                "<a href='.'>4</a><a href=\"\">5</a><a data-x=\"1\" href=\"javascript:void(0)\">6</a><a href=\"../\">7</a>",
                    "c d.html": "x", "a/index.html": "x", "index.html": "x"})
        self.assertEqual(api_checks.check_links(self.tree), [])
        (self.tree / "c d.html").unlink()
        self.assertProblem("a/b.html -> ../c%20d.html?e=1#f", api_checks.check_links(self.tree))
        self.write({"c d.html": "x", "a/b.html": '<a href="../../outside.html">1</a>'})
        self.assertProblem("outside.html", api_checks.check_links(self.tree))
        # the entry page leaves the tree by root addresses, which check_site.py --assembled follows; no other page does
        self.write({"a/b.html": "x", "index.html": '<a href="/native-toolkit/1.2.0/guide/x/">1</a>'})
        self.assertEqual(api_checks.check_links(self.tree), [])
        self.write({"a/b.html": '<a href="/native-toolkit/1.2.0/guide/x/">1</a>'})
        self.assertProblem("a/b.html -> /native-toolkit/1.2.0/guide/x/", api_checks.check_links(self.tree))
        self.assertProblem("there is no page", api_checks.check_links(self.source))

    def test_names(self):
        self.write({"a.html": "/Users/me2/x", "b/C.html": "x"})
        self.assertEqual(api_checks.check_names(self.tree, ["/Users/me/"]), [])
        self.write({"a.map": "at /Users/me/work/A.h"})
        self.assertProblem("1 files name a folder of the machine that built them: a.map", api_checks.check_names(self.tree, ["/Users/me/"]))
        # asked of names, because the file system of a Mac cannot hold both
        self.assertProblem("b/C.html and b/c.html differ only in case", api_checks.same_but_for_case({"b/c.html", "b/C.html"}))
        self.assertEqual(api_checks.same_but_for_case({"b/c.html", "a/c.html"}), [])


if __name__ == "__main__":
    unittest.main()
