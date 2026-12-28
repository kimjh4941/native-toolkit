"""Self-tests: the debug log of the Android library goes through its switch, and no log line carries a whole command."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
KOTLIN = [ROOT / "android" / module / "src/main/java" for module in ("android_library", "android_library_capi")]
CPP = ROOT / "android/android_library_capi/src/main/cpp"
HELPER, MACROS = "NtkLog.kt", "Log.h"
RAW_KOTLIN = re.compile(r"(?<![A-Za-z])Log\.(?:d|v|i)\(|(?<![A-Za-z])Log\.println\(|\bprintln\(|\bprintStackTrace\(")
RAW_CPP = re.compile(r"\b__android_log_\w+\s*\(|\bprintf\s*\(")
LOG = re.compile(r"\b(?:NtkLog\.d|Log\.[we])\(")
# An exception goes through NtkLog.describe: its own message may repeat a secret. These files log only what the
# library itself or the system threw: files, the Alarm, settings screens, loading classes and libntk.so.
THROWABLE = re.compile(r"\bLog\.[ew]\(.*, *(?:e|it|error|throwable|exception)\)")
OWN_ERRORS = {
    "AndroidNotificationSettingsGateway.kt", "ClipboardRepositoryImpl.kt", "LegacyScheduleCleaner.kt", "LibraryRuntime.kt",
    "NativeToolkitCApi.kt", "NotificationRepositoryImpl.kt", "NtkRuntime.kt", "ScheduleLock.kt", "ScheduledAlarmExtras.kt",
    "ScheduledNotificationBootReceiver.kt", "ScheduledNotificationReceiver.kt",
}
TAG = re.compile(r'const val TAG(?:: String)? = "([^"]+)"')
WHOLE = re.compile(r"\$(?:command|content|preview|filePaths?|title|message|text)\b")


def lines(folders, suffixes, skip):
    for folder in folders:
        for path in sorted(folder.rglob("*")):
            if path.suffix in suffixes and path.name != skip:
                for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    if not line.lstrip().startswith(("//", "*", "/*")):
                        yield f"{path.relative_to(ROOT)}:{number}", line


class DebugLog(unittest.TestCase):
    def test_kotlin_debug_lines_go_through_the_switch(self):
        found = list(lines(KOTLIN, {".kt"}, HELPER))
        self.assertGreater(sum("NtkLog.d(" in line for _, line in found), 400)
        self.assertEqual([place for place, line in found if RAW_KOTLIN.search(line)], [])

    def test_cpp_lines_go_through_the_macros(self):
        found = list(lines([CPP], {".cpp", ".h"}, MACROS))
        self.assertGreater(sum("NTK_LOGD(" in line for _, line in found), 200)
        self.assertEqual([place for place, line in found if RAW_CPP.search(line)], [])

    def test_no_line_logs_a_value_that_carries_texts(self):
        # The dialogs' own titles are allowed (common.md): their folder is not looked at.
        found = [(place, line) for place, line in lines(KOTLIN, {".kt"}, HELPER) if "/dialog/" not in place]
        self.assertEqual([place for place, line in found if LOG.search(line) and WHOLE.search(line)], [])

    def test_no_line_logs_an_exception_with_its_message(self):
        found = {place for place, line in lines(KOTLIN, {".kt"}, HELPER) if THROWABLE.search(line)}
        files = {place.rsplit("/", 1)[1].split(":")[0] for place in found}
        self.assertEqual(files - OWN_ERRORS, set())
        self.assertEqual(OWN_ERRORS - files, set(), "no longer needed in OWN_ERRORS")

    def test_every_tag_is_a_full_name(self):
        # The guide tells users to look for these prefixes.
        tags = [(place, match[1]) for place, line in lines(KOTLIN, {".kt"}, HELPER) if (match := TAG.search(line))]
        self.assertGreater(len(tags), 80)
        self.assertEqual([tag for tag in tags if not tag[1].startswith("com.jonghyunkim.nativetoolkit.")], [])

    def test_the_patterns_see_what_they_are_for(self):
        for line in ('Log.d(TAG, "x")', 'android.util.Log.d(TAG, "x")', "e.printStackTrace()"):
            self.assertTrue(RAW_KOTLIN.search(line), line)
        for line in ('NtkLog.d(TAG) { "x" }', 'Log.w(TAG, "x")', 'Log.e(TAG, "x")'):
            self.assertFalse(RAW_KOTLIN.search(line), line)
        self.assertTrue(THROWABLE.search('Log.e(TAG, "[x] id: ${a(1)}", e)'))
        self.assertFalse(THROWABLE.search('Log.e(TAG, "[x] ${NtkLog.describe(e)}")'))
        self.assertTrue(WHOLE.search('"[show] command: $command"'))
        self.assertFalse(WHOLE.search('"[show] command: ${command.logSafeDescription()}"'))


if __name__ == "__main__":
    unittest.main()
