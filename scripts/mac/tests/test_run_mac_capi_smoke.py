"""The macOS C ABI smoke runner's gates, run without building or launching anything.

VmGateTest: run and panel-share start nothing unless the VM gate holds (review v1 of TB-9, B-1); on a machine
whose kern.hv_vmm_present is not 1 the gate refuses whatever the environment says. It runs only "vm-check",
which evaluates the gate and does nothing else, and is skipped inside a VM.
EntitlementTest: an entitlement counts only when its value is the boolean true (B-3): false, a string, a
missing key, an empty file and a file that is not a property list are each told apart.
CommandTest: build and interface refuse before doing anything without DEVELOPER_DIR or with a --work that exists.
PlanTest: the order of a run ("plan" prints it, running nothing): the gate first, each variant's load before its
steps, and the hardened variant's refusal (whose crash opens a system report window) after every step that needs
the foreground (the 26 VM's run of 2026-11-30). Each step that needs the foreground waits for the system report
apps first, and the runner never closes or presses anything.
SmokeGateTest: the smoke app's gate (VMGate.h, VMGate.c) is the C port of the C ABI test apps' VMGate.swift, whose
five copies are byte for byte the same: the smoke has no Swift code, so the port is compared with the Swift copy by
its constants and the order of its checks, and main.m calls it before anything else. Nothing is compiled or run.

Run: python3 -m unittest discover -s scripts/mac/tests -p test_run_mac_capi_smoke.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import os
import pathlib
import plistlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
RUNNER = ROOT / "scripts" / "mac" / "run_mac_capi_smoke.sh"


def run(*arguments, env=None):
    return subprocess.run(["bash", str(RUNNER), *arguments], capture_output=True, text=True,
                          env=env or dict(os.environ), timeout=60)


def in_a_vm():
    finished = subprocess.run(["/usr/sbin/sysctl", "-n", "kern.hv_vmm_present"], capture_output=True, text=True)
    return finished.stdout.strip() == "1"


@unittest.skipIf(in_a_vm(), "inside a VM the gate depends on NTK_HOST and the marker; this case is for the host")
class VmGateTest(unittest.TestCase):

    def test_the_host_is_refused(self):
        finished = run("vm-check")
        self.assertEqual(96, finished.returncode, finished.stderr)
        self.assertIn("kern.hv_vmm_present is not 1", finished.stderr)

    def test_the_runners_word_does_not_replace_the_fact(self):
        finished = run("vm-check", env={**os.environ, "NTK_HOST": "vm"})
        self.assertEqual(96, finished.returncode, finished.stderr)

    def test_run_and_panel_share_stop_at_the_gate(self):
        with tempfile.TemporaryDirectory() as work:
            (pathlib.Path(work) / "summary-build.txt").write_text("== built\n")
            for command in ("run", "panel-share"):
                with self.subTest(command=command):
                    finished = run(command, "--work", work, env={**os.environ, "NTK_HOST": "vm"})
                    self.assertEqual(96, finished.returncode, finished.stderr)
                    self.assertEqual("", finished.stdout)
                    self.assertEqual(["summary-build.txt"], os.listdir(work))


class EntitlementTest(unittest.TestCase):

    def value(self, data, key="com.apple.security.app-sandbox"):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "entitlements.plist"
            path.write_bytes(data)
            finished = run("entitlement", "--plist", str(path), "--key", key)
            self.assertEqual(0, finished.returncode, finished.stderr)
            return finished.stdout.strip()

    def test_the_values_are_told_apart(self):
        plist = plistlib.dumps({"com.apple.security.app-sandbox": True,
                                "com.apple.security.cs.disable-library-validation": False,
                                "com.apple.security.files.user-selected.read-only": "true"})
        self.assertEqual("true", self.value(plist))
        self.assertEqual("false", self.value(plist, "com.apple.security.cs.disable-library-validation"))
        self.assertEqual("invalid", self.value(plist, "com.apple.security.files.user-selected.read-only"))
        self.assertEqual("missing", self.value(plist, "com.apple.security.get-task-allow"))

    def test_a_binary_plist_reads_the_same(self):
        plist = plistlib.dumps({"com.apple.security.app-sandbox": False}, fmt=plistlib.FMT_BINARY)
        self.assertEqual("false", self.value(plist))

    def test_no_entitlements_and_not_a_plist(self):
        self.assertEqual("missing", self.value(b""))
        self.assertEqual("invalid", self.value(b"<plist><dict><key>x</key>"))


class CommandTest(unittest.TestCase):

    def test_build_needs_developer_dir_and_a_new_work_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {key: value for key, value in os.environ.items() if key != "DEVELOPER_DIR"}
            finished = run("build", "--dist", folder, "--work", str(pathlib.Path(folder) / "work"), env=env)
            self.assertEqual(2, finished.returncode)
            self.assertIn("set DEVELOPER_DIR", finished.stderr)
            finished = run("build", "--dist", folder, "--work", folder,
                           env={**os.environ, "DEVELOPER_DIR": "/Applications/Xcode26.6.app/Contents/Developer"})
            self.assertEqual(2, finished.returncode)
            self.assertIn("exists; give a new folder", finished.stderr)

    def test_an_unknown_command(self):
        self.assertEqual(2, run("launch").returncode)


class PlanTest(unittest.TestCase):

    def plan(self, *arguments):
        finished = run("plan", *arguments)
        self.assertEqual(0, finished.returncode, finished.stderr)
        return [tuple(line.split()) for line in finished.stdout.splitlines()]

    def test_the_refusal_comes_after_every_step_that_needs_the_foreground(self):
        for arguments in ((), ("--arch", "arm64"), ("--arch", "x86_64")):
            with self.subTest(arguments=arguments):
                steps = self.plan(*arguments)
                kinds = [step[0] for step in steps]
                self.assertEqual("gate", kinds[0])
                last_gui = max(index for index, kind in enumerate(kinds) if kind == "gui")
                refusals = [index for index, kind in enumerate(kinds) if kind == "refusal"]
                self.assertTrue(refusals)
                self.assertTrue(all(index > last_gui for index in refusals), steps)
                self.assertEqual(refusals, list(range(len(kinds) - len(refusals), len(kinds))))

    def test_every_variant_that_runs_loads_before_its_steps_and_hardened_only_refuses(self):
        steps = self.plan()
        for variant in ("plain", "hardened-dlv", "sandbox", "sandbox-hardened-dlv"):
            for arch in ("arm64", "x86_64"):
                with self.subTest(variant=variant, arch=arch):
                    self.assertLess(steps.index(("load", variant, arch)), steps.index(("gui", variant, arch)))
        self.assertEqual([step for step in steps if step[1] == "hardened"],
                         [("refusal", "hardened", "arm64"), ("refusal", "hardened", "x86_64")])

    def test_the_team_signed_variant_runs_before_the_refusal(self):
        # team-sign's variant (the positive case of Library Validation) is a variant that runs, when it is there.
        with tempfile.TemporaryDirectory() as work:
            app = pathlib.Path(work) / "dd-hardened-team/Build/Products/Release/MacLibraryCApiSmoke.app"
            app.mkdir(parents=True)
            steps = self.plan("--work", work)
        kinds = [step[0] for step in steps]
        self.assertLess(steps.index(("load", "hardened-team", "arm64")), steps.index(("gui", "hardened-team", "arm64")))
        self.assertLess(steps.index(("gui", "hardened-team", "x86_64")), kinds.index("refusal"))
        self.assertNotIn(("load", "hardened-team", "arm64"), self.plan())

    def test_team_sign_needs_a_build_and_an_identity_by_its_hash(self):
        with tempfile.TemporaryDirectory() as work:
            finished = run("team-sign", "--work", work)
            self.assertEqual(2, finished.returncode)
            self.assertIn("no summary-build.txt", finished.stderr)
            (pathlib.Path(work) / "summary-build.txt").write_text("== built\n")
            env = {key: value for key, value in os.environ.items() if key != "NTK_SMOKE_SIGN_IDENTITY"}
            for identity in (None, "Apple Development: someone", "abc"):
                with self.subTest(identity=identity):
                    if identity is not None:
                        env["NTK_SMOKE_SIGN_IDENTITY"] = identity
                    finished = run("team-sign", "--work", work, env=env)
                    self.assertEqual(2, finished.returncode)
                    self.assertIn("40 hex digits", finished.stderr)
            self.assertEqual(["summary-build.txt"], os.listdir(work))

    def test_team_sign_writes_no_team_or_certificate(self):
        runner = RUNNER.read_text()
        body = runner[runner.index("team_sign() {"):]
        body = body[:body.index("\n}\n")]
        facts = runner[runner.index("signature_facts() {"):]
        facts = facts[:facts.index("\n}\n")]
        self.assertNotIn("Authority", facts.replace("Never the Authority", ""))
        self.assertIn('echo "Team=set"', facts)
        self.assertNotIn('echo "${team}"', body)
        # The identity is only checked for its form and given to codesign: never printed or written.
        self.assertEqual(2, body.count("${identity}"))
        self.assertIn('--sign "${identity}"', body)
        self.assertIn('"hardened-team same Team: yes"', body)

    def test_an_unknown_architecture(self):
        self.assertEqual(2, run("plan", "--arch", "ppc").returncode)

    def test_the_steps_that_need_the_foreground_wait_and_close_nothing(self):
        runner = RUNNER.read_text()
        for name in ("gui_step", "panel_share"):
            with self.subTest(step=name):
                body = runner[runner.index(f"{name}() {{"):]
                body = body[:body.index("\n}\n")]
                self.assertLess(body.index("wait_for_the_foreground"), body.index("with_alarm open"))
                self.assertIn("record ENV", body)
        for word in ("killall", "pkill", "kill -", "osascript", "tell application", "cliclick"):
            self.assertNotIn(word, runner.replace('kill "KILL", -$pid', ""), word)


class SmokeGateTest(unittest.TestCase):
    SWIFT = ROOT / "mac" / "MacLibraryCApiUITestApp" / "VMGate.swift"
    SMOKE = ROOT / "mac" / "MacLibraryCApiSmoke" / "MacLibraryCApiSmoke"

    def test_the_five_swift_copies_are_one(self):
        gate = self.SWIFT.read_bytes()
        for folder in ("MacLibraryCApiTestHost", "MacLibraryCApiTests", "MacLibraryCApiHostlessTests",
                       "MacLibraryCApiUITests/Support"):
            self.assertEqual(gate, (ROOT / "mac" / folder / "VMGate.swift").read_bytes(), folder)

    def test_the_port_has_the_swift_gates_constants(self):
        swift = self.SWIFT.read_text()
        header = (self.SMOKE / "VMGate.h").read_text()
        port = (self.SMOKE / "VMGate.c").read_text()
        self.assertIn('static let markerPath = "/private/tmp/ntk-vm-gate"', swift)
        self.assertIn('#define VM_GATE_MARKER_PATH "/private/tmp/ntk-vm-gate"', header)
        self.assertIn("static let markerLimit = 128", swift)
        self.assertIn("#define VM_GATE_MARKER_LIMIT 128", header)
        # The run id's form: ntk-vm-gate yyyymmddThhmmssZ-xxxxxx (8 digits, T, 6 digits, Z-, 6 lowercase hex).
        self.assertIn('#"\\Antk-vm-gate [0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}\\z"#', swift)
        self.assertIn('static const char k_prefix[] = "ntk-vm-gate ";', port)
        self.assertIn("length != prefix + 8 + 1 + 6 + 2 + 6", port)
        self.assertIn("if (id[8] != 'T') return 0;", port)
        self.assertIn("if (id[15] != 'Z' || id[16] != '-') return 0;", port)
        self.assertIn("return is_digit(c) || (c >= 'a' && c <= 'f');", port)
        # One final LF at most, never after a CR.
        self.assertIn('if text.hasSuffix("\\n"), !text.hasSuffix("\\r\\n") { text.removeLast() }', swift)
        self.assertIn("text[length - 1] == '\\n' && !(length > 1 && text[length - 2] == '\\r')", port)

    def test_the_port_reads_the_marker_as_the_swift_gate_does(self):
        swift = self.SWIFT.read_text()
        port = (self.SMOKE / "VMGate.c").read_text()
        self.assertIn("open(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)", swift)
        self.assertIn("open(VM_GATE_MARKER_PATH, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)", port)
        for swift_part, port_part in (("(status.st_mode & S_IFMT) == S_IFREG", "S_ISREG(status.st_mode)"),
                                      ("status.st_uid == getuid()", "status.st_uid == getuid()"),
                                      ("status.st_size <= off_t(markerLimit)", "status.st_size <= VM_GATE_MARKER_LIMIT"),
                                      ("count: markerLimit + 1", "char buffer[VM_GATE_MARKER_LIMIT + 1];"),
                                      ("errno == EINTR", "errno == EINTR"),
                                      ("guard total <= markerLimit else { return nil }", "total <= VM_GATE_MARKER_LIMIT")):
            with self.subTest(part=port_part):
                self.assertIn(swift_part, swift)
                self.assertIn(port_part, port)
        self.assertEqual(1, port.count("close(descriptor);"))
        self.assertNotIn("return", port[port.index("int descriptor = open("):port.index("close(descriptor);")]
                         .split("if (descriptor < 0) {", 1)[1].split("}", 1)[1])

    def test_the_fact_comes_before_the_word_and_the_marker(self):
        port = (self.SMOKE / "VMGate.c").read_text()
        body = port[port.index("int vm_gate_allows_this_process(void) {"):]
        self.assertLess(body.index("if (!hypervisor_present()) {"), body.index('getenv("NTK_HOST")'))
        self.assertLess(body.index('getenv("NTK_HOST")'), body.index("marker_holds()"))
        self.assertIn('sysctlbyname("kern.hv_vmm_present", &value, &size, NULL, 0)', port)
        self.assertIn("return value == 1;", port)

    def test_main_calls_the_gate_first(self):
        main = (self.SMOKE / "main.m").read_text().split("int main(int argc, const char *argv[]) {", 1)[1]
        gate = main.index("if (!vm_gate_allows_this_process()) {")
        for later in ("smoke_load_only()", "ntk_notification_install()", "[NSApplication sharedApplication]",
                      "for (int index = 1; index < argc; index++)"):
            with self.subTest(later=later):
                self.assertLess(gate, main.index(later))
        self.assertIn("return 3;", main[gate:main.index("for (int index = 1")])

    def test_the_project_compiles_the_port(self):
        project = (ROOT / "mac" / "MacLibraryCApiSmoke" / "MacLibraryCApiSmoke.xcodeproj" / "project.pbxproj").read_text()
        self.assertIn("/* VMGate.c in Sources */,", project)

    def test_the_runner_says_vm_to_the_app_it_launches(self):
        runner = RUNNER.read_text()
        self.assertIn('NTK_HOST=vm with_alarm $(arch_prefix "${arch}") "${app}/Contents/MacOS/${APP}" --load-only', runner)
        self.assertEqual(2, runner.count("with_alarm open -W -n --arch") + runner.count("with_alarm open -W -n --env NTK_HOST=vm"))
        self.assertEqual(2, runner.count("--env NTK_HOST=vm"))


if __name__ == "__main__":
    unittest.main()
