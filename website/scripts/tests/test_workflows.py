"""Tests for the shape of .github/workflows/site-*.yml: what must stay true for the site to be safe, read as text
(Python's standard library has no YAML). Run: python3 -m unittest discover -b -s website/scripts/tests"""
import re
import subprocess
import unittest

from support import REPOSITORY_ROOT
import deploy_site
import site_common

FOLDER = REPOSITORY_ROOT / ".github/workflows"
BUILD = (FOLDER / "site-build.yml").read_text(encoding="utf-8")
DEPLOY = (FOLDER / "site-deploy.yml").read_text(encoding="utf-8")


def job(text, name):
    """The lines of one job."""
    return re.search(rf"^  {name}:\n((?:    .*\n|\n)+)", text[text.index("\njobs:"):], re.M).group(1)


class Workflows(unittest.TestCase):
    def test_actions_are_pinned_to_a_commit(self):
        for text in (BUILD, DEPLOY):
            used = re.findall(r"uses: (.*)", text)
            self.assertTrue(used)
            for line in used:
                self.assertRegex(line, r"^actions/[a-z-]+@[0-9a-f]{40} # v\d+\.\d+\.\d+$")

    def test_only_the_jobs_that_need_it_may_write(self):
        for text, writers in ((BUILD, {"release": ["contents"]}), (DEPLOY, {"deploy": ["id-token", "pages"]})):
            self.assertIn("\npermissions:\n  contents: read\n\n", text)
            names = re.findall(r"^  ([\w-]+):", text[text.index("\njobs:"):], re.M)
            self.assertEqual(len(names), text.count("\n    runs-on: "))  # every job is looked at
            self.assertLessEqual(set(writers), set(names))
            for name in names:
                self.assertEqual(re.findall(r"^      ([a-z-]+): write$", job(text, name), re.M), writers.get(name, []), name)

    def test_a_pull_request_neither_releases_nor_deploys(self):
        self.assertIn("    if: ${{ !cancelled() && needs.build.result == 'success' && github.event_name != 'pull_request' }}\n", job(BUILD, "release"))
        self.assertIn("    if: needs.gather.outputs.publish == 'true' && github.ref == 'refs/heads/main' && github.event_name != 'pull_request'\n",
                      job(DEPLOY, "deploy"))

    def test_a_skipped_job_takes_nothing_with_it_in_silence(self):
        # a later revision skips `api`; without conditions of their own the jobs after it would be skipped as well
        self.assertIn("    if: needs.plan.outputs.api == 'make'\n", job(BUILD, "api"))
        build = job(BUILD, "build")
        self.assertIn("    needs: [plan, api]\n    if: ${{ !cancelled() && needs.plan.result == 'success' }}\n", build)
        self.assertIn("    needs: [plan, build]\n", job(BUILD, "release"))
        # and the first thing `build` does is to see that it was skipped for that reason
        steps = build[build.index("    steps:\n"):]
        self.assertTrue(steps.startswith("    steps:\n      - name: The API reference was made, or is not needed\n"))
        script = re.search(r"run: \|\n((?:          .*\n)+)", steps).group(1)
        script = re.sub(r"^          ", "", script, flags=re.M)
        for api, result, passes in (("make", "success", True), ("earlier", "skipped", True), ("make", "skipped", False), ("make", "failure", False),
                                    ("make", "cancelled", False), ("earlier", "success", False), ("", "skipped", False)):
            with self.subTest(api=api, result=result):
                ran = subprocess.run(["bash", "-e"], input=script, text=True, capture_output=True, env={"API": api, "RESULT": result})
                self.assertEqual(ran.returncode == 0, passes)

    def test_every_pull_request_is_built_but_one_of_the_list_of_versions(self):
        self.assertIn("    paths-ignore:\n      - website/versions.json #", BUILD)
        self.assertNotIn("    paths:\n", BUILD)

    def test_what_the_api_reference_is_made_from_is_checked_out(self):
        folders = re.search(r"sparse-checkout: \|\n((?:            .*\n)+)", job(BUILD, "api")).group(1).split()
        for root in site_common.api_roots():
            for place in root["make"]["inputs"]:
                self.assertTrue(place.startswith(tuple(f"{folder}/" for folder in folders)), place)
        self.assertIn("website", folders)

    def test_deploying_waits_for_the_gathering_the_approval_and_the_second_look(self):
        deploy = job(DEPLOY, "deploy")
        self.assertIn("    needs: gather\n", deploy)
        self.assertIn("      name: github-pages\n", deploy)
        self.assertIn("ref: main", deploy)
        self.assertLess(deploy.index("deploy_site.py confirm"), deploy.index("actions/deploy-pages@"))
        # a trial must go the way a real run goes: only `gather` may know about it
        self.assertNotIn("trial", deploy.lower())
        self.assertNotIn("always()", DEPLOY)

    def test_the_site_outlives_a_late_approval(self):
        self.assertIn("retention-days: 30", job(DEPLOY, "gather"))
        self.assertIn("name: github-pages-${{ github.run_attempt }}", job(DEPLOY, "gather"))

    def test_the_paths_are_the_inputs(self):
        paths = re.search(r"paths: &inputs\n((?:      - .*\n)+)", DEPLOY).group(1)
        self.assertEqual(sorted(re.findall(r"- (.*)", paths)), sorted(deploy_site.INPUTS))

    def test_a_failure_before_a_pipe_is_a_failure(self):
        for text in (BUILD, DEPLOY):
            self.assertIn("\ndefaults:\n  run:\n    shell: bash", text)

    def test_nothing_from_outside_is_pasted_into_a_script(self):
        for text in (BUILD, DEPLOY):
            for script in re.findall(r"run: \|\n((?:          .*\n|\n)+)|run: ([^|\n].*)", text):
                self.assertNotIn("${{", "".join(script))

    def test_the_trials_are_those_the_tool_knows(self):
        self.assertIn(f"options: [none, {', '.join(deploy_site.TRIALS)}]", DEPLOY)


if __name__ == "__main__":
    unittest.main()
