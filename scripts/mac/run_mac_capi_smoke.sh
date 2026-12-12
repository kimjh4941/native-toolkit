#!/usr/bin/env bash
set -euo pipefail

# Build the smoke of the macOS C ABI (mac/MacLibraryCApiSmoke; C ABI design part 2, 12.4 and 12.5; plan 7)
# against a build of the distributable, and run it in a qualified VM.
#
# Usage:
#   DEVELOPER_DIR=<Xcode>/Contents/Developer ./scripts/mac/run_mac_capi_smoke.sh build --dist <folder> --work <new folder>
#   ./scripts/mac/run_mac_capi_smoke.sh run --work <folder> [--arch arm64|x86_64|both]        (in the VM only)
#   ./scripts/mac/run_mac_capi_smoke.sh panel-share --work <folder> [--variant <name>]         (in the VM only)
#   DEVELOPER_DIR=<Xcode 26.3>/Contents/Developer ./scripts/mac/run_mac_capi_smoke.sh interface --dist <folder> --work <new folder>
#   NTK_SMOKE_SIGN_IDENTITY=<sha1> ./scripts/mac/run_mac_capi_smoke.sh team-sign --work <folder>               (host, once, approved)
#
#   build        on the host, with the Xcode DEVELOPER_DIR names (part 2, 12.5: 26.6, the one that builds
#                the distributable, and 26.3, the lowest a user may have; this script never switches Xcode).
#                --dist is the folder with mac-native-toolkit-<v>.xcframework and mac-native-toolkit-capi-<v>
#                .xcframework (dist/<release>/mac or the --output-dir of build_mac_library_xcframework.sh).
#                --work is a folder that does not exist yet: the smoke's sources and the two xcframeworks are
#                copied there and every variant is built there, ad hoc ("-", no key, no certificate, no team),
#                so the build reaches nothing else of the repository. It runs nothing.
#   run          in a VM that qualifies under agent-rules/device-testing.md, on a --work folder built by "build"
#                and sent with tar over
#                ssh (scp -r would turn the frameworks' links into copies). It shows a window, an alert and
#                writes a named pasteboard of its own; it reads no general pasteboard and sends nothing.
#   panel-share  in the VM, the sandbox step of plan 7 (decisions 8.6): an open panel in which a person (or a
#                UI test) chooses a file, which the smoke reads again later and shares through the picker,
#                which the person closes without choosing a service. Default variant: sandbox.
#   interface    on the host, builds only (part 2, 12.5): the Xcode DEVELOPER_DIR names (26.3) verifies the
#                swiftinterface of the distributable's MacLibrary.framework for arm64 and x86_64, and compiles
#                and links mac/MacLibraryCApiSmoke/InterfaceConsumer/consumer.swift against it. Runs nothing.
#
# The VM gate of run and panel-share (the form of the C ABI test apps' VMGate, and more): kern.hv_vmm_present is 1
# and hw.model is a VirtualMac (facts; this Mac's are 0 and a Mac model), and the runner says so: NTK_HOST=vm, or
# the run marker /private/tmp/ntk-vm-gate that scripts/mac/test_mac.sh writes in the VM (a regular file of this user,
# not a link, 128 bytes at most, its one line "ntk-vm-gate <run id>"). Which VM qualifies (no personal account, no
# shared clipboard or folder, synthetic data only) is not checked here: run and panel-share are run only in a VM
# that passed test_mac.sh's qualification (review v2 of TB-9, B-1). The gate stops a run on this Mac and on a
# machine nobody prepared. "vm-check" runs the gate alone (exit 0 or 96), for the
# self-test; "plan [--arch ...]" prints the order of a run's steps without running anything, for the self-test;
# "entitlement --plist <file> --key <key>" prints how this script reads one entitlement (true, false,
# missing or invalid), for the self-test too. The app checks the same gate first in main (mac/MacLibraryCApiSmoke/
# MacLibraryCApiSmoke/VMGate.h, a C port of VMGate.swift) and ends with status 3 elsewhere; this runner passes it
# NTK_HOST=vm (open --env) once its own gate held.
#
# The variants (part 2, 12.4: Hardened Runtime and the sandbox, Library Validation's positive and negative case):
#   plain                  no Hardened Runtime, no sandbox                          expected to run
#   hardened               Hardened Runtime, ad hoc: Library Validation refuses the ad-hoc frameworks (no Team
#                          ID)                                                      expected NOT to load
#   hardened-dlv           Hardened Runtime with com.apple.security.cs.disable-library-validation
#                                                                                   expected to run
#   sandbox                App Sandbox (user-selected files read-only)              expected to run
#   sandbox-hardened-dlv   App Sandbox and Hardened Runtime with disable-library-validation
#                                                                                   expected to run
# The positive case of Library Validation (the app and the frameworks signed by the same Team): "team-sign --work
# <folder>" copies the hardened variant's app to the variant hardened-team and signs its two frameworks and the app
# again, with Hardened Runtime, with the identity NTK_SMOKE_SIGN_IDENTITY names (the 40 hex digits of its SHA-1, as
# "security find-identity" lists it; never the name). Only with the user's own approval, once: it uses a key of
# the keychain, and the keychain may ask the user (the script waits up to 10 minutes and never answers for them).
# It checks codesign --verify --deep --strict and that the app and both frameworks carry one and the same Team,
# writing only "same Team: yes" or "no": never the Team ID, the certificate's name or its fingerprint. "run" then
# runs hardened-team like the variants that run (expected: it loads and its steps pass, Library Validation on).
#
# What "build" checks per variant: the app is arm64 and x86_64; it embeds exactly MacLibrary.framework and
# MacLibraryCApi.framework, both with their links (Versions/Current); its own binary needs no Swift library,
# needs @rpath/MacLibraryCApi.framework/Versions/A/MacLibraryCApi and imports nothing of MacLibrary's Swift
# API; codesign --verify --deep --strict passes; the effective entitlements and the Hardened Runtime flag are
# the variant's (disable-library-validation only where named); the embedded frameworks are signed ad hoc with
# no Team. It writes the records to <work>/records/ and a summary to <work>/summary-build.txt.
# What "run" checks, in the order "plan" prints: the app's gate refuses without NTK_HOST; per variant that runs and
# architecture, the app's binary run with --load-only prints the versions, then the app opened with open(1) prints
# "SMOKE RESULT PASS failures=0" with no "SMOKE FAIL" and its architecture is the one asked for; last of all, the
# hardened variant is refused by dyld for its Team ID (its crash opens a system report window, which must not take
# the foreground from a step that needs it). Before each step that needs the foreground it waits up to 10 seconds
# while a system report app (Problem Reporter and the like) is running, and a step that fails while one is up is
# ENV, not FAIL; nothing is ever closed or pressed. Exit status 1 when anything failed, 4 when only ENV did.

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
ROOT_DIR="$(cd -- "${SCRIPT_DIR}/../.." >/dev/null 2>&1 && pwd)"
SMOKE_DIR="${ROOT_DIR}/mac/MacLibraryCApiSmoke"
APP="MacLibraryCApiSmoke"
VARIANTS=(plain hardened hardened-dlv sandbox sandbox-hardened-dlv)
# How long one launch may take before it counts as hung; NTK_SMOKE_LAUNCH_SECONDS shortens it.
LAUNCH_SECONDS="${NTK_SMOKE_LAUNCH_SECONDS:-120}"

