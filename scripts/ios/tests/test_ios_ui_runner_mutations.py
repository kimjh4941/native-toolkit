"""Quick checks of the mutation harness of the iOS runner (ios_ui_runner_mutations.py): it takes hours, so nobody runs
it for every change, and a mutation whose text moved would only be found then. It runs no mutation."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ios_ui_runner_mutations as harness  # noqa: E402


class Mutations(unittest.TestCase):
    def test_every_mutation_finds_its_text_once(self):
        broken = {}
        for title, relative, old, new in harness.MUTATIONS:
            if relative is None or old == "":
                continue
            path = harness.REPO / relative
            found = path.read_text(encoding="utf-8").count(old) if path.exists() else 0
            if found != 1 or old == new:
                broken[title] = found
        self.assertEqual(broken, {}, "each mutation must replace one place of the files as they are now")

    def test_the_first_changes_nothing_and_the_titles_differ(self):
        self.assertEqual(harness.MUTATIONS[0][1:], (None, None, None))
        titles = [m[0] for m in harness.MUTATIONS]
        self.assertEqual(len(titles), len(set(titles)))


if __name__ == "__main__":
    unittest.main()
