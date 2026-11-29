#!/bin/zsh
# 1a-11 inside the VM: builds the writer (command-line, another process) and the reader app, and turns on
# the paste privacy preview for the reader only.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); W=$HOME/ntk/1a11; mkdir -p "$W"
xcrun swiftc -O -target arm64-apple-macos15.0 "$HERE/writer.swift" -o "$W/writer"
"$HERE/../common/build-app.sh" Ntk1a11 dev.ntkprobe.1a11 "$HERE/../common/log.swift:$HERE/main.swift"
defaults write dev.ntkprobe.1a11 EnablePasteboardPrivacyDeveloperPreview -bool yes
echo "reader ready; run uitest/Clip1a11Tests.swift"