usage() {
  sed -n '4,75p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

COMMAND="${1:-}"
[[ $# -gt 0 ]] && shift
DIST=""
WORK=""
ARCH="both"
VARIANT="sandbox"
PLIST=""
KEY=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dist) DIST="${2:?--dist needs a value}"; shift 2 ;;
    --work) WORK="${2:?--work needs a value}"; shift 2 ;;
    --arch) ARCH="${2:?--arch needs a value}"; shift 2 ;;
    --variant) VARIANT="${2:?--variant needs a value}"; shift 2 ;;
    --plist) PLIST="${2:?--plist needs a value}"; shift 2 ;;
    --key) KEY="${2:?--key needs a value}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Error: unknown argument: $1" >&2; usage; exit 2 ;;
  esac
done

FAILED=0
SUMMARY=()
ENVIRONMENT=0
record() {
  SUMMARY+=("$1 $2${3:+: $3}")
  if [[ "$1" == "FAIL" ]]; then
    FAILED=1
  elif [[ "$1" == "ENV" ]]; then
    ENVIRONMENT=1
  fi
}

# The settings of a variant: Hardened Runtime and the entitlements file.
variant_settings() {
  case "$1" in
    plain) echo "ENABLE_HARDENED_RUNTIME=NO" ;;
    hardened) echo "ENABLE_HARDENED_RUNTIME=YES" ;;
    hardened-dlv) echo "ENABLE_HARDENED_RUNTIME=YES CODE_SIGN_ENTITLEMENTS=${APP}/DisableLibraryValidation.entitlements" ;;
    sandbox) echo "ENABLE_HARDENED_RUNTIME=NO CODE_SIGN_ENTITLEMENTS=${APP}/Sandbox.entitlements" ;;
    sandbox-hardened-dlv) echo "ENABLE_HARDENED_RUNTIME=YES CODE_SIGN_ENTITLEMENTS=${APP}/SandboxDisableLibraryValidation.entitlements" ;;
    *) return 1 ;;
  esac
}

app_path() {
  printf '%s' "${WORK}/dd-$1/Build/Products/Release/${APP}.app"
}

# ---- build -------------------------------------------------------------------------------------

