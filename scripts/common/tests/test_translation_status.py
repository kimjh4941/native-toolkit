"""Tests for the translation state of the site (translation_status.py and docs_source.shape).

A translation is trusted while its recorded hash matches the English section, so the state must not call a
section ok when it is not, and an ok section must keep its English section's shape. Each case that must stop is
paired with the near miss that must pass (comments in code, a link to the other site's page in the language).

Run: python3 -m unittest discover -s scripts/common/tests -p test_translation_status.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "common"))
import docs_source  # noqa: E402
import translation_status  # noqa: E402

ENGLISH = """---
title: "Clipboard Feature (iOS)"
sidebar:
  label: "Clipboard Feature"
  order: 10
---

The clipboard, on iOS 18.0 or later.

<!-- id: copy -->
## Copy

Copy text. See [Read](#read) and [Apple](https://developer.apple.com/xcode).

```swift
// copy a text
manager.copy("a") // inline
```

<p align="center"><img src="/images/ios/clipboard/copy.webp" width="300"></p>

<!-- id: read -->
## Read

Read text.
"""


def translate(english: str, body: dict, intro: str = "クリップボード。iOS 18.0 以降。") -> str:
    """A Japanese page that follows english: the same ids with src, the intro hash, the bodies given."""
    page = docs_source.parse(pathlib.Path("en.md"), english)
    out = ["---", 'title: "Clipboard 機能 (iOS)"', "sidebar:", '  label: "Clipboard 機能"', "  order: 10",
           "translation:", f'  intro: "{page.intro_hash}"', "---", "", intro, ""]
    for s in page.sections:
        if s.id not in body:
            continue
        out += [f"<!-- id: {s.id} src: {s.hash} -->", body[s.id], ""]
    return "\n".join(out)


JA_COPY = """## コピー

テキストをコピーします。[読み取り](#read) と [Apple](https://developer.apple.com/jp/xcode) を参照。

```swift
// テキストをコピーする
manager.copy("a") // 行内
```

<p align="center"><img src="/images/ios/clipboard/copy.webp" width="300"></p>"""
JA_READ = "## 読み取り\n\nテキストを読み取ります。"


class TranslationStatus(unittest.TestCase):
    def state(self, files):
        with tempfile.TemporaryDirectory() as directory:
            docs = pathlib.Path(directory)
            for name, text in files.items():
                path = docs / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            return translation_status.status(docs)

    def page(self, english=ENGLISH, copy=JA_COPY, read=JA_READ, **extra):
        body = {k: v for k, v in (("copy", copy), ("read", read)) if v is not None}
        files = {"guide/ios/clipboard.md": english, "ja/guide/ios/clipboard.md": translate(english, body)}
        files.update(extra)
        return self.state(files)

    def assertStops(self, result, text):
        _, errors, _ = result
        self.assertTrue(any(text in e for e in errors), errors)

    def test_a_faithful_translation_is_ok(self):
        state, errors, warnings = self.page()
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        p = state["pages"]["ja/guide/ios/clipboard.md"]
        self.assertEqual(p["sections"], {"copy": "ok", "read": "ok"})
        self.assertEqual(p["intro"], "ok")
        self.assertFalse(p["stale"])

    def test_an_english_change_makes_the_section_stale_not_an_error(self):
        body = {"copy": JA_COPY, "read": JA_READ}
        ja = translate(ENGLISH, body)
        state, errors, _ = self.state({"guide/ios/clipboard.md": ENGLISH.replace("Read text.", "Read the text."),
                                       "ja/guide/ios/clipboard.md": ja})
        self.assertEqual(errors, [])
        self.assertEqual(state["pages"]["ja/guide/ios/clipboard.md"]["sections"]["read"], "stale")

    def test_an_intro_change_is_stale(self):
        ja = translate(ENGLISH, {"copy": JA_COPY, "read": JA_READ})
        state, errors, _ = self.state({"guide/ios/clipboard.md": ENGLISH.replace("iOS 18.0", "iOS 18.1"), "ja/guide/ios/clipboard.md": ja})
        self.assertEqual(errors, [])
        self.assertEqual(state["pages"]["ja/guide/ios/clipboard.md"]["intro"], "stale")

    def test_a_section_not_translated_is_missing(self):
        state, errors, _ = self.page(read=None)
        self.assertEqual(errors, [])
        self.assertEqual(state["pages"]["ja/guide/ios/clipboard.md"]["missing"], [{"id": "read", "title": "Read"}])

    def test_a_page_not_translated_is_listed(self):
        state, errors, _ = self.page(**{"guide/ios/share.md": "---\ntitle: \"Share\"\n---\n\nShare.\n"})
        self.assertEqual(errors, [])
        self.assertIn("ja/guide/ios/share.md", state["untranslated"])

    def test_translated_comments_in_code_are_ok(self):
        _, errors, _ = self.page()  # JA_COPY translates both comments
        self.assertEqual(errors, [])

    def test_changed_code_in_an_ok_section_stops(self):
        self.assertStops(self.page(copy=JA_COPY.replace('copy("a")', 'copy("b")')), "code block 1 (swift) differs")

    def test_a_code_block_dropped_in_an_ok_section_stops(self):
        cut = JA_COPY[: JA_COPY.index("```swift")] + JA_COPY[JA_COPY.index("<p align"):]
        self.assertStops(self.page(copy=cut), "code blocks")

    def test_another_image_in_an_ok_section_stops(self):
        self.assertStops(self.page(copy=JA_COPY.replace("copy.webp", "read.webp")), "shape: images [")

    def test_another_sidebar_order_stops(self):
        files = {"guide/ios/clipboard.md": ENGLISH, "ja/guide/ios/clipboard.md": translate(ENGLISH, {"copy": JA_COPY, "read": JA_READ}).replace("order: 10", "order: 11")}
        self.assertStops(self.state(files), "sidebar.order 11, English 10")

    def test_another_target_of_a_link_with_a_title_stops(self):
        english = ENGLISH.replace("[Read](#read)", '[Read](#read "the Read section")')
        copy = JA_COPY.replace("[読み取り](#read)", '[読み取り](#copy "読み取りの節")')
        self.assertStops(self.page(english=english, copy=copy), "link targets")

    def test_an_inline_name_dropped_in_an_ok_section_stops(self):
        english = ENGLISH.replace("Copy text.", "Copy text with `copy(_:)`.")
        self.assertStops(self.page(english=english, copy=JA_COPY.replace("テキストを", "`copyText(_:)` でテキストを")), "inline code names")

    def test_an_inline_name_kept_and_one_added_is_ok(self):
        english = ENGLISH.replace("Copy text.", "Copy text with `copy(_:)`.")
        _, errors, _ = self.page(english=english, copy=JA_COPY.replace("テキストを", "`manager` の `copy(_:)` でテキストを"))
        self.assertEqual(errors, [])

    def test_another_link_target_in_an_ok_section_stops(self):
        self.assertStops(self.page(copy=JA_COPY.replace("(#read)", "(#copy)")), "link targets")

    def test_the_other_sites_page_in_the_language_is_ok(self):
        _, errors, _ = self.page()  # JA_COPY links /jp/xcode where English links /xcode
        self.assertEqual(errors, [])

    def test_a_link_to_another_site_dropped_stops(self):
        self.assertStops(self.page(copy=JA_COPY.replace(" と [Apple](https://developer.apple.com/jp/xcode)", "")), "links to other sites")

    def test_a_link_to_an_unrelated_site_stops(self):
        self.assertStops(self.page(copy=JA_COPY.replace("developer.apple.com/jp/xcode", "example.com/xcode")), "links to other sites")

    def test_an_ok_intro_with_other_code_stops(self):
        page = translate(ENGLISH, {"copy": JA_COPY, "read": JA_READ}, intro="クリップボード。\n\n```swift\nlet x = 1\n```")
        self.assertStops(self.state({"guide/ios/clipboard.md": ENGLISH, "ja/guide/ios/clipboard.md": page}), "the intro matches")

    def test_a_page_in_an_unknown_place_stops(self):
        self.assertStops(self.page(**{"fr/guide/ios/clipboard.md": "---\ntitle: \"x\"\n---\n"}), "not a place the site has")
        self.assertStops(self.page(**{"guide/linux/clipboard.md": "---\ntitle: \"x\"\n---\n"}), "not a place the site has")

    def test_a_code_block_not_closed_stops(self):
        self.assertStops(self.page(english=ENGLISH.replace("Read text.", "```swift\nlet x = 1")), "not closed")

    def test_a_reference_style_link_stops(self):
        self.assertStops(self.page(english=ENGLISH.replace("Read text.", "Read [text][t].\n\n[t]: https://example.com")), "reference-style")

    def test_a_heading_level_changed_in_an_ok_section_stops(self):
        self.assertStops(self.page(copy=JA_COPY.replace("## コピー", "### コピー")), "heading level")

    def test_sections_in_another_order_warn(self):
        page = translate(ENGLISH, {"copy": JA_COPY, "read": JA_READ})
        a, b = page.index("<!-- id: copy"), page.index("<!-- id: read")
        swapped = page[:a] + page[b:].rstrip("\n") + "\n\n" + page[a:b].rstrip("\n") + "\n"
        _, errors, warnings = self.state({"guide/ios/clipboard.md": ENGLISH, "ja/guide/ios/clipboard.md": swapped})
        self.assertEqual(errors, [])
        self.assertTrue(any("another order" in w for w in warnings), warnings)

    def test_an_id_english_does_not_have_stops(self):
        page = translate(ENGLISH, {"copy": JA_COPY, "read": JA_READ}).replace("<!-- id: read", "<!-- id: reading")
        self.assertStops(self.state({"guide/ios/clipboard.md": ENGLISH, "ja/guide/ios/clipboard.md": page}), "not on the English page")

    def test_a_section_without_src_stops(self):
        page = __import__("re").sub(r"<!-- id: read src: [0-9a-f]{8} -->", "<!-- id: read -->", translate(ENGLISH, {"copy": JA_COPY, "read": JA_READ}))
        self.assertStops(self.state({"guide/ios/clipboard.md": ENGLISH, "ja/guide/ios/clipboard.md": page}), "has no src")

    def test_a_translation_without_intro_stops(self):
        page = translate(ENGLISH, {"copy": JA_COPY, "read": JA_READ})
        page = "\n".join(l for l in page.split("\n") if not l.startswith(("translation:", "  intro:")))
        self.assertStops(self.state({"guide/ios/clipboard.md": ENGLISH, "ja/guide/ios/clipboard.md": page}), "no translation.intro")

    def test_a_translated_spec_page_stops(self):
        self.assertStops(self.page(**{"spec/share.md": "---\ntitle: \"Share\"\ndraft: true\n---\n", "ja/spec/share.md": "---\ntitle: \"x\"\n---\n"}), "English only")

    def test_an_mdx_page_stops(self):
        self.assertStops(self.page(**{"guide/ios/x.mdx": "---\ntitle: \"x\"\n---\n"}), ".mdx")

    def test_a_nested_heading_stops(self):
        self.assertStops(self.page(english=ENGLISH.replace("Read text.", "- item\n\n  ## Inside")), "nested heading")


class CodeOnly(unittest.TestCase):
    def test_comments_go_and_strings_stay(self):
        self.assertEqual(docs_source.code_only('a("//x") // c\n/* b */ d', "c"), ['a("//x")', " d"])  # leading spaces stay: indentation is code

    def test_xml_apostrophe_is_not_a_quote(self):
        self.assertEqual(docs_source.code_only("<a>Don't</a> <!-- c -->", "xml"), ["<a>Don't</a>"])

    def test_a_hash_inside_single_quotes_is_code_in_the_shell(self):
        self.assertNotEqual(docs_source.code_only("echo '#English'", "sh"), docs_source.code_only("echo '#wrong'", "sh"))
        self.assertEqual(docs_source.code_only("echo 'a' # note", "sh"), ["echo 'a'"])

    def test_cmake_has_no_single_quoted_strings(self):
        self.assertEqual(docs_source.code_only("set(X a) # don't", "cmake"), ["set(X a)"])

    def test_unknown_language_is_compared_as_it_is(self):
        self.assertEqual(docs_source.code_only("x // y", "text"), ["x // y"])


class Diff(unittest.TestCase):
    """--diff reads the English text a translation followed from git history."""

    def test_the_diff_the_translation_and_the_hash_to_write(self):
        import io
        import subprocess
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            docs = root / "docs"
            (docs / "ja/guide/ios").mkdir(parents=True)
            (docs / "guide/ios").mkdir(parents=True)
            (docs / "guide/ios/clipboard.md").write_text(ENGLISH, encoding="utf-8")
            (docs / "ja/guide/ios/clipboard.md").write_text(translate(ENGLISH, {"copy": JA_COPY, "read": JA_READ}), encoding="utf-8")
            git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com"]
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(git + ["add", "."], check=True)
            subprocess.run(git + ["commit", "-q", "-m", "first"], check=True)
            changed = ENGLISH.replace("Read text.", "Read the text, then close it.")
            (docs / "guide/ios/clipboard.md").write_text(changed, encoding="utf-8")
            new_hash = next(s.hash for s in docs_source.parse(pathlib.Path("x"), changed).sections if s.id == "read")
            out = io.StringIO()
            code = translation_status.diff("ja/guide/ios/clipboard.md", docs, root, out)
            text = out.getvalue()
        self.assertEqual(code, 0, text)
        self.assertIn("-Read text.", text)
        self.assertIn("+Read the text, then close it.", text)
        self.assertIn("テキストを読み取ります。", text)  # the translation as it is
        self.assertIn(f"write {new_hash}", text)
        self.assertNotIn("=== copy", text)  # an ok section is not shown

    def test_errors_make_the_diff_fail(self):
        import io
        with tempfile.TemporaryDirectory() as directory:
            docs = pathlib.Path(directory)
            (docs / "guide/ios").mkdir(parents=True)
            (docs / "ja/guide/ios").mkdir(parents=True)
            (docs / "guide/ios/clipboard.md").write_text(ENGLISH, encoding="utf-8")
            page = translate(ENGLISH, {"copy": JA_COPY, "read": JA_READ}).replace("<!-- id: read", "<!-- id: reading")
            (docs / "ja/guide/ios/clipboard.md").write_text(page, encoding="utf-8")
            out = io.StringIO()
            self.assertEqual(translation_status.diff("ja/guide/ios/clipboard.md", docs, docs, out), 1, out.getvalue())


if __name__ == "__main__":
    unittest.main()
