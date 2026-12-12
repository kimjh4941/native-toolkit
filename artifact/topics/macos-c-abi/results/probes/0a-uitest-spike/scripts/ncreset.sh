#!/bin/zsh
# Inside the VM only: drop the notification settings of the given bundle ids and restart the notification
# daemons, so the next requestAuthorization asks again. Quit the apps first. dnd_prefs is not touched
# (see nc-allow-when-shared.sh).
#   15: ~/Library/Preferences/com.apple.ncprefs.plist (as before)
#   26: usernoted's group container (2026-11-29: 26 keeps the settings there; written with defaults export /
#       import, as scripts/mac/test_mac.sh does for the sample on 26)
# usage: ncreset.sh <bundle id>...
[[ "$(/usr/sbin/sysctl -n kern.hv_vmm_present 2>/dev/null)" == 1 ]] || { echo "ncreset.sh runs only in the VM" >&2; exit 2; }
DROP='import plistlib, sys
d = plistlib.loads(sys.stdin.buffer.read()); ids = set(sys.argv[1:])
before = len(d.get("apps", []))
d["apps"] = [a for a in d.get("apps", []) if a.get("bundle-id") not in ids]
print("apps", before, "->", len(d["apps"]), file=sys.stderr)
sys.stdout.buffer.write(plistlib.dumps(d))'
if [[ "$(/usr/bin/sw_vers -productVersion | cut -d. -f1)" -ge 26 ]]; then
  P="$HOME/Library/Group Containers/group.com.apple.usernoted/Library/Preferences/group.com.apple.usernoted.plist"
  T=$(mktemp -t ntk-ncreset)
  /usr/bin/defaults export "$P" - | /usr/bin/python3 -c "$DROP" "$@" > "$T" && /usr/bin/defaults import "$P" "$T"
  rm -f "$T"
  killall usernoted NotificationCenter 2>/dev/null
  sleep 3
  /usr/bin/defaults export "$P" - | grep -c "<key>bundle-id</key>"
else
  P=~/Library/Preferences/com.apple.ncprefs.plist
  T=$(mktemp -t ntk-ncreset)
  /usr/bin/python3 -c "$DROP" "$@" < "$P" > "$T" && /usr/bin/python3 -c 'import plistlib,sys; plistlib.dump(plistlib.load(open(sys.argv[1],"rb")), open(sys.argv[2],"wb"), fmt=plistlib.FMT_BINARY)' "$T" "$P"
  rm -f "$T"
  killall cfprefsd usernoted NotificationCenter 2>/dev/null
  sleep 2
  defaults read com.apple.ncprefs apps | grep -c "bundle-id"
fi
