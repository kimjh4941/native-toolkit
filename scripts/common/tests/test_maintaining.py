#!/usr/bin/env python3
"""MAINTAINING.md and agent-rules/test-environment.md are run by hand and rarely, so nothing else notices when they go stale.

Every script and document they name must exist, and every option they give a script must be one the script knows. The
versions in test-environment.md must be those of the files that decide them.
"""
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
PAGE = ROOT / "MAINTAINING.md"
ENVIRONMENT = ROOT / "agent-rules/test-environment.md"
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

    def test_the_environment_page_names_what_there_is(self):
        text = ENVIRONMENT.read_text(encoding="utf-8")
        found = commands(text)
        self.assertGreater(len(found), 3)
        for script, options in found:
            with self.subTest(script=script):
                self.assertTrue((ROOT / script).is_file(), f"{script} is not there")
                source = (ROOT / script).read_text(encoding="utf-8-sig")
                self.assertEqual(unknown_options(source, options, script.endswith(".ps1")), [], script)
        for name in re.findall(r"\]\((?!https?:)([^)#]+)\)", text) + re.findall(
                r"`((?:scripts|android|website|agent-rules)/[\w./-]+)`", text):
            with self.subTest(name=name):
                self.assertTrue((ENVIRONMENT.parent / name).exists() or (ROOT / name).exists(), f"{name} is not there")

    def test_the_environment_page_has_the_versions_in_use(self):
        text = ENVIRONMENT.read_text(encoding="utf-8")

        def read(path):
            return (ROOT / path).read_text(encoding="utf-8")

        def one(pattern, path):
            return re.search(pattern, read(path)).group(1)

        sys.path.insert(0, str(ROOT / "scripts/mac"))
        import mac_ui_runner
        vms = mac_ui_runner.VM_PROFILES
        capi = "android/android_library_capi/build.gradle.kts"
        rows = [
            ("Xcode（組む・iOS のテスト）", one(r'CAPI_UI_XCODE = "([\d.]+)"', "scripts/ios/ios_ui_runner.py")),
            ("Xcode（利用者に求める下限", mac_ui_runner.VM_XCODE[0]),
            ("Node", read("website/.nvmrc").strip().lstrip("v")),
            ("Doxygen", json.loads(read("website/api-tools.json"))["doxygen"]["version"]),
            ("SDK Platform", one(r"compileSdk = (\d+)", capi)),
            ("NDK", one(r'ndkVersion = "([\d.]+)"', capi)),
            ("CMake", one(r'version = "(\d[\d.]+)"', capi)),
            ("名前（`--where`）", f"`{vms['vm']['name']}`（`vm`） | `{vms['vm26']['name']}`（`vm26`）"),
            ("上げた先", "{}（{}） | {}（{}）".format(*vms["vm"]["os"], *vms["vm26"]["os"])),
        ]
        for start, held in [(start, f" {version} |") for start, version in rows] + self.windows_rows(one):
            with self.subTest(row=start):
                line = next((line for line in text.splitlines() if line.startswith(f"| {start}")), None)
                self.assertIsNotNone(line, "no such row")
                self.assertIn(held, line)

    def windows_rows(self, one):
        """(start of a row, what it must hold) of the tables of chapter 5."""
        sdk = {one(r'Microsoft\.WindowsAppSDK\.Runtime" version="([\d.]+)"', path) for path in (
            "windows/WindowsLibrary/packages.config", "windows/WindowsLibraryExample/packages.config")}
        self.assertEqual(len(sdk), 1, sdk)
        version = sdk.pop()
        dotnet = one(r"<TargetFramework>(net(\d+)\.0-windows)<",
                     "windows/WindowsLibraryExampleUITest/WindowsLibraryExampleUITest.csproj")
        toolsets = {t for path in (ROOT / "windows").rglob("*.vcxproj")
                    for t in re.findall(r"<PlatformToolset>(\w+)<", path.read_text(encoding="utf-8-sig"))}
        self.assertEqual(len(toolsets), 1, toolsets)
        return [
            (f"7 | Windows App Runtime {'.'.join(version.split('.')[:2])}（x64）", f"`{version}`"),
            (f"5 | .NET {re.search('[0-9]+', dotnet).group()} SDK（x64）", f"`{dotnet}`"),
            (f"MSVC {toolsets.pop()} x64/x86", "`Microsoft.VisualStudio.Component.VC.Tools.x86.x64`"),
        ]

    def test_a_stale_command_is_found(self):
        self.assertEqual(commands("```bash\nscripts/a/b.sh --old x   # --new\n```"), [("scripts/a/b.sh", ["--old"])])
        self.assertEqual(unknown_options("case --older)", ["--old"], False), ["--old"])
        self.assertEqual(unknown_options("param([Alias('v')]$LibraryVersion)", ["-v", "-r"], True), ["-r"])


if __name__ == "__main__":
    unittest.main()
