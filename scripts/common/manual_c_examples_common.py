"""What the manual C example checkers of every OS share.

The checkers are one file per OS (check_manual_c_examples_<os>.py, Android C ABI design part 2, 0.3). This
module holds what does not depend on the OS: finding the C blocks of the C ABI section of each feature page of
one OS in the site's source (website/src/content/docs/, in every language), and the checks that read only those
blocks and the headers - coverage, symbols and parity - plus splitting a block into a compilable file. Where the
exported functions come from, the prelude and the compiler are the OS's.

A feature page is what docs_source.classify calls one (guide/<os>/<name>.md, not index.md, not migrate-*.md).
Its C ABI section is the section whose id is c-abi, with the sections under it (stage 1 design v2 of
artifact/topics/manual-website, 6.3). Every feature page must have one, unless EXEMPT says why not; an EXEMPT
entry for a page that is not there, or that has the section, stops too, so that the list cannot go stale.

Translations follow the site's rules (3.2): a language without the page or without the section is skipped (the
site shows English there); a translation whose sections still match their English hash must carry the same
code, comments aside, and fails otherwise; a stale translation that shows other code is a warning, and the code
it shows is still checked against the headers and compiled, since readers see it. A translation that lost the
c-abi section but kept sections under it is stale, and their code is checked the same way.

Known limit: the prelude each OS puts before a block (its includes) is the checker's, not the page's; an include
the page itself shows is compiled, but one it forgets is not caught here.
"""

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_source  # noqa: E402

DOCS = "website/src/content/docs"
TRANSLATIONS = docs_source.LANGS
SECTION_ID = "c-abi"
# (os folder, feature) -> why that feature page has no C ABI section. Empty: every feature page has one.
EXEMPT: dict = {}


@dataclass
class Example:
    """The C ABI section of one feature page, in every language that has it."""
    page: str                                    # guide/<os>/<feature>.md
    blocks: dict = field(default_factory=dict)   # "" (English), "ja", "ko" -> [block, ...]
    state: dict = field(default_factory=dict)    # "ja", "ko" -> ok, stale, missing (no section), untranslated (no page)


def release(root):
    """The release of website/release.json, or None."""
    path = Path(root) / "website/release.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))["release"]
    except (OSError, ValueError, KeyError):
        return None


def section_and_children(page, section_id=SECTION_ID):
    """The section with this id and the sections under it, or None."""
    for k, s in enumerate(page.sections):
        if s.id == section_id:
            out = [s]
            for t in page.sections[k + 1:]:
                if t.level <= s.level:
                    break
                out.append(t)
            return out
    return None


def c_blocks(page, sections):
    """The ```c blocks of the sections' own lines."""
    blocks = []
    for s in sections:
        fence, body = None, []
        for line in page.lines[s.heading_line + 1 : s.end_line]:
            m = docs_source.FENCE.match(line)
            if fence:
                if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and line.strip() == m.group(1):
                    if fence_lang == "c":
                        blocks.append("\n".join(body) + "\n")
                    fence, body = None, []
                else:
                    body.append(line)
                continue
            if m:
                fence = m.group(1)
                fence_lang = line.strip()[len(fence):].strip().split(" ")[0].lower()
    return blocks


def looks_like_c_abi(title):
    """A heading that reads "C ABI", however it is spelled."""
    return re.sub(r"[^a-z]", "", title.lower()) == "cabi"


