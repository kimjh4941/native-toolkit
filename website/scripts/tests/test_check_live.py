"""Tests for check_live.py over a site that deploy_site.py gathered, served on this machine.
Run: python3 -m unittest discover -b -s website/scripts/tests"""
import functools
import http.server
import pathlib
import shutil
import threading
import unittest.mock

from support import World
import check_live
import deploy_site
import site_common


class Pages(http.server.SimpleHTTPRequestHandler):
    """As GitHub Pages: the site is under /native-toolkit/, and 404.html answers what is missing."""

    def translate_path(self, path):
        return super().translate_path(path.removeprefix("/native-toolkit"))

    def send_error(self, code, message=None, explain=None):
        body = pathlib.Path(self.directory, "404.html").read_bytes()
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def list_directory(self, path):  # Pages shows no folder listings
        self.send_error(404)

    def log_message(self, *args):
        pass


def serve(folder):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Pages, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class CheckLive(World):
    def setUp(self):
        super().setUp()
        self.environment(GITHUB_RUN_ID="7", GITHUB_RUN_ATTEMPT="2")
        self.manifest(versions=[self.published("1.2.0"), self.published("1.3.0")])
        self.site = self.tmp / "site"
        deploy_site.gather(self.root, self.site, "http://127.0.0.1:9/none")
        self.server = serve(self.site)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def check(self, *args):
        live = check_live.Live(f"http://127.0.0.1:{self.server.server_port}")
        return check_live.main(["--base", live.base, *args])

    def test_the_site_passes(self):
        self.assertEqual(self.check(), 0)
        self.assertEqual(self.check("--run", "7", "--attempt", "2"), 0)

    def test_the_site_of_another_run_fails(self):
        self.assertEqual(self.check("--run", "7", "--attempt", "3"), 1)

    def test_what_is_missing_fails(self):
        for name in ("index.html", "404.html", "latest/index.html", "1.3.0/index.html", "1.2.0/ja/index.html", "1.3.0/image.webp",
                     "1.3.0/pagefind/pagefind.js", "1.2.0/api/x/c/deep.html", "1.3.0/api/x/swift/documentation/x/index.html", "1.3.0/api/x/swift/data/x.json", "1.3.0/build-info.json"):
            with self.subTest(name=name):
                path, kept = self.site / name, self.tmp / "kept"
                shutil.move(path, kept)
                if name == "404.html":
                    path.write_text("something else")
                self.assertEqual(self.check(), 1)
                shutil.move(kept, path)
        self.assertEqual(self.check(), 0)

    def break_page(self, name, old, new):
        path = self.site / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def fails(self, reason):
        code, said = self.said(self.check)
        self.assertEqual(code, 1)
        self.assertIn(reason, said)

    def test_an_older_version_without_its_notice_fails(self):
        # every page links the list of versions in its sidebar, which must not pass for the notice
        self.break_page("1.2.0/index.html", "<main>", '<a href="/native-toolkit/">All versions</a><main>')
        self.break_page("1.2.0/index.html", site_common.NOTICE_OPEN, site_common.NOTICE_OPEN.replace("pagefind-ignore", "x"))
        self.fails("no notice that 1.3.0 is the latest version")

    def test_a_notice_that_leads_nowhere_fails(self):
        self.break_page("1.2.0/index.html", 'href="/native-toolkit/1.3.0/"', 'href="/native-toolkit/1.2.0/"')
        self.fails("its notice leads nowhere")

    def test_the_latest_version_with_a_notice_fails(self):
        self.break_page("1.3.0/index.html", site_common.NOTICE, site_common.NOTICE_OPEN + "</div>")
        self.fails("says that it is an older version")

    def test_a_page_in_another_language_fails(self):
        self.break_page("1.3.0/ja/index.html", '<html lang="ja"', '<html lang="en" data-x="hreflang" hreflang="ja"')
        self.fails("its language is en, not ja")

    def test_a_missing_page_must_answer_404(self):
        with unittest.mock.patch.object(Pages, "send_response", lambda self, code, message=None: super(Pages, self).send_response(200 if code == 404 else code, message)):
            self.fails("a missing page answers 200")

    def test_the_site_of_this_run_is_waited_for(self):
        live = check_live.Live("http://127.0.0.1:9")
        answers = iter([(404, ""), (200, '{"run": "6", "attempt": "1"}'), (200, '{"run": "7", "attempt": "1"}')])
        live.get = lambda path: next(answers)
        with unittest.mock.patch.object(check_live.time, "sleep", lambda seconds: None):
            self.assertEqual(check_live.wait_for(live, "7", "1", 60), {"run": "7", "attempt": "1"})
        self.assertEqual(live.problems, [])

    def test_an_answer_that_is_late_is_waited_for(self):
        live = check_live.Live(f"http://127.0.0.1:{self.server.server_port}")
        answers = iter([(404, ""), (200, "old"), (200, "new")])
        live.get = lambda path: next(answers)
        with unittest.mock.patch.object(check_live.time, "sleep", lambda seconds: None):
            live.deadline = check_live.time.monotonic() + 60
            self.assertEqual(live.opens("/x", check_live.has("new")), "new")
        self.assertEqual(live.problems, [])


if __name__ == "__main__":
    import unittest
    unittest.main()
