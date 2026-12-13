#!/usr/bin/env python3
"""Say whether a docs tag may be built, and attach what was built to the tag's release (stage 2 design v2, 5.1).

  plan (--tag <tag> | --rehearsal | --pull-request)
                       The tag is docs/<version>-<revision>, website/release.json documents that version and the
                       product tag <version> is in its history. The first revision of a version to be published is on
                       main, and nothing the API reference is made from (`inputs` of api-roots.json) has changed since
                       the product's tag. A later one follows the newest published one and changes nothing but
                       REVISION_MAY_CHANGE. Writes tag, version, revision, commit, earlier (the published docs tag
                       before it, or nothing) and api ("make", or "earlier" to take that tag's) to GITHUB_OUTPUT.
                       --rehearsal asks the same of the commit checked out, for the tag that would come next.
                       --pull-request asks nothing: it names a version that is put together and thrown away.
  publish --tag <tag> --commit <sha> --built <folder>
                       The folder holds what assemble_version.py wrote, and nothing else: the version's archive and,
                       when its API reference was made for it, DocC's own output. All of it is checked against the
                       version's records. Draft release -> attach -> download again and compare -> publish, never
                       marked "Latest".
  rehearse --tag <tag> --commit <sha> --built <folder> --name <draft's name>
                       The same up to the comparison, on a draft of its own that is deleted at the end. Nothing is
                       published and no tag is made.

A published documentation release is never changed. What `publish` finds decides what it does: a draft from the
same commit is filled again; a draft from another commit stops; a release already published from the same commit
is a success; one from another commit stops. Needs the history (a blobless clone is enough) for plan, and `gh`
with write access for the rest.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_archive  # noqa: E402
import site_gh  # noqa: E402
from site_common import (DOCS_TAG, REPOSITORY, VERSION, WEBSITE, WITHDRAWN, Stop, api_roots, asset_name, docc_name,  # noqa: E402
                         parse_docs_tag, read_json, sha256_file)

# A documentation revision corrects the pages; it may also renew the tools that build and check them.
REVISION_MAY_CHANGE = ("website/", "scripts/", ".github/workflows/site-", "agent-rules/", "artifact/")
REHEARSAL = "docs-rehearsal-"


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)


def commit_of(root: Path, tag: str) -> str:
    result = git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}")
    if result.returncode:
        raise Stop(f"there is no tag {tag} here")
    return result.stdout.strip()


def follows(root: Path, earlier: str, later: str) -> bool:
    result = git(root, "merge-base", "--is-ancestor", earlier, later)
    if result.returncode > 1:
        raise Stop(f"cannot compare {earlier} with {later}: {result.stderr.strip()}")
    return result.returncode == 0


def changed_files(root: Path, earlier: str, later: str) -> list[str]:
    """Every path that differs, a moved file under both its names."""
    result = git(root, "diff", "--name-only", "--no-renames", "-z", earlier, later)
    if result.returncode:
        raise Stop(f"cannot tell what changed since {earlier}: {result.stderr.strip()}")
    return [name for name in result.stdout.split("\0") if name]


def documented_version(root: Path) -> str:
    values = read_json(root / "website/release.json")
    version = values.get("release") if isinstance(values, dict) else None
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise Stop(f"website/release.json has no version: {version!r}")
    return version


def revisions(root: Path, version: str) -> list[int]:
    """The numbers of the version's docs tags. Another kind of tag under docs/ is not one of them."""
    tags = git(root, "tag", "--list", f"docs/{version}-*").stdout.split()
    return sorted(int(m.group(2)) for m in map(DOCS_TAG.fullmatch, tags) if m and m.group(1) == version)


def published_revisions(root: Path, version: str) -> list[int]:
    """Those whose release is published. A number whose build failed before publishing has a tag and no release."""
    releases = ((n, site_gh.release(f"docs/{version}-{n}")) for n in revisions(root, version))
    return [n for n, release in releases if release and not release["isDraft"]]


def next_tag(root: Path) -> str:
    """The docs tag a push would use next for the version that website/release.json documents."""
    version = documented_version(root)
    return f"docs/{version}-{max(revisions(root, version), default=0) + 1}"


def pull_request(root: Path) -> dict:
    version = documented_version(root)
    commit = git(root, "rev-parse", "HEAD").stdout.strip()
    return {"tag": f"docs/{version}-1", "version": version, "revision": 1, "earlier": "", "commit": commit, "api": "make"}


