#!/usr/bin/env python3
r"""Check the macOS distributable against the C ABI's distribution rules.

The rules come from 7.3 of artifact/topics/macos-c-abi/plans/2026-11-22-macos-c-abi-plan.md,
part 1, 5.4 of its C ABI design and part 2, 5.6 and 12.6 (TB-9 runs it). What it
shares with check_ios_dist.py (running the tools, reading otool, nm and
codesign, comparing folders) is taken from there; this file holds what macOS
checks its own way:

  files       one mac-native-toolkit-capi-<version>.xcframework, whose name
              gives the library version, mac-native-toolkit-<version>.xcframework
              at that version, include/NativeToolkitC/, and nothing else: no
              debug build of the capi (Release only: part 1, 5.4) and no
              unity-mac-native-toolkit-* (the bridge is gone in 2.0.0: D-2, D-22)
  slices      both xcframeworks have exactly macos-arm64_x86_64 (arm64 and
              x86_64), as their Info.plist says and as their binaries hold,
              built for macOS (D-11, 7.4)
  symbols     per architecture, the capi exports the functions of the public
              headers of the tree and nothing else (part 2, 8.2)
  swift       the capi ships no Swift module, interface or -Swift.h, its
              Headers/ holds NativeToolkitC/ only and its Modules/ the module
              map only (MP1-21); MacLibrary ships its swiftinterface for both
              architectures
  modules     the capi's module.modulemap is the tree's
  dependencies  per architecture (otool -L): the capi needs
              @rpath/MacLibrary.framework/Versions/A/MacLibrary, the OS's
              frameworks and libraries and /usr/lib/swift/ only, never
              @rpath/libswift*; MacLibrary needs nothing from @rpath; the capi
              embeds no framework (D-9: no MacLibrary.framework inside it)
  exit        neither framework imports what runs a function at exit:
              __cxa_atexit, atexit, __cxa_thread_atexit, _tlv_atexit
  coverage    neither framework has the counters of a build for measuring
              coverage (__llvm_prf_*, __llvm_cov*)
  licence     the folder and both xcframeworks have the tree's LICENSE at the
              top (scripts/common/dist_licence.py)
  install     LC_ID_DYLIB is @rpath/<name>.framework/Versions/A/<name>
  rpath       the capi's LC_RPATH holds the three of MP1-4
              (@executable_path/../Frameworks, @loader_path/../Frameworks,
              @loader_path/../../..) and else /usr/lib/swift only; no
              framework has an absolute LC_RPATH but /usr/lib/swift (it would
              name the builder's machine)
  layout      both are versioned frameworks with their symbolic links (D-9):
              Versions/ holds A and Current, Current is a link to A, and every
              entry at the top but Versions is a link to Versions/Current/<same
              name> whose target is there; the capi's top-level Headers shows
              the public headers (MP1-3)
  signable    a copy of each framework signed ad hoc (codesign -s -: no key and
              no certificate) passes codesign --verify --strict: the user's app
              can sign it again (D-9, plan 3.1). A framework whose links were
              copied as files fails here ("bundle format is ambiguous")
  version     CFBundleShortVersionString is the library version in both
              (MP1-21), which is also the NTK_VERSION_* of the tree's Common.h;
              LSMinimumSystemVersion and LC_BUILD_VERSION's minos (both
              architectures) are 15.0 (D-15); the bundle ids are those of D-12
  signature   D-18 (A): not signed; an architecture carries the linker's ad-hoc
              signature at most (linker-signed, no Authority, no
              TeamIdentifier); no framework has a _CodeSignature folder
  headers     include/NativeToolkitC/, the capi's Headers/NativeToolkitC/ and
              the tree's headers are byte for byte the same
  links       every symbolic link in the folder is one a versioned framework
              has (Versions/Current -> A, a top-level entry -> Versions/Current/
              <same name>); an absolute link, a link out of the folder and a
              broken one fail wherever they are, and the loose headers are files
              (review v1 of TB-9, A-2)
  paths       no file, link or archive entry names an absolute path of the
              machine that built it (/Users/<any name>/, X:\Users\<any name>\,
              /private/tmp/, /var/folders/). What is read, and so what is
              guaranteed, is in c_abi_contract_common.builder_paths_in: the bytes
              (binaries as strings would show them), the same as UTF-16 LE and
              BE, the text with JSON's escapes undone, the strings of JSON and
              property lists (XML and binary), and zip entries to a set depth
              (deeper fails). No user name is in this file
  source      both frameworks were built from the sources in this tree:
              SOURCE-HASH.txt, which the build script writes, against the tree
              (scripts/common/dist_source.py)
  report      a failure names files, never a path of the builder's machine: the
              folder checked and the tree are printed as <dist> and <root>, and
              any other such path as a placeholder (review v1, B-5)

A file that cannot be read fails its check: a check that skips because its
subject is missing reports agreement it never checked.

Usage:
    python3 scripts/mac/check_mac_dist.py [<release> | --dist <folder>] [--root <tree>]

<release> is a folder under dist/ (default: the highest one with a
mac/mac-native-toolkit-capi-<version>.xcframework); --dist names the folder
that holds the two xcframeworks and include/ directly, for a build that is not
under dist/ (scripts/mac/build_mac_library_xcframework.sh --output-dir). --root
aims every path of the tree at another copy of the repository (the self-test).
The tools are the Xcode command line tools: lipo, nm, otool, codesign, ditto.

Exit status is 1 when any check fails.
"""

