#!/usr/bin/env bash
# Runs the macOS unit tests and the sample's UI tests in a qualified tart VM (macOS 15 or macOS 26). On this
# Mac no UI test ever runs (D-21 revised 2026-11-28); `--where mac` runs only the audited unit suites, after
# the user approved the list.
#
# Follows section 6.3 of artifact/topics/macos-c-abi/designs/2026-11-23-macos-c-abi-ui-test-design.md.
# What runs and every check of what ran is decided in scripts/mac_ui_runner.py; this script runs
# xcodebuild, tart, ssh and tar. Bash 3.2 (the one macOS ships, here and in the VM).
#
# Usage: scripts/test_mac.sh --where vm|vm26 [--vm <name>] [--feature Dialog|Notification|Share|Clipboard]
#          [--skip-unit] [--baseline] [--name-each-test] [--keep-vm-run] [--qualification <stage>]
#        scripts/test_mac.sh --where mac (--dry-run | --approved <file>) [--vm <name>]
#        scripts/test_mac.sh --where vm|vm26 --capi [--vm <name>] [--keep-vm-run]
#        scripts/test_mac.sh --where vm|vm26 --capi-ui [--vm <name>] [--keep-vm-run] [--name-each-test] [--baseline]
#   --where             vm (the macOS 15 VM), vm26 (the macOS 26 VM) or mac; required. The VM must pass the
#                       qualification of its own profile (6.3 step 0) every time; when it does not, the
#                       runner stops and never falls back to another VM or to this Mac. mac: no UI test, no
#                       --allow, --feature or --qualification (D-21 revised 2026-11-28)
#   --vm                the tart VM (default ntk-macos-15-new for vm and mac, ntk-macos-26 for vm26); this
#                       Mac's runs enumerate in the macOS 15 VM
#   --feature           only that feature's UI classes and the common ones; no unit tests
#   --skip-unit         no unit tests
#   --allow             refused: no UI test runs on this Mac (D-21 revised 2026-11-28)
#   --allow-lsregister  mac only: NOT IMPLEMENTED; the run stops (U-21)
#   --dry-run           mac only: enumerates in the VM, starts nothing on this Mac (no build), prints
#                       the list, what happens, what to prepare and the time, and writes the approval list
#   --approved          mac only: the approval list the user approved; an approval runs once
#   --baseline          saves the results as the baseline of that environment (6.3 "基準の条件")
#   --name-each-test    vm only: one xcodebuild per test (this Mac always does)
#   --qualification     mac26|mac26-reply (vm26) or vm-ja (vm): only the U-30 probes of that stage (none are
#                       written yet)
#   --keep-vm-run       vm only: leave the VM's run folder (sources, DerivedData, result bundles) for a look
#   --capi              vm and vm26 only: the C ABI's tests instead of the sample's and the library's (C ABI design
#                       part 2, 12.1 and 12.5): MacLibraryCApiTests and MacLibraryCApiHostlessTests built and run
#                       four times in the VM, with no sanitizer, ASan, TSan, and as x86_64 under Rosetta. The same
#                       qualification, hand-over and identity checks as any VM run; no other option but --vm and
#                       --keep-vm-run. The C ABI's tests never run on this Mac
#   --capi-ui           vm and vm26 only: the C ABI's UI tests (MacLibraryCApiUITests over MacLibraryCApiUITestApp; C ABI
#                       design part 2, 12.2) instead of the sample's, on the same way as the sample's UI tests in the VM
#                       (qualification, hand-over, closed source rules, enumeration, declarations, trusted part, build
#                       check, notification preparation, records, button coverage, summary); only the profile differs
#                       (mac_ui_runner.py --profile capi): its target, scheme, app, trusted files and tables. Built with
#                       the VM's Xcode 26.6 (as --capi). No unit test, no --feature, --qualification or --skip-unit
# The VMs are shared with unity-native-plugin: every run holds the lock of the shared VMs (~/.tart/ntk-vm.lock,
# scripts/ntk_vm_lock.py) from before it touches a VM to its end, and stops at once, showing the holder, when
# another run holds it.
set -euo pipefail

# The VM half's prelude (review v1: Codex A-1, Claude B-1; v2: Codex A-1). Before anything else, in
# whatever environment it was called: the three facts of the VM, read by absolute path (a name with a
# slash is never a shell function): kern.hv_vmm_present, hw.model, and the IOPlatformUUID the runner
# qualified (`--in-vm <op> <run id> <UUID> ...`). Then `--in-vm` always starts again with an empty
# environment as a privileged bash (no exported functions, no BASH_ENV); nothing the caller can set
# skips that. The started side (`--in-vm-clean`) checks the facts again and that its environment is
# exactly what env -i made, and stops otherwise.
if [[ "${1:-}" == "--in-vm" || "${1:-}" == "--in-vm-clean" ]]; then
  [[ "$(/usr/sbin/sysctl -n kern.hv_vmm_present 2>/dev/null)" == "1" ]] || { echo "Error: --in-vm runs only in the VM" >&2; exit 96; }
  case "$(/usr/sbin/sysctl -n hw.model 2>/dev/null)" in VirtualMac*) ;; *) echo "Error: --in-vm runs only in the VM" >&2; exit 96 ;; esac
  [[ $# -ge 4 && -n "$4" && "$(/usr/sbin/ioreg -rd1 -c IOPlatformExpertDevice | /usr/bin/awk -F'"' '/IOPlatformUUID/{print $4}')" == "$4" ]] \
    || { echo "Error: --in-vm runs only in the qualified VM" >&2; exit 96; }
  if [[ "$1" == "--in-vm" ]]; then
    exec /usr/bin/env -i HOME="${HOME}" USER="${USER:-}" LOGNAME="${LOGNAME:-}" LC_ALL=C PATH=/usr/bin:/bin:/usr/sbin:/sbin \
      /bin/bash --noprofile --norc -p "${BASH_SOURCE[0]}" --in-vm-clean "${@:2}"
  fi
  [[ -o privileged && -z "$(declare -F)" && "${PATH}" == "/usr/bin:/bin:/usr/sbin:/sbin" && "${LC_ALL:-}" == C ]] \
    || { echo "Error: --in-vm-clean runs only as started by --in-vm" >&2; exit 96; }
  for __name in $(compgen -e); do
    case "${__name}" in HOME|USER|LOGNAME|LC_ALL|PATH|PWD|SHLVL|OLDPWD|_) ;; *) echo "Error: --in-vm-clean runs only as started by --in-vm" >&2; exit 96 ;; esac
  done
fi
# --- end of the VM prelude ---

# What a test may touch reaches it only through the runner's own xcodebuild (U-9).
# Nothing from outside the runner may change the build or the tests either: an xcconfig over the
# projects' settings, another toolchain or Xcode, a TEST_RUNNER_ or SIMCTL_CHILD_ variable (Codex A-3).
unset XCODE_XCCONFIG_FILE TOOLCHAINS DEVELOPER_DIR
for __name in $(compgen -e); do
  case "${__name}" in TEST_RUNNER_*|SIMCTL_CHILD_*|NTK_HOST|NTK_ALLOW|NTK_FIXTURE_DIR|NTK_EXPECTED_COPY) unset "${__name}" ;; esac
done
unset __name

DESTINATION="platform=macOS,arch=arm64"
SAMPLE_ID="com.jonghyunkim.mac.nativetoolkit.example"
CAPI_UI_APP_ID="com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp"
# The run's marker of the C ABI's UI test app (its `VMGate`): an app that Notification Center launches (a cold start)
# has no environment of the runner, so it reads this file instead of NTK_HOST. Written by a capi UI run's prepare,
# removed by its finish and by the next run's clean; never followed through a link (TB-6).
VM_GATE_MARKER="/private/tmp/ntk-vm-gate"
PREVIEW_KEY="EnablePasteboardPrivacyDeveloperPreview"
LSREGISTER="/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"
UI_XCTEST_BINARY="MacLibraryExampleUITests-Runner.app/Contents/PlugIns/MacLibraryExampleUITests.xctest/Contents/MacOS/MacLibraryExampleUITests"
TIME_FLAGS=(-parallel-testing-enabled NO -test-timeouts-enabled YES -default-test-execution-time-allowance 120
  -maximum-test-execution-time-allowance 240)
RUN_ID_PATTERN='^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}$'

# Runs a command in its own process group with a time limit: perl starts it and waits for it, polling.
# The group is signalled (TERM, up to 30 s, KILL) only by this perl and only while its leader is perl's own
# child that it has not reaped (alive or a zombie): until then the number cannot belong to anything else.
# Once the leader is reaped nothing more is sent to anything (review v5). The group is stopped when the
# time is up (142), when the stop file appears (143; how the shell asks: the shell never signals a
# number, review v5: Codex A-3), when perl's parent (the shell) is gone (129), and on HUP, INT and TERM.
# The pid file is opened and the handlers set before the fork, and the three signals are blocked across
# it, so a signal never finds a child perl does not know (review v4: Codex A-2; v5: Claude C-1).
# Arguments: <seconds> <pid file or -> <stop file or -> <command...>. stdin is /dev/null.
CAPPED_PERL='use POSIX ();
  my $seconds = shift; my $pidfile = shift; my $stopfile = shift;
  die "time limit: $seconds\n" unless $seconds =~ /^[1-9][0-9]*$/;
  my $pid = 0; my $reaped = 0; my $status = 0; my $parent = getppid();
  # Before every signal: is the leader still the own unreaped child of this perl? waitpid with WNOHANG answers
  # it even when it was reaped already (-1, ECHILD).
  my $gone = sub {
    return 1 if $reaped;
    my $r = waitpid($pid, POSIX::WNOHANG());
    if ($r == $pid) { $status = $?; $reaped = 1; return 1; }
    if ($r == -1) { $reaped = 1; return 1; }
    return 0;
  };
  my $stop = sub {
    return unless $pid > 0;
    return if $gone->();
    kill "TERM", -$pid;
    for (1..60) { return if $gone->(); select(undef, undef, undef, 0.5); }
    return if $gone->();
    kill "KILL", -$pid;
    waitpid($pid, 0); $reaped = 1;
  };
  my %number = (HUP => 1, INT => 2, TERM => 15);
  for my $name (keys %number) { $SIG{$name} = sub { $stop->(); exit 128 + $number{$name}; }; }
  my $f;
  if ($pidfile ne "-") { open($f, ">", $pidfile) or die "pid file: $!\n"; }
  my $blocked = POSIX::SigSet->new(POSIX::SIGHUP(), POSIX::SIGINT(), POSIX::SIGTERM());
  my $before = POSIX::SigSet->new();
  POSIX::sigprocmask(POSIX::SIG_BLOCK(), $blocked, $before);
  my $child = fork;
  if (defined $child && $child == 0) {
    $SIG{$_} = "DEFAULT" for keys %number;
    POSIX::sigprocmask(POSIX::SIG_SETMASK(), $before);
    setpgrp(0, 0); exec @ARGV or POSIX::_exit(127);
  }
  die "fork: $!\n" unless defined $child;
  $pid = $child; setpgrp($pid, $pid);
  POSIX::sigprocmask(POSIX::SIG_SETMASK(), $before);
  if ($f) { unless ((print {$f} "$pid\n") && close($f)) { $stop->(); exit 125; } }
  my $deadline = time + $seconds;
  until ($gone->()) {
    if (time >= $deadline) { $stop->(); exit 142; }
    if ($stopfile ne "-" && -e $stopfile) { $stop->(); exit 143; }
    if (getppid() != $parent) { $stop->(); exit 129; }
    select(undef, undef, undef, 0.2);
  }
  exit(($status & 127) ? 128 + ($status & 127) : $status >> 8);'
# The VM half's xcodebuild. After it, the same judgement as this Mac's settle runs, only written down: how
# many processes of its group are left after 15 s (the VM is cleaned anyway; review v6: Claude B-1, Codex
# B-2). `finish` prints the summary.
capped_group() {  # <seconds> <pid file or -> <command...>
  local seconds="$1" pidfile="$2" code=0; shift 2
  [[ "${pidfile}" != - ]] || pidfile="${RUN_DIR}/capped.pid"
  rm -f "${pidfile}"
  /usr/bin/perl -e "${CAPPED_PERL}" "${seconds}" "${pidfile}" - "$@" < /dev/null || code=$?
  if [[ -s "${pidfile}" ]]; then
    vrunner settle-report --pgid "$(cat "${pidfile}")" --log "${RUN_DIR}/settle.log" > /dev/null 2>&1 || true
  fi
  return "${code}"
}