def pages(root, rep, os_dir, exempt=None):
    """{feature: Example} of the OS's feature pages, or None when nothing could be read."""
    exempt = EXEMPT if exempt is None else exempt
    docs = Path(root) / DOCS
    folder = docs / "guide" / os_dir
    if not folder.is_dir():
        rep.check(False, "the manual is readable", f"cannot read {DOCS}/guide/{os_dir}")
        return None
    found, stray = {}, []
    for (os_name, feature), why in sorted(exempt.items()):
        path = folder / f"{feature}.md"
        if os_name == os_dir and not path.exists():
            stray.append(f"EXEMPT names guide/{os_dir}/{feature}.md, which is not there")
        elif os_name == os_dir and section_and_children(docs_source.parse(path)) is not None:
            stray.append(f"EXEMPT names guide/{os_dir}/{feature}.md, which has a {SECTION_ID} section")
    for path in sorted(folder.glob("*.md")):
        rel = f"guide/{os_dir}/{path.name}"
        kind = docs_source.classify(rel)
        if kind is None or kind.kind != "feature":
            continue
        feature = kind.name
        english = docs_source.parse(path)
        if english.errors:
            stray.append(f"{rel}: {english.errors[0]}")
            continue
        sections = section_and_children(english)
        stray += [f"{rel}: '{s.title}' reads as the C ABI section but its id is {s.id}"
                  for s in english.sections if looks_like_c_abi(s.title) and s.id != SECTION_ID]
        translated = {}
        for lang in TRANSLATIONS:
            other = docs / lang / rel
            if other.exists():
                translated[lang] = docs_source.parse(other)
                if translated[lang].errors:
                    stray.append(f"{lang}/{rel}: {translated[lang].errors[0]}")
                    del translated[lang]
        if sections is None:
            if (os_dir, feature) not in exempt:
                stray.append(f"{rel} has no section with the id {SECTION_ID}")
            stray += [f"{lang}/{rel} has a {SECTION_ID} section that {rel} lacks"
                      for lang, page in translated.items() if section_and_children(page) is not None]
            continue
        example = Example(rel, {"": c_blocks(english, sections)})
        hashes = {s.id: s.hash for s in sections}
        for lang in TRANSLATIONS:
            page = translated.get(lang)
            if page is None:
                example.state[lang] = "untranslated"
                continue
            theirs = section_and_children(page)
            if theirs is None:
                kept = [s for s in page.sections if s.id in hashes]
                if not kept:
                    example.state[lang] = "missing"
                    continue
                example.state[lang] = "stale"
                example.blocks[lang] = c_blocks(page, kept)
                continue
            stale = [s.id for s in theirs if hashes.get(s.id) != s.src] or [i for i in hashes if i not in {s.id for s in theirs}]
            example.state[lang] = "stale" if stale else "ok"
            example.blocks[lang] = c_blocks(page, theirs)
        found[feature] = example
    if stray:
        rep.check(False, "the manual is readable", "; ".join(stray))
    if not found:
        rep.check(False, "the manual is readable", f"no feature page under {DOCS}/guide/{os_dir} has a {SECTION_ID} section")
        return None
    return found


def shown_blocks(found):
    """(feature, language, index, block) of every block a reader sees: the English blocks, and the blocks of a
    translation that differ from English without their comments."""
    out = []
    for feature, example in sorted(found.items()):
        english = example.blocks[""]
        for index, block in enumerate(english, start=1):
            out.append((feature, "", index, block))
        for lang in TRANSLATIONS:
            for index, block in enumerate(example.blocks.get(lang, []), start=1):
                if index > len(english) or code_only(block) != code_only(english[index - 1]):
                    out.append((feature, lang, index, block))
    return out


def used_names(found, every_language=False):
    """The ntk_ names the English examples' code uses, comments aside (or every shown block's, with
    every_language): a name only a comment mentions is not shown in use."""
    names = set()
    for feature, lang, _, block in shown_blocks(found):
        if lang == "" or every_language:
            names |= set(re.findall(r"\bntk_[a-z_0-9]+", "\n".join(code_only(block))))
    return names


def used_constants(found, every_language=False):
    """The NTK_ constants and macros the English examples use (or every shown block's)."""
    names = set()
    for feature, lang, _, block in shown_blocks(found):
        if lang == "" or every_language:
            names |= set(re.findall(r"\bNTK_[A-Z_0-9]+", "\n".join(code_only(block))))
    return names


# --- 1. coverage -------------------------------------------------------------

def check_coverage(found, exports, rep):
    missing = sorted(exports - used_names(found))
    rep.check(not missing,
              f"coverage: every exported function appears in an example ({len(exports)})",
              f"never shown: {', '.join(missing)}")


# --- 2. symbols --------------------------------------------------------------

def declared_names(root, include, rep):
    """Every ntk_ and NTK_ name the public headers declare, or None.

    Functions, types and constants together: an example names all three, and a
    renamed one has to fail whichever kind it is.
    """
    folder = Path(root) / include
    headers = sorted(folder.glob("**/*.h")) if folder.is_dir() else []
    if not headers:
        rep.check(False, "symbols: every ntk_ and NTK_ name exists in the headers",
                  f"cannot read {include}")
        return None
    names = set()
    for header in headers:
        # A name left only in a comment is not declared.
        text = re.sub(r"//[^\n]*", " ", re.sub(r"/\*.*?\*/", " ", header.read_text(encoding="utf-8"), flags=re.S))
        names |= set(re.findall(r"\bntk_[a-z_0-9]+", text))
        names |= set(re.findall(r"\bNTK_[A-Z_0-9]+", text))
    return names