def plan(root: Path, tag: str, rehearsal: bool = False, main: str = "refs/remotes/origin/main") -> dict:
    """Everything a docs tag must be. A rehearsal asks the same of the commit that is checked out, before the tag
    exists."""
    version, revision = parse_docs_tag(tag)
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    commit = head if rehearsal else commit_of(root, tag)
    documented = documented_version(root)
    if documented != version:
        raise Stop(f"website/release.json documents {documented}, the tag is {tag}")
    if head != commit:
        raise Stop(f"the checkout is not at the tag {tag}")
    if not follows(root, commit_of(root, version), commit):
        raise Stop(f"{tag} does not contain the product's tag {version}")
    published = published_revisions(root, version)
    if published and published[-1] > revision:
        raise Stop(f"{tag}: docs/{version}-{published[-1]} is published already, use the number after it")
    before = [n for n in published if n < revision]
    earlier = f"docs/{version}-{before[-1]}" if before else ""
    if not earlier:
        # Nothing of this version is published yet, whatever the number: an earlier number may have failed.
        if not follows(root, commit, main):
            raise Stop(f"{tag} is not on main: the first published revision documents what main released")
        inputs = tuple(i for r in api_roots(root / "website") for i in r["make"]["inputs"])
        moved = [name for name in changed_files(root, version, commit) if name.startswith(inputs)]
        if moved:
            raise Stop(f"{tag} would not document the product {version}: the API reference is made from {moved[:5]}, changed since")
    else:
        if not follows(root, earlier, commit):
            raise Stop(f"{tag} does not follow {earlier}: cut the branch from that tag")
        outside = [name for name in changed_files(root, earlier, commit) if not name.startswith(REVISION_MAY_CHANGE)]
        if outside:
            raise Stop(f"{tag} changes more than the documentation since {earlier}: {outside[:5]}")
    return {"tag": tag, "version": version, "revision": revision, "earlier": earlier, "commit": commit,
            "api": "earlier" if earlier else "make"}


def notes(version: str, revision: int, commit: str) -> str:
    return f"""The documentation site of native-toolkit {version}, revision {revision}: one version as it is put on
https://kimjh4941.github.io/native-toolkit/{version}/ . This is not a release of the toolkit; the toolkit is at
https://github.com/{REPOSITORY}/releases/tag/{version} .

To read it offline, unpack `{asset_name(version, revision)}`, run `python3 -m http.server` in the folder that now
holds `native-toolkit/`, and open http://localhost:8000/native-toolkit/{version}/ . `{docc_name(version, revision)}`, if it is
here, is the Swift API reference as DocC made it, for putting it at another address.

{commit_line(commit)}
"""


def commit_line(commit: str) -> str:
    return f"Built from commit {commit}"


def check_assets(tag: str, files: dict[str, str]) -> None:
    """The release has exactly these files ({name: SHA-256})."""
    release = site_gh.release(tag)
    if release is None:
        raise Stop(f"the release {tag} is gone")
    for name, sha256 in files.items():
        site_gh.check_digest(release, name, sha256)
    other = sorted(a["name"] for a in release["assets"] if a["name"] not in files)
    if other:
        raise Stop(f"the release {tag} has other files too: {other}")


def fill_draft(tag: str, files: list[Path]) -> None:
    """Attach the files to a draft, take them back from GitHub and compare."""
    for file in files:
        site_gh.must("release", "upload", tag, str(file), "--repo", REPOSITORY, "--clobber")
        with tempfile.TemporaryDirectory() as directory:
            if sha256_file(site_gh.download(tag, file.name, Path(directory))) != sha256_file(file):
                raise Stop(f"{file.name} came back from GitHub different")
    check_assets(tag, {file.name: sha256_file(file) for file in files})


def create_draft(tag: str, title: str, text: str, *more: str) -> None:
    with tempfile.TemporaryDirectory() as directory:
        body = Path(directory) / "notes.md"
        body.write_text(text, encoding="utf-8")
        site_gh.must("release", "create", tag, "--repo", REPOSITORY, "--draft", "--latest=false",
                     "--title", title, "--notes-file", str(body), *more)


def assets_of(tag: str, archive: Path, commit: str) -> dict[str, str]:
    """{name: SHA-256} of what the release of this archive has to hold, by the archive's own record."""
    version, revision = parse_docs_tag(tag)
    info = site_archive.read_info(archive, version)
    site_archive.check_info(info, version, revision, commit)
    files = {archive.name: sha256_file(archive)}
    api = info.get("api_build") or {}
    if api.get("tag") == tag:
        files[docc_name(version, revision)] = api["docc"]["sha256"]
    return files


