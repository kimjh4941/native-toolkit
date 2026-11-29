// macos-c-abi 1b-pre MM-12 (Swift design SW-18, part 1 MP1-5): what NSRunningApplication.current
// .isFinishedLaunching and NSApp.isRunning say at each point of the launch, and whether a late install
// would misclassify the first ordinary click as the launch response.
//
// Records, per launch: main (before NSApplication exists), willFinishLaunching, didFinishLaunching (and
// inside the delegate method, before returning), the first didBecomeActive, and a delayed point
// (--install-after <seconds>). The notification delegate is installed at the point chosen by
// --install-at (main | willFinish | didFinish | late) so that the order of didReceive against the first
// didBecomeActive can be read for each install time. A notification is scheduled with --post <seconds>
// (the UI test or the runner clicks it; with --quit-after-post the app quits so the click cold-starts it).
// Run only in the test VM. Log path: first argument (default /tmp/ntk-mm12.log); in the sandbox-free
// probe the log is a plain file.
import AppKit
import UserNotifications

func state(_ where_: String) {
    let app = NSApp  // nil before NSApplication.shared is touched
    log("state at=\(where_) isFinishedLaunching=\(NSRunningApplication.current.isFinishedLaunching) nsApp=\(app != nil) isRunning=\(app?.isRunning ?? false) isActive=\(app?.isActive ?? false)")
}
func arg(_ name: String) -> String? {
    let a = CommandLine.arguments
    guard let i = a.firstIndex(of: name), i + 1 < a.count else { return nil }
    return a[i + 1]
}
// A launch with arguments keeps its install time for the next launch without arguments (the cold start by
// the click), so that the relaunched process installs at the same point (2026-11-29).
if CommandLine.arguments.count > 1 { UserDefaults.standard.set(arg("--install-at") ?? "willFinish", forKey: "ntkNextInstallAt") }
let installAt = arg("--install-at") ?? UserDefaults.standard.string(forKey: "ntkNextInstallAt") ?? "willFinish"
var becameActive = 0
var installed = false
var installedFinished: Bool? = nil

final class Delegate: NSObject, UNUserNotificationCenterDelegate {
    func userNotificationCenter(_ c: UNUserNotificationCenter, willPresent n: UNNotification,
                                withCompletionHandler h: @escaping (UNNotificationPresentationOptions) -> Void) {
        log("willPresent id=\(n.request.identifier)"); h([.banner, .list])
    }
    func userNotificationCenter(_ c: UNUserNotificationCenter, didReceive r: UNNotificationResponse,
                                withCompletionHandler h: @escaping () -> Void) {
        // SW-18: launch response iff installed before launch finished and no didBecomeActive yet.
        let byRule = installedFinished == false && becameActive == 0
        log("didReceive id=\(r.notification.request.identifier) action=\(r.actionIdentifier) becameActive=\(becameActive) installedFinished=\(String(describing: installedFinished)) sw18Launch=\(byRule)")
        state("didReceive")
        h()
    }
}
let delegate = Delegate()
func install(_ where_: String) {
    guard !installed else { return }
    installed = true
    installedFinished = NSRunningApplication.current.isFinishedLaunching
    UNUserNotificationCenter.current().delegate = delegate
    NotificationCenter.default.addObserver(forName: NSApplication.didBecomeActiveNotification, object: nil, queue: nil) { _ in
        becameActive += 1; log("didBecomeActive #\(becameActive)"); if becameActive == 1 { state("firstDidBecomeActive") }
    }
    log("install at=\(where_) isFinishedLaunching=\(installedFinished!)")
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    func applicationWillFinishLaunching(_ n: Notification) {
        state("willFinishLaunching"); if installAt == "willFinish" { install("willFinish") }
    }
    func applicationDidFinishLaunching(_ n: Notification) {
        let key = (n.userInfo?[NSApplication.launchUserNotificationUserInfoKey] != nil)
        state("didFinishLaunching(launchKey=\(key))")
        if installAt == "didFinish" { install("didFinish") }
        if installAt == "late", let s = Double(arg("--install-after") ?? "3") {
            DispatchQueue.main.asyncAfter(deadline: .now() + s) { state("late"); install("late") }
        }
        if let s = Double(arg("--post") ?? "") { post(after: s) }
        DispatchQueue.main.async { state("didFinishLaunching+1turn") }
        if let q = Double(arg("--quit-after") ?? "") { DispatchQueue.main.asyncAfter(deadline: .now() + q) { log("quit"); exit(0) } }
    }
}
func post(after seconds: Double) {
    let c = UNUserNotificationCenter.current()
    c.requestAuthorization(options: [.alert, .sound]) { ok, err in
        log("auth granted=\(ok) err=\(String(describing: err))")
        let content = UNMutableNotificationContent(); content.title = "ntk mm12"; content.body = "click me"
        let req = UNNotificationRequest(identifier: "ntk-mm12", content: content,
                                        trigger: UNTimeIntervalNotificationTrigger(timeInterval: seconds, repeats: false))
        c.add(req) { e in
            log("posted err=\(String(describing: e))")
            // Quit 2 s after posting (the banner comes 3 s after it): when the permission was already given, an
            // immediate quit came before XCTest saw the app load (2026-11-29, "has not loaded accessibility").
            if CommandLine.arguments.contains("--quit-after-post") {
                DispatchQueue.main.asyncAfter(deadline: .now() + 2) { log("quit for cold start"); exit(0) }
            }
        }
    }
}

state("main")
if installAt == "main" { install("main") }
let app = NSApplication.shared
state("afterSharedApplication")
let appDelegate = AppDelegate()
app.delegate = appDelegate
app.setActivationPolicy(.regular)
app.run()
