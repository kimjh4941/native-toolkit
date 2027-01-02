"""Self-tests: the Windows library logs through its four functions, failures are never silent, and no line carries a secret."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCES = [ROOT / "windows" / module for module in (
    "WindowsLibrary/src", "WindowsLibrary/include", "WindowsLibraryCApi/src", "WindowsLibraryCApi/include")]
HELPERS = {"common.cpp", "CommonInternal.h"}
COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
STRING = r'L?"(?:[^"\\\n]|\\.)*"'
CALL = re.compile(r"\b(DLog|DFLog|ELog|EFLog)\s*\(")
RAW = re.compile(r"\bOutputDebugString[AW]?\s*\(|\bf?w?printf(?:_s)?\s*\(|\bstd::w?(?:cout|cerr|clog)\b|\bTRACE\d?\s*\(")
# What a failure says. An ordinary line may speak of none of these.
FAILURE = re.compile(r"fail|error|exception|threw|invalid|warning|refused|not initialized|hr=", re.I)
# Values that carry what the user wrote or what an application's own exception says. A length is allowed.
SECRET = re.compile(
    r"\bwhat\s*\(\)|\bmessage\s*\(\)|\b(?:request\.)?message(?:\.c_str\(\))?\s*(?=[,):])|"
    r"\bcontent\.\w+(?:->|\.)c_str|\bcontent\.\w+->data|\*content\.\w+|"
    r"\b(?:text|html|fragment|plainText|xml\w*|json|argsJson|body|valueStr\w*|valueString|status)(?:\.c_str\(\))?\s*(?=[,):])")
# A path of this PC: it often holds the name of the Windows user. Whether there is one is allowed.
PATH = re.compile(r"\b\w*(?:[pP]ath|[uU]ri|[dD]ir|[fF]older|LocalServer32\w*|localServer32\w*)(?:\.(?:c_str|data)\(\))?\s*(?=[,):])")


def calls(text):
    """(line, function, the whole call) for every log call, comments left out."""
    # A comment mark inside a string (a URL) is not a comment.
    text = re.sub(STRING + "|" + COMMENT.pattern,
                  lambda m: m[0] if m[0].startswith(("L", '"')) else re.sub(r"[^\n]", " ", m[0]), text, flags=re.S)
    for match in CALL.finditer(text):
        depth, at, masked = 0, match.end() - 1, re.sub(STRING, lambda m: "s" * len(m[0]), text)
        while True:
            depth += {"(": 1, ")": -1}.get(masked[at], 0)
            at += 1
            if not depth:
                break
        yield text.count("\n", 0, match.start()) + 1, match[1], text[match.start():at]


def arguments(call):
    """The call without its strings and lengths."""
    return re.sub(r"\bwcslen\s*\(\w+\)", "n", re.sub(STRING, "s", call))


def texts(call):
    """What the call says, without the function's name in brackets and the name of an argument."""
    return re.sub(r"\[[\w:~]+\]|pError", "", " ".join(re.findall(STRING, call)))


class DebugLog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = [p for folder in SOURCES for p in sorted(folder.rglob("*"))
                     if p.suffix in {".cpp", ".h"} and p.name not in HELPERS]
        cls.calls = [(f"{p.relative_to(ROOT).as_posix()}:{line}", name, call)
                     for p in cls.files for line, name, call in calls(p.read_text(encoding="utf-8-sig"))]

    def test_every_line_goes_through_the_functions(self):
        self.assertGreater(len(self.calls), 250)
        raw = [p.name for p in self.files if RAW.search(COMMENT.sub("", p.read_text(encoding="utf-8-sig")))]
        self.assertEqual(raw, [])

    def test_the_functions_do_not_clash_with_an_application(self):
        # An application's own DLog would stop the link of the static library, or take its lines.
        for name in HELPERS:
            text = (ROOT / "windows/WindowsLibrary/src/Common" / name).read_text(encoding="utf-8")
            self.assertRegex(text, r"namespace NativeToolkit::Logging\s*\{[^}]")
            self.assertEqual(re.findall(r"^void .*", text[:text.index("namespace NativeToolkit::Logging")], re.M), [], name)

    def test_a_failure_is_not_an_ordinary_line(self):
        self.assertEqual([place for place, name, call in self.calls
                          if name in ("DLog", "DFLog") and FAILURE.search(texts(call))], [])

    def test_no_line_logs_a_secret(self):
        self.assertEqual([place for place, _, call in self.calls if SECRET.search(arguments(call))], [])

    def test_no_line_logs_a_path(self):
        self.assertEqual([place for place, _, call in self.calls if PATH.search(arguments(call))], [])

    def test_the_path_pattern_sees_what_it_is_for(self):
        for line in ('DFLog(TAG, L"%ls", lnkPath.c_str());', 'DFLog(TAG, L"%ls", iconUri ? iconUri : L"null");',
                     'DFLog(TAG, L"%ls %ls", localServer32Val.c_str(), clsid);', 'EFLog(TAG, L"%ls", exePath);',
                     'DFLog(TAG, L"%ls", request.initialFolder.c_str());', 'DFLog(TAG, L"%ls", m_iconPath.data());'):
            (_, _, call), = calls(line)
            self.assertTrue(PATH.search(arguments(call)), line)
        for line in ('DFLog(TAG, L"%ls", iconUri ? L"set" : L"null");', 'DFLog(TAG, L"%zu", paths.size());',
                     'EFLog(TAG, L"%zu", pathLen + 1);', 'DLog(TAG, L"the path (C:) is set");'):
            (_, _, call), = calls(line)
            self.assertFalse(PATH.search(arguments(call)), line)

    def test_the_patterns_see_what_they_are_for(self):
        for line in ('DFLog(TAG, L"%hs", e.what());', 'EFLog(TAG, L"%ls", ex.message().c_str());',
                     'DFLog(TAG, L"%ls", message ? message : L"null");', 'DFLog(TAG, L"%ls", content.title->c_str());',
                     'DFLog(TAG, L"%ls", request.message.c_str());', 'DFLog(TAG, L"%ls", text.c_str());',
                     'DLog(TAG, xmlPayload.c_str());', 'DFLog(TAG, L"%ls", argsJson);'):
            (_, _, call), = calls(line)
            self.assertTrue(SECRET.search(arguments(call)), line)
        for line in ('DFLog(TAG, L"%zu", message ? wcslen(message) : 0);', 'DFLog(TAG, L"%zu", text.size());',
                     'DFLog(TAG, L"%zu", content.title ? content.title->size() : 0);',
                     'DFLog(TAG, L"text: message %ls", tag);', 'DFLog(TAG, L"%ls", request.title.c_str());'):
            (_, _, call), = calls(line)
            self.assertFalse(SECRET.search(arguments(call)), line)
        self.assertEqual([name for _, name, _ in calls('// DLog(a);\nELog(T, L"http://x (1");\n/* DFLog(b) */')], ["ELog"])
        self.assertTrue(FAILURE.search("[Show] failed. hr=0x%08lx"))
        self.assertFalse(FAILURE.search("[Show] titleLength=%zu"))


if __name__ == "__main__":
    unittest.main()
