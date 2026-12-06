// MM-12 cold start (VM only): the probe posts a notification and quits; clicking the banner relaunches
// it, and the probe's log shows didReceive against the first didBecomeActive for each install time.
// Place in the VM's copy of MacLibraryExampleUITests and run with scripts/vmrun.sh of the 0a spike.
// Needs nc-allow-when-shared.sh and ncreset.sh of the 0a spike before the first run.
import XCTest

final class Mm12ColdStartTests: XCTestCase {
    let nc = XCUIApplication(bundleIdentifier: "com.apple.notificationcenterui")

    private func coldStart(installAt: String, log: String) {
        let probe = XCUIApplication(bundleIdentifier: "dev.ntkprobe.mm12")
        probe.launchArguments = [log, "--install-at", installAt, "--post", "3", "--quit-after-post"]
        probe.launch()
        // Answer the first authorization prompt if it is there (fresh state after ncreset.sh).
        let ask = nc.groups.matching(NSPredicate(format: "label CONTAINS %@", "Notifications")).firstMatch
        if ask.waitForExistence(timeout: 5) {
            ask.hover(); nc.menuButtons["Options"].firstMatch.click(); nc.menuItems["Allow"].firstMatch.click()
        }
        XCTAssertTrue(probe.wait(for: .notRunning, timeout: 15), "probe did not quit after posting")
        let banner = nc.groups.matching(NSPredicate(format: "label CONTAINS %@", "ntk mm12")).firstMatch
        XCTAssertTrue(banner.waitForExistence(timeout: 15), "banner did not appear")
        banner.click()
        XCTAssertTrue(probe.wait(for: .runningForeground, timeout: 15), "click did not launch the probe")
        sleep(3)
        probe.terminate()
    }
    func testColdStartInstallAtWillFinish() { coldStart(installAt: "willFinish", log: "/tmp/ntk-mm12-cold-willFinish.log") }
    func testColdStartInstallAtDidFinish() { coldStart(installAt: "didFinish", log: "/tmp/ntk-mm12-cold-didFinish.log") }
    func testColdStartInstallAtMain() { coldStart(installAt: "main", log: "/tmp/ntk-mm12-cold-main.log") }

    /// SW-18 (2): installed after launch, the first ordinary click must not be the launch response
    /// (the log's sw18Launch=false), and the event is still delivered (didReceive is logged).
    func testLateInstallFirstClickIsNotLaunch() {
        let probe = XCUIApplication(bundleIdentifier: "dev.ntkprobe.mm12")
        probe.launchArguments = ["/tmp/ntk-mm12-late-click.log", "--install-at", "late", "--install-after", "1", "--post", "4"]
        probe.launch()
        XCUIApplication(bundleIdentifier: "com.apple.finder").activate()   // the probe goes to the back
        let banner = nc.groups.matching(NSPredicate(format: "label CONTAINS %@", "ntk mm12")).firstMatch
        XCTAssertTrue(banner.waitForExistence(timeout: 15), "banner did not appear")
        banner.click()
        sleep(3)
        probe.terminate()
    }
}
