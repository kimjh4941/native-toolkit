#!/bin/zsh
# 1a-1 (header placement, include forms) and 1a-3 (rpath, Contents/Frameworks vs Contents/PlugIns) on the
# 1a-9 skeleton's xcframeworks. Static checks and compiles are category 1 and may run on this Mac; the
# launches (--run) are done in the VM.
#   check.sh <folder with the two xcframeworks and include/> [--run]
set -u
HERE=$(cd "$(dirname "$0")" && pwd); X=$(cd "${1:?xcframework folder}" && pwd); RUN=${2:-}
S=macos-arm64_x86_64
CORE=$X/ntk-probe-mac-1.0.0.xcframework/$S; CAPI=$X/ntk-probe-mac-capi-1.0.0.xcframework/$S
FW=$CAPI/NtkProbeMacCApi.framework
W=${TMPDIR:-/tmp}/ntk-1a1-1a3; rm -rf "$W"; mkdir -p "$W"
st=0; ok() { echo "ok   $*"; }; ng() { echo "FAIL $*"; st=1; }
echo "== 1a-1 layout"
[[ -f $FW/Versions/A/Headers/NativeToolkitC/Common.h ]] && ok "Versions/A/Headers/NativeToolkitC/Common.h" || ng "headers not in Versions/A/Headers/NativeToolkitC"
[[ -L $FW/Headers ]] && ok "top-level Headers is a symlink -> $(readlink $FW/Headers)" || ng "no top-level Headers link"
[[ -f $FW/Modules/module.modulemap ]] && ok "module map: $(tr '\n' ' ' < $FW/Modules/module.modulemap)" || ng "no module map"
for bad in Modules/NtkProbeMacCApi.swiftmodule Headers/NtkProbeMacCApi-Swift.h; do [[ -e $FW/$bad ]] && ng "ships $bad" || ok "does not ship $bad"; done
echo "== 1a-1 include forms"
for form in 1 2 3; do
  extra=(); [[ $form == 2 ]] && extra=(-I "$X/include")
  if xcrun clang -std=c11 -Wall -Werror -arch arm64 -arch x86_64 -mmacosx-version-min=15.0 -DINCLUDE_FORM=$form \
       -F "$CAPI" "${extra[@]}" -framework NtkProbeMacCApi "$HERE/client.c" -o "$W/client$form" 2>"$W/client$form.err"; then
    ok "include form $form compiles"
  else
    [[ $form == 3 ]] && echo "info include form 3 (<NativeToolkitC/...> with -F only) does not compile: $(head -1 $W/client3.err)" || ng "include form $form: $(head -1 $W/client$form.err)"
  fi
done
xcrun clang -fmodules -Wall -Werror -arch arm64 -mmacosx-version-min=15.0 -F "$CAPI" -framework NtkProbeMacCApi "$HERE/client.m" -o "$W/clientm" 2>"$W/clientm.err" \
  && ok "@import NtkProbeMacCApi compiles" || ng "@import: $(head -1 $W/clientm.err)"
echo "== 1a-3 rpaths of the C ABI binary"
for a in arm64 x86_64; do echo "rpath ($a): $(otool -arch $a -l $FW/NtkProbeMacCApi | awk '/LC_RPATH/{f=1} f&&/path /{print $2; f=0}' | tr '\n' ' ')"; done
echo "== 1a-3 bundle layouts (launch only with --run, in the VM)"
for layout in frameworks plugins-capi plugins-both; do
  A=$W/$layout.app/Contents; mkdir -p "$A/MacOS" "$A/Frameworks" "$A/PlugIns"
  case $layout in
    frameworks)   ditto "$CORE/NtkProbeMac.framework" "$A/Frameworks/NtkProbeMac.framework"; ditto "$FW" "$A/Frameworks/NtkProbeMacCApi.framework" ;;
    plugins-capi) ditto "$CORE/NtkProbeMac.framework" "$A/Frameworks/NtkProbeMac.framework"; ditto "$FW" "$A/PlugIns/NtkProbeMacCApi.framework" ;;
    plugins-both) ditto "$CORE/NtkProbeMac.framework" "$A/PlugIns/NtkProbeMac.framework"; ditto "$FW" "$A/PlugIns/NtkProbeMacCApi.framework" ;;
  esac
  xcrun clang -std=c11 -arch arm64 -mmacosx-version-min=15.0 -DINCLUDE_FORM=1 -F "$CAPI" -framework NtkProbeMacCApi \
    -Wl,-rpath,@executable_path/../Frameworks -Wl,-rpath,@executable_path/../PlugIns "$HERE/client.c" -o "$A/MacOS/client"
  [[ -L $A/PlugIns/NtkProbeMacCApi.framework/Versions/Current || -L $A/Frameworks/NtkProbeMacCApi.framework/Versions/Current ]] && ok "$layout keeps Versions/Current" || ng "$layout lost symlinks"
  if [[ $RUN == --run ]]; then "$A/MacOS/client" && ok "$layout runs" || ng "$layout does not run"; fi
done
exit $st
