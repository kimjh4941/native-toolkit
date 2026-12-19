"""What the C ABI contract checkers of every OS share.

The checkers are one file per OS (check_c_abi_contract_<os>.py, Android C ABI
design part 2, 0.3). This module holds what does not depend on the OS:

  reading     the report, reading a file so that a missing one fails the check
              that needed it (R-30), C declarations, the design's tables and
              Appendix A.
  checks      the ones every OS runs the same way: the functions of 8.2, the
              headers against Appendix A, the error enumerations against the
              tables of chapter 11 and against the table of numbers the OSes
              share (iOS C ABI design part 1, P1-7), the naming rules, ASCII,
              and the Common.h of any number of OSes against each other
              (Android C ABI design part 1, 5.2).
  dist        what every dist checker asks of the files it ships: none names
              an absolute path of the machine that built it (builder_paths_in,
              which says what it reads and so what it guarantees), no symbolic
              link but the OS's own (link_problems), and a report that prints
              no such path (redacted).

Every function takes the paths it reads; nothing here knows where an OS keeps
its files.
"""

import html
import io
import json
import os
import plistlib
import re
import zipfile
from pathlib import Path

# One table of numbers per feature, across the OSes that use it (P1-7).
ERROR_NUMBERS = "scripts/common/c_abi_error_numbers.json"
# Constants only one OS's Common.h may define (Android C ABI design part 1, 5.2),
# as a regular expression per OS. An OS that is not named may define none.
OS_ONLY_CONSTANTS = {"Windows": r"^NTK_SYSTEM_CODE_\w+$"}
# The initializers a public header may give an enum value: a number, or a bit
# written as 1u << N. Anything else is not guessed at: it is left unread.
ENUM_VALUE = re.compile(r"(NTK_\w+)\s*=\s*(-?(?:0[xX][0-9A-Fa-f]+|\d+))[uU]?(?:\s*<<\s*(\d+))?")


# What a shipped file must not name: an absolute path of the machine that built it. A home folder (whoever's:
# no user name is written here), on macOS (/Users/<name>/) or on Windows (X:\Users\<name>\), and the temporary
# folders (/private/tmp/, /var/folders/).
#
# What builder_paths_in reads (macos-c-abi TB-9 and its review v1, A-3), for every file and every archive entry:
#   - the bytes as they are: UTF-8 or ASCII text, and the strings in binaries (Mach-O, ELF, PE, static
#     libraries) as strings(1) would show them;
#   - the same bytes as UTF-16 LE and BE (text with or without a BOM, and UTF-16 strings in binaries);
#   - the text with its escapes undone: \/ and \uXXXX (JSON, full or mixed), doubled backslashes, and XML's
#     character references (&#NN;, &#xNN;, named ones) in UTF-8 or UTF-16 text;
#   - the strings (keys and values) of a file that parses as JSON (UTF-8, UTF-8 with a BOM, UTF-16 with a
#     BOM) or as a property list (binary, or XML in UTF-8 or UTF-16 with or without a BOM);
#   - zip archives (AAR, JAR, NuGet) entry by entry, nested ones too, to _NESTED_DEPTH levels; an archive
#     nested deeper, or one that cannot be read, fails rather than passes unread.
# It does not decompress other formats (gzip, xz, compressed sections of a binary), decrypt, or decode other
# text encodings: a path stored that way is outside what it guarantees.
_TEXT_PATHS = [re.compile(r'/Users/[^/\s"]'), re.compile(r"/private/tmp/"), re.compile(r"/var/folders/"),
               re.compile(r'[A-Za-z]:\\Users\\[^\\\s"]')]


def _bytes_pattern(pattern, codec):
    """A bytes pattern that finds the text pattern in one encoding (its literal parts encoded, its one
    negated class as a negative lookahead of the encoded characters)."""
    source = pattern.pattern
    literal, negated = source, ""
    if source.endswith("]") and "[^" in source:
        literal, negated = source[:source.index("[^")], source[source.index("[^") + 2:-1]
    text = re.sub(r"\\(.)", r"\1", literal)
    encoded = b"".join(re.escape(ch.encode(codec)) for ch in text)
    if negated:
        excluded = {"/": "/", "\\\\": "\\", "\\s": None, '"': '"'}
        alternatives = []
        for token in re.findall(r'\\\\|\\s|.', negated):
            value = excluded.get(token, token)
            if value is None:
                alternatives += [re.escape(ch.encode(codec)) for ch in " \t\r\n"]
            else:
                alternatives.append(re.escape(value.encode(codec)))
        encoded += b"(?!" + b"|".join(alternatives) + b")" + (b".." if codec != "utf-8" else b".")
    return re.compile(encoded, re.S)


# The bytes patterns, as text and as JSON's escaped slashes, for the raw read (BUILDER_PATHS, kept for the
# self-tests), and the same in UTF-16 LE and BE.
BUILDER_PATHS = [_bytes_pattern(pattern, "utf-8") for pattern in _TEXT_PATHS] + [
    re.compile(rb"\\/Users\\/"), re.compile(rb"\\/private\\/tmp\\/"), re.compile(rb"\\/var\\/folders\\/"),
    re.compile(rb"[A-Za-z]:\\\\Users\\\\")]
_UTF16_PATHS = [_bytes_pattern(pattern, codec) for pattern in _TEXT_PATHS for codec in ("utf-16-le", "utf-16-be")]
# Archives a dist ships (AAR, JAR, NuGet): their entries are read too, as their compressed bytes hide them.
_NESTED_DEPTH = 4
# What one archive may expand to in all, so that a hostile archive cannot exhaust the memory; more fails.
_EXPANDED_LIMIT = 2 * 1024 * 1024 * 1024


def _names_in_text(text):
    return any(pattern.search(text) for pattern in _TEXT_PATHS)


def _unescaped(text):
    """The text with JSON's escapes undone wherever they are (\\uXXXX, \\/) and doubled backslashes made one."""
    text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda match: chr(int(match.group(1), 16)), text)
    previous = None
    while previous != text:
        previous, text = text, text.replace("\\/", "/").replace("\\\\", "\\")
    return text


