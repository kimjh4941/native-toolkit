//
//  CApiApp.swift
//  MacLibraryCApiUITests
//
//  The UI test app of the C ABI (`MacLibraryCApiUITestApp`) as the tests drive it (C ABI design part
//  2, 12.2): its rows, its result line, and the alerts and panels the library shows for them. Trusted
//  Support file: it holds the `XCUIApplication` and every press, after the checks the sample's
//  `SampleApp` makes (the app in front, the element there exactly once and hittable). Test classes use
//  only what is here (closed source rule, UI test design 6.1).
//

import AppKit
import XCTest
import Foundation

/// The rows of the app, by the identifier of their button (`<feature>.<row>`, `DialogRows.swift`).
enum CApiRow: String, CaseIterable {
    case alertButtons = "dialog.alertButtons"
    case alertHelp = "dialog.alertHelp"
    case alertIconRed = "dialog.alertIconRed"
    case alertIconBlue = "dialog.alertIconBlue"
    case alertIconSmall = "dialog.alertIconSmall"
    case cancelShown = "dialog.cancelShown"
    case cancelQueued = "dialog.cancelQueued"
    case cancelUnderHost = "dialog.cancelUnderHost"
    case openPanel = "dialog.openPanel"
    case savePanel = "dialog.savePanel"

    /// The panels need `panels` (UI test design 3.3); the alerts need nothing.
    var requiredCategory: DeviceCategory? {
        switch self {
        case .openPanel, .savePanel: return .panels
        default: return nil
        }
    }
}

/// The result line `capi.result`: `#<n> <text>` (`ResultLine.swift` of the app).
struct CApiResult: Equatable {
    let number: Int
    let text: String

    /// `#<n> <text>` -> (n, text). Anything else is nil.
    static func parse(_ value: String) -> CApiResult? {
        guard value.hasPrefix("#"), let space = value.firstIndex(of: " ") else { return nil }
        let digits = value[value.index(after: value.startIndex)..<space]
        guard !digits.isEmpty, digits.allSatisfy({ $0.isASCII && $0.isNumber }), let number = Int(digits) else { return nil }
        return CApiResult(number: number, text: String(value[value.index(after: space)...]))
    }
}

final class CApiApp {

    private let app = XCUIApplication()
    let session: UITestSession

    static let launchTimeout: TimeInterval = 10
    static let elementTimeout: TimeInterval = 10
    /// Alerts and panels (UI test design 6.2).
    static let systemUITimeout: TimeInterval = 5
    /// "No extra completion" (U-3, U-14 (a)).
    static let quietPeriod: TimeInterval = 2
    /// The rows that cancel later do it 1.5 s after the press.
    static let cancelTimeout: TimeInterval = 10

    static let resultIdentifier = "capi.result"

    init(session: UITestSession) {
        self.session = session
    }

    // MARK: Lifecycle

    /// Launches the app (a new process for every test. U-15) and checks its one window lies on a display.
    func launch() throws {
        app.launchArguments = ["-ApplePersistenceIgnoreState", "YES"]
        app.launch()
        guard app.wait(for: .runningForeground, timeout: Self.launchTimeout) else {
            throw CApiUITestError(.launch, "the app did not come to the foreground")
        }
        try session.checkInterruption()
        let window = try exactlyOne(app.windows, "window of the app", step: .launch)
        let frame = window.frame
        guard NSScreen.screens.contains(where: { $0.frame.contains(frame) }) else {
            throw CApiUITestError(.launch, "the app's window is not inside a display: \(frame)")
        }
    }

    /// Terminates the app at the end of a test; never throws.
    func terminateQuietly() {
        if app.state != .notRunning {
            app.terminate()
        }
    }

    // MARK: Rows

    /// Presses a row that needs no token.
    func press(_ row: CApiRow) throws {
        guard row.requiredCategory == nil else {
            throw CApiUITestError(.gate, "\(row.rawValue) needs a token")
        }
        try pressRow(row)
    }

    /// Presses a panel row (`panels`).
    func press(_ row: CApiRow, _ token: PanelsToken) throws {
        guard row.requiredCategory == .panels else {
            throw CApiUITestError(.gate, "\(row.rawValue) is not a panel row")
        }
        try pressRow(row)
    }

    private func pressRow(_ row: CApiRow) throws {
        let button = try exactlyOne(app.buttons.matching(identifier: row.rawValue), row.rawValue, step: .elementNotUnique)
        try guardedClick(button, name: row.rawValue)
        session.recordPressed(row.rawValue)
    }

    // MARK: Result line (U-3)

