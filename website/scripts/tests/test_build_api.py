"""Tests for build_api.py with made-up tools: what it asks of them, and that none of their failures passes.
Run: python3 -m unittest discover -b -s website/scripts/tests"""
import contextlib
import hashlib
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import build_api  # noqa: E402
from site_common import Stop, sha256_file  # noqa: E402

ROOTS = [
    {"path": "a/kotlin", "kind": "dokka", "label": "A (Kotlin)", "entry": "", "make": {"os": "android", "project": "a", "module": "lib", "sources": ["a/lib/src"], "inputs": ["a/lib/"]}},
    {"path": "i/swift", "kind": "docc", "label": "I (Swift)", "entry": "documentation/lib/", "make": {"os": "ios", "project": "i/Lib.xcodeproj", "module": "Lib", "platform": "iOS", "sources": ["i/Lib"], "inputs": ["i/Lib/"]}},
    {"path": "w/cpp", "kind": "doxygen", "label": "W (C++)", "entry": "", "make": {"os": "windows", "about": "The C++ API.", "folder": "w", "sources": ["w/include"], "inputs": ["w/"],
                                                   "settings": ["CALL_GRAPH = NO"], "known_gaps": "gaps.txt"}},
]
FILES = {
    "a/lib/src/A.kt": "package p\nclass Box\n", "i/Lib/Box.swift": "public struct Box {}\n", "w/include/B.h": "void ntk_open(void);\n",
    "w/Doxyfile": "PROJECT_NUMBER = 9.9.9\nEXTRACT_ALL = YES\n", "website/release.json": json.dumps({"release": "1.2.0", "lib": {"android": "3.0.0", "ios": "4.0.0", "macos": "5.0.0", "windows": "6.0.0"}}),
    "website/api-tools.json": json.dumps({"xcode": "26.6", "doxygen": {"version": "1.18.0"}}),
    "website/src/content/docs/guide/windows/index.md": "# Windows\n",
    "website/gaps.txt": "# known\nw/include/B.h: ntk_open is not documented.\n",
    "a/gradlew": """#!{python}
import json, os, pathlib, sys
lib = [a.split("=")[1] for a in sys.argv if a.startswith("-PlibraryVersion=")][0]
out = pathlib.Path("lib/build/dokka/html")
if os.environ.get("FAIL") == "gradlew": print("e: broken"); sys.exit(1)
if "made with JDK" in pathlib.Path(sys.argv[sys.argv.index("--init-script") + 1]).read_text() and os.environ.get("FAIL") != "jdk":
    print("made with JDK 21.0.9, Maker")
if os.environ.get("FAIL") == "offline": print("Failed to download package-list from https://example.com/api/")
for name, text in {"index.html": f"<b>{lib}</b>" if os.environ.get("FAIL") != "version" else "", "lib/p/-box/index.html": "x",
                   "scripts/pages.json": json.dumps([{"location": "index.html"}])}.items():
    (out / name).parent.mkdir(parents=True, exist_ok=True); (out / name).write_text(text)
""",
}
TOOLS = {
    "xcodebuild": """
import json, os, pathlib, sys
if sys.argv[1] == "-version": print("Xcode " + os.environ.get("XCODE", "26.6") + "\\nBuild version 1"); sys.exit()
if "CODE_SIGNING_ALLOWED=NO" not in sys.argv: sys.exit(3)
work = pathlib.Path(sys.argv[sys.argv.index("-derivedDataPath") + 1])
if os.environ.get("FAIL") != "no archive": (work / "Build/Lib.doccarchive").mkdir(parents=True)
(work / "Build/Other.doccarchive").mkdir(parents=True)
for language, names in (("swift", ["box"]), ("clang", ["box", "LIB_SWIFT_H"])):
    graph = work / "symbol-graph" / language / "Lib.symbols.json"
    graph.parent.mkdir(parents=True)
    graph.write_text(json.dumps({"module": {"name": "Lib"}, "symbols": [
        {"accessLevel": "public", "identifier": {"precise": n}, "pathComponents": [n]} for n in names]}))
""",
    "xcrun": """
import json, os, pathlib, sys
if sys.argv[1:4] != ["docc", "process-archive", "transform-for-static-hosting"] or not sys.argv[4].endswith("/Lib.doccarchive"): sys.exit(3)
out = pathlib.Path(sys.argv[sys.argv.index("--output-path") + 1])
out.mkdir()  # like docc, not its parents
for name, text in {"data/documentation/lib/box.json": json.dumps({"metadata": {"externalID": "box"}}),
                   "documentation/lib/box/index.html": sys.argv[sys.argv.index("--hosting-base-path") + 1]}.items():
    (out / name).parent.mkdir(parents=True, exist_ok=True); (out / name).write_text(text)
""",
    "doxygen": """
import os, pathlib, sys
if sys.argv[1] == "--version": print(os.environ.get("DOXYGEN", "1.18.0") + " (abc)"); sys.exit()
settings = {}
for line in sys.stdin.read().splitlines():
    if "=" in line and line[0] != "#": settings[line.split("=")[0].strip()] = line.split("=", 1)[1].strip().strip('"')
html = pathlib.Path(settings["OUTPUT_DIRECTORY"]) / settings["HTML_OUTPUT"]
fail = os.environ.get("FAIL")
everything = settings["EXTRACT_ALL"] == "YES"  # then it does not say what is not documented
page = f"ntk_open {settings['PROJECT_NUMBER']} {settings['GENERATE_LATEX']} {settings['HAVE_DOT']} {settings['CALL_GRAPH']}"
main = pathlib.Path(settings["USE_MDFILE_AS_MAINPAGE"])
if settings["INPUT +"] != str(main) or settings["STRIP_FROM_PATH +"] != str(main.parent): sys.exit(4)
page += " | " + main.read_text().splitlines()[0]
if settings["GENERATE_HTML"] == "YES": html.mkdir(); (html / "index.html").write_text(page + (f" {pathlib.Path.cwd()}/B.h" if fail == "path" else ""))
here = pathlib.Path.cwd()
gaps = [] if fail == "mended" or everything else [f"{here}/include/B.h:3: warning: ntk_open is not documented."]
if fail == "bad command" and everything: gaps = [f"{here}/include/B.h:5: warning: Found unknown command '@x'"]
if fail == "gap" and not everything: gaps += [f"{here}/include/B.h:9: warning: The following parameter of f(int a) is not documented:", "  parameter 'a'", ""]
pathlib.Path(settings["WARN_LOGFILE"]).write_text("warning: Tag 'CLANG_OPTIONS' is not known\\n  To avoid this\\n" + "\\n".join(gaps))
if fail == "dot": print("error: Problems running dot: exit code=127")
""",
    "dot": """
import sys
print("dot - graphviz version 16.1.0 (20261101)", file=sys.stderr)
""",
}