def _strings_of(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, bytes):
        return
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _strings_of(key)
            yield from _strings_of(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings_of(item)


# How a property list in XML may begin: UTF-8 (with or without a BOM) or UTF-16 (LE or BE, with or without a BOM).
_XML_STARTS = tuple(prefix + start.encode(codec) for start in ("<?xml", "<!DOCTYPE plist", "<plist")
                    for codec, prefix in (("utf-8", b""), ("utf-8", b"\xef\xbb\xbf"), ("utf-16-le", b""),
                                          ("utf-16-le", b"\xff\xfe"), ("utf-16-be", b""), ("utf-16-be", b"\xfe\xff")))


def _structured_strings(data):
    """The strings of data that parses as JSON or as a property list (binary, or XML in UTF-8 or UTF-16 with or
    without a BOM: the parser undoes XML's character references); [] otherwise."""
    found = []
    for codec in ("utf-8-sig", "utf-16"):
        try:
            text = data.decode(codec)
        except UnicodeDecodeError:
            continue
        if codec == "utf-16" and not data.startswith((b"\xff\xfe", b"\xfe\xff")):
            continue
        try:
            found += list(_strings_of(json.loads(text)))
            break
        except ValueError:
            pass
    if data.startswith(b"bplist") or data.startswith(_XML_STARTS):
        try:
            found += list(_strings_of(plistlib.loads(data)))
        except Exception:  # noqa: BLE001 - a file that looks like a plist and is not one is still read as text
            pass
    return found


def _texts_of(data):
    """The readings of data as text: Latin-1 (every byte), and UTF-16 LE and BE when it may be UTF-16 text."""
    texts = [data.decode("latin-1")]
    if b"\x00" in data:
        even = data[: len(data) // 2 * 2]
        texts += [even.decode(codec, errors="replace") for codec in ("utf-16-le", "utf-16-be")]
    return texts


def names_builder_path(data):
    """Whether bytes name an absolute path of the machine that built them, in any of the readings above."""
    if any(pattern.search(data) for pattern in BUILDER_PATHS) or any(pattern.search(data) for pattern in _UTF16_PATHS):
        return True
    for text in _texts_of(data):
        # JSON's escapes, and XML's character references (&#47;, &#x2F;, &sol;) where the text has any, undone:
        # a plist that is not well formed is read this way too.
        if _names_in_text(_unescaped(text)):
            return True
        if "&" in text and _names_in_text(_unescaped(html.unescape(text))):
            return True
    return any(_names_in_text(_unescaped(text)) for text in _structured_strings(data))


def _archive_hits(data, label, depth, budget):
    if not zipfile.is_zipfile(io.BytesIO(data)):
        return []
    if depth > _NESTED_DEPTH:
        return [f"{label}: an archive nested deeper than {_NESTED_DEPTH} levels is not read"]
    hits = []
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for entry in archive.infolist():
                if entry.is_dir():
                    continue
                budget[0] -= entry.file_size
                if budget[0] < 0:
                    return hits + [f"{label}: the archive expands to more than {_EXPANDED_LIMIT} bytes; not read"]
                inner = archive.read(entry)
                where = f"{label}!{entry.filename}"
                if names_builder_path(inner):
                    hits.append(where)
                hits += _archive_hits(inner, where, depth + 1, budget)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, RuntimeError, NotImplementedError, EOFError, ValueError):
        hits.append(f"{label}: cannot read the archive")
    return hits


def _entries(folder):
    """Every entry under folder, symbolic links not followed: (files, links) as paths."""
    files, links = [], []
    for directory, folders, names in os.walk(folder, followlinks=False):
        for name in sorted(folders + names):
            path = Path(directory) / name
            if path.is_symlink():
                links.append(path)
            elif path.is_file():
                files.append(path)
    return sorted(files), sorted(links)


def builder_paths_in(folder):
    """(files, hits): the number of files read under folder (symbolic links are not followed: the text of each
    link is read instead) and the files, links or archive entries (<file>!<entry>) that name a path of the
    builder's machine. A hit names the file, never the path found in it. A file that cannot be read is a hit."""
    if not folder.is_dir():
        return 0, []
    files, links = _entries(folder)
    hits = []
    for path in links:
        if names_builder_path(os.readlink(path).encode("utf-8", "surrogateescape")):
            hits.append(f"{path.relative_to(folder)} (a symbolic link)")
    for path in files:
        label = str(path.relative_to(folder))
        try:
            data = path.read_bytes()
        except OSError as error:
            hits.append(f"{label}: cannot read ({error.strerror})")
            continue
        if names_builder_path(data):
            hits.append(label)
        hits += _archive_hits(data, label, 1, [_EXPANDED_LIMIT])
    return len(files), hits


def link_problems(folder, allowed):
    """The symbolic links under folder that are not allowed: allowed(relative link, target text) says which are
    (an OS's framework links). Any link whose target is absolute, leads out of folder, or is broken is a
    problem whatever allowed says. Each problem names the link, never its target."""
    if not folder.is_dir():
        return [f"cannot read {folder.name}"]
    root = folder.resolve()
    problems = []
    for path in _entries(folder)[1]:
        relative = path.relative_to(folder)
        target = os.readlink(path)
        if os.path.isabs(target):
            problems.append(f"{relative} is an absolute symbolic link")
            continue
        resolved = (path.parent / target).resolve()
        if resolved != root and root not in resolved.parents:
            problems.append(f"{relative} is a symbolic link out of the distributable")
        elif not resolved.exists():
            problems.append(f"{relative} is a broken symbolic link")
        elif not allowed(relative, target):
            problems.append(f"{relative} is a symbolic link the distributable does not have")
    return problems


def redacted(text, *named):
    """text with each (path, label) of named replaced by its label, then any path of a builder's machine left in it
    replaced whole by a placeholder (no name and no rest of the path): what a report prints (review v1 and v2, B-5)."""
    for path, label in named:
        text = text.replace(str(path), label)
    placeholder = "<a path of the builder's machine>"
    text = re.sub(r'/Users/[^\s"\'),;]+', placeholder, text)
    text = re.sub(r'[A-Za-z]:\\Users\\[^\s"\'),;]+', placeholder, text)
    text = re.sub(r'(?:/private/tmp|/var/folders|/private/var/folders)/[^\s"\'),;]+', placeholder, text)
    return text


def run_checks(rep, checks):
    """Runs each (role, function, arguments) on rep. A check that raises (a file that went away, a link that a read
    followed) fails under its role with the kind of the error only, never its text or a traceback: both name paths
    (review v2, B-5)."""
    for role, function, arguments in checks:
        try:
            function(*arguments)
        except Exception as error:  # noqa: BLE001 - every error of a check is reported, not raised
            rep.check(False, f"{role}: the check stopped", f"{type(error).__name__} while reading the distributable")


class Report:
    def __init__(self, title="C ABI contract"):
        self.title = title
        self.lines = []
        self.failed = False

    def check(self, condition, name, detail=""):
        if condition:
            self.lines.append(f"  OK   {name}")
        else:
            self.lines.append(f"  FAIL {name}: {detail}")
            self.failed = True

    def skip(self, name, reason):
        """A check the caller chose not to run. Never used for a missing file."""
        self.lines.append(f"  SKIP {name}: {reason}")

    def warn(self, name, detail):
        """Something to look at that does not fail the run."""
        self.lines.append(f"  WARN {name}: {detail}")

    def dump(self):
        print(f"== {self.title}")
        for line in self.lines:
            print(line)
        return not self.failed


def read(root, fragment, rep, check_name):
    """The file's text, or None and a failure of the check that needed it."""
    path = Path(root) / fragment
    if not path.exists():
        rep.check(False, check_name, f"cannot read {fragment}")
        return None
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Reading C declarations: the headers and Appendix A are parsed the same way
# ---------------------------------------------------------------------------

def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"//[^\n]*", " ", text)


