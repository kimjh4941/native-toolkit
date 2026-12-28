"""Self-test of scripts/common/api_swift.py.

fixtures/api_swift/Sample.swiftinterface is what the Swift compiler wrote for Sample.swift. Each case edits that text
the way the compiler would write a change of the source, and says what the comparison must answer. It needs
swift-api-digester from Xcode and is skipped where there is none.
"""

import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

COMMON = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COMMON))
import api_swift  # noqa: E402
from api_common import ADDED, BREAKING, CHANGED, NEW, REMOVED  # noqa: E402

INTERFACE = (Path(__file__).resolve().parent / "fixtures" / "api_swift" / "Sample.swiftinterface").read_text(encoding="utf-8")

# case: (what is edited, what the comparison must say of it).
CASES = {
    "nothing": ([], []),
    "the name only the body uses": ([("of name: Swift.String", "of title: Swift.String")], []),
    "a function is gone": ([("  final public func count(at index: Swift.Int) -> Swift.Int\n", "")], [(BREAKING, REMOVED, "Manager.count(at:)")]),
    "a class is gone": ([("public typealias Done = @Sendable (Swift.Bool) -> Swift.Void\n", "")], [(BREAKING, REMOVED, "Done")]),
    "a label": ([("count(of name", "count(for name")], [(BREAKING, REMOVED, "Manager.count(of:)"), (ADDED, NEW, "Manager.count(for:)")]),
    "another name": ([("func count(of name", "func total(of name")], [(BREAKING, REMOVED, "Manager.count(of:)"), (ADDED, NEW, "Manager.total(of:)")]),
    "a default is gone": ([("options: Sample.Options = Options()", "options: Sample.Options")], [(BREAKING, CHANGED, "Manager.copy(_:options:completion:)")]),
    "a handler has to be Sendable": ([("@escaping (Swift.Bool)", "@escaping @Sendable (Swift.Bool)")], [(BREAKING, CHANGED, "Manager.copy(_:options:completion:)")]),
    "it is async now": ([("read() throws", "read() async throws")], [(BREAKING, CHANGED, "Manager.read()")]),
    "it throws now": ([("run() -> Swift.Bool", "run() throws -> Swift.Bool")], [(BREAKING, CHANGED, "Manager.run()")]),
    "it is on the main actor now": ([("  final public func read()", "  @_Concurrency.MainActor final public func read()")], [(BREAKING, CHANGED, "Manager.read()")]),
    "it needs a newer OS": ([("  final public func read()", "  @available(macOS 26, *)\n  final public func read()")], [(BREAKING, CHANGED, "Manager.read()")]),
    "it needs a newer OS and its name says it is deprecated": (
        [("  final public func read()", "  @available(macOS, introduced: 26, deprecated: 27)\n  final public func read()")], [(BREAKING, CHANGED, "Manager.read()")]),
    "it needs an OS that is older than all": ([("  final public func read()", "  @available(macOS 14, *)\n  final public func read()")], []),
    "it needs a newer one of another OS": ([("  final public func read()", "  @available(iOS 26, *)\n  final public func read()")], []),
    "it is on the main actor and has a new default": (
        [("  final public func count(at index: Swift.Int)", "  @_Concurrency.MainActor final public func count(at index: Swift.Int = 0)")], [(BREAKING, CHANGED, "Manager.count(at:)")]),
    "it cannot be called": ([("  final public func read()", "  @available(*, unavailable)\n  final public func read()")], [(BREAKING, REMOVED, "Manager.read()")]),
    "the label of a case": ([("circle(radius:", "circle(size:")], [(BREAKING, CHANGED, "Shape.circle")]),
    "the type of a case": ([("circle(radius: Swift.Int)", "circle(radius: Swift.Double)")], [(BREAKING, CHANGED, "Shape.circle")]),
    "a new case": ([(", square", ", square, line")], [(ADDED, NEW, "Shape.line")]),
    "a case is gone": ([(", square", "")], [(BREAKING, REMOVED, "Shape.square")]),
    "it can no longer be set": ([("  public var quiet: Swift.Bool", "  public let quiet: Swift.Bool")], [(BREAKING, CHANGED, "Options.quiet")]),
    "the type of an alias": ([("Done = @Sendable (Swift.Bool)", "Done = @Sendable (Swift.Int)")], [(BREAKING, CHANGED, "Done")]),
    "a protocol asks for more": ([("throws -> Swift.String\n}", "throws -> Swift.String\n  func save()\n}")], [(BREAKING, CHANGED, "Store.save()")]),
    "a class is no longer open": ([("open class Base", "public class Base"), ("open func go", "public func go")], [(BREAKING, CHANGED, "Base"), (BREAKING, CHANGED, "Base.go()")]),
    "it is no longer Sendable": ([("enum Shape : Swift.Sendable", "enum Shape")], [(BREAKING, CHANGED, "Shape")]),
    "a new function": ([("  final public func read()", "  final public func fresh()\n  final public func read()")], [(ADDED, NEW, "Manager.fresh()")]),
    "a new class": ([("open class Base", "public struct More {\n  public let a: Swift.Int\n}\nopen class Base")], [(ADDED, NEW, "More")]),
    "a new default": ([("completion: @escaping (Swift.Bool) -> Swift.Void)", "completion: @escaping (Swift.Bool) -> Swift.Void = { _ in })")], [(ADDED, NEW, "Manager.copy(_:options:completion:)")]),
    "a new deprecation": ([("  final public func read()", "  @available(*, deprecated)\n  final public func read()")], []),
    "a deprecation whose text has commas and a bracket": (
        [("  final public func read()", '  @available(*, deprecated, message: "Use run(:), which says why (\\"no\\", or its async form")\n  final public func read()')], []),
    "a default that is a text with a comma and a bracket": (
        [("  final public func count(at index: Swift.Int)", '  final public func count(at index: Swift.Int, mark: Swift.String = "a), b")')], [(BREAKING, REMOVED, "Manager.count(at:)"), (ADDED, NEW, "Manager.count(at:mark:)")]),
    "a newer OS for all of it": ([("-target arm64-apple-macos15.0", "-target arm64-apple-macos26.0")], [(ADDED, NEW, "arm64-apple-macos: the oldest OS")]),
    "a newer compiler": ([("version 6.2.4 effective", "version 6.4 effective")], [(None, CHANGED, "arm64-apple-macos")]),
}