import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / folder) for folder in ('mac', 'ios', 'common')]  # this folder and the shared ones (scripts/README.md)
import dist_licence  # noqa: E402
import dist_source  # noqa: E402
from c_abi_contract_common import (BUILDER_PATHS, Report, builder_paths_in, coverage_sections, link_problems,  # noqa: E402
                                   redacted, run_checks)
from check_c_abi_contract_ios import check_symbols  # noqa: E402
from check_ios_dist import (EXIT_REGISTRARS, SYSTEM_DEPENDENCY, architectures, build_version, dependencies,  # noqa: E402
                            folder_contents, imports, read_plist, run, signature_problems, version_key)

ROOT = Path(__file__).resolve().parents[2]

LIBRARY = "MacLibrary"
CAPI = "MacLibraryCApi"
XCFRAMEWORK_NAME = {LIBRARY: "mac-native-toolkit", CAPI: "mac-native-toolkit-capi"}
BUNDLE_ID = {LIBRARY: "com.jonghyunkim.nativetoolkit.MacLibrary", CAPI: "com.jonghyunkim.nativetoolkit.MacLibraryCApi"}
HEADERS_IN_TREE = "mac/MacLibraryCApi/include/NativeToolkitC"
MODULE_MAP_IN_TREE = "mac/MacLibraryCApi/MacLibraryCApi/module.modulemap"
MINIMUM_MACOS = "15.0"
SLICE = "macos-arm64_x86_64"
ARCHITECTURES = ["arm64", "x86_64"]
# LC_BUILD_VERSION's platform; otool prints the number or the name.
PLATFORM = {"1", "MACOS"}
CAPI_NEEDS = f"@rpath/{LIBRARY}.framework/Versions/A/{LIBRARY}"
# Part 1, 5.4 (MP1-4).
CAPI_RPATHS = {"@executable_path/../Frameworks", "@loader_path/../Frameworks", "@loader_path/../../.."}
# The one absolute run path the toolchain adds for the OS's Swift libraries.
SWIFT_RPATH = "/usr/lib/swift"
# The entries at the top of each versioned framework, besides Versions (MacLibrary also ships its
# Objective-C header for Swift).
TOP_LEVEL = {LIBRARY: {LIBRARY, "Headers", "Modules", "Resources"}, CAPI: {CAPI, "Headers", "Modules", "Resources"}}
# BUILDER_PATHS, the builder's machine as text and as JSON escapes, is c_abi_contract_common's (shared with
# check_ios_dist.py).
USAGE = "usage: check_mac_dist.py [<release> | --dist <folder>] [--root <tree>]"


def capi_versions(folder):
    """The library versions of the capi xcframeworks in a folder, debug builds aside."""
    prefix = XCFRAMEWORK_NAME[CAPI] + "-"
    return sorted(path.name[len(prefix):-len(".xcframework")] for path in folder.glob(f"{prefix}*.xcframework")
                  if not path.name.endswith("-debug.xcframework"))


