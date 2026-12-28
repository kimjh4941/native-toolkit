"""Self-tests of scripts/common/feature_names.py and of test_features.json against the real tree."""

import ast
import json
import re
import subprocess
import sys
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ("common", "ios", "mac")]
import feature_names as names  # noqa: E402

FEATURES = ["Clipboard", "Dialog", "Notification", "Share"]
CODE = re.compile(r"\.(kt|swift|cpp|h|cs|m|mm|c)$")
# Unit tests are never left out (design v2, 2, rule 5), so what they touch does not matter here.
UNIT_TESTS = re.compile(r"/src/test/|/IosLibraryTests/|^ios/IosLibraryCApiTests/|/IosLibraryExampleTests/|/MacLibraryTests/"
                        r"|^mac/MacLibraryCApiTests/|^mac/MacLibraryCApiHostlessTests/|/MacLibraryExampleTests/"
                        r"|^windows/WindowsLibraryTest/|^windows/WindowsLibraryCApiTest/|^android/android_library/src/androidTest/")
SELECTED_TESTS = re.compile(r"/src/androidTest|^android/android_library_capi_test/|UITests/|^windows/WindowsLibraryExampleUITest/")


def tracked(*folders):
    """The files git knows, and the new ones it does not ignore: an entry is looked at before it is committed."""
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *folders],
                         capture_output=True, check=True).stdout
    return sorted({p.decode() for p in out.split(b"\0") if p})


def identifiers(text):
    """The identifiers of the code: no comment, no string, no import or namespace line."""
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    text = re.sub(r'"""(?:.*?)"""', '""', text, flags=re.S)
    text = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', text)
    text = re.sub(r"//[^\n]*", " ", text)
    text = re.sub(r"^\s*(?:import|#include|package|namespace|using)\b.*$", "", text, flags=re.M)
    return set(re.findall(r"[A-Za-z_]\w*", text))


def declared(text):
    return set(re.findall(r"\b(?:class|struct|enum|object|interface|protocol|actor)\s+([A-Z]\w+)", text))


def others_named(code, owner, platform):
    """The identifiers of [code] that carry the name of a feature other than [owner]."""
    words = {f.lower() for f in FEATURES} - {owner.lower()}
    return {i for i in code if words & set(names.words(i)) and i not in platform}


def shared_but_owned(sources, table):
    """Test files of one feature whose types another feature's or a common source uses: {file: users}."""
    found = defaultdict(set)
    codes = {path: identifiers(text) for path, text in sources.items()}
    for path, text in sources.items():
        owner = names.feature_of_path(path, table)
        if owner is names.COMMON or not SELECTED_TESTS.search(path) or path.endswith((".cpp", ".c")):
            continue  # what a .cpp declares cannot be used from another file
        types = declared(text)
        for other, code in codes.items():
            if other != path and other.split("/")[0] == path.split("/")[0] and types & code \
                    and names.feature_of_path(other, table) != owner and not types & declared(sources[other]):
                found[path].add(other)
    return found


class Rule(unittest.TestCase):

    def test_the_feature_word_decides(self):
        for name, feature in (
                ("ios/IosLibrary/IosLibrary/Clipboard/IosClipboardManager.swift", "Clipboard"),
                ("com.jonghyunkim.nativetoolkit.notification.NotificationEventsTest", "Notification"),
                ("ReceivedShareLaunchUiTest", "Share"), ("NotificationBuilder", "Notification"),
                ("SharedPreferencesTest", None), ("ViewDialogs", None), ("StructSize", None), ("", None),
                ("ShareDialogUITests", None),
                ("ClipboardHTTPTest", "Clipboard"), ("share_content", "Share")):
            self.assertEqual(names.feature_of(name, FEATURES), feature, name)

    def test_a_run_takes_the_feature_the_common_ones_and_what_touches_it(self):
        self.assertTrue(names.belongs("Share", "Share"))
        self.assertTrue(names.belongs(None, "Share"))
        self.assertTrue(names.belongs("Share", "Dialog", ["Dialog"]))
        self.assertFalse(names.belongs("Share", "Dialog"))
        self.assertFalse(names.belongs("Share", "Dialog", ["Clipboard"]))

    def test_patterns(self):
        for path, pattern, expected in (
                ("a/b/c.txt", "a/**", True), ("a", "a/**", False), ("a/b/c", "a/*", False), ("a/b", "a/*", True),
                ("Doxyfile", "**/Doxyfile", True), ("x/y/Doxyfile", "**/Doxyfile", True), ("x/yDoxyfile", "**/Doxyfile", False),
                ("a/x.docc/y", "**/*.docc/**", True), ("README.ja.md", "README*.md", True), ("x/README.md", "README*.md", False),
                ("a/new\nline", "a/**", True), ("axb", "a.b", False)):
            self.assertEqual(names.matches(path, pattern), expected, (path, pattern))


