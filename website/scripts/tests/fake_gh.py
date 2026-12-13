"""A stand-in for `gh` that keeps releases in a folder, for the self-tests and for a run of the whole pipeline on
this machine. It answers only what site_gh.py and site_release.py ask, and refuses anything else, so that a new
question has to be taught here. Set FAKE_GH to the folder; support.py puts a `gh` that runs this file on PATH.

state.json: {"tags": {tag: commit}, "releases": {tag: {"draft", "name", "body", "latest"}}}; an asset is the file
assets/<tag with / as _>/<name>. "answers": {asset: {...}} makes GitHub say something else about an asset. A published release refuses new or other assets, as an immutable one does.
"""
import fnmatch
import hashlib
import json
import os
import pathlib
import shutil
import sys
from urllib.parse import unquote

HOME = pathlib.Path(os.environ["FAKE_GH"])
STATE = HOME / "state.json"


def fail(text, code=1):
    print(text, file=sys.stderr)
    sys.exit(code)


def folder(tag):
    return HOME / "assets" / tag.replace("/", "_")


def options(args, flags):
    """({name: value}, positional) for `--name value` and `--name=value`; flags take no value."""
    named, rest, args = {}, [], list(args)
    while args:
        a = args.pop(0)
        if not a.startswith("--"):
            rest.append(a)
        elif "=" in a:
            key, value = a.split("=", 1)
            named[key] = value
        elif a in flags:
            named[a] = "true"
        else:
            named[a] = args.pop(0)
    return named, rest


def main(argv):
    if os.environ.get("FAKE_GH_DOWN"):
        fail("error connecting to api.github.com")
    state = json.loads(STATE.read_text())
    releases = state["releases"]
    if argv[0] == "api":
        ref = unquote(argv[1].split("/commits/", 1)[1])
        commit = state["tags"].get(ref.removeprefix("refs/tags/"))
        return print(commit) if commit and ref.startswith("refs/tags/") else fail("gh: No commit found (HTTP 422)")
    if argv[0] != "release":
        fail(f"fake gh: {argv}", 2)
    named, rest = options(argv[2:], {"--draft", "--clobber", "--yes", "--verify-tag"})
    if named.pop("--repo", None) != "kimjh4941/native-toolkit":
        fail("fake gh: another repository", 2)
    command, tag = argv[1], rest[0]
    release = releases.get(tag)
    if command == "create":
        if release:
            fail("a release with the same tag name already exists")
        if "--verify-tag" in named and tag not in state["tags"]:
            fail(f"tag {tag} doesn't exist in the repo")
        releases[tag] = {"draft": "--draft" in named, "name": named["--title"],
                         "body": pathlib.Path(named["--notes-file"]).read_text(), "latest": named.get("--latest") != "false"}
    elif release is None:
        fail("release not found")
    elif command == "view":
        assets = [{"name": p.name, "state": "uploaded", "digest": "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest(),
                   **state.get("answers", {}).get(p.name, {})} for p in sorted(folder(tag).glob("*"))]
        print(json.dumps({"assets": assets, "body": release["body"], "isDraft": release["draft"], "name": release["name"], "tagName": tag}))
    elif command == "download":
        found = [p for p in folder(tag).glob("*") if fnmatch.fnmatch(p.name, named["--pattern"])]
        if not found:
            fail("no assets match the file pattern")
        for p in found:
            shutil.copy(p, pathlib.Path(named["--dir"]) / p.name)
    elif command == "upload":
        if not release["draft"]:
            fail("HTTP 422: Cannot upload assets to an immutable release.")
        if "--clobber" not in named and (folder(tag) / pathlib.Path(rest[1]).name).exists():
            fail("asset under the same name already exists")
        folder(tag).mkdir(parents=True, exist_ok=True)
        shutil.copy(rest[1], folder(tag))
        if os.environ.get("FAKE_GH_SPOILS_UPLOADS"):
            (folder(tag) / pathlib.Path(rest[1]).name).write_bytes(b"cut")
    elif command == "edit":
        release["draft"] = named.get("--draft", str(release["draft"]).lower()) != "false"
        release["latest"] = named.get("--latest", "true") != "false"
    elif command == "delete":
        del releases[tag]
        shutil.rmtree(folder(tag), ignore_errors=True)
    else:
        fail(f"fake gh: release {command}", 2)
    STATE.write_text(json.dumps(state))


if __name__ == "__main__":
    main(sys.argv[1:])