def normalise(text):
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s*\*\s*", "* ", text)
    text = re.sub(r"\s*,\s*", ", ", text)
    text = re.sub(r"\(\s*", "(", text)
    text = re.sub(r"\s*\)", ")", text)
    return text.replace("* )", "*)").replace("* ,", "*,").strip()


def declarations(text):
    """Everything a header declares, by kind and name, as normalised text.

    What fits no kind goes to "unread", so that a declaration this reading
    does not know cannot pass for one that is not there."""
    text = strip_comments(text)
    text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    text = text.replace('extern "C" {', " ")

    found = {"function": {}, "callback": {}, "struct": {}, "value": {}, "typedef": {}, "unread": {}}
    for name, body in re.findall(r"typedef struct (\w+) \{(.*?)\} \1;", text, re.S):
        fields = [normalise(f) for f in body.split(";") if f.strip()]
        found["struct"][name] = "; ".join(fields)
    text = re.sub(r"typedef struct (\w+) \{.*?\} \1;", " ", text, flags=re.S)
    for body in re.findall(r"enum \{(.*?)\};", text, re.S):
        for item in (part.strip() for part in body.split(",")):
            match = ENUM_VALUE.fullmatch(item)
            if match:
                found["value"][match.group(1)] = int(match.group(2), 0) << int(match.group(3) or 0)
            elif item:
                found["unread"][normalise(item)] = "enum"
    text = re.sub(r"enum \{.*?\};", " ", text, flags=re.S)

    for statement in text.split(";"):
        statement = normalise(statement.replace("{", " ").replace("}", " "))
        if not statement:
            continue
        callback = re.match(r"^typedef (.+?)\(NTK_CALL\* (\w+)\)\((.*)\)$", statement)
        if callback:
            found["callback"][callback.group(2)] = f"{callback.group(1).strip()} ({callback.group(3)})"
            continue
        function = re.match(r"^(.+?) NTK_CALL (ntk_\w+)\((.*)\)$", statement)
        if function:
            found["function"][function.group(2)] = f"{function.group(1)} ({function.group(3)})"
            continue
        typedef = re.match(r"^typedef (.+) (\w+)$", statement)
        if typedef:
            found["typedef"][typedef.group(2)] = typedef.group(1)
            continue
        found["unread"][statement] = "statement"
    return found


def merged(headers):
    """The declarations of several headers as one, by kind."""
    every = {"function": {}, "callback": {}, "struct": {}, "value": {}, "typedef": {}, "unread": {}}
    for decl in headers.values():
        for kind, items in decl.items():
            every[kind].update(items)
    return every


def macros(text):
    """NAME -> value of every #define, the include guard aside. A name defined
    twice (the two sides of an #if) keeps every value, in order."""
    found = {}
    for line in strip_comments(text).splitlines():
        match = re.match(r"^\s*#\s*define\s+(\w+)(?:\s+(.*?))?\s*$", line)
        if match and not match.group(1).endswith("_H"):
            found.setdefault(match.group(1), []).append(match.group(2) or "")
    return found


NTK_CALL_BLOCK = ["#if defined(_MSC_VER)", "#define NTK_CALL __cdecl", "#else", "#define NTK_CALL", "#endif"]
PACK_PUSH, PACK_POP = "#pragma pack(push, 8)", "#pragma pack(pop)"


def directive_lines(code):
    """(start, end, normalised line) of every preprocessor line of code without comments."""
    found = []
    for match in re.finditer(r"^[ \t]*#.*$", code, re.M):
        found.append((match.start(), match.end(), re.sub(r"^#\s*", "#", normalise(match.group(0)))))
    return found


def directive_problems(label, text, include_blocks=()):
    """Preprocessor lines a public header may not have, and the shape they
    must give it.

    The declarations are read with every # line dropped, so a declaration
    inside an #if would read as unconditional, and a header that lost its
    extern "C" or its include guard would read the same. A header may only
    have: its include guard, opened first and closed last; #includes; the two
    #ifdef __cplusplus blocks that open and close extern "C" around every
    declaration; in Common.h, the NTK_CALL block and #defines; and, when it
    has structs, one #pragma pack(push, 8) before the first and one
    #pragma pack(pop) after the last, with no # line inside any struct.

    include_blocks: conditional includes an OS's headers may have besides these
    (iOS's two ways of including Common.h, iOS C ABI design part 1, 5.2). Each
    must stand before extern "C", with nothing but its own lines in it: a
    declaration inside would be seen by one branch only."""
    problems = []
    code = strip_comments(text)
    directives = directive_lines(code)
    lines = [line for _, _, line in directives]

    allowed = set()
    if label == "Common.h":
        for index in range(len(lines) - len(NTK_CALL_BLOCK) + 1):
            if lines[index:index + len(NTK_CALL_BLOCK)] == NTK_CALL_BLOCK:
                allowed = set(range(index, index + len(NTK_CALL_BLOCK)))
                break
    for block in include_blocks:
        for index in range(len(lines) - len(block) + 1):
            if lines[index:index + len(block)] != list(block):
                continue
            allowed |= set(range(index, index + len(block)))
            span = code[directives[index][0]:directives[index + len(block) - 1][1]]
            if re.sub(r"^[ \t]*#.*$", "", span, flags=re.M).strip():
                problems.append(f"{label} has more than its #include lines inside '{block[0]}'")
            if "#ifdef __cplusplus" in lines[:index]:
                problems.append(f"{label} has '{block[0]}' inside extern \"C\"")

    # The include guard: the first two lines, and its #endif the last.
    guard = re.fullmatch(r"#ifndef (NATIVETOOLKITC_\w+_H)", lines[0]) if lines else None
    if not guard or len(lines) < 2 or lines[1] != f"#define {guard.group(1)}":
        problems.append(f"{label} does not open with its include guard")
    stack = []
    for index, line in enumerate(lines):
        if index in allowed:
            continue
        if line.startswith(("#ifndef", "#ifdef", "#if ")):
            stack.append((index, line))
            if line not in ("#ifdef __cplusplus",) and index != 0:
                problems.append(f"{label} has '{line}'")
        elif line == "#endif":
            if not stack:
                problems.append(f"{label} has an #endif that closes nothing")
                continue
            opened, _ = stack.pop()
            if opened == 0 and index != len(lines) - 1:
                problems.append(f"{label} closes its include guard before its last line")
        elif index == 1 and guard:
            continue
        elif re.fullmatch(r"#include [<\"][\w/.]+[>\"]", line) or line in (PACK_PUSH, PACK_POP):
            continue
        elif label == "Common.h" and re.fullmatch(r"#define NTK_\w+ \S+", line):
            continue
        else:
            problems.append(f"{label} has '{line}'")
    if stack:
        problems.append(f"{label} leaves {', '.join(line for _, line in stack)} open")

    # extern "C": two #ifdef __cplusplus blocks, the opening and the closing,
    # with every declaration between them.
    blocks = list(re.finditer(r"^[ \t]*#\s*ifdef\s+__cplusplus\s*\n(.*?)^[ \t]*#\s*endif", code, re.S | re.M))
    if [normalise(b.group(1)) for b in blocks] != ['extern "C" {', "}"]:
        problems.append(f"{label} does not open and close extern \"C\" in two #ifdef __cplusplus blocks")
    else:
        outside = list(code)
        for start, end, _ in directives:
            outside[start:end] = " " * (end - start)
        for block in blocks:
            outside[block.start():block.end()] = " " * (block.end() - block.start())
        stray = [m.start() for m in re.finditer(r"\S", "".join(outside))]
        if stray and (stray[0] < blocks[0].end() or stray[-1] > blocks[1].start()):
            problems.append(f"{label} declares something outside extern \"C\"")

    # #pragma pack around the structs, and no # line inside one.
    structs = [m.span() for m in re.finditer(r"typedef struct (\w+) \{.*?\} \1;", code, re.S)]
    pushes = [start for start, _, line in directives if line == PACK_PUSH]
    pops = [start for start, _, line in directives if line == PACK_POP]
    if structs:
        if len(pushes) != 1 or len(pops) != 1:
            problems.append(f"{label} has {len(pushes)} {PACK_PUSH} and {len(pops)} {PACK_POP} around its structs")
        elif not pushes[0] < structs[0][0] or not pops[0] > structs[-1][1]:
            problems.append(f"{label} declares a struct outside {PACK_PUSH} ... (pop)")
        for start, _, line in directives:
            if any(a < start < b for a, b in structs):
                problems.append(f"{label} has '{line}' inside a struct")
    elif len(pushes) != len(pops) or len(pushes) > 1:
        problems.append(f"{label} has {len(pushes)} {PACK_PUSH} and {len(pops)} {PACK_POP}")
    return problems


