#!/bin/zsh
# 1a-4 inside the VM. Needs the 1a-9 skeleton's xcframeworks (results/probes/1a9-unity-handoff/build.sh
# built on this Mac and copied in with tar over ssh). The same-Team (Apple Development) case is NOT run
# here: it needs the user's certificate and an approval on this Mac (device-testing.md); it is listed in
# the plan as a separate approved step.
#   run.sh <folder with ntk-probe-mac-1.0.0.xcframework and ntk-probe-mac-capi-1.0.0.xcframework>
set -u
HERE=$(cd "$(dirname "$0")" && pwd); X=${1:?xcframework folder}; W=$HOME/ntk/1a4; mkdir -p "$W"
S=macos-arm64_x86_64
CORE=$X/ntk-probe-mac-1.0.0.xcframework/$S/NtkProbeMac.framework
CAPI=$X/ntk-probe-mac-capi-1.0.0.xcframework/$S/NtkProbeMacCApi.framework
echo "synthetic fixture for 1a-4" > "$W/fixture.txt"
B="$HERE/../common/build-app.sh"
build() { "$B" "$1" "dev.ntkprobe.$2" "$HERE/../common/log.swift:$HERE/main.swift" --embed "$CORE" --embed "$CAPI" "${@:3}"; }
build Ntk1a4Plain plain
build Ntk1a4HR hr --hardened
build Ntk1a4HRDlv hrdlv --hardened --dlv
build Ntk1a4Sbx sbx --sandbox
build Ntk1a4SbxHR sbxhr --sandbox --hardened
for n in Ntk1a4Plain Ntk1a4HR Ntk1a4HRDlv Ntk1a4Sbx Ntk1a4SbxHR; do
  open -W -n "$HOME/ntk/probe/$n.app" --args "$W/$n-launch.log" --mode launch; echo "$n open exit=$?"
  codesign -d --entitlements - "$HOME/ntk/probe/$n.app" 2>/dev/null | grep -o 'com.apple.security[a-z.-]*' | tr '\n' ' '; echo
done
echo "panel and reread: run uitest/Sign1a4Tests.swift, then: open -W -n ~/ntk/probe/Ntk1a4Sbx.app --args $W/reread.log --mode reread"
