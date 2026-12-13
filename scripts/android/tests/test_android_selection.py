"""Self-tests of scripts/android/android_selection.py and of the options of test_android.sh. No device is used."""

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / folder) for folder in ("android", "common")]
import android_selection as s  # noqa: E402
import feature_names as names  # noqa: E402

TABLE = names.load()
SCRIPT = ROOT / "scripts/android/test_android.sh"
BASELINES = s.load_baselines(ROOT / "scripts/android/baselines")


def ui_classes():
    body = re.search(r"^UI_CLASSES=\((.*?)^\)", SCRIPT.read_text(encoding="utf-8"), flags=re.M | re.S).group(1)
    return body.split()


def host_state_cases():
    body = re.search(r"^HOST_STATE_CASES=\((.*?)^\)", SCRIPT.read_text(encoding="utf-8"), flags=re.M | re.S).group(1)
    return [entry.split(":")[0] for entry in body.split()]


def run_of(feature=None, **options):
    return {"features": s.features_of(feature, TABLE), "filter": "", "skip_unit": False, "include_host": False,
            "dist": feature is None, **options}


class Plan(unittest.TestCase):

    def plan(self, feature):
        return s.make_plan(s.features_of(feature, TABLE), ui_classes(), TABLE, s.suites())

    def test_share(self):
        plan = self.plan("Share")
        self.assertEqual(sorted(plan["UI_CLASSES"]), sorted([
            "TagInventoryTest", "NavigationUiTest", "ScreenResultSinkInstrumentedTest", "ReceivedShareTagInventoryTest",
            "ShareUiTest", "ReceivedShareUiTest", "ReceivedShareLaunchUiTest", "IncomingShareParserInstrumentedTest",
            "MainActivityIncomingShareInstrumentedTest"]))
        self.assertEqual(plan["SKIP_SUITES"], ["Clipboard", "Dialog", "Notification", "NotificationBuilder", "NotificationChannel",
                                               "NotificationContent", "NotificationEvent"])
        self.assertEqual((plan["RUN_HOST_STATE"], plan["RUN_PROBE"], plan["RUN_HOST"]), (False, False, True))

    def test_dialog_and_notification(self):
        plan = self.plan("Dialog")
        self.assertEqual((plan["RUN_HOST_STATE"], plan["RUN_PROBE"], plan["RUN_HOST"]), (False, True, False))
        plan = self.plan("Notification,Dialog")
        self.assertEqual((plan["RUN_HOST_STATE"], plan["RUN_PROBE"]), (True, True))
        self.assertEqual(plan["SKIP_SUITES"], ["Clipboard", "Share"])
        self.assertNotIn("ShareUiTest", plan["UI_CLASSES"])

    def test_every_feature_together_is_everything(self):
        plan = self.plan(",".join(TABLE["features"]))
        self.assertEqual((plan["UI_CLASSES"], plan["SKIP_SUITES"]), (ui_classes(), []))

    def test_wrong_features(self):
        for wrong in ("share", "", "Share,", "Share Dialog"):
            with self.assertRaises(s.Stop, msg=wrong):
                s.features_of(wrong, TABLE)

    def test_the_suites_of_the_baselines_are_found_in_the_sources(self):
        known = {m.group(1) for b in BASELINES.values() for t in b for m in [re.search(r"NtkGoogleTest#run\[(\w+)\.", t)] if m}
        self.assertEqual(set(s.suites()), known)

    def test_the_output_is_safe_for_the_shell(self):
        printed = io.StringIO()
        with mock.patch.object(s, "sample_tests", lambda: {}), mock.patch.object(s, "list_problems", lambda *a: []), \
                contextlib.redirect_stdout(printed):
            self.assertEqual(s.main(["plan", "--feature", "Share", "--classes", "ShareUiTest", "DialogUiTest",
                                     "X;touch /nowhere", "--host-state", "n"]), 0)
        out = printed.getvalue()
        done = subprocess.run(["bash", "-c", f'{out}\nprintf "%s|" "${{UI_CLASSES[@]}}" "${{RUN_PROBE}}"'], capture_output=True, text=True)
        self.assertEqual(done.stdout, "ShareUiTest|X;touch /nowhere|0|")