class Build(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="build-api-test-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root, self.bin, self.out = self.tmp / "root", self.tmp / "bin", self.tmp / "out"
        for name, text in FILES.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text.replace("{python}", sys.executable) if name.endswith("gradlew") else text)
        (self.root / "a/gradlew").chmod(0o755)
        (self.root / ".gitignore").write_text("build/\n")
        self.bin.mkdir()
        for name, text in TOOLS.items():
            (self.bin / name).write_text(f"#!{sys.executable}\n{text}")
            (self.bin / name).chmod(0o755)
        # git of macOS asks xcrun and DEVELOPER_DIR where it is, and must not meet the made-up ones
        (self.bin / "git").write_text(f'#!/bin/sh\nunset DEVELOPER_DIR\nPATH="{os.environ["PATH"]}" exec "{shutil.which("git")}" "$@"\n')
        (self.bin / "git").chmod(0o755)
        for command in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "x"]):
            subprocess.run(["git", "-C", str(self.root), *command], check=True)
        self.patch(unittest.mock.patch.dict(os.environ, {"PATH": str(self.bin), "HOME": str(self.tmp), "DEVELOPER_DIR": "x"}))
        self.patch(unittest.mock.patch.multiple(build_api, ROOT=self.root, WEBSITE=self.root / "website", api_roots=lambda: ROOTS))

    def patch(self, patcher):
        patcher.start()
        self.addCleanup(patcher.stop)

    def make(self, version="1.2.0", only=(), any_tools=False, out=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return build_api.make_all(version, out or self.out, list(only), any_tools)

    def stops(self, reason, **how):
        out = pathlib.Path(tempfile.mkdtemp(dir=self.tmp))
        with self.assertRaises(Stop) as caught:
            self.make(out=out, **how)
        self.assertIn(reason, str(caught.exception))
        self.assertFalse((out / "api-info.json").exists())

    def test_everything(self):
        info = self.make()
        self.assertEqual(json.loads((self.out / "api-info.json").read_text()), info)
        self.assertEqual(info, {
            "version": "1.2.0", "commit": build_api.run("git", "rev-parse", "HEAD", cwd=self.root).strip(), "trial": [],
            "tools": {"xcode": "26.6", "doxygen": "1.18.0", "graphviz": "16.1.0", "jdk": "21.0.9, Maker"},
            "public_names": {"a/kotlin": 1, "i/swift": 1, "w/cpp": 1}})
        # each gets its own library's version, over what the Doxyfile says
        self.assertIn("3.0.0", (self.out / "api/a/kotlin/index.html").read_text())
        self.assertEqual((self.out / "api/w/cpp/index.html").read_text(), "ntk_open 6.0.0 NO YES NO | # W (C++) API reference")
        self.assertEqual((self.out / "api/i/swift/documentation/lib/box/index.html").read_text(), "native-toolkit/1.2.0/api/i/swift")
        self.assertEqual([p.name for p in (self.out / "docc").iterdir()], ["Lib.doccarchive"])

    def test_the_tools_failures(self):
        for fail, reason in (
            ("gradlew", "a/kotlin: gradlew failed (1):\ne: broken"), ("version", "does not show the version 3.0.0"), ("offline", "a/kotlin: Dokka could not fetch"), ("jdk", "cannot tell the version of the JDK"),
            ("no archive", "i/swift: xcodebuild made 0 Lib.doccarchive"), ("dot", "w/cpp: Doxygen ended with success, but said: ['error: Problems"),
            ("path", "1 files name a folder of the machine that built them: index.html"),
            ("gap", "wanting:\n  w/include/B.h: The following parameter of f(int a) is not documented: parameter 'a'"),
            ("bad command", "wanting:\n  w/include/B.h: Found unknown command '@x'"),
            ("mended", "take them out of website/gaps.txt:\n  w/include/B.h: ntk_open is not documented."),
        ):
            with self.subTest(fail=fail), unittest.mock.patch.dict(os.environ, {"FAIL": fail}):
                self.stops(reason)

    def test_a_tool_that_is_not_there(self):
        for name in ("doxygen", "dot", "xcodebuild", "xcrun"):
            with self.subTest(name=name):
                (self.bin / name).rename(self.bin / "away")
                self.stops(f"cannot run {name}")
                self.stops(f"cannot run {name}", any_tools=True)
                (self.bin / "away").rename(self.bin / name)

    def test_another_version_of_a_tool(self):
        for tool, name, reason in (("DOXYGEN", "Doxygen", "Doxygen is 1.18.1"), ("XCODE", "Xcode", "Xcode is 26.7")):
            with self.subTest(tool=tool), unittest.mock.patch.dict(os.environ, {tool: reason.split()[-1]}):
                self.stops(reason + ", website/api-tools.json asks for")
                info = self.make(any_tools=True, out=self.tmp / tool)
                self.assertEqual(info["trial"], ["made with --any-tools"])
                self.assertEqual(info["tools"][tool.lower()], reason.split()[-1])
        with unittest.mock.patch.dict(os.environ, {"DOXYGEN": "unknown"}):
            self.stops("cannot tell the version of Doxygen")

    def test_what_makes_it_a_trial(self):
        self.assertEqual(self.make(only=["w/cpp"])["trial"], ["only some of the trees"])
        self.assertEqual(self.make("1.3.0", out=self.tmp / "o2")["trial"], ["website/release.json documents 1.2.0"])
        (self.root / "README.md").write_text("not what the reference is made from")
        self.assertEqual(self.make(out=self.tmp / "o3")["trial"], [])
        (self.root / "i/Lib/New.swift").write_text("x")
        self.assertEqual(self.make(out=self.tmp / "o4")["trial"], ["changes that are not committed: i/Lib/New.swift"])

    def test_what_stops_before_any_tool_runs(self):
        for name in ("doxygen", "xcodebuild"):
            (self.bin / name).write_text("#!/bin/sh\nexit 9\n")
        self.stops("is not a version", version="1.2")
        self.stops("has no ['x/y']", only=["x/y"])
        (self.root / "w/include/B.h").unlink()
        self.stops("1 files of w/include are not in the working tree")
        self.out.mkdir()
        (self.out / "left").write_text("x")
        with self.assertRaisesRegex(Stop, "is not empty"):
            self.make()

    def test_the_entry_page(self):
        (self.root / "w/include/A.h").write_text("/**\n * @file A.h\n * @brief Alerts | panels. And more.\n * @details x\n */\n")
        (self.root / "w/include/sub").mkdir()
        (self.root / "w/include/sub/C.h").write_text("/**\n * @file C.h\n * @brief The clipboard: copying,\n * reading.\n */\n")
        c = {"path": "w/c", "kind": "doxygen", "label": "W (C)", "entry": "", "make": {**ROOTS[2]["make"], "about": "The C ABI."}}
        roots = [*ROOTS, c]
        page = build_api.entry_page(roots[2], roots, "1.2.0")
        self.assertEqual(page, "\n".join([
            "# W (C++) API reference", "", "The C++ API.", "", "@section headers The headers", "",
            "| Header | What it declares |", "|---|---|",
            '| @ref A.h "A.h" | Alerts \\| panels. |', '| @ref B.h "B.h" |  |', '| @ref sub/C.h "C.h" | The clipboard: copying, reading. |', "",
            "@section elsewhere Elsewhere", "",
            '- <a href="/native-toolkit/1.2.0/api/w/c/">W (C)</a>: the other API reference',
            '- <a href="/native-toolkit/1.2.0/guide/windows/">The W guide</a>: how to use each feature, with examples', ""]))
        self.assertNotIn("a/kotlin", page)  # another OS's reference
        for stop, row in (("has no about", {**c, "make": {**c["make"], "about": ""}}),
                          ("no guide for macos", {**c, "make": {**c["make"], "os": "macos"}}),
                          ("no header to list", {**c, "make": {**c["make"], "sources": ["w/none"]}})):
            with self.subTest(stop=stop), self.assertRaisesRegex(Stop, stop):
                build_api.entry_page(row, roots, "1.2.0")

    def test_the_command(self):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(build_api.main(["make", "--version", "1.2.0", "--out", str(self.out), "--only", "w/cpp"]), 0)
            self.assertEqual(build_api.main(["make", "--version", "1.2.0", "--out", str(self.out)]), 1)
        self.assertIn('"graphviz": "16.1.0"', out.getvalue())
        self.assertIn("STOP ", err.getvalue())

    def test_doxygen_is_fetched_and_compared(self):
        package = self.tmp / "package.zip"
        with zipfile.ZipFile(package, "w") as out:
            out.writestr("doxygen-1/doxygen", "#!/bin/sh\necho it runs\n")
        pin = {"url": package.as_uri(), "sha256": hashlib.sha256(package.read_bytes()).hexdigest(), "member": "doxygen-1/doxygen"}
        program = build_api.get_doxygen(pin, self.tmp / "tools")
        self.assertEqual(subprocess.run([program], capture_output=True, text=True).stdout, "it runs\n")
        shutil.rmtree(self.tmp / "tools")
        with self.assertRaisesRegex(Stop, "api-tools.json says 00"):
            build_api.get_doxygen({**pin, "sha256": "0" * 64}, self.tmp / "tools")
        self.assertFalse((self.tmp / "tools/doxygen").exists())
        with self.assertRaisesRegex(Stop, "cannot fetch"):
            build_api.get_doxygen({**pin, "url": (self.tmp / "none.zip").as_uri()}, self.tmp / "tools")


class TheRealTable(unittest.TestCase):
    """api-roots.json itself, against the repository."""

    def test_gradle_is_compared_with_what_its_maker_published(self):
        wrapper = (build_api.ROOT / "android/gradle/wrapper/gradle-wrapper.properties").read_text()
        self.assertRegex(wrapper, r"(?m)^distributionSha256Sum=[0-9a-f]{64}$")

    def test_the_rows(self):
        # asked of git: the job that runs the self-tests checks out only a part of the repository
        files = subprocess.run(["git", "-C", str(build_api.ROOT), "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()
        oses = build_api.read_json(build_api.WEBSITE / "release.json")["lib"]
        for root in build_api.api_roots():
            with self.subTest(path=root["path"]):
                make = root["make"]
                self.assertIn(make["os"], oses)
                for source in make["sources"]:
                    self.assertTrue(any(name.startswith(f"{source}/") for name in files), source)
                    self.assertTrue(f"{source}/".startswith(tuple(make["inputs"])), f"{source} is not among the inputs")
                for place in make["inputs"]:
                    self.assertTrue(place in files or (place.endswith("/") and any(name.startswith(place) for name in files)), place)
                if "known_gaps" in make:
                    self.assertTrue(build_api.known_gaps(make))


if __name__ == "__main__":
    unittest.main()
