#!/bin/bash
# Builds MacLibrary.framework with Xcode 26.6 (Release, library evolution) and then, with Xcode 26.3,
# (1) verifies the 26.6 module interface and (2) compiles and links consumer.swift against it.
# Usage: build.sh <work dir>  (the repository is found from this script's place). Builds only; runs nothing.
set -eu
WORK=$1
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../../.." && pwd)
mkdir -p "$WORK"
DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer xcodebuild \
  -project "$REPO/mac/MacLibrary/MacLibrary.xcodeproj" -scheme MacLibrary -configuration Release \
  -destination 'generic/platform=macOS' -derivedDataPath "$WORK/dd-26.6" \
  BUILD_LIBRARY_FOR_DISTRIBUTION=YES ENABLE_MODULE_VERIFIER=NO MACOSX_DEPLOYMENT_TARGET=15.0 CODE_SIGNING_ALLOWED=NO \
  clean build > "$WORK/build-26.6.log" 2>&1
PRODUCTS="$WORK/dd-26.6/Build/Products/Release"
export DEVELOPER_DIR=/Applications/Xcode26.3.app/Contents/Developer
SDK=$(xcrun --show-sdk-path --sdk macosx)
xcrun swiftc --version
for ARCH in arm64 x86_64; do
  xcrun swift-frontend -typecheck-module-from-interface \
    "$PRODUCTS/MacLibrary.framework/Modules/MacLibrary.swiftmodule/$ARCH-apple-macos.swiftinterface" \
    -module-name MacLibrary -target "$ARCH-apple-macos15.0" -sdk "$SDK" -F "$PRODUCTS" \
    -module-cache-path "$WORK/mcache"
  echo "interface $ARCH: verified by 26.3"
  # 26.3 cannot load the binary module 26.6 wrote, so it builds the module from the interface.
  xcrun swiftc -swift-version 6 -target "$ARCH-apple-macos15.0" -sdk "$SDK" -F "$PRODUCTS" \
    -module-cache-path "$WORK/mcache" -parse-as-library -emit-library -o "$WORK/consumer-$ARCH.dylib" \
    -framework MacLibrary -Xlinker -rpath -Xlinker "$PRODUCTS" "$HERE/consumer.swift"
  echo "consumer $ARCH: built by 26.3"
done