def has_digester():
    try:
        return subprocess.run(["xcrun", "--find", "swift-api-digester"], capture_output=True, check=False).returncode == 0
    except OSError:
        return False


def write(folder, text, architecture="arm64"):
    modules = folder / "slice" / "Sample.framework" / "Modules" / "Sample.swiftmodule"
    modules.mkdir(parents=True, exist_ok=True)
    (modules / f"{architecture}-apple-macos.swiftinterface").write_text(text, encoding="utf-8")
    return folder


@unittest.skipUnless(has_digester(), "needs swift-api-digester from Xcode")
class SwiftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.root)
        cls.read = {}
        api_swift.scratch()
        api_swift.sdk_of("arm64-apple-macos15.0")

        def one(name):
            text = INTERFACE
            for before, after in CASES[name][0]:
                if text.count(before) != 1:
                    raise AssertionError(f"{name}: {before!r} is there {text.count(before)} times")
                text = text.replace(before, after)
            return name, api_swift.read(write(cls.root / name.replace(" ", "_"), text))
        cls.read = dict([one("nothing")])  # it fills the module cache
        with ThreadPoolExecutor(4) as pool:
            cls.read.update(pool.map(one, [name for name in CASES if name != "nothing"]))

    def test_every_case(self):
        old = self.read["nothing"]
        for name, (_, expected) in CASES.items():
            with self.subTest(name):
                new = self.read[name]
                self.assertEqual([], new.problems)
                changes = api_swift.compare(old, new)
                self.assertEqual(sorted(expected, key=str), sorted(((c.level, c.what, c.name) for c in changes), key=str), [str(c) for c in changes])

    def test_the_marks_are_read(self):
        self.assertEqual({"Manager.old()"}, self.read["nothing"].deprecated)
        self.assertEqual({"Manager.old()", "Manager.read()"}, self.read["a new deprecation"].deprecated)

    def pair(self, before, after):
        old, new = (api_swift.read(write(Path(tempfile.mkdtemp(dir=self.root)), text)) for text in (before, after))
        self.assertEqual([], old.problems + new.problems)
        return [(c.level, c.what, c.name) for c in api_swift.compare(old, new)]

    def test_an_older_os_is_enough_now(self):
        line = "  final public func read()"
        newest, newer = (INTERFACE.replace(line, f"  @available(macOS {version}, *)\n{line}") for version in (26, 16))
        self.assertEqual([(ADDED, NEW, "Manager.read()")], self.pair(newest, newer))
        self.assertEqual([(BREAKING, CHANGED, "Manager.read()")], self.pair(newer, newest))
        self.assertEqual([(ADDED, NEW, "Manager.read()")], self.pair(newest, INTERFACE))

    def test_one_overload_is_gone(self):
        line = "  final public func read()"
        for mark, name in (("", "Manager.more(_:)(Swift.String)"), ("  @available(*, deprecated)\n", "Manager.more(_:)(Swift.String)")):
            one, other = f"{mark}  final public func more(_ a: Swift.String)\n", "  final public func more(_ a: Swift.Int)\n"
            both = INTERFACE.replace(line, one + other + line)
            self.assertEqual([(BREAKING, REMOVED, name)], self.pair(both, INTERFACE.replace(line, other + line)))

    def test_each_overload_that_is_gone_is_said(self):
        line = "  final public func read()"
        text, whole, truth = (f"  final public func more(_ a: Swift.{kind})\n" for kind in ("String", "Int", "Bool"))
        mark = "  @available(*, deprecated)\n"
        gone = [(BREAKING, REMOVED, f"Manager.more(_:)(Swift.{kind})") for kind in ("Int", "String")]
        self.assertEqual(gone, self.pair(INTERFACE.replace(line, mark + text + whole + truth + line), INTERFACE.replace(line, truth + line)))
        # A mark on all of them is a mark of the name.
        self.assertEqual([(BREAKING, REMOVED, "Manager.more(_:)")],
                         self.pair(INTERFACE.replace(line, mark + text + mark + truth + line), INTERFACE.replace(line, mark + truth + line)))

    def test_an_architecture_is_gone(self):
        both = write(self.root / "both", INTERFACE)
        write(both, INTERFACE.replace("-target arm64", "-target x86_64"), "x86_64")
        changes = api_swift.compare(api_swift.read(both), self.read["nothing"])
        self.assertEqual([(BREAKING, REMOVED, "x86_64-apple-macos")], [(c.level, c.what, c.name) for c in changes])

    def test_a_module_that_cannot_be_loaded(self):
        surface = api_swift.read(write(self.root / "broken", INTERFACE.replace("import Swift\n", "import Swift\nimport NoSuchModule\n")))
        self.assertTrue(any("swift-api-digester" in problem for problem in surface.problems), surface.problems)


