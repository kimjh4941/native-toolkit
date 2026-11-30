//
//  DialogCApiUITests.swift
//  MacLibraryCApiUITests
//
//  The Dialog rows of the C ABI's UI tests (C ABI design part 2, 12.2 "Dialog"): alerts and panels
//  requested through Dialog.h only, pressed here, and the values their completion reported; the help
//  event; the icon's colour and size; the cancel while shown, in the queue and under the host's own
//  modal (the C form of D21). VM only (12.5).
//

import XCTest
import Foundation

final class DialogCApiUITests: CApiUITestCase {

    private var app: CApiApp!

    override func setUpAfterGate() throws {
        app = try launchApp()
    }

    /// The line a row's completion reports for a result of a button.
    private func buttonLine(_ row: String, button: Int, title: String, suppression: Int) -> String {
        "\(row) error=0 kind=0 button=\(button) title=\(title) suppression=\(suppression) paths= directory=nil save=nil"
    }

    /// CD1: the button pressed (the second, the default) and the suppression checkbox come back as the result.
    func testCD1_alertButtonAndSuppression() throws {
        let before = try app.currentResult().number
        try app.press(.alertButtons)
        let alert = app.alert(titled: "Three buttons")
        try alert.waitShown()
        try alert.checkSuppression()
        try alert.press(button: 2)
        try alert.waitGone()
        XCTAssertEqual(try app.nextResult(after: before), buttonLine("alertButtons", button: 1, title: "Second", suppression: 1))
        try app.assertQuiet(after: before + 1)
    }

    /// CD2: the help button is an event while the alert stays open; the completion comes after the answer.
    func testCD2_helpIsAnEventBeforeTheCompletion() throws {
        let before = try app.currentResult().number
        try app.press(.alertHelp)
        let alert = app.alert(titled: "With help")
        try alert.waitShown()
        try alert.pressHelp()
        XCTAssertEqual(try app.nextResult(after: before), "alertHelp help")
        XCTAssertTrue(alert.isShown, "the alert stays open")
        try alert.press(button: 1)
        try alert.waitGone()
        XCTAssertEqual(try app.nextResult(after: before + 1), buttonLine("alertHelp", button: 0, title: "OK", suppression: 0))
        try app.assertQuiet(after: before + 2)
    }

    /// CD3: the icon's palette colour reaches the screen (red, then blue), and its point size changes what is drawn.
    func testCD3_iconColourAndSize() throws {
        var shares: [String: (red: Double, blue: Double, opaque: Int)] = [:]
        for (row, name) in [(CApiRow.alertIconRed, "alertIconRed"), (.alertIconBlue, "alertIconBlue"), (.alertIconSmall, "alertIconSmall")] {
            let before = try app.currentResult().number
            try app.press(row)
            let alert = app.alert(titled: "Icon")
            try alert.waitShown()
            shares[name] = try alert.iconColorShares()
            try alert.press(button: 1)
            try alert.waitGone()
            XCTAssertEqual(try app.nextResult(after: before), buttonLine(name, button: 0, title: "OK", suppression: 0))
        }
        let red = try XCTUnwrap(shares["alertIconRed"])
        let blue = try XCTUnwrap(shares["alertIconBlue"])
        let small = try XCTUnwrap(shares["alertIconSmall"])
        XCTAssertGreaterThan(red.red, 0.5, "the red symbol is mostly red")
        XCTAssertLessThan(red.blue, 0.1)
        XCTAssertGreaterThan(blue.blue, 0.5, "the blue symbol is mostly blue")
        XCTAssertLessThan(blue.red, 0.1)
        XCTAssertGreaterThan(small.red, 0.5)
        XCTAssertGreaterThan(red.opaque, small.opaque, "60 pt draws more of the symbol than 12 pt")
    }

    /// CD4: 表示中の取り消し. The alert shows, the cancel 1.5 s later completes it with CANCELED (6) once, and the
    /// library closes it.
    func testCD4_cancelWhileShown() throws {
        let before = try app.currentResult().number
        try app.press(.cancelShown)
        let alert = app.alert(titled: "Cancelled while shown")
        try alert.waitShown()
        XCTAssertEqual(try app.nextResult(after: before, timeout: CApiApp.cancelTimeout), "cancelShown error=6 result=nil")
        try alert.waitGone()
        try app.assertQuiet(after: before + 1)
    }

