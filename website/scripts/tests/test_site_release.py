"""Tests for site_release.py. Run: python3 -m unittest discover -b -s website/scripts/tests"""
import json
import pathlib
import shutil
import subprocess
import tempfile

from support import COMMIT, World
import site_archive
import site_release

TAG = "docs/1.2.0-1"


class Publish(World):
    def setUp(self):
        super().setUp()
        self.archive = self.build("1.2.0")
        self.tag(TAG)

    def publish(self, archive=None, commit=COMMIT, tag=TAG):
        return site_release.publish(tag, commit, (archive or self.archive).parent)

    def rehearse(self, name="docs-rehearsal-7", tag=TAG, commit=COMMIT, archive=None):
        return site_release.rehearse(name, tag, commit, (archive or self.archive).parent)

    def release(self, tag=TAG):
        return self.state()["releases"].get(tag)

    def draft(self, commit=COMMIT, draft=True):
        state = self.state()
        state["releases"][TAG] = {"draft": draft, "name": "x", "body": site_release.commit_line(commit), "latest": False}
        self.save(state)

    def test_publishes_and_never_as_the_latest(self):
        self.assertEqual(self.publish(), f"published {TAG}")
        release = self.release()
        self.assertEqual((release["draft"], release["latest"], release["name"]), (False, False, "Docs 1.2.0 (revision 1)"))
        self.assertIn(f"Built from commit {COMMIT}", release["body"])
        for name in ("site-1.2.0-1.tar.gz", "docc-1.2.0-1.tar.gz"):
            self.assertEqual(self.asset(TAG, name).read_bytes(), self.archive.with_name(name).read_bytes())

    def test_a_first_publication_with_a_later_number_has_docc_too(self):
        # docs/1.2.0-1 failed and was skipped
        self.tag("docs/1.2.0-2")
        self.publish(self.build("1.2.0", 2), tag="docs/1.2.0-2")
        self.assertTrue(self.asset("docs/1.2.0-2", "docc-1.2.0-2.tar.gz").is_file())

    def test_a_revision_has_one_file(self):
        self.tag("docs/1.2.0-2")
        second = self.build("1.2.0", 2, api_from=self.archive)
        self.publish(second, tag="docs/1.2.0-2")
        self.assertEqual([p.name for p in self.asset("docs/1.2.0-2", "x").parent.iterdir()], [second.name])
        self.assertIn("already published", self.publish(second, tag="docs/1.2.0-2"))

    def test_what_was_built_is_checked_before_anything_is_public(self):
        docc = self.archive.with_name("docc-1.2.0-1.tar.gz")
        whole = docc.read_bytes()
        docc.unlink()
        self.assertStops("its record asks for ['docc-1.2.0-1.tar.gz', 'site-1.2.0-1.tar.gz']", self.publish)
        docc.write_bytes(whole + b"x")
        self.assertStops("docc-1.2.0-1.tar.gz is not the file the record", self.publish)
        docc.write_bytes(whole)
        (docc.parent / "more.txt").write_text("x")
        self.assertStops("is ['docc-1.2.0-1.tar.gz', 'more.txt', 'site-1.2.0-1.tar.gz']", self.publish)
        (docc.parent / "more.txt").unlink()
        self.archive.rename(docc.parent / "moved")
        self.assertStops("has no site-1.2.0-1.tar.gz", self.publish)
        (docc.parent / "moved").rename(self.archive)
        # an archive whose record is right and whose files are not
        tree = site_archive.unpack(self.archive, "1.2.0", self.tmp / "opened")
        (tree / "api/x/c/deep.html").unlink()
        site_archive.pack(tree, site_archive.root_of("1.2.0"), self.archive)
        self.assertStops("files it lists that are not there", self.publish)
        self.assertStops("files it lists that are not there", self.rehearse)
        self.assertIsNone(self.release())

    def test_a_published_release_that_lost_a_file_is_not_a_success(self):
        self.publish()
        self.asset(TAG, "docc-1.2.0-1.tar.gz").unlink()
        self.assertStops("has no docc-1.2.0-1.tar.gz", self.publish)

    def test_run_again_after_success_changes_nothing(self):
        self.publish()
        before = self.state()
        self.assertIn("already published", self.publish())
        self.assertEqual(self.state(), before)

    def test_a_draft_from_the_same_commit_is_filled_again(self):
        self.draft()
        path = self.asset(TAG, self.archive.name)
        path.parent.mkdir(parents=True)
        path.write_bytes(b"half")
        self.publish()
        self.assertFalse(self.release()["draft"])
        self.assertEqual(path.read_bytes(), self.archive.read_bytes())

    def test_what_stops_and_publishes_nothing(self):
        self.draft("b" * 40)
        self.assertStops("a draft docs/1.2.0-1 from another commit", self.publish)
        self.draft()
        self.asset(TAG, "other.txt").parent.mkdir(parents=True)
        self.asset(TAG, "other.txt").write_text("x")
        self.assertStops("has other files too", self.publish)
        shutil.rmtree(self.asset(TAG, "x").parent)
        self.environment(FAKE_GH_SPOILS_UPLOADS="1")
        self.assertStops("came back from GitHub different", self.publish)
        self.assertTrue(self.release()["draft"])

    def test_what_github_says_is_compared(self):
        self.answer(self.archive.name, digest="sha256:" + "0" * 64)
        self.assertStops("GitHub says", self.publish)
        self.assertTrue(self.release()["draft"])
        self.answer(self.archive.name, state="starter")
        self.assertStops("is not uploaded whole (starter)", self.publish)
        self.answer(self.archive.name, digest=None)  # no digest at all is not a match either
        self.assertStops("GitHub says", self.publish)
        self.answer(self.archive.name)
        self.publish()
        self.answer(self.archive.name, digest="sha256:" + "0" * 64)
        self.assertStops("GitHub says", self.publish)  # published already, but not what it should be

    def test_a_tag_that_github_does_not_have_stops(self):
        state = self.state()
        state["tags"] = {}
        self.save(state)
        self.assertStops("gh api", self.publish)
        self.assertIsNone(self.release())

    def test_a_published_release_that_holds_another_build_stops(self):
        self.publish()
        shutil.copy(self.build("1.2.0", commit="b" * 40), self.asset(TAG, self.archive.name))
        self.assertStops("was built from " + "b" * 40, self.publish, self.build("1.2.0"))

    def test_a_withdrawn_release_is_not_a_success(self):
        self.publish()
        self.title(TAG, "[withdrawn] Docs 1.2.0 (revision 1)")
        self.assertStops("is withdrawn: use the next number", self.publish)

    def test_another_commit_stops(self):
        self.assertStops("but the tag names", self.publish, commit="b" * 40)
        self.tag(TAG, "b" * 40)
        self.assertStops("is not at", self.publish)
        self.assertIsNone(self.release())
        self.publish(self.build("1.2.0", commit="b" * 40), "b" * 40)
        self.tag(TAG)
        self.assertStops("but the tag names", self.publish)  # published already, from another commit

    def test_a_rehearsal_leaves_nothing(self):
        before = self.state()
        self.assertIn("nothing was published", self.rehearse())
        self.assertEqual(self.state(), before)
        wrong = self.tmp / "wrong/site-1.2.0-1.tar.gz"
        wrong.parent.mkdir()
        wrong.write_bytes(b"not an archive")
        self.assertStops("has no readable", self.rehearse, archive=wrong)
        self.assertStops("has no site-1.2.0-2.tar.gz", self.rehearse, tag="docs/1.2.0-2")
        self.assertStops("but the tag names", self.rehearse, commit="b" * 40)
        self.environment(FAKE_GH_SPOILS_UPLOADS="1")
        self.assertStops("came back from GitHub different", self.rehearse)
        self.assertEqual(self.state(), before)

    def test_a_rehearsal_touches_only_its_own_draft(self):
        self.assertStops("is named docs-rehearsal-", self.rehearse, TAG)
        self.draft()
        state = self.state()
        state["releases"]["docs-rehearsal-7"] = state["releases"][TAG]
        self.save(state)
        self.assertStops("already a release", self.rehearse)
        self.assertEqual(self.state(), state)


