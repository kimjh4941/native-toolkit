// MM-13 (VM only): the probe asks for notification authorization while Finder is in front. This test
// records whether the authorization prompt appears in Notification Center while the probe is in the
// back, answers it, and leaves the decision to the probe's log. Run ncreset.sh before each test.
import XCTest

final class Mm13PermissionTests: XCTestCase {
    let nc = XCUIApplication(bundleIdentifier: "com.apple.notificationcenterui")
    let probe = XCUIApplication(bundleIdentifier: "dev.ntkprobe.mm13")

    private func run(answer: String, again: Bool, log: String) {
        probe.launchArguments = [log, "--request-after", "4"] + (again ? ["--request-again"] : [])
        probe.launch()
        XCUIApplication(bundleIdentifier: "com.apple.finder").activate()
        let ask = nc.groups.matching(NSPredicate(format: "label CONTAINS %@", "Notifications")).firstMatch
        let shown = ask.waitForExistence(timeout: 12)
        print("PROMPT shownWhileBackground=\(shown) probeState=\(probe.state.rawValue)")
        if shown {
            ask.hover(); nc.menuButtons["Options"].firstMatch.click()
            nc.menuItems[answer == "deny" ? "Don’t Allow" : "Allow"].firstMatch.click()
        }
        _ = probe.wait(for: .notRunning, timeout: 20)
    }
    func testBackgroundRequestAllow() { run(answer: "allow", again: false, log: "/tmp/ntk-mm13-allow.log") }
    func testBackgroundRequestDeny() { run(answer: "deny", again: false, log: "/tmp/ntk-mm13-deny.log") }
    func testBackgroundRequestAllowThenAgain() { run(answer: "allow", again: true, log: "/tmp/ntk-mm13-again.log") }
}