def check_built(built: Path, tag: str, commit: str) -> list[Path]:
    """What was built, checked down to each file before anything is made public. It comes from a job that ran the
    code of the tag's commit, so it is data here: read, and never run."""
    version, revision = parse_docs_tag(tag)
    archive = built / asset_name(version, revision)
    if not archive.is_file():
        raise Stop(f"what was built for {tag} has no {archive.name}")
    expected = assets_of(tag, archive, commit)
    present = {p.name for p in built.iterdir()}
    if present != set(expected):
        raise Stop(f"what was built for {tag} is {sorted(present)}, its record asks for {sorted(expected)}")
    for name, sha256 in expected.items():
        if sha256_file(built / name) != sha256:
            raise Stop(f"{name} is not the file the record of {archive.name} names")
    with tempfile.TemporaryDirectory() as directory:
        site_archive.unpack(archive, version, Path(directory))
    return [built / name for name in expected]


def publish(tag: str, commit: str, built: Path) -> str:
    files = check_built(built, tag, commit)
    archive = files[0]
    version, revision = parse_docs_tag(tag)
    if site_gh.tag_commit(tag) != commit:
        raise Stop(f"the tag {tag} on GitHub is not at {commit}")
    release = site_gh.release(tag)
    if release and release["name"].startswith(WITHDRAWN):
        raise Stop(f"the release {tag} is withdrawn: use the next number")
    if release and not release["isDraft"]:
        with tempfile.TemporaryDirectory() as directory:
            check_assets(tag, assets_of(tag, site_gh.download(tag, archive.name, Path(directory)), commit))
        return f"{tag} is already published from this commit; nothing changed"
    if release and commit_line(commit) not in release["body"]:
        raise Stop(f"there is a draft {tag} from another commit, or its notes were edited (no line {commit_line(commit)!r}): "
                   "look at it, and delete it by hand if it is stale")
    if not release:
        create_draft(tag, f"Docs {version} (revision {revision})", notes(version, revision, commit), "--verify-tag")
    fill_draft(tag, files)
    # --latest=false again: publishing is when GitHub decides which release is the latest one.
    site_gh.must("release", "edit", tag, "--repo", REPOSITORY, "--draft=false", "--latest=false")
    release = site_gh.release(tag)
    if not release or release["isDraft"]:
        raise Stop(f"{tag} does not read as published")
    check_assets(tag, {file.name: sha256_file(file) for file in files})
    return f"published {tag}"


def rehearse(name: str, tag: str, commit: str, built: Path) -> str:
    files = check_built(built, tag, commit)
    if not name.startswith(REHEARSAL):
        raise Stop(f"a rehearsal's draft is named {REHEARSAL}…, not {name}")
    if site_gh.release(name):
        raise Stop(f"there is already a release {name}")
    create_draft(name, "Rehearsal (a draft that deletes itself)", commit_line(commit))
    try:
        fill_draft(name, files)
    finally:
        left = site_gh.release(name)
        if left and left["isDraft"]:
            site_gh.must("release", "delete", name, "--repo", REPOSITORY, "--yes")
    if site_gh.release(name):
        raise Stop(f"the rehearsal's draft {name} is still there")
    return "rehearsed: attached, downloaded, compared and deleted a draft; nothing was published"


def output(values: dict) -> None:
    lines = [f"{key}={value}" for key, value in values.items()]
    print("\n".join(lines))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Plan and publish the release of a docs tag.")
    commands = ap.add_subparsers(dest="command", required=True)
    which = commands.add_parser("plan").add_mutually_exclusive_group(required=True)
    which.add_argument("--tag")
    which.add_argument("--rehearsal", action="store_true")
    which.add_argument("--pull-request", action="store_true")
    for name, options in (("publish", ("--tag", "--commit", "--built")),
                          ("rehearse", ("--name", "--tag", "--commit", "--built"))):
        command = commands.add_parser(name)
        for option in options:
            command.add_argument(option, required=True, type=Path if option == "--built" else str)
    args = ap.parse_args(argv)
    try:
        if args.command == "plan":
            root = WEBSITE.parent
            output(pull_request(root) if args.pull_request else plan(root, args.tag or next_tag(root), args.rehearsal))
        elif args.command == "publish":
            print(publish(args.tag, args.commit, args.built))
            print(f"next, on a branch cut from main: python3 -I scripts/site_manifest.py add {args.tag}")
        else:
            print(rehearse(args.name, args.tag, args.commit, args.built))
    except Stop as stop:
        print(f"STOP {stop}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
