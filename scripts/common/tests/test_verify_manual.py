"""Tests for verify_manual.sh / verify_manual.py over the site's source.

The checker guards what review misses (a broken anchor, an artifact name of another version), so a checker that
quietly passes would be worse than none. Each case builds a small source tree, breaks one thing and expects the
check that owns it to fail; the near misses (a translation linking a page it has not translated, a link to
another site's page) must pass.

Run: python3 -m unittest discover -s scripts/common/tests -p test_verify_manual.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "common"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import docs_source  # noqa: E402
import spec_tree  # noqa: E402

SCRIPT = ROOT / "scripts" / "common" / "verify_manual.py"
SHELL = ROOT / "scripts" / "common" / "verify_manual.sh"

INDEX = """---
title: "native-toolkit Manual"
---

<!-- id: artifact-locations -->
## Artifact locations

- iOS: `dist/{{release}}/ios/ios-native-toolkit-{{lib.ios}}.xcframework`
- Android: `io.github.kimjh4941:android-native-toolkit:{{lib.android}}`

<!-- id: version -->
## Version

<!-- id: 1150 -->
### 1.15.0

<!-- id: feature-list -->
## Feature list

<!-- id: ios -->
### iOS

- [Clipboard features](guide/ios/clipboard.md)
  - Copy

<!-- id: mac -->
### mac

<!-- id: android -->
### Android

<!-- id: windows -->
### Windows
"""

CLIPBOARD = """---
title: "Clipboard Feature (iOS)"
sidebar:
  label: "Clipboard Feature"
  order: 10
---