# ============================================================================================
# Inside the VM (`test_mac.sh --in-vm <op> <run id> <VM UUID> ...`). Never on this Mac: before anything
# else, kern.hv_vmm_present is 1, hw.model is a VirtualMac and the IOPlatformUUID is the one the runner
# qualified, each read with an absolute path in the clean environment above. The run folder is
# ~/ntk/runs/<run id> (sources, DerivedData, results, logs).
# ============================================================================================

in_vm_main() {
  [[ "$(/usr/sbin/sysctl -n kern.hv_vmm_present 2>/dev/null)" == "1" ]] || { echo "Error: --in-vm runs only in the VM" >&2; exit 96; }
  case "$(/usr/sbin/sysctl -n hw.model 2>/dev/null)" in VirtualMac*) ;; *) echo "Error: --in-vm runs only in the VM" >&2; exit 96 ;; esac
  [[ $# -ge 3 && -n "$3" && "$(/usr/sbin/ioreg -rd1 -c IOPlatformExpertDevice | /usr/bin/awk -F'"' '/IOPlatformUUID/{print $4}')" == "$3" ]] \
    || { echo "Error: --in-vm runs only in the qualified VM" >&2; exit 96; }
  local op="$1" run_id="$2"; shift 3
  [[ "${run_id}" =~ ${RUN_ID_PATTERN} ]] || { echo "Error: malformed run id" >&2; exit 96; }
  RUNS="${HOME}/ntk/runs"
  RUN_DIR="${RUNS}/${run_id}"
  SRC="${RUN_DIR}/src/mac"
  DD_UI="${RUN_DIR}/dd-ui"
  DD_LIB="${RUN_DIR}/dd-lib"
  DD_CAPI="${RUN_DIR}/dd-capi"
  RES="${RUN_DIR}/results"
  LOGS="${RUN_DIR}/logs"
  FX="/private/tmp/ntk-uitest-${run_id}"
  STATE="${HOME}/ntk/state"
  # The result bundles of the VM's failed UI tests, kept until someone has written down what they say;
  # then they are removed by hand (they hold screenshots of the VM's screen). Never removed by a run.
  FAILED_KEEP="${HOME}/ntk/failed/${run_id}"
  # The profile of the run (--capi-ui), written into the run folder by the hand-over; none is the sample's.
  PROFILE=sample
  [[ ! -f "${RUN_DIR}/profile" ]] || PROFILE="$(/bin/cat "${RUN_DIR}/profile")"
  case "${PROFILE}" in
    sample)
      APP_NAME=MacLibraryExample; APP_ID="${SAMPLE_ID}"; UI_TARGET_NAME=MacLibraryExampleUITests
      UI_SCHEMES="MacLibraryExample MacLibrary"; TESTS_DIR="${SRC}/MacLibraryExample/MacLibraryExampleUITests"
      COVERAGE_DIR="${SRC}/MacLibraryExample/MacLibraryExample" ;;
    capi)
      APP_NAME=MacLibraryCApiUITestApp; APP_ID="${CAPI_UI_APP_ID}"; UI_TARGET_NAME=MacLibraryCApiUITests
      UI_SCHEMES="MacLibraryCApiUITestApp"; TESTS_DIR="${SRC}/MacLibraryCApiUITests"; COVERAGE_DIR="${SRC}/MacLibraryCApiUITestApp" ;;
    *) echo "Error: unknown profile of the run" >&2; exit 96 ;;
  esac
  UI_XCTEST_BINARY="${UI_TARGET_NAME}-Runner.app/Contents/PlugIns/${UI_TARGET_NAME}.xctest/Contents/MacOS/${UI_TARGET_NAME}"
  vrunner() { /usr/bin/python3 "${RUN_DIR}/runner/mac_ui_runner.py" --profile "${PROFILE}" "$@"; }
  mkdir -p "${RES}" "${LOGS}" "${STATE}"
  # The C ABI compiles with Xcode 26.6 only (as --capi): every xcodebuild and xcrun of a capi UI run uses it, checked
  # by the runner; the sample's runs keep the VM's default Xcode.
  if [[ "${PROFILE}" == capi ]]; then
    case "${op}" in
      build|enumerate|check-build|prepare|ui|coverage)
        CAPI_UI_DEVELOPER="$(capi_developer_dir)" || { echo "NTK-VM no Xcode 26.6 in the VM"; exit 1; }
        export DEVELOPER_DIR="${CAPI_UI_DEVELOPER}" ;;
    esac
  fi
  case "${op}" in
    clean) vm_clean "${run_id}" ;;
    tree-hash) vrunner tree-hash --dir "${RUN_DIR}/src" ;;
    # The copy's hashes come from shasum, not from the copied runner itself (review v5: Claude C-2).
    runner-hashes) printf '{"scripts/mac_ui_runner.py": "%s", "scripts/test_mac.sh": "%s"}\n' \
      "$(/usr/bin/shasum -a 256 "${RUN_DIR}/runner/mac_ui_runner.py" | /usr/bin/awk '{print $1}')" \
      "$(/usr/bin/shasum -a 256 "${RUN_DIR}/runner/test_mac.sh" | /usr/bin/awk '{print $1}')" ;;
    build) vm_build ;;
    enumerate) vm_enumerate "${DD_UI}" enumeration ;;
    enumerate-lib) vm_enumerate "${DD_LIB}" unit-enumeration ;;
    check-build) vm_check_build ;;
    prepare) vm_prepare ;;
    unit) vm_unit "$1" ;;
    capi-build) vm_capi_build "$1" ;;
    capi-unit) vm_capi_unit "$1" ;;
    ui) vm_ui "$1" ;;
    privacy-begin) vm_privacy_begin ;;
    privacy-end) vm_privacy_end ;;
    coverage) vm_coverage ;;
    finish) vm_finish "${1:-0}" ;;
    *) echo "Error: unknown op ${op}" >&2; exit 2 ;;
  esac
}

vm_restart_notification_ui() {  # 6b: NotificationCenter and usernoted, then 5 s once both are back
  killall NotificationCenter usernoted 2>/dev/null || true
  local i
  for i in $(seq 1 60); do
    pgrep -x NotificationCenter >/dev/null && pgrep -x usernoted >/dev/null && break
    sleep 0.5
  done
  sleep 5
  echo "NTK-VM restart notificationUI"
}

vm_stop_sample() {  # the app of the run's profile (the sample, or the C ABI's UI test app)
  pkill -x "${APP_NAME}" 2>/dev/null || true
  local i
  for i in $(seq 1 40); do pgrep -x "${APP_NAME}" >/dev/null || return 0; sleep 0.25; done
  return 1
}

vm_lsregister_outside() {  # <dump file>: the copies outside this run, one path a line; fails when the dump fails
  # A dump that fails or comes out empty is a failure, never "no copy" (TB-7 review v2 B-1): a working lsregister
  # always lists the system's own bundles.
  "${LSREGISTER}" -dump > "$1" 2>/dev/null || return 1
  [[ -s "$1" ]] || return 1
  vrunner lsregister --dump "$1" --run-root "${RUN_DIR}" --paths
}

vm_unregister_outside() {  # U-21 (VM): every registered copy of the sample and the runner outside this run
  local dump="${LOGS}/lsregister.txt" paths path left
  if ! paths="$(vm_lsregister_outside "${dump}")"; then
    rm -f "${dump}"
    echo "NTK-VM prepare failed (lsregister -dump)"
    exit 1
  fi
  while IFS= read -r path; do
    [[ -n "${path}" ]] || continue
    if ! "${LSREGISTER}" -u "${path}" >/dev/null 2>&1; then
      rm -f "${dump}"
      echo "NTK-VM prepare failed (lsregister -u of a copy outside this run)"
      exit 1
    fi
    echo "NTK-VM unregistered a copy outside this run"
  done <<< "${paths}"
  # The removals are checked, not assumed (TB-7 review v1 A-1): no copy outside this run may stay registered, or a
  # notification could wake another copy.
  if ! left="$(vm_lsregister_outside "${dump}")"; then
    rm -f "${dump}"
    echo "NTK-VM prepare failed (lsregister -dump)"
    exit 1
  fi
  rm -f "${dump}"
  if [[ -n "${left}" ]]; then
    echo "NTK-VM prepare failed ($(printf '%s\n' "${left}" | wc -l | tr -d ' ') registered copies outside this run stayed)"
    exit 1
  fi
}