    /// The line as it is now.
    func currentResult() throws -> CApiResult {
        let line = try exactlyOne(app.staticTexts.matching(identifier: Self.resultIdentifier), Self.resultIdentifier, step: .resultShape)
        let value = (line.value as? String) ?? ""
        guard let result = CApiResult.parse(value) else {
            throw CApiUITestError(.resultShape, "the result line is not #<n> <text>")
        }
        return result
    }

    /// Waits for result `before + 1` and returns its text; a line past it is an extra completion.
    func nextResult(after before: Int, timeout: TimeInterval = CApiApp.elementTimeout) throws -> String {
        var shown: CApiResult?
        try waitUntil("result #\(before + 1)", timeout: timeout, step: .resultTimeout) {
            shown = try self.currentResult()
            return (shown?.number ?? 0) > before
        }
        guard let shown, shown.number == before + 1 else {
            throw CApiUITestError(.extraResult, "the result line moved past #\(before + 1)")
        }
        return shown.text
    }

    /// No result after `number` for the quiet period (U-3: no extra completion).
    func assertQuiet(after number: Int) throws {
        Thread.sleep(forTimeInterval: Self.quietPeriod)
        guard try currentResult().number == number else {
            throw CApiUITestError(.extraResult, "a result came after #\(number)")
        }
    }

    // MARK: Alerts

    /// The alert whose title is `title` (an alert of the library or of the app itself).
    func alert(titled title: String) -> CApiAlert {
        CApiAlert(app: self, title: title)
    }

    /// The number of alerts and panels the app shows now.
    var dialogCount: Int { app.dialogs.count }

    // MARK: Panels

    func panel(_ kind: CApiPanel.Kind, _ token: PanelsToken) -> CApiPanel {
        CApiPanel(app: self, kind: kind)
    }

    // MARK: Shared helpers (for this file's types)

    fileprivate var root: XCUIApplication { app }

    func exactlyOne(_ query: XCUIElementQuery, _ name: String, step: StepCode) throws -> XCUIElement {
        let count = query.count
        guard count == 1 else {
            throw CApiUITestError(step, "expected exactly one \(name), found \(count)")
        }
        try session.checkInterruption()
        return query.element(boundBy: 0)
    }

    func waitForExactlyOne(_ query: XCUIElementQuery, _ name: String, timeout: TimeInterval, step: StepCode) throws -> XCUIElement {
        try waitUntil(name, timeout: timeout, step: step) { query.count == 1 }
        return try exactlyOne(query, name, step: step)
    }

    func waitUntil(_ what: String, timeout: TimeInterval, step: StepCode, _ condition: () throws -> Bool) throws {
        let deadline = Date(timeIntervalSinceNow: timeout)
        while true {
            if try condition() {
                try session.checkInterruption()
                return
            }
            guard Date() < deadline else {
                throw CApiUITestError(step, "\(what) did not happen in \(timeout)s")
            }
            Thread.sleep(forTimeInterval: 0.1)
            try session.checkInterruption()
        }
    }

    /// The check before every press (UI test design 5.0, as `SampleApp.guardedClick` makes it for the
    /// sample): the app is in front and the element is there and hittable; then one click.
    func guardedClick(_ element: XCUIElement, name: String) throws {
        guard app.state == .runningForeground else {
            throw CApiUITestError(.notForeground, "the app is not in front before pressing \(name)")
        }
        guard element.exists, element.isHittable else {
            throw CApiUITestError(.overlay, "\(name) is not hittable")
        }
        element.click()
        try session.checkInterruption()
    }
}

/// An alert of the app, found as the one dialog with a static text whose value is its title.
struct CApiAlert {
    fileprivate let app: CApiApp
    let title: String

    private var query: XCUIElementQuery {
        app.root.dialogs.containing(NSPredicate(format: "elementType == %d AND value == %@",
                                                XCUIElement.ElementType.staticText.rawValue, title))
    }

    @discardableResult
    func waitShown() throws -> XCUIElement {
        try app.waitForExactlyOne(query, "alert \(title)", timeout: CApiApp.systemUITimeout, step: .alert)
    }

    func waitGone(timeout: TimeInterval = CApiApp.systemUITimeout) throws {
        guard query.firstMatch.waitForNonExistence(timeout: timeout) else {
            throw CApiUITestError(.alert, "the alert \(title) did not close")
        }
        try app.session.checkInterruption()
    }

    var isShown: Bool { query.count > 0 }

    /// The n-th button added to the alert (1-based; `action-button-<n>`).
    func press(button number: Int) throws {
        let alert = try app.exactlyOne(query, "alert \(title)", step: .alert)
        let button = try app.exactlyOne(alert.buttons.matching(identifier: "action-button-\(number)"), "action-button-\(number)", step: .alert)
        try app.guardedClick(button, name: "action-button-\(number)")
    }

