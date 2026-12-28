#!/usr/bin/env bash
set -euo pipefail

# Build one or more macOS library XCFrameworks and copy them with distributable names.
#
# Usage:
#   ./scripts/mac/build_mac_library_xcframework.sh [--module <name>]... [--configuration <debug|release>] [--library-version <version>]
#                                                  [--output <path> | --output-dir <folder>] [--build-dir <folder>]
#                                                  [--keep-project-versions] [--minimum-macos <version>]
#
# Examples:
#   DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer \
#     ./scripts/mac/build_mac_library_xcframework.sh -m MacLibrary -m MacLibraryCApi -v 2.0.0 --output-dir dist/1.15.0/mac \
#       --keep-project-versions
#   ./scripts/mac/build_mac_library_xcframework.sh --configuration debug -v 2.0.0 -o /tmp/MacLibrary-debug.xcframework
#   ./scripts/mac/build_mac_library_xcframework.sh -c release -m MacLibrary -v 2.0.0 -o /tmp/MacLibrary-verify.xcframework --minimum-macos 15.0
#
# Modules: MacLibrary and MacLibraryCApi. The 1.x Unity bridge UnityMacPlugin was removed in macOS 2.0.0
# (artifact/topics/macos-c-abi, D-2 and D-22); 1.x fixes are built from the tag 1.14.0.
#
# MacLibraryCApi needs Xcode 26.4 or later (Swift 6.3: @c @implementation; macos-c-abi D-16 builds the
# distributable with Xcode 26.6). Select the Xcode with DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer;
# this script never runs xcode-select.
#
# Every framework is archived with CODE_SIGNING_ALLOWED=NO: the distributable frameworks are not signed; the app
# that embeds them signs them (D-18). arm64 still carries the linker's ad-hoc signature, which nothing can leave out.
# MacLibraryCApi is Release only (C ABI design part 1, 5.4: Debug installs the Swift module and exports
# _$s14MacLibraryCApi* for @testable import), is compiled against the MacLibrary archive this run makes (the
# MacLibrary that ships with it), and comes with its public headers in include/NativeToolkitC/ next to the
# xcframework. The xcframeworks keep the symbolic links of the versioned frameworks (Versions/Current and the
# links at the top), so that codesign --verify passes and the user's app can sign them again (D-9).
# Check the result with scripts/mac/check_mac_dist.py.
#
# Project versions (part 2 of the C ABI design, MP1-21: the two frameworks of one build carry the same version):
# --library-version writes MARKETING_VERSION into both MacLibrary.xcodeproj and MacLibraryCApi.xcodeproj, whichever
# modules are built, and a release build increments CURRENT_PROJECT_VERSION in the project of each module it
# builds. --keep-project-versions writes nothing into the projects (a build that is not a release, such as one
# into dist/ while the projects already say the version).

# Resolve script/workspace root paths.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && /bin/pwd -P)"
ROOT_DIR="$(cd -- "${SCRIPT_DIR}/../.." >/dev/null 2>&1 && /bin/pwd -P)"

# Default options (can be overridden by CLI arguments).
CONFIGURATION="release"
MODULES=()
OUTPUT_PATH=""
OUTPUT_PATH_SET=false
OUTPUT_DIR=""
BUILD_DIR=""
KEEP_PROJECT_VERSIONS=false
LIBRARY_VERSION=""
MINIMUM_MACOS="15.0"

# Print command usage.
usage() {
  cat <<'USAGE'
Build one or more macOS library XCFrameworks and copy them to target paths.

Usage:
  ./scripts/mac/build_mac_library_xcframework.sh [--module <name>]... [--configuration <debug|release>] [--library-version <version>]
                                                 [--output <path> | --output-dir <folder>] [--build-dir <folder>]
                                                 [--keep-project-versions] [--minimum-macos <version>]

Options:
  -m, --module         Module to build (repeatable): MacLibrary or MacLibraryCApi. Default: MacLibrary
                       MacLibraryCApi builds MacLibrary first (as a dependency when it is not asked for) and
                       is release only. Its public headers go to include/NativeToolkitC/ in the folder of its
                       xcframework. Alone (-m MacLibraryCApi) it packages only the capi: the MacLibrary it was
                       built against is not packaged; give -m MacLibrary too for the pair that ships.
  -c, --configuration  debug or release (default: release)
  -v, --library-version
                       Library version for the default output naming and the frameworks' version. With
                       MacLibraryCApi it must be the NTK_VERSION_* of the tree's Common.h.
  -o, --output         Output XCFramework path (single-module builds only). Relative paths are resolved from
                       the repository root. Default: dist/<version>/mac/<output-name>-<version>.xcframework
                       (mac-native-toolkit for MacLibrary, mac-native-toolkit-capi for MacLibraryCApi)
      --output-dir     Folder that receives every module's <output-name>-<version>.xcframework (and
                       include/NativeToolkitC/ for MacLibraryCApi), in place of dist/<version>/mac/. Needs
                       --library-version.
      --build-dir      Folder for the intermediate archives. Default: mac/Build/<module>
      --keep-project-versions
                       Write nothing into the projects (no MARKETING_VERSION, no build number increment).
                       --library-version still sets the version of what is built.
      --minimum-macos  Minimum macOS version >= 15.0 (default: 15.0)
  -h, --help           Show this help message.