check_app() {
  local variant=$1 app=$2 records="${WORK}/records/$1"
  local embedded own imported entitlements flags fw text
  mkdir -p "${records}"
  if ! archs="$(lipo -archs "${app}/Contents/MacOS/${APP}")"; then
    record FAIL "${variant} architectures" "lipo -archs failed"
  elif [[ "$(tr ' ' '\n' <<<"${archs}" | sort | tr '\n' ' ')" == "arm64 x86_64 " ]]; then
    record PASS "${variant} architectures" "${archs}"
  else
    record FAIL "${variant} architectures" "${archs}"
  fi
  embedded="$(cd "${app}/Contents/Frameworks" 2>/dev/null && ls | sort | tr '\n' ' ')"
  if [[ "${embedded}" == "MacLibrary.framework MacLibraryCApi.framework " ]]; then
    record PASS "${variant} embeds" "${embedded}"
  else
    record FAIL "${variant} embeds" "${embedded:-nothing}"
  fi
  for fw in MacLibrary MacLibraryCApi; do
    if [[ -L "${app}/Contents/Frameworks/${fw}.framework/Versions/Current" && -L "${app}/Contents/Frameworks/${fw}.framework/${fw}" ]]; then
      record PASS "${variant} ${fw}.framework keeps its links"
    else
      record FAIL "${variant} ${fw}.framework keeps its links" "Versions/Current or the binary at the top is not a link"
    fi
    # Ad hoc, by Xcode's embed step (CodeSignOnCopy): no Authority, no Team.
    text="$(codesign -dv --verbose=4 "${app}/Contents/Frameworks/${fw}.framework" 2>&1 || true)"
    grep -E '^(Identifier|Format|CodeDirectory|Signature|TeamIdentifier|Runtime Version)' <<<"${text}" > "${records}/${fw}-signature.txt" || true
    if grep -q '^Signature=adhoc$' <<<"${text}" && grep -q '^TeamIdentifier=not set$' <<<"${text}" && ! grep -q '^Authority=' <<<"${text}"; then
      record PASS "${variant} ${fw}.framework is signed ad hoc, no Team"
    else
      record FAIL "${variant} ${fw}.framework is signed ad hoc, no Team" "see records/${variant}/${fw}-signature.txt"
    fi
  done
  # Each tool's status is read before its output: a failed tool must not read as "nothing found".
  if ! own="$(otool -L "${app}/Contents/MacOS/${APP}")"; then
    record FAIL "${variant} needs no Swift library" "otool -L failed"
  elif grep -q 'libswift' <<<"$(sed 1d <<<"${own}")"; then
    record FAIL "${variant} needs no Swift library" "$(grep libswift <<<"${own}" | tr -s ' \t' ' ')"
  elif ! grep -q '@rpath/MacLibraryCApi.framework/Versions/A/MacLibraryCApi' <<<"${own}"; then
    record FAIL "${variant} needs MacLibraryCApi" "it does not"
  else
    record PASS "${variant} needs no Swift library"
  fi
  if ! imported="$(nm -u -arch all "${app}/Contents/MacOS/${APP}")" || [[ -z "${imported}" ]]; then
    record FAIL "${variant} imports nothing of MacLibrary" "nm -u failed or listed nothing"
  elif grep -q '\$s10MacLibrary' <<<"${imported}"; then
    record FAIL "${variant} imports nothing of MacLibrary" "$(grep -c '\$s10MacLibrary' <<<"${imported}") Swift symbols"
  else
    record PASS "${variant} imports nothing of MacLibrary"
  fi
  if codesign --verify --deep --strict "${app}" 2> "${records}/verify.txt"; then
    record PASS "${variant} codesign --verify --deep --strict"
  else
    record FAIL "${variant} codesign --verify --deep --strict" "see records/${variant}/verify.txt"
  fi
  # The effective entitlements and flags of the app (plan 7: what Library Validation was checked with). A value
  # counts only when it is the boolean true (review v1, B-3); codesign's failure or a plist that cannot be read
  # fails the check.
  if ! codesign -d --entitlements - --xml "${app}" > "${records}/entitlements.plist" 2> /dev/null; then
    record FAIL "${variant} entitlements and flags" "codesign -d --entitlements failed"
    return
  fi
  text="$(codesign -dv --verbose=4 "${app}" 2>&1 || true)"
  grep -E '^(Identifier|Format|CodeDirectory|Signature|TeamIdentifier|Runtime Version)' <<<"${text}" > "${records}/app-signature.txt" || true
  flags="$(grep -E '^CodeDirectory' <<<"${text}" | sed -E 's/.*flags=0x[0-9a-f]+\(([^)]*)\).*/\1/')"
  local want_runtime=0 want_dlv=0 want_sandbox=0 has_runtime=0 has_dlv=0 has_sandbox=0
  [[ "${variant}" == hardened* || "${variant}" == sandbox-hardened* ]] && want_runtime=1
  [[ "${variant}" == *-dlv ]] && want_dlv=1
  [[ "${variant}" == sandbox* ]] && want_sandbox=1
  [[ ",${flags}," == *",runtime,"* ]] && has_runtime=1
  local dlv sandbox
  dlv="$(entitlement_value "${records}/entitlements.plist" com.apple.security.cs.disable-library-validation)"
  sandbox="$(entitlement_value "${records}/entitlements.plist" com.apple.security.app-sandbox)"
  [[ "${dlv}" == "true" ]] && has_dlv=1
  [[ "${sandbox}" == "true" ]] && has_sandbox=1
  if [[ "${dlv}" == "invalid" || "${sandbox}" == "invalid" ]]; then
    record FAIL "${variant} entitlements and flags" "the entitlements are not a property list of the expected types"
  elif [[ "${want_runtime}${want_dlv}${want_sandbox}" == "${has_runtime}${has_dlv}${has_sandbox}" ]]; then
    record PASS "${variant} entitlements and flags" "runtime=${has_runtime} disable-library-validation=${has_dlv} sandbox=${has_sandbox}"
  else
    record FAIL "${variant} entitlements and flags" "runtime=${has_runtime} disable-library-validation=${has_dlv} sandbox=${has_sandbox}, wanted ${want_runtime}${want_dlv}${want_sandbox}"
  fi
}

