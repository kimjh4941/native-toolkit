"""Tests for deploy_site.py. Run: python3 -m unittest discover -s website/scripts/tests"""
import http.server
import json
import shutil
import subprocess
import threading
import unittest

from support import FIXTURE, World
import deploy_site
import site_archive
import site_common

NO_SITE = "http://127.0.0.1:9/none"  # nothing listens there: the live site cannot be read


class Gather(World):
    def gather(self, *rows, trial="", **change):
        self.manifest(versions=list(rows), before_website=["1.0.0"], **change)
        self.out = self.tmp / "site"
        shutil.rmtree(self.out, ignore_errors=True)
        return deploy_site.gather(self.root, self.out, NO_SITE, trial)

    def stops(self, reason, *rows, **change):
        self.assertStops(reason, self.gather, *rows, **change)
        self.assertFalse(self.out.exists(), "a site was written all the same")
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir() if p.name.startswith("tmp") and (p / "site").exists()), [])

    def text(self, name):
        return (self.out / name).read_text(encoding="utf-8")

    def test_one_version(self):
        info = self.gather(self.published("1.2.0"))
        self.assertEqual((info["latest"], [v["tag"] for v in info["versions"]]), ("1.2.0", ["docs/1.2.0-1"]))
        self.assertEqual(json.loads(self.text("site-info.json")), info)
        for page in site_archive.pages_of(self.out / "1.2.0"):
            self.assertEqual((self.out / "1.2.0" / page).read_bytes(), (FIXTURE / page).read_bytes(), "the latest version is untouched")
        self.assertIn('url=/native-toolkit/1.2.0/ja/guide/one/"', self.text("latest/ja/guide/one/index.html"))
        self.assertIn("The manual in the repository", self.text("index.html"))

    def test_four_versions_keep_the_newest_three(self):
        rows = [self.published(v) for v in ("1.9.0", "1.10.0", "1.11.0", "1.2.0")]
        info = self.gather(*rows)
        self.assertEqual([v["version"] for v in info["versions"]], ["1.11.0", "1.10.0", "1.9.0"])
        self.assertFalse((self.out / "1.2.0").exists())
        self.assertIn('<li id="v1.2.0"><strong>1.2.0</strong>: not on this site. <a href="https://github.com/kimjh4941/native-toolkit/releases/tag/docs/1.2.0-1">', self.text("index.html"))
        for version, marked in (("1.11.0", False), ("1.10.0", True), ("1.9.0", True)):  # every older one, not only the next
            self.assertEqual("The latest version is 1.11.0" in self.text(f"{version}/index.html"), marked, version)

    def test_a_version_taken_off_says_why(self):
        row = {**self.published("1.3.0"), "on_site": False, "reason": "Wrong <errors>."}
        info = self.gather(row, self.published("1.2.0"))
        self.assertEqual(info["latest"], "1.2.0")
        self.assertIn("Wrong &lt;errors&gt;.", self.text("index.html"))

    def test_an_older_version_points_at_the_latest(self):
        def without(site):
            (site / "guide/only-here/index.html").unlink()
        self.gather(self.published("1.2.0"), self.published("1.3.0", edit=without))
        ja = self.text("1.2.0/ja/guide/one/index.html")
        self.assertIn('hidden' not in ja and 'これは 1.2.0 の文書です。最新の版は 1.3.0 です。 <a href="/native-toolkit/1.3.0/ja/guide/one/">1.3.0 のこのページ</a></div>', ja)
        self.assertIn('rel="canonical" href="https://kimjh4941.github.io/native-toolkit/1.3.0/ja/guide/one/"', ja)
        self.assertIn('og:url" content="https://kimjh4941.github.io/native-toolkit/1.3.0/ja/guide/one/"', ja)
        self.assertIn("native-toolkit/1.2.0/ja/guide/one/ in the text stays", ja)
        self.assertIn('이 문서는 1.2.0', self.text("1.2.0/ko/index.html"))
        self.assertIn('href="/native-toolkit/1.3.0/">This page in 1.3.0', self.text("1.2.0/index.html"))
        only = self.text("1.2.0/guide/only-here/index.html")  # the latest version has no such page
        self.assertIn('<a href="/native-toolkit/">All versions</a></div>', only)
        self.assertIn('rel="canonical" href="https://kimjh4941.github.io/native-toolkit/1.2.0/guide/only-here/"', only)
        self.assertNotIn("This is the documentation", self.text("1.3.0/index.html"))
        self.assertEqual(self.text("1.2.0/api/x/c/deep.html"), "api")

    def test_nothing_listed_is_a_success_with_nothing_to_publish(self):
        self.manifest()
        self.assertEqual(deploy_site.main(["gather", "--root", str(self.root), "--out", str(self.tmp / "site"), "--live", NO_SITE]), 0)
        self.assertIn("publish=false", (self.tmp / "GITHUB_OUTPUT").read_text())
        self.assertFalse((self.tmp / "site").exists())
        row = {**self.published("1.2.0"), "on_site": False, "reason": "x"}
        self.stops("disable GitHub Pages", row)

    def test_a_release_that_is_not_right_stops(self):
        good = self.published("1.2.0")
        missing = {**good, "version": "1.3.0", "tag": "docs/1.3.0-1", "asset": "site-1.3.0-1.tar.gz"}
        self.stops("there is no release docs/1.3.0-1", good, missing)
        self.stops("is not published", good, self.published("1.4.0", draft=True))
        self.stops("expected sha256:" + "0" * 64, {**good, "sha256": "0" * 64})
        gone = self.published("1.5.0")
        self.asset("docs/1.5.0-1", gone["asset"]).unlink()
        self.stops("has no site-1.5.0-1.tar.gz", good, gone)
        # versions off the site are asked for too, though not downloaded
        self.stops("there is no release docs/1.0.1-1", good, {**missing, "version": "1.0.1", "tag": "docs/1.0.1-1",
                   "asset": "site-1.0.1-1.tar.gz", "on_site": False, "reason": "x"})
        self.environment(FAKE_GH_DOWN="1")
        self.stops("cannot ask GitHub", good)

    def test_a_withdrawn_release_stops_while_it_is_on_the_site(self):
        bad, good = self.published("1.3.0"), self.published("1.2.0")
        state = self.state()
        state["releases"]["docs/1.3.0-1"]["name"] = "[withdrawn] Docs 1.3.0 (revision 1)"
        self.save(state)
        self.stops("docs/1.3.0-1 is withdrawn", bad, good)
        self.assertEqual(self.gather({**bad, "on_site": False, "reason": "x"}, good)["latest"], "1.2.0")

    def test_an_archive_that_is_not_the_tags_stops(self):
        row = self.published("1.2.0")
        self.tag("docs/1.2.0-1", "b" * 40)
        self.stops("but the tag names", row)
        other = self.published("1.3.0")
        wrong = self.published("1.4.0")  # 1.4.0's release holds the archive of 1.3.0
        path = self.asset("docs/1.4.0-1", wrong["asset"])
        shutil.copy(self.asset("docs/1.3.0-1", other["asset"]), path)
        self.stops("a file outside native-toolkit/1.4.0/", {**wrong, "sha256": other["sha256"]})

    def test_the_size_limit(self):
        def big(site):
            (site / "big.bin").write_bytes(b"0" * 900_000)
        row = self.published("1.2.0", edit=big)
        self.gather(row, size_limit_mb=2)
        self.gather(row, size_limit_mb=1)  # under the limit, over 80% of it
        def bigger(site):
            (site / "big.bin").write_bytes(b"0" * 1_100_000)
        self.stops("over the limit of 1 MB", self.published("1.3.0", edit=bigger), size_limit_mb=1)