def appendix_code(design):
    """The C of Appendix A, all code blocks together."""
    start = design.find("## 付録 A")
    if start < 0:
        return None
    return "\n".join(re.findall(r"```c\n(.*?)```", design[start:], re.S))


def appendix_headers(design):
    """Header name -> its C, for an Appendix A with one '### A.N `NativeToolkitC/X.h`' per header."""
    start = design.find("## 付録 A")
    if start < 0:
        return None
    found = {}
    for name, code in re.findall(r"### A\.\d+ `NativeToolkitC/(\w+\.h)`.*?```c\n(.*?)```", design[start:], re.S):
        found[name] = code
    return found


# ---------------------------------------------------------------------------
# Reading the design's tables
# ---------------------------------------------------------------------------

def table_rows(text, heading):
    start = text.find(heading)
    if start < 0:
        return []
    rows, started = [], False
    for line in text[start:].splitlines()[1:]:
        if line.startswith("#") and started:
            break
        if not line.startswith("|"):
            if started:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        started = True
        rows.append(cells)
    return rows[1:] if rows else []


TABLE_SEPARATOR = re.compile(r"\|(?:\s*:?-+:?\s*\|)+")


def table_like(line):
    """Whether a line reads as a row of a table: it starts with | once its
    indentation is gone, or it has two | or more outside backticks."""
    stripped = line.strip()
    return stripped.startswith("|") or re.sub(r"`[^`]*`", "", stripped).count("|") >= 2


def strict_table_rows(text, heading):
    """The rows of the one table of the section under a heading line, and
    what does not read as that table (macOS part 2; table_rows passes over
    such lines).

    The section runs from the line that starts with heading to the next
    heading line. Its table is the first run of lines that start with | once
    their indentation is gone (indentation is read as none): a header row, a
    separator row, then the rows, each ending with |. A separator anywhere
    else, a row that does not end with |, and any line of the section after
    the table that reads as a row (table_like) are problems, not lines to
    pass over."""
    match = re.search(rf"^{re.escape(heading)}", text, re.M)
    if match is None:
        return [], [f"no heading {heading}"]
    lines = text[match.end():].splitlines()[1:]
    section = []
    for line in lines:
        if line.startswith("#"):
            break
        section.append(line)
    rows, problems, state = [], [], "before"
    for number, line in enumerate(section, 1):
        stripped = line.strip()
        is_row = stripped.startswith("|")
        if state == "before":
            if not is_row:
                if table_like(line):
                    problems.append(f"{heading}: '{stripped}' reads as a row outside the table")
                continue
            state = "header"
        if state in ("header", "separator", "rows"):
            if not is_row:
                state = "after"
            elif not stripped.endswith("|") or stripped == "|":
                problems.append(f"{heading}: the row '{stripped}' does not end with |")
                continue
        if state == "header":
            if TABLE_SEPARATOR.fullmatch(stripped):
                problems.append(f"{heading}: the table has no header row")
            state = "separator"
            continue
        if state == "separator":
            if not TABLE_SEPARATOR.fullmatch(stripped):
                problems.append(f"{heading}: the second row '{stripped}' is not a separator")
            state = "rows"
            continue
        if state == "rows":
            if TABLE_SEPARATOR.fullmatch(stripped):
                problems.append(f"{heading}: a separator '{stripped}' inside the table")
                continue
            # One | off each end, no more: a doubled one is an empty cell, so the row has a column too many.
            rows.append([c.strip() for c in stripped[1:-1].split("|")])
            continue
        if table_like(line):
            problems.append(f"{heading}: '{stripped}' reads as a row after the table ended")
    if state in ("before", "header", "separator"):
        problems.append(f"{heading}: no table with rows")
    return rows, problems


def backticked(cell):
    return re.findall(r"`([^`]+)`", cell)


def op_range(cell):
    """The operations a cell names; each part between 、 is an ID or a range."""
    ids = []
    for part in re.split(r"[、,]", cell):
        numbers = [int(n) for n in re.findall(r"OP-(\d+)", part)]
        if any(mark in part for mark in ("〜", "～", "~")) and len(numbers) >= 2:
            ids.extend(range(numbers[0], numbers[-1] + 1))
        else:
            ids.extend(numbers)
    return [f"OP-{n:02d}" for n in ids]


def c_functions_of_ops(design, column):
    """OP -> the C function named first in the given column of 8.1."""
    table = {}
    for cells in table_rows(design, "### 8.1"):
        if len(cells) <= column or not cells[0].startswith("OP-"):
            continue
        c = backticked(cells[column])
        if c:
            table[cells[0]] = c[0].split("(")[0].strip()
    return table


