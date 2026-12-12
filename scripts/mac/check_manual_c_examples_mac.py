#!/usr/bin/env python3
"""Check the manual's macOS C examples against the C ABI they demonstrate.

The manual's macOS chapters document the C ABI in a "C ABI" section whose
code blocks are plain C (macOS C ABI design part 2, 12.3; manual/1.15.0 is the
first with them). A version whose pages have none, as before 1.15.0, says SKIP
and passes; --require-examples makes that absence a failure. A heading that nearly reads "### C ABI" fails either way.

  headers    what the examples are checked against: the public headers under
             mac/MacLibraryCApi/include, or, while none of them is written
             (until TB-1), the headers of Appendix A of part 2. Some headers
             written and others not is a failure, as is an Appendix A this
             cannot read.
  coverage   every function the headers declare appears in an example
  symbols    every ntk_ and NTK_ name an example uses exists in the headers
  parity     the three languages carry the same code, comments aside
  compile    the examples compile as plain C99 with Xcode's clang against the
             macOS SDK (-Wall -Wextra -Werror)

A file that cannot be read fails its check. The compile check needs Xcode and
says SKIP without it; --require-compile makes its absence a failure, and a
--clang that does not exist always fails. An argument this script does not
know is a usage error.

What every OS checks the same way lives in manual_c_examples_common.py.

Usage:
    python3 scripts/mac/check_manual_c_examples_mac.py [<version>] [--root <tree>]
                                                   [--require-examples] [--require-compile]
                                                   [--keep] [--clang <clang>]

<version> is a folder under manual/ (default: the highest one).
--root aims every path at another copy of the repository, which is how the
self-test breaks one thing at a time without editing the real one.
--keep leaves the generated C files behind, for looking at a compile failure.

Exit status is 1 when any check fails.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / folder) for folder in ('mac', 'ios', 'common')]  # this folder and the shared ones (scripts/README.md)
import manual_c_examples_common as common
from c_abi_contract_common import Report, appendix_headers, declarations

ROOT = Path(__file__).resolve().parents[2]

INCLUDE = "mac/MacLibraryCApi/include"
DESIGN = "artifact/topics/macos-c-abi/designs/2026-11-29-macos-c-abi-c-abi-design-part2.md"
# The public headers that must be there: coverage asks for each function of
# each, so a header that is missing has to fail rather than shrink what is asked for.
HEADERS = ("Common.h", "Clipboard.h", "Dialog.h", "Notification.h", "Share.h")
MANUAL = common.MANUAL
OS_NAME = "macOS"
# The lowest macOS the library supports (part 1, 1.2).
TARGET = "arm64-apple-macos15.0"

# What the examples take as given. Declared for the compile check so the
# fragments stand on their own.
PRELUDE = """/* Generated from the manual's C examples by check_manual_c_examples_mac.py. */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>
#include <NativeToolkitC/Dialog.h>
#include <NativeToolkitC/Notification.h>
#include <NativeToolkitC/Share.h>
"""

# The examples leave results, parameters and helpers unused on purpose, and
# each block becomes a static function nothing calls.
IGNORED_WARNINGS = ("-Wno-unused-variable", "-Wno-unused-parameter", "-Wno-unused-function",
                    "-Wno-unused-but-set-variable")


def at(fragment):
    return ROOT / fragment


def headers_folder(work, rep):
    """The folder holding NativeToolkitC/*.h to check against, or None.

    The real headers when any is written; the headers of Appendix A, written
    into work, while none is."""
    folder = at(f"{INCLUDE}/NativeToolkitC")
    written = [h for h in HEADERS if (folder / h).exists()]
    name = "headers: the examples are checked against the macOS headers"
    if written:
        missing = [h for h in HEADERS if h not in written]
        rep.check(not missing, name, f"cannot read {', '.join(f'{INCLUDE}/NativeToolkitC/{h}' for h in missing)}")
        return at(INCLUDE) if not missing else None
    name = "headers: the examples are checked against Appendix A of part 2 (no macOS header yet)"
    path = at(DESIGN)
    if not path.exists():
        rep.check(False, name, f"cannot read {DESIGN}")
        return None
    found = appendix_headers(path.read_text(encoding="utf-8")) or {}
    problems = [f"Appendix A has no {h}" for h in HEADERS if h not in found]
    problems += [f"{h}: cannot read '{item}'" for h, code in found.items() for item in declarations(code)["unread"]]
    rep.check(not problems, name, "; ".join(problems))
    if problems:
        return None
    target = Path(work) / "include" / "NativeToolkitC"
    target.mkdir(parents=True)
    for header, code in found.items():
        (target / header).write_text(code, encoding="utf-8")
    return target.parent


def exported(include):
    """The functions the headers declare. The export list is _ntk_* (part 1,
    5.4), so the headers are the list; every header there is, not only the
    ones this script knows of, so that a new one adds to what is asked for."""
    names = set()
    for path in sorted((Path(include) / "NativeToolkitC").glob("*.h")):
        names |= set(declarations(path.read_text(encoding="utf-8"))["function"])
    return names


def xcrun(*arguments):
    """What xcrun prints, or None without Xcode."""
    tool = shutil.which("xcrun")
    if tool is None:
        return None
    result = subprocess.run([tool, *arguments], capture_output=True, text=True)
    return result.stdout.strip() or None if result.returncode == 0 else None


def find_clang(given):
    """Xcode's clang, or None; never one found on PATH. An explicit path is returned as given."""
    return given or xcrun("--find", "clang")


def find_sdk():
    """The macOS SDK of the selected Xcode, or None."""
    return xcrun("--sdk", "macosx", "--show-sdk-path")


def check_compile(found, include, rep, require, keep, clang):
    name = "compile: the examples compile as plain C"
    if clang and not Path(clang).exists():
        rep.check(False, name, f"cannot run {clang}")
        return
    compiler, sdk = find_clang(clang), find_sdk()
    if compiler is None or sdk is None:
        if require:
            rep.check(False, name, "Xcode's clang and macOS SDK were not found and --require-compile was given")
        else:
            rep.skip(name, "Xcode's clang and macOS SDK were not found; install Xcode")
        return

    work = Path(tempfile.mkdtemp(prefix="manual-c-examples-mac-"))
    try:
        sources, problems = common.write_sources(found, work, PRELUDE, encoding="utf-8")
        for source in sources:
            result = subprocess.run(
                [compiler, f"--target={TARGET}", "-isysroot", sdk, "-x", "c", "-std=c99", "-Wall", "-Wextra", "-Werror",
                 *IGNORED_WARNINGS, "-fsyntax-only", f"-I{include}", str(source)],
                capture_output=True, text=True, errors="replace")
            if result.returncode != 0:
                errors = [line.strip() for line in result.stderr.splitlines() if "error" in line]
                problems.append(f"{source.name}: {' | '.join(errors) or result.returncode}")
        rep.check(not problems, f"{name} ({len(sources)} examples)", "; ".join(problems)[:2000])
        if keep:
            print(f"  note: the generated files are in {work}")
    finally:
        if not keep:
            shutil.rmtree(work, ignore_errors=True)


USAGE = ("usage: check_manual_c_examples_mac.py [<version>] [--root <tree>] [--require-examples] "
         "[--require-compile] [--keep] [--clang <clang>]")


def parse_arguments(argv):
    """The options and the version; None on a usage error."""
    with_value = {"--root", "--clang"}
    flags = {"--require-examples", "--require-compile", "--keep"}
    parsed, rest = {}, list(argv)
    while rest:
        argument = rest.pop(0)
        if argument in with_value:
            if argument in parsed:
                print(f"{argument} given twice\n{USAGE}", file=sys.stderr)
                return None
            if not rest or rest[0].startswith("--"):
                print(f"{argument} needs a value\n{USAGE}", file=sys.stderr)
                return None
            parsed[argument] = rest.pop(0)
        elif argument in flags:
            parsed[argument] = True
        elif not argument.startswith("--") and "version" not in parsed:
            parsed["version"] = argument
        else:
            print(f"unknown argument {argument}\n{USAGE}", file=sys.stderr)
            return None
    return parsed


def main(argv):
    global ROOT
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parsed = parse_arguments(argv[1:])
    if parsed is None:
        return 2
    if "--root" in parsed:
        ROOT = Path(parsed["--root"]).resolve()

    version = parsed.get("version") or common.latest_version(ROOT)
    rep = Report()
    if version is None:
        rep.check(False, "the manual is readable", f"cannot read {MANUAL}")
        rep.title = "manual/? macOS C examples"
        return 0 if rep.dump() else 1
    rep.title = f"manual/{version} macOS C examples"

    found = common.pages(ROOT, version, rep, OS_NAME,
                         missing_is_failure=parsed.get("--require-examples", False))
    if found is not None:
        with tempfile.TemporaryDirectory(prefix="manual-c-headers-mac-") as work:
            include = headers_folder(work, rep)
            if include is not None:
                common.check_coverage(found, exported(include), rep)
                declared = common.declared_names(include, ".", rep)
                if declared is not None:
                    common.check_symbols(found, declared, rep)
            common.check_parity(found, rep, OS_NAME)
            if include is not None:
                check_compile(found, include, rep, parsed.get("--require-compile", False),
                              parsed.get("--keep", False), parsed.get("--clang"))
    return 0 if rep.dump() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
