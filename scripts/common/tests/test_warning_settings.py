"""A warning stops the build of every library of Android, iOS and macOS, and of every project of Windows
(agent-rules/coding-rules/common.md). The builds say nothing when such a setting is gone, so this reads the settings."""

import re
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
XCODE = ("ios/IosLibrary/IosLibrary", "ios/IosLibraryCApi/IosLibraryCApi", "mac/MacLibrary/MacLibrary", "mac/MacLibraryCApi/MacLibraryCApi")
GRADLE = ("android/android_library/build.gradle.kts", "android/android_library_capi/build.gradle.kts")
CMAKE = "android/android_library_capi/src/main/cpp/CMakeLists.txt"
RUNNER = "scripts/android/test_android.sh"
WINDOWS = {
    "WindowsLibrary/WindowsLibrary.vcxproj", "WindowsLibraryTest/WindowsLibraryTest.vcxproj",
    "WindowsLibraryCApi/WindowsLibraryCApi.vcxproj", "WindowsLibraryCApiTest/WindowsLibraryCApiTest.vcxproj",
    "WindowsLibraryCApiSmoke/WindowsLibraryCApiSmoke.vcxproj", "WindowsLibraryCApiSmoke/WindowsLibraryCApiSmokeCpp.vcxproj",
    "WindowsLibraryExample/WindowsLibraryExample.vcxproj", "WindowsLibraryNotificationProbe/WindowsLibraryNotificationProbe.vcxproj",
    "WindowsLibraryPackageConsumer/PackageConsumerCpp.vcxproj", "WindowsLibraryPackageConsumer/PackageConsumerC.vcxproj",
}
WINDOWS_CSHARP = {"WindowsLibraryExampleUITest/WindowsLibraryExampleUITest.csproj"}
WARNINGS_PROPS = "windows/Warnings.props"
WARNINGS = {"WarningLevel": "Level4", "TreatWarningAsError": "true", "TreatAngleIncludeAsExternal": "true",
            "ExternalWarningLevel": "TurnOffAllWarnings", "AdditionalOptions": "/utf-8 %(AdditionalOptions)"}
# What changes the warnings of a C++ project: MSBuild's names (not its task Warning, which prints one), and compiler options.
OVERRIDE = re.compile(r"(?i)warning(?!$)|TreatAngleInclude|ExternalIncludePath|ExternalTemplates")
OVERRIDE_OPTION = re.compile(r"(?i)(?:^|\s)[/-](?:w(?:\s|$|[0-4de]|o\d|x|all|v:)|external:)")
IGNORED_FOLDERS = {"packages", "x64", "obj", "bin", "AppPackages"}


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


def windows_files(*suffixes):
    """The project files of Windows that are ours, relative to windows/."""
    folder = ROOT / "windows"
    found = (path.relative_to(folder) for path in folder.rglob("*") if path.suffix in suffixes)
    return {path.as_posix() for path in found if not IGNORED_FOLDERS & set(path.parts) and "Generated Files" not in path.parts}


def elements(text):
    """(the names of the elements around it, the element) for every element of an MSBuild file."""
    def walk(element, parents):
        for child in element:
            yield parents, child
            yield from walk(child, parents + [child])
    yield from walk(ElementTree.fromstring(text.lstrip("\ufeff")), [])


def name_of(element):
    return element.tag.split("}")[-1]


def windows_problems(text):
    """Why a C++ project can be built with warnings. The shared file holds for every configuration only when the
    project takes it in without a condition, and when nothing in the project sets the same things again."""
    problems, imports = [], []
    for parents, element in elements(text):
        name = name_of(element)
        if name == "Import" and element.get("Project", "").replace("\\", "/") == "../Warnings.props":
            imports.append(element)
            if any(each.get("Condition") for each in [*parents, element]):
                problems.append("Warnings.props has a condition")
        elif OVERRIDE.search(name):
            problems.append(f"sets {name}")
        elif name == "AdditionalOptions" and OVERRIDE_OPTION.search(element.text or ""):
            problems.append(f"passes {element.text.strip()}")
    return problems + ([] if len(imports) == 1 else [f"takes in Warnings.props {len(imports)} times"])