def section_8_2(design, ops):
    """The functions of 8.2 and the count each row and the total claim.

    ops maps OP -> C function, for the rows that say '8.1 の N 関数'."""
    names, problems, total = [], [], None
    for cells in table_rows(design, "### 8.2"):
        if len(cells) < 4:
            continue
        count = re.search(r"\d+", cells[3])
        count = int(count.group(0)) if count else None
        if cells[0] == "合計":
            total = count
            continue
        listed = backticked(cells[2])
        from_ops = re.search(r"8\.1 の (\d+) 関数", cells[2])
        if from_ops:
            row = [ops[op] for op in op_range(cells[1]) if op in ops]
            if int(from_ops.group(1)) != len(row):
                problems.append(f"the row '{cells[1]}' says '8.1 の {from_ops.group(1)} 関数' but 8.1 has {len(row)}")
        elif any(t.startswith("_") for t in listed):
            # "_create, _free, ... (each follows ntk_notification_content)"
            prefix = [t for t in listed if t.startswith("ntk_")]
            row = [prefix[0] + t for t in listed if t.startswith("_")] if prefix else []
        else:
            row = [t for t in listed if t.startswith("ntk_")]
        if count is not None and count != len(row):
            problems.append(f"the row '{cells[1]}' says {count} but names {len(row)}")
        names.extend(row)
    return names, total, problems


# The parts a functions cell of an 8.2 by header may be written with, in the
# order they are tried. Anything else is a part the reader cannot place.
FUNCTION_CELL_PARTS = (
    ("name", re.compile(r"`(ntk_\w+)`")),
    ("short", re.compile(r"`(_\w+)`")),
    ("ops", re.compile(r"(OP-\d+(?:\s*[〜～~]\s*OP-\d+)?)")),
    ("ops_count", re.compile(r"の\s*(\d+)")),
    ("group", re.compile(r"（(\d+)）")),
    ("word", re.compile(r"の関数|と|[、。,\s]")),
)


def function_cell(cell, ops, handles):
    """The functions one cell of an 8.2 by header names, and what it cannot read.

    A whole name `ntk_...` stands for itself. A name `_...` is short for the
    longest of handles that the last whole name starts with, then the short
    name: after `ntk_dialog_result_answer_kind`, `_free` is
    ntk_dialog_result_free. OP-a〜OP-b and OP-a、OP-b stand for the functions
    8.1 gives them (ops), and 'の N' after them says how many those are. （N）
    says how many names the cell has named since its last （N）, OP or start.
    The words の関数 and と, and 、 and 。, join the parts. Nothing else is
    read: a part that is none of these is a problem, never passed over."""
    names, problems = [], []
    group, last_whole, last_ops, position = 0, None, None, 0
    while position < len(cell):
        for kind, pattern in FUNCTION_CELL_PARTS:
            match = pattern.match(cell, position)
            if match:
                break
        else:
            problems.append(f"cannot read '{cell[position:]}'")
            break
        position = match.end()
        if kind == "name":
            last_whole = match.group(1)
            names.append(last_whole)
            group += 1
        elif kind == "short":
            base = [h for h in handles if last_whole and last_whole.startswith(h + "_")]
            if not base:
                problems.append(f"`{match.group(1)}` follows no whole name that starts with a handle")
                continue
            names.append(max(base, key=len) + match.group(1))
            group += 1
        elif kind == "ops":
            wanted = op_range(match.group(1))
            missing = [op for op in wanted if op not in ops]
            if missing or not wanted:
                problems.append(f"{match.group(1)} names {', '.join(missing) or 'nothing'} that 8.1 lacks")
            last_ops = [ops[op] for op in wanted if op in ops]
            names.extend(last_ops)
            group = 0
        elif kind == "ops_count":
            if last_ops is None:
                problems.append(f"'{match.group(0)}' follows no OP")
            elif int(match.group(1)) != len(last_ops):
                problems.append(f"'{match.group(0)}' after OPs that are {len(last_ops)} functions")
            last_ops = None
        elif kind == "group":
            if int(match.group(1)) != group:
                problems.append(f"（{match.group(1)}） closes {group} names")
            group = 0
    return names, problems


def section_8_2_by_header(design, ops, handles, declared_in=None):
    """The functions of an 8.2 written as | ヘッダー | 数 | 関数 | (macOS part 2),
    its total and its problems, as section_8_2 returns them.

    A row's header is a `X.h`, with a note in （） after it if any; its count
    is a number, and the names of its functions cell (function_cell) must be
    that many. The row 計 gives the total and is the last. The table is read by
    strict_table_rows. A row of another shape is a problem,
    not a row to skip. declared_in maps a header to the functions Appendix A
    declares in it, so that a row cannot name another header's function."""
    names, total = [], None
    rows, problems = strict_table_rows(design, "### 8.2")
    for cells in rows:
        if total is not None:
            problems.append(f"the row '{' | '.join(cells)}' follows the row 計")
            continue
        if len(cells) != 3:
            problems.append(f"the row '{' | '.join(cells)}' has {len(cells)} columns, not 3")
            continue
        header, count, cell = cells
        if not re.fullmatch(r"\d+", count):
            problems.append(f"the row '{header}' gives '{count}' as its count")
            continue
        if header == "計":
            total = int(count)
            if cell:
                problems.append(f"the row 計 has '{cell}' in its functions cell")
            continue
        label = re.fullmatch(r"`(\w+\.h)`(?:（[^）]+）)?", header)
        if label is None:
            problems.append(f"the row '{header}' does not name a header as `X.h`")
            continue
        row, found = function_cell(cell, ops, handles)
        problems += [f"the row '{header}': {p}" for p in found]
        if int(count) != len(row):
            problems.append(f"the row '{header}' says {count} but names {len(row)}")
        if declared_in is not None:
            own = declared_in.get(label.group(1))
            if own is None:
                problems.append(f"the row '{header}' names a header Appendix A does not have")
            else:
                for function in row:
                    if function not in own:
                        problems.append(f"the row '{header}' names {function}, which Appendix A does not declare in {label.group(1)}")
        names.extend(row)
    return names, total, problems