class RealTree(unittest.TestCase):

    def test_the_lists_of_the_script_are_the_tests_of_the_sources(self):
        tests = s.sample_tests()
        self.assertEqual(s.list_problems(ui_classes(), host_state_cases(), tests), [])
        # Each way to differ stops the run before the device.
        for classes, cases, more in ((ui_classes()[1:], host_state_cases(), {}), (ui_classes(), host_state_cases()[1:], {}),
                                     ([*ui_classes(), "GoneUiTest"], host_state_cases(), {}),
                                     (ui_classes(), host_state_cases(), {s.SAMPLE + "new.NewDialogUiTest": {"a"}}),
                                     (ui_classes(), host_state_cases(), {"other.NewTest": {"a"}})):
            self.assertEqual(len(s.list_problems(classes, cases, {**tests, **more})), 1)
        with contextlib.redirect_stderr(io.StringIO()) as said:
            self.assertEqual(s.main(["plan", "--classes", *ui_classes()[1:], "--host-state", *host_state_cases()]), 2)
        self.assertIn("would never run", said.getvalue())

    def test_a_test_in_a_folder_of_its_own_is_found(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        folder = root / s.SAMPLE_SOURCES / "a/new"
        folder.mkdir(parents=True)
        (folder / "T.kt").write_text("package a.new\n\ninternal class T {\n    @Test\n    @X(1)\n    fun one() {}\n\n    @Test fun two() {}\n}\n")
        self.assertEqual(s.sample_tests(root), {"a.new.T": {"one", "two"}})
        for head in ("@RunWith(AndroidJUnit4::class) class T", "@RunWith(AndroidJUnit4::class)\nclass T", "open class T : B()"):
            (folder / "T.kt").write_text(f"package a\n// @Test\n{head} {{\n    @Test\n    fun one() {{}}\n}}\n")
            self.assertEqual(s.sample_tests(root), {"a.T": {"one"}}, head)
        for text in ("class T {\n    @Test\n    /** x */\n    fun one() {}\n}\n", "class T { @Test fun one() {} }\n",
                     "class T {\n    @org.junit.Test\n    fun one() {}\n}\n", "object A {\n  class T {\n    @Test\n    fun one() {}\n  }\n}\n"):
            (folder / "T.kt").write_text("package a\n" + text)
            with self.assertRaises(s.Stop, msg=text):
                s.sample_tests(root)

    def test_the_tests_of_the_emulators_baseline_are_those_of_the_sources(self):
        base = BASELINES["test_android.baseline.sdk_gphone64_arm64-35.json"]
        self.assertEqual({t for t in base if t.startswith(s.SAMPLE) or "NtkGoogleTest" in t} | {s.SAMPLE_TEMPLATE + "#useAppContext"}, s.known_tests())

    def test_the_names_of_the_script_agree(self):
        text = SCRIPT.read_text(encoding="utf-8")
        for name in s.PERMISSION_CLASSES:
            self.assertIn(f"\n  {name}\n", text)
        for part in s.PARTS:
            self.assertIn(f'"${{FILTER}}" == "{part}"', text)


class Scope(unittest.TestCase):

    def test_every_test_of_the_baselines_runs_for_some_feature_and_for_no_wrong_one(self):
        for name, tests in BASELINES.items():
            full = run_of(include_host=True)
            self.assertEqual([t for t in tests if not s.belongs_to_run(t, full, TABLE)], [], name)
            one = {f: run_of(f, include_host=True, dist=True) for f in TABLE["features"]}
            for test in tests:
                where = [f for f, run in one.items() if s.belongs_to_run(test, run, TABLE)]
                self.assertTrue(where, test)
                if re.search(r"run\[Share\.|\.ShareUiTest#", test):
                    self.assertEqual(where, ["Share"], test)

    def test_the_plan_and_the_scope_choose_the_same_classes_and_suites(self):
        for feature in TABLE["features"]:
            plan, run = s.make_plan([feature], ui_classes(), TABLE, s.suites()), run_of(feature)
            self.assertEqual([c for c in ui_classes() if s.belongs_to_run(f"{s.SAMPLE}{c}#t", run, TABLE)], plan["UI_CLASSES"])
            self.assertEqual([x for x in s.suites() if not s.belongs_to_run(f"capi-startup:p.NtkGoogleTest#run[{x}.t]", run, TABLE)],
                             plan["SKIP_SUITES"])
            self.assertEqual(s.belongs_to_run("Probe#IT-03_afterProcessDeath", run, TABLE), plan["RUN_PROBE"])
            self.assertEqual(s.belongs_to_run(f"{s.HOST_STATE_CLASS}#n02", run, TABLE), plan["RUN_HOST_STATE"])

    def test_a_method_name_does_not_decide(self):
        self.assertTrue(s.belongs_to_run(f"{s.SAMPLE}TagInventoryTest#dialogTags", run_of("Share"), TABLE))
        self.assertTrue(s.belongs_to_run("capi-noStartup:x.ManualInitTest#clipboardOperations", run_of("Share"), TABLE))

    def test_parts_and_options(self):
        unit, host, smoke = "unit:a.B#c", "Host#H-02_reboot", "capi-smoke:32-bit"
        self.assertTrue(s.belongs_to_run(unit, run_of("Share"), TABLE))
        self.assertFalse(s.belongs_to_run(unit, run_of(skip_unit=True), TABLE))
        self.assertFalse(s.belongs_to_run(host, run_of(), TABLE))
        self.assertTrue(s.belongs_to_run(host, run_of("Share", include_host=True), TABLE))
        self.assertFalse(s.belongs_to_run(smoke, run_of("Share"), TABLE))
        self.assertTrue(s.belongs_to_run(smoke, run_of("Share", dist=True), TABLE))
        for test, part in ((smoke, "CApi"), ("Probe#IT-22_r8", "Probe"), (s.HOST_STATE_CLASS + "#n02", "HostState"),
                           (s.PERMISSION_CLASSES[0] + "#a", "Library")):
            for other in s.PARTS:
                self.assertEqual(s.belongs_to_run(test, run_of(filter=other), TABLE), other == part, (test, other))


class Compare(unittest.TestCase):

    SHARE, DIALOG = f"{s.SAMPLE}ShareUiTest#s01", f"{s.SAMPLE}DialogUiTest#d01"
    COMMON = f"{s.SAMPLE}NavigationUiTest#m1"
    BASE = {SHARE: "passed", DIALOG: "passed", COMMON: "passed"}

    def compare(self, results, baselines=None, own="own", run=None, **options):
        results = [{"test": t, "result": r} for t, r in results.items()]
        return s.compare(results, {"own": self.BASE} if baselines is None else baselines, own, run or run_of("Share"), TABLE, **options)

    def test_a_run_of_one_feature_passes_without_the_others(self):
        lines, failed = self.compare({self.SHARE: "passed", self.COMMON: "passed"})
        self.assertFalse(failed, lines)
        self.assertIn("removed=0, 1 of its tests do not belong", lines[0])

    def test_a_test_that_did_not_run_or_now_skips_fails(self):
        for results in ({self.SHARE: "passed"}, {self.COMMON: "passed"}, {self.SHARE: "skipped", self.COMMON: "passed"},
                        {f"{s.SAMPLE}ShareUiTest#renamed": "passed", self.COMMON: "passed"}):
            self.assertTrue(self.compare(results)[1], results)

    def test_a_test_outside_the_run_fails(self):
        lines, failed = self.compare(self.BASE)
        self.assertTrue(failed)
        self.assertIn(f"  OUTSIDE {self.DIALOG}: it ran and does not belong to this run", lines)

    def test_a_new_test_is_shown_and_passes(self):
        lines, failed = self.compare({self.SHARE: "passed", self.COMMON: "passed", f"{s.SAMPLE}ShareUiTest#new": "passed"})
        self.assertFalse(failed)
        self.assertIn(f"  ADDED {s.SAMPLE}ShareUiTest#new: passed", lines)

    def test_a_device_without_a_baseline_is_compared_by_name(self):
        others = {"a": dict(self.BASE, only_a="passed"), "b": self.BASE}
        self.assertFalse(self.compare({self.SHARE: "skipped", self.COMMON: "passed"}, others)[1])
        self.assertTrue(self.compare({self.SHARE: "passed"}, others)[1])

    def test_a_test_of_the_sources_that_belongs_to_the_run_must_run(self):
        new = f"{s.SAMPLE}ShareUiTest#new"
        ran = {self.SHARE: "passed", self.COMMON: "passed"}
        lines, failed = self.compare(ran, known={*self.BASE, new})
        self.assertTrue(failed)
        self.assertIn(f"  NOT RUN {new}: it is in the sources and belongs to this run", lines)
        self.assertTrue(self.compare(ran, {}, save=True, known={*self.BASE, new})[1], "not even when it saves")
        self.assertFalse(self.compare(ran, known={*self.BASE, f"{s.SAMPLE}DialogUiTest#new"})[1])

    def test_a_gone_test_of_another_feature_fails(self):
        ran = {self.SHARE: "passed", self.COMMON: "passed"}
        self.assertFalse(self.compare(ran, known=set(self.BASE))[1])
        suite = s.GOOGLE_TEST.format("Dialog.Gone")
        for baselines, own in (({"own": self.BASE}, "own"), ({"a": self.BASE}, "other")):
            lines, failed = self.compare(ran, baselines, own, known={self.SHARE, self.COMMON})
            self.assertTrue(failed)
            self.assertTrue(any(line.startswith(f"  REMOVED {self.DIALOG}") for line in lines), lines)
        self.assertTrue(self.compare(ran, {"own": {suite: "passed"}}, known=set(ran))[1])

    def test_without_any_baseline_the_run_fails_unless_it_makes_one(self):
        self.assertTrue(self.compare({self.SHARE: "passed"}, {})[1])
        self.assertFalse(self.compare({self.SHARE: "passed"}, {}, save=True)[1])

    def test_taking_the_baseline_again_accepts_a_removed_test(self):
        self.assertFalse(self.compare({self.SHARE: "passed"}, run=run_of(include_host=True), save=True)[1])


class Summary(unittest.TestCase):

    def summary(self, results, *options, baseline=None):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / "r.jsonl").write_text("".join(json.dumps({"test": t, "result": r, "message": "m"}) + "\n" for t, r in results.items()))
        if baseline is not None:
            (folder / "test_android.baseline.M-36.json").write_text(json.dumps({"results": baseline}))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.object(s, "known_tests", lambda: set()):
            status = s.main(["summary", "--results", str(folder / "r.jsonl"), "--baseline-dir", str(folder), "--model", "M",
                             "--api", "36", "--fingerprint", "f", *options])
        return status, out.getvalue(), folder

    def test_a_feature_run_says_what_it_left_out(self):
        test = "com.jonghyunkim.nativetoolkit.dialog.X#y"
        status, out, _ = self.summary({test: "passed"}, "--feature", "Dialog", "--no-dist", baseline={test: "passed"})
        self.assertEqual(status, 0)
        self.assertIn("[not run] the smoke", out)
        self.assertNotIn("H-01", out)
        self.assertIn("[not run] the cases that update", self.summary({test: "passed"}, "--feature", "Share", "--no-dist",
                                                                      baseline={test: "passed"})[1])

    def test_what_skips_and_a_full_run_without_the_reboots_are_said(self):
        out = self.summary({"unit:a#b": "skipped"}, baseline={"unit:a#b": "skipped"})[1]
        self.assertIn("[not run] unit:a#b: it skips here: m", out)
        self.assertIn("[not run] the cases that update the sample", out)
        self.assertNotIn("[not run] the smoke", out)
        out = self.summary({"capi-x:a#b": "passed"}, "--filter", "CApi", baseline={"capi-x:a#b": "passed"})[1]
        self.assertIn("[not run] everything but CApi (--filter)", out)

    def test_failures_and_no_result_fail(self):
        self.assertEqual(self.summary({"unit:a#b": "failed"}, baseline={"unit:a#b": "passed"})[0], 1)
        self.assertEqual(self.summary({}, baseline={})[0], 1)

    def test_saving(self):
        status, _, folder = self.summary({"unit:a#b": "passed"}, "--save", "--include-host")
        saved = json.loads((folder / "test_android.baseline.M-36.json").read_text())
        self.assertEqual((status, saved["api"], saved["results"]), (0, 36, {"unit:a#b": "passed"}))
        status, _, folder = self.summary({"unit:a#b": "failed"}, "--save", "--include-host")
        self.assertEqual((status, (folder / "test_android.baseline.M-36.json").exists()), (1, False))


