"""Tests for spec_pages.py.

The specification compares the OSes in a few words, and words go stale in silence. Each case starts from a small
tree that passes, changes one thing a later change of the toolkit would change, and expects the check to name it;
the near misses must pass.

Run: python3 -m unittest discover -s scripts/common/tests -p test_spec_pages.py
"""

import contextlib
import copy
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import spec_tree  # noqa: E402
import spec_pages  # noqa: E402

DOCS = "website/src/content/docs"
PAGE = f"{DOCS}/spec/clipboard.md"
RECORD = "website/spec/clipboard.json"
IOS_H = f"{spec_pages.HEADERS['ios']}/Clipboard.h"
WIN_H = f"{spec_pages.HEADERS['windows']}/Clipboard.h"

GUIDE = """---
title: "Clipboard"
---

Intro.

<!-- id: setup -->
## Setup

Add it.

<!-- id: copying -->
## Copying

<!-- id: copy-text -->
### Copy text

`copyText(_:)` copies text.

<!-- id: threads -->
## Threads

Main only.

<!-- id: not-measured -->
## Not measured

Speed.

<!-- id: c-abi -->
## C ABI

`ntk_clipboard_copy` from any thread.

<!-- id: releasing -->
### Releasing

`ntk_clipboard_free`.
"""


def cell():
    return {"api": {"copyText": "copy-text"}, "c": {"ntk_clipboard_copy": "c-abi"}}


def tree(oses=("ios", "windows")) -> dict:
    files = {f"{DOCS}/index.md": "x", f"{DOCS}/guide/ios/index.md": "x", f"{DOCS}/guide/ios/migrate-2-0.md": "x"}
    files.update({f"{DOCS}/guide/{o}/clipboard.md": GUIDE for o in oses})

    def per(value):
        return {o: (copy.deepcopy(value) if o in oses else None) for o in spec_pages.OSES}

    record = {
        "operations": [{"group": "Writing", "name": "Copy text", **per(cell())}],
        "behaviors": [
            {"group": "Threads", "name": "Thread", **per({"text": "Main", "sections": ["threads"]})},
            {"group": "Rest", "name": "C ABI contracts", **per({"text": "Any thread", "sections": ["c-abi", "releasing"]})},
            {"group": "Rest", "name": "Not verified", **per({"text": "Speed", "sections": ["not-measured"]})},
        ],
        "excluded": {o: {"setup": "setup"} for o in oses},
        "other_functions": {},
        "reviewed": {},
    }
    return spec_tree.add(files, record, {o: spec_tree.HEADER for o in oses})


def problems(files: dict) -> list[str]:
    with tempfile.TemporaryDirectory() as directory:
        spec_tree.write(files, pathlib.Path(directory))
        return spec_pages.check(spec_pages.Paths(pathlib.Path(directory)))


def change(name: str, *pairs) -> dict:
    files = tree()
    for old, new in pairs:
        assert old in files[name], (name, old)
        files[name] = files[name].replace(old, new, 1)
    return files


def record_with(function) -> dict:
    files = tree()
    record = json.loads(files[RECORD])
    function(record)
    files[RECORD] = spec_pages.dump(record)
    return files


class Base(unittest.TestCase):
    def assertSays(self, files, *parts):
        found = problems(files)
        self.assertTrue(any(all(p in f for p in parts) for f in found), f"{parts} not in {found}")
        return found

    def assertPasses(self, files):
        self.assertEqual(problems(files), [])


class Tree(Base):
    def test_the_tree_passes(self):
        self.assertPasses(tree())
        self.assertPasses(tree(("ios",)))

    def test_writing_and_accepting_again_change_nothing(self):
        files = tree()
        before = dict(files)
        spec_tree.generate(files, accept=True)
        self.assertEqual(files, before)

    def test_the_stored_record_is_json_with_one_cell_per_line(self):
        text = tree()[RECORD]
        self.assertEqual(spec_pages.dump(json.loads(text)), text)
        self.assertIn('      "ios": {"api": {"copyText": "copy-text"}, "c": {"ntk_clipboard_copy": "c-abi"}},\n', text)