vm_clean() {  # the previous runs: their processes, the preview setting they may have left, their folders
  local current="$1" folder
  pkill -x xcodebuild 2>/dev/null || true
  vm_stop_sample || true
  # A previous run of the other profile may have left its app.
  pkill -x MacLibraryExample 2>/dev/null || true
  pkill -x MacLibraryCApiUITestApp 2>/dev/null || true
  pkill -x Mail 2>/dev/null || true
  # Processes started from a previous run's folder (not this run's, which runs this script).
  local pid
  for pid in $(pgrep -f "${RUNS}/" || true); do
    ps -o args= -p "${pid}" 2>/dev/null | grep -qF "${RUNS}/${current}" || kill "${pid}" 2>/dev/null || true
  done
  if [[ -f "${STATE}/privacy-original" ]]; then
    # A run stopped inside the paste privacy stage: put the setting back as it was before it.
    if [[ "$(cat "${STATE}/privacy-original")" == "absent" ]]; then
      defaults delete "${SAMPLE_ID}" "${PREVIEW_KEY}" >/dev/null 2>&1 || true
    fi
    rm -f "${STATE}/privacy-original"
    echo "NTK-VM restored the paste privacy setting a stopped run left"
  fi
  for folder in "${RUNS}"/*; do
    [[ -d "${folder}" && "$(basename "${folder}")" != "${current}" ]] || continue
    rm -rf "${folder}"
    echo "NTK-VM removed a previous run folder"
  done
  rm -rf /private/tmp/ntk-uitest-* 2>/dev/null || true
  rm -f "${VM_GATE_MARKER}"
  echo "NTK-VM clean"
}

vm_build() {
  local scheme dd log
  cd "${SRC}"
  [[ "${PROFILE}" != capi ]] || echo "NTK-VM ui xcode $(xcodebuild -version 2>/dev/null | sed -n '1s/^Xcode //p')"
  for scheme in ${UI_SCHEMES}; do
    if [[ "${scheme}" == MacLibrary ]]; then dd="${DD_LIB}"; else dd="${DD_UI}"; fi
    log="${LOGS}/build-${scheme}.log"
    if ! capped_group 2400 - xcodebuild build-for-testing -workspace MacWorkspace.xcworkspace -scheme "${scheme}" \
        -destination "${DESTINATION}" -derivedDataPath "${dd}" CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual \
        DEVELOPMENT_TEAM= PROVISIONING_PROFILE_SPECIFIER= > "${log}" 2>&1; then
      echo "NTK-VM build failed ${scheme} errors=$(grep -c ' error: ' "${log}" || true)"
      exit 1
    fi
    if [[ "$(ls "${dd}"/Build/Products/*.xctestrun 2>/dev/null | wc -l | tr -d ' ')" != "1" ]]; then
      echo "NTK-VM build failed ${scheme}: not exactly one .xctestrun"
      exit 1
    fi
    echo "NTK-VM build ok ${scheme} warnings=$(grep ' warning: ' "${log}" | grep -v appintentsmetadataprocessor | sort -u | wc -l | tr -d ' ')"
  done
}

xctestrun_of() { ls "$1"/Build/Products/*.xctestrun; }

# The C ABI's tests (--capi; C ABI design part 2, 12.1 and 12.5). The variant is one of four: no sanitizer, ASan,
# TSan, and x86_64 under Rosetta (no sanitizer). Each has its own DerivedData, so that what a variant built is what it
# runs.
#
# The C ABI compiles with Xcode 26.6 only (`@c`; part 2, 5.6), and the macOS 15 VM's default Xcode is 26.3, which its
# profile qualifies for the sample's and the library's runs and keeps. So the C ABI's xcodebuild and xcrun, and only
# they, run with DEVELOPER_DIR set to the first of these that `xcodebuild -version` says is 26.6 (the runner decides);
# none is a failure of the variant (TB-2 review v1 A-2).
CAPI_DEVELOPER_DIRS="/Applications/Xcode26.6.app/Contents/Developer /Applications/Xcode.app/Contents/Developer"
capi_developer_dir() {  # the developer dir of Xcode 26.6 in the VM on stdout, or a failure
  local dir version
  for dir in ${CAPI_DEVELOPER_DIRS}; do
    [[ -x "${dir}/usr/bin/xcodebuild" ]] || continue
    # sed reads to the end: with head, xcodebuild could die of SIGPIPE and pipefail fail the line (3 in 40 in the
    # macOS 26 VM, 2026-12-05).
    version="$(/usr/bin/env DEVELOPER_DIR="${dir}" xcodebuild -version 2>/dev/null | sed -n 1p)" || version=""
    if vrunner capi-xcode-check --version "${version}" > /dev/null; then
      echo "${dir}"
      return 0
    fi
  done
  return 1
}

capi_variant_args() {  # <variant>: the xcodebuild arguments of that variant, one per line
  case "$1" in
    normal) echo "-destination"; echo "${DESTINATION}" ;;
    asan) echo "-destination"; echo "${DESTINATION}"; echo "-enableAddressSanitizer"; echo "YES" ;;
    tsan) echo "-destination"; echo "${DESTINATION}"; echo "-enableThreadSanitizer"; echo "YES" ;;
    x86_64) echo "-destination"; echo "platform=macOS,arch=x86_64" ;;
    *) echo "Error: unknown variant $1" >&2; exit 2 ;;
  esac
}

vm_capi_build() {  # <variant>
  local variant="$1" log developer version args=()
  while IFS= read -r arg; do args+=("${arg}"); done < <(capi_variant_args "${variant}")
  [[ ${#args[@]} -gt 0 ]] || exit 2
  developer="$(capi_developer_dir)" || { echo "NTK-VM capi build failed ${variant}: no Xcode 26.6 in the VM"; exit 1; }
  # The Xcode checked and used, apart from the VM's default, for this Mac's display and summary (TB-2 review v2 B).
  # Not head: SIGPIPE and pipefail made errexit end this step before any output (see capi_developer_dir). A failed
  # read leaves it empty, which this Mac reports as no build with Xcode 26.6.
  version="$(/usr/bin/env DEVELOPER_DIR="${developer}" xcodebuild -version 2>/dev/null | sed -n 1p)" || version=""
  echo "NTK-VM capi xcode ${version#Xcode }"
  cd "${SRC}"
  log="${LOGS}/capi-build-${variant}.log"
  if ! capped_group 2400 - /usr/bin/env DEVELOPER_DIR="${developer}" xcodebuild build-for-testing -workspace MacWorkspace.xcworkspace -scheme MacLibraryCApi \
      "${args[@]}" -derivedDataPath "${DD_CAPI}-${variant}" CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual \
      DEVELOPMENT_TEAM= PROVISIONING_PROFILE_SPECIFIER= > "${log}" 2>&1; then
    echo "NTK-VM capi build failed ${variant} errors=$(grep -c ' error: ' "${log}" || true)"
    exit 1
  fi
  if [[ "$(ls "${DD_CAPI}-${variant}"/Build/Products/*.xctestrun 2>/dev/null | wc -l | tr -d ' ')" != "1" ]]; then
    echo "NTK-VM capi build failed ${variant}: not exactly one .xctestrun"
    exit 1
  fi
  echo "NTK-VM capi build ok ${variant} warnings=$(grep ' warning: ' "${log}" | grep -v appintentsmetadataprocessor | sort -u | wc -l | tr -d ' ')"
}

vm_capi_unit() {  # <variant>: one JSON record of the variant on stdout (mac_ui_runner.py capi-unit-record)
  local variant="$1" code=0 args=() products developer
  while IFS= read -r arg; do args+=("${arg}"); done < <(capi_variant_args "${variant}")
  [[ ${#args[@]} -gt 0 ]] || exit 2
  developer="$(capi_developer_dir)" || exit 1
  products="${DD_CAPI}-${variant}/Build/Products/Debug"
  rm -rf "${RES}/capi-${variant}.xcresult"
  # NTK_HOST=vm: the tests and their host start only in the VM (`VMGate`; the host app and every test class check it).
  capped_group 3600 - /usr/bin/env DEVELOPER_DIR="${developer}" TEST_RUNNER_NTK_HOST=vm xcodebuild test-without-building -xctestrun "$(xctestrun_of "${DD_CAPI}-${variant}")" "${args[@]}" \
    -resultBundlePath "${RES}/capi-${variant}.xcresult" -parallel-testing-enabled NO \
    > "${LOGS}/capi-${variant}.log" 2>&1 || code=$?
  vm_xcresult_json "${RES}/capi-${variant}.xcresult" "${RES}/capi-${variant}"
  /usr/bin/env DEVELOPER_DIR="${developer}" xcrun otool -L "${products}/MacLibraryCApi.framework/MacLibraryCApi" \
    > "${LOGS}/capi-${variant}-otool-capi.txt" 2>&1 || true
  /usr/bin/env DEVELOPER_DIR="${developer}" xcrun otool -L "${products}/MacLibrary.framework/MacLibrary" \
    > "${LOGS}/capi-${variant}-otool-library.txt" 2>&1 || true
  vrunner capi-unit-record --variant "${variant}" \
    --summary-json "${RES}/capi-${variant}-summary.json" --exit-code "${code}" --log "${LOGS}/capi-${variant}.log" \
    --otool "${LOGS}/capi-${variant}-otool-capi.txt" --otool "${LOGS}/capi-${variant}-otool-library.txt"
}

vm_enumerate() {  # <DerivedData> <name>: the tests of that build's .xctestrun, as JSON on stdout
  local dd="$1" name="$2"
  rm -rf "${RES}/${name}.xcresult" "${RUN_DIR}/${name}.json"
  if ! capped_group 600 - xcodebuild test-without-building -xctestrun "$(xctestrun_of "${dd}")" \
      -destination "${DESTINATION}" -enumerate-tests -test-enumeration-style flat -test-enumeration-format json \
      -test-enumeration-output-path "${RUN_DIR}/${name}.json" -resultBundlePath "${RES}/${name}.xcresult" \
      > "${LOGS}/${name}.log" 2>&1; then
    echo "NTK-VM enumerate failed" >&2
    exit 1
  fi
  cat "${RUN_DIR}/${name}.json"
}

vm_check_build() {
  local products="${DD_UI}/Build/Products/Debug" binary
  binary="${products}/${UI_XCTEST_BINARY}"
  xcrun otool -arch arm64 -ov "${binary}" > "${LOGS}/otool-ov.txt"
  xcrun otool -arch arm64 -l "${binary}" > "${LOGS}/otool-l.txt"
  vrunner check-build --products "${products}" --tests-dir "${TESTS_DIR}" --enumeration "${RUN_DIR}/enumeration.json" \
    --otool-objc "${LOGS}/otool-ov.txt" --otool-load "${LOGS}/otool-l.txt"
}

# The notification settings of the VM (each app's permission and dnd_prefs). macOS 15: com.apple.ncprefs, written as
# a file (as before). macOS 26 (2026-11-28 in the 26 VM): the preferences of usernoted's group container, and a file
# written directly is undone by usernoted, so they are changed through cfprefsd (`defaults export` and `import` of
# the file's path).
NC_GROUP_PREFS="Library/Group Containers/group.com.apple.usernoted/Library/Preferences/group.com.apple.usernoted.plist"
vm_os_major() {
  /usr/bin/sw_vers -productVersion | /usr/bin/cut -d. -f1
}
# macOS 26: `dnd-off` sets dnd_prefs.dndMirrored to false; `drop <bundle id>` removes that app's entry; `has <bundle
# id>` reads only and exits 0 when the entry is there, 1 when the settings were read and it is not, and 2 when they
# could not be read or parsed (vm26 review v1 A-3: a read that failed is never "not there").
vm_nc_group() {  # dnd-off | drop <bundle id> | has <bundle id>
  local prefs="${HOME}/${NC_GROUP_PREFS}" rc=0 program
  program='import plistlib, sys
mode = sys.argv[1]
try:
    d = plistlib.loads(sys.stdin.buffer.read())
    assert isinstance(d, dict) and isinstance(d.get("apps", []), list)
except Exception:
    sys.exit(2)
if mode == "has":
    sys.exit(0 if any(a.get("bundle-id") == sys.argv[2] for a in d.get("apps", [])) else 1)
if mode == "dnd-off":
    dp = plistlib.loads(d["dnd_prefs"])
    dp["dndMirrored"] = False
    d["dnd_prefs"] = plistlib.dumps(dp, fmt=plistlib.FMT_BINARY)
elif mode == "drop":
    d["apps"] = [a for a in d.get("apps", []) if a.get("bundle-id") != sys.argv[2]]
else:
    sys.exit(2)
sys.stdout.buffer.write(plistlib.dumps(d))'
  if [[ "$1" == has ]]; then
    /usr/bin/defaults export "${prefs}" "${RUN_DIR}/nc-group-read.plist" || { rm -f "${RUN_DIR}/nc-group-read.plist"; return 2; }
    /usr/bin/python3 -c "${program}" "$@" < "${RUN_DIR}/nc-group-read.plist" || rc=$?
    rm -f "${RUN_DIR}/nc-group-read.plist"
    case "${rc}" in 0|1) return "${rc}" ;; *) return 2 ;; esac
  fi
  /usr/bin/defaults export "${prefs}" - | /usr/bin/python3 -c "${program}" "$@" > "${RUN_DIR}/nc-group-prefs.plist" || rc=1
  [[ "${rc}" == 0 ]] && { /usr/bin/defaults import "${prefs}" "${RUN_DIR}/nc-group-prefs.plist" || rc=1; }
  rm -f "${RUN_DIR}/nc-group-prefs.plist"
  return "${rc}"
}

# macOS 15 and 26 (2026-11-29, found in the 26 VM): notifications of other apps left in Notification Center (Tips, Software Update)
# stay in its list at the top right; with them there Notification Center put some of the sample's notifications only
# into its list (9 of 20 without a banner; 0 of 20 once they were gone) and their list covered the panels' items
# (D8, D10). The VM's own records of every app but the sample are removed before the run (VM only; the records are
# synthetic system notices), then Notification Center is started again by the caller.
vm_nc_drop_other_apps() {
  local db="${HOME}/Library/Group Containers/group.com.apple.usernoted/db2/db" left
  [[ -f "${db}" ]] || { echo "NTK-VM prepare failed (no notification records)"; exit 1; }
  /usr/bin/sqlite3 "${db}" "delete from record where app_id in (select app_id from app where identifier != '${APP_ID}');" \
    || { echo "NTK-VM prepare failed (notification records)"; exit 1; }
  left="$(/usr/bin/sqlite3 "${db}" "select count(*) from record r join app a on r.app_id = a.app_id where a.identifier != '${APP_ID}';")"
  [[ "${left}" == 0 ]] || { echo "NTK-VM prepare failed (${left} notification records of other apps left)"; exit 1; }
  killall usernoted 2>/dev/null || true
  echo "NTK-VM other apps' notifications removed"
}

vm_prepare() {
  # U-20: banners show while XCUITest records the screen.
  if [[ "$(vm_os_major)" -ge 26 ]]; then
    vm_nc_group dnd-off || { echo "NTK-VM prepare failed (dnd_prefs)"; exit 1; }
  else
  /usr/bin/python3 - <<'PY'
import os, plistlib
p = os.path.expanduser("~/Library/Preferences/com.apple.ncprefs.plist")
d = plistlib.load(open(p, "rb"))
dp = plistlib.loads(d["dnd_prefs"])
dp["dndMirrored"] = False
d["dnd_prefs"] = plistlib.dumps(dp, fmt=plistlib.FMT_BINARY)
plistlib.dump(d, open(p, "wb"), fmt=plistlib.FMT_BINARY)
PY
  killall cfprefsd 2>/dev/null || true
  fi
  # 15 and 26 (2026-11-29: the 15 VM held Tips and the decoy probe's notifications as well).
  vm_nc_drop_other_apps
  vm_restart_notification_ui
  vm_stop_sample || true
  pkill -x Mail 2>/dev/null || true
  vm_unregister_outside
  # U-11: the fixture, made anew without following any link, and its manifest before the run.
  vrunner fixture-create --dir "${FX}"
  vrunner fixture-manifest --dir "${FX}" > "${RUN_DIR}/fixture-before.json"
  vrunner copy-mark --app "${DD_UI}/Build/Products/Debug/${APP_NAME}.app" > "${RUN_DIR}/expected-copy.txt"
  if [[ "${PROFILE}" == capi ]]; then
    # The marker anew, created only where nothing is (noclobber: a link or a file there is not followed or reused).
    rm -f "${VM_GATE_MARKER}"
    ( umask 077; set -C; printf 'ntk-vm-gate %s\n' "${run_id}" > "${VM_GATE_MARKER}" ) \
      || { echo "NTK-VM prepare failed (the gate's marker)"; exit 1; }
  fi
  echo "NTK-VM prepared"
}

vm_xcresult_json() {  # <bundle> <out prefix>
  xcrun xcresulttool get test-results tests --path "$1" > "$2-tests.json" 2>/dev/null || rm -f "$2-tests.json"
  xcrun xcresulttool get test-results summary --path "$1" > "$2-summary.json" 2>/dev/null || rm -f "$2-summary.json"
}

vm_unit() {
  local index="$1" target xctestrun code=0 args
  target="$(/usr/bin/python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["unitInvocations"][int(sys.argv[2])]["target"])' "${RUN_DIR}/plan.json" "${index}")"
  if [[ "${target}" == MacLibraryTests ]]; then xctestrun="$(xctestrun_of "${DD_LIB}")"; else xctestrun="$(xctestrun_of "${DD_UI}")"; fi
  # The names are read on their own, so that a failed or empty lookup stops instead of running everything.
  args="$(vrunner only-testing --plan "${RUN_DIR}/plan.json" --unit "${index}")" || exit 1
  [[ -n "${args}" ]] || exit 1
  rm -rf "${RES}/unit-${index}.xcresult"
  # shellcheck disable=SC2086
  capped_group 1800 - xcodebuild test-without-building -xctestrun "${xctestrun}" -destination "${DESTINATION}" \
    ${args} -resultBundlePath "${RES}/unit-${index}.xcresult" -parallel-testing-enabled NO \
    > "${LOGS}/unit-${index}.log" 2>&1 || code=$?
  vm_xcresult_json "${RES}/unit-${index}.xcresult" "${RES}/unit-${index}"
  vrunner unit-record --plan "${RUN_DIR}/plan.json" --index "${index}" --tests-json "${RES}/unit-${index}-tests.json" \
    --summary-json "${RES}/unit-${index}-summary.json" --exit-code "${code}" --tests-dir "${TESTS_DIR}"
}

vm_reset_permission() {  # U-7 (VM): the run's app stopped, its entry gone from the notification settings, up to 3 tries
  vm_stop_sample || true
  local attempt
  for attempt in 1 2 3; do
    if [[ "$(vm_os_major)" -ge 26 ]]; then
      vm_nc_group drop "${APP_ID}" || continue
      killall usernoted NotificationCenter 2>/dev/null || true
      sleep 3
      local found=0
      vm_nc_group has "${APP_ID}" || found=$?
      if [[ "${found}" == 1 ]]; then
        echo "NTK-VM permission reset attempt=${attempt}"
        return 0
      fi
      [[ "${found}" == 2 ]] && echo "NTK-VM permission reset could not read the settings (attempt ${attempt})"
      continue
    fi
    /usr/bin/python3 - "${APP_ID}" <<'PY'
import os, plistlib, sys
p = os.path.expanduser("~/Library/Preferences/com.apple.ncprefs.plist")
d = plistlib.load(open(p, "rb"))
d["apps"] = [a for a in d.get("apps", []) if a.get("bundle-id") != sys.argv[1]]
plistlib.dump(d, open(p, "wb"), fmt=plistlib.FMT_BINARY)
PY
    killall cfprefsd usernoted NotificationCenter 2>/dev/null || true
    sleep 2
    if ! defaults read com.apple.ncprefs apps 2>/dev/null | grep -qF "${APP_ID}"; then
      echo "NTK-VM permission reset attempt=${attempt}"
      return 0
    fi
  done
  echo "NTK-VM permission reset failed"
  return 1
}

vm_ui() {
  local index="$1" line stage name timeout prepare after class code=0 timed_out=0 args failed
  line="$(vrunner invocations --plan "${RUN_DIR}/plan.json" | awk -F'\t' -v i="${index}" '$1 == i')"
  IFS=$'\t' read -r _ stage name timeout prepare after class <<< "${line}"
  case ",${prepare}," in
    *,ncreset,*) vm_reset_permission || echo "{\"test\": \"${UI_TARGET_NAME}/${name}#permissionReset\", \"result\": \"failed\", \"codes\": [\"NTK-RUNNER:permissionReset\"]}" ;;
  esac
  case ",${prepare}," in *,ncui,*) vm_restart_notification_ui ;; esac
  args="$(vrunner only-testing --plan "${RUN_DIR}/plan.json" --index "${index}")" || exit 1
  [[ -n "${args}" ]] || exit 1
  rm -rf "${RES}/ui-${index}.xcresult"
  # shellcheck disable=SC2086
  TEST_RUNNER_NTK_HOST=vm \
  TEST_RUNNER_NTK_ALLOW="notification,ncsettings,settings,badge,clipboard,pasteprivacy,sharepicker,realservice,panels,coldstart" \
  TEST_RUNNER_NTK_FIXTURE_DIR="${FX}" TEST_RUNNER_NTK_EXPECTED_COPY="$(cat "${RUN_DIR}/expected-copy.txt")" \
    capped_group "${timeout}" - xcodebuild test-without-building -xctestrun "$(xctestrun_of "${DD_UI}")" \
    -destination "${DESTINATION}" ${args} -resultBundlePath "${RES}/ui-${index}.xcresult" "${TIME_FLAGS[@]}" \
    > "${LOGS}/ui-${index}.log" 2>&1 || code=$?
  [[ "${code}" == 142 ]] && timed_out=1
  vm_xcresult_json "${RES}/ui-${index}.xcresult" "${RES}/ui-${index}"
  vrunner record --plan "${RUN_DIR}/plan.json" --index "${index}" --tests-json "${RES}/ui-${index}-tests.json" \
    --summary-json "${RES}/ui-${index}-summary.json" --exit-code "${code}" --timed-out "${timed_out}" \
    --tests-dir "${TESTS_DIR}" | tee "${RES}/ui-${index}.records"
  failed=0
  grep -q '"result": "failed"' "${RES}/ui-${index}.records" && failed=1
  if [[ "${failed}" == 1 && -d "${RES}/ui-${index}.xcresult" ]]; then
    mkdir -p "${FAILED_KEEP}"
    cp -R "${RES}/ui-${index}.xcresult" "${FAILED_KEEP}/"
    cp "${LOGS}/ui-${index}.log" "${FAILED_KEEP}/" 2>/dev/null || true
  fi
  # 6b: a notification test that failed may leave a banner expanded in the list; restart before the next. The classes
  # are the profile's notification and permission classes (the runner's `notification-class`; TB-6 review v1 B-2).
  if [[ "${failed}" == 1 ]] && vrunner notification-class --class "${class}"; then
    vm_restart_notification_ui
  fi
  case ",${after}," in *,stopMail,*) pkill -x Mail 2>/dev/null || true ;; esac
  vm_stop_sample || true
}

vm_privacy_begin() {  # U-12: the preview setting of the sample, and what it was before
  vm_stop_sample || true
  if defaults read "${SAMPLE_ID}" "${PREVIEW_KEY}" >/dev/null 2>&1; then
    echo "NTK-VM privacy setting already present; not starting the stage"
    exit 1
  fi
  echo absent > "${STATE}/privacy-original"
  defaults write "${SAMPLE_ID}" "${PREVIEW_KEY}" -bool yes
  echo "NTK-VM privacy begin"
}

vm_privacy_end() {
  vm_stop_sample || true
  defaults delete "${SAMPLE_ID}" "${PREVIEW_KEY}" >/dev/null 2>&1 || true
  if defaults read "${SAMPLE_ID}" "${PREVIEW_KEY}" >/dev/null 2>&1; then
    echo '{"test": "MacLibraryExampleUITests#privacyRestore", "result": "failed", "codes": ["NTK-RUNNER:privacyRestore"]}'
    exit 1
  fi
  rm -f "${STATE}/privacy-original"
  echo '{"test": "MacLibraryExampleUITests#privacyRestore", "result": "passed", "codes": []}'
}

vm_coverage() {
  local bundle n=0
  rm -rf "${RES}/attachments"
  mkdir -p "${RES}/attachments"
  for bundle in "${RES}"/ui-*.xcresult; do
    [[ -d "${bundle}" ]] || continue
    n=$((n + 1))
    xcrun xcresulttool export attachments --path "${bundle}" --output-path "${RES}/attachments/${n}" >/dev/null 2>&1 || true
  done
  vrunner coverage --plan "${RUN_DIR}/plan.json" --sample-dir "${COVERAGE_DIR}" \
    --attachments-root "${RES}/attachments"
}

vm_finish() {
  local keep="$1" app
  # Only a run that prepared the fixture compares it (an enumeration for this Mac's plan did not).
  if [[ -f "${RUN_DIR}/fixture-before.json" ]]; then
    if [[ -d "${FX}" ]] && vrunner fixture-manifest --dir "${FX}" > "${RUN_DIR}/fixture-after.json"; then
      vrunner fixture-compare --before "${RUN_DIR}/fixture-before.json" --after "${RUN_DIR}/fixture-after.json"
    else
      echo "{\"test\": \"${UI_TARGET_NAME}#fixture\", \"result\": \"failed\", \"codes\": [\"NTK-RUNNER:fixture\"]}"
    fi
  fi
  [[ -f "${RUN_DIR}/settle.log" ]] && vrunner settle-summary --log "${RUN_DIR}/settle.log"
  if [[ -d "${FAILED_KEEP}" ]]; then
    echo "NTK-VM kept $(ls -d "${FAILED_KEEP}"/*.xcresult 2>/dev/null | wc -l | tr -d ' ') failed result bundle(s) under ~/ntk/failed in the VM; remove them once written down"
  fi
  vm_stop_sample || true
  pkill -x Mail 2>/dev/null || true
  for app in "${DD_UI}/Build/Products/Debug/${APP_NAME}.app" \
             "${DD_UI}/Build/Products/Debug/${UI_TARGET_NAME}-Runner.app"; do
    [[ -d "${app}" ]] && "${LSREGISTER}" -u "${app}" >/dev/null 2>&1 || true
  done
  rm -rf "${FX}"
  rm -f "${VM_GATE_MARKER}"
  if [[ "${keep}" == 1 ]]; then
    echo "NTK-VM kept the run folder"
  else
    rm -rf "${RUN_DIR}"
    echo "NTK-VM removed the run folder"
  fi
}


# ============================================================================================
# On this Mac.
# ============================================================================================

# The run on this Mac starts in main (at the end of this file).

# --- The VM: qualification, identity and the commands sent to it ------------------------------

vm_ssh_raw() {
  ssh -F /dev/null -i "${VM_KEYS}/id_ed25519" -o UserKnownHostsFile="${VM_KEYS}/known_hosts" -o StrictHostKeyChecking=yes \
    -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=30 -o ServerAliveCountMax=10 \
    -o LogLevel=ERROR "admin@${VM_IP}" "$@"
}

# Every command after the qualification first checks, on this Mac, that tart still runs the VM with
# --no-clipboard and no shared folder (Claude B-2), and in the VM that it is the one that was qualified:
# the same IOPlatformUUID and the same boot (6.3 "同一性の束ね"): the same kern.bootsessionuuid, which a boot
# makes anew, and kern.boottime within seconds (runner review v7: Codex B-2).
vm_ssh() {
  ps -axo args= | runner tart-check --ps - --vm "${VM_NAME}" || exit 96
  vm_ssh_raw "u=\$(/usr/sbin/ioreg -rd1 -c IOPlatformExpertDevice | /usr/bin/awk -F'\"' '/IOPlatformUUID/{print \$4}'); \
b=\$(/usr/sbin/sysctl -n kern.boottime | /usr/bin/sed -E 's/^\\{ sec = ([0-9]+),.*/\\1/'); \
s=\$(/usr/sbin/sysctl -n kern.bootsessionuuid); \
$(vm_identity_check) || { echo 'Error: the VM is not the one that was qualified' >&2; exit 96; }; $*"
}

