// macos-c-abi 1b-pre 1a-5 (part 1 MP1-7, Swift design 8.5.4, SW-25): which check tells a process
// without an app bundle, and that UNUserNotificationCenter.current() is what stops it.
//   bundleless [--touch-center]
// Prints Bundle.main facts; with --touch-center it then calls UNUserNotificationCenter.current() (expected
// to stop the process when there is no bundle). run.sh runs it as a plain command-line tool and as the
// executable of a minimal .app, each with and without --touch-center, and records the exit status.
// No notification is shown or scheduled. Run in the VM.
import Foundation
import UserNotifications

let b = Bundle.main
print("bundleIdentifier=\(b.bundleIdentifier ?? "nil")")
print("bundleURL=\(b.bundleURL.lastPathComponent) pathExtension=\(b.bundleURL.pathExtension)")
print("infoDictionary.CFBundlePackageType=\(b.infoDictionary?["CFBundlePackageType"] as? String ?? "nil")")
print("isApp=\(b.bundleURL.pathExtension == "app" && b.bundleIdentifier != nil)")
if CommandLine.arguments.contains("--touch-center") {
    print("touching UNUserNotificationCenter.current()"); fflush(stdout)
    let c = UNUserNotificationCenter.current()
    print("center=\(type(of: c)) (did not stop)")
}