def error_mapping_rows(design, heading):
    """The rows of a chapter 11 table written Swift case first (macOS part 2):
    | Swift の case | errorCode | C の名前 | 番号 |, and what cannot be read.

    Each row is (case, errorCode, NAME, number). The case is `name`, with a
    note in （） after it if any, or None for a row whose first cell is only a
    note in （）, which then has - as its errorCode. NAME is written `NAME`,
    with a note in （） after it if any. The table is read by
    strict_table_rows. A row of another shape is a problem,
    not a row to skip."""
    rows = []
    found, problems = strict_table_rows(design, heading)
    for cells in found:
        where = f"{heading} '{' | '.join(cells)}'"
        if len(cells) != 4:
            problems.append(f"{where} has {len(cells)} columns, not 4")
            continue
        case_cell, code, name_cell, number = cells
        case = re.fullmatch(r"`([a-z]\w*)`(?:（[^）]+）)?", case_cell)
        note_only = re.fullmatch(r"（[^）]+）", case_cell)
        name = re.fullmatch(r"`([A-Z][A-Z0-9_]*)`(?:（.+）)?", name_cell)
        if case is None and note_only is None:
            problems.append(f"{where}: '{case_cell}' is not `case` or a note")
        elif case is not None and not re.fullmatch(r"\d+", code):
            problems.append(f"{where}: errorCode '{code}' is not a number")
        elif note_only is not None and code != "-":
            problems.append(f"{where}: a row with no case has errorCode '{code}', not -")
        elif name is None:
            problems.append(f"{where}: '{name_cell}' is not `NAME`")
        elif not re.fullmatch(r"\d+", number):
            problems.append(f"{where}: '{number}' is not a number")
        else:
            rows.append((case.group(1) if case else None, int(code) if case else None,
                         name.group(1), int(number)))
    return rows, problems


def error_table(design, heading):
    """NAME -> value from a chapter 11 table, the name as the table writes it."""
    return dict(error_table_rows(design, heading))


def error_table_rows(design, heading):
    """(NAME, value) of every row of a chapter 11 table, a name named twice included."""
    rows = []
    for cells in table_rows(design, heading):
        if len(cells) >= 2 and cells[0].isdigit():
            for name in backticked(cells[1]):
                rows.append((name, int(cells[0])))
    return rows


# ---------------------------------------------------------------------------
# The checks every OS runs the same way
# ---------------------------------------------------------------------------

def check_functions(design, ops, expected, headers, rep, reader=None):
    """The functions of 8.2 against Appendix A and, unless headers is None, the
    headers. ops maps OP -> C function. reader reads 8.2 when it is not
    written the way section_8_2 reads, and returns what that does. Returns
    the functions of 8.2."""
    name = "functions: headers, 8.2 and Appendix A agree"
    in_8_2, total, problems = (reader or section_8_2)(design, ops)
    listed = set(in_8_2)
    if len(in_8_2) != len(listed):
        problems.append("8.2 names a function twice")
    in_appendix = set(expected["function"])
    sides = [("Appendix A", in_appendix)]
    if headers is not None:
        sides.append(("the headers", set(merged(headers)["function"])))
    else:
        name += " (headers skipped: --design-only)"
    for label, other in sides:
        if other - listed:
            problems.append(f"{label} but not 8.2: {', '.join(sorted(other - listed))}")
        if listed - other:
            problems.append(f"8.2 but not {label}: {', '.join(sorted(listed - other))}")
    heading = re.search(r"^### 8\.2 [^\n]*（(\d+)）", design, re.M)
    if total is None:
        problems.append("8.2 has no total")
    elif total != len(listed):
        problems.append(f"8.2 says {total} in all but names {len(listed)}")
    if heading and total is not None and int(heading.group(1)) != total:
        problems.append(f"the heading of 8.2 says {heading.group(1)}, its total {total}")
    if not listed:
        problems.append("8.2 names nothing")
    rep.check(not problems, f"{name} ({len(listed)} functions)", "; ".join(problems))
    return listed


def takes_callback(signature):
    """Whether a declaration takes a callback of its own and a release."""
    callbacks = set(re.findall(r"\bntk_\w+_fn\b", signature))
    return "ntk_release_fn" in callbacks and len(callbacks) > 1


def is_listener(function, signature):
    return bool(re.fullmatch(r"ntk_\w+_add_\w+_listener", function)) and takes_callback(signature)


def check_signatures(expected, actual, rep, problems=None):
    """expected: the declarations of Appendix A; actual: those of the headers,
    merged. problems: what the caller already found (directive_problems)."""
    name = "signatures: the headers declare what Appendix A does"
    problems = list(problems or [])
    for item in sorted(set(expected["unread"]) | set(actual["unread"])):
        problems.append(f"'{item}' is not a declaration or an initializer this check can read")
    for kind in ("function", "callback", "struct", "value", "typedef"):
        for item in sorted(set(expected[kind]) | set(actual[kind])):
            want, got = expected[kind].get(item), actual[kind].get(item)
            if want is None:
                problems.append(f"{kind} {item} is not in Appendix A")
            elif got is None:
                problems.append(f"{kind} {item} is not declared")
            elif want != got:
                problems.append(f"{kind} {item}: Appendix A has '{want}', the header '{got}'")
    compared = sum(len(v) for v in expected.values())
    rep.check(not problems and compared > 0, f"{name} ({compared} declarations)",
              "; ".join(problems) or "nothing was compared")


def error_table_problems(design, values, error_tables):
    """Where the error enumerations and the tables of chapter 11 differ.

    error_tables maps a constant prefix to its heading. A table may write the
    whole name or only what follows the prefix."""
    problems = []
    for prefix, heading in sorted(error_tables.items()):
        table = {}
        for written, value in error_table_rows(design, heading):
            key = written[len(prefix):] if written.startswith(prefix) else written
            if key in table:
                problems.append(f"{heading} names {key} twice")
            table[key] = value
        mine = {k[len(prefix):]: v for k, v in values.items() if k.startswith(prefix)}
        if not table:
            problems.append(f"no table under {heading}")
            continue
        if table != mine:
            differ = sorted(set(table.items()) ^ set(mine.items()))
            problems.append(f"{heading} and {prefix}* differ in {differ}")
    return problems


def error_numbers(text, problems):
    """feature -> {NAME: number} from the text of the table, its problems added.

    The table holds to P1-7 by its shape: a name appears once in a feature, so
    it has one number; a number belongs to one name, so no OS can use it for
    another; and the numbers run from 0 without a hole, because a number no OS
    ever used belongs to nobody and a later value would not know it was free."""
    def no_repeats(pairs):
        names = [name for name, _ in pairs]
        for name in sorted({n for n in names if names.count(n) > 1}):
            problems.append(f"the table names {name} twice in one object")
        return dict(pairs)
    try:
        table = json.loads(text, object_pairs_hook=no_repeats)
    except ValueError as error:
        problems.append(f"the table is not JSON: {error}")
        return {}
    if not isinstance(table, dict) or not table:
        problems.append("the table has no features")
        return {}
    for feature, numbers in table.items():
        if not re.fullmatch(r"[a-z]+", feature) or not isinstance(numbers, dict) or not numbers:
            problems.append(f"{feature} is not a feature with names and numbers")
            table[feature] = {}
            continue
        seen = {}
        for name, number in numbers.items():
            # bool is an int in Python, and true would read as 1.
            if not re.fullmatch(r"[A-Z][A-Z0-9_]*", name) or type(number) is not int or number < 0:
                problems.append(f"{feature}: {name} = {number!r} is not a NAME and a number")
                continue
            if number in seen:
                problems.append(f"{feature}: {number} is both {seen[number]} and {name}")
            seen[number] = name
        holes = sorted(set(range(max(seen, default=-1) + 1)) - set(seen))
        if holes:
            problems.append(f"{feature}: no name has {', '.join(map(str, holes))}")
    return table