    /// A button of the alert by its title (the host's own alert has no numbered identifiers to rely on).
    func press(titled buttonTitle: String) throws {
        let alert = try app.exactlyOne(query, "alert \(title)", step: .alert)
        let button = try app.exactlyOne(alert.buttons.matching(NSPredicate(format: "title == %@ OR label == %@", buttonTitle, buttonTitle)),
                                        buttonTitle, step: .alert)
        try app.guardedClick(button, name: buttonTitle)
    }

    /// The suppression checkbox (Apple's spelling `supression-checkbox`).
    func checkSuppression() throws {
        let alert = try app.exactlyOne(query, "alert \(title)", step: .alert)
        let box = try app.exactlyOne(alert.checkBoxes.matching(identifier: "supression-checkbox"), "suppression checkbox", step: .alert)
        try app.guardedClick(box, name: "suppression checkbox")
    }

    func pressHelp() throws {
        let alert = try app.exactlyOne(query, "alert \(title)", step: .alert)
        let help = try app.exactlyOne(alert.buttons.matching(NSPredicate(format: "label IN %@", ["Help", "ヘルプ"])), "help button", step: .alert)
        try app.guardedClick(help, name: "help button")
    }

    /// The share of red and of blue among the opaque pixels of the alert's icon (its one image), from a
    /// screenshot of that element: 0...1 each.
    func iconColorShares() throws -> (red: Double, blue: Double, opaque: Int) {
        let alert = try app.exactlyOne(query, "alert \(title)", step: .alert)
        let image = try app.exactlyOne(alert.images, "icon", step: .alert)
        guard let cgImage = image.screenshot().image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
            throw CApiUITestError(.alert, "the icon's screenshot has no bitmap")
        }
        let bitmap = NSBitmapImageRep(cgImage: cgImage)
        var red = 0
        var blue = 0
        var opaque = 0
        for y in 0..<bitmap.pixelsHigh {
            for x in 0..<bitmap.pixelsWide {
                guard let color = bitmap.colorAt(x: x, y: y)?.usingColorSpace(.sRGB) else { continue }
                // Coloured, not the alert's grey background.
                let isColoured = max(color.redComponent, color.greenComponent, color.blueComponent)
                    - min(color.redComponent, color.greenComponent, color.blueComponent) > 0.4
                guard isColoured else { continue }
                opaque += 1
                if color.redComponent > 0.7, color.greenComponent < 0.35, color.blueComponent < 0.35 { red += 1 }
                if color.blueComponent > 0.7, color.redComponent < 0.35, color.greenComponent < 0.5 { blue += 1 }
            }
        }
        guard opaque > 0 else { return (0, 0, 0) }
        return (Double(red) / Double(opaque), Double(blue) / Double(opaque), opaque)
    }
}

/// An open or save panel of the library, shown by the app.
struct CApiPanel {
    enum Kind {
        case open
        case save

        var identifier: String { self == .open ? "open-panel" : "save-panel" }
    }

    fileprivate let app: CApiApp
    let kind: Kind

    private var query: XCUIElementQuery { app.root.dialogs.matching(identifier: kind.identifier) }

    @discardableResult
    func waitShown() throws -> XCUIElement {
        try app.waitForExactlyOne(query, kind.identifier, timeout: CApiApp.systemUITimeout, step: .panel)
    }

    func waitGone() throws {
        guard query.firstMatch.waitForNonExistence(timeout: CApiApp.systemUITimeout) else {
            throw CApiUITestError(.panel, "\(kind.identifier) did not close")
        }
        try app.session.checkInterruption()
    }

    /// Clicks the item named `name` in the folder the app gave the panel (it holds that one file).
    func choose(_ name: String) throws {
        let panel = try app.exactlyOne(query, kind.identifier, step: .panel)
        let item = try app.waitForExactlyOne(panel.textFields.matching(NSPredicate(format: "value == %@", name)), name,
                                             timeout: CApiApp.systemUITimeout, step: .panelLocation)
        try app.guardedClick(item, name: name)
    }

    /// The default button (`OKButton`: Open, Choose or Save), once enabled.
    func confirm() throws {
        let panel = try app.exactlyOne(query, kind.identifier, step: .panel)
        let ok = try app.exactlyOne(panel.buttons.matching(identifier: "OKButton"), "OKButton", step: .panel)
        try app.waitUntil("OKButton being enabled", timeout: CApiApp.systemUITimeout, step: .panel) { ok.isEnabled }
        try app.guardedClick(ok, name: "OKButton")
    }

    func cancel() throws {
        let panel = try app.exactlyOne(query, kind.identifier, step: .panel)
        let cancel = try app.exactlyOne(panel.buttons.matching(identifier: "CancelButton"), "CancelButton", step: .panel)
        try app.guardedClick(cancel, name: "CancelButton")
    }
}