class Pages(Base):
    def test_a_feature_without_a_record(self):
        files = tree()
        del files[RECORD]
        self.assertSays(files, "website/spec/clipboard.json is missing")

    def test_a_feature_without_a_page(self):
        files = tree()
        del files[PAGE]
        self.assertSays(files, "spec/clipboard.md is missing")

    def test_a_new_feature_of_one_os(self):
        files = tree()
        files[f"{DOCS}/guide/android/sensors.md"] = GUIDE
        self.assertSays(files, "spec/sensors.md is missing")

    def test_a_draft(self):
        self.assertSays(change(PAGE, ("title:", "draft: true\ntitle:")), "is a draft")

    def test_a_specification_of_no_feature(self):
        files = tree()
        files[f"{DOCS}/spec/sensors.md"] = files[PAGE]
        self.assertSays(files, "sensors: a specification of a feature that no guide describes")
        files = tree()
        files["website/spec/sensors.json"] = files[RECORD]
        self.assertSays(files, "sensors: a specification of a feature that no guide describes")

    def test_a_general_page(self):
        general = f"{DOCS}/spec/versions.md"
        files = tree()
        files[general] = '---\ntitle: "Versions"\n---\n\nWords.\n'
        self.assertPasses(files)
        files[general] = '---\ntitle: "Versions"\ndraft: true\n---\n\nWords.\n'
        self.assertSays(files, "spec/versions.md is a draft")
        files = tree()
        files["website/spec/versions.json"] = files[RECORD]
        self.assertSays(files, "versions: a specification of a feature that no guide describes")
        files = tree()
        files[f"{DOCS}/guide/android/versions.md"] = GUIDE
        self.assertSays(files, "a feature has the name of a general page")

    def test_a_table_edited_by_hand(self):
        self.assertSays(change(PAGE, ("| Copy text |", "| Copy any text |")), "the tables are not those")

    def test_the_head_is_the_writers(self):
        self.assertPasses(change(PAGE, ("Words.", "Other words.")))

    def test_the_marker(self):
        marker = spec_pages.MARKER.format(feature="clipboard")
        self.assertSays(change(PAGE, (marker, "")), "the marker line is needed exactly once")
        self.assertSays(change(PAGE, (marker, marker + "\n" + marker)), "the marker line is needed exactly once")


class Functions(Base):
    def test_a_new_function_that_the_guide_does_not_mention(self):
        files = change(IOS_H, ("NTK_API void", "NTK_API void NTK_CALL ntk_clipboard_undo(void);\nNTK_API void"))
        self.assertEqual(len(self.assertSays(files, "ios: ntk_clipboard_undo is new")), 1)

    def test_a_removed_function(self):
        files = change(IOS_H, ("NTK_API void NTK_CALL ntk_clipboard_free(void* p);\n", ""))
        self.assertSays(files, "ios: other_functions has ntk_clipboard_free, which the header does not declare")
        files = change(IOS_H, ("ntk_clipboard_copy(", "ntk_clipboard_put("))
        self.assertSays(files, "ios: the operations name ntk_clipboard_copy, which the header does not declare")

    def test_a_function_in_both_places(self):
        files = record_with(lambda r: r["other_functions"]["ios"].append("ntk_clipboard_copy"))
        self.assertSays(files, "ntk_clipboard_copy is in an operation and in other_functions")

    def test_a_declaration_that_cannot_be_read(self):
        self.assertSays(change(IOS_H, ("NTK_API void NTK_CALL", "extern void")), "cannot read")

    def test_a_value_or_a_function_the_parser_passes_over(self):
        for line in ("#define NTK_CLIPBOARD_ERROR_PROBE 101", "typedef enum { NTK_CLIPBOARD_ERROR_PROBE = 101 } ntk_clipboard_probe;",
                     "#define ntk_clipboard_probe(x) ntk_clipboard_copy(x)"):
            with self.subTest(line=line):
                self.assertSays(change(IOS_H, ("NTK_API void", line + "\nNTK_API void")), IOS_H, "does not read", "probe" if "probe(" in line else "ERROR_PROBE")

    def test_names_in_comments_and_callback_types_are_no_declarations(self):
        self.assertPasses(change(IOS_H, ("NTK_API void", "/* ntk_clipboard_old() gave NTK_CLIPBOARD_ERROR_OLD. */\n// ntk_clipboard_older()\n"
                                         "typedef ntk_clipboard_error (NTK_CALL* ntk_clipboard_fn)(void* user_data);\nNTK_API void")))

    def test_a_header_without_errors(self):
        self.assertSays(change(IOS_H, ("_ERROR_NONE", "_E_NONE"), ("    NTK_CLIPBOARD_ERROR_UNKNOWN", "    NTK_CLIPBOARD_E_UNKNOWN")),
                        "no functions or no NTK_CLIPBOARD_ERROR_")

    def test_a_header_that_is_gone(self):
        files = tree()
        del files[IOS_H]
        self.assertSays(files, "ios: a guide but no C header")

    def test_a_header_folder_that_is_not_checked_out(self):
        files = tree()
        for name in [n for n in files if n.startswith(spec_pages.HEADERS["android"])]:
            del files[name]
        self.assertSays(files, f"{spec_pages.HEADERS['android']} is missing")

    def test_a_header_before_its_guide(self):
        files = tree()
        files[f"{spec_pages.HEADERS['android']}/Clipboard.h"] = spec_tree.HEADER
        self.assertSays(files, "android: a C header but no guide")


