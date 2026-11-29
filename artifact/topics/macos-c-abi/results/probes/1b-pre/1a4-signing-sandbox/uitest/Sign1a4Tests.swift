// 1a-4 panel part (VM only): the sandboxed probe shows NSOpenPanel at ~/ntk/1a4; this test selects
// fixture.txt and presses Open. The probe's log (in its container) records the reads.
import XCTest

final class Sign1a4Tests: XCTestCase {
    func testPanelChoiceStaysReadable() {
        let probe = XCUIApplication(bundleIdentifier: "dev.ntkprobe.sbx")
        probe.launchArguments = ["ntk-1a4-panel.log", "--mode", "panel"]   // relative: the container's tmp
        probe.launch()
        let panel = probe.sheets.firstMatch.exists ? probe.sheets.firstMatch : probe.dialogs.firstMatch
        XCTAssertTrue(panel.waitForExistence(timeout: 10), "panel did not appear")
        let file = probe.outlines.cells.containing(.staticText, identifier: "fixture.txt").firstMatch
        if file.waitForExistence(timeout: 5) { file.click() } else { probe.typeKey("g", modifierFlags: [.command, .shift]); probe.typeText("fixture.txt\n") }
        probe.buttons["Open"].firstMatch.click()
        _ = probe.wait(for: .notRunning, timeout: 15)
    }
}