# The check the VM runs on `u` (its IOPlatformUUID), `s` (its kern.bootsessionuuid) and `b` (the seconds of its
# kern.boottime): the UUID and the boot session exactly, and kern.boottime within VM_BOOT_SLACK seconds. The UUID
# is what tells the VMs apart; the boot session tells boots apart (a new one at every boot). The guest's clock is
# adjusted while it runs, and that moves kern.boottime across a second's edge (2026-11-28: …503.017 → …502.948),
# so the seconds alone never prove the same boot (runner review v7: Codex B-2). A `b` that is not a number is
# another VM too.
VM_BOOT_SLACK="5"
vm_identity_check() {
  printf '%s' "case \"\$b\" in ''|*[!0-9]*) b=-1 ;; esac; [ \"\$u\" = '${VM_UUID}' ] && [ \"\$s\" = '${VM_SESSION}' ] && \
[ -n \"\$s\" ] && [ \"\$b\" -ge 0 ] && \
[ \$((b - ${VM_BOOT})) -ge -${VM_BOOT_SLACK} ] && [ \$((b - ${VM_BOOT})) -le ${VM_BOOT_SLACK} ]"
}

vm_op() {  # <op> <run id> [args...]: the in-VM half of this script (stdin is not the caller's)
  local op="$1" id="$2"; shift 2
  vm_ssh "bash \"\$HOME/ntk/runs/${id}/runner/test_mac.sh\" --in-vm ${op} ${id} ${VM_UUID} $*" < /dev/null
}