class Errors(Base):
    def test_a_changed_number_a_new_value_and_a_removed_one(self):
        for old, new in (("_UNKNOWN = 4", "_UNKNOWN = 5"), ("    NTK_CLIPBOARD_KIND", "    NTK_CLIPBOARD_ERROR_BUSY = 6,\n    NTK_CLIPBOARD_KIND"),
                         ("    NTK_CLIPBOARD_ERROR_UNKNOWN = 4, /**< Anything else. */\n", "")):
            with self.subTest(new=new):
                self.assertSays(change(IOS_H, (old, new)), "the tables are not those")

    def test_the_table_has_names_not_numbers_for_rows(self):
        files = change(WIN_H, ("_UNKNOWN = 4", "_UNKNOWN = 9"))
        spec_tree.generate(files)
        self.assertIn("| `UNKNOWN` | 4 | 9 |", files[PAGE])
        self.assertNotIn("GHOST", files[PAGE])
        self.assertNotIn("KIND", files[PAGE])
        self.assertPasses(files)


class Sections(Base):
    G = f"{DOCS}/guide/ios/clipboard.md"

    def test_a_new_section_of_any_level(self):
        for level in ("##", "###"):
            files = change(self.G, ("<!-- id: threads -->", f"<!-- id: undo -->\n{level} Undo\n\nUndoes.\n\n<!-- id: threads -->"))
            self.assertSays(files, "no table points to the section undo (Undo)")

    def test_a_heading_without_text_needs_nothing(self):
        self.assertPasses(change(self.G, ("<!-- id: threads -->", "<!-- id: more -->\n## More\n\n<!-- id: threads -->")))

    def test_a_renamed_section(self):
        self.assertSays(change(self.G, ("id: copy-text", "id: copy-any-text")), "'Copy text': no section copy-text")
        self.assertSays(change(self.G, ("id: threads", "id: threading")), "the behaviors point to no section threads")

    def test_a_renamed_api(self):
        self.assertSays(change(self.G, ("`copyText(_:)`", "`copyTexts(_:)`")), "the section copy-text does not name the API copyText")
        self.assertSays(change(self.G, ("`ntk_clipboard_copy`", "`ntk_clipboard_copy_all`")), "does not name the C function ntk_clipboard_copy")

    def test_a_contract_that_changed(self):
        found = self.assertSays(change(self.G, ("Main only.", "Any thread.")), "ios: the section threads was changed since")
        self.assertEqual(len(found), 1)

    def test_a_contract_in_a_child_section(self):
        self.assertSays(change(self.G, ("`ntk_clipboard_free`.", "`ntk_clipboard_free`, once.")), "ios: the section releasing was changed")

    def test_a_contract_in_a_section_only_operations_point_to(self):
        self.assertSays(change(self.G, ("copies text.", "copies a text.")), "ios: the section copy-text was changed since")

    def test_other_text_may_change(self):
        self.assertPasses(change(self.G, ("Add it.", "Add it twice."), ("Intro.", "More intro.")))

    def test_a_contract_in_the_comment_of_an_example(self):
        files = change(self.G, ("copies text.", "copies text.\n\n```c\ncopyText(t);  /* t is not kept */\n```\n"))
        spec_tree.generate(files, accept=True)
        self.assertPasses(files)
        files[self.G] = files[self.G].replace("is not kept", "is kept")
        self.assertSays(files, "copy-text was changed since")

    def test_exclusions(self):
        for sid, reason, says in (("gone", "setup", "excluded has gone, which the guide does not have"),
                                  ("threads", "setup", "excluded has threads, which a table points to"),
                                  ("copying", "setup", "excluded has copying, which has no text of its own"),
                                  ("setup", "because", "excluded setup: the reason is one of"),
                                  ("c-abi", "example", "c-abi holds contracts")):
            with self.subTest(sid=sid):
                self.assertSays(record_with(lambda r: r["excluded"]["ios"].__setitem__(sid, reason)), says)

    def test_a_section_never_compared_and_one_no_longer_cited(self):
        self.assertSays(record_with(lambda r: r["reviewed"]["ios"].pop("threads")), "threads was never compared")
        self.assertSays(record_with(lambda r: r["reviewed"]["ios"].__setitem__("setup", "0" * 8)), "reviewed has setup, which no table")


