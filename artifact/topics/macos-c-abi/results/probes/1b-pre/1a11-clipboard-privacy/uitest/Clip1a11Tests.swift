// 1a-11 (VM only): for each read kind, the reader starts the writer (another process) and reads its value; this
// test records whether the paste prompt appeared and answers it (allow / deny / leave it 5 s, then allow).
// The prompt's owner and labels are found by the first run (dump the tree when not found) and fixed here.
// Place in the VM's copy of MacLibraryExampleUITests; run with the 0a spike's scripts/vmrun.sh.
import XCTest

final class Clip1a11Tests: XCTestCase {
    let reader = XCUIApplication(bundleIdentifier: "dev.ntkprobe.1a11")

    /// The prompt is searched for in the reader's own tree and in the user notification UI's tree.
    private func prompt() -> XCUIElement? {
        for app in [reader, XCUIApplication(bundleIdentifier: "com.apple.UserNotificationCenter")] {
            // 15.8.3 (2026-11-29): the prompt is a dialog in the reader's own tree and its buttons carry the
            // text as the title, not the label.
            let names = ["Allow Paste", "Allow", "Don’t Allow Paste", "Don't Allow Paste"]
            let b = app.buttons.matching(NSPredicate(format: "label IN %@ OR title IN %@", names, names)).firstMatch
            if b.waitForExistence(timeout: 3) { return app }
        }
        return nil
    }
    private func run(_ kind: String, answer: String) {
        reader.launchArguments = ["/tmp/ntk-1a11-\(kind)-\(answer).log", "--read", kind]
        reader.launch()
        if let owner = prompt() {
            print("PROMPT kind=\(kind) shown=true owner=\(owner.identifier)")
            if answer == "wait" { sleep(5) }
            let label = answer == "deny" ? ["Don’t Allow Paste", "Don't Allow Paste"] : ["Allow Paste", "Allow"]
            owner.buttons.matching(NSPredicate(format: "label IN %@ OR title IN %@", label, label)).firstMatch.click()
        } else {
            print("PROMPT kind=\(kind) shown=false")
            print(XCUIApplication(bundleIdentifier: "dev.ntkprobe.1a11").debugDescription.prefix(4000))
        }
        _ = reader.wait(for: .notRunning, timeout: 15)
    }
    func testAccessBehavior() { run("accessBehavior", answer: "allow") }
    func testDetectPatterns() { run("detectPatterns", answer: "allow") }
    func testDetectMetadata() { run("detectMetadata", answer: "allow") }
    func testDetectValuesAllow() { run("detectValues", answer: "allow") }
    func testDetectValuesDeny() { run("detectValues", answer: "deny") }
    func testDetectValuesWait() { run("detectValues", answer: "wait") }
    func testStringAllow() { run("string", answer: "allow") }
    func testStringDeny() { run("string", answer: "deny") }
}
