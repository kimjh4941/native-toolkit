"""A warning stops the build of every library of Android, iOS and macOS (agent-rules/coding-rules/common.md). The builds
say nothing when such a setting is gone, so this reads the settings. Windows follows with its own (/W4 and /WX)."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
XCODE = ("ios/IosLibrary/IosLibrary", "ios/IosLibraryCApi/IosLibraryCApi", "mac/MacLibrary/MacLibrary", "mac/MacLibraryCApi/MacLibraryCApi")
GRADLE = ("android/android_library/build.gradle.kts", "android/android_library_capi/build.gradle.kts")
CMAKE = "android/android_library_capi/src/main/cpp/CMakeLists.txt"
RUNNER = "scripts/android/test_android.sh"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def target_settings(project, target):
    """name of the configuration -> its settings, of a target of an Xcode project."""
    listed = re.search(rf'Build configuration list for PBXNativeTarget "{target}" \*/ = \{{.*?buildConfigurations = \((.*?)\);', project, re.S)
    found = {}
    for identifier in re.findall(r"(\w{24}) /\*", listed.group(1)):
        block = re.search(rf"{identifier} /\* (\w+) \*/ = \{{\n\t\t\tisa = XCBuildConfiguration;.*?\n\t\t\}};", project, re.S)
        found[block.group(1)] = block.group(0)
    return found


class WarningSettings(unittest.TestCase):

    def test_the_xcode_targets(self):
        for path in XCODE:
            settings = target_settings(read(f"{path}.xcodeproj/project.pbxproj"), path.split("/")[-1])
            self.assertEqual(set(settings), {"Debug", "Release"}, path)
            for configuration, block in settings.items():
                for name in ("SWIFT_TREAT_WARNINGS_AS_ERRORS", "GCC_TREAT_WARNINGS_AS_ERRORS"):
                    self.assertIn(f"\t{name} = YES;", block, f"{path} {configuration}")

    def test_the_gradle_modules(self):
        for path in GRADLE:
            self.assertRegex(read(path), r"\n {8}allWarningsAsErrors = true\n", path)
            self.assertRegex(read(path), r"\n {4}lint \{\n {8}warningsAsErrors = true\n", path)

    def test_the_cpp_of_android(self):
        self.assertRegex(read(CMAKE), r"target_compile_options\(ntk PRIVATE -Wall -Wextra -Werror ")

    def test_the_runner_runs_the_lint(self):
        self.assertRegex(read(RUNNER), r"\./gradlew [^\n]*:android_library:lintRelease :ntk:lintRelease")


if __name__ == "__main__":
    unittest.main()