class Table(unittest.TestCase):

    def broken(self, change):
        table = json.loads(names.TABLE_FILE.read_text(encoding="utf-8"))
        change(table)
        path = Path(self.enterContext(__import__("tempfile").TemporaryDirectory())) / "t.json"
        path.write_text(json.dumps(table), encoding="utf-8")
        with self.assertRaises(names.TableError):
            names.load(path)

    def test_a_wrong_table_stops(self):
        self.broken(lambda t: t.update(also_typo={}))
        self.broken(lambda t: t.pop("also"))
        self.broken(lambda t: t["features"].append("share"))
        self.broken(lambda t: t["features"].append("Share"))
        self.broken(lambda t: t["features"].append("FileDialog"))
        self.broken(lambda t: t["also"].update(linux={}))
        self.broken(lambda t: t["also"]["ios"].update({"A/b": ["Dialogs"]}))
        self.broken(lambda t: t["unnamed"].update({"Probe#x": "Dialog"}))


class RealTree(unittest.TestCase):
    """The table against the sources: an entry that is gone and one that is missing both fail."""

    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.table = names.load()
        cls.paths = tracked()
        product = [p for p in cls.paths if p.split("/")[0] in names.OSES and CODE.search(p) and not UNIT_TESTS.search(p)]
        missing = [p for p in product if not (ROOT / p).is_file()]
        # A checkout with only some folders (CI) must not pass by reading nothing.
        if missing:
            raise AssertionError(f"{len(missing)} sources are not checked out, for example {missing[:3]}")
        cls.sources = {p: (ROOT / p).read_text(encoding="utf-8", errors="replace") for p in product}

    def test_every_pattern_matches_a_file(self):
        rules = self.table["paths"]
        patterns = [*self.table["common_paths"], *rules["nothing"], *rules["site"], *rules["contract"], *rules["also_read_by"], *rules["export_lists"],
                    *(p for group in rules["dist_layer"].values() for p in group),
                    *(p for part in ("runners", "dist") for group in self.table["scripts"][part].values() for p in group),
                    *self.table["scripts"]["also_used_by"]]
        local_only = {"**/.idea/**", "**/xcuserdata/**", "*/*/docs/**"}
        gone = [p for p in patterns if p not in local_only and not any(names.matches(path, p) for path in self.paths)]
        self.assertEqual(gone, [])

    def test_a_source_that_uses_another_feature_is_in_the_table(self):
        platform, touches = set(self.table["platform"]), self.table["touches"]
        found = {}
        for path, text in self.sources.items():
            owner = names.feature_of_path(path, self.table)
            if owner is not names.COMMON:
                used = others_named(identifiers(text), owner, platform)
                if used:
                    found[path] = sorted(used)
        self.assertEqual(found, {path: sorted(entry["names"]) for path, entry in touches.items()},
                         "a source uses another feature: if a test goes through that feature add the test to also, and in "
                         "any case say in touches what the names are. A name of the platform goes to platform")
        for path, entry in touches.items():
            self.assertTrue(entry["why"], path)

    def test_the_platform_names_are_still_used(self):
        used = set().union(*(identifiers(t) for t in self.sources.values()))
        self.assertEqual([n for n in self.table["platform"] if n not in used], [])

    def test_a_shared_test_file_is_common(self):
        self.assertEqual(dict(shared_but_owned(self.sources, self.table)), {}, "add the file or its folder to common_paths")

    def test_the_scans_find_what_they_look_for(self):
        self.assertEqual(others_named(identifiers('let a = MacDialogManager.shared // ClipboardX\nlet s = "NotificationY"'),
                                      "Share", set()), {"MacDialogManager"})
        self.assertEqual(others_named({"NotificationCenter", "shareOne"}, "Share", {"NotificationCenter"}), set())
        sources = {"ios/XUITests/ShareHelper.swift": "struct Helper {}", "ios/XUITests/DialogUITests.swift": "Helper()",
                   "mac/XUITests/DialogUITests.swift": "Helper()"}
        self.assertEqual(dict(shared_but_owned(sources, self.table)),
                         {"ios/XUITests/ShareHelper.swift": {"ios/XUITests/DialogUITests.swift"}})

    def test_the_tests_in_also_exist(self):
        for os_name, tests in self.table["also"].items():
            for test in tests:
                name, method = test.split("/")
                where = [p for p, t in self.sources.items() if p.startswith(f"{os_name}/") and name in declared(t)
                         and re.search(rf"\b{re.escape(method)}\b", t)]
                self.assertTrue(where, test)
                owner = names.feature_of(name, FEATURES)
                self.assertIsNotNone(owner, f"{test} is common and runs with every feature")
                self.assertNotIn(owner, tests[test])

    def test_the_unnamed_android_cases_are_those_of_the_script(self):
        script = (ROOT / "scripts/android/test_android.sh").read_text(encoding="utf-8")
        cases = {f"Host#{n}" for n in re.findall(r"\bhost_result (H-\w+)", script)}
        cases |= {f"Probe#{n}" for n in re.findall(r"\bprobe_(?:result|record) (IT-\w+)", script)}
        self.assertEqual(cases, set(self.table["unnamed"]))

    def test_the_class_tables_of_ios_and_macos_follow_the_rule(self):
        import ios_ui_runner
        import mac_ui_runner
        for runner in (ios_ui_runner, mac_ui_runner):
            classes = runner.UI_CLASSES + runner.SEPARATE_CLASSES + runner.SCRIPT_ONLY_CLASSES
            self.assertGreater(len(classes), 10)
            for name, feature in classes:
                by_rule = names.feature_of(name, FEATURES) or runner.COMMON_FEATURE
                # UpgradeUITests is run by a script of its own, and goes through the notifications.
                if name != runner.UPGRADE_CLASS:
                    self.assertEqual(feature, by_rule, f"{runner.__name__}: {name}")
            self.assertEqual(sorted(runner.FEATURES), FEATURES)

    def test_a_script_used_by_another_os_is_in_the_table(self):
        owners = {Path(p).stem: p for p in self.paths if re.fullmatch(r"scripts/(android|ios|mac|windows)/\w+\.py", p)}
        found = defaultdict(set)
        for path in self.paths:
            if not re.fullmatch(r"(scripts|website/scripts)/.*\.py", path) or "/tests/" in path:
                continue
            user = path.split("/")[1] if path.startswith("scripts/") else "website"
            for node in ast.walk(ast.parse((ROOT / path).read_text(encoding="utf-8"))):
                modules = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module] if isinstance(node, ast.ImportFrom) else []
                for module in modules:
                    owner = owners.get((module or "").split(".")[-1])
                    if owner and owner.split("/")[1] != user:
                        found[owner].add(user)
        self.assertEqual({k: sorted(v) for k, v in found.items()}, self.table["scripts"]["also_used_by"])


if __name__ == "__main__":
    unittest.main()
