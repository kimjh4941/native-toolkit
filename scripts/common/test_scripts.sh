#!/usr/bin/env bash
set -euo pipefail
# Run the self-tests of the scripts (scripts/<os>/tests/, and website/scripts/tests/ as "website"), each test file in a process of its own.
#
# Usage:
#   ./scripts/common/test_scripts.sh [<os>[/<test file>]...]
#     <os>: android, ios, mac, windows, common, website (default: all); a test file is named without .py, as
#     common/test_spec_pages
#
# One process per file, not one `unittest discover` for everything: test_mac_ui_runner.py replaces
# subprocess.Popen when it is imported (so that no self-test reaches the VM or this Mac), and in a shared
# process that guard would stop every other self-test that runs a checker as a subprocess.
#
# The exit status is 1 when any file fails. These are tests of the scripts, not of the product.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
if [[ $# -eq 0 ]]; then
  set -- android ios mac windows common website
fi

failed=()
total_files=0
for wanted in "$@"; do
  os_name="${wanted%%/*}"
  pattern="test_*"
  if [[ "${wanted}" == */* ]]; then
    pattern="${wanted#*/}"
  fi
  folder="${ROOT_DIR}/scripts/${os_name}/tests"
  if [[ "${os_name}" == website ]]; then
    folder="${ROOT_DIR}/website/scripts/tests"
  fi
  if [[ ! -d "${folder}" ]]; then
    echo "no self-tests in ${folder}" >&2
    exit 2
  fi
  for file in "${folder}"/${pattern}.py; do
    if [[ ! -f "${file}" ]]; then
      echo "no self-test ${file}" >&2
      exit 2
    fi
    total_files=$((total_files + 1))
    name="${os_name}/tests/$(basename "${file}")"
    if summary="$(python3 -m unittest discover -s "${folder}" -t "${folder}" -p "$(basename "${file}")" 2>&1)"; then
      echo "OK    ${name}: $(grep -E '^Ran ' <<< "${summary}" | tail -1)"
    else
      echo "FAIL  ${name}"
      echo "${summary}" | tail -40 | sed 's/^/      /'
      failed+=("${name}")
    fi
  done
done

echo
if [[ ${#failed[@]} -gt 0 ]]; then
  echo "${#failed[@]} of ${total_files} files failed: ${failed[*]}"
  exit 1
fi
echo "all ${total_files} files passed"
