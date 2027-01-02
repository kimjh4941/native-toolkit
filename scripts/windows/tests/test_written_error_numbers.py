"""Self-tests: an error number written out in the sample app or its UI tests is the one of the shared table."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TABLE = json.loads((ROOT / "scripts/common/c_abi_error_numbers.json").read_text(encoding="utf-8"))
FOLDERS = ("WindowsLibraryExample", "WindowsLibraryExampleUITest")
SKIPPED = {"bin", "obj", "x64", "packages", "Generated Files", "TestResults"}
# "expected WRONG_THREAD(42)", and "const int WrongThread = 42;"
TEXT = re.compile(r"\b([A-Z][A-Z_]+)\((\d+)\)")
CONSTANT = re.compile(r"\bconst int ([A-Z][A-Za-z]+) = (\d+);")


def written(text, numbers):
    """(name, number) for every error of the feature that the text gives a number."""
    found = TEXT.findall(text)
    found += [(re.sub(r"(?<!^)(?=[A-Z])", "_", name).upper(), number) for name, number in CONSTANT.findall(text)]
    return [(name, int(number)) for name, number in found if name in numbers]


def wrong(text, numbers):
    return [f"{name} is {numbers[name]}, not {number}" for name, number in written(text, numbers)
            if numbers[name] != number]


def sources():
    """(path, feature) for every source that is one feature's."""
    for folder in FOLDERS:
        for path in sorted((ROOT / "windows" / folder).rglob("*")):
            if path.suffix in {".cpp", ".h", ".cs", ".xaml", ".md"} and not SKIPPED.intersection(path.parts):
                for feature in TABLE:
                    if path.name.lower().startswith(feature):
                        yield path, feature


class WrittenErrorNumbersTest(unittest.TestCase):
    def test_every_number_is_the_one_of_the_table(self):
        counts = dict.fromkeys(FOLDERS, 0)
        for path, feature in sources():
            text = path.read_text(encoding="utf-8-sig")
            counts[path.relative_to(ROOT / "windows").parts[0]] += len(written(text, TABLE[feature]))
            with self.subTest(path=path.name):
                self.assertEqual([], wrong(text, TABLE[feature]))
        for folder, count in counts.items():
            self.assertGreater(count, 0, f"found no number in {folder}: does the pattern still fit?")

    def test_an_old_number_is_seen(self):
        numbers = TABLE["clipboard"]
        self.assertEqual(["WRONG_THREAD is 42, not 14"], wrong('L"expected WRONG_THREAD(14)"', numbers))
        self.assertEqual(["HISTORY_DISABLED is 38, not 10"], wrong("private const int HistoryDisabled = 10;", numbers))
        self.assertEqual([], wrong("const int WrongThread = 42; // SetBadge(5), CF_DIB(8)", numbers))


if __name__ == "__main__":
    unittest.main()