class Published(World):
    """The archive in fixtures/ stands for a version published long ago: today's tools must still take it."""

    def test_an_archive_made_before_still_goes_on_the_site(self):
        archive = FIXTURE.parent / "site-1.2.0-1.tar.gz"
        sha256 = "0a1db1449a348cf8dd442da4750bec13a374ab281b7f3fa628d2b401c406e84c"
        self.assertEqual(site_common.sha256_file(archive), sha256, "the fixture was changed; it must never be")
        self.published("1.2.0")
        shutil.copy(archive, self.asset("docs/1.2.0-1", archive.name))
        row = {"version": "1.2.0", "tag": "docs/1.2.0-1", "asset": archive.name, "sha256": sha256}
        self.manifest(versions=[row, self.published("1.3.0")])
        deploy_site.gather(self.root, self.tmp / "site", NO_SITE)
        self.assertIn("This is the documentation of 1.2.0.", (self.tmp / "site/1.2.0/index.html").read_text())
        # and a revision can be built on its API reference
        self.build("1.2.0", 2, api_from=archive)


class Command(World):
    def gather(self, *rows, trial=""):
        self.manifest(versions=list(rows))
        before = (self.root / "website/versions.json").read_bytes()
        result = self.said(deploy_site.main, ["gather", "--root", str(self.root), "--out", str(self.tmp / "site"), "--live", NO_SITE, "--trial", trial])
        self.assertEqual((self.root / "website/versions.json").read_bytes(), before)
        return result

    def output(self):
        path = self.tmp / "GITHUB_OUTPUT"
        return path.read_text() if path.exists() else ""

    def big(self, size):
        return lambda site: (site / "big.bin").write_bytes(b"0" * size)

    def test_what_the_workflow_and_the_person_get(self):
        code, said = self.gather(self.published("1.2.0"))
        self.assertEqual(code, 0)
        self.assertEqual(self.output(), f"publish=true\ninputs={deploy_site.inputs_hash(self.root)}\n")
        self.assertEqual(json.loads((self.tmp / "site/site-info.json").read_text())["inputs"], deploy_site.inputs_hash(self.root))
        summary = (self.tmp / "GITHUB_STEP_SUMMARY").read_text()
        self.assertIn("What approving this changes", summary)
        self.assertIn("On the site: docs/1.2.0-1. Latest: 1.2.0.", summary)
        self.assertNotIn("::warning::", said)

    def test_a_site_close_to_its_limit_is_said(self):
        self.manifest()
        row = self.published("1.2.0", edit=self.big(900_000))
        self.manifest(versions=[row], size_limit_mb=1)
        _, said = self.said(deploy_site.gather, self.root, self.tmp / "site", NO_SITE)
        self.assertIn("::warning::the site is 0.9 MB, over 80% of the limit of 1 MB", said)

    def test_a_trial_fails_for_its_reason_and_says_so(self):
        row = self.published("1.2.0", edit=self.big(2_000_000))
        for trial, reason in (("missing-asset", "::error::there is no release docs/999.0.0-1"), ("size-limit", "over the limit of 1 MB")):
            with self.subTest(trial=trial):
                code, said = self.gather(row, trial=trial)
                self.assertEqual(code, 1)
                self.assertIn(f"TRIAL {trial}: failed for the reason it should", said)
                self.assertIn(reason, said)
                self.assertEqual((self.output(), (self.tmp / "site").exists()), ("", False))

    def test_a_trial_that_fails_for_another_reason_does_not_say_so(self):
        row = {**self.published("1.2.0"), "sha256": "0" * 64}
        code, said = self.gather(row, trial="size-limit")
        self.assertEqual(code, 1)
        self.assertNotIn("TRIAL", said)

    def test_a_trial_that_does_not_fail_is_a_failure(self):
        code, said = self.gather(self.published("1.2.0"), trial="size-limit")  # under 1 MB: nothing to show
        self.assertEqual(code, 1)
        self.assertIn("the trial size-limit did not fail", said)
        self.assertNotIn("for the reason", said)
        self.assertEqual((self.output(), (self.tmp / "site").exists()), ("", False))

    def test_a_download_that_is_not_what_github_listed_stops(self):
        row = self.published("1.2.0")
        other = self.published("1.2.0", 2)  # the file itself changes; GitHub still lists the old digest
        shutil.copy(self.asset("docs/1.2.0-2", other["asset"]), self.asset("docs/1.2.0-1", row["asset"]))
        self.answer(row["asset"], digest=f"sha256:{row['sha256']}")
        code, said = self.gather(row)
        self.assertEqual(code, 1)
        self.assertIn(f"versions.json says {row['sha256']}", said)


