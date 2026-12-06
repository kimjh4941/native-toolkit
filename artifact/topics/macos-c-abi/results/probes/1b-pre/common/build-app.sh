#!/bin/zsh
# Build a probe .app from one Swift source, ad-hoc signed. Used by the 1b-pre probes; run inside the VM
# (this Mac may run it with --build-only to check that the source compiles; nothing is launched).
#
#   build-app.sh <name> <bundle id> <sources, colon separated: main.swift last> [--sandbox] [--hardened] [--dlv] [--embed <framework>...]
#                [--out <folder>] [--build-only]
#
#   --sandbox   App Sandbox with user-selected read-write files
#   --hardened  Hardened Runtime (codesign -o runtime)
#   --dlv       com.apple.security.cs.disable-library-validation (with --hardened)
#   --embed     copy a framework into Contents/Frameworks with ditto (keeps the symlinks) and re-sign it ad-hoc
#   --plugins   put the embedded frameworks in Contents/PlugIns instead of Contents/Frameworks
set -e
NAME=$1; BID=$2; SRC=$3; shift 3
OUT=$HOME/ntk/probe; SANDBOX=; HARDENED=; DLV=; EMBED=(); PLUGINS=; BUILD_ONLY=
while (( $# )); do case $1 in
  --sandbox) SANDBOX=1 ;; --hardened) HARDENED=1 ;; --dlv) DLV=1 ;; --plugins) PLUGINS=1 ;;
  --embed) EMBED+=("$2"); shift ;; --out) OUT=$2; shift ;; --build-only) BUILD_ONLY=1 ;;
  *) echo "unknown $1"; exit 2 ;; esac; shift; done
APP=$OUT/$NAME.app
rm -rf "$APP"; mkdir -p "$APP/Contents/MacOS"
cat > "$APP/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>$BID</string>
<key>CFBundleExecutable</key><string>$NAME</string>
<key>CFBundleName</key><string>$NAME</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>15.0</string>
</dict></plist>
P
FWDIR=Frameworks; [[ -n $PLUGINS ]] && FWDIR=PlugIns
LINK=()
for fw in "${EMBED[@]}"; do
  mkdir -p "$APP/Contents/$FWDIR"; ditto "$fw" "$APP/Contents/$FWDIR/$(basename "$fw")"
  LINK+=(-F "$(dirname "$fw")" -framework "$(basename "$fw" .framework)")
done
xcrun swiftc -swift-version 5 -O -target arm64-apple-macos15.0 "${LINK[@]}" \
  -Xlinker -rpath -Xlinker @executable_path/../Frameworks -Xlinker -rpath -Xlinker @executable_path/../PlugIns \
  ${(s/:/)SRC} -o "$APP/Contents/MacOS/$NAME"
[[ -n $BUILD_ONLY ]] && { echo "compiled $APP (not signed, not registered)"; exit 0; }
ENT=$(mktemp -t ntk-ent); { echo '<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict>'
  [[ -n $SANDBOX ]] && echo '<key>com.apple.security.app-sandbox</key><true/><key>com.apple.security.files.user-selected.read-write</key><true/>'
  [[ -n $DLV ]] && echo '<key>com.apple.security.cs.disable-library-validation</key><true/>'
  echo '</dict></plist>'; } > "$ENT"
for fw in "$APP/Contents/$FWDIR"/*.framework(N); do codesign --force --sign - "$fw"; done
OPTS=(--force --sign - --entitlements "$ENT"); [[ -n $HARDENED ]] && OPTS+=(-o runtime)
codesign "${OPTS[@]}" "$APP"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$APP"
echo "built $APP ($BID) sandbox=${SANDBOX:-0} hardened=${HARDENED:-0} dlv=${DLV:-0} fw=$FWDIR"