def error_number_problems(table, values_by_os, other_features=(), every_os=False):
    """Where the headers of the OSes and the table of numbers differ.

    values_by_os maps an OS to its NTK_ constants. Every error of a header must
    be in the table with the same number; a name of the table an OS lacks is a
    gap there. every_os says values_by_os holds all the OSes the table is for,
    so a name none of them declares is stale. other_features are enumerations
    one OS has by itself (Android.h), which the table is not for."""
    problems = []
    declared = {}
    for os_name, values in values_by_os.items():
        for constant, number in sorted(values.items()):
            # The feature is whatever stands before _ERROR_, so that a prefix
            # the table does not know is reported rather than passed over.
            match = re.fullmatch(r"NTK_(\w+?)_ERROR_(\w+)", constant)
            if not match or match.group(1).lower() in other_features:
                continue
            feature, name = match.group(1).lower(), match.group(2)
            declared.setdefault((os_name, feature), set()).add(name)
            if feature not in table:
                problems.append(f"{os_name}: {constant} belongs to no feature of the table")
            elif name not in table[feature]:
                problems.append(f"{os_name}: {constant} = {number} is not in the table")
            elif table[feature][name] != number:
                problems.append(f"{os_name}: {constant} = {number}, the table says {table[feature][name]}")
        for feature in sorted(table):
            if (os_name, feature) not in declared:
                problems.append(f"{os_name}: no header declares an error of {feature}")
    if every_os:
        for feature, numbers in sorted(table.items()):
            everywhere = set().union(*(declared.get((o, feature), set()) for o in values_by_os))
            for name in sorted(set(numbers) - everywhere):
                problems.append(f"{feature}: no OS declares {name}, which the table has")
    return problems


def check_error_numbers(root, values_by_os, rep, other_features=(), every_os=False):
    names = list(values_by_os)
    oses = " and ".join(names) if len(names) < 3 else f"{', '.join(names[:-1])} and {names[-1]}"
    name = f"numbers: the {oses} errors match {ERROR_NUMBERS} (P1-7)"
    text = read(root, ERROR_NUMBERS, rep, name)
    if text is None:
        return
    problems = []
    table = error_numbers(text, problems)
    problems += error_number_problems(table, values_by_os, other_features, every_os)
    count = sum(len(numbers) for numbers in table.values())
    rep.check(not problems and count > 0, f"{name} ({count} names)", "; ".join(problems) or "the table is empty")


def check_names(headers, feature_of, common_functions, rep,
                name="names: every function, type and constant follows 1.1", handles=False):
    """handles adds two rules: no function has the name of a type, and a
    function X_free takes one X* and nothing else (macOS part 2, 12.3)."""
    problems = [] if headers else ["no header was read"]
    if handles:
        every = merged(headers) if headers else {"function": {}, "callback": {}, "struct": {}, "typedef": {}}
        types = set(every["typedef"]) | set(every["struct"]) | set(every["callback"])
        for function, signature in sorted(every["function"].items()):
            if function in types:
                problems.append(f"{function} is the name of a function and of a type")
            if function.endswith("_free"):
                handle = function[:-len("_free")]
                if handle not in types or not re.fullmatch(rf"\w+ \((?:const )?{handle}\s*\* ?\w*\)", signature):
                    problems.append(f"{function} does not take one {handle}* alone")
    for header, decl in headers.items():
        feature = feature_of.get(header)
        for function in decl["function"]:
            if not re.match(r"^ntk_[a-z0-9]+(_[a-z0-9]+)*$", function):
                problems.append(f"{function} is not lower case words joined by one underscore")
            elif feature and not function.startswith(f"ntk_{feature}_"):
                problems.append(f"{function} in {header} does not start with ntk_{feature}_")
            elif not feature and not common_functions.match(function):
                problems.append(f"{function} in {header} names no feature and is not a common handle")
        for kind in ("callback", "struct", "typedef"):
            for type_name in decl[kind]:
                if feature and not type_name.startswith(f"ntk_{feature}_"):
                    problems.append(f"{kind} {type_name} in {header} does not start with ntk_{feature}_")
                if not type_name.startswith("ntk_"):
                    problems.append(f"{kind} {type_name} in {header} does not start with ntk_")
        for callback in decl["callback"]:
            if not callback.endswith("_fn"):
                problems.append(f"callback {callback} does not end in _fn")
        for constant in decl["value"]:
            if feature and not constant.startswith(f"NTK_{feature.upper()}_"):
                problems.append(f"{constant} in {header} does not start with NTK_{feature.upper()}_")
    rep.check(not problems, name, "; ".join(problems))


def enumerations(text):
    """The constants of each enum block of a header, {NAME: value} per block, in order. What
    declarations leaves unread is left out here too."""
    blocks = []
    for body in re.findall(r"enum \{(.*?)\};", strip_comments(text), re.S):
        block = {}
        for item in (part.strip() for part in body.split(",")):
            match = ENUM_VALUE.fullmatch(item)
            if match:
                block[match.group(1)] = int(match.group(2), 0) << int(match.group(3) or 0)
        if block:
            blocks.append(block)
    return blocks


def enumeration_prefix(names):
    """What the constants of one enumeration share: their common prefix, cut after its last _
    (NTK_NOTIFICATION_TRIGGER_ for TIME_INTERVAL, CALENDAR and LOCATION)."""
    prefix = os.path.commonprefix(sorted(names))
    return prefix[:prefix.rfind("_") + 1]


def _shared_answers(texts):
    """key -> answer of every declaration a set of headers gives a name to, and what cannot be read.

    ("kind", name): function, callback, struct, typedef or value. ("value", NAME): the number.
    ("number", prefix, number): the NAME of an enumeration with that prefix that has the number.
    ("typedef", name): the type. ("returns", name): what a function or a callback returns."""
    answers, unread = {}, []
    for label, text in texts.items():
        found = declarations(text)
        unread += [f"{label}: '{item}'" for item in found["unread"]]
        for kind in ("function", "callback", "struct", "typedef", "value"):
            for name in found[kind]:
                answers[("kind", name)] = kind
        for name, value in found["value"].items():
            answers[("value", name)] = value
        for name, written in found["typedef"].items():
            answers[("typedef", name)] = written
        for kind in ("function", "callback"):
            for name, signature in found[kind].items():
                answers[("returns", name)] = signature.split(" (", 1)[0]
        for block in enumerations(text):
            prefix = enumeration_prefix(block)
            for name, value in block.items():
                answers[("number", prefix, value)] = name
    return answers, unread