def default_release(root):
    found = [path.name for path in (root / "dist").glob("*") if capi_versions(path / "mac")]
    return max(found, key=version_key) if found else None


def framework(dist, module, version):
    return dist / f"{XCFRAMEWORK_NAME[module]}-{version}.xcframework" / SLICE / f"{module}.framework"


def contents(dist, module, version):
    """The framework's Versions/A, where its files are (the top holds links)."""
    return framework(dist, module, version) / "Versions" / "A"


def binary(dist, module, version):
    return contents(dist, module, version) / module


def held(path):
    """The architectures a binary holds, so that a missing one is reported once, by slices; both when they
    cannot be read (then the checks that read them fail)."""
    has = architectures(path)
    return ARCHITECTURES if isinstance(has, str) else has


def tree_functions(root):
    """The functions the tree's public headers declare."""
    return sorted({match for path in (root / HEADERS_IN_TREE).glob("*.h")
                   for match in re.findall(r"NTK_CALL\s*\**\s*(ntk_\w+)\s*\(", path.read_text(encoding="utf-8"))})


def header_version(root):
    """MAJOR.MINOR.PATCH from the tree's Common.h, or None."""
    try:
        text = (root / HEADERS_IN_TREE / "Common.h").read_text(encoding="utf-8")
    except OSError:
        return None
    parts = [re.search(rf"^#define NTK_VERSION_{part}\s+(\d+)\s*$", text, re.M) for part in ("MAJOR", "MINOR", "PATCH")]
    return ".".join(match.group(1) for match in parts) if all(parts) else None


def check_files(dist, version, rep):
    name = "files: both xcframeworks, include/NativeToolkitC/ and nothing else (no debug capi, no unity-mac-native-toolkit)"
    wanted = {f"{XCFRAMEWORK_NAME[LIBRARY]}-{version}.xcframework", f"{XCFRAMEWORK_NAME[CAPI]}-{version}.xcframework",
              "include"}
    problems = []
    missing = sorted(item for item in wanted if not (dist / item).is_dir())
    if not (dist / "include" / "NativeToolkitC").is_dir():
        missing.append("include/NativeToolkitC")
    if missing:
        problems.append(f"missing in {dist}: {', '.join(missing)}")
    present = {path.name for path in dist.iterdir() if path.name != ".DS_Store"} if dist.is_dir() else set()
    for extra in sorted(present - wanted - {dist_source.STAMP, dist_licence.LICENCE}):
        if extra.startswith(XCFRAMEWORK_NAME[CAPI] + "-") and extra.endswith("-debug.xcframework"):
            problems.append(f"{extra}: the capi ships in Release only (part 1, 5.4)")
        elif extra.startswith("unity-mac-native-toolkit-"):
            problems.append(f"{extra}: the bridge is not in the 2.0.0 distributable (D-2, D-22)")
        else:
            problems.append(f"{extra} is not part of the distributable")
    extra_includes = sorted(path.name for path in (dist / "include").iterdir()
                            if path.name not in ("NativeToolkitC", ".DS_Store")) if (dist / "include").is_dir() else []
    if extra_includes:
        problems.append(f"include/ also holds {', '.join(extra_includes)}")
    rep.check(not problems, name, "; ".join(problems))