# One entitlement of a property list: true, false (a boolean false), missing (no such key, or an empty file:
# codesign prints nothing for an app with no entitlements) or invalid (not a plist, or a value that is not a
# boolean). The key is read whole (PlistBuddy separates key paths with ':', not with the key's dots).
entitlement_value() {
  local plist=$1 key=$2 value
  if [[ ! -s "${plist}" ]]; then
    echo missing
    return
  fi
  if ! plutil -lint -s "${plist}" > /dev/null 2>&1; then
    echo invalid
    return
  fi
  if ! value="$(/usr/libexec/PlistBuddy -c "Print :${key}" "${plist}" 2> /dev/null)"; then
    echo missing
  elif [[ "${value}" == "true" || "${value}" == "false" ]]; then
    if [[ "$(/usr/libexec/PlistBuddy -x -c "Print :${key}" "${plist}" 2> /dev/null)" == *"<${value}/>"* ]]; then
      echo "${value}"
    else
      echo invalid
    fi
  else
    echo invalid
  fi
}

build() {
  if [[ -z "${DIST}" || -z "${WORK}" ]]; then
    echo "Error: build needs --dist and --work." >&2
    exit 2
  fi
  if [[ -z "${DEVELOPER_DIR:-}" ]]; then
    echo "Error: set DEVELOPER_DIR to the Xcode to build with (this script never switches Xcode)." >&2
    exit 2
  fi
  if [[ -e "${WORK}" ]]; then
    echo "Error: ${WORK} exists; give a new folder." >&2
    exit 2
  fi
  shopt -s nullglob
  local capi=("${DIST}"/mac-native-toolkit-capi-*.xcframework)
  shopt -u nullglob
  if [[ ${#capi[@]} -ne 1 ]]; then
    echo "Error: ${DIST} needs exactly one mac-native-toolkit-capi-<version>.xcframework." >&2
    exit 2
  fi
  local version library
  version="$(basename "${capi[0]}" .xcframework)"
  version="${version#mac-native-toolkit-capi-}"
  library="${DIST}/mac-native-toolkit-${version}.xcframework"
  if [[ ! -d "${library}" ]]; then
    echo "Error: ${library} is missing." >&2
    exit 2
  fi
  mkdir -p "${WORK}/logs" "${WORK}/records"
  local project="${WORK}/${APP}"
  mkdir -p "${project}/Frameworks"
  ditto "${SMOKE_DIR}/${APP}" "${project}/${APP}"
  ditto "${SMOKE_DIR}/${APP}.xcodeproj" "${project}/${APP}.xcodeproj"
  # ditto keeps the versioned frameworks' links.
  ditto "${library}" "${project}/Frameworks/MacLibrary.xcframework"
  ditto "${capi[0]}" "${project}/Frameworks/MacLibraryCApi.xcframework"
  local xcode
  xcode="$(xcodebuild -version | tr '\n' ' ')"
  printf '%s\n' "${xcode}" > "${WORK}/records/xcode.txt"
  echo "[smoke] ${xcode}; library ${version}"
  local variant settings
  for variant in "${VARIANTS[@]}"; do
    settings="$(variant_settings "${variant}")"
    echo "[smoke] building ${variant}"
    # shellcheck disable=SC2086 # the settings are words without spaces
    if xcodebuild build -project "${project}/${APP}.xcodeproj" -scheme "${APP}" -configuration Release \
        -destination "generic/platform=macOS" -derivedDataPath "${WORK}/dd-${variant}" \
        CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual DEVELOPMENT_TEAM= ${settings} \
        > "${WORK}/logs/build-${variant}.log" 2>&1; then
      record PASS "${variant} build"
      check_app "${variant}" "$(app_path "${variant}")"
    else
      record FAIL "${variant} build" "see logs/build-${variant}.log"
      grep -E 'error:' "${WORK}/logs/build-${variant}.log" | head -10 >&2 || true
    fi
  done
  {
    echo "== macOS C ABI smoke build (${xcode}, library ${version})"
    for line in "${SUMMARY[@]}"; do
      echo "  ${line}"
    done
  } | tee "${WORK}/summary-build.txt"
}

# ---- run (VM only) -------------------------------------------------------------------------------

VM_GATE_MARKER="/private/tmp/ntk-vm-gate"

# The gate (see the top): the facts first, then the runner's word. Exits 96 when it does not hold.
vm_gate() {
  local refuse="Error: the smoke runs only in a VM that qualifies under agent-rules/device-testing.md"
  if [[ "$(/usr/sbin/sysctl -n kern.hv_vmm_present 2>/dev/null)" != "1" ]]; then
    echo "${refuse} (kern.hv_vmm_present is not 1)." >&2
    exit 96
  fi
  case "$(/usr/sbin/sysctl -n hw.model 2>/dev/null)" in
    VirtualMac*) ;;
    *) echo "${refuse} (hw.model is not a VirtualMac)." >&2; exit 96 ;;
  esac
  if [[ "${NTK_HOST:-}" == "vm" ]]; then
    return
  fi
  local marker="${VM_GATE_MARKER}" text
  if [[ -f "${marker}" && ! -L "${marker}" && -O "${marker}" && "$(wc -c < "${marker}")" -le 128 ]] \
      && text="$(cat "${marker}")" && [[ "${text}" =~ ^ntk-vm-gate\ [0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}$ ]] \
      && [[ "$(wc -l < "${marker}")" -le 1 ]]; then
    return
  fi
  echo "${refuse} (neither NTK_HOST=vm nor the run marker ${marker})." >&2
  exit 96
}

require_vm() {
  vm_gate
  if [[ -z "${WORK}" || ! -f "${WORK}/summary-build.txt" ]]; then
    echo "Error: --work must be a folder that build made (no summary-build.txt)." >&2
    exit 2
  fi
}

# Runs "$@" with an alarm: status 142 when the time ran out (the whole process group is killed).
with_alarm() {
  perl -e 'my $seconds = shift; die "seconds: $seconds\n" unless $seconds =~ /^[1-9][0-9]*$/;
           my $pid = fork; die "fork: $!" unless defined $pid;
           if ($pid == 0) { setpgrp(0, 0); exec @ARGV or exit 127; }
           setpgrp($pid, $pid);
           $SIG{ALRM} = sub { kill "KILL", -$pid; waitpid($pid, 0); exit 142; };
           alarm $seconds; waitpid($pid, 0); alarm 0;
           exit(($? & 127) ? 128 + ($? & 127) : $? >> 8);' "${LAUNCH_SECONDS}" "$@" < /dev/null
}

arch_prefix() {
  if [[ "$1" == "x86_64" ]]; then
    printf '%s' "arch -x86_64"
  else
    printf '%s' "arch -arm64"
  fi
}

# The system's report windows (a crash of an app, such as the hardened variant's refused load, opens one): while one
# is up it can hold the foreground, and a smoke step that needs the foreground then fails for the environment, not
# for the library (the 26 VM's run of 2026-11-30: hardened-dlv after hardened, NOT_FOREGROUND twice). They are
# only looked at, never closed or pressed.
SYSTEM_REPORT_APPS=("Problem Reporter" "CrashReporter" "Diagnostics Reporter")

# The names of the system report apps that are running, one per line (nothing when none).
system_reports_up() {
  local name
  for name in "${SYSTEM_REPORT_APPS[@]}"; do
    if pgrep -x "${name}" > /dev/null 2>&1; then
      printf '%s\n' "${name}"
    fi
  done
}

# The display name of the frontmost app (read only: lsappinfo), or nothing.
frontmost_app() {
  local asn
  asn="$(lsappinfo front 2>/dev/null)" || return 0
  [[ -n "${asn}" ]] || return 0
  lsappinfo info -only name "${asn}" 2>/dev/null | sed -n 's/.*"LSDisplayName"="\(.*\)".*/\1/p'
}

# Before a step that needs the foreground: wait up to 10 seconds while a system report app is running, then say
# which are still up (one line, or nothing). Nothing is closed.
wait_for_the_foreground() {
  local waited=0 up
  up="$(system_reports_up)"
  while [[ -n "${up}" && "${waited}" -lt 10 ]]; do
    sleep 1
    waited=$((waited + 1))
    up="$(system_reports_up)"
  done
  tr '\n' ',' <<<"${up}" | sed 's/,*$//'
}

# 1. Loading only: dyld and the two frameworks, no AppKit.
load_step() {
  local variant=$1 arch=$2 app status=0 log
  app="$(app_path "${variant}")"
  log="${WORK}/logs/run-${variant}-${arch}"
  if [[ ! -d "${app}" ]]; then
    record FAIL "${variant} ${arch} loads" "not built"
    return 1
  fi
  # The app has the same gate (VMGate.h): this runner passed it, and says so to the app with NTK_HOST=vm.
  # shellcheck disable=SC2046 # the prefix is two words
  NTK_HOST=vm with_alarm $(arch_prefix "${arch}") "${app}/Contents/MacOS/${APP}" --load-only > "${log}-load.txt" 2>&1 || status=$?
  if [[ "${status}" -eq 0 ]] && grep -q "^SMOKE LOAD arch=${arch} version=\(0x[0-9a-f]*\) header=\1$" "${log}-load.txt"; then
    record PASS "${variant} ${arch} loads"
    return 0
  fi
  record FAIL "${variant} ${arch} loads" "status ${status}; see ${log}-load.txt"
  return 1
}

# 2. The steps, in a launch through LaunchServices (a window, the foreground, the notification center). A failure
# while a system report window was up, before or after, is the environment's (ENV), not the library's.
gui_step() {
  local variant=$1 arch=$2 app status=0 log output before after front
  app="$(app_path "${variant}")"
  log="${WORK}/logs/run-${variant}-${arch}"
  before="$(wait_for_the_foreground)"
  front="$(frontmost_app)"
  rm -f "${log}-app.txt"
  touch "${log}-app.txt"
  with_alarm open -W -n --arch "${arch}" --env NTK_HOST=vm --stdout "${log}-app.txt" --stderr "${log}-app.txt" "${app}" || status=$?
  after="$(system_reports_up | tr '\n' ',' | sed 's/,*$//')"
  output="$(cat "${log}-app.txt")"
  grep -E '^SMOKE ' <<<"${output}" || true
  local verdict="" detail=""
  if [[ "${status}" -ne 0 ]]; then
    verdict=FAIL; detail="open ended with status ${status}$([[ "${status}" -eq 142 ]] && echo " (the ${LAUNCH_SECONDS}-second alarm)"); see ${log}-app.txt"
  elif ! grep -q "^SMOKE INFO arch=${arch}$" <<<"${output}"; then
    verdict=FAIL; detail="the app did not run as ${arch}; see ${log}-app.txt"
  elif grep -q '^SMOKE RESULT PASS failures=0$' <<<"${output}" && ! grep -q '^SMOKE FAIL' <<<"${output}"; then
    verdict=PASS; detail="$(grep -c '^SMOKE PASS' <<<"${output}") steps"
  else
    verdict=FAIL; detail="see ${log}-app.txt"
  fi
  if [[ "${verdict}" == FAIL && ( -n "${before}" || -n "${after}" ) ]]; then
    record ENV "${variant} ${arch} steps" "a system report window was up (${before:-${after}}; frontmost before: ${front:-unknown}); ${detail}"
  else
    record "${verdict}" "${variant} ${arch} steps" "${detail}"
  fi
}

# 3. Library Validation: an ad-hoc framework has no Team ID, so a hardened ad-hoc app may not load it. Its refused
# load crashes the app, which opens a system report window: it runs after every step that needs the foreground.
refusal_step() {
  local arch=$1 variant=hardened app status=0 log
  app="$(app_path "${variant}")"
  log="${WORK}/logs/run-${variant}-${arch}"
  if [[ ! -d "${app}" ]]; then
    record FAIL "${variant} ${arch} refused by Library Validation" "not built"
    return
  fi
  # shellcheck disable=SC2046 # the prefix is two words
  NTK_HOST=vm with_alarm $(arch_prefix "${arch}") "${app}/Contents/MacOS/${APP}" --load-only > "${log}-load.txt" 2>&1 || status=$?
  if [[ "${status}" -ne 0 ]] && grep -q -E 'different Team IDs|not valid for use in process' "${log}-load.txt"; then
    record PASS "${variant} ${arch} refused by Library Validation" "status ${status}, as expected"
  else
    record FAIL "${variant} ${arch} refused by Library Validation" "status ${status}; see ${log}-load.txt"
  fi
}

# The order of the run, one "<step> <variant> <arch>" per line: the app's gate, then each variant that runs (its
# load, then its steps), and the hardened variant's refusal last of all (review of the 26 VM's run). "plan" prints
# it without running anything.
step_plan() {
  local variant arch variants=("${VARIANTS[@]}")
  # The positive case of Library Validation, when team-sign made it in this --work folder.
  if [[ -n "${WORK}" && -d "$(app_path hardened-team)" ]]; then
    variants+=(hardened-team)
  fi
  echo "gate plain -"
  for variant in "${variants[@]}"; do
    [[ "${variant}" == "hardened" ]] && continue
    for arch in "$@"; do
      echo "load ${variant} ${arch}"
      echo "gui ${variant} ${arch}"
    done
  done
  for arch in "$@"; do
    echo "refusal hardened ${arch}"
  done
}

# ---- team-sign (host, once, with the user's approval) -------------------------------------------------------------

# A signature's facts that may be written down: the identifier, the format, the CodeDirectory flags, the kind of
# signature and whether a Team is set. Never the Authority (the certificate's name) or the Team ID.
signature_facts() {
  local text=$1
  grep -E '^(Identifier|Format|CodeDirectory)' <<<"${text}" || true
  if grep -q '^Signature=adhoc$' <<<"${text}"; then echo "Signature=adhoc"; else echo "Signature=certificate"; fi
  if grep -q '^TeamIdentifier=not set$' <<<"${text}" || ! grep -q '^TeamIdentifier=' <<<"${text}"; then
    echo "Team=not set"
  else
    echo "Team=set"
  fi
}

team_sign() {
  if [[ -z "${WORK}" || ! -f "${WORK}/summary-build.txt" ]]; then
    echo "Error: --work must be a folder that build made (no summary-build.txt)." >&2
    exit 2
  fi
  local identity="${NTK_SMOKE_SIGN_IDENTITY:-}"
  if [[ ! "${identity}" =~ ^[0-9A-F]{40}$ ]]; then
    echo "Error: set NTK_SMOKE_SIGN_IDENTITY to the 40 hex digits of the signing identity (security find-identity -v -p codesigning)." >&2
    exit 2
  fi
  local source destination records="${WORK}/records/hardened-team" fw text status=0 team="" teams=() part
  source="$(app_path hardened)"
  destination="$(app_path hardened-team)"
  if [[ ! -d "${source}" ]]; then
    echo "Error: the hardened variant is not built in ${WORK}." >&2
    exit 2
  fi
  rm -rf "${WORK}/dd-hardened-team"
  mkdir -p "$(dirname -- "${destination}")" "${records}"
  ditto "${source}" "${destination}"
  # Inside out: the frameworks first, then the app with Hardened Runtime (Library Validation on), no
  # disable-library-validation. A keychain prompt waits for the user; the alarm ends a wait of 10 minutes.
  for part in "${destination}/Contents/Frameworks/MacLibrary.framework" "${destination}/Contents/Frameworks/MacLibraryCApi.framework" \
      "${destination}"; do
    local options=()
    [[ "${part}" == "${destination}" ]] && options=(--options runtime)
    status=0
    LAUNCH_SECONDS=600 with_alarm codesign --force --sign "${identity}" --timestamp=none ${options[@]+"${options[@]}"} "${part}" \
      > "${records}/sign.log" 2>&1 || status=$?
    if [[ "${status}" -ne 0 ]]; then
      record FAIL "hardened-team signed" "codesign ended with status ${status}$([[ "${status}" -eq 142 ]] && echo " (no answer to the keychain in 10 minutes)")"
      break
    fi
  done
  rm -f "${records}/sign.log"
  if [[ "${status}" -eq 0 ]]; then
    record PASS "hardened-team signed"
    if codesign --verify --deep --strict "${destination}" > /dev/null 2>&1; then
      record PASS "hardened-team codesign --verify --deep --strict"
    else
      record FAIL "hardened-team codesign --verify --deep --strict" "it does not verify"
    fi
    for part in app MacLibrary MacLibraryCApi; do
      if [[ "${part}" == app ]]; then fw="${destination}"; else fw="${destination}/Contents/Frameworks/${part}.framework"; fi
      text="$(codesign -dv --verbose=4 "${fw}" 2>&1 || true)"
      signature_facts "${text}" > "${records}/${part}-signature.txt"
      teams+=("$(sed -n 's/^TeamIdentifier=//p' <<<"${text}")")
    done
    team="${teams[0]}"
    if [[ -n "${team}" && "${team}" != "not set" && "${teams[1]}" == "${team}" && "${teams[2]}" == "${team}" ]]; then
      record PASS "hardened-team same Team: yes" "the app and both frameworks"
    else
      record FAIL "hardened-team same Team: no" "the app and the frameworks do not carry one Team"
    fi
    text="$(codesign -dv --verbose=4 "${destination}" 2>&1 || true)"
    if codesign -d --entitlements - --xml "${destination}" > "${records}/entitlements.plist" 2> /dev/null \
        && [[ ",$(grep -E '^CodeDirectory' <<<"${text}" | sed -E 's/.*flags=0x[0-9a-f]+\(([^)]*)\).*/\1/')," == *",runtime,"* ]] \
        && [[ "$(entitlement_value "${records}/entitlements.plist" com.apple.security.cs.disable-library-validation)" != "true" ]]; then
      record PASS "hardened-team Hardened Runtime on, no disable-library-validation"
    else
      record FAIL "hardened-team Hardened Runtime on, no disable-library-validation" "see records/hardened-team"
    fi
  fi
  unset teams team
  {
    echo "== macOS C ABI smoke team-sign (the positive case of Library Validation)"
    for line in "${SUMMARY[@]}"; do
      echo "  ${line}"
    done
  } | tee "${WORK}/summary-team-sign.txt"
}

# The app's own gate refuses without the runner's word: run without NTK_HOST, it ends with status 3 before it
# prints a version. Only when no run marker is there (with one, the app would rightly run).
app_gate() {
  local app status=0 log="${WORK}/logs/gate.txt"
  app="$(app_path plain)"
  if [[ -e "${VM_GATE_MARKER}" ]]; then
    SUMMARY+=("SKIP the app's gate refuses without NTK_HOST: the run marker ${VM_GATE_MARKER} is there")
    return
  fi
  env -u NTK_HOST "${app}/Contents/MacOS/${APP}" --load-only > "${log}" 2>&1 || status=$?
  if [[ "${status}" -eq 3 ]] && grep -q '^SMOKE GATE ' "${log}" && ! grep -q '^SMOKE LOAD' "${log}"; then
    record PASS "the app's gate refuses without NTK_HOST"
  else
    record FAIL "the app's gate refuses without NTK_HOST" "status ${status}; see ${log}"
  fi
}

run_archs() {
  case "${ARCH}" in
    both) echo "arm64 x86_64" ;;
    arm64|x86_64) echo "${ARCH}" ;;
    *) echo "Error: --arch is arm64, x86_64 or both." >&2; return 1 ;;
  esac
}

