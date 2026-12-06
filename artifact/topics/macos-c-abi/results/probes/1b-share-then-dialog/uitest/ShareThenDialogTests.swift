// 1b B-1 (VM only): the probe dev.ntkprobe.sharedlg shares a text and asks for an alert that waits. This
// test chooses <service> in the picker, types into its compose UI, answers the alert once it shows, and
// reads the compose UI again. Nothing is sent: the compose UI is cancelled at the end. Place in the VM's
// copy of MacLibraryExampleUITests and run with the 0a spike's vmrun.sh.
import XCTest

final class ShareThenDialogTests: XCTestCase {
    private func run(service: String, log: String) {
        let probe = XCUIApplication(bundleIdentifier: "dev.ntkprobe.sharedlg")
        probe.launchArguments = [log]
        probe.launch()
        let item = probe.descendants(matching: .any).matching(NSPredicate(format: "label == %@ OR title == %@", service, service)).firstMatch
        guard item.waitForExistence(timeout: 10) else {
            print("STEP picker item \(service) not found"); print(probe.debugDescription.prefix(3000)); return
        }
        item.click()
        print("STEP chose \(service)")
        sleep(2)
        // The compose UI: a text view in any process that is frontmost now.
        let front = XCUIApplication(bundleIdentifier: service == "Notes" ? "com.apple.Notes" : "com.apple.MobileSMS")
        let typed = "ntk typed 1b"
        let textInProbe = probe.textViews.firstMatch
        if textInProbe.waitForExistence(timeout: 3) {
            textInProbe.click(); textInProbe.typeText(typed); print("STEP typed into the probe's compose view")
        } else if front.textViews.firstMatch.waitForExistence(timeout: 3) {
            front.textViews.firstMatch.click(); front.textViews.firstMatch.typeText(typed); print("STEP typed into \(service)'s compose view")
        } else {
            print("STEP no compose text view found"); print(probe.debugDescription.prefix(3000))
        }
        let alert = probe.dialogs.matching(NSPredicate(format: "label CONTAINS %@ OR title CONTAINS %@", "ntk 1b", "ntk 1b")).firstMatch
        let anyAlert = probe.sheets.firstMatch
        let shown = alert.waitForExistence(timeout: 10) || anyAlert.exists
        print("STEP alert shown=\(shown)")
        print(probe.debugDescription.prefix(4000))
        if shown { probe.buttons["OK"].firstMatch.click(); print("STEP pressed OK") }
        sleep(2)
        let stillText = probe.textViews.firstMatch.exists ? (probe.textViews.firstMatch.value as? String ?? "?") :
            (front.textViews.firstMatch.exists ? (front.textViews.firstMatch.value as? String ?? "?") : "no compose view")
        print("STEP after the alert compose=\(stillText.prefix(80))")
        probe.typeKey(.escape, modifierFlags: [])
        sleep(1)
        print(probe.debugDescription.prefix(3000))
        probe.terminate()
    }
    func testNotes() { run(service: "Notes", log: "/tmp/ntk-sharedlg-notes.log") }
    func testMessages() { run(service: "Messages", log: "/tmp/ntk-sharedlg-messages.log") }
}