def check_slices(dist, version, rep):
    for module in (LIBRARY, CAPI):
        name = f"slices: {module} has {SLICE} (arm64, x86_64) only, built for macOS"
        xcframework = dist / f"{XCFRAMEWORK_NAME[module]}-{version}.xcframework"
        info = read_plist(xcframework / "Info.plist")
        if info is None:
            rep.check(False, name, f"cannot read {xcframework.name}/Info.plist")
            continue
        problems = []
        listed = {}
        for library in info.get("AvailableLibraries", []):
            listed[library.get("LibraryIdentifier")] = (sorted(library.get("SupportedArchitectures", [])),
                                                        library.get("SupportedPlatformVariant"),
                                                        library.get("SupportedPlatform"), library.get("LibraryPath"),
                                                        library.get("BinaryPath"))
        if sorted(map(str, listed)) != [SLICE]:
            problems.append(f"Info.plist lists {sorted(map(str, listed))}, not [{SLICE}]")
        on_disk = sorted(path.name for path in xcframework.iterdir() if path.is_dir()) if xcframework.is_dir() else []
        if on_disk != [SLICE]:
            problems.append(f"the folder holds {on_disk}, not [{SLICE}]")
        if SLICE in listed:
            expected = (ARCHITECTURES, None, "macos", f"{module}.framework", f"{module}.framework/Versions/A/{module}")
            if listed[SLICE] != expected:
                problems.append(f"Info.plist says {SLICE} is {listed[SLICE]}, not {expected}")
        path = binary(dist, module, version)
        has = architectures(path)
        if isinstance(has, str):
            problems.append(has)
        else:
            if has != ARCHITECTURES:
                problems.append(f"{SLICE} holds {has}, not {ARCHITECTURES}")
            for arch in has:
                platform = build_version(path, arch)
                if isinstance(platform, str):
                    problems.append(platform)
                elif platform[0] not in PLATFORM:
                    problems.append(f"{arch} is built for platform {platform[0]}")
        rep.check(not problems, name, "; ".join(problems))


def check_capi_symbols(root, dist, version, rep):
    functions = tree_functions(root)
    if not functions:
        rep.check(False, "symbols: the capi exports the functions of the public headers", f"cannot read {HEADERS_IN_TREE}/*.h")
        return
    symbols = Report()
    check_symbols(str(binary(dist, CAPI, version)), None, ",".join(ARCHITECTURES), set(functions), symbols)
    for line in symbols.lines:
        line = re.sub(r"symbols: the library exports the _ntk_\* of 8\.2 less what is not implemented yet, and nothing else \(AP-15\)",
                      "symbols: the capi exports the functions of the public headers and nothing else (8.2)", line)
        rep.lines.append(line)
    rep.failed = rep.failed or symbols.failed


def entries(folder):
    """The names in a folder, or [] when it is not one (.DS_Store aside)."""
    return sorted(path.name for path in folder.iterdir() if path.name != ".DS_Store") if folder.is_dir() else []


def check_swift(dist, version, rep):
    name = "swift: the capi ships no Swift module, interface or -Swift.h; Headers/ holds NativeToolkitC/ and Modules/ the module map only"
    problems = []
    root = contents(dist, CAPI, version)
    if not root.is_dir():
        problems.append(f"cannot read {CAPI}.framework/Versions/A")
    else:
        if entries(root / "Headers") != ["NativeToolkitC"]:
            problems.append(f"Headers/ holds {entries(root / 'Headers')}, not only NativeToolkitC/")
        if entries(root / "Modules") != ["module.modulemap"]:
            problems.append(f"Modules/ holds {entries(root / 'Modules')}, not only module.modulemap")
        swift_files = sorted(str(path.relative_to(root)) for path in root.rglob("*")
                             if path.name.endswith("-Swift.h") or path.suffix in
                             (".swiftmodule", ".swiftinterface", ".swiftdoc", ".swiftsourceinfo") or path.name.endswith(".abi.json"))
        if swift_files:
            problems.append(f"it has {', '.join(swift_files)}")
    rep.check(not problems, name, "; ".join(problems))

    name = "swift: MacLibrary ships its swiftinterface for arm64 and x86_64"
    module = contents(dist, LIBRARY, version) / "Modules" / f"{LIBRARY}.swiftmodule"
    missing = [f"{arch}-apple-macos.swiftinterface" for arch in ARCHITECTURES
               if not (module / f"{arch}-apple-macos.swiftinterface").is_file()]
    rep.check(not missing, name, f"no {', '.join(missing)} in {LIBRARY}.swiftmodule")


def check_modules(root, dist, version, rep):
    name = "modules: the capi's Modules/module.modulemap is the tree's"
    try:
        tree = (root / MODULE_MAP_IN_TREE).read_bytes()
    except OSError:
        rep.check(False, name, f"cannot read {MODULE_MAP_IN_TREE}")
        return
    path = contents(dist, CAPI, version) / "Modules" / "module.modulemap"
    if not path.is_file():
        rep.check(False, name, "the capi has no Modules/module.modulemap")
    else:
        rep.check(path.read_bytes() == tree, name, "it differs from the tree")