class Records(Base):
    def test_the_required_rows(self):
        for name in spec_pages.REQUIRED_BEHAVIORS:
            files = record_with(lambda r: r.__setitem__("behaviors", [b for b in r["behaviors"] if b["name"] != name]))
            self.assertSays(files, f"the behaviors need the row {name!r}")

    def test_the_c_abi_row_points_to_c_abi(self):
        files = record_with(lambda r: r["behaviors"][1]["ios"].__setitem__("sections", ["releasing"]))
        self.assertSays(files, "ios: the row 'C ABI contracts' must point to c-abi")
        files = record_with(lambda r: r["behaviors"][1].__setitem__("windows", None))
        self.assertSays(files, "windows: the row 'C ABI contracts' must point to c-abi")

    def test_an_os_without_the_feature(self):
        files = record_with(lambda r: r["operations"][0].__setitem__("android", cell()))
        self.assertSays(files, "android: no guide and no C header, but the record describes the OS")

    def test_shapes(self):
        def broken(r, what):
            row = r["operations"][0]
            if what == "keys":
                del r["reviewed"]
            elif what == "no c":
                del row["ios"]["c"]
            elif what == "text without section":
                row["ios"] = {"text": "Automatic", "c": None}
            elif what == "api and text":
                row["ios"]["text"] = "x"
            elif what == "empty api":
                row["ios"]["api"] = {}
            elif what == "nobody has it":
                row["ios"] = row["windows"] = None
            elif what == "twice":
                r["operations"].append(copy.deepcopy(row))
            elif what == "behavior twice":
                r["behaviors"].append(copy.deepcopy(r["behaviors"][0]))
            elif what == "no sections":
                r["behaviors"][0]["ios"]["sections"] = []
            elif what == "order":
                row["group"] = row.pop("group")

        for what, says in (("keys", "the record has the keys"), ("no c", "c must be there"), ("text without section", "has text and section"),
                           ("api and text", "api is {name"), ("empty api", "api is {name"), ("nobody has it", "no OS has it"),
                           ("twice", "a name of its own"), ("behavior twice", "a name of its own"),
                           ("no sections", "a cell is null or {text"), ("order", "in this order")):
            files = tree()
            record = json.loads(files[RECORD])
            broken(record, what)
            files[RECORD] = json.dumps(record)
            with self.subTest(what=what):
                self.assertSays(files, "website/spec/clipboard.json", says)

    def test_a_key_twice(self):
        files = change(RECORD, ('"setup": "setup"', '"setup": "setup", "setup": "example"'))
        self.assertSays(files, "the key 'setup' is there twice")