USAGE
}

resolve_xcframework_output_name() {
  local module=$1
  case "${module}" in
    MacLibrary)     echo "mac-native-toolkit" ;;
    MacLibraryCApi) echo "mac-native-toolkit-capi" ;;
    *)              echo "${module}" ;;
  esac
}

# Parse CLI arguments.
while [[ $# -gt 0 ]]; do
  case "$1" in
    -m|--module|-c|--configuration|-v|--library-version|-o|--output|--output-dir|--build-dir|--minimum-macos)
      if [[ $# -lt 2 ]]; then
        echo "Error: $1 requires a value." >&2
        usage
        exit 1
      fi
      case "$1" in
        -m|--module) MODULES+=("$2") ;;
        -c|--configuration) CONFIGURATION="$(printf '%s' "$2" | tr '[:upper:]' '[:lower:]')" ;;
        -v|--library-version) LIBRARY_VERSION="$2" ;;
        -o|--output) OUTPUT_PATH="$2"; OUTPUT_PATH_SET=true ;;
        --output-dir) OUTPUT_DIR="$2" ;;
        --build-dir) BUILD_DIR="$2" ;;
        --minimum-macos) MINIMUM_MACOS="$2" ;;
      esac
      shift 2
      ;;
    --keep-project-versions) KEEP_PROJECT_VERSIONS=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Error: unknown argument: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ ${#MODULES[@]} -eq 0 ]]; then
  MODULES=("MacLibrary")
fi

# Validate option values.
if [[ "${CONFIGURATION}" != "debug" && "${CONFIGURATION}" != "release" ]]; then
  echo "Error: --configuration must be 'debug' or 'release'." >&2
  exit 1
fi

for _m in "${MODULES[@]}"; do
  # Checked before anything is built: the build order below keeps only the modules it knows, so an unknown one
  # (such as UnityMacPlugin, removed in 2.0.0) would otherwise be dropped silently.
  if [[ "${_m}" != "MacLibrary" && "${_m}" != "MacLibraryCApi" ]]; then
    echo "Error: Unknown module '${_m}'. Valid modules: MacLibrary, MacLibraryCApi" >&2
    exit 1
  fi
  if [[ "${_m}" == "MacLibraryCApi" && "${CONFIGURATION}" != "release" ]]; then
    # Debug installs the capi's Swift module and exports its Swift symbols for @testable import (C ABI design
    # part 1, 5.4); only Release may ship.
    echo "Error: MacLibraryCApi is built in release only." >&2
    exit 1
  fi
done

if [[ "${OUTPUT_PATH_SET}" == "true" && -n "${OUTPUT_DIR}" ]]; then
  echo "Error: --output and --output-dir cannot be used together." >&2
  usage
  exit 1
fi

if [[ -n "${OUTPUT_DIR}" && -z "${LIBRARY_VERSION}" ]]; then
  echo "Error: --output-dir needs --library-version, which names the xcframeworks." >&2
  usage
  exit 1
fi

if [[ "${OUTPUT_PATH_SET}" == "true" && ${#MODULES[@]} -gt 1 ]]; then
  echo "Error: --output is not allowed for multi-module builds." >&2
  usage
  exit 1
fi

if [[ ! "${MINIMUM_MACOS}" =~ ^[0-9]+([.][0-9]+)?$ ]]; then
  echo "Error: --minimum-macos must be numeric (e.g. 15.0)." >&2
  exit 1
fi

if [[ -n "${LIBRARY_VERSION}" ]]; then
  if [[ "${LIBRARY_VERSION}" =~ [[:space:]/] ]]; then
    echo "Error: --library-version must not contain spaces or '/' characters." >&2
    usage
    exit 1
  fi
fi

if [[ "${OUTPUT_PATH_SET}" == "false" && -z "${LIBRARY_VERSION}" ]]; then
  echo "Error: --library-version is required when --output is not specified." >&2
  usage
  exit 1
fi

resolve_root_path() {
  if [[ "$1" = /* ]]; then
    printf '%s' "$1"
  else
    printf '%s' "${ROOT_DIR}/$1"
  fi
}

# The tree's public headers, which MacLibraryCApi copies next to its xcframework.
HEADERS_SOURCE="${ROOT_DIR}/mac/MacLibraryCApi/include/NativeToolkitC"
# The projects whose MARKETING_VERSION moves together (MP1-21).
LIBRARY_PROJECT="${ROOT_DIR}/mac/MacLibrary/MacLibrary.xcodeproj"
CAPI_PROJECT="${ROOT_DIR}/mac/MacLibraryCApi/MacLibraryCApi.xcodeproj"

# The physical path of a path that may not exist yet: its deepest existing folder with symbolic links resolved,
# then the rest. Fails on a "." or ".." in the part that does not exist.
physical_path() {
  local existing=$1 rest=""
  while [[ ! -d "${existing}" ]]; do
    case "$(basename -- "${existing}")" in
      .|..) return 1 ;;
    esac
    rest="/$(basename -- "${existing}")${rest}"
    existing="$(dirname -- "${existing}")"
  done
  printf '%s%s' "$(cd -P -- "${existing}" && pwd -P)" "${rest}"
}

# Whether $1, or a folder that holds it, is the same folder as $2 (-ef: the same device and inode, so another
# case, a symbolic link or .. still match).
same_or_inside() {
  local path=$1 parent
  while :; do
    if [[ -e "${path}" && "${path}" -ef "$2" ]]; then
      return 0
    fi
    parent="$(dirname -- "${path}")"
    if [[ "${parent}" == "${path}" ]]; then
      return 1
    fi
    path=${parent}
  done
}

# Stops before the copy of the headers could delete them: the folder the copy replaces must be neither the tree's
# headers nor inside them nor around them, symbolic links included.
guard_headers_target() {
  local target source
  if ! target="$(physical_path "$1")"; then
    echo "Error: cannot resolve ${1} to a physical path; give an output path without . or .. parts." >&2
    exit 1
  fi
  source="$(physical_path "${HEADERS_SOURCE}")"
  if same_or_inside "${target}" "${source}" || same_or_inside "${source}" "${target}"; then
    echo "Error: the headers would be copied to ${1}, which is or holds the tree's headers (${HEADERS_SOURCE})." >&2
    exit 1
  fi
}

# MAJOR.MINOR.PATCH from the tree's Common.h, or nothing.
header_version() {
  local common="${HEADERS_SOURCE}/Common.h" part value parts=()
  for part in MAJOR MINOR PATCH; do
    value="$(awk -v name="NTK_VERSION_${part}" '$1 == "#define" && $2 == name && $3 ~ /^[0-9]+$/ {print $3; exit}' "${common}" 2>/dev/null || true)"
    [[ -n "${value}" ]] || return 0
    parts+=("${value}")
  done
  printf '%s.%s.%s' "${parts[0]}" "${parts[1]}" "${parts[2]}"
}

# Checked before anything is built: where the capi's loose headers would go, and the version it would carry.
for _m in "${MODULES[@]}"; do
  if [[ "${_m}" == "MacLibraryCApi" ]]; then
    if [[ "${OUTPUT_PATH_SET}" == "true" ]]; then
      guard_headers_target "$(dirname -- "$(resolve_root_path "${OUTPUT_PATH}")")/include/NativeToolkitC"
    elif [[ -n "${OUTPUT_DIR}" ]]; then
      guard_headers_target "$(resolve_root_path "${OUTPUT_DIR}")/include/NativeToolkitC"
    else
      guard_headers_target "${ROOT_DIR}/dist/${LIBRARY_VERSION}/mac/include/NativeToolkitC"
    fi
    if [[ -n "${LIBRARY_VERSION}" ]]; then
      _declared="$(header_version)"
      if [[ "${_declared}" != "${LIBRARY_VERSION}" ]]; then
        echo "Error: --library-version ${LIBRARY_VERSION} is not the version the tree's Common.h declares (${_declared:-none}); the capi's ntk_version() and its framework must agree." >&2
        exit 1
      fi
    fi
  fi
done

# Where this script may delete (review v1 of TB-9, A-1). Every folder it replaces (the build roots, the
# xcframeworks, include/NativeToolkitC) is compared by its physical path, before anything is written or deleted:
# - never the repository, a folder that holds it, the home folder or a folder that holds it;
# - inside the repository, only strictly inside dist/ or mac/Build/ (the sources, the projects, scripts/ and the
#   rest are refused, symbolic links and .. included);
# - an existing build root is replaced only when it carries this script's mark, or holds nothing but what this
#   script writes there (DerivedData and the scheme's archive); an existing xcframework only when it is one.
BUILD_ROOT_MARK=".ntk-xcframework-build-root"

guard_removal_target() {
  local given=$1 what=$2 target
  if ! target="$(physical_path "${given}")"; then
    echo "Error: cannot resolve the ${what} ${given} to a physical path; give one without . or .. parts." >&2
    exit 1
  fi
  if same_or_inside "${ROOT_DIR}" "${target}" || { [[ -n "${HOME:-}" && -d "${HOME}" ]] && same_or_inside "${HOME}" "${target}"; }; then
    echo "Error: the ${what} ${given} is or holds the repository or the home folder; this script would delete it." >&2
    exit 1
  fi
  if same_or_inside "${target}" "${ROOT_DIR}"; then
    local area allowed=false
    for area in "${ROOT_DIR}/dist" "${ROOT_DIR}/mac/Build"; do
      if [[ -e "${area}" ]] && same_or_inside "${target}" "${area}" && ! [[ -e "${target}" && "${target}" -ef "${area}" ]]; then
        allowed=true
      elif [[ ! -e "${area}" && "${target}" == "${area}/"* ]]; then
        allowed=true
      fi
    done
    if [[ "${allowed}" != "true" ]]; then
      echo "Error: the ${what} ${given} is inside the repository but not inside dist/ or mac/Build/; this script would delete it." >&2
      exit 1
    fi
  fi
}

guard_build_root() {
  local root=$1 scheme=$2 entry
  guard_removal_target "${root}" "build folder"
  if [[ -L "${root}" || ( -e "${root}" && ! -d "${root}" ) ]]; then
    echo "Error: the build folder ${root} is not a folder this script made." >&2
    exit 1
  fi
  if [[ -d "${root}" && ! -f "${root}/${BUILD_ROOT_MARK}" ]]; then
    while IFS= read -r entry; do
      case "${entry}" in
        DerivedData|"${scheme}-macOS.xcarchive"|.DS_Store) ;;
        *)
          echo "Error: the build folder ${root} holds ${entry}, which this script did not write; it would be deleted. Give an empty or new --build-dir." >&2
          exit 1
          ;;
      esac
    done < <(ls -A "${root}")
  fi
}

guard_xcframework_target() {
  local target=$1
  if [[ "$(basename -- "${target}")" != *.xcframework ]]; then
    echo "Error: the output ${target} does not end in .xcframework." >&2
    exit 1
  fi
  guard_removal_target "${target}" "output"
  if [[ -L "${target}" || ( -e "${target}" && ! -f "${target}/Info.plist" ) ]]; then
    echo "Error: the output ${target} exists and is not an xcframework; it would be deleted." >&2
    exit 1
  fi
}

module_build_root() {
  if [[ -n "${BUILD_DIR}" ]]; then
    printf '%s' "$(resolve_root_path "${BUILD_DIR}")/$1"
  else
    printf '%s' "${ROOT_DIR}/mac/Build/$1"
  fi
}

module_output_path() {
  local prefix
  prefix="$(resolve_xcframework_output_name "$1")"
  if [[ "${OUTPUT_PATH_SET}" == "true" ]]; then
    resolve_root_path "${OUTPUT_PATH}"
  elif [[ -n "${OUTPUT_DIR}" ]]; then
    printf '%s' "$(resolve_root_path "${OUTPUT_DIR}")/${prefix}-${LIBRARY_VERSION}.xcframework"
  elif [[ "${CONFIGURATION}" == "debug" ]]; then
    printf '%s' "${ROOT_DIR}/dist/${LIBRARY_VERSION}/mac/${prefix}-${LIBRARY_VERSION}-debug.xcframework"
  else
    printf '%s' "${ROOT_DIR}/dist/${LIBRARY_VERSION}/mac/${prefix}-${LIBRARY_VERSION}.xcframework"
  fi
}

# Checked before anything is written or deleted: every module that will be built (MacLibrary always, as the
# capi's dependency) and every output.
_GUARDED_MODULES=("MacLibrary")
for _m in "${MODULES[@]}"; do
  [[ "${_m}" == "MacLibraryCApi" ]] && _GUARDED_MODULES+=("MacLibraryCApi")
done
for _m in "${_GUARDED_MODULES[@]}"; do
  guard_build_root "$(module_build_root "${_m}")" "${_m}"
done
for _m in "${MODULES[@]}"; do
  _out="$(module_output_path "${_m}")"
  guard_xcframework_target "${_out}"
  if [[ "${_m}" == "MacLibraryCApi" ]]; then
    guard_removal_target "$(dirname -- "${_out}")/include/NativeToolkitC" "headers folder"
  fi
done

# Map script configuration to Xcode configuration.
XCODE_CONFIGURATION="Release"
[[ "${CONFIGURATION}" == "debug" ]] && XCODE_CONFIGURATION="Debug"

# The distributable frameworks are not signed (D-18, A): the app that embeds them signs them.
XCODE_EXTRA_SETTINGS=("CODE_SIGNING_ALLOWED=NO")
if [[ -n "${LIBRARY_VERSION}" ]]; then
  XCODE_EXTRA_SETTINGS+=("MARKETING_VERSION=${LIBRARY_VERSION}")
  echo "[info] Override framework marketing version: ${LIBRARY_VERSION}"
fi

ensure_xcode_developer_dir() {
  local current_developer_dir
  local detected_xcode_dir

  current_developer_dir="$(xcode-select -p 2>/dev/null || true)"
  if [[ -n "${DEVELOPER_DIR:-}" ]]; then
    return
  fi

  if [[ "${current_developer_dir}" == "/Library/Developer/CommandLineTools" ]]; then
    detected_xcode_dir="$(ls -d /Applications/Xcode*.app/Contents/Developer 2>/dev/null | head -n 1 || true)"
    if [[ -n "${detected_xcode_dir}" ]]; then
      export DEVELOPER_DIR="${detected_xcode_dir}"
      echo "[info] Using DEVELOPER_DIR=${DEVELOPER_DIR}"
    fi
  fi
}

ensure_xcode_developer_dir

if ! command -v xcodebuild >/dev/null 2>&1; then
  echo "Error: xcodebuild is not available." >&2
  exit 1
fi

# The capi's @c @implementation needs Swift 6.3 (Xcode 26.4 or later; D-16 builds with 26.6).
XCODE_VERSION_LINE="$(xcodebuild -version 2>/dev/null | head -n 1 || true)"
echo "[info] ${XCODE_VERSION_LINE:-xcodebuild -version printed nothing}"
for _m in "${MODULES[@]}"; do
  if [[ "${_m}" == "MacLibraryCApi" ]]; then
    if [[ ! "${XCODE_VERSION_LINE}" =~ ^Xcode\ ([0-9]+)\.([0-9]+) ]] \
        || (( BASH_REMATCH[1] < 26 || (BASH_REMATCH[1] == 26 && BASH_REMATCH[2] < 4) )); then
      echo "Error: MacLibraryCApi needs Xcode 26.4 or later (it is built with 26.6, D-16); this is '${XCODE_VERSION_LINE}'. Set DEVELOPER_DIR." >&2
      exit 1
    fi
  fi
done

resolve_next_build_number() {
  local project_path=$1
  local scheme=$2
  local current_build_number
  local pbxproj_path="${project_path}/project.pbxproj"

  current_build_number="$(xcodebuild -project "${project_path}" -scheme "${scheme}" -configuration "${XCODE_CONFIGURATION}" -showBuildSettings 2>/dev/null | awk -F' = ' '/CURRENT_PROJECT_VERSION/ {print $2; exit}')"

  if [[ -z "${current_build_number}" && -f "${pbxproj_path}" ]]; then
    current_build_number="$(awk -F'[=;]' '/CURRENT_PROJECT_VERSION/ {gsub(/[[:space:]]/, "", $2); if ($2 ~ /^[0-9]+$/) {print $2; exit}}' "${pbxproj_path}")"
    if [[ -n "${current_build_number}" ]]; then
      echo "[warn] Using CURRENT_PROJECT_VERSION from project.pbxproj fallback: ${current_build_number}" >&2
    fi
  fi

  if [[ -z "${current_build_number}" ]]; then
    echo "Error: Could not resolve CURRENT_PROJECT_VERSION from Xcode build settings or project.pbxproj." >&2
    exit 1
  fi

  if [[ ! "${current_build_number}" =~ ^[0-9]+$ ]]; then
    echo "Error: CURRENT_PROJECT_VERSION must be an integer to auto-increment (current: ${current_build_number})." >&2
    exit 1
  fi

  printf '%s' "$((current_build_number + 1))"
}

update_pbxproj_versions() {
  local pbxproj_path=$1
  local new_version="${2:-}"
  local new_build_number="${3:-}"
  local tmp_file

  if [[ ! -f "${pbxproj_path}" ]]; then
    echo "Error: project.pbxproj not found at ${pbxproj_path}" >&2
    exit 1
  fi

  tmp_file="$(mktemp)"
  awk -v version="${new_version}" -v build="${new_build_number}" '
    /MARKETING_VERSION[[:space:]]*=/ && version != "" {
      gsub(/MARKETING_VERSION[[:space:]]*=[[:space:]]*[^;]*;/, "MARKETING_VERSION = " version ";")
    }
    /CURRENT_PROJECT_VERSION[[:space:]]*=/ && build != "" {
      gsub(/CURRENT_PROJECT_VERSION[[:space:]]*=[[:space:]]*[^;]*;/, "CURRENT_PROJECT_VERSION = " build ";")
    }
    { print }
  ' "${pbxproj_path}" > "${tmp_file}"
  mv "${tmp_file}" "${pbxproj_path}"
}

# The version of both projects at once: the two frameworks of one build carry the same version (MP1-21), so
# -v writes it into both, whichever modules are built.
if [[ "${KEEP_PROJECT_VERSIONS}" == "false" && -n "${LIBRARY_VERSION}" ]]; then
  for _project in "${LIBRARY_PROJECT}" "${CAPI_PROJECT}"; do
    update_pbxproj_versions "${_project}/project.pbxproj" "${LIBRARY_VERSION}" ""
    echo "[info] Updated $(basename -- "${_project}")/project.pbxproj: MARKETING_VERSION=${LIBRARY_VERSION}"
  done
fi

# MacLibraryCApi depends on MacLibrary: MacLibrary is always built first, as an implicit dependency when it is
# not asked for.
_IMPLICIT_MODULES=()
_has_dependent=false
_has_library=false
for _m in "${MODULES[@]}"; do
  [[ "${_m}" == "MacLibraryCApi" ]] && _has_dependent=true
  [[ "${_m}" == "MacLibrary" ]] && _has_library=true
done
if [[ "${_has_dependent}" == "true" && "${_has_library}" == "false" ]]; then
  _IMPLICIT_MODULES+=("MacLibrary")
fi

# Canonical build order: MacLibrary always before MacLibraryCApi.
BUILD_MODULES=()
for _ord_m in MacLibrary MacLibraryCApi; do
  _found_m=false
  for _cm in ${_IMPLICIT_MODULES[@]+"${_IMPLICIT_MODULES[@]}"} "${MODULES[@]}"; do
    [[ "${_cm}" == "${_ord_m}" ]] && _found_m=true && break
  done
  [[ "${_found_m}" == "true" ]] && BUILD_MODULES+=("${_ord_m}")
done

# Which sources the distributable is from: check_mac_dist.py compares them with the tree (scripts/common/dist_source.py).
# Only a release build of both modules replaces all of it; any other build takes the record away.
SOURCE_RECORD=drop
if [[ "${CONFIGURATION}" == "release" && " ${MODULES[*]} " == *" MacLibrary "* && " ${MODULES[*]} " == *" MacLibraryCApi "* ]]; then
  SOURCE_RECORD=begin
fi
SOURCE_FOLDER="$(dirname -- "$(module_output_path "${MODULES[0]}")")"
python3 -I "${ROOT_DIR}/scripts/common/dist_source.py" "${SOURCE_RECORD}" mac "${SOURCE_FOLDER}" "$$"

# The MacLibrary archive, which MacLibraryCApi is compiled against.
_LIBRARY_ARCHIVE=""

for MODULE in "${BUILD_MODULES[@]}"; do
  case "${MODULE}" in
    MacLibrary)
      MODULE_PROJECT_PATH="${LIBRARY_PROJECT}"
      MODULE_SCHEME="MacLibrary"
      MODULE_FRAMEWORK="MacLibrary"
      ;;
    MacLibraryCApi)
      MODULE_PROJECT_PATH="${CAPI_PROJECT}"
      MODULE_SCHEME="MacLibraryCApi"
      MODULE_FRAMEWORK="MacLibraryCApi"
      ;;
    *)
      echo "Error: Unknown module '${MODULE}'. Valid modules: MacLibrary, MacLibraryCApi" >&2
      exit 1
      ;;
  esac
  MODULE_BUILD_ROOT="$(module_build_root "${MODULE}")"

  # An implicit module is built only as a dependency: its build number is not incremented and it has no
  # xcframework output. (MARKETING_VERSION is written into both projects above, implicit or not.)
  _is_implicit=false
  for _im in ${_IMPLICIT_MODULES[@]+"${_IMPLICIT_MODULES[@]}"}; do
    [[ "${_im}" == "${MODULE}" ]] && _is_implicit=true && break
  done

  MODULE_ARCHIVE_PATH="${MODULE_BUILD_ROOT}/${MODULE_SCHEME}-macOS.xcarchive"
  MODULE_DERIVED_DATA_PATH="${MODULE_BUILD_ROOT}/DerivedData"

  if [[ ! -d "${MODULE_PROJECT_PATH}" ]]; then
    echo "Error: macOS project not found at ${MODULE_PROJECT_PATH}" >&2
    exit 1
  fi

  MODULE_XCODE_EXTRA_SETTINGS=("${XCODE_EXTRA_SETTINGS[@]}")
  if [[ "${_is_implicit}" == "false" && "${CONFIGURATION}" == "release" && "${KEEP_PROJECT_VERSIONS}" == "false" ]]; then
    MODULE_NEXT_BUILD_NUMBER="$(resolve_next_build_number "${MODULE_PROJECT_PATH}" "${MODULE_SCHEME}")"
    MODULE_XCODE_EXTRA_SETTINGS+=("CURRENT_PROJECT_VERSION=${MODULE_NEXT_BUILD_NUMBER}")
    update_pbxproj_versions "${MODULE_PROJECT_PATH}/project.pbxproj" "" "${MODULE_NEXT_BUILD_NUMBER}"
    echo "[info] [${MODULE}] Incremented the release build number in project.pbxproj: ${MODULE_NEXT_BUILD_NUMBER}"
  fi

  _build_settings=("${MODULE_XCODE_EXTRA_SETTINGS[@]}" "MACOSX_DEPLOYMENT_TARGET=${MINIMUM_MACOS}")
  if [[ "${MODULE}" == "MacLibrary" ]]; then
    # The Swift API ships its interface (library evolution).
    _build_settings+=("BUILD_LIBRARY_FOR_DISTRIBUTION=YES" "ENABLE_MODULE_VERIFIER=NO")
  else
    # The capi keeps its project's BUILD_LIBRARY_FOR_DISTRIBUTION=NO (part 1, 5.4, MP1-21): it ships no Swift
    # module. It is compiled against the MacLibrary that ships with it (quoted inside the value: Xcode splits a
    # list setting at spaces).
    if [[ -z "${_LIBRARY_ARCHIVE}" ]]; then
      echo "Error: MacLibraryCApi needs the MacLibrary archive of this run." >&2
      exit 1
    fi
    _build_settings+=("FRAMEWORK_SEARCH_PATHS=\"${_LIBRARY_ARCHIVE}/Products/Library/Frameworks\"")
  fi

  # Clean previous build artifacts.
  echo "[clean] [${MODULE}] Cleaning previous build root"
  guard_build_root "${MODULE_BUILD_ROOT}" "${MODULE_SCHEME}"
  rm -rf "${MODULE_BUILD_ROOT}"
  mkdir -p "${MODULE_BUILD_ROOT}"
  : > "${MODULE_BUILD_ROOT}/${BUILD_ROOT_MARK}"

  # Archive the macOS framework (arm64 and x86_64: the Release default of generic/platform=macOS).
  echo "[archive] [${MODULE}] Building ${MODULE_SCHEME} (${XCODE_CONFIGURATION}) for macOS (min ${MINIMUM_MACOS})"
  xcodebuild archive \
    -project "${MODULE_PROJECT_PATH}" \
    -scheme "${MODULE_SCHEME}" \
    -configuration "${XCODE_CONFIGURATION}" \
    -destination "generic/platform=macOS" \
    -archivePath "${MODULE_ARCHIVE_PATH}" \
    -derivedDataPath "${MODULE_DERIVED_DATA_PATH}" \
    SKIP_INSTALL=NO \
    "${_build_settings[@]}"

  MODULE_FRAMEWORK_PATH="${MODULE_ARCHIVE_PATH}/Products/Library/Frameworks/${MODULE_FRAMEWORK}.framework"
  if [[ ! -d "${MODULE_FRAMEWORK_PATH}" ]]; then
    echo "Error: Framework not found at ${MODULE_FRAMEWORK_PATH}" >&2
    exit 1
  fi

  if [[ "${MODULE}" == "MacLibrary" ]]; then
    _LIBRARY_ARCHIVE="${MODULE_ARCHIVE_PATH}"
  fi

  if [[ "${_is_implicit}" == "true" ]]; then
    echo "[dep] [${MODULE}] Built the dependency archive (no xcframework output)"
    continue
  fi

  # A versioned framework is a framework only with its links: Versions/Current and the links at the top
  # (D-9). The capi's top-level Headers link is made by its MacLibraryCApiHeadersLink target (part 1, MP1-3).
  for _link in "Versions/Current" "${MODULE_FRAMEWORK}" "Resources" "Modules"; do
    if [[ ! -L "${MODULE_FRAMEWORK_PATH}/${_link}" ]]; then
      echo "Error: ${MODULE_FRAMEWORK}.framework/${_link} in the archive is not a symbolic link." >&2
      exit 1
    fi
  done
  if [[ "${MODULE}" == "MacLibraryCApi" && ! -L "${MODULE_FRAMEWORK_PATH}/Headers" ]]; then
    echo "Error: MacLibraryCApi.framework/Headers in the archive is not a symbolic link (part 1, MP1-3)." >&2
    exit 1
  fi

  XCFRAMEWORK_TARGET="$(module_output_path "${MODULE}")"
  guard_xcframework_target "${XCFRAMEWORK_TARGET}"

  # create-xcframework copies the framework with its symbolic links; the output is not copied again (the
  # rsync -aL of 1.x turned every link into a copy, and codesign --verify failed on the result).
  mkdir -p "$(dirname -- "${XCFRAMEWORK_TARGET}")"
  rm -rf "${XCFRAMEWORK_TARGET}"
  echo "[package] [${MODULE}] Creating XCFramework"
  xcodebuild -create-xcframework \
    -framework "${MODULE_FRAMEWORK_PATH}" \
    -output "${XCFRAMEWORK_TARGET}"

  # The ABI descriptors (*.abi.json) that library evolution writes next to the interfaces name the source files
  # by their absolute paths on the machine that built them (its user name and home folder). No consumer reads
  # them, so they do not ship; check_mac_dist.py fails a file that names a builder's path.
  while IFS= read -r _descriptor; do
    rm -f "${_descriptor}"
    echo "[package] [${MODULE}] Removed $(basename -- "${_descriptor}") (it names the builder's paths)"
  done < <(find "${XCFRAMEWORK_TARGET}" -type f -name '*.abi.json')

  # The licence text at the top of the xcframework, which is copied out alone (scripts/common/dist_licence.py).
  cp "${ROOT_DIR}/LICENSE" "${XCFRAMEWORK_TARGET}/LICENSE"

  echo "[done] [${MODULE}] Created ${XCFRAMEWORK_TARGET}"

  # The debug symbols of what a release ships; the release attaches them (scripts/common/dist_symbols.py).
  # The folder itself, however the option wrote it (./dist, a link).
  _os_folder="$(cd -- "$(dirname -- "${XCFRAMEWORK_TARGET}")" && /bin/pwd -P)"
  _release="$(basename -- "$(dirname -- "${_os_folder}")")"
  if [[ "${CONFIGURATION}" == "release" && "${_os_folder}" == "$(cd -- "${ROOT_DIR}" && /bin/pwd -P)/dist/${_release}/mac" ]]; then
    symbols_target="${ROOT_DIR}/build/symbols/${_release}/mac"
    python3 -I "${ROOT_DIR}/scripts/common/dist_symbols.py" "${symbols_target}/macos-arm64_x86_64/${MODULE_FRAMEWORK}.framework.dSYM" \
      "${MODULE_ARCHIVE_PATH}/dSYMs/${MODULE_FRAMEWORK}.framework.dSYM"
    echo "[done] [${MODULE}] Copied the debug symbols to ${symbols_target}"
  fi

  if [[ "${MODULE}" == "MacLibraryCApi" ]]; then
    # The loose copy of the public headers, for tools that read headers only (plan 3, D-10). check_mac_dist.py
    # compares it with the framework's Headers/NativeToolkitC/.
    HEADERS_TARGET="$(dirname -- "${XCFRAMEWORK_TARGET}")/include/NativeToolkitC"
    guard_headers_target "${HEADERS_TARGET}"
    guard_removal_target "${HEADERS_TARGET}" "headers folder"
    rm -rf "${HEADERS_TARGET:?}"
    mkdir -p "${HEADERS_TARGET}"
    cp "${HEADERS_SOURCE}/"*.h "${HEADERS_TARGET}/"
    echo "[done] [${MODULE}] Copied the public headers to ${HEADERS_TARGET}"
  fi
done

if [[ "${SOURCE_RECORD}" == "begin" ]]; then
  cp "${ROOT_DIR}/LICENSE" "${SOURCE_FOLDER}/LICENSE"
  python3 -I "${ROOT_DIR}/scripts/common/dist_source.py" end mac "${SOURCE_FOLDER}" "$$"
fi
