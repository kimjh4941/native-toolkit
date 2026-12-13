#!/usr/bin/env bash
set -euo pipefail

# Verify the consistency of the documentation site's source, website/src/content/docs/.
# The checks are in verify_manual.py (Python's standard library only, so that they run on Windows too); this
# script picks a Python that works and runs it. Building the site and checking the built pages is separate:
# `npm run check` in website/ (Node; on the Mac and, from stage 2, in GitHub Actions).
#
# Usage:
#   ./scripts/common/verify_manual.sh [--strict] [--quiet]
#
# The version of the artifacts the pages name comes from website/release.json. A frozen manual of an older
# version (manual/<version>/, or the site source of an older tag) is checked by the scripts of its own tag, as the
# workflow of that tag says (agent-rules/workflows/verify-manual/workflow.md; their place and arguments differ).
#
# Exit codes:
#   0  no blocking failure (warnings may still be present)
#   1  at least one blocking failure
#   2  bad usage / missing input
#
# Known-intentional exceptions for the sample conformance check live in:
#   agent-rules/workflows/verify-manual/SAMPLE_CONFORMANCE_IGNORE.txt

usage() {
  cat <<'USAGE'
Usage:
  ./scripts/common/verify_manual.sh [--strict] [--quiet]

  --strict    Treat warnings as blocking too.
  --quiet     Print the summary only; suppress per-finding detail.

Checks website/src/content/docs/ against website/release.json and dist/<release>/.
USAGE
}

for arg in "$@"; do
  case $arg in
    -h|--help) usage; exit 0 ;;
    --strict|--quiet) ;;
    [0-9]*.[0-9]*.[0-9]*)
      echo "error: the <version> argument is gone: the source is website/src/content/docs/ and the version comes from website/release.json." >&2
      echo "       To check a frozen manual/<version>/, run the verify_manual.sh of that version's tag." >&2
      exit 2 ;;
    *) echo "error: unknown option: $arg" >&2; usage >&2; exit 2 ;;
  esac
done

REPO_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)

# Pick an interpreter that actually runs. On Windows "python3" often resolves to the Microsoft Store alias,
# which prints a line and exits 49 without running the code, so the verification would pass having checked
# nothing.
pick_python() {
  local candidate
  for candidate in python3 python py; do
    if command -v "$candidate" >/dev/null 2>&1 &&
       "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

if ! PYTHON=$(pick_python); then
  echo "error: no working python 3.10+ found (tried python3, python, py)" >&2
  exit 2
fi

# PYTHONUTF8=1 because the pages are UTF-8 while Windows still defaults to the ANSI code page.
PYTHONUTF8=1 exec "$PYTHON" -I "$REPO_ROOT/scripts/common/verify_manual.py" "$@"