class Tables(Base):
    def generated(self, function) -> str:
        files = record_with(function)
        spec_tree.generate(files, accept=True)
        self.assertPasses(files)
        return files[PAGE]

    def test_one_os_only(self):
        page = self.generated(lambda r: r["operations"].append({"group": "Writing", "name": "Undo", "android": None, "ios": cell(), "macos": None, "windows": None}))
        one = page.split("### One OS only")[1]
        self.assertIn("| Undo | iOS | [`copyText`](../guide/ios/clipboard.md#copy-text) | [`ntk_clipboard_copy`](../guide/ios/clipboard.md#c-abi) |", one)
        self.assertEqual(page.count("| Undo |"), 1)

    def test_a_feature_of_one_os_has_the_usual_table(self):
        page = tree(("ios",))[PAGE]
        self.assertNotIn("One OS only", page)
        self.assertIn("| Operation | iOS (Swift) |", page)

    def test_words_instead_of_an_api_and_no_c_function(self):
        def words(r):
            r["operations"].append({"group": "Writing", "name": "Restore", "android": None, "macos": None,
                                    "ios": {"text": "Automatic", "section": "threads", "c": None}, "windows": {"api": {"copyText": "copy-text"}, "c": None}})
            r["operations"][-1] = {k: r["operations"][-1][k] for k in ("group", "name", *spec_pages.OSES)}
        page = self.generated(words)
        self.assertIn("| Restore | [Automatic](../guide/ios/clipboard.md#threads) | [`copyText`](../guide/windows/clipboard.md#copy-text) |", page)
        self.assertNotIn("| Restore |", page.split("## C functions by OS")[1])

    def test_the_oses_without_the_feature(self):
        page = tree()[PAGE]
        self.assertIn("The library does not offer this feature on Android and macOS.", page)
        self.assertIn("| Operation | iOS (Swift) | Windows (C++) |", page)
        self.assertIn("| Name | iOS | Windows |", page)

    def test_more_sections_are_links_with_their_titles(self):
        self.assertIn("[Any thread](../guide/ios/clipboard.md#c-abi) · [Releasing](../guide/ios/clipboard.md#releasing)", tree()[PAGE])


class Commands(unittest.TestCase):
    def run_in(self, files, *commands):
        """Each command's output, over one tree under git with the guides committed."""
        out = []
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            spec_tree.write(files, root)
            git = ["git", "-C", directory, "-c", "user.name=t", "-c", "user.email=t@example.com"]
            for args in (["init", "-q"], ["add", "-f", "."], ["commit", "-qm", "x"]):
                subprocess.run(git + args, check=True, capture_output=True)
            for command in commands:
                if callable(command):
                    command(root)
                    continue
                stream = io.StringIO()
                with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
                    code = spec_pages.main(list(command), spec_pages.Paths(root))
                out.append((code, stream.getvalue()))
        return out

    @staticmethod
    def edit(root):
        g = root / f"{DOCS}/guide/ios/clipboard.md"
        g.write_text(g.read_text(encoding="utf-8").replace("Main only.", "Any thread."), encoding="utf-8")
        h = root / IOS_H
        h.write_text(h.read_text(encoding="utf-8").replace("NTK_API void", "NTK_API void NTK_CALL ntk_clipboard_undo(void);\nNTK_API void"), encoding="utf-8")

    def test_diff_then_accept(self):
        quiet, shown, accepted, after, write, check = self.run_in(
            tree(), ("diff", "clipboard"), self.edit, ("diff", "clipboard"), ("accept", "clipboard", "--other", "ntk_clipboard_un*"),
            ("diff", "clipboard"), ("write",), ("check",))
        self.assertIn("nothing changed", quiet[1])
        for part in ("ios: + ntk_clipboard_undo", "=== ios: threads (Threads); rows: Thread", "-Main only.", "+Any thread."):
            self.assertIn(part, shown[1])
            self.assertIn(part, accepted[1])
        self.assertIn("nothing changed", after[1])
        self.assertEqual((write[0], check), (0, (0, "0 problems\n")))

    def test_accept_does_not_hide_a_new_function(self):
        def keep(root):
            self.assertNotIn("undo", (root / RECORD).read_text(encoding="utf-8"))
        for args in ((), ("--other", "ntk_clipboard_und"), ("--other", "ntk_clipboard_undo", "ntk_clipboard_copy")):
            with self.subTest(args=args):
                (code, text), check = self.run_in(tree(), self.edit, ("accept", "clipboard", *args), keep, ("check",))
                self.assertEqual((code, check[0]), (1, 1))
                self.assertIn("not accepted", text)
                self.assertIn("ntk_clipboard_copy names no" if len(args) == 3 else "ios: ntk_clipboard_undo", text)

    def test_the_diff_starts_at_the_accepted_text_not_at_the_last_commit(self):
        def commit(root):
            subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qam", "y"],
                           check=True, capture_output=True)
        shown, = self.run_in(tree(), self.edit, commit, ("diff", "clipboard"))
        self.assertIn("-Main only.", shown[1])

    def test_check_fails_and_a_missing_record_is_said(self):
        check, diff = self.run_in(tree(), self.edit, ("check",), ("diff", "sensors"))
        self.assertEqual(check[0], 1)
        self.assertEqual(diff[0], 1)
        self.assertIn("website/spec/sensors.json is missing", diff[1])


if __name__ == "__main__":
    unittest.main()
