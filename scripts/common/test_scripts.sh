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
# The files run side by side, NTK_TEST_JOBS at a time (default: half of the processors, 2 to 6), and each line is
# printed when its file ends. The longest file alone takes about 4 minutes.
#
# The exit status is 1 when any file fails. These are tests of the scripts, not of the product.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
if [[ $# -eq 0 ]]; then
  set -- android ios mac windows common website
fi

jobs="${NTK_TEST_JOBS:-}"
if [[ -z "${jobs}" ]]; then
  processors="$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)"
  jobs=$((processors / 2))
  if [[ ${jobs} -lt 2 ]]; then jobs=2; fi
  if [[ ${jobs} -gt 6 ]]; then jobs=6; fi
fi
if [[ ! "${jobs}" =~ ^[1-9][0-9]*$ ]]; then
  echo "NTK_TEST_JOBS must be a number from 1, not ${jobs}" >&2
  exit 2
fi

files=()
seen=$'\n'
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
    # A file named twice (`mac mac/test_mac_ui_runner`) runs once: its two runs would share one mark.
    if [[ "${seen}" == *$'\n'"${file}"$'\n'* ]]; then continue; fi
    seen="${seen}${file}"$'\n'
    files+=("${os_name}" "${file}")
  done
done
total_files=$((${#files[@]} / 2))

# One file: its line, and a mark in the results folder. A file without a mark did not end, and counts as failed.
# So does a run of no test: that is what discovery says, with success, of a file that went away while it waited.
results="$(mktemp -d)"
trap 'rm -rf "${results}"' EXIT
run_one='
  name="$2/tests/$(basename "$3")"
  folder="$(dirname "$3")"
  mark="$1/$2.$(basename "$3")"
  if summary="$(python3 -m unittest discover -s "${folder}" -t "${folder}" -p "$(basename "$3")" 2>&1)" \
      && grep -qE "^Ran [1-9][0-9]* tests? in " <<< "${summary}"; then
    text="OK    ${name}: $(grep -E "^Ran " <<< "${summary}" | tail -1)"
    echo passed > "${mark}"
  else
    text="FAIL  ${name}
$(tail -40 <<< "${summary}" | sed "s/^/      /")"
    echo failed > "${mark}"
  fi
  printf "%s\n" "${text}"
'
printf '%s\0' "${files[@]}" | xargs -0 -n 2 -P "${jobs}" bash -c "${run_one}" run_one "${results}" || true

failed=()
index=0
while [[ ${index} -lt ${#files[@]} ]]; do
  os_name="${files[index]}"
  base="$(basename "${files[index + 1]}")"
  if [[ "$(cat "${results}/${os_name}.${base}" 2>/dev/null || true)" != passed ]]; then
    failed+=("${os_name}/tests/${base}")
  fi
  index=$((index + 2))
done

echo
if [[ ${#failed[@]} -gt 0 ]]; then
  echo "${#failed[@]} of ${total_files} files failed: ${failed[*]}"
  exit 1
fi
echo "all ${total_files} files passed"
