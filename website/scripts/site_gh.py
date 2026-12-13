"""The few questions the publishing tools ask GitHub, all through the `gh` command. GitHub's answer "there is no
such release" is told apart from every other failure: a tool must never take an outage for an absence."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from urllib.parse import quote

from site_common import REPOSITORY, Stop

FIELDS = "assets,body,isDraft,name,tagName"


def run(*args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["gh", *args], capture_output=True, text=True)
    except OSError as error:
        raise Stop(f"cannot run gh: {error}") from error


def must(*args: str) -> str:
    result = run(*args)
    if result.returncode:
        raise Stop(f"gh {' '.join(args[:3])} failed: {result.stderr.strip()}")
    return result.stdout


def release(tag: str) -> dict | None:
    """The release of a tag, drafts included (seeing a draft needs write access), or None."""
    result = run("release", "view", tag, "--repo", REPOSITORY, "--json", FIELDS)
    if result.returncode == 0:
        return json.loads(result.stdout)
    if "release not found" in result.stderr:
        return None
    raise Stop(f"cannot ask GitHub for the release {tag}: {result.stderr.strip()}")


def download(tag: str, asset: str, folder: Path) -> Path:
    result = run("release", "download", tag, "--repo", REPOSITORY, "--pattern", asset, "--dir", str(folder))
    path = folder / asset
    if result.returncode or not path.is_file():
        raise Stop(f"cannot download {asset} of the release {tag}: {result.stderr.strip() or 'no such file there'}")
    return path


def check_digest(release: dict, asset: str, sha256: str) -> None:
    """The release has the asset, whole, and GitHub's own digest of it is sha256."""
    found = [a for a in release["assets"] if a["name"] == asset]
    if not found:
        raise Stop(f"the release {release['tagName']} has no {asset}")
    if found[0].get("state") != "uploaded":
        raise Stop(f"{asset} of the release {release['tagName']} is not uploaded whole ({found[0].get('state')})")
    digest = found[0].get("digest")
    if digest != f"sha256:{sha256}":
        raise Stop(f"GitHub says {asset} of the release {release['tagName']} is {digest}, expected sha256:{sha256}")


def tag_commit(tag: str) -> str:
    # The full refs/tags/ form: the shorter tags/ is not found for a tag with a slash in it.
    return must("api", f"repos/{REPOSITORY}/commits/{quote(f'refs/tags/{tag}', safe='')}", "--jq", ".sha").strip()