def shared_problems(text):
    """Why the shared file does not hold: it sets what WARNINGS names, once each, for every configuration, and nothing else."""
    found = [("/".join(name_of(each) for each in [*parents, element]), (element.text or "").strip(), element.get("Condition"))
             for parents, element in elements(text) if isinstance(element.tag, str)]
    expected = [("ItemDefinitionGroup", "", None), ("ItemDefinitionGroup/ClCompile", "", None)]
    expected += [(f"ItemDefinitionGroup/ClCompile/{name}", value, None) for name, value in WARNINGS.items()]
    return sorted(set(map(str, found)) ^ set(map(str, expected))) + (["a setting is there twice"] if len(found) != len(expected) else [])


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

    def test_the_windows_projects_are_all_here(self):
        self.assertEqual(windows_files(".vcxproj"), WINDOWS)
        self.assertEqual(windows_files(".csproj"), WINDOWS_CSHARP)

    def test_the_shared_settings_of_windows(self):
        self.assertEqual(shared_problems(read(WARNINGS_PROPS)), [])

    def test_the_cpp_projects_of_windows(self):
        for path in sorted(WINDOWS):
            self.assertEqual(windows_problems(read(f"windows/{path}")), [], path)

    def test_the_other_props_of_windows(self):
        # What a project takes in may set the same things, too.
        for path in sorted(windows_files(".props", ".targets") - {"Warnings.props"}):
            problems = windows_problems(read(f"windows/{path}"))
            self.assertEqual(problems, ["takes in Warnings.props 0 times"], path)

    def test_the_csharp_project_of_windows(self):
        for path in WINDOWS_CSHARP:
            set_here = [(element.text, [each.get("Condition") for each in [*parents, element]])
                        for parents, element in elements(read(f"windows/{path}")) if name_of(element) == "TreatWarningsAsErrors"]
            self.assertEqual(set_here, [("true", [None, None])], path)

    def test_no_windows_source_turns_a_warning_off_for_the_rest_of_its_file(self):
        for path in sorted(windows_files(".cpp", ".h", ".c")):
            text = (ROOT / "windows" / path).read_text(encoding="utf-8-sig")
            self.assertEqual(re.findall(r"#\s*pragma\s+warning\s*\(\s*(?:disable|default|once|push\s*,)[^\n]*", text), [], path)

    def test_a_windows_setting_that_goes_back_is_seen(self):
        text = read("windows/WindowsLibrary/WindowsLibrary.vcxproj")
        item = '<ClCompile Include="src\\Common\\common.cpp" />'
        group = '<ItemDefinitionGroup Condition="\'$(Configuration)|$(Platform)\'==\'Release|x64\'">\n    <ClCompile>'
        taken_in = '<Import Project="..\\Warnings.props" />'
        for old, new in (
            (taken_in, ""),
            (taken_in, taken_in.replace(" />", " Condition=\"'$(Configuration)'=='Debug'\" />")),
            (group, group + "<WarningLevel>Level3</WarningLevel>"),
            (group, group + "<TreatWarningAsError>false</TreatWarningAsError>"),
            (group, group + "<DisableSpecificWarnings>4100</DisableSpecificWarnings>"),
            (group, group + "<AdditionalOptions>/wd4100 %(AdditionalOptions)</AdditionalOptions>"),
            (group, group + "<AdditionalOptions>/EHsc /WX- %(AdditionalOptions)</AdditionalOptions>"),
            (item, item.replace(" />", "><WarningLevel>TurnOffAllWarnings</WarningLevel></ClCompile>")),
        ):
            self.assertEqual(text.count(old), 1, old)
            self.assertNotEqual(windows_problems(text.replace(old, new)), [], new)

    def test_a_shared_windows_setting_that_goes_back_is_seen(self):
        text = read(WARNINGS_PROPS)
        level, options, end = "<WarningLevel>Level4</WarningLevel>", "/utf-8 %(AdditionalOptions)", "</ClCompile>"
        for old, new in (
            (level, ""),
            (level, "<WarningLevel>Level3</WarningLevel>"),
            (level, level.replace(">Level4", " Condition=\"'$(Configuration)'=='Debug'\">Level4")),
            (options, "/utf-8 /W0 /WX- %(AdditionalOptions)"),
            (options, options + " /wd4100"),
            (end, "<DisableSpecificWarnings>4100</DisableSpecificWarnings>" + end),
            (end, level + end),
            (end, "<WarningLevel>Level1</WarningLevel>" + end),
            ("</ItemDefinitionGroup>", "</ItemDefinitionGroup><PropertyGroup><EnableAllWarnings>false</EnableAllWarnings></PropertyGroup>"),
        ):
            self.assertEqual(text.count(old), 1, old)
            self.assertNotEqual(shared_problems(text.replace(old, new)), [], new)


if __name__ == "__main__":
    unittest.main()