def check_dependencies(dist, version, rep):
    for module in (LIBRARY, CAPI):
        if module == CAPI:
            name = f"dependencies: the capi needs {CAPI_NEEDS}, the OS and /usr/lib/swift/ only, and embeds no framework"
        else:
            name = "dependencies: MacLibrary needs the OS and /usr/lib/swift/ only"
        problems = []
        path = binary(dist, module, version)
        for arch in held(path):
            found = dependencies(path, arch)
            if isinstance(found, str):
                problems.append(found)
                continue
            _, libraries = found
            if not libraries:
                problems.append(f"{arch}: no dependency was read")
                continue
            allowed = {CAPI_NEEDS} if module == CAPI else set()
            other = [library for library in libraries if library not in allowed and not SYSTEM_DEPENDENCY.match(library)]
            if other:
                problems.append(f"{arch} needs {', '.join(other)}")
            if module == CAPI and CAPI_NEEDS not in libraries:
                problems.append(f"{arch} does not need {CAPI_NEEDS}")
        if module == CAPI:
            root = framework(dist, CAPI, version)
            if root.is_dir():
                nested = sorted(str(item.relative_to(root)) for item in root.rglob("*")
                                if item.suffix == ".framework" or item.name == "Frameworks")
                if nested:
                    problems.append(f"it embeds {', '.join(nested)}")
            else:
                problems.append(f"cannot read {CAPI}.framework")
        rep.check(not problems, name, "; ".join(problems))


def check_exit(dist, version, rep):
    name = "exit: neither framework imports __cxa_atexit, atexit, __cxa_thread_atexit or _tlv_atexit"
    problems = []
    for module in (LIBRARY, CAPI):
        path = binary(dist, module, version)
        for arch in held(path):
            found = imports(path, arch)
            if isinstance(found, str):
                problems.append(found)
            elif EXIT_REGISTRARS & found:
                problems.append(f"{module} {arch} imports {', '.join(sorted(EXIT_REGISTRARS & found))}")
    rep.check(not problems, name, "; ".join(problems))


def check_coverage(dist, version, rep):
    name = "coverage: neither framework counts what runs, as a build for measuring coverage does"
    problems = []
    for module in (LIBRARY, CAPI):
        found = coverage_sections(binary(dist, module, version))
        if found:
            problems.append(found if isinstance(found, str) else f"{module} has {', '.join(found)}")
    rep.check(not problems, name, "; ".join(problems))


def check_licence(root, dist, version, rep):
    parts = {"the folder": dist, **{module: dist / f"{XCFRAMEWORK_NAME[module]}-{version}.xcframework" for module in (LIBRARY, CAPI)}}
    dist_licence.check(root, "mac", {part: dist_licence.reader(folder) for part, folder in parts.items()}, rep)


def check_install(dist, version, rep):
    name = "install: LC_ID_DYLIB is @rpath/<name>.framework/Versions/A/<name>"
    problems = []
    for module in (LIBRARY, CAPI):
        path = binary(dist, module, version)
        for arch in held(path):
            found = dependencies(path, arch)
            if isinstance(found, str):
                problems.append(found)
            elif found[0] != f"@rpath/{module}.framework/Versions/A/{module}":
                problems.append(f"{module} {arch} is {found[0]}")
    rep.check(not problems, name, "; ".join(problems))


def run_paths(path, arch):
    """The LC_RPATH entries of one architecture, or an error text."""
    code, out, err = run("otool", "-arch", arch, "-l", str(path))
    if code != 0:
        return f"otool -l {path.name} ({arch}) failed: {err.strip()}"
    if "cmd LC_ID_DYLIB" not in out:
        return f"{path.name} ({arch}): otool -l listed no LC_ID_DYLIB: the load commands were not read"
    return re.findall(r"cmd LC_RPATH\n\s*cmdsize \d+\n\s*path (.+?) \(offset \d+\)", out)


