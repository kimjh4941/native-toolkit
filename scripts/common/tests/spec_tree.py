"""A specification (record, page, C headers) for the trees of the self-tests. Not a test itself.

add(files) takes a tree as {path: text} whose guides are written, and adds for the feature what
spec_pages.py needs: a header per OS that has a guide, Common.h for the others, a record that covers the guides'
sections, and the page made from them.
"""

import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import spec_pages  # noqa: E402

HEADER = """#ifndef X
#include "Common.h"
typedef int32_t ntk_clipboard_error;
/* NTK_CLIPBOARD_ERROR_GHOST = 99 is only a comment. */
enum {
    NTK_CLIPBOARD_ERROR_NONE = 0,
    NTK_CLIPBOARD_ERROR_UNKNOWN = 4, /**< Anything else. */
    NTK_CLIPBOARD_KIND_TEXT = 1
};
NTK_API ntk_clipboard_error NTK_CALL ntk_clipboard_copy(const char* text);
NTK_API void NTK_CALL ntk_clipboard_free(void* p);
#endif
"""

HEAD = """---
title: "Clipboard across the OSes"
---

<!-- id: purpose-and-terms -->
## Purpose and terms

Words.

"""


def write(files: dict, root: pathlib.Path) -> None:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def generate(files: dict, feature: str = "clipboard", accept: bool = False) -> None:
    """Make the record's tool-written parts (with accept) and the page of the tree."""
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        write(files, root)
        paths = spec_pages.Paths(root)
        f = spec_pages.read(paths, feature)
        if accept:
            shown = {fn for r in f.record["operations"] for o in spec_pages.OSES if r[o] for fn in (r[o]["c"] or {})}
            others = {fn for h in f.headers.values() if h for fn in h["functions"]} - shown
            f.record = spec_pages.accepted(f, sorted(others))
            files[f"website/spec/{feature}.json"] = spec_pages.dump(f.record)
        key = f"website/src/content/docs/spec/{feature}.md"
        files[key] = spec_pages.page_text(f, files[key])


def add(files: dict, record: dict, headers: dict, feature: str = "clipboard") -> dict:
    for os_, folder in spec_pages.HEADERS.items():
        files[f"{folder}/Common.h"] = "/* shared */\n"
        if os_ in headers:
            files[f"{folder}/{feature.capitalize()}.h"] = headers[os_]
    files[f"website/spec/{feature}.json"] = spec_pages.dump(record)
    files[f"website/src/content/docs/spec/{feature}.md"] = HEAD + spec_pages.MARKER.format(feature=feature) + "\n"
    generate(files, feature, accept=True)
    return files