    /// CD5: 列の中の取り消し. The second alert, cancelled while it waits behind the first, completes with CANCELED and
    /// never shows; the first is answered as usual.
    func testCD5_cancelInTheQueue() throws {
        let before = try app.currentResult().number
        try app.press(.cancelQueued)
        XCTAssertEqual(try app.nextResult(after: before), "cancelQueued.second error=6 result=nil")
        let first = app.alert(titled: "First of two")
        try first.waitShown()
        try first.press(button: 1)
        try first.waitGone()
        XCTAssertEqual(try app.nextResult(after: before + 1), buttonLine("cancelQueued.first", button: 0, title: "OK", suppression: 0))
        try app.assertQuiet(after: before + 2)
        XCTAssertFalse(app.alert(titled: "Second of two").isShown, "the cancelled alert never shows")
    }

    /// CD6: D21 の C 版. A block of the main queue requests an alert, sets a cancel for 1.5 s later and opens the
    /// host's own modal alert: the CANCELED completion comes while the host's modal is open, and after the host
    /// closes it, the library's alert does not show.
    func testCD6_cancelUnderTheHostsModal() throws {
        let before = try app.currentResult().number
        try app.press(.cancelUnderHost)
        let host = app.alert(titled: "Host modal")
        try host.waitShown()
        XCTAssertEqual(try app.nextResult(after: before, timeout: CApiApp.cancelTimeout), "cancelUnderHost error=6 result=nil")
        XCTAssertTrue(host.isShown, "the completion came while the host's modal was open")
        try host.press(titled: "Close host")
        try host.waitGone()
        XCTAssertEqual(try app.nextResult(after: before + 1), "cancelUnderHost.host closed")
        try app.assertQuiet(after: before + 2)
        XCTAssertFalse(app.alert(titled: "Library alert").isShown, "the cancelled request never shows")
    }

    /// CD7: the open panel. Closed without choosing is NONE with no path; the file chosen comes back with its
    /// folder.
    func testCD7_openPanel() throws {
        let token = try panelsToken()
        var before = try app.currentResult().number
        try app.press(.openPanel, token)
        let panel = app.panel(.open, token)
        try panel.waitShown()
        try panel.cancel()
        try panel.waitGone()
        let closed = try app.nextResult(after: before)
        XCTAssertTrue(closed.hasPrefix("openPanel error=0 kind=1 button=-1 title=nil suppression=0 paths= directory="), closed)
        XCTAssertTrue(closed.hasSuffix(" save=nil"), closed)

        before += 1
        try app.press(.openPanel, token)
        try panel.waitShown()
        try panel.choose("ntk-capi-choose.txt")
        try panel.confirm()
        try panel.waitGone()
        let chosen = try app.nextResult(after: before)
        XCTAssertTrue(chosen.hasPrefix("openPanel error=0 kind=1 button=-1 title=nil suppression=0 paths="), chosen)
        XCTAssertTrue(chosen.contains("/ntk-capi-ui/ntk-capi-choose.txt directory="), chosen)
        XCTAssertTrue(chosen.hasSuffix("/ntk-capi-ui save=nil"), chosen)
        try app.assertQuiet(after: before + 1)
    }

    /// CD8: the save panel. Saved with the proposed name gives the path and its folder; closed without saving is
    /// NONE with no path.
    func testCD8_savePanel() throws {
        let token = try panelsToken()
        var before = try app.currentResult().number
        try app.press(.savePanel, token)
        let panel = app.panel(.save, token)
        try panel.waitShown()
        try panel.confirm()
        try panel.waitGone()
        let saved = try app.nextResult(after: before)
        XCTAssertTrue(saved.hasPrefix("savePanel error=0 kind=2 button=-1 title=nil suppression=0 paths= directory="), saved)
        XCTAssertTrue(saved.contains("/ntk-capi-ui save="), saved)
        XCTAssertTrue(saved.hasSuffix("/ntk-capi-ui/ntk-capi-saved.txt"), saved)

        before += 1
        try app.press(.savePanel, token)
        try panel.waitShown()
        try panel.cancel()
        try panel.waitGone()
        XCTAssertEqual(try app.nextResult(after: before), "savePanel error=0 kind=2 button=-1 title=nil suppression=0 paths= directory= save=nil")
        try app.assertQuiet(after: before + 1)
    }
}