The clipboard. See [the overview](../../index.md#feature-list) and [Apple](https://developer.apple.com/).

<!-- id: copy -->
## Copy

Copy text, then [read](#read) it.

<p align="center"><img src="/images/ios/clipboard/copy.webp" width="300"></p>

<!-- id: read -->
## Read

Read text with `read()`. 2.0.0 of the library reads it the same way.

<!-- id: example -->
## Example

```swift
let item = "com.example.item"
```

<!-- id: c-abi -->
## C ABI

`ntk_clipboard_copy` / `ntk_clipboard_free`
"""

ROW = {"android": None, "ios": {"text": "x", "sections": ["c-abi"]}, "macos": None, "windows": None}
SPECIFICATION = {k: v for k, v in spec_tree.add(
    {"website/src/content/docs/guide/ios/clipboard.md": CLIPBOARD},
    {"operations": [{"group": "Text", "name": n, "android": None, "ios": {"text": n, "section": i, "c": None}, "macos": None, "windows": None}
                    for n, i in (("Copy", "copy"), ("Read", "read"))],
     "behaviors": [{"group": "Rest", "name": n, **ROW} for n in ("C ABI contracts", "Not verified")],
     "excluded": {"ios": {"example": "example"}}, "other_functions": {}, "reviewed": {}},
    {"ios": spec_tree.HEADER}).items() if "/guide/" not in k}

ENTRY = """# toolkit

## Names, and (more)

[1]: website/release.json

- [The manual](https://example.com/native-toolkit/latest/), [its source](website/src/content/docs/index.md), [below](#names-and-more), [a folder](./website/), [c](<docs/README.md>#x)
- `docs/<version>/` holds the documentation up to 1.15.0; the C ABI is there from macOS 2.0.0; see [docs/](docs/README.md)
- `dist/<version>/android/android-native-toolkit-<library version>.aar`

./build.sh -v "<library version>" -r "<version>"
"""


def translate(english: str, title: str, bodies: dict) -> str:
    page = docs_source.parse(pathlib.Path("x.md"), english)
    out = ["---", f'title: "{title}"']
    sidebar = page.front.get("sidebar")
    if sidebar:  # the label is translated, the order is English's
        out += ["sidebar:", f'  label: "{title}"', f"  order: {sidebar['order']}"]
    out += ["translation:", f'  intro: "{page.intro_hash}"', "---", ""]
    out += page.intro + [""]
    for s in page.sections:
        out += [f"<!-- id: {s.id} src: {s.hash} -->", bodies.get(s.id, "\n".join(s.own)), ""]
    return "\n".join(out)


def tree() -> dict:
    files = {
        "website/release.json": '{"release": "1.15.0", "lib": {"android": "2.0.0", "ios": "2.0.0", "macos": "2.0.0", "windows": "2.0.0"}}',
        "website/versions.json": '{"before_website": ["1.14.0"]}',
        "docs/README.md": "x",
        **{name: ENTRY for name in ("README.md", "README.ja.md", "README.ko.md")},
        "docs/latest/index.md": "x",
        "docs/1.14.0/index.md": "x",
        "manual/1.14.0/index.md": "x",
        "website/src/content/docs/index.md": INDEX,
        "website/src/content/docs/guide/ios/clipboard.md": CLIPBOARD,
        "website/public/images/ios/clipboard/copy.webp": "x",
        "ios/IosLibraryExample/IosLibraryExample/ClipboardSampleView.swift": 'let item = "com.example.item"\n',
        "dist/1.15.0/ios/ios-native-toolkit-2.0.0.xcframework/Info.plist": "x",
        "dist/1.15.0/android/m2/io/github/kimjh4941/android-native-toolkit/2.0.0/x.pom": "x",
    }
    files["website/src/content/docs/ja/guide/ios/clipboard.md"] = translate(
        CLIPBOARD, "Clipboard 機能 (iOS)",
        {"copy": "## コピー\n\nテキストをコピーし、[読み取り](#read)ます。\n\n<p align=\"center\"><img src=\"/images/ios/clipboard/copy.webp\" width=\"300\"></p>",
         "read": "## 読み取り\n\n`read()` でテキストを読み取ります。ライブラリの 2.0.0 も同じです。"})
    files["website/src/content/docs/ja/guide/ios/clipboard.md"] = files["website/src/content/docs/ja/guide/ios/clipboard.md"].replace(
        "The clipboard. See [the overview](../../index.md#feature-list) and [Apple](https://developer.apple.com/).",
        "クリップボードです。[概要](../../index.md#feature-list) と [Apple](https://developer.apple.com/jp/) を参照してください。")
    files["website/src/content/docs/ko/guide/ios/clipboard.md"] = translate(
        CLIPBOARD, "Clipboard 기능 (iOS)",
        {"copy": "## 복사\n\n텍스트를 복사하고 [읽기](#read)합니다.\n\n<p align=\"center\"><img src=\"/images/ios/clipboard/copy.webp\" width=\"300\"></p>",
         "read": "## 읽기\n\n`read()`로 텍스트를 읽습니다."})
    for lang, title in (("ja", "native-toolkit マニュアル"), ("ko", "native-toolkit 매뉴얼")):
        files[f"website/src/content/docs/{lang}/index.md"] = translate(INDEX, title, {})
    files.update(SPECIFICATION)
    return files


def run(files: dict, *args: str, git: bool = True) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        for name, text in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        if git:
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "add", "-f", "."], check=True, capture_output=True)
            shutil.rmtree(root / "docs")  # as in a checkout without them
        return subprocess.run([sys.executable, "-I", str(SCRIPT), "--root", str(root), *args],
                              capture_output=True, text=True, encoding="utf-8")


def edit(name: str, old: str, new: str) -> dict:
    files = tree()
    key = name if name.startswith(("website/", "dist/", "ios/")) else f"website/src/content/docs/{name}"
    assert old in files[key], (name, old)
    files[key] = files[key].replace(old, new, 1)
    return files


class VerifyManual(unittest.TestCase):
    def assertFails(self, files, check, *args):
        r = run(files, *args)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        line = next(l for l in r.stdout.splitlines() if f"] {check}" in l)
        self.assertIn("FAIL", line, r.stdout)

    def assertWarns(self, files, check):
        r = run(files)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        line = next(l for l in r.stdout.splitlines() if f"] {check}" in l)
        self.assertIn("WARN", line, r.stdout)

    def test_the_tree_passes(self):
        r = run(tree())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Warnings:          0", r.stdout)

    def test_a_release_without_version_notes_fails(self):
        self.assertFails(edit("index.md", "### 1.15.0", "### 1.14.0"), "version notes")
        # the heading has to stand under "Version", not somewhere else on the page
        self.assertFails(edit("index.md", "## Version", "## Versions of something\n\n<!-- id: version-notes -->\n## Notes"), "version notes")

    def test_notes_of_a_version_still_being_made_pass(self):
        r = run(edit("index.md", "<!-- id: 1150 -->", "<!-- id: 1160 -->\n### 1.16.0\n\n<!-- id: 1150 -->"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_an_entry_document_of_one_version_fails(self):
        for line in ("docs/latest/manual/index.md", "docs/<version>/manual/", "docs/1.15.0/", "dist/1.16.0/ios", "a-toolkit-2.1.0.aar",
                     "./build.sh -v 2.1.0", './build.sh --version "1.16.0"', "[x](website/gone.md)",
                     "[x]: website/gone.md", "[x](#gone)", "manual/1.15.0/index.md", "./build.sh -r '1.15.0'", "a-toolkit-capi-2.1.0.dll", "io.github.x:a-toolkit:2.1.0"):
            for name in ("README.md", "README.ko.md"):
                with self.subTest(line=line, name=name):
                    files = tree()
                    files[name] += line + "\n"
                    self.assertFails(files, "entry documents")
        files = tree()
        del files["README.ja.md"]
        self.assertFails(files, "entry documents")

    def test_a_new_frozen_folder_fails(self):
        for name in ("docs/1.15.0/index.md", "manual/1.15.0/index.md", "docs/next/a/b.html"):
            with self.subTest(name=name):
                files = tree()
                files[name] = "x"
                self.assertFails(files, "frozen versions")

    def test_without_git_the_frozen_folders_are_not_taken_for_granted(self):
        r = run(tree(), git=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("cannot ask git", r.stdout)

    def test_an_image_without_its_file_fails(self):
        self.assertFails(edit("guide/ios/clipboard.md", "copy.webp", "paste.webp"), "images")

    def test_an_image_not_from_the_root_fails(self):
        self.assertFails(edit("guide/ios/clipboard.md", 'src="/images/', 'src="images/'), "images")

    def test_an_unused_image_warns_and_fails_when_strict(self):
        files = tree()
        files["website/public/images/ios/clipboard/old.webp"] = "x"
        self.assertWarns(files, "unused images")
        self.assertFails(files, "unused images", "--strict")

    def test_a_missing_anchor_fails(self):
        self.assertFails(edit("guide/ios/clipboard.md", "(#read)", "(#reading)"), "links and anchors")

    def test_a_missing_page_fails(self):
        self.assertFails(edit("guide/ios/clipboard.md", "../../index.md#", "../../overview.md#"), "links and anchors")

    def test_a_link_that_is_not_a_page_file_fails(self):
        self.assertFails(edit("guide/ios/clipboard.md", "../../index.md#", "../../#"), "links and anchors")

    def test_a_translation_linking_an_untranslated_page_passes(self):
        # without ja/index.md the site shows the English overview there, which has the id
        files = tree()
        del files["website/src/content/docs/ja/index.md"]
        r = run(files)
        self.assertIn("links and anchors      OK", r.stdout)
        self.assertIn("ja/index.md: no translation", r.stdout)

    def test_a_version_written_as_a_number_fails(self):
        self.assertFails(edit("index.md", "dist/{{release}}/", "dist/1.15.0/"), "artifact names")

    def test_an_artifact_not_in_dist_fails(self):
        files = tree()
        files["website/release.json"] = files["website/release.json"].replace('"ios": "2.0.0"', '"ios": "2.1.0"')
        self.assertFails(files, "artifact names")

    def test_a_maven_version_not_in_dist_fails(self):
        files = tree()
        files["website/release.json"] = files["website/release.json"].replace('"android": "2.0.0"', '"android": "2.1.0"')
        self.assertFails(files, "artifact names")

    def test_prose_2_0_0_is_not_a_version_mark(self):
        r = run(tree())  # "2.0.0 of the library" in Read stays a number
        self.assertIn("artifact names         OK", r.stdout)

    def test_a_heading_without_id_fails(self):
        self.assertFails(edit("guide/ios/clipboard.md", "<!-- id: read -->\n", ""), "source format")

    def test_an_unknown_mark_fails(self):
        self.assertFails(edit("index.md", "{{lib.ios}}", "{{lib.iOS}}"), "artifact names")

    def test_an_ok_translation_with_other_code_fails(self):
        self.assertFails(edit("ja/guide/ios/clipboard.md", "(#read)", "(#copy)"), "source format")

    def test_a_stale_translation_warns(self):
        files = edit("guide/ios/clipboard.md", "Read text with", "Read the text with")
        self.assertFails(files, "specification")
        spec_tree.generate(files, accept=True)  # the specification was compared with it, and only the translations are behind
        self.assertWarns(files, "translations behind")

    def test_a_plain_form_in_japanese_warns(self):
        self.assertWarns(edit("ja/guide/ios/clipboard.md", "読み取ります。ライブラリ", "読み取ることができる。ライブラリ"), "prose style")

    def test_an_overview_list_short_of_a_page_fails(self):
        self.assertFails(edit("index.md", "- [Clipboard features](guide/ios/clipboard.md)\n  - Copy\n", ""), "overview features")

    def test_an_overview_item_without_its_link_fails(self):
        self.assertFails(edit("index.md", "- [Clipboard features](guide/ios/clipboard.md)", "- Clipboard features"), "overview features")

    def test_an_overview_item_under_another_os_fails(self):
        files = edit("index.md", "### mac\n", "### mac\n\n- [Clipboard features](guide/ios/clipboard.md)\n")
        self.assertFails(files, "overview features")

    def test_an_overview_without_an_os_fails(self):
        self.assertFails(edit("index.md", "<!-- id: mac -->\n### mac\n", "<!-- id: linux -->\n### Linux\n"), "overview features")

    def test_an_ok_translated_overview_without_the_link_fails(self):
        self.assertFails(edit("ja/index.md", "- [Clipboard features](guide/ios/clipboard.md)", "- Clipboard features"), "overview features")

    def test_a_stale_translated_overview_without_the_link_is_a_note(self):
        files = edit("index.md", "  - Copy\n", "  - Copy text\n")
        files["website/src/content/docs/ja/index.md"] = files["website/src/content/docs/ja/index.md"].replace(
            "- [Clipboard features](guide/ios/clipboard.md)", "- Clipboard features")
        r = run(files)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("overview features      OK", r.stdout)
        self.assertIn("note: ja/index.md", r.stdout)
        self.assertIn("translations behind    WARN", r.stdout)

    def test_an_image_path_in_another_case_fails(self):
        # macOS and Windows find the file anyway; GitHub Pages does not
        self.assertFails(edit("guide/ios/clipboard.md", 'src="/images/ios/', 'src="/images/iOS/'), "images")

    def test_an_image_from_another_site_fails(self):
        self.assertFails(edit("guide/ios/clipboard.md", 'src="/images/ios/clipboard/copy.webp"', 'src="https://example.com/copy.webp"'), "images")

    def test_a_link_with_a_title_to_no_anchor_fails(self):
        self.assertFails(edit("guide/ios/clipboard.md", "(#read)", '(#reading "Read")'), "links and anchors")

    def test_a_link_in_angle_brackets_passes(self):
        r = run(edit("guide/ios/clipboard.md", "(#read)", "(<#read>)"))
        self.assertIn("links and anchors      OK", r.stdout)

    def test_a_mark_with_its_braces_wrong_fails(self):
        for broken in ("{{lib.ios}", "{lib.ios}}", "{{lib.ios}}}"):
            with self.subTest(broken=broken):
                self.assertFails(edit("index.md", "{{lib.ios}}", broken), "artifact names")

    def test_a_dist_path_that_is_not_there_fails(self):
        self.assertFails(edit("index.md", "- Android:", "- Headers: `dist/{{release}}/ios/include/`\n- Android:"), "artifact names")

    def test_a_dist_folder_that_is_there_passes(self):
        r = run(edit("index.md", "- Android:", "- iOS folder: `dist/{{release}}/ios/`\n- Android:"))
        self.assertIn("artifact names         OK", r.stdout)

    def test_a_literal_not_in_the_sample_warns(self):
        self.assertWarns(edit("ios/IosLibraryExample/IosLibraryExample/ClipboardSampleView.swift", "com.example.item", "com.example.other"), "sample conformance")

    def test_a_missing_sample_screen_warns(self):
        files = tree()
        del files["ios/IosLibraryExample/IosLibraryExample/ClipboardSampleView.swift"]
        self.assertWarns(files, "sample conformance")

    def test_an_id_twice_fails(self):
        self.assertFails(edit("guide/ios/clipboard.md", "<!-- id: read -->", "<!-- id: copy -->"), "source format")

    def test_a_malformed_id_comment_fails(self):
        self.assertFails(edit("guide/ios/clipboard.md", "<!-- id: read -->", "<!-- id:read -->"), "source format")

    def test_an_inline_name_dropped_in_an_ok_translation_fails(self):
        self.assertFails(edit("ja/guide/ios/clipboard.md", "`read()`", "`reads()`"), "source format")

    # What the specification check compares is in test_spec_pages.py; here only that it runs, on this tree.
    def test_a_draft_specification_fails(self):
        self.assertFails(edit("spec/clipboard.md", "title:", "draft: true\ntitle:"), "specification")

    def test_a_new_c_function_fails(self):
        self.assertFails(edit("ios/IosLibraryCApi/include/NativeToolkitC/Clipboard.h", "NTK_API void",
                              "NTK_API void NTK_CALL ntk_clipboard_undo(void);\nNTK_API void"), "specification")

    def test_the_workflows_table_names_the_scripts_checks(self):
        # agent-rules/workflows/verify-manual/workflow.md copies the list at the head of verify_manual.py;
        # a check added to one and not the other would leave the procedure wrong
        script = re.findall(r"^ *(\d+)\. (.+?) +(BLOCKING|warning) ", SCRIPT.read_text(encoding="utf-8"), re.M)
        workflow = (ROOT / "agent-rules/workflows/verify-manual/workflow.md").read_text(encoding="utf-8")
        table = re.findall(r"^ *\| (\d+) \| ([a-z ]+?) \| (停止|警告) \|", workflow, re.M)
        self.assertEqual(len(script), 13)
        self.assertEqual([(n, name, "停止" if level == "BLOCKING" else "警告") for n, name, level in script], table)

    def test_the_old_version_argument_stops_with_a_reason(self):
        r = subprocess.run(["bash", str(SHELL), "1.15.0"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("release.json", r.stderr)


if __name__ == "__main__":
    unittest.main()
