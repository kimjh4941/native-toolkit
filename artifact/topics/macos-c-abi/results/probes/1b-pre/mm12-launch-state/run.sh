#!/bin/zsh
# MM-12 inside the VM. Builds the probe and runs the launches that need no clicks; the cold start by a
# notification click is driven by uitest/Mm12ColdStartTests.swift (placed in the sample's UI test copy).
#   run.sh <out folder>
set -e
HERE=$(cd "$(dirname "$0")" && pwd); OUT=${1:-$HOME/ntk/mm12}; mkdir -p "$OUT"
"$HERE/../common/build-app.sh" NtkMm12 dev.ntkprobe.mm12 "$HERE/../common/log.swift:$HERE/main.swift"
APP=$HOME/ntk/probe/NtkMm12.app/Contents/MacOS/NtkMm12
for at in main willFinish didFinish late; do
  for n in 1 2; do
    # open(1) gives an ordinary LaunchServices launch; the app quits itself after 6 s.
    open -W -n "$HOME/ntk/probe/NtkMm12.app" --args "$OUT/open-$at-$n.log" --install-at $at --install-after 3 --quit-after 6
  done
done
# Launched in the background (-g: not brought to the front) and never activated.
open -W -n -g "$HOME/ntk/probe/NtkMm12.app" --args "$OUT/open-background.log" --install-at willFinish --quit-after 6
grep -h "state at=\|install at=" "$OUT"/open-*.log | sort | uniq -c