json_lines() { grep '^{' "$1" || true; }

vm_qualify() {
  local facts="${PRIVATE}/vm-facts.txt"
  [[ -f "${VM_KEYS}/id_ed25519" && -f "${VM_KEYS}/known_hosts" ]] || fail "the VM's own ssh key and known_hosts are missing"
  tart list --format json > /dev/null 2>&1 || fail "tart is not available"
  VM_IP="$(tart ip "${VM_NAME}" 2>/dev/null)" || fail "the VM ${VM_NAME} is not running (tart ip)"
  [[ "${VM_IP}" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "unexpected address of the VM"
  vm_ssh_raw 'bash -s' > "${facts}" <<'EOS'
echo "hvVmmPresent=$(/usr/sbin/sysctl -n kern.hv_vmm_present 2>/dev/null)"
echo "hwModel=$(/usr/sbin/sysctl -n hw.model 2>/dev/null)"
echo "vmBoottime=$(/usr/sbin/sysctl -n kern.boottime | /usr/bin/sed -E 's/^\{ sec = ([0-9]+),.*/\1/')"
echo "bootSession=$(/usr/sbin/sysctl -n kern.bootsessionuuid 2>/dev/null)"
echo "osVersion=$(sw_vers -productVersion)"
echo "osBuild=$(sw_vers -buildVersion)"
if defaults read MobileMeAccounts Accounts >/dev/null 2>&1; then echo "mobileMeAccounts=present"; else echo "mobileMeAccounts=absent"; fi
sqlite3 -separator '|' "$HOME/Library/Accounts/Accounts4.sqlite" \
  "select t.ZIDENTIFIER, a.ZAUTHENTICATED from ZACCOUNT a left join ZACCOUNTTYPE t on a.ZACCOUNTTYPE = t.Z_PK;" 2>/dev/null \
  | sed 's/^/account=/'
echo "virtiofsMounts=$(mount | grep -c virtiofs)"
xcodebuild -version 2>/dev/null | awk 'NR==1{print "xcodeVersion="$2} NR==2{print "xcodeBuild="$3}'
echo "language=$(defaults read -g AppleLanguages 2>/dev/null | sed -n 2p | tr -d ' ",')"
echo "platformUUID=$(/usr/sbin/ioreg -rd1 -c IOPlatformExpertDevice | /usr/bin/awk -F'"' '/IOPlatformUUID/{print $4}')"
echo "macAddress=$(/sbin/ifconfig en0 2>/dev/null | /usr/bin/awk '/ether/{print $2}')"
echo "arch=$(uname -m)"
EOS
  python3 - "${facts}" "${PRIVATE}/vm-facts.json" <<'PY'
import json, sys
facts = {"accounts": []}
for line in open(sys.argv[1], encoding="utf-8"):
    key, _, value = line.rstrip("\n").partition("=")
    if key == "account":
        kind, _, authenticated = value.partition("|")
        facts["accounts"].append({"type": kind, "authenticated": authenticated})
    elif key:
        facts[key] = value
json.dump(facts, open(sys.argv[2], "w"))
PY
  # The tart VM of that name and the ssh peer are the same machine: tart's MAC address of the VM equals the
  # peer's en0 (Codex v2 B-2). tart's own file is read, never written.
  python3 - "${PRIVATE}/vm-facts.json" "${ACCOUNT_HOME}/.tart/vms/${VM_NAME}/config.json" <<'PY'
import json, sys
facts = json.load(open(sys.argv[1]))
try:
    facts["tartMacAddress"] = json.load(open(sys.argv[2])).get("macAddress", "")
except (OSError, ValueError):
    facts["tartMacAddress"] = ""
json.dump(facts, open(sys.argv[1], "w"))
PY
  ps -axo args= | runner vm-qualify --facts "${PRIVATE}/vm-facts.json" --ps - --vm "${VM_NAME}" \
    --out "${OUT}/vm-qualification.json" --uuid-out "${PRIVATE}/vm-id" --qualification "${QUALIFICATION}" \
    --where "${VM_WHERE}"
  IFS=$'\t' read -r VM_UUID VM_BOOT VM_SESSION < "${PRIVATE}/vm-id"
  VM_OS="$(python3 -c 'import json,sys; f=json.load(open(sys.argv[1])); print(f["osVersion"], f["osBuild"], f["arch"], f["language"], f["xcodeVersion"], sep="\t")' "${PRIVATE}/vm-facts.json")"
  rm -f "${facts}" "${PRIVATE}/vm-facts.json" "${PRIVATE}/vm-id"
}

vm_push() {  # 6.3 step 1: mac/ as git would hand it over, and the runner, by tar over ssh
  local list="${PRIVATE}/files"
  vm_ssh "mkdir -p \"\$HOME/ntk/runs/${RUN_ID}/src\" \"\$HOME/ntk/runs/${RUN_ID}/runner\""
  runner file-list --repo "${ROOT_DIR}" > "${list}"
  (cd "${ROOT_DIR}" && COPYFILE_DISABLE=1 tar --null -T "${list}" -cf -) | \
    vm_ssh "tar -xf - -C \"\$HOME/ntk/runs/${RUN_ID}/src\""
  # The runner goes from a snapshot taken once; its hashes are what the plan and the baseline name, after
  # the VM's copy is checked against them (review v4: Codex A-3).
  rm -rf "${PRIVATE}/runner-snapshot"
  mkdir "${PRIVATE}/runner-snapshot"
  cp "${ROOT_DIR}/scripts/mac_ui_runner.py" "${ROOT_DIR}/scripts/test_mac.sh" "${ROOT_DIR}/scripts/mac_unit_audit.json" \
    "${PRIVATE}/runner-snapshot/"
  runner runner-hashes --dir "${PRIVATE}/runner-snapshot" > "${PRIVATE}/runner-files.json"
  (cd "${PRIVATE}/runner-snapshot" && COPYFILE_DISABLE=1 tar -cf - mac_ui_runner.py test_mac.sh) | \
    vm_ssh "tar -xf - -C \"\$HOME/ntk/runs/${RUN_ID}/runner\""
  printf '%s\n' "${PROFILE}" | vm_ssh "cat > \"\$HOME/ntk/runs/${RUN_ID}/profile\""
  echo "[vm] handed over $(tr -cd '\0' < "${list}" | wc -c | tr -d ' ') files of mac/ and the runner"
  rm -f "${list}"
}

vm_send_plan() {
  vm_ssh "cat > \"\$HOME/ntk/runs/${RUN_ID}/plan.json\"" < "$1"
}

vm_enumeration() {  # <HEAD> <mac tree>: 6.3 steps 0-3 in the VM: qualification, hand-over, build, both enumerations
  local head="$1" mac_tree="$2"
  vm_qualify
  vm_push
  # The copy the VM builds is the tree the plan and the baseline name (review v3: Codex A-4).
  [[ "$(vm_op tree-hash "${RUN_ID}")" == "${mac_tree}" && "$(git -C "${ROOT_DIR}" rev-parse HEAD)" == "${head}" ]] \
    || fail "mac/ changed while it was handed to the VM; run again"
  runner runner-hashes-match --vm "$(vm_op runner-hashes "${RUN_ID}")" --snapshot "${PRIVATE}/runner-files.json" \
    || fail "the VM's copy of the runner is not the snapshot handed over; run again"
  vm_op clean "${RUN_ID}" | grep '^NTK-VM' | sed 's/^/  /'
  if [[ "${PROFILE}" == capi ]]; then
    echo "[vm] building the C ABI's UI tests (${VM_WHERE}: the VM's default Xcode $(printf '%s' "${VM_OS}" | cut -f5); the C ABI's Xcode 26.6, ad-hoc)"
  else
    echo "[vm] building (${VM_WHERE}: Xcode $(printf '%s' "${VM_OS}" | cut -f5), ad-hoc)"
  fi
  vm_op build "${RUN_ID}" > "${PRIVATE}/build.out"
  sed 's/^/  /' "${PRIVATE}/build.out"
  vm_op enumerate "${RUN_ID}" > "${OUT}/enumeration.json"
  if [[ "${PROFILE}" == capi ]]; then
    # The Xcode the build used, apart from the VM's default (as --capi, TB-2 review v2 B); it is the run's Xcode.
    CAPI_UI_XCODE="$(sed -n 's/^NTK-VM ui xcode //p' "${PRIVATE}/build.out" | head -1)"
    runner capi-xcode-check --version "Xcode ${CAPI_UI_XCODE}" > /dev/null || fail "the VM did not build with Xcode 26.6"
  else
    vm_op enumerate-lib "${RUN_ID}" > "${OUT}/unit-enumeration.json"
  fi
}

# Adds a failed record for a call that gave none (Codex A-7, Claude A-4).
no_result() {  # <test key with #>
  echo "{\"test\": \"$1#noResult\", \"result\": \"failed\", \"codes\": [\"NTK-RUNNER:noResult\"]}" | runner accept --results "${RESULTS}"
}

# --- The VM way --------------------------------------------------------------------------------

run_vm() {
  local head mac_tree index stage name timeout prepare after class stopped="" restarts=0 rc status passed
  local plan="${OUT}/plan.json" count target
  runner check-sources --tests-dir "${TESTS_DIR}" --pbxproj "${PBXPROJ}"
  head="$(git -C "${ROOT_DIR}" rev-parse HEAD)"
  mac_tree="$(runner tree-hash --repo "${ROOT_DIR}")"
  if [[ "${BASELINE}" == 1 && -n "$(git -C "${ROOT_DIR}" status --porcelain=v1 -uall -- mac | grep -v ' mac/MacLibraryExample/build/' || true)" ]]; then
    fail "--baseline needs mac/ without uncommitted changes"
  fi
  vm_enumeration "${head}" "${mac_tree}"
  IFS=$'\t' read -r VM_OS_VERSION VM_OS_BUILD VM_ARCH VM_LANGUAGE VM_XCODE <<< "${VM_OS}"
  local units=(--unit-enumeration "${OUT}/unit-enumeration.json")
  if [[ "${PROFILE}" == capi ]]; then
    units=()
    VM_XCODE="${CAPI_UI_XCODE}"
  fi
  runner preflight --where "${WHERE}" --enumeration "${OUT}/enumeration.json" ${units[@]+"${units[@]}"} \
    --tests-dir "${TESTS_DIR}" --repo "${ROOT_DIR}" --feature "${FEATURE}" --qualification "${QUALIFICATION}" \
    --os-major "${VM_OS_VERSION%%.*}" --os-version "${VM_OS_VERSION}" --os-build "${VM_OS_BUILD}" --xcode "${VM_XCODE}" \
    --head "${head}" --mac-tree "${mac_tree}" --unit "${UNIT}" --plan "${plan}" --baseline-dir "${BASELINE_DIR}" \
    --runner-files "${PRIVATE}/runner-files.json" $([[ "${NAME_EACH_TEST}" == 1 ]] && echo --name-each-test) $([[ "${BASELINE}" == 1 ]] && echo --baseline)
  vm_send_plan "${plan}"
  vm_op check-build "${RUN_ID}" | sed 's/^/  /'
  vm_op prepare "${RUN_ID}" | grep '^NTK-VM' | sed 's/^/  /'
  # Unit tests (6.3 step 5).
  count="$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))["unitInvocations"]))' "${plan}")"
  for ((index = 0; index < count; index++)); do
    echo "[unit] ${index}"
    rc=0; vm_op unit "${RUN_ID}" "${index}" > "${PRIVATE}/unit.out" || rc=$?
    [[ "${rc}" != 96 ]] || fail "the VM is not the one that was qualified"
    json_lines "${PRIVATE}/unit.out" | runner accept --results "${RESULTS}"
    if [[ "${rc}" != 0 || -z "$(json_lines "${PRIVATE}/unit.out")" ]]; then
      target="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["unitInvocations"][int(sys.argv[2])]["target"])' "${plan}" "${index}")"
      no_result "${target}"
    fi
  done
  # The permission stage, the classes, the paste privacy stage (6.3 steps 6-8).
  while IFS=$'\t' read -r index stage name timeout prepare after class; do
    [[ -z "${stopped}" ]] || continue
    if [[ ",${prepare}," == *,privacy,* ]]; then
      vm_op privacy-begin "${RUN_ID}" | sed 's/^/  /'
    fi
    echo "[ui ${index}] ${stage} ${name}"
    rc=0; vm_op ui "${RUN_ID}" "${index}" > "${PRIVATE}/ui.out" || rc=$?
    grep '^NTK-VM' "${PRIVATE}/ui.out" | sed 's/^/  /' || true
    restarts=$((restarts + $(grep -c '^NTK-VM restart' "${PRIVATE}/ui.out" || true)))
    json_lines "${PRIVATE}/ui.out" | runner accept --results "${RESULTS}"
    status="$(json_lines "${PRIVATE}/ui.out" | grep -c '"result": "failed"' || true)"
    passed="$(json_lines "${PRIVATE}/ui.out" | grep -c '"result": "passed"' || true)"
    if [[ ",${prepare}," == *,privacy,* ]]; then
      vm_op privacy-end "${RUN_ID}" | runner accept --results "${RESULTS}"
    fi
    [[ "${rc}" != 96 ]] || fail "the VM is not the one that was qualified"
    if [[ "${rc}" != 0 || "$((status + passed))" == 0 ]]; then
      # The call gave no result: its tests and the rest count as failures, nothing more runs.
      echo "[stop] call ${index} returned no result; the remaining UI tests are not run"
      runner not-run --plan "${plan}" --from-index "${index}" --kind runStopped | runner accept --results "${RESULTS}"
      stopped=noResult
    elif [[ "${stage}" == watch && ( "${status}" != 0 || "${passed}" != 1 ) ]]; then
      # U-20: the watch did not pass exactly once; the rest of the UI tests do not run and count as failures.
      echo "[watch] the watch N4 failed: the premise or the banner path does not hold; the remaining UI tests are not run"
      runner not-run --plan "${plan}" --from-index "$((index + 1))" --kind watchStopped | runner accept --results "${RESULTS}"
      stopped=watch
    fi
  done < <(runner invocations --plan "${plan}")
  if [[ -z "${FEATURE}" && -z "${QUALIFICATION}" && -z "${stopped}" ]]; then
    vm_op coverage "${RUN_ID}" | runner accept --results "${RESULTS}"
  fi
  VM_FINISHED=1
  vm_op finish "${RUN_ID}" "${KEEP_VM_RUN}" > "${PRIVATE}/finish.out" || true
  grep '^NTK-VM' "${PRIVATE}/finish.out" | sed 's/^/  /' || true
  json_lines "${PRIVATE}/finish.out" | runner accept --results "${RESULTS}"
  python3 - "${OUT}/environment.json" "${OUT}/vm-qualification.json" "${VM_OS_VERSION}" "${VM_OS_BUILD}" "${VM_ARCH}" \
    "${VM_LANGUAGE}" "${VM_XCODE}" "${restarts}" "${WHERE}" <<'PY'
import json, sys
q = json.load(open(sys.argv[2]))
q["notificationUIRestarts"] = int(sys.argv[8])
env = {"where": sys.argv[9], "os": sys.argv[3], "osBuild": sys.argv[4], "arch": sys.argv[5], "language": sys.argv[6],
       "xcode": sys.argv[7], "signing": "adhoc", "vm": q}
json.dump(env, open(sys.argv[1], "w"), indent=2)
PY
  echo "[vm] notification UI restarts: ${restarts}"
  local code=0
  runner summary --plan "${plan}" --environment "${OUT}/environment.json" --results "${RESULTS}" \
    --baseline-dir "${BASELINE_DIR}" --repo "${ROOT_DIR}" $([[ "${BASELINE}" == 1 ]] && echo --save-baseline) || code=$?
  echo "[out] the public results: mac/MacLibraryExample/build/test_mac/${RUN_ID}-${WHERE}/"
  return "${code}"
}

# The C ABI's tests in the VM (--capi): the same qualification, hand-over and checks of the copy and the runner as
# run_vm, then each variant built and run in turn; the runner judges every record and the summary (part 2, 12.5).
run_vm_capi() {
  local head mac_tree variant rc used vm_xcode capi_xcodes=()
  head="$(git -C "${ROOT_DIR}" rev-parse HEAD)"
  mac_tree="$(runner tree-hash --repo "${ROOT_DIR}")"
  vm_qualify
  vm_push
  [[ "$(vm_op tree-hash "${RUN_ID}")" == "${mac_tree}" && "$(git -C "${ROOT_DIR}" rev-parse HEAD)" == "${head}" ]] \
    || fail "mac/ changed while it was handed to the VM; run again"
  runner runner-hashes-match --vm "$(vm_op runner-hashes "${RUN_ID}")" --snapshot "${PRIVATE}/runner-files.json" \
    || fail "the VM's copy of the runner is not the snapshot handed over; run again"
  vm_op clean "${RUN_ID}" | grep '^NTK-VM' | sed 's/^/  /'
  # The VM's default Xcode (its profile's, 26.3 in the macOS 15 VM) and the one the C ABI is built and run with (the
  # VM checks it is 26.6 and reports it) are shown and recorded apart (TB-2 review v2 B).
  vm_xcode="$(printf '%s' "${VM_OS}" | cut -f5)"
  for variant in ${CAPI_VARIANTS}; do
    echo "[capi] ${variant}: building (${VM_WHERE}: the VM's default Xcode ${vm_xcode}; the C ABI's Xcode 26.6, ad-hoc)"
    rc=0; vm_op capi-build "${RUN_ID}" "${variant}" > "${PRIVATE}/capi.out" || rc=$?
    grep '^NTK-VM' "${PRIVATE}/capi.out" | sed 's/^/  /' || true
    [[ "${rc}" != 96 ]] || fail "the VM is not the one that was qualified"
    used="$(sed -n 's/^NTK-VM capi xcode //p' "${PRIVATE}/capi.out" | head -1)"
    if [[ "${rc}" == 0 ]] && ! runner capi-xcode-check --version "Xcode ${used}" > /dev/null; then
      echo "  [capi] ${variant}: the VM did not report a build with Xcode 26.6"
      rc=1
    fi
    if [[ "${rc}" != 0 ]]; then
      runner capi-not-run --variant "${variant}" --code build | runner capi-accept --results "${CAPI_RESULTS}"
      continue
    fi
    capi_xcodes+=(--capi-xcode "${used}")
    echo "[capi] ${variant}: built with Xcode ${used} (the VM's default: ${vm_xcode})"
    echo "[capi] ${variant}: running"
    rc=0; vm_op capi-unit "${RUN_ID}" "${variant}" > "${PRIVATE}/capi.out" || rc=$?
    [[ "${rc}" != 96 ]] || fail "the VM is not the one that was qualified"
    if [[ "${rc}" != 0 || -z "$(json_lines "${PRIVATE}/capi.out")" ]]; then
      runner capi-not-run --variant "${variant}" --code noResult | runner capi-accept --results "${CAPI_RESULTS}"
    else
      json_lines "${PRIVATE}/capi.out" | runner capi-accept --results "${CAPI_RESULTS}"
    fi
  done
  VM_FINISHED=1
  vm_op finish "${RUN_ID}" "${KEEP_VM_RUN}" > "${PRIVATE}/finish.out" || true
  grep '^NTK-VM' "${PRIVATE}/finish.out" | sed 's/^/  /' || true
  local code=0
  runner capi-summary --results "${CAPI_RESULTS}" --variants "${CAPI_VARIANTS}" --head "${head}" --mac-tree "${mac_tree}" \
    --os "$(printf '%s' "${VM_OS}" | cut -f1,2 | tr '\t' ' ')" --vm-xcode "${vm_xcode}" ${capi_xcodes[@]+"${capi_xcodes[@]}"} \
    --out "${OUT}/capi-summary.json" || code=$?
  echo "[out] the public results: mac/MacLibraryExample/build/test_mac/${RUN_ID}-${WHERE}/"
  return "${code}"
}

# --- This Mac ------------------------------------------------------------------------------------

MAC_PIDFILE=""; MAC_STOPFILE=""

# Before any xcodebuild on this Mac: the approved plan, the ledger, the runner and the tree (R-19).
mac_gate() {
  runner gate --plan "${MAC_TMP}/plan.approved.json" --approved "${MAC_TMP}/approval.approved.json" --repo "${ROOT_DIR}" \
    || exit 97
}

# Runs one xcodebuild on this Mac: the gate, then the call's own paths and names (Claude A-1, Codex A-2),
# then the call in its own group with nothing from outside in its environment (Codex A-3). Its PID,
# start time, real executable and group go into the run's marker once it is the Xcode 26.6 xcodebuild;
# if that cannot be recorded, the call is stopped and the run fails (Claude B-4). The next call starts only
# after perl reaped this one and nothing of its group runs (review v5: Codex A-2).
mac_xcodebuild() {  # <seconds> <log> <build|unit|ui> <index> <xcodebuild arguments...>
  local seconds="$1" log="$2" kind="$3" index="$4"; shift 4
  mac_gate
  runner check-call --plan "${MAC_TMP}/plan.approved.json" --root "${MAC_TMP}" --kind "${kind}" --index "${index}" "$@" \
    || exit 97
  rm -f "${MAC_PIDFILE}" "${MAC_STOPFILE}"
  # The marker says an xcodebuild is starting until it is recorded; with the pid file left in the folder,
  # a later run can still show whether it runs (review v4: Codex A-2; v5: Claude C-3).
  runner marker --root "${MAC_TMP}" --launching || fail "the run's marker could not be written; nothing was started"
  # Only what the run sets reaches xcodebuild (Claude v2 C-2): an empty environment with HOME, USER,
  # LOGNAME, TMPDIR, a fixed PATH, the Xcode, and the runner's TEST_RUNNER_NTK_ values.
  local environment=(HOME="${HOME}" USER="${USER:-}" LOGNAME="${LOGNAME:-}" TMPDIR="${MAC_TMP}/tmp/"
    PATH=/usr/bin:/bin:/usr/sbin:/sbin DEVELOPER_DIR="${MAC_XCODE_DIR}") name
  for name in TEST_RUNNER_NTK_HOST TEST_RUNNER_NTK_ALLOW TEST_RUNNER_NTK_FIXTURE_DIR TEST_RUNNER_NTK_EXPECTED_COPY; do
    [[ -n "${!name+set}" ]] && environment+=("${name}=${!name}")
  done
  /usr/bin/perl -e "${CAPPED_PERL}" "${seconds}" "${MAC_PIDFILE}" "${MAC_STOPFILE}" /usr/bin/env -i "${environment[@]}" \
    "${MAC_XCODE_DIR}/usr/bin/xcodebuild" "$@" < /dev/null > "${log}" 2>&1 &
  MAC_WAITER=$!
  local i code=0
  for i in $(seq 1 100); do [[ -s "${MAC_PIDFILE}" ]] && break; sleep 0.1; done
  if ! { [[ -s "${MAC_PIDFILE}" ]] && runner marker --root "${MAC_TMP}" --pid "$(cat "${MAC_PIDFILE}")" \
           --role xcodebuild --expect-under "$(cd -P "${MAC_XCODE_DIR}" && pwd -P)"; }; then
    stop_waiter
    fail "the xcodebuild could not be recorded as a writer; stopped"
  fi
  wait "${MAC_WAITER}" || code=$?
  MAC_WAITER=""
  runner settle --root "${MAC_TMP}" || exit 1
  rm -f "${MAC_PIDFILE}"
  return "${code}"
}

# Asks the background perl of the current xcodebuild to stop its group, and waits for it. The shell never
# signals a number (review v5: Codex A-3): it makes the stop file perl polls, and perl, which has not
# reaped its child, stops the group itself. The EXIT trap comes here first too (through mac_cleanup).
stop_waiter() {
  [[ -n "${MAC_WAITER}" ]] || return 0
  : > "${MAC_STOPFILE}"
  wait "${MAC_WAITER}" 2>/dev/null || true
  MAC_WAITER=""
}

# The end of a run on this Mac (6.3 step 4): perl stops and reaps the current xcodebuild; then, only when
# nothing of the run runs, this run's registrations, fixture and folder go. Nothing is signalled; if
# something runs, or that cannot be shown, the folder stays and the run fails (Codex A-4, review v5).
mac_cleanup() {
  [[ -n "${MAC_TMP}" && -d "${MAC_TMP}" ]] || return 0
  stop_waiter
  runner stop-current --root "${MAC_TMP}"
}

# Reads the -only-testing arguments of a call into ONLY_TESTING; a failed or empty lookup stops.
read_only_testing() {  # <only-testing arguments of the runner...>
  local out line
  out="$(runner only-testing --plan "${MAC_TMP}/plan.approved.json" "$@")" || fail "the planned names could not be read"
  ONLY_TESTING=()
  while IFS= read -r line; do [[ -n "${line}" ]] && ONLY_TESTING+=("${line}"); done <<< "${out}"
  [[ ${#ONLY_TESTING[@]} -gt 0 ]] || fail "no planned names; not running anything"
}

run_mac() {
  local head mac_tree os_version os_build xcode plan="${OUT}/plan.json" approval_out="${OUT}/approval.json"
  local lsreg="${PRIVATE}/lsregister.json" stale="${PRIVATE}/stale.json"
  # Step 0: read-only checks of this Mac.
  os_version="$(sw_vers -productVersion)"; os_build="$(sw_vers -buildVersion)"
  [[ "${os_version%%.*}" == 26 ]] || fail "this Mac is not macOS 26"
  [[ -d "${MAC_XCODE_DIR}" ]] || fail "Xcode 26.6 is not at /Applications/Xcode26.6.app (U-23)"
  xcode="$(DEVELOPER_DIR="${MAC_XCODE_DIR}" xcodebuild -version | awk 'NR==1{print $2}')"
  runner check-sources --tests-dir "${TESTS_DIR}" --pbxproj "${PBXPROJ}"
  head="$(git -C "${ROOT_DIR}" rev-parse HEAD)"
  mac_tree="$(runner tree-hash --repo "${ROOT_DIR}")"
  # Step 1: the enumeration comes from the VM (the same tree).
  vm_enumeration "${head}" "${mac_tree}"
  VM_FINISHED=1
  vm_op finish "${RUN_ID}" 0 | grep '^NTK-VM' | sed 's/^/  /' || true
  # The previous runs of this Mac (6.3 step 4) and the registered copies of the sample (U-21; only when
  # coldstart is allowed). Both read only; the raw lists stay in the private folder.
  if [[ "${DRY_RUN}" == 1 ]]; then
    runner stale --scan-root "${SCAN_ROOT}" --list --out "${stale}"
  else
    # The approved run plans with the earlier runs' folders the user saw (so a run that ended since does not
    # change the plan; review v3: Codex B-5). Those folders are never stopped: `stale --clean` removes each
    # one only where nothing of its run runs, and otherwise the run stops before it builds (review v5).
    runner approval-stale --approved "${APPROVED}" --out "${stale}"
  fi
  # No UI test runs on this Mac (D-21 revised 2026-11-28): the sample is never built or registered here, so
  # there are no registered copies to count (U-21).
  echo '[]' > "${lsreg}"
  local preflight=(preflight --where mac --enumeration "${OUT}/enumeration.json"
    --unit-enumeration "${OUT}/unit-enumeration.json" --tests-dir "${TESTS_DIR}" --repo "${ROOT_DIR}"
    --allow "${ALLOW}" --feature "${FEATURE}" --qualification "${QUALIFICATION}" --os-major "${os_version%%.*}"
    --os-version "${os_version}" --os-build "${os_build}" --xcode "${xcode}" --head "${head}" --mac-tree "${mac_tree}"
    --unit "${UNIT}" --plan "${plan}" --baseline-dir "${BASELINE_DIR}" --lsregister "${lsreg}" --stale "${stale}"
    --runner-files "${PRIVATE}/runner-files.json")
  [[ "${BASELINE}" == 1 ]] && preflight+=(--baseline)
  if [[ "${DRY_RUN}" == 1 ]]; then
    runner "${preflight[@]}" --dry-run --approval-out "${approval_out}"
    echo "[dry-run] the approval list: mac/MacLibraryExample/build/test_mac/${RUN_ID}-mac/approval.json"
    return 0
  fi
  [[ -f "${APPROVED}" ]] || fail "the approval file does not exist or cannot be read"
  runner "${preflight[@]}" > /dev/null
  runner approve --plan "${plan}" --approved "${APPROVED}" --repo "${ROOT_DIR}"
  # The plan of this Mac names no UI test (make_plan); a plan that does stops here, before anything is made.
  python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); sys.exit(0 if not p["invocations"] and not p["selected"] else 1)' "${plan}" \
    || fail "the plan of this Mac names UI tests; no UI test runs on this Mac (D-21 revised 2026-11-28)"
  # Step 4: the private run folder and its marker before the first xcodebuild (the EXIT trap is set
  # above and reaches mac_cleanup once MAC_TMP is set).
  # The folder, its marker (naming the consumed approval) and the read-only copies of the plan and the
  # approval are made complete under another name and then renamed (Claude v2 B-3, Codex v3 B-3).
  MAC_TMP="$(umask 077; runner make-run-folder --scan-root "${SCAN_ROOT}" --run-id "${RUN_ID}" --approved "${APPROVED}" \
    --plan "${plan}")"
  MAC_PIDFILE="${MAC_TMP}/xcodebuild.pid"; MAC_STOPFILE="${MAC_TMP}/xcodebuild.stop"
  plan="${MAC_TMP}/plan.approved.json"
  # The folders of earlier runs go only where nothing of their run runs; nothing is stopped, and the run
  # stops here (before it builds) while any of them stays (review v5).
  runner stale --scan-root "${SCAN_ROOT}" --current-root "${MAC_TMP}" --clean --plan "${plan}" \
    --approved "${MAC_TMP}/approval.approved.json" --repo "${ROOT_DIR}"
  # The sources this Mac builds are the same list the VM got, copied into the run folder, and must hash
  # to the approved tree (Claude B-12: nothing git ignores, such as a user scheme in xcuserdata).
  runner file-list --repo "${ROOT_DIR}" > "${PRIVATE}/files"
  mkdir "${MAC_TMP}/src"
  (cd "${ROOT_DIR}" && COPYFILE_DISABLE=1 tar --null -T "${PRIVATE}/files" -cf -) | tar -xf - -C "${MAC_TMP}/src"
  [[ "$(runner tree-hash --dir "${MAC_TMP}/src")" == "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["macTree"])' "${plan}")" ]] \
    || fail "the copied sources differ from the approved tree"
  # The names in $TMPDIR before the run (names only, kept private), to count what Xcode leaves there
  # (review v3: Claude B-1). xcodebuild itself gets a TMPDIR inside the run folder.
  runner tmp-names --dir "${SCAN_ROOT}" --out "${MAC_TMP}/tmp-before.json"
  # Steps 5-7 (the sample's build, its check, coldstart and the fixture) are gone with the UI tests of this
  # Mac (D-21 revised 2026-11-28; runner review v7: Claude B-1): only the library's scheme is built here, and
  # nothing is registered with LaunchServices.
  # Step 8: the audited unit tests only (U-29), with the library's scheme only.
  echo "[mac] building the library (Xcode 26.6)"
  local count index code
  count="$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))["unitInvocations"]))' "${plan}")"
  if [[ "${count}" != 0 ]]; then
    mac_xcodebuild 2400 "${MAC_TMP}/build-lib.log" build 0 build-for-testing \
      -workspace "${MAC_TMP}/src/mac/MacWorkspace.xcworkspace" -scheme MacLibrary -destination "${DESTINATION}" \
      -derivedDataPath "${MAC_TMP}/dd-lib" || fail "the library build failed"
    for ((index = 0; index < count; index++)); do
      code=0
      read_only_testing --unit "${index}"
      mac_xcodebuild 1800 "${MAC_TMP}/unit-${index}.log" unit "${index}" test-without-building \
        -xctestrun "$(ls "${MAC_TMP}"/dd-lib/Build/Products/*.xctestrun)" -destination "${DESTINATION}" \
        "${ONLY_TESTING[@]}" -derivedDataPath "${MAC_TMP}/dd-test" -resultBundlePath "${MAC_TMP}/unit-${index}.xcresult" \
        -collect-test-diagnostics never || code=$?
      DEVELOPER_DIR="${MAC_XCODE_DIR}" xcrun xcresulttool get test-results tests --path "${MAC_TMP}/unit-${index}.xcresult" \
        > "${MAC_TMP}/unit-${index}-tests.json" 2>/dev/null || rm -f "${MAC_TMP}/unit-${index}-tests.json"
      DEVELOPER_DIR="${MAC_XCODE_DIR}" xcrun xcresulttool get test-results summary --path "${MAC_TMP}/unit-${index}.xcresult" \
        > "${MAC_TMP}/unit-${index}-summary.json" 2>/dev/null || rm -f "${MAC_TMP}/unit-${index}-summary.json"
      runner unit-record --plan "${plan}" --index "${index}" --tests-json "${MAC_TMP}/unit-${index}-tests.json" \
        --summary-json "${MAC_TMP}/unit-${index}-summary.json" --exit-code "${code}" --tests-dir "${TESTS_DIR}" \
        | runner accept --results "${RESULTS}"
    done
  fi
  # Step 9 (the UI tests) is gone with them (D-21 revised 2026-11-28).
  runner tmp-names --dir "${SCAN_ROOT}" --compare "${MAC_TMP}/tmp-before.json"
  python3 - "${OUT}/environment.json" "${os_version}" "${os_build}" "$(uname -m)" \
    "$(defaults read -g AppleLanguages 2>/dev/null | sed -n 2p | tr -d ' ",')" "${xcode}" <<'PY'
import json, sys
env = {"where": "mac", "os": sys.argv[2], "osBuild": sys.argv[3], "arch": sys.argv[4], "language": sys.argv[5],
       "xcode": sys.argv[6], "signing": "team"}
json.dump(env, open(sys.argv[1], "w"), indent=2)
PY
  code=0
  runner summary --plan "${plan}" --environment "${OUT}/environment.json" --results "${RESULTS}" \
    --baseline-dir "${BASELINE_DIR}" --repo "${ROOT_DIR}" --approved "${MAC_TMP}/approval.approved.json" \
    $([[ "${BASELINE}" == 1 ]] && echo --save-baseline) || code=$?
  return "${code}"
}

# The lock of the shared VMs (scripts/ntk_vm_lock.py; macos-c-abi stage 2 working notes 16.11): unity-native-plugin
# drives the same two VMs, and a run logs in, stops xcodebuild and clears notification records there. The helper
# holds flock(2) on ~/.tart/ntk-vm.lock for the whole run, from before the first tart or ssh to after the VM's
# finish; the kernel lets it go however the helper ends, and the helper ends when this shell is gone. Refused:
# the holder is shown and the run stops before it starts, boots or logs into anything. No signal is sent: the
# helper answers in a file and stops on a stop file, as the waiter of this Mac's runs does.
vm_lock_take() {
  local answer="${PRIVATE}/vm-lock.answer" waited=0
  VM_LOCK_STOP="${PRIVATE}/vm-lock.stop"
  python3 -I -B "${ROOT_DIR}/scripts/ntk_vm_lock.py" hold --repo native-toolkit --run-id "${RUN_ID}" --pid "$$" \
    --answer "${answer}" --stop "${VM_LOCK_STOP}" &
  VM_LOCK_PID=$!
  while [[ ! -s "${answer}" ]]; do
    waited=$((waited + 1))
    [[ "${waited}" -le 150 ]] || fail "the lock of the shared VMs did not answer in 30 seconds"
    sleep 0.2
  done
  if [[ "$(cat "${answer}")" != held ]]; then
    wait "${VM_LOCK_PID}" 2>/dev/null || true
    VM_LOCK_PID=""
    fail "the shared VMs are in use by another run (above); nothing was started or logged into"
  fi
  echo "[vm-lock] held for ${RUN_ID}"
}

vm_lock_release() {
  [[ -n "${VM_LOCK_PID}" ]] || return 0
  : > "${VM_LOCK_STOP}"
  wait "${VM_LOCK_PID}" 2>/dev/null || true
  VM_LOCK_PID=""
}

# The one EXIT trap of a run (set in main).
on_exit() {
  local code=$?
  trap - EXIT INT TERM HUP
  if [[ -n "${MAC_TMP}" ]]; then
    mac_cleanup || code=1
  fi
  if [[ -n "${VM_UUID}" && "${VM_FINISHED}" != 1 ]]; then
    VM_FINISHED=1
    vm_op finish "${RUN_ID}" "${KEEP_VM_RUN}" 2>/dev/null | grep '^NTK-VM' | sed 's/^/  /' || true
  fi
  # After the VM's finish: the lock covers everything this run did in a VM.
  vm_lock_release
  rm -rf "${PRIVATE}"
  exit "${code}"
}

# What runs on this Mac: the options, the private folder and its trap, then the VM's or this Mac's run.
main() {
  ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
  MAC_DIR="${ROOT_DIR}/mac"
  TESTS_DIR="${MAC_DIR}/MacLibraryExample/MacLibraryExampleUITests"
  PBXPROJ="${MAC_DIR}/MacLibraryExample/MacLibraryExample.xcodeproj/project.pbxproj"
  OUT_ROOT="${MAC_DIR}/MacLibraryExample/build/test_mac"
  BASELINE_DIR="${ROOT_DIR}/scripts"
  ACCOUNT_HOME="$(python3 -c 'import os, pwd; print(pwd.getpwuid(os.getuid()).pw_dir)')"
  VM_KEYS="${ACCOUNT_HOME}/.tart/ntk-ssh"
  MAC_XCODE_DIR="/Applications/Xcode26.6.app/Contents/Developer"

  PROFILE=sample
  runner() { python3 "${ROOT_DIR}/scripts/mac_ui_runner.py" --profile "${PROFILE}" "$@"; }
  fail() { echo "Error: $*" >&2; exit 1; }

  WHERE=""; VM_NAME=""; FEATURE=""; SKIP_UNIT=0; ALLOW=""; ALLOW_LSREGISTER=0; DRY_RUN=0; APPROVED=""
  BASELINE=0; NAME_EACH_TEST=0; QUALIFICATION=""; KEEP_VM_RUN=0; CAPI=0; CAPI_UI=0
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --where) WHERE="${2:-}"; shift 2 ;;
      --vm) VM_NAME="${2:-}"; shift 2 ;;
      --feature) FEATURE="${2:-}"; shift 2 ;;
      --skip-unit) SKIP_UNIT=1; shift ;;
      --allow) ALLOW="${2-}"; shift 2 ;;
      --allow-lsregister) ALLOW_LSREGISTER=1; shift ;;
      --dry-run) DRY_RUN=1; shift ;;
      --approved) APPROVED="${2:-}"; shift 2 ;;
      --baseline) BASELINE=1; shift ;;
      --name-each-test) NAME_EACH_TEST=1; shift ;;
      --qualification) QUALIFICATION="${2:-}"; shift 2 ;;
      --keep-vm-run) KEEP_VM_RUN=1; shift ;;
      --capi) CAPI=1; shift ;;
      --capi-ui) CAPI_UI=1; shift ;;
      *) fail "unknown option $1 (see the header of scripts/test_mac.sh)" ;;
    esac
  done

  [[ "${WHERE}" == vm || "${WHERE}" == vm26 || "${WHERE}" == mac ]] || fail "--where vm|vm26|mac is required (design 6.3)"
  if [[ "${CAPI}" == 1 ]]; then
    # The C ABI's tests run in a VM only, and take nothing that selects the sample's or the library's tests.
    [[ "${WHERE}" != mac ]] || fail "--capi runs in a VM only (C ABI design part 2, 12.5): use --where vm or vm26"
    [[ -z "${FEATURE}" && "${SKIP_UNIT}" == 0 && -z "${ALLOW}" && "${ALLOW_LSREGISTER}" == 0 && "${DRY_RUN}" == 0 \
       && -z "${APPROVED}" && "${BASELINE}" == 0 && "${NAME_EACH_TEST}" == 0 && -z "${QUALIFICATION}" ]] || \
      fail "--capi takes no other option but --where, --vm and --keep-vm-run"
  fi
  if [[ "${CAPI_UI}" == 1 ]]; then
    # The C ABI's UI tests: the sample's VM way with the capi profile (C ABI design part 2, 12.2 and 12.5).
    [[ "${WHERE}" != mac ]] || fail "--capi-ui runs in a VM only (C ABI design part 2, 12.5): use --where vm or vm26"
    [[ "${CAPI}" == 0 && -z "${FEATURE}" && "${SKIP_UNIT}" == 0 && -z "${QUALIFICATION}" ]] || \
      fail "--capi-ui takes no --capi, --feature, --skip-unit or --qualification"
    PROFILE=capi
    TESTS_DIR="${MAC_DIR}/MacLibraryCApiUITests"
    PBXPROJ="${MAC_DIR}/MacLibraryCApi/MacLibraryCApi.xcodeproj/project.pbxproj"
  fi
  # The VM of the run: vm26 is the macOS 26 VM; vm and this Mac's enumeration are the macOS 15 VM (D-21 revised
  # 2026-11-28). The runner qualifies it by that profile (its UUID, OS and Xcode), whatever --vm names.
  VM_WHERE=vm; [[ "${WHERE}" == vm26 ]] && VM_WHERE=vm26
  if [[ -z "${VM_NAME}" ]]; then
    VM_NAME="ntk-macos-15-new"; [[ "${VM_WHERE}" == vm26 ]] && VM_NAME="ntk-macos-26"
  fi
  [[ "${VM_NAME}" =~ ^[A-Za-z0-9._-]+$ ]] || fail "malformed --vm"
  case "${FEATURE}" in ""|Dialog|Notification|Share|Clipboard) ;; *) fail "--feature must be Dialog, Notification, Share or Clipboard" ;; esac
  case "${QUALIFICATION}" in ""|mac26|mac26-reply|vm-ja) ;; *) fail "--qualification must be mac26, mac26-reply or vm-ja" ;; esac
  if [[ "${WHERE}" != mac ]]; then
    [[ -z "${ALLOW}" && "${ALLOW_LSREGISTER}" == 0 && "${DRY_RUN}" == 0 && -z "${APPROVED}" ]] || \
      fail "--allow, --allow-lsregister, --dry-run and --approved are for --where mac"
    case "${WHERE}:${QUALIFICATION}" in
      vm:|vm:vm-ja|vm26:|vm26:mac26|vm26:mac26-reply) ;;
      vm:*) fail "--qualification ${QUALIFICATION} runs with --where vm26" ;;
      *) fail "--qualification ${QUALIFICATION} runs with --where vm" ;;
    esac
  else
    # No UI test ever runs on this Mac (D-21 revised 2026-11-28): nothing that would select one is taken.
    [[ -z "${ALLOW}" && -z "${FEATURE}" && -z "${QUALIFICATION}" && "${BASELINE}" == 0 ]] || \
      fail "UI tests do not run on this Mac (D-21 revised 2026-11-28): --allow, --feature, --qualification and --baseline are refused; use --where vm or vm26"
    [[ "${SKIP_UNIT}" == 0 ]] || fail "--skip-unit leaves nothing to run on this Mac (no UI test runs here)"
    [[ "${NAME_EACH_TEST}" == 0 && "${KEEP_VM_RUN}" == 0 ]] || fail "--name-each-test and --keep-vm-run are for a VM"
    [[ "${ALLOW_LSREGISTER}" == 0 ]] || fail "--allow-lsregister is not implemented: remove the extra registered copies yourself, then plan and ask again"
    if [[ "${DRY_RUN}" == 1 ]]; then
      [[ -z "${APPROVED}" ]] || fail "--dry-run and --approved go to separate runs"
    else
      [[ -n "${APPROVED}" ]] || fail "this Mac runs only with --approved <file> (run --dry-run first and ask the user)"
      # Its place is never shown (design 3.4; review v4: Codex A-1); every read of it is the runner's.
      [[ -f "${APPROVED}" && -r "${APPROVED}" ]] || fail "the approval file does not exist or cannot be read"
    fi
  fi
  [[ -z "${FEATURE}" ]] || SKIP_UNIT=1
  UNIT=1; [[ "${SKIP_UNIT}" == 1 ]] && UNIT=0
  [[ -n "${QUALIFICATION}" ]] && UNIT=0
  [[ "${CAPI_UI}" == 1 ]] && UNIT=0

  # The raw things of this run on this Mac (the VM's facts, LaunchServices dumps, the tart arguments are
  # never written at all) stay in a private temporary folder outside the repository, removed on every
  # exit (Codex A-9, Claude A-2, B-7). One EXIT trap for everything the run may leave.
  SCAN_ROOT="${TMPDIR:-/tmp}"; SCAN_ROOT="${SCAN_ROOT%/}"
  PRIVATE="$(umask 077; mktemp -d "${SCAN_ROOT}/ntk-test-mac-private.XXXXXX")"
  MAC_TMP=""; MAC_WAITER=""; VM_UUID=""; VM_BOOT=""; VM_SESSION=""; VM_IP=""; VM_FINISHED=0
  VM_LOCK_PID=""; VM_LOCK_STOP=""
  trap on_exit EXIT
  trap 'exit 130' INT; trap 'exit 143' TERM; trap 'exit 129' HUP
  # A run killed without its trap leaves its private folder; the next run removes the ones whose owner (the
  # runner's shell, by PID and start time) is gone (Claude v2 B-3).
  runner private --dir "${PRIVATE}" --own "$$"
  runner private --scan-root "${SCAN_ROOT}" --dir "${PRIVATE}"

  RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$(python3 -c 'import secrets; print(secrets.token_hex(3))')"
  OUT="${OUT_ROOT}/${RUN_ID}-${WHERE}"
  mkdir -p "${OUT}"
  chmod 700 "${OUT}"
  RESULTS="${OUT}/results.jsonl"
  : > "${RESULTS}"
  echo "[run] ${RUN_ID} (${WHERE})"
  # Every way below uses a VM (this Mac's enumerates in the macOS 15 VM): the lock first (16.11).
  vm_lock_take
  if [[ "${CAPI}" == 1 ]]; then
    CAPI_RESULTS="${OUT}/capi-results.jsonl"
    : > "${CAPI_RESULTS}"
    CAPI_VARIANTS="normal asan tsan x86_64"
    run_vm_capi
  elif [[ "${WHERE}" != mac ]]; then
    run_vm
  else
    run_mac
  fi
}

# The last two lines. bash reads a line whole before it runs it, and each of these ends the script, so
# nothing after them is ever read: a file changed while a run goes on (it takes long) is not read on
# (review v5: Claude B-1). The VM half runs only after the prelude above let it through.
if [[ "${1:-}" == "--in-vm-clean" ]]; then shift; in_vm_main "$@"; exit 0; fi
main "$@"; exit $?
