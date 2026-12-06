// macos-c-abi 1b-pre MM-13 (Swift design SW-26, part 1 MP1-12): requesting notification authorization
// while the app is in the background. The probe starts, waits --request-after seconds (the UI test brings
// Finder to the front meanwhile), records NSApp.isActive, then calls requestAuthorization and records the
// answer and how long it took. With --request-again it asks a second time after the answer (already
// decided) with more options. VM only, after ncreset.sh of the 0a spike (undetermined state).
import AppKit
import UserNotifications

func arg(_ n: String) -> String? { let a = CommandLine.arguments; guard let i = a.firstIndex(of: n), i + 1 < a.count else { return nil }; return a[i + 1] }
func request(_ options: UNAuthorizationOptions, _ label: String, then: (() -> Void)? = nil) {
    let started = Date()
    log("\(label) request isActive=\(NSApp.isActive) options=\(options.rawValue)")
    UNUserNotificationCenter.current().requestAuthorization(options: options) { ok, err in
        DispatchQueue.main.async {
            log("\(label) answer granted=\(ok) err=\(String(describing: err)) elapsed=\(String(format: "%.2f", Date().timeIntervalSince(started)))s isActive=\(NSApp.isActive)")
            UNUserNotificationCenter.current().getNotificationSettings { s in log("\(label) status=\(s.authorizationStatus.rawValue)") ; DispatchQueue.main.async { then?() } }
        }
    }
}
let window = NSWindow(contentRect: NSRect(x: 200, y: 200, width: 360, height: 120), styleMask: [.titled], backing: .buffered, defer: false)
window.title = "ntk mm13"
let app = NSApplication.shared
app.setActivationPolicy(.regular)
DispatchQueue.main.async {
    window.makeKeyAndOrderFront(nil)
    let after = Double(arg("--request-after") ?? "4") ?? 4
    DispatchQueue.main.asyncAfter(deadline: .now() + after) {
        request([.alert, .sound], "first") {
            if CommandLine.arguments.contains("--request-again") { request([.alert, .sound, .badge], "again") { exit(0) } }
            else { DispatchQueue.main.asyncAfter(deadline: .now() + 1) { exit(0) } }
        }
    }
}
app.run()