class Options(unittest.TestCase):
    """A wrong call of test_android.sh stops before adb is used."""

    def call(self, *options):
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        adb = home / "platform-tools" / "adb"
        adb.parent.mkdir()
        adb.write_text(f"#!/bin/sh\necho \"$@\" >> '{home}/called'\nexit 1\n")
        adb.chmod(0o755)
        done = subprocess.run(["bash", str(SCRIPT), "--serial", "NONE", *options], capture_output=True, text=True,
                              env={**os.environ, "ANDROID_HOME": str(home)}, stdin=subprocess.DEVNULL)
        return done, (home / "called").exists()

    def test_refused(self):
        for options, said in ((["--filter", "Share"], "use --feature"), (["--feature", "share"], "--feature takes"),
                              (["--feature"], "needs a name"), (["--feature", ""], "needs a name"),
                              (["--feature", "Share", "--filter", "CApi"], "takes no --filter"),
                              (["--feature", "Share", "--skip-unit"], "takes no"), (["--with-dist"], "goes with --feature"),
                              (["--feature", "Share", "--baseline", "--include-host"], "full run")):
            done, called = self.call(*options)
            self.assertEqual((done.returncode, called), (2, False), (options, done.stderr))
            self.assertIn(said, done.stderr)


if __name__ == "__main__":
    unittest.main()