def check_rpath(dist, version, rep):
    name = ("rpath: the capi has the run paths of MP1-4 (and /usr/lib/swift) only; no framework has an absolute "
            "run path but /usr/lib/swift")
    problems = []
    for module in (LIBRARY, CAPI):
        path = binary(dist, module, version)
        for arch in held(path):
            found = run_paths(path, arch)
            if isinstance(found, str):
                problems.append(found)
                continue
            # A home folder is not printed (the paths check names the file).
            absolute = [re.sub(r"^/Users/[^/]+", "/Users/<name>", entry) for entry in found
                        if entry.startswith("/") and entry != SWIFT_RPATH]
            if absolute:
                problems.append(f"{module} {arch} has the absolute run path(s) {', '.join(absolute)}")
            if module == CAPI:
                if not CAPI_RPATHS <= set(found):
                    problems.append(f"the capi {arch} lacks {', '.join(sorted(CAPI_RPATHS - set(found)))}")
                other = sorted(set(found) - CAPI_RPATHS - {SWIFT_RPATH})
                if other:
                    problems.append(f"the capi {arch} also has {', '.join(other)}")
    rep.check(not problems, name, "; ".join(problems))


def check_layout(dist, version, rep):
    name = "layout: both are versioned frameworks whose top-level entries and Versions/Current are symbolic links (D-9)"
    problems = []
    for module in (LIBRARY, CAPI):
        root = framework(dist, module, version)
        if not root.is_dir():
            problems.append(f"cannot read {module}.framework")
            continue
        versions = root / "Versions"
        if versions.is_symlink() or not versions.is_dir():
            problems.append(f"{module}: Versions is not a folder")
            continue
        if entries(versions) != ["A", "Current"]:
            problems.append(f"{module}: Versions/ holds {entries(versions)}, not A and Current")
        current = versions / "Current"
        if not current.is_symlink() or current.readlink() != Path("A"):
            problems.append(f"{module}: Versions/Current is not a symbolic link to A")
        if (versions / "A").is_symlink():
            problems.append(f"{module}: Versions/A is a symbolic link")
        top = set(entries(root)) - {"Versions"}
        if top != TOP_LEVEL[module]:
            problems.append(f"{module}: the top holds {sorted(top)}, not {sorted(TOP_LEVEL[module])}")
        for entry in sorted(top):
            link = root / entry
            if not link.is_symlink():
                problems.append(f"{module}: {entry} at the top is a copy, not a symbolic link")
            elif link.readlink() != Path("Versions/Current") / entry:
                problems.append(f"{module}: {entry} links to {link.readlink()}, not Versions/Current/{entry}")
            elif not (versions / "A" / entry).exists() or (versions / "A" / entry).is_symlink():
                problems.append(f"{module}: Versions/A/{entry} is not there")
    if not (framework(dist, CAPI, version) / "Headers" / "NativeToolkitC" / "Common.h").is_file():
        problems.append("the capi's Headers/NativeToolkitC/Common.h cannot be read from the top (MP1-3)")
    rep.check(not problems, name, "; ".join(problems))


def check_signable(dist, version, rep):
    name = "signable: a copy of each framework signed ad hoc (codesign -s -) passes codesign --verify --strict (D-9)"
    problems = []
    with tempfile.TemporaryDirectory() as folder:
        for module in (LIBRARY, CAPI):
            source = framework(dist, module, version)
            if not source.is_dir():
                problems.append(f"cannot read {module}.framework")
                continue
            copy = Path(folder) / f"{module}.framework"
            code, out, err = run("ditto", str(source), str(copy))
            if code != 0:
                problems.append(f"ditto {module}.framework failed: {(out + err).strip()}")
                continue
            # Ad hoc: no key, no certificate and no keychain is used.
            code, out, err = run("codesign", "--sign", "-", "--force", str(copy))
            if code != 0:
                problems.append(f"{module}: codesign --sign - failed: {(out + err).strip().replace(folder, '<copy>')}")
                continue
            code, out, err = run("codesign", "--verify", "--strict", str(copy))
            if code != 0:
                problems.append(f"{module}: codesign --verify --strict failed: {(out + err).strip().replace(folder, '<copy>')}")
    rep.check(not problems, name, "; ".join(problems))


