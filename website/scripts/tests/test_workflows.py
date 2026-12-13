"""Tests for the shape of .github/workflows/site-*.yml: what must stay true for the site to be safe, read as text
(Python's standard library has no YAML). Run: python3 -m unittest discover -b -s website/scripts/tests"""
import re
import unittest

from support import REPOSITORY_ROOT
import deploy_site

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
            names = re.findall(r"^  ([a-z]+):$", text[text.index("\njobs:"):], re.M)
            self.assertLessEqual(set(writers), set(names))
            for name in names:
                self.assertEqual(re.findall(r"^      ([a-z-]+): write$", job(text, name), re.M), writers.get(name, []), name)

    def test_a_pull_request_neither_releases_nor_deploys(self):
        self.assertIn("    if: github.event_name != 'pull_request'\n", job(BUILD, "release"))
        self.assertIn("    if: needs.gather.outputs.publish == 'true' && github.ref == 'refs/heads/main' && github.event_name != 'pull_request'\n",
                      job(DEPLOY, "deploy"))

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
