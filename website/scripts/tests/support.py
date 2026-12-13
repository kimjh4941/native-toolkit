"""What the self-tests of the publishing tools share: a world with a fake GitHub (fake_gh.py), small versions made
from fixtures/contract-1 and a copy of the files that decide the site."""
import contextlib
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
SCRIPTS = HERE.parent
REPOSITORY_ROOT = SCRIPTS.parents[1]
sys.path.insert(0, str(SCRIPTS))
import assemble_version  # noqa: E402
import deploy_site  # noqa: E402
import site_common  # noqa: E402

FIXTURE = HERE / "fixtures" / "contract-1"
ROOTS = [{"path": "x/c", "kind": "doxygen", "label": "X (C)", "entry": "", "deep": "deep.html"},
         {"path": "x/swift", "kind": "docc", "label": "X (Swift)", "entry": "documentation/x/",
          "deep": "documentation/x/y/index.html", "data": "data/x.json"}]
COMMIT = "a" * 40


class World(unittest.TestCase):
    """A temporary GitHub and a temporary repository root."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="site-tools-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.github = self.tmp / "github"
        (self.github / "assets").mkdir(parents=True)
        self.save({"tags": {}, "releases": {}})
        shim = self.tmp / "bin" / "gh"
        shim.parent.mkdir()
        shim.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{HERE / "fake_gh.py"}" "$@"\n')
        shim.chmod(0o755)
        self.environment(PATH=f"{shim.parent}{os.pathsep}{os.environ['PATH']}", FAKE_GH=str(self.github))
        for name in ("GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY"):
            self.environment(**{name: str(self.tmp / name)})
        self.root = self.tmp / "root"
        for name in deploy_site.INPUTS:
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPOSITORY_ROOT / name, self.root / name)
        self.manifest(versions=[], before_website=["1.0.0"])

    def environment(self, **values):
        for name, value in values.items():
            old = os.environ.get(name)
            self.addCleanup(lambda n=name, o=old: os.environ.pop(n, None) if o is None else os.environ.__setitem__(n, o))
            os.environ[name] = value

    # --- GitHub ---
    def state(self):
        return json.loads((self.github / "state.json").read_text())

    def save(self, state):
        (self.github / "state.json").write_text(json.dumps(state))

    def tag(self, name, commit=COMMIT):
        state = self.state()
        state["tags"][name] = commit
        self.save(state)

    def answer(self, asset, **says):
        """Make GitHub say something else about an asset than what it holds."""
        state = self.state()
        state.setdefault("answers", {})[asset] = says
        self.save(state)

    def title(self, tag, name):
        state = self.state()
        state["releases"][tag]["name"] = name
        self.save(state)

    def asset(self, tag, name):
        return self.github / "assets" / tag.replace("/", "_") / name

    def published(self, version, revision=1, draft=False, commit=COMMIT, **build):
        """Build a small version and publish it; returns its row for versions.json."""
        tag = f"docs/{version}-{revision}"
        archive = self.build(version, revision, commit=commit, **build)
        state = self.state()
        state["tags"][tag] = commit
        state["releases"][tag] = {"draft": draft, "name": f"Docs {version} (revision {revision})",
                                  "body": f"Built from commit {commit}", "latest": False}
        self.save(state)
        self.asset(tag, archive.name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(archive, self.asset(tag, archive.name))
        return {"version": version, "tag": tag, "asset": archive.name, "sha256": site_common.sha256_file(archive)}

    # --- a version ---
    def site(self, version, edit=None):
        """The fixture as the built pages of a version."""
        site = pathlib.Path(tempfile.mkdtemp(dir=self.tmp)) / "dist"
        shutil.copytree(FIXTURE, site)
        for path in site.rglob("*.html"):
            path.write_text(path.read_text(encoding="utf-8").replace("1.2.0", version), encoding="utf-8")
        if edit:
            edit(site)
        return site

    def api(self, edit=None, text="api", version="1.2.0", commit=COMMIT, **info):
        """What build_api.py leaves: its folder."""
        built = pathlib.Path(tempfile.mkdtemp(dir=self.tmp))
        api = built / "api"
        for name in ("x/c/index.html", "x/c/deep.html", "x/swift/index.html", "x/swift/documentation/x/index.html",
                     "x/swift/documentation/x/y/index.html", "x/swift/data/x.json"):
            (api / name).parent.mkdir(parents=True, exist_ok=True)
            (api / name).write_text(text)
        (built / "docc/X.doccarchive/data").mkdir(parents=True)
        (built / "docc/X.doccarchive/data/init(x:).json").write_text(text)
        (built / "api-info.json").write_text(json.dumps({
            "version": version, "commit": commit, "tools": {"doxygen": "1"},
            "public_names": {r["path"]: 1 for r in ROOTS}, "trial": [],
            **{key.removesuffix("_made"): value for key, value in info.items()}}))
        if edit:
            edit(api)
        return built

    def build(self, version, revision=1, commit=COMMIT, edit=None, edit_api=None, api_from=None, roots=ROOTS, **info):
        """The version's archive, in a folder that holds nothing else but the second one."""
        api = {"api_from": api_from} if api_from else {"api": self.api(edit_api, version=version, commit=commit, **info)}
        out = pathlib.Path(tempfile.mkdtemp(dir=self.tmp))
        return assemble_version.assemble(self.site(version, edit), f"docs/{version}-{revision}", commit, out, roots, **api)

    def manifest(self, **change):
        path = self.root / "website/versions.json"
        manifest = {"schema": 1, "keep_on_site": 3, "size_limit_mb": 700, "versions": [], "before_website": [], **change}
        path.write_text(json.dumps(manifest))
        return path

    def said(self, call, *args):
        """(what it returns, what it prints)"""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            return call(*args), out.getvalue()

    def assertStops(self, reason, call, *args, **kwargs):
        with self.assertRaises(site_common.Stop) as caught:
            call(*args, **kwargs)
        self.assertIn(reason, str(caught.exception))