def check_version(root, dist, version, rep):
    name = (f"version: {version} in both (MP1-21) and in Common.h, minimum macOS {MINIMUM_MACOS} (D-15), "
            "the bundle ids of D-12")
    problems = []
    declared = header_version(root)
    if declared != version:
        problems.append(f"the tree's Common.h says {declared}, the xcframework's name {version}")
    for module in (LIBRARY, CAPI):
        info = read_plist(contents(dist, module, version) / "Resources" / "Info.plist")
        if info is None:
            problems.append(f"cannot read {module} Resources/Info.plist")
            continue
        expected = {"CFBundleShortVersionString": version, "LSMinimumSystemVersion": MINIMUM_MACOS,
                    "CFBundleIdentifier": BUNDLE_ID[module], "CFBundleExecutable": module, "CFBundlePackageType": "FMWK"}
        for key, value in expected.items():
            if info.get(key) != value:
                problems.append(f"{module} has {key} = {info.get(key)}, not {value}")
        path = binary(dist, module, version)
        for arch in held(path):
            found = build_version(path, arch)
            if isinstance(found, str):
                problems.append(found)
            elif found[1] != MINIMUM_MACOS:
                problems.append(f"{module} {arch} has minos {found[1]}")
    rep.check(not problems, name, "; ".join(problems))


def check_signature(dist, version, rep):
    name = "signature: not signed; an architecture carries the linker's ad-hoc signature at most (D-18)"
    problems = []
    for module in (LIBRARY, CAPI):
        root = framework(dist, module, version)
        if not root.is_dir():
            problems.append(f"cannot read {module}.framework")
            continue
        sealed = sorted(str(path.relative_to(root)) for path in root.rglob("_CodeSignature"))
        if sealed:
            problems.append(f"{module} has {', '.join(sealed)}")
        for arch in held(binary(dist, module, version)):
            code, out, err = run("codesign", "-dv", "--verbose=4", "--arch", arch, str(root))
            text = out + err
            if code != 0 and "not signed at all" not in text:
                problems.append(f"{module} {arch}: codesign -dv failed: {text.strip()}")
                continue
            # The linker's ad-hoc signature is allowed on every architecture (simulator=True in the iOS rule).
            problems += [f"{module} {arch} {problem}" for problem in signature_problems(text, simulator=True)]
    rep.check(not problems, name, "; ".join(problems))


def check_headers(root, dist, version, rep):
    name = "headers: include/NativeToolkitC/, the capi's Headers/NativeToolkitC/ and the tree are the same"
    tree = folder_contents(root / HEADERS_IN_TREE)
    if not any(entry.endswith(".h") for entry in tree):
        rep.check(False, name, f"cannot read {HEADERS_IN_TREE}/*.h")
        return
    copies = {"include/": dist / "include" / "NativeToolkitC",
              "Headers/": contents(dist, CAPI, version) / "Headers" / "NativeToolkitC"}
    problems = loose_header_links(dist)
    for label, folder in copies.items():
        copy = folder_contents(folder)
        if sorted(copy) != sorted(tree):
            problems.append(f"{label} has {sorted(copy)}, the tree {sorted(tree)}")
        else:
            changed = [header for header in tree if copy[header] != tree[header]]
            if changed:
                problems.append(f"{label} differs from the tree in {', '.join(changed)}")
    rep.check(not problems, name, "; ".join(problems))


def loose_header_links(dist):
    """The loose headers must be files: include/, include/NativeToolkitC/ and each header (review v1, A-2)."""
    include = dist / "include"
    entries = [include, include / "NativeToolkitC"] + (sorted((include / "NativeToolkitC").iterdir())
                                                       if (include / "NativeToolkitC").is_dir() else [])
    return [f"{path.relative_to(dist)} is a symbolic link, not a file" for path in entries if path.is_symlink()]


def framework_link(relative, target):
    """Whether a link is one a versioned framework of this distributable has."""
    parts = relative.parts
    frameworks = [index for index, part in enumerate(parts) if part.endswith(".framework")]
    if len(frameworks) != 1:
        return False
    module = parts[frameworks[0]][:-len(".framework")]
    inside = parts[frameworks[0] + 1:]
    if module not in TOP_LEVEL:
        return False
    if inside == ("Versions", "Current"):
        return target == "A"
    return len(inside) == 1 and inside[0] in TOP_LEVEL[module] and target == f"Versions/Current/{inside[0]}"


def check_links(dist, rep):
    name = "links: only the versioned frameworks' own relative links; none absolute, out of the folder or broken (A-2)"
    problems = link_problems(dist, framework_link) + loose_header_links(dist)
    rep.check(not problems, name, "; ".join(problems))