def check_symbols(found, declared, rep):
    """Every name of every shown block, translations included: a stale translation shows its code too."""
    used = used_names(found, True) | used_constants(found, True)
    unknown = sorted(name for name in used if name not in declared)
    rep.check(not unknown, "symbols: every ntk_ and NTK_ name exists in the headers",
              f"not declared: {', '.join(unknown)}")


# --- 3. parity ---------------------------------------------------------------

def code_only(block):
    """The block with its comments and blank lines removed."""
    return docs_source.code_only(block, "c")


def check_parity(found, rep, os_name):
    """A translation that matches its English hash must carry the same code (fails); a stale one that differs
    is a warning; a language without the page or the section is skipped (the site shows English)."""
    problems, behind, skipped = [], [], []
    for feature, example in sorted(found.items()):
        english = example.blocks[""]
        for lang in TRANSLATIONS:
            state = example.state[lang]
            if state in ("untranslated", "missing"):
                skipped.append(f"{lang}/{example.page} ({'no page' if state == 'untranslated' else 'no section'})")
                continue
            other = example.blocks[lang]
            if len(other) != len(english):
                difference = f"{lang}/{example.page}: {len(other)} blocks, en has {len(english)}"
            else:
                difference = next((f"{lang}/{example.page}: block {i} differs (first at: {next((x for x, y in zip(code_only(a), code_only(b)) if x != y), '')})"
                                   for i, (a, b) in enumerate(zip(english, other), start=1) if code_only(a) != code_only(b)), None)
            if difference:
                (problems if state == "ok" else behind).append(difference)
    rep.check(not problems, "parity: translations that match English carry the same code", "; ".join(problems))
    if behind:
        rep.warn("parity: stale translations show other code", "; ".join(behind))
    if skipped:
        rep.skip("parity: languages without the C ABI section", "; ".join(skipped))


# --- 4. compile: turning the blocks into files ------------------------------

def split_block(block):
    """(file scope, statements): every `static ...` definition, then the rest."""
    lines = block.split("\n")
    head, body = [], []
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("static ") and "(" in line:
            if line.rstrip().endswith("}"):
                head.append(line)
                index += 1
                continue
            depth, started = 0, False
            while index < len(lines):
                head.append(lines[index])
                depth += lines[index].count("{") - lines[index].count("}")
                started = started or "{" in lines[index]
                index += 1
                if started and depth == 0:
                    break
            continue
        body.append(line)
        index += 1
    head += [line for line in body if line.startswith("#include")]
    body = [line for line in body if not line.startswith("#include")]
    return "\n".join(head), "\n".join(body)


def write_sources(found, work, prelude, encoding="ascii"):
    """One .c file per shown block (shown_blocks), each a function wrapped in the prelude.
    Returns the paths written and the blocks that could not be written in the
    given encoding (a compiler without /utf-8 reads source as its code page)."""
    written, problems = [], []
    for feature, lang, index, block in shown_blocks(found):
        stem = re.sub(r"[^a-z0-9]", "_", feature) + (f"_{lang}" if lang else "")
        head, body = split_block(block)
        head = "\n".join(l for l in head.split("\n") if not l.startswith("#include"))
        path = Path(work) / f"{stem}_{index}.c"
        try:
            path.write_text(
                f"{prelude}\n{head}\n\nstatic void example_{stem}_{index}(void)\n{{\n{body}\n}}\n",
                encoding=encoding)
        except UnicodeEncodeError as error:
            problems.append(f"{stem} block {index} is not {encoding}: {error.reason} at {error.start}")
            continue
        written.append(path)
    return written, problems


# --- the command line every checker shares ------------------------------------

def gone_version_argument(argument):
    """The message for the <version> argument the checkers no longer take, or None."""
    if re.fullmatch(r"\d+(\.\d+)*", argument):
        return (f"the <version> argument is gone: the checker reads {DOCS}/ (the release is website/release.json). "
                "To check a frozen manual/<version>/, run the checker of that version's tag.")
    if argument == "--require-examples":
        return "--require-examples is gone: every feature page must have its C ABI section (EXEMPT lists exceptions)."
    return None
