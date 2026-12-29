#!/usr/bin/env python3
"""MAINTAINING.md is run by hand and rarely, so nothing else notices when a command in it goes stale.

Every script and document it names must exist, and every option it gives a script must be one the script knows.
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
PAGE = ROOT / "MAINTAINING.md"
SCRIPT = re.compile(r"(?:scripts|website/scripts)[/\\][\w./\\-]+\.(?:py|sh|ps1)")
DOCUMENT = re.compile(r"`((?:agent-rules|website/src)/[\w./-]+)`")
OPTION = re.compile(r"(?<![\w-])(--?[A-Za-z][\w-]*)")


def commands(text):
    """(script, its options) of every line of a code block, or of an inline code, that runs a script."""
    found = []
    pieces = [line for block in re.findall(r"```\w*\n(.*?)```", text, re.S) for line in block.splitlines()]
    pieces += re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", text, flags=re.S))
    for piece in pieces:
        piece = piece.split("  #")[0]
        match = SCRIPT.search(piece)
        if match:
            found.append((match.group().replace("\\", "/"), OPTION.findall(piece[match.end():])))
    return found


def unknown_options(script_text, options, powershell):
    if powershell:
        # A parameter or its alias; PowerShell ignores case.
        names = {n.lower() for n in re.findall(r"\$(\w+)", script_text)}
        names |= {n.lower() for n in re.findall(r"Alias\(\s*[\"'](\w+)[\"']", script_text)}
        return [o for o in options if o.lstrip("-").lower() not in names]
    return [o for o in options if not re.search(rf"(?<![\w-]){re.escape(o)}(?![\w-])", script_text)]


class Maintaining(unittest.TestCase):

    def setUp(self):
        self.text = PAGE.read_text(encoding="utf-8")

    def test_every_command_exists_with_its_options(self):
        found = commands(self.text)
        self.assertGreater(len(found), 15)
        for script, options in found:
            with self.subTest(script=script):
                path = ROOT / script
                self.assertTrue(path.is_file(), f"{script} is not there")
                source = path.read_text(encoding="utf-8-sig")
                self.assertEqual(unknown_options(source, options, script.endswith(".ps1")), [], script)

    def test_every_document_exists(self):
        for name in DOCUMENT.findall(self.text):
            self.assertTrue((ROOT / name).exists(), f"{name} is not there")

    def test_every_full_run_of_a_release_is_named(self):
        # The runs that test_record.py asks for. A new one must be added to the page.
        source = (ROOT / "scripts/common/test_record.py").read_text(encoding="utf-8")
        for script in set(re.findall(r"scripts[/\\]+\w+[/\\]+test_\w+\.(?:sh|ps1)", source)):
            self.assertIn(re.sub(r"[/\\]+", "/", script), self.text.replace("\\", "/"))

    def test_a_stale_command_is_found(self):
        self.assertEqual(commands("```bash\nscripts/a/b.sh --old x   # --new\n```"), [("scripts/a/b.sh", ["--old"])])
        self.assertEqual(unknown_options("case --older)", ["--old"], False), ["--old"])
        self.assertEqual(unknown_options("param([Alias('v')]$LibraryVersion)", ["-v", "-r"], True), ["-r"])


if __name__ == "__main__":
    unittest.main()