class Live(World):
    def ask(self, status, body, length=None):
        class Answer(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(status)
                self.send_header("Content-Length", str(length or len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass
        server = http.server.HTTPServer(("127.0.0.1", 0), Answer)
        threading.Thread(target=server.handle_request, daemon=True).start()
        self.addCleanup(server.server_close)
        return deploy_site.live_info(f"http://127.0.0.1:{server.server_port}/")

    def test_what_the_live_site_may_answer(self):
        self.assertEqual(self.ask(200, b'{"latest": "1.2.0"}'), {"latest": "1.2.0"})
        self.assertIsNone(self.ask(404, b""))
        for answer in (self.ask(500, b""), self.ask(200, b"<html>"), self.ask(200, b'{"la', length=99)):
            self.assertIsInstance(answer, str)


@unittest.skipUnless(shutil.which("node"), "node was not found")
class NotFoundPage(unittest.TestCase):
    """The script of 404.html, run by Node with an address of its own."""

    def go(self, address):
        page = deploy_site.not_found_page([{"version": "1.16.0"}, {"version": "1.15.0"}])
        script = page.split("<script>", 1)[1].split("</script>", 1)[0]
        path, _, rest = address.partition("?")
        path, hash_ = path.partition("#")[::2] if not rest else (path, rest.partition("#")[2])
        search = "?" + rest.partition("#")[0] if rest else ""
        place = {"pathname": path, "search": search, "hash": f"#{hash_}" if hash_ else ""}
        code = f"let went='';const location={{...{json.dumps(place)},replace:(a)=>{{went=a}}}};{script};console.log(went)"
        return subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout.strip()

    def test_where_it_goes(self):
        base = "/native-toolkit/"
        for address, expected in (
            ("latest/api/ios/c/a.html", "1.16.0/api/ios/c/a.html"),
            ("latest/guide/?q=1#two", "1.16.0/guide/?q=1#two"),
            ("latest", "1.16.0/"),
            ("1.14.0/guide/", "#v1.14.0"),
            ("1.14.0", "#v1.14.0"),
            ("1.15.0/none/", ""),  # a version on the site: the page is just not there
            ("1.16.0/none/", ""),
            ("none/", ""),
            ("latestx/", ""),
        ):
            with self.subTest(address=address):
                self.assertEqual(self.go(base + address), base + expected if expected else "")
        self.assertEqual(self.go("/another/latest/"), "")


class Changes(unittest.TestCase):
    def info(self, latest, inputs="i", **versions):
        return {"latest": latest, "inputs": inputs, "versions": [
            {"version": v.replace("v", "").replace("_", "."), "tag": f"docs/{v.replace('v', '').replace('_', '.')}-{n}", "sha256": str(n)} for v, n in versions.items()]}

    def test_what_is_said(self):
        one = self.info("1.2.0", v1_2_0=1)
        for expected, live, now in (
            ("publishes the first one", None, one),
            ("could not be read (down)", "down", one),
            ("not one this tool writes", {}, one),
            ("not one this tool writes", {**one, "versions": [1]}, one),
            ("Nothing changes", one, one),
            ("are not those of the live site", self.info("1.2.0", "j", v1_2_0=1), one),
            ("Revises 1.2.0: docs/1.2.0-1 -> docs/1.2.0-2", one, self.info("1.2.0", v1_2_0=2)),
            ("The latest version changes: 1.2.0 -> 1.3.0", one, self.info("1.3.0", v1_3_0=1, v1_2_0=1)),
            ("Adds docs/1.3.0-1", one, self.info("1.3.0", v1_3_0=1, v1_2_0=1)),
            ("are not those of the live site", one, self.info("1.3.0", "j", v1_3_0=1, v1_2_0=1)),  # said with other changes too
            ("Takes 1.2.0 off the site", one, self.info("1.3.0", v1_3_0=1)),
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, "\n".join(deploy_site.changes(live, now)))


class RedirectPage(unittest.TestCase):
    def test_an_address_cannot_end_the_script_or_the_attribute(self):
        page = site_common.redirect_page('/a"></script><b>')
        self.assertEqual((page.count("</script>"), page.count("<b>")), (1, 0))
        self.assertIn("location.replace(\"/a\\\">\\u003c/script>\\u003cb>\"", page)


class Confirm(World):
    def confirm(self, inputs):
        return deploy_site.main(["confirm", "--root", str(self.root), "--inputs", inputs])

    def test_main_must_not_have_moved(self):
        inputs = deploy_site.inputs_hash(self.root)
        self.assertEqual(self.confirm(inputs), 0)
        (self.root / "README.md").write_text("another change on main does not matter")
        self.assertEqual(self.confirm(inputs), 0)
        self.manifest(versions=[self.published("1.2.0")])
        self.assertEqual(self.confirm(inputs), 1)


if __name__ == "__main__":
    unittest.main()