class Plan(World):
    """In a repository of its own: main with the product's tag 1.2.0, and whatever the case adds."""

    def setUp(self):
        super().setUp()
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "test")
        self.commit("website/release.json", json.dumps({"release": "1.2.0"}))
        self.commit("website/api-roots.json", json.dumps({"roots": [{"path": "x/c", "make": {"inputs": ["ios/Lib/", "ios/build.kts"]}}]}))
        self.git("tag", "1.2.0")
        self.commit("notes.txt", "after the release")
        self.main()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self.git("add", "-A")
        self.git("commit", "-qm", name)

    def main(self):
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")

    def plan(self, tag):
        return site_release.plan(self.repo, tag)

    def tag_here(self, tag, published=True):
        self.git("tag", tag)
        if published is not None:
            state = self.state()
            state["releases"][tag] = {"draft": not published, "name": "x", "body": "", "latest": False}
            self.save(state)

    def test_the_first_revision(self):
        self.git("tag", TAG)
        plan = self.plan(TAG)
        self.assertEqual((plan["version"], plan["revision"], plan["earlier"], plan["commit"]), ("1.2.0", 1, "", self.git("rev-parse", "HEAD")))

    def test_the_first_revision_at_the_product_tag_itself(self):
        self.git("checkout", "-q", "1.2.0")
        self.git("tag", TAG)
        self.assertEqual(self.plan(TAG)["revision"], 1)

    def test_the_first_revision_documents_the_product_as_it_was_tagged(self):
        self.commit("README.md", "mended after the release")  # and so is notes.txt of setUp
        self.commit("ios/Sample.swift", "x")
        self.main()
        self.git("tag", TAG)
        self.assertEqual((self.plan(TAG)["api"], self.plan(TAG)["earlier"]), ("make", ""))
        for name in ("ios/Lib/A.swift", "ios/build.kts"):
            with self.subTest(name=name):
                self.git("checkout", "-q", "-B", "main", TAG)
                self.commit(name, "x")
                self.main()
                self.git("tag", "-f", "docs/1.2.0-2")
                self.assertStops(f"the API reference is made from ['{name}'], changed since", self.plan, "docs/1.2.0-2")
                self.assertStops("changed since", self.rehearse)

    def test_a_pull_request_names_a_version_and_asks_nothing(self):
        self.git("tag", "-d", "1.2.0")
        self.git("checkout", "-qb", "work")
        self.assertEqual(site_release.pull_request(self.repo), {
            "tag": TAG, "version": "1.2.0", "revision": 1, "earlier": "", "commit": self.git("rev-parse", "HEAD"), "api": "make"})

    def test_a_first_revision_that_is_not_on_main_stops(self):
        self.git("checkout", "-qb", "work")
        self.commit("website/a.md", "x")
        self.git("tag", TAG)
        self.assertStops("is not on main", self.plan, TAG)

    def test_the_tag_must_fit_the_tree(self):
        self.git("tag", "docs/1.3.0-1")
        self.assertStops("documents 1.2.0", self.plan, "docs/1.3.0-1")
        self.assertStops("there is no tag", self.plan, TAG)
        self.git("tag", TAG)
        self.commit("more.txt", "x")
        self.assertStops("the checkout is not at the tag", self.plan, TAG)
        self.git("checkout", "-q", TAG)
        self.git("tag", "-d", "1.2.0")
        self.assertStops("there is no tag 1.2.0", self.plan, TAG)

    def test_a_tag_before_the_product_stops(self):
        self.git("tag", "-f", "1.2.0")
        self.git("checkout", "-q", "HEAD~1")
        self.git("tag", TAG)
        self.assertStops("does not contain the product's tag", self.plan, TAG)

    def revision(self, name="website/a.md"):
        self.git("checkout", "-qb", "docs-fix")
        self.commit(name, "x")

    def test_a_later_revision_follows_the_newest_published_one(self):
        self.tag_here(TAG)
        self.revision()
        self.tag_here("docs/1.2.0-2", published=None)  # its build failed: a tag, no release
        self.commit("website/b.md", "x")
        self.tag_here("docs/1.2.0-3", published=False)  # and this one stopped at the draft
        self.commit("website/c.md", "x")
        self.git("tag", "docs/1.2.0-10")
        self.assertEqual(self.plan("docs/1.2.0-10")["earlier"], TAG)

    def test_after_a_first_number_that_failed_the_next_is_the_first_publication(self):
        self.tag_here(TAG, published=None)  # built, failed, and its number is skipped
        self.commit("website/scripts/mended.py", "x")
        self.git("tag", "docs/1.2.0-2")
        self.assertStops("docs/1.2.0-2 is not on main", self.plan, "docs/1.2.0-2")
        self.main()
        plan = self.plan("docs/1.2.0-2")
        self.assertEqual((plan["revision"], plan["earlier"]), (2, ""))

    def test_a_later_revision_that_does_not_follow_stops(self):
        self.revision()
        self.tag_here(TAG)
        self.git("checkout", "-q", "main")
        self.commit("website/d.md", "x")
        self.main()
        self.git("tag", "docs/1.2.0-3")
        self.assertStops("does not follow docs/1.2.0-1", self.plan, "docs/1.2.0-3")

    def test_the_newest_published_one_counts(self):
        self.tag_here(TAG)
        self.revision()
        self.tag_here("docs/1.2.0-2")
        self.commit("website/b.md", "x")
        self.git("tag", "docs/1.2.0-3")
        self.assertEqual(self.plan("docs/1.2.0-3")["earlier"], "docs/1.2.0-2")
        self.git("checkout", "-q", "docs/1.2.0-2")
        self.assertEqual(self.plan("docs/1.2.0-2")["earlier"], TAG)  # run again after it was published
        self.git("checkout", "-q", "docs-fix")
        state = self.state()
        state["releases"]["docs/1.2.0-4"] = state["releases"][TAG]
        self.save(state)
        self.git("tag", "docs/1.2.0-4")
        self.assertStops("docs/1.2.0-4 is published already", self.plan, "docs/1.2.0-3")

    def test_other_tags_under_docs_are_left_alone(self):
        for name in ("docs/1.2.0-rc1", "docs/1.2.0-0", "docs/notes"):
            self.git("tag", name)
        self.git("tag", TAG)
        self.assertEqual(self.plan(TAG)["revision"], 1)

    def test_a_release_json_without_a_version_stops(self):
        for text in ("[]", "{}", '{"release": 1}', '{"release": "1.2"}'):
            (self.repo / "website/release.json").write_text(text)
            self.assertStops("has no version", site_release.next_tag, self.repo)

    def test_without_main_nothing_is_taken_for_granted(self):
        self.git("tag", TAG)
        self.git("update-ref", "-d", "refs/remotes/origin/main")
        self.assertStops("cannot compare", self.plan, TAG)

    def rehearse(self):
        return site_release.plan(self.repo, site_release.next_tag(self.repo), rehearsal=True)

    def test_a_rehearsal_asks_what_the_next_tag_will_be_asked(self):
        plan = self.rehearse()
        self.assertEqual((plan["tag"], plan["earlier"], plan["commit"]), (TAG, "", self.git("rev-parse", "HEAD")))
        self.git("tag", TAG)
        self.assertEqual(self.plan(TAG), plan)  # the tag, once pushed, gets the same answer
        self.commit("website/e.md", "x")
        self.assertStops("docs/1.2.0-2 is not on main", self.rehearse)

    def test_a_rehearsal_of_a_later_revision(self):
        self.tag_here(TAG)
        self.revision()
        plan = self.rehearse()
        self.assertEqual((plan["tag"], plan["earlier"], plan["api"]), ("docs/1.2.0-2", TAG, "earlier"))
        self.commit("ios/Source.swift", "x")
        self.assertStops("changes more than the documentation", self.rehearse)

    def test_a_revision_changes_documentation_only(self):
        self.commit("ios/Source.swift", "let source = 1\n" * 20)
        self.main()
        self.tag_here(TAG)
        for name in ("ios/Other.swift", "dist/1.2.0/a", "docs/a", ".github/workflows/other.yml", "README.md"):
            with self.subTest(name=name):
                self.git("checkout", "-q", "-B", "docs-fix", TAG)
                self.commit(name, "x")
                self.git("tag", "-f", "docs/1.2.0-2")
                self.assertStops(f"changes more than the documentation since docs/1.2.0-1: ['{name}']", self.plan, "docs/1.2.0-2")
        self.git("checkout", "-q", "-B", "docs-fix", TAG)
        self.git("mv", "ios/Source.swift", "website/Source.swift")  # a file that leaves its place is a change there
        self.git("commit", "-qm", "move")
        self.git("tag", "-f", "docs/1.2.0-2")
        self.assertStops("['ios/Source.swift']", self.plan, "docs/1.2.0-2")
        self.git("checkout", "-q", "-B", "docs-fix", TAG)
        self.commit("website/図.md", "x")  # git quotes such names unless told not to
        self.git("tag", "-f", "docs/1.2.0-2")
        self.assertEqual(self.plan("docs/1.2.0-2")["earlier"], TAG)

    def test_the_command_writes_what_the_workflow_reads(self):
        self.git("tag", TAG)
        site_release.output(self.plan(TAG))
        lines = (self.tmp / "GITHUB_OUTPUT").read_text().splitlines()
        self.assertEqual([l.split("=")[0] for l in lines], ["tag", "version", "revision", "earlier", "commit", "api"])
        self.assertIn(f"tag={TAG}", lines)


if __name__ == "__main__":
    import unittest
    unittest.main()