run_all() {
  require_vm
  local archs variant arch
  local archs_text
  archs_text="$(run_archs)" || exit 2
  read -r -a archs <<<"${archs_text}"
  echo "[smoke] $(sw_vers -productName) $(sw_vers -productVersion) ($(sw_vers -buildVersion)); built with $(cat "${WORK}/records/xcode.txt")"
  local step loaded=""
  while read -r step variant arch; do
    case "${step}" in
      gate) app_gate ;;
      load) load_step "${variant}" "${arch}" && loaded="${loaded} ${variant}-${arch}" ;;
      gui)
        if [[ " ${loaded} " == *" ${variant}-${arch} "* ]]; then
          gui_step "${variant}" "${arch}"
        fi
        ;;
      refusal) refusal_step "${arch}" ;;
    esac
  done < <(step_plan "${archs[@]}")
  {
    echo "== macOS C ABI smoke run ($(sw_vers -productVersion), built with $(cat "${WORK}/records/xcode.txt"))"
    for line in "${SUMMARY[@]}"; do
      echo "  ${line}"
    done
  } | tee "${WORK}/summary-run.txt"
}

panel_share() {
  require_vm
  local app status=0 log output
  if ! variant_settings "${VARIANT}" > /dev/null || [[ "${VARIANT}" == "hardened" ]]; then
    echo "Error: --variant is one of the variants that run: plain, hardened-dlv, sandbox, sandbox-hardened-dlv." >&2
    exit 2
  fi
  app="$(app_path "${VARIANT}")"
  log="${WORK}/logs/panel-share-${VARIANT}.txt"
  rm -f "${log}"
  touch "${log}"
  echo "[smoke] ${VARIANT}: choose one file in the open panel, then close the share picker without choosing a service."
  local before after
  before="$(wait_for_the_foreground)"
  LAUNCH_SECONDS=330 with_alarm open -W -n --env NTK_HOST=vm --stdout "${log}" --stderr "${log}" "${app}" --args --panel-share || status=$?
  after="$(system_reports_up | tr '\n' ',' | sed 's/,*$//')"
  output="$(cat "${log}")"
  grep -E '^SMOKE ' <<<"${output}" || true
  if [[ "${status}" -eq 0 ]] && grep -q '^SMOKE RESULT PASS failures=0$' <<<"${output}" && ! grep -q '^SMOKE FAIL' <<<"${output}"; then
    record PASS "${VARIANT} panel and share" "$(grep -c '^SMOKE PASS' <<<"${output}") steps"
  elif [[ -n "${before}" || -n "${after}" ]]; then
    record ENV "${VARIANT} panel and share" "a system report window was up (${before:-${after}}); status ${status}; see ${log}"
  else
    record FAIL "${VARIANT} panel and share" "status ${status}; see ${log}"
  fi
  echo "== macOS C ABI smoke panel-share (${VARIANT})"
  for line in "${SUMMARY[@]}"; do
    echo "  ${line}"
  done
}

