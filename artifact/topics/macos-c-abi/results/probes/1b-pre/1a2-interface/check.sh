#!/bin/zsh
# 1a-2: MacLibrary built by Xcode 26.6 (the build Xcode) is readable by Xcode 26.3 (the consumer floor,
# D-16): both interfaces of the single slice (arm64, x86_64) typecheck with 26.3, and a 26.3 client that
# imports MacLibrary compiles. Build only (category 1; may run on this Mac).
#   check.sh <repo root> [<work folder>]
set -u
R=$(cd "${1:?repo root}" && pwd); W=${2:-${TMPDIR:-/tmp}/ntk-1a2}; rm -rf "$W"; mkdir -p "$W"
X66=/Applications/Xcode26.6.app/Contents/Developer; X63=/Applications/Xcode26.3.app/Contents/Developer
DEVELOPER_DIR=$X66 xcodebuild -project "$R/mac/MacLibrary/MacLibrary.xcodeproj" -scheme MacLibrary -configuration Release \
  -destination 'generic/platform=macOS' -derivedDataPath "$W/dd" BUILD_LIBRARY_FOR_DISTRIBUTION=YES ENABLE_MODULE_VERIFIER=NO \
  CODE_SIGNING_ALLOWED=NO clean build > "$W/build.log" 2>&1 || { echo "FAIL build (see $W/build.log)"; exit 1; }
P=$W/dd/Build/Products/Release; M=$(find "$P" -maxdepth 5 -type d -name MacLibrary.swiftmodule | head -1)
st=0
SDK63=$(DEVELOPER_DIR=$X63 xcrun --sdk macosx --show-sdk-path)
for a in arm64 x86_64; do
  if DEVELOPER_DIR=$X63 xcrun swift-frontend -typecheck-module-from-interface "$M/$a-apple-macos.swiftinterface" \
       -module-name MacLibrary -sdk "$SDK63" -target $a-apple-macos15.0 -F "$P" -module-cache-path "$W/mc-$a" > "$W/tc-$a.log" 2>&1; then
    echo "ok   26.3 typechecks the $a interface"; else echo "FAIL 26.3 $a: $(head -3 $W/tc-$a.log)"; st=1; fi
done
cat > "$W/client.swift" <<'S'
import MacLibrary
let options = OpenDialogOptions()
print(options.canChooseFiles, MacClipboardManager.defaultObservationInterval)
S
for a in arm64 x86_64; do
  DEVELOPER_DIR=$X63 xcrun swiftc -target $a-apple-macos15.0 -F "$P" -framework MacLibrary -module-cache-path "$W/mc-c-$a" "$W/client.swift" -o "$W/client-$a" > "$W/client-$a.log" 2>&1 \
    && echo "ok   26.3 client imports MacLibrary ($a)" || { echo "FAIL 26.3 client $a: $(head -3 $W/client-$a.log)"; st=1; }
done
exit $st
