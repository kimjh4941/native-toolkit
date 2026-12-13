#!/usr/bin/env python3
"""Say whether a docs tag may be built, and attach what was built to the tag's release (stage 2 design v2, 5.1).

  plan (--tag <tag> | --rehearsal)
                       The tag is docs/<version>-<revision>, website/release.json documents that version and the
                       product tag <version> is in its history. The first revision of a version to be published is on
                       main. A later one follows the newest published one and changes nothing but
                       REVISION_MAY_CHANGE. Writes tag, version, revision, commit and earlier (the published docs tag
                       before it, or nothing) to GITHUB_OUTPUT. --rehearsal asks the same of the commit checked out,
                       for the tag that would come next.
  publish --tag <tag> --commit <sha> --archive <file>
                       Draft release -> attach -> download again and compare -> publish, never marked "Latest".
  rehearse --tag <tag> --commit <sha> --archive <file> --name <draft's name>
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
from site_common import DOCS_TAG, REPOSITORY, VERSION, WEBSITE, WITHDRAWN, Stop, asset_name, parse_docs_tag, read_json, sha256_file  # noqa: E402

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
    else:
        if not follows(root, earlier, commit):
            raise Stop(f"{tag} does not follow {earlier}: cut the branch from that tag")
        outside = [name for name in changed_files(root, earlier, commit) if not name.startswith(REVISION_MAY_CHANGE)]
        if outside:
            raise Stop(f"{tag} changes more than the documentation since {earlier}: {outside[:5]}")
    return {"tag": tag, "version": version, "revision": revision, "earlier": earlier, "commit": commit}


def notes(version: str, revision: int, commit: str) -> str:
    return f"""The documentation site of native-toolkit {version}, revision {revision}: one version as it is put on
https://kimjh4941.github.io/native-toolkit/{version}/ . This is not a release of the toolkit; the toolkit is at
https://github.com/{REPOSITORY}/releases/tag/{version} .

To read it offline, unpack `{asset_name(version, revision)}`, run `python3 -m http.server` in the folder that now
holds `native-toolkit/`, and open http://localhost:8000/native-toolkit/{version}/ .

{commit_line(commit)}
"""


def commit_line(commit: str) -> str:
    return f"Built from commit {commit}"


def fill_draft(tag: str, archive: Path) -> None:
    """Attach the archive to a draft, take it back from GitHub and compare."""
    site_gh.must("release", "upload", tag, str(archive), "--repo", REPOSITORY, "--clobber")
    sha256 = sha256_file(archive)
    with tempfile.TemporaryDirectory() as directory:
        back = site_gh.download(tag, archive.name, Path(directory))
        if sha256_file(back) != sha256:
            raise Stop(f"{archive.name} came back from GitHub different")
    release = site_gh.release(tag)
    if release is None:
        raise Stop(f"the draft {tag} is gone")
    site_gh.check_digest(release, archive.name, sha256)
    if [a["name"] for a in release["assets"]] != [archive.name]:
        raise Stop(f"the draft {tag} has other files too: {[a['name'] for a in release['assets']]}")


def create_draft(tag: str, title: str, text: str, *more: str) -> None:
    with tempfile.TemporaryDirectory() as directory:
        body = Path(directory) / "notes.md"
        body.write_text(text, encoding="utf-8")
        site_gh.must("release", "create", tag, "--repo", REPOSITORY, "--draft", "--latest=false",
                     "--title", title, "--notes-file", str(body), *more)


def check_archive(archive: Path, tag: str, commit: str) -> tuple[str, int]:
    version, revision = parse_docs_tag(tag)
    if archive.name != asset_name(version, revision):
        raise Stop(f"the archive of {tag} is {asset_name(version, revision)}, not {archive.name}")
    site_archive.check_info(site_archive.read_info(archive, version), version, revision, commit)
    return version, revision


def publish(tag: str, commit: str, archive: Path) -> str:
    version, revision = check_archive(archive, tag, commit)
    if site_gh.tag_commit(tag) != commit:
        raise Stop(f"the tag {tag} on GitHub is not at {commit}")
    release = site_gh.release(tag)
    if release and release["name"].startswith(WITHDRAWN):
        raise Stop(f"the release {tag} is withdrawn: use the next number")
    if release and not release["isDraft"]:
        with tempfile.TemporaryDirectory() as directory:
            there = site_gh.download(tag, archive.name, Path(directory))
            site_archive.check_info(site_archive.read_info(there, version), version, revision, commit)
            site_gh.check_digest(release, archive.name, sha256_file(there))
        return f"{tag} is already published from this commit; nothing changed"
    if release and commit_line(commit) not in release["body"]:
        raise Stop(f"there is a draft {tag} from another commit, or its notes were edited (no line {commit_line(commit)!r}): "
                   "look at it, and delete it by hand if it is stale")
    if not release:
        create_draft(tag, f"Docs {version} (revision {revision})", notes(version, revision, commit), "--verify-tag")
    fill_draft(tag, archive)
    # --latest=false again: publishing is when GitHub decides which release is the latest one.
    site_gh.must("release", "edit", tag, "--repo", REPOSITORY, "--draft=false", "--latest=false")
    release = site_gh.release(tag)
    if not release or release["isDraft"]:
        raise Stop(f"{tag} does not read as published")
    site_gh.check_digest(release, archive.name, sha256_file(archive))
    return f"published {tag}"


def rehearse(name: str, tag: str, commit: str, archive: Path) -> str:
    check_archive(archive, tag, commit)
    if not name.startswith(REHEARSAL):
        raise Stop(f"a rehearsal's draft is named {REHEARSAL}…, not {name}")
    if site_gh.release(name):
        raise Stop(f"there is already a release {name}")
    create_draft(name, "Rehearsal (a draft that deletes itself)", commit_line(commit))
    try:
        fill_draft(name, archive)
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
    for name, options in (("publish", ("--tag", "--commit", "--archive")),
                          ("rehearse", ("--name", "--tag", "--commit", "--archive"))):
        command = commands.add_parser(name)
        for option in options:
            command.add_argument(option, required=True, type=Path if option == "--archive" else str)
    args = ap.parse_args(argv)
    try:
        if args.command == "plan":
            root = WEBSITE.parent
            output(plan(root, args.tag or next_tag(root), args.rehearsal))
        elif args.command == "publish":
            print(publish(args.tag, args.commit, args.archive))
            print(f"next, on a branch cut from main: python3 -I scripts/site_manifest.py add {args.tag}")
        else:
            print(rehearse(args.name, args.tag, args.commit, args.archive))
    except Stop as stop:
        print(f"STOP {stop}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