# ---- interface (host, builds only) ---------------------------------------------------------------

interface() {
  if [[ -z "${DIST}" || -z "${WORK}" ]]; then
    echo "Error: interface needs --dist and --work." >&2
    exit 2
  fi
  if [[ -z "${DEVELOPER_DIR:-}" ]]; then
    echo "Error: set DEVELOPER_DIR to the Xcode to read the interface with (this script never switches Xcode)." >&2
    exit 2
  fi
  if [[ -e "${WORK}" ]]; then
    echo "Error: ${WORK} exists; give a new folder." >&2
    exit 2
  fi
  shopt -s nullglob
  local library=("${DIST}"/mac-native-toolkit-[0-9]*.xcframework)
  shopt -u nullglob
  if [[ ${#library[@]} -ne 1 ]]; then
    echo "Error: ${DIST} needs exactly one mac-native-toolkit-<version>.xcframework." >&2
    exit 2
  fi
  mkdir -p "${WORK}/logs" "${WORK}/Frameworks"
  ditto "${library[0]}/macos-arm64_x86_64/MacLibrary.framework" "${WORK}/Frameworks/MacLibrary.framework"
  local xcode sdk arch module="${WORK}/Frameworks/MacLibrary.framework/Modules/MacLibrary.swiftmodule"
  xcode="$(xcodebuild -version | tr '\n' ' ')"
  sdk="$(xcrun --show-sdk-path --sdk macosx)"
  echo "[interface] ${xcode}; $(basename "${library[0]}")"
  for arch in arm64 x86_64; do
    if xcrun swift-frontend -typecheck-module-from-interface "${module}/${arch}-apple-macos.swiftinterface" \
        -module-name MacLibrary -target "${arch}-apple-macos15.0" -sdk "${sdk}" -F "${WORK}/Frameworks" \
        -module-cache-path "${WORK}/module-cache" > "${WORK}/logs/interface-${arch}.log" 2>&1; then
      record PASS "${arch} interface verified"
    else
      record FAIL "${arch} interface verified" "see logs/interface-${arch}.log"
    fi
    # The compiler builds the module from the interface (a binary module of 26.6 is not readable by 26.3).
    if xcrun swiftc -swift-version 6 -target "${arch}-apple-macos15.0" -sdk "${sdk}" -F "${WORK}/Frameworks" \
        -module-cache-path "${WORK}/module-cache" -parse-as-library -emit-library -o "${WORK}/consumer-${arch}.dylib" \
        -framework MacLibrary "${SMOKE_DIR}/InterfaceConsumer/consumer.swift" > "${WORK}/logs/consumer-${arch}.log" 2>&1; then
      record PASS "${arch} consumer built and linked"
    else
      record FAIL "${arch} consumer built and linked" "see logs/consumer-${arch}.log"
    fi
  done
  {
    echo "== macOS interface check (${xcode}, $(basename "${library[0]}"))"
    for line in "${SUMMARY[@]}"; do
      echo "  ${line}"
    done
  } | tee "${WORK}/summary-interface.txt"
}

case "${COMMAND}" in
  build) build ;;
  interface) interface ;;
  run) run_all ;;
  panel-share) panel_share ;;
  vm-check) vm_gate; echo "the VM gate holds" ;;
  team-sign) team_sign ;;
  plan)
    _archs_text="$(run_archs)" || exit 2
    read -r -a _archs <<<"${_archs_text}"
    step_plan "${_archs[@]}"
    ;;
  entitlement)
    if [[ -z "${PLIST}" || -z "${KEY}" ]]; then
      echo "Error: entitlement needs --plist and --key." >&2
      exit 2
    fi
    entitlement_value "${PLIST}" "${KEY}"
    ;;
  -h|--help|"") usage; [[ -n "${COMMAND}" ]] && exit 0 || exit 2 ;;
  *) echo "Error: unknown command: ${COMMAND}" >&2; usage; exit 2 ;;
esac
# 1 when anything failed; 4 when nothing failed but a step failed for its environment (ENV: a system report window
# was up), to be run again; 0 otherwise.
if [[ "${FAILED}" -ne 0 ]]; then
  exit 1
elif [[ "${ENVIRONMENT}" -ne 0 ]]; then
  exit 4
fi
exit 0