def check_paths(dist, rep):
    name = "paths: no file names an absolute path of the machine that built it (/Users/, /private/tmp/, /var/folders/)"
    # The path itself is not printed: it is what must not be copied anywhere.
    files, hits = builder_paths_in(dist)
    rep.check(files > 0 and not hits, name, "; ".join(hits) if hits else f"no file was read in {dist}")

def parse_arguments(argv):
    with_value = {"--root", "--dist"}
    parsed, rest, positional = {}, list(argv), []
    while rest:
        argument = rest.pop(0)
        if argument in with_value:
            if argument in parsed or not rest or rest[0].startswith("--"):
                return None
            parsed[argument] = rest.pop(0)
        elif argument.startswith("--"):
            return None
        else:
            positional.append(argument)
    if len(positional) > 1 or (positional and "--dist" in parsed):
        return None
    parsed["release"] = positional[0] if positional else None
    return parsed


def checked(argv):
    parsed = parse_arguments(argv)
    if parsed is None:
        print(USAGE, file=sys.stderr)
        return 2
    if shutil.which("codesign") is None or shutil.which("otool") is None:
        print("the Xcode command line tools (otool, codesign) are not on PATH", file=sys.stderr)
        return 1
    root = Path(parsed.get("--root") or ROOT).resolve()
    if "--dist" in parsed:
        dist = Path(parsed["--dist"]).resolve()
        label = str(dist)
    else:
        release = parsed["release"] or default_release(root)
        if release is None:
            print(redacted(f"no dist/<release>/mac/{XCFRAMEWORK_NAME[CAPI]}-<version>.xcframework under {root}",
                           (root, "<root>")), file=sys.stderr)
            return 1
        dist = root / "dist" / release / "mac"
        label = release
    # The library version differs from the release (dist/1.15.0 ships macOS 2.0.0); it is read from the capi
    # xcframework's name.
    versions = capi_versions(dist) if dist.is_dir() else []
    version = versions[0] if len(versions) == 1 else "?"
    rep = Report(redacted(f"macOS distribution {label} (library {version})", (dist, "<dist>"), (root, "<root>")))
    rep.check(len(versions) == 1, f"files: one {XCFRAMEWORK_NAME[CAPI]}-<version>.xcframework tells the library version",
              f"found {versions} in {dist}")
    # Each check runs on its own: one that raises fails under its role, with no path and no traceback (B-5).
    # The links are checked before anything reads through one (review v2, B-5).
    run_checks(rep, [
        ("source", dist_source.check, (root, "mac", dist, rep,)),
        ("files", check_files, (dist, version, rep,)),
        ("links", check_links, (dist, rep,)),
        ("slices", check_slices, (dist, version, rep,)),
        ("symbols", check_capi_symbols, (root, dist, version, rep,)),
        ("swift", check_swift, (dist, version, rep,)),
        ("modules", check_modules, (root, dist, version, rep,)),
        ("dependencies", check_dependencies, (dist, version, rep,)),
        ("exit", check_exit, (dist, version, rep,)),
        ("coverage", check_coverage, (dist, version, rep,)),
        ("licence", check_licence, (root, dist, version, rep,)),
        ("install", check_install, (dist, version, rep,)),
        ("rpath", check_rpath, (dist, version, rep,)),
        ("layout", check_layout, (dist, version, rep,)),
        ("signable", check_signable, (dist, version, rep,)),
        ("version", check_version, (root, dist, version, rep,)),
        ("signature", check_signature, (dist, version, rep,)),
        ("headers", check_headers, (root, dist, version, rep,)),
        ("paths", check_paths, (dist, rep,)),
    ])
    # No line prints a path of the builder's machine (B-5).
    rep.lines = [redacted(line, (dist, "<dist>"), (root, "<root>")) for line in rep.lines]
    return 0 if rep.dump() else 1


def main(argv):
    """checked, and nothing it raises reaches the terminal as a traceback (whose lines name paths): the kind of the
    error only (review v2 of macos-c-abi TB-9, B-5)."""
    try:
        return checked(argv)
    except Exception as error:  # noqa: BLE001 - reported without its text, which may name a path
        print(f"the checker stopped: {type(error).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