class InterfaceTests(unittest.TestCase):
    """What needs no Xcode: the text of a swiftinterface."""

    def problems(self, text):
        problems = []
        api_swift.Interface(text, "Sample", problems)
        return problems

    def test_it_is_read_whole(self):
        self.assertEqual([], self.problems(INTERFACE))

    def test_what_cannot_be_read_is_a_problem(self):
        for before, after in (("  open func go()\n", "  open thing go\n"), ("open class Base {", "open class Base"), ("  #endif\n", "")):
            self.assertIn(before, INTERFACE)
            self.assertNotEqual([], self.problems(INTERFACE.replace(before, after, 1)), after)

    def test_nothing_to_read(self):
        self.assertEqual(["no swiftinterface to read"], api_swift.read("/nowhere").problems)

    def test_the_mark_of_one_overload_is_not_of_the_others(self):
        text = INTERFACE.replace("  final public func old()\n", "  final public func old()\n  final public func old() -> Swift.Int\n")
        interface = api_swift.Interface(text.replace("old() -> Swift.Int", "old(_ a: Swift.Int)").replace("old()\n", "old(_ a: Swift.String)\n"), "Sample", [])
        self.assertEqual({"Manager.old(_:)(Swift.String)"}, interface.deprecated)


if __name__ == "__main__":
    unittest.main()
