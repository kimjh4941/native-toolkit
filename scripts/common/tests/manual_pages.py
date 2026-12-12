"""Feature pages of the site's source for the self-tests of the manual C example checkers.

Not a test itself (test_scripts.sh runs test_*.py only). A checker's self-test writes one feature page of one
OS in three languages into a temporary tree: an English page whose C ABI section (id c-abi) holds the blocks the
test gives, followed by another section, and ja and ko pages of the same shape whose id comments carry the
English sections' hashes (so they read as translated and up to date, stage 1 design v2 3.2). After a test edits
the English page, rehash() is what a translator does once the translation follows it again.
"""

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import docs_source  # noqa: E402

DOCS = "website/src/content/docs"
COMMENTS = {"": "Each block in C.", ".ja": "C のブロック。", ".ko": "C 블록."}
OS_LABEL = {"android": "Android", "ios": "iOS", "macos": "macOS", "windows": "Windows"}


def path(tree, os_dir, feature, suffix=""):
    lang = f"{suffix[1:]}/" if suffix else ""
    return pathlib.Path(tree) / DOCS / f"{lang}guide/{os_dir}/{feature}.md"


def page(os_dir, feature, comment, blocks, next_text="Nothing here."):
    """A feature page whose C ABI section has the comment and the ```c blocks."""
    code = "\n\n".join(f"```c\n{b}```" for b in blocks)
    return (f"---\ntitle: \"{feature.title()} ({OS_LABEL[os_dir]})\"\n---\n\nNative API first.\n\n"
            f"<!-- id: c-abi -->\n## C ABI\n\n{comment}\n\n{code}\n\n"
            f"<!-- id: next -->\n## Next\n\n{next_text}\n")


def with_hashes(english, translation):
    """The translation with its id comments' src and its translation.intro taken from the English text now."""
    en = docs_source.parse(pathlib.Path("en.md"), english)
    hashes = {s.id: s.hash for s in en.sections}
    text = re.sub(r"<!-- id: ([a-z0-9-]+)(?: src: [0-9a-f]{8})? -->",
                  lambda m: f"<!-- id: {m.group(1)} src: {hashes.get(m.group(1), '00000000')} -->", translation)
    text = re.sub(r'\ntranslation:\n  intro: "[0-9a-f]{8}"\n', "\n", text)
    return text.replace("\n---\n", f'\ntranslation:\n  intro: "{en.intro_hash}"\n---\n', 1)


def write(tree, os_dir, feature, blocks):
    """The page in English, ja and ko, the translations up to date."""
    english = page(os_dir, feature, COMMENTS[""], blocks)
    for suffix, comment in COMMENTS.items():
        target = path(tree, os_dir, feature, suffix)
        target.parent.mkdir(parents=True, exist_ok=True)
        text = page(os_dir, feature, comment, blocks)
        target.write_text(text if not suffix else with_hashes(english, text), encoding="utf-8")


def second(tree, os_dir):
    """A second feature page with a right C ABI section, so that a fault on the first is caught for itself
    and not because no page of the OS has the section."""
    write(tree, os_dir, "dialog", ["(void)0;\n"])


def rehash(tree, os_dir, feature):
    """Take the hashes of the English page now into the translations that exist."""
    english = path(tree, os_dir, feature).read_text(encoding="utf-8")
    for suffix in (".ja", ".ko"):
        target = path(tree, os_dir, feature, suffix)
        if target.exists():
            target.write_text(with_hashes(english, target.read_text(encoding="utf-8")), encoding="utf-8")
