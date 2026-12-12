#!/usr/bin/env bash
# Stage 0 prototype: put one built version together (site + 7 API reference trees) and pack it.
#
# Usage: assemble_version.sh <version> <site dist> <api source> <out dir>
#   <api source> holds android/ ios/ mac/ windows/ as committed in docs/<version>/ (plan v3, 4.3).
# Output: <out dir>/<version>/ (the tree), <out dir>/site-<version>.tar.gz, and build-info.json inside the tree.
set -euo pipefail

version=$1
site_dist=$2
api_src=$3
out=$4
base="/native-toolkit/${version}"
tree="${out}/${version}"

rm -rf "$tree"
mkdir -p "$tree"
cp -R "$site_dist"/. "$tree"/

copy_api() {
  local from=$1 to=$2
  if [ ! -d "${api_src}/${from}" ]; then
    echo "missing API output: ${api_src}/${from}" >&2
    exit 1
  fi
  mkdir -p "${tree}/api/${to}"
  cp -R "${api_src}/${from}"/. "${tree}/api/${to}"/
}

copy_api android/android_library android/kotlin
copy_api android/android_library_capi android/c
copy_api ios/IosLibrary ios/swift
copy_api ios/IosLibraryCApi ios/c
copy_api mac/MacLibrary mac/swift
copy_api mac/MacLibraryCApi mac/c
copy_api windows/WindowsLibrary windows/cpp

# The committed DocC output was transformed with a hosting base path of /IosLibrary/ and /MacLibrary/.
# Only the HTML files carry it (baseUrl and the asset links); the JSON files hold doc:// identifiers.
rewrite_docc() {
  local dir=$1 old=$2 new=$3
  find "${tree}/api/${dir}" -name '*.html' -print0 | xargs -0 perl -pi -e "s#\"/${old}/#\"${new}/#g"
  if grep -rl --include='*.html' "\"/${old}/" "${tree}/api/${dir}" >/dev/null; then
    echo "DocC base path still present in ${dir}" >&2
    exit 1
  fi
}
rewrite_docc ios/swift IosLibrary "${base}/api/ios/swift"
rewrite_docc mac/swift MacLibrary "${base}/api/mac/swift"

# Build record (plan v3, 4.2 item 1).
python3 - "$tree" "$version" <<'PY'
import hashlib, json, os, subprocess, sys
from pathlib import Path
tree, version = Path(sys.argv[1]), sys.argv[2]
files = {}
for p in sorted(tree.rglob("*")):
    if p.is_file():
        files[str(p.relative_to(tree))] = hashlib.sha256(p.read_bytes()).hexdigest()
def git(*a):
    try:
        return subprocess.check_output(["git", *a], text=True).strip()
    except Exception:
        return None
info = {
    "version": version,
    "source_commit": git("rev-parse", "HEAD"),
    "api_source": f"docs/{version}/ as committed (tag {version})",
    "node": subprocess.check_output(["node", "-v"], text=True).strip(),
    "runner": os.environ.get("ImageOS"),
    "file_count": len(files),
    "files_sha256": hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest(),
}
(tree / "build-info.json").write_text(json.dumps(info, indent=1) + "\n")
(tree / "build-files.json").write_text(json.dumps(files, indent=0, sort_keys=True) + "\n")
print(json.dumps(info, indent=1))
PY

tar -C "$out" -czf "${out}/site-${version}.tar.gz" "$version"
du -sh "$tree" "${out}/site-${version}.tar.gz"
find "$tree" -type f | wc -l | xargs echo "files:"
shasum -a 256 "${out}/site-${version}.tar.gz"