def shared_name_problems(own, others):
    """Where what one OS declares under a name the other OSes also declare differs from them (macOS
    part 2, 12.3: the same name means the same, AP-5; and has the same type on every OS, MP2-24).

    own: (label, {header: text}); others: [(label, {header: text})], the order the OSes are followed
    in. Compared, for every name own shares with one of them: the kind of the declaration (a struct
    is not a typedef, an opaque handle not a struct), a constant's number, a typedef's type, and what a
    function or a callback returns; and, in an enumeration whose constants share a prefix with one of
    another OS, that the same number has the same name there (2 is LOCATION on iOS, so a macOS trigger
    kind cannot be 2 under another name). The parameters of a function and the fields of a struct are
    not compared: each OS declares those itself (part 2, chapter 16), and the types they name are
    compared here by their own names.

    Where the other OSes already differ among themselves (Windows numbers its errors its own way, iOS
    and Android name a notification differently), own follows the first of them that declares the
    name. There is no table of names allowed to differ.

    Returns (problems, the number of comparisons)."""
    own_label, own_texts = own
    mine, problems = _shared_answers(own_texts)
    problems = [f"{own_label} {item} cannot be read" for item in problems]
    theirs = []
    for label, texts in others:
        if not texts:
            problems.append(f"no {label} header was read")
            continue
        answers, unread = _shared_answers(texts)
        problems += [f"{label} {item} cannot be read" for item in unread]
        theirs.append((label, answers))
    compared = 0
    for key, answer in sorted(mine.items(), key=lambda item: tuple(map(str, item[0]))):
        given = [(label, answers[key]) for label, answers in theirs if key in answers]
        if not given:
            continue
        compared += 1
        if all(other == answer for _, other in given):
            continue
        if len({other for _, other in given}) > 1 and given[0][1] == answer:
            continue
        differ = ", ".join(f"{label} {other!r}" for label, other in given if other != answer)
        if key[0] == "number":
            problems.append(f"{answer} = {key[2]}: {differ} has that number in the enumeration {key[1]}*")
        else:
            problems.append(f"{key[0]} of {key[1]}: {own_label} {answer!r}, {differ}")
    return problems, compared


def non_ascii_lines(label, data):
    return [f"{label}:{number}" for number, line in enumerate(data.splitlines(), 1)
            if any(byte > 127 for byte in line)]


def check_ascii(texts, rep, label):
    problems = [] if texts else ["nothing was read"]
    for header, text in texts.items():
        problems.extend(non_ascii_lines(header, text.encode("utf-8")))
    rep.check(not problems, f"ascii: {label} are ASCII only", ", ".join(problems))


# The item number of a design (OP-13, NTF-63, CLP-05, N-7) in a public header: a reader cannot follow it, and
# the API reference keeps it after the tag. The rule is written out as a sentence instead (sdk-maintenance
# stage 7, Q2; common.md). Words of the same shape that are not numbers are listed here.
DESIGN_NUMBER = re.compile(r"\b[A-Z][A-Z0-9]{0,3}-\d+\b")
NOT_DESIGN_NUMBERS = frozenset({"UTF-8"})


def design_number_lines(label, text):
    return [f"{label}:{number} {found.group(0)}" for number, line in enumerate(text.splitlines(), 1)
            for found in DESIGN_NUMBER.finditer(line) if found.group(0) not in NOT_DESIGN_NUMBERS]


def check_design_numbers(texts, rep, label):
    problems = [] if texts else ["nothing was read"]
    for header, text in texts.items():
        problems.extend(design_number_lines(header, text))
    rep.check(not problems, f"design numbers: {label} name none", ", ".join(problems))


def common_header_problems(headers, os_only=OS_ONLY_CONSTANTS):
    """Where the Common.h of several OSes break the rules of Android C ABI
    design part 1, 5.2.

    headers maps an OS to its header text, in any number of two or more;
    os_only maps an OS to the regular expression of the constants only it may
    define."""
    problems = []
    if len(headers) < 2:
        problems.append(f"{len(headers)} Common.h cannot be compared")
    decls = {label: declarations(text) for label, text in headers.items()}
    # One: the incomplete types, ntk_release_fn and the common functions,
    # the same once whitespace and comments are gone.
    for kind in ("function", "callback", "typedef"):
        for item in sorted(set().union(*(set(decl[kind]) for decl in decls.values()))):
            having = {label: decl[kind][item] for label, decl in decls.items() if item in decl[kind]}
            lacking = [label for label in decls if label not in having]
            if len(having) == 1:
                problems.append(f"{kind} {item} is only in the {next(iter(having))} Common.h")
            elif lacking:
                problems.append(f"{kind} {item} is not in the {' and '.join(lacking)} Common.h")
            if len(set(having.values())) > 1:
                written = ", ".join(f"{label} has '{text}'" for label, text in having.items())
                problems.append(f"{kind} {item}: {written}")
    for kind in ("struct", "value"):
        for label, decl in decls.items():
            if decl[kind]:
                problems.append(f"the {label} Common.h declares {kind}s: {', '.join(sorted(decl[kind]))}")
    if not all(decl["function"] for decl in decls.values()):
        problems.append("no common function was compared")

    # Two: NTK_CALL is __cdecl only under MSVC, and empty everywhere else.
    for label, text in headers.items():
        guarded = re.search(r"#if defined\(_MSC_VER\)\s*#define NTK_CALL __cdecl\s*#else\s*#define NTK_CALL[ \t]*\n\s*#endif",
                            strip_comments(text))
        if not guarded:
            problems.append(f"the {label} Common.h does not define NTK_CALL as __cdecl under MSVC and empty otherwise")

    # Three: the version names, and NTK_VERSION computed from the three parts.
    version_names = ("NTK_VERSION_MAJOR", "NTK_VERSION_MINOR", "NTK_VERSION_PATCH", "NTK_VERSION")
    for label, text in headers.items():
        defined = macros(text)
        if defined.get("NTK_CALL") != ["__cdecl", ""]:
            problems.append(f"the {label} Common.h defines NTK_CALL as {defined.get('NTK_CALL')}, "
                            "not __cdecl under MSVC and empty otherwise, once each")
        for twice in version_names:
            if len(defined.get(twice, [])) > 1:
                problems.append(f"the {label} Common.h defines {twice} {len(defined[twice])} times")
        try:
            major, minor, patch, whole = (int(defined[n][0], 0) for n in version_names)
        except (KeyError, ValueError):
            problems.append(f"the {label} Common.h lacks one of {', '.join(version_names)} as a number")
            continue
        if whole != (major << 16) | (minor << 8) | patch:
            problems.append(f"the {label} NTK_VERSION {whole:#08x} is not {major}.{minor}.{patch}")
        # Four: any other constant must be one only this OS may have.
        for macro in sorted(set(defined) - set(version_names) - {"NTK_CALL"}):
            if label not in os_only or not re.match(os_only[label], macro):
                problems.append(f"{macro} in the {label} Common.h is neither shared nor allowed for {label} alone")
    return problems
