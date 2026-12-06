#!/bin/zsh
# 1a-5 inside the VM: the four combinations, with the exit status of each.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); W=$HOME/ntk/1a5; rm -rf "$W"; mkdir -p "$W"
xcrun swiftc -O -target arm64-apple-macos15.0 "$HERE/main.swift" -o "$W/bundleless"
"$HERE/../common/build-app.sh" NtkBundleless dev.ntkprobe.bundleless "$HERE/main.swift" --out "$W" >/dev/null
for exe in "$W/bundleless" "$W/NtkBundleless.app/Contents/MacOS/NtkBundleless"; do
  for a in "" --touch-center; do
    echo "== $(basename "$exe") $a"; "$exe" ${a:+$a}; echo "exit=$?"
  done
done
