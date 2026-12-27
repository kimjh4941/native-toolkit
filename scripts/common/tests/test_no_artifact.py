"""No script reads a document under artifact/ (agent-rules/index.md): a design there is what was decided on its day,
and a check that reads one would hold the code, or the document, to what has changed since.

A name in a comment or a docstring says where a rule comes from, and is allowed. A string of the code that names a
file or a folder that is there is not.
"""

import ast
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
# Only the code: *.py by its syntax tree, the rest without the comments.
SHELL = {".sh", ".ps1", ".yml"}
SCRIPT = {".js", ".mjs", ".ts"}
JSON = {".json"}
# (script, what it names) -> why it may.
ALLOWED = {
    ("scripts/common/check_release.py", "artifact"): "how many lines the README files are, which a person keeps short; not what they say",
    ("scripts/common/check_release.py", "artifact/"): "the same",
    ("scripts/common/test_features.json", "artifact/"): "which paths need no test: the names, not what the files say",
    ("website/scripts/site_release.py", "artifact/"): "which changes a release of the site may hold: the names, not what the files say",
}


def python_strings(text):
    """(line, string) of every string of the code; a docstring is no code. The parts of an f-string count too."""
    tree = ast.parse(text)
    prose = {id(node.body[0].value) for node in ast.walk(tree)
             if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body
             and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}
    return [(node.lineno, node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in prose]


def lines_of_code(text, suffix):
    if suffix in SHELL:
        text = re.sub(r"<#.*?#>", lambda found: "\n" * found.group(0).count("\n"), text, flags=re.S)  # a block of PowerShell
        return [(number, line) for number, line in enumerate(text.splitlines(), 1) if not line.lstrip().startswith("#")]
    if suffix in SCRIPT:
        text = re.sub(r"/\*.*?\*/", lambda found: "\n" * found.group(0).count("\n"), text, flags=re.S)
        return [(number, line) for number, line in enumerate(text.splitlines(), 1) if not line.lstrip().startswith("//")]
    return list(enumerate(text.splitlines(), 1))


def named(text, suffix, exists):
    """(line, path) of every path under artifact the code names and exists() knows. A pattern counts as the folder
    before its first wildcard."""
    found = []
    for line, string in python_strings(text) if suffix == ".py" else lines_of_code(text, suffix):
        for path in re.findall(r"(?<![\w-])artifact(?:/[^\s\"'`,;:()\[\]{}|<>]*)?", re.sub(r"\\+", "/", string)):
            path = re.split(r"[*?$]", path)[0]
            if exists(path.rstrip("/.")) and ("/" in path or string.strip("/ ") == "artifact"):
                found.append((line, path))
    return found


def code_files():
    listed = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "scripts", "website", ".github"],
                            capture_output=True, check=True).stdout.decode().split("\0")
    kept = {".py", *SHELL, *SCRIPT, *JSON}
    return [path for path in listed if Path(path).suffix in kept and "/tests/" not in path and "node_modules" not in path
            and not path.startswith("website/src/content/") and (ROOT / path).is_file()]


class NoArtifact(unittest.TestCase):

    def test_no_script_names_a_document(self):
        files = code_files()
        self.assertGreater(len(files), 60)
        problems, used = [], set()
        for file in files:
            for line, path in named((ROOT / file).read_text(encoding="utf-8"), Path(file).suffix, lambda path: (ROOT / path).exists()):
                if (file, path) in ALLOWED:
                    used.add((file, path))
                else:
                    problems.append(f"{file}:{line} names {path}")
        self.assertEqual("", "\n".join(problems))
        self.assertEqual(set(ALLOWED) - used, set(), "allowed, and no longer named")

    def test_the_self_tests_of_the_checkers_do_not_either(self):
        problems = [f"{path.relative_to(ROOT)}:{line} names {name}" for path in sorted(ROOT.glob("scripts/*/tests/*.py"))
                    if path.name not in (Path(__file__).name, "test_test_feature.py", "test_check_release.py")  # names of paths, given to the tool
                    for line, name in named(path.read_text(encoding="utf-8"), ".py", lambda path: (ROOT / path).is_file())]
        self.assertEqual("", "\n".join(problems))

    def found(self, text, suffix=".py"):
        return [path for _, path in named(text, suffix, {"artifact", "artifact/a", "artifact/a/x.md"}.__contains__)]

    def test_what_is_a_reading_and_what_is_prose(self):
        self.assertEqual(self.found('"""See artifact/a/x.md."""\n# artifact/a/x.md\nX = 1\n'), [])
        self.assertEqual(self.found('def f():\n    """artifact/a/x.md"""\n    return "artifact/a/x.md"\n'), ["artifact/a/x.md"])
        self.assertEqual(self.found('X = ROOT / "artifact" / "a"\n'), ["artifact"])
        self.assertEqual(self.found('X = f"artifact/a/{name}"\n'), ["artifact/a/"])
        self.assertEqual(self.found('X = "artifact/a/**"\nY = "artifact/gone.md"\nZ = "an artifact of the build"\n'), ["artifact/a/"])
        self.assertEqual(self.found("# artifact/a/x.md\ncat artifact/a/x.md\n", ".sh"), ["artifact/a/x.md"])
        self.assertEqual(self.found("<# artifact/a/x.md\n#>\nGet-Content 'artifact/a/x.md'\n", ".ps1"), ["artifact/a/x.md"])
        self.assertEqual(self.found('Get-Content "$ROOT\\artifact\\a\\x.md"\n', ".ps1"), ["artifact/a/x.md"])
        self.assertEqual(self.found('X = "artifact\\\\a\\\\x.md"\n'), ["artifact/a/x.md"])
        self.assertEqual(self.found("/* artifact/a/x.md\n*/\n// artifact/a/x.md\nread('artifact/a/x.md')\n", ".mjs"), ["artifact/a/x.md"])


if __name__ == "__main__":
    unittest.main()
