//
//  CApiApp.swift
//  MacLibraryCApiUITests
//
//  The UI test app of the C ABI (`MacLibraryCApiUITestApp`) as the tests drive it (C ABI design part
//  2, 12.2): its rows, its result line, and the alerts and panels the library shows for them. Trusted
//  Support file: it holds the `XCUIApplication` and every press. Each press first passes the check of
//  the sample's `SampleApp.guardedClick` (UI test design 5.0; `CApiOverlay.swift`): the app in front,
//  the element there exactly once, and the frontmost window at the point owned by the app (or, for a
//  panel, by its view service) with no Notification Center window over it, waited for up to the
//  sample's limits. A panel is driven only in the runner's fixture, after its location shows it (the
//  sample's `Panels`). The rows of Notification and the app's state, focus and Notification Center
//  (`CApiNotificationCenter.swift`) came with TB-6, the share rows and the picker (`CApiSharePicker`) with TB-7 (Copy
//  waited for, and the picker's buttons named on a failure, since the 26 VM runs). Every press into an alert, a panel or
//  the picker waits first until the element it presses has settled (`waitSettled`, since the 15 VM's CD1; the element
//  itself and a monotonic limit since that fix's review), and the suppression checkbox is read back on. Test classes
//  use only what is here (closed source rule, UI test design 6.1).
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
    case requestPermission = "notification.requestPermission"
    case notificationStatus = "notification.status"
    case registerCategory = "notification.registerCategory"
    case showImmediate = "notification.showImmediate"
    case showWithActions = "notification.showWithActions"
    case showHost = "notification.showHost"
    case showLater = "notification.showLater"
    case scheduleAfterCancel = "notification.scheduleAfterCancel"
    case notificationLists = "notification.lists"
    case clearNotifications = "notification.clear"
    case launchResponse = "notification.launchResponse"
    case pickerText = "share.pickerText"
    case pickerTwice = "share.pickerTwice"
    case serviceHidden = "share.serviceHidden"

    /// The panels need `panels` (UI test design 3.3); a notification row that asks, shows, schedules, removes or
    /// registers needs `notification` (the sample's `NotificationButton`); the alerts and the reads need nothing.
    var requiredCategory: DeviceCategory? {
        switch self {
        case .openPanel, .savePanel: return .panels
        case .requestPermission, .registerCategory, .showImmediate, .showWithActions, .showHost, .showLater, .scheduleAfterCancel,
             .clearNotifications:
            return .notification
        case .pickerText, .pickerTwice, .serviceHidden: return .sharepicker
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

/// The limit of every wait in this file that reads until something holds (CD1 review v1 B-2 and its review A): on a
/// monotonic clock (`systemUptime`) started before the first read, and checked after each read, before that read is
/// taken as a success, so a read that ends at or after the limit never counts, whatever it saw.
struct ReadLimit {
    private let started = ProcessInfo.processInfo.systemUptime

    /// Seconds since the limit started.
    var elapsed: TimeInterval { ProcessInfo.processInfo.systemUptime - started }

    /// Throws `error` once `seconds` have passed since the start.
    func check(_ seconds: TimeInterval, _ error: @autoclosure () -> CApiUITestError) throws {
        guard elapsed < seconds else { throw error() }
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
    /// How long a window of another owner may cover an element before the press fails (the sample's).
    static let overlayTimeout: TimeInterval = 5
    /// How long a Notification Center window may cover an element before the press fails (the sample's).
    static let notificationOverlayTimeout: TimeInterval = 10

    static let bundleIdentifier = "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp"

    static let resultIdentifier = "capi.result"

    init(session: UITestSession) {
        self.session = session
    }

    // MARK: Lifecycle

    /// Launches the app (a new process for every test. U-15) and checks its one window lies on a display.
    func launch() throws {
        app.launchArguments = ["-ApplePersistenceIgnoreState", "YES"]
        // The app runs only with the VM's marker (its `VMGate`), which the gate of the base checked here; the panels
        // use the runner's fixture, when it is there and of its form (B-1).
        var environment = ["NTK_HOST": "vm"]
        if let fixture = try? PanelFixture.fromEnvironment() {
            environment["NTK_PANEL_FOLDER"] = fixture.path
        }
        app.launchEnvironment = environment
        app.launch()
        guard app.wait(for: .runningForeground, timeout: Self.launchTimeout) else {
            throw CApiUITestError(.launch, "the app did not come to the foreground")
        }
        try session.checkInterruption()
        let window = try exactlyOne(app.windows, "window of the app", step: .launch)
        let frame = window.frame
        guard OverlayCheck.displays().contains(where: { $0.contains(frame) }) else {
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

    /// Presses a notification row that asks, shows, schedules, removes or registers (`notification`).
    func press(_ row: CApiRow, _ token: NotificationToken) throws {
        guard row.requiredCategory == .notification else {
            throw CApiUITestError(.gate, "\(row.rawValue) is not a notification row")
        }
        try pressRow(row)
    }

    /// Presses a share row (`sharepicker`).
    func press(_ row: CApiRow, _ token: SharePickerToken) throws {
        guard row.requiredCategory == .sharepicker else {
            throw CApiUITestError(.gate, "\(row.rawValue) is not a share row")
        }
        try pressRow(row)
    }

    private func pressRow(_ row: CApiRow) throws {
        let button = try exactlyOne(app.buttons.matching(identifier: row.rawValue), row.rawValue, step: .elementNotUnique)
        try guardedClick(button, .appWindow, name: row.rawValue)
        session.recordPressed(row.rawValue)
    }

    // MARK: State and focus (for Notification Center, `CApiNotificationCenter.swift`)

    /// XCUITest's state of the app.
    var state: XCUIApplication.State { app.state }

    /// Whether `element` has the keyboard focus; nil when it cannot be read (the sample's).
    func hasKeyboardFocus(_ element: XCUIElement) -> Bool? {
        element.value(forKey: "hasKeyboardFocus") as? Bool
    }

    /// Brings the running app to the front (after a reply, which leaves it behind) and waits for the foreground.
    func activate() throws {
        guard app.state != .notRunning else {
            throw CApiUITestError(.notificationState, "the app is not running")
        }
        app.activate()
        guard app.wait(for: .runningForeground, timeout: Self.elementTimeout) else {
            throw CApiUITestError(.notForeground, "the app did not come to the foreground")
        }
        try session.checkInterruption()
    }

    /// Waits until XCUITest's state of the app is `state`.
    func waitForState(_ state: XCUIApplication.State, timeout: TimeInterval, step: StepCode) throws {
        guard app.wait(for: state, timeout: timeout) else {
            throw CApiUITestError(step, "the app is \(app.state.rawValue), not \(state.rawValue), after \(timeout)s")
        }
        try session.checkInterruption()
    }

    /// The cold start (`coldstart`; the sample's `terminateForColdStart`): stops the app and returns when it is not
    /// running.
    func terminateForColdStart(_ token: ColdStartToken) throws -> Date {
        app.terminate()
        try waitForState(.notRunning, timeout: Self.launchTimeout, step: .coldStart)
        return Date()
    }

    /// The copy mark the app shows (`capi.launchCopy`).
    func launchCopy() throws -> String {
        let element = try exactlyOne(app.staticTexts.matching(identifier: Self.launchCopyIdentifier), Self.launchCopyIdentifier, step: .launchCopy)
        return (element.value as? String) ?? ""
    }

    static let launchCopyIdentifier = "capi.launchCopy"

    /// The app that runs is the runner's copy (TB-7 review v1 A-1): the mark it shows, and the mark of the real path of
    /// its one process's bundle, are both `expected`.
    func checkLaunchCopy(_ expected: String, at name: String) throws {
        try LaunchCopy.check(try launchCopy(), expected: expected, at: "shown by the app \(name)")
        let pid = try appPID()
        guard let url = NSRunningApplication(processIdentifier: pid)?.bundleURL,
              let real = realpath(url.path, nil) else {
            throw CApiUITestError(.launchCopy, "the bundle path of the app's process cannot be read \(name)")
        }
        defer { free(real) }
        try LaunchCopy.check(LaunchCopy.mark(ofRealPath: String(cString: real)), expected: expected, at: "of the process's bundle \(name)")
    }

    /// After a notification woke the app (the sample's `adoptWokenProcess`): waits for the foreground without
    /// `launch()` (that would replace the woken process), exactly one process, and its window on a display. The woken
    /// process has no environment of the runner: it passed its gate by the run's marker (`VMGate`). It must be the
    /// runner's copy (`expected`): the mark it shows and its bundle's real path.
    func adoptWokenProcess(_ token: ColdStartToken, expected: String, timeout: TimeInterval) throws {
        try waitForState(.runningForeground, timeout: timeout, step: .coldStart)
        let window = try waitForExactlyOne(app.windows, "window of the woken app", timeout: Self.launchTimeout, step: .coldStart)
        let frame = window.frame
        guard OverlayCheck.displays().contains(where: { $0.contains(frame) }) else {
            throw CApiUITestError(.coldStart, "the woken app's window is not inside a display: \(frame)")
        }
        // The window first, then its copy mark once it is there (the 26 VM: at the foreground the window had no element
        // yet, 0.2 s later it had); both marks are still checked, the shown one and the process's bundle path.
        _ = try waitForExactlyOne(app.staticTexts.matching(identifier: Self.launchCopyIdentifier), Self.launchCopyIdentifier,
                                  timeout: Self.launchTimeout, step: .launchCopy)
        try checkLaunchCopy(expected, at: "after the wake")
    }

    /// Notification Center for this app's notifications (`notification`).
    func notificationCenter(_ token: NotificationToken) -> NotificationCenterUI {
        NotificationCenterUI(self, token)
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

    // MARK: Share picker

    func sharePicker(_ token: SharePickerToken) -> CApiSharePicker {
        CApiSharePicker(app: self)
    }

    // MARK: Panels

    func panel(_ kind: CApiPanel.Kind, _ token: PanelsToken) throws -> CApiPanel {
        CApiPanel(app: self, kind: kind, fixture: try PanelFixture.fromEnvironment())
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

    /// How long an alert, a panel or the picker may take to settle before a press, and how often it is read meanwhile.
    static let settleTimeout: TimeInterval = 5
    static let settleInterval: TimeInterval = 0.1

    /// Waits until `element` is at the same place and, with `drawn`, drawn the same in two reads in a row, within
    /// `settleTimeout` (CD3's settled icon, for every press into an alert, a panel or the picker: in the 15 VM, CD1
    /// pressed the suppression checkbox 0.1 s after the alert was found, while it was still appearing, and the press did
    /// nothing, twice). No fixed wait. Without `drawn`, only the frame (a popover whose content may still load).
    /// `element` is the one the press hits, not what holds it (CD1 review v1 B-1). The limit is a `ReadLimit`: a read
    /// that ends at or after it never counts as settled (CD1 review v1 B-2).
    func waitSettled(_ element: XCUIElement, name: String, step: StepCode, drawn: Bool = true) throws {
        func read() -> (frame: CGRect, image: Data?) {
            (element.frame, drawn ? element.screenshot().pngRepresentation : nil)
        }
        let limit = ReadLimit()
        var last = read()
        while true {
            Thread.sleep(forTimeInterval: Self.settleInterval)
            let next = read()
            try limit.check(Self.settleTimeout, CApiUITestError(step, "\(name) did not settle in \(Self.settleTimeout)s"))
            if next.frame == last.frame, next.image == last.image, next.frame.width > 0, next.frame.height > 0 {
                try session.checkInterruption()
                return
            }
            try session.checkInterruption()
            last = next
        }
    }

    /// Reads `condition` until it holds, within `timeout` (a `ReadLimit`: a read that ends at or after the limit
    /// never counts, even when it holds).
    func waitUntil(_ what: String, timeout: TimeInterval, step: StepCode, _ condition: () throws -> Bool) throws {
        let limit = ReadLimit()
        while true {
            let holds = try condition()
            try limit.check(timeout, CApiUITestError(step, "\(what) did not happen in \(timeout)s"))
            if holds {
                try session.checkInterruption()
                return
            }
            Thread.sleep(forTimeInterval: 0.1)
            try session.checkInterruption()
        }
    }

    /// What a pressed element belongs to (the sample's `PressTarget`, the two kinds this app has).
    enum PressTarget {
        /// A row of the app's window, or an alert of the app.
        case appWindow
        /// An open or save panel: the app, or the panel view service when it owns the window.
        case panel
    }

    /// The one process of the app.
    func appPID() throws -> Int32 {
        let pids = OverlayCheck.pids(of: Self.bundleIdentifier)
        guard pids.count == 1, let pid = pids.first else {
            throw CApiUITestError(.overlay, "expected exactly one process of the app, found \(pids.count)")
        }
        return pid
    }

    /// The check before every press and the click (the sample's `SampleApp.guardedClick` and `checkBeforePress`):
    /// the verdict of `OverlayRule` at the element's centre, waited for while another owner's window or a
    /// Notification Center window is over it, up to the sample's limits; then one click.
    func guardedClick(_ element: XCUIElement, _ target: PressTarget, name: String) throws {
        try checkBeforePress(element, target, name: name)
        element.click()
        try session.checkInterruption()
    }

    /// The sample's `checkBeforePress`: returns once the verdict is clear, throws at the sample's limits. The limits
    /// are a `ReadLimit`: a clear verdict counts only when its read ended before the limit of the overlay being waited
    /// out, or, on the first read, before the longer of the two limits (CD1 review v1 B-2 and its review A).
    func checkBeforePress(_ element: XCUIElement, _ target: PressTarget, name: String) throws {
        let limit = ReadLimit()
        var waitingOut: (seconds: TimeInterval, error: CApiUITestError)?
        while true {
            let verdict = try overlayVerdict(element, target, name: name)
            switch verdict {
            case .clear:
                try limit.check(waitingOut?.seconds ?? max(Self.overlayTimeout, Self.notificationOverlayTimeout),
                                waitingOut?.error ?? CApiUITestError(.overlay, "the check before pressing \(name) took too long"))
                return
            case .notificationCenter:
                waitingOut = (Self.notificationOverlayTimeout,
                              CApiUITestError(.notificationOverlay, "a Notification Center window stayed over \(name)"))
            case .blocked, .noWindow:
                waitingOut = (Self.overlayTimeout,
                              CApiUITestError(.overlay, "\(name) is covered by another owner's window or no window takes the click (\(verdict))"))
            }
            if let waitingOut {
                try limit.check(waitingOut.seconds, waitingOut.error)
            }
            Thread.sleep(forTimeInterval: 0.2)
        }
    }

    /// The sample's `scrollPanelColumnIntoView`: scrolls the panel sideways until `element` lies inside it, each step
    /// after the check before a press on the panel, reversing when a step did not get closer.
    func scrollPanelColumnIntoView(_ element: XCUIElement, panel: XCUIElement, name: String) throws {
        var direction: CGFloat = -1
        var distances: [CGFloat] = []
        for _ in 0..<16 {
            let viewport = panel.frame
            let frame = element.frame
            if viewport.minX <= frame.minX && frame.maxX <= viewport.maxX { return }
            let offset = frame.midX - viewport.midX
            distances.append(abs(offset))
            if distances.count >= 2, distances[distances.count - 1] >= distances[distances.count - 2] {
                direction = -direction
            }
            try checkBeforePress(panel, .panel, name: "panel holding \(name)")
            panel.scroll(byDeltaX: direction * min(abs(offset), 200), deltaY: 0)
            try session.checkInterruption()
        }
        throw CApiUITestError(.scroll, "\(name) could not be scrolled into the panel")
    }

    private func overlayVerdict(_ element: XCUIElement, _ target: PressTarget, name: String) throws -> OverlayVerdict {
        guard app.state == .runningForeground else {
            throw CApiUITestError(.notForeground, "the app is not in the foreground before pressing \(name)")
        }
        let frame = element.frame
        guard frame.width > 0, frame.height > 0 else {
            throw CApiUITestError(.overlay, "\(name) has an empty frame")
        }
        var allowed: Set<Int32> = [try appPID()]
        if target == .panel {
            allowed.formUnion(OverlayCheck.pids(of: CApiSystemLabels.openAndSavePanelServiceBundleIdentifier))
        }
        return OverlayRule.verdict(point: CGPoint(x: frame.midX, y: frame.midY), elementFrame: frame,
                                   windows: try OverlayCheck.readWindows(), displays: OverlayCheck.displays(),
                                   allowedPIDs: allowed, notificationAreas: try OverlayCheck.notificationAreas())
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

    /// The one element of the one alert that a press is about to hit (`name`, found by `elements` in the alert), once
    /// that element has settled (`CApiApp.waitSettled`, CD1 review v1 B-1: the element pressed, as for the panels and
    /// the picker, not the whole alert): read before every press into the alert.
    private func settled(_ name: String, _ elements: (XCUIElement) -> XCUIElementQuery) throws -> XCUIElement {
        let alert = try app.exactlyOne(query, "alert \(title)", step: .alert)
        let element = try app.exactlyOne(elements(alert), name, step: .alert)
        try app.waitSettled(element, name: "\(name) of the alert \(title)", step: .alert)
        return element
    }

    /// The n-th button added to the alert (1-based; `action-button-<n>`).
    func press(button number: Int) throws {
        let button = try settled("action-button-\(number)") { $0.buttons.matching(identifier: "action-button-\(number)") }
        try app.guardedClick(button, .appWindow, name: "action-button-\(number)")
    }

    /// A button of the alert by its title (the host's own alert has no numbered identifiers to rely on).
    func press(titled buttonTitle: String) throws {
        let button = try settled(buttonTitle) {
            $0.buttons.matching(NSPredicate(format: "title == %@ OR label == %@", buttonTitle, buttonTitle))
        }
        try app.guardedClick(button, .appWindow, name: buttonTitle)
    }

    /// How long the suppression checkbox may take to read on after its press.
    static let suppressionTimeout: TimeInterval = 5

    /// The suppression checkbox (Apple's spelling `supression-checkbox`): off before the press, and read back on after it
    /// within `suppressionTimeout` (the 15 VM's CD1: a press while the alert was appearing left it off).
    func checkSuppression() throws {
        let box = try settled("suppression checkbox") { $0.checkBoxes.matching(identifier: CApiSystemLabels.alertSuppressionCheckbox) }
        let before = Self.checkboxValue(box)
        guard before == 0 else {
            throw CApiUITestError(.alert, "the suppression checkbox is not off before its press: \(before.map { "\($0)" } ?? "unreadable")")
        }
        try app.guardedClick(box, .appWindow, name: "suppression checkbox")
        var after: Int?
        do {
            try app.waitUntil("the suppression checkbox reading on", timeout: Self.suppressionTimeout, step: .alert) {
                after = Self.checkboxValue(box)
                return after == 1
            }
        } catch let error as CApiUITestError where error.step == .alert {
            throw CApiUITestError(.alert, "the suppression checkbox is \(after.map { "\($0)" } ?? "unreadable"), not 1, \(Self.suppressionTimeout)s after its press")
        }
    }

    /// A checkbox's value: 0 off, 1 on, nil when it cannot be read.
    private static func checkboxValue(_ box: XCUIElement) -> Int? {
        switch box.value {
        case let number as NSNumber: return number.intValue
        case let text as String: return Int(text)
        default: return nil
        }
    }

    func pressHelp() throws {
        let help = try settled("help button") { $0.buttons.matching(NSPredicate(format: "label IN %@", CApiSystemLabels.help)) }
        try app.guardedClick(help, .appWindow, name: "help button")
    }

    /// How long the icon may take to settle, and how often it is read meanwhile.
    static let iconSettleTimeout: TimeInterval = 5
    static let iconSettleInterval: TimeInterval = 0.1

    /// The icon's screenshot once it is drawn: read again until two reads in a row are the same image, within
    /// `iconSettleTimeout` (the VM runs: right after `waitShown` the alert was still appearing, and its image was not the
    /// icon yet; read once it had settled, the colour and the size passed). No fixed wait. The limit is a `ReadLimit`:
    /// a read that ends at or after it never counts as settled.
    private func settledIcon(_ image: XCUIElement) throws -> NSImage {
        let limit = ReadLimit()
        var last = image.screenshot()
        while true {
            Thread.sleep(forTimeInterval: Self.iconSettleInterval)
            let next = image.screenshot()
            try limit.check(Self.iconSettleTimeout, CApiUITestError(.alert, "the alert's icon did not settle in \(Self.iconSettleTimeout)s"))
            if next.pngRepresentation == last.pngRepresentation {
                try app.session.checkInterruption()
                return next.image
            }
            last = next
        }
    }

    /// The share of red and of blue among the opaque pixels of the alert's icon (its one image), from a
    /// screenshot of that element once it has settled: 0...1 each.
    func iconColorShares() throws -> (red: Double, blue: Double, opaque: Int) {
        let alert = try app.exactlyOne(query, "alert \(title)", step: .alert)
        let image = try app.exactlyOne(alert.images, "icon", step: .alert)
        guard let cgImage = try settledIcon(image).cgImage(forProposedRect: nil, context: nil, hints: nil) else {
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

/// An open or save panel of the library, shown by the app in the runner's fixture (the sample's `Panels`: an item is
/// chosen and the panel confirmed only while its location shows the fixture).
struct CApiPanel {
    enum Kind {
        case open
        case save

        var identifier: String { self == .open ? CApiSystemLabels.openPanel : CApiSystemLabels.savePanel }
    }

    fileprivate let app: CApiApp
    let kind: Kind
    let fixture: PanelFixture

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

    /// Whether the panel's location pop-up names the fixture folder (its name is unique per run).
    func isAtFixture() throws -> Bool {
        let panel = try app.exactlyOne(query, kind.identifier, step: .panel)
        let popup = try app.exactlyOne(panel.popUpButtons.matching(identifier: CApiSystemLabels.wherePopup),
                                       CApiSystemLabels.wherePopup, step: .panelLocation)
        return (popup.value as? String) == fixture.name
    }

    private func requireFixture(before what: String) throws {
        try app.waitUntil("the panel showing the fixture before \(what)", timeout: CApiApp.elementTimeout, step: .panelLocation) {
            try self.isAtFixture()
        }
    }

    /// Clicks `item` of the fixture, once the panel shows the fixture (the sample's `Panels.choose`): the item is
    /// taken only from the one column that lists exactly the fixture, scrolled into the panel first.
    func choose(_ item: String) throws {
        guard PanelFixture.items.contains(item) else {
            throw CApiUITestError(.fixture, "\(item) is not an item of the fixture")
        }
        try requireFixture(before: "choosing \(item)")
        let panel = try app.exactlyOne(query, kind.identifier, step: .panel)
        try app.scrollPanelColumnIntoView(try fixtureItem(item), panel: panel, name: "fixture item \(item)")
        let element = try fixtureItem(item)
        try app.waitSettled(element, name: "fixture item \(item)", step: .panel)
        try app.guardedClick(element, .panel, name: "fixture item \(item)")
    }

    /// The text field of `item` in the column view, found only in the one column whose items are exactly the
    /// fixture's (the sample's `Panels.fixtureItem`), so nothing of another folder can be chosen.
    private func fixtureItem(_ item: String) throws -> XCUIElement {
        let panel = try app.exactlyOne(query, kind.identifier, step: .panel)
        let browser = try app.exactlyOne(panel.browsers.matching(identifier: CApiSystemLabels.columnView),
                                         CApiSystemLabels.columnView, step: .panel)
        let snapshot = try browser.snapshot()
        var fixtureColumns: [CGRect] = []

        func names(in node: XCUIElementSnapshot) -> [String] {
            var found: [String] = []
            if node.elementType == .textField, let value = node.value as? String { found.append(value) }
            for child in node.children { found += names(in: child) }
            return found
        }
        func visit(_ node: XCUIElementSnapshot) {
            if node.elementType == .scrollView {
                let inner = node.children.filter { $0.elementType != .scrollView }
                let listed = inner.flatMap(names(in:))
                if node.children.allSatisfy({ $0.elementType != .scrollView }),
                   Set(listed) == PanelFixture.items, listed.count == PanelFixture.items.count {
                    fixtureColumns.append(node.frame)
                }
            }
            for child in node.children { visit(child) }
        }
        visit(snapshot)
        guard fixtureColumns.count == 1, let column = fixtureColumns.first else {
            throw CApiUITestError(.panelLocation, "expected exactly one column listing the fixture, found \(fixtureColumns.count)")
        }
        let candidates = browser.textFields.matching(NSPredicate(format: "value == %@", item)).allElementsBoundByIndex
            .filter { column.contains(CGPoint(x: $0.frame.midX, y: $0.frame.midY)) }
        guard candidates.count == 1, let element = candidates.first else {
            throw CApiUITestError(.elementNotUnique, "expected exactly one \(item) in the fixture's column, found \(candidates.count)")
        }
        return element
    }

    /// The default button (`OKButton`: Open, Choose or Save), once enabled and while the panel shows the fixture.
    func confirm() throws {
        try requireFixture(before: "confirming")
        let panel = try app.exactlyOne(query, kind.identifier, step: .panel)
        let ok = try app.exactlyOne(panel.buttons.matching(identifier: CApiSystemLabels.okButton), CApiSystemLabels.okButton, step: .panel)
        try app.waitUntil("OKButton being enabled", timeout: CApiApp.systemUITimeout, step: .panel) { ok.isEnabled }
        try app.waitSettled(ok, name: CApiSystemLabels.okButton, step: .panel)
        try app.guardedClick(ok, .panel, name: CApiSystemLabels.okButton)
    }

    func cancel() throws {
        let panel = try app.exactlyOne(query, kind.identifier, step: .panel)
        let cancel = try app.exactlyOne(panel.buttons.matching(identifier: CApiSystemLabels.cancelButton), CApiSystemLabels.cancelButton,
                                        step: .panel)
        try app.waitSettled(cancel, name: CApiSystemLabels.cancelButton, step: .panel)
        try app.guardedClick(cancel, .panel, name: CApiSystemLabels.cancelButton)
    }
}

/// The sharing service picker the library shows for the app (the sample's `SharePicker`, U-13): the one popover of the
/// app's tree. Only Escape and, on macOS 26, Copy are pressed; no service is opened, and service names are not read.
struct CApiSharePicker {
    fileprivate let app: CApiApp

    private var popovers: XCUIElementQuery { app.root.popovers }

    @discardableResult
    func waitShown() throws -> XCUIElement {
        try app.waitForExactlyOne(popovers, "share picker", timeout: CApiApp.systemUITimeout, step: .picker)
    }

    func waitGone() throws {
        guard popovers.firstMatch.waitForNonExistence(timeout: CApiApp.systemUITimeout) else {
            throw CApiUITestError(.picker, "the share picker did not close")
        }
        try app.session.checkInterruption()
    }

    /// Number of pickers now (no wait).
    var count: Int { popovers.count }

    /// Closes the picker with Escape: exactly one picker, the app in front as AppKit sees it (the sample's check before
    /// a key, design 5.0).
    func escape() throws {
        let picker = try app.exactlyOne(popovers, "share picker", step: .picker)
        // Its place only: the services it lists may still be loading (CD1 of the 15 VM).
        try app.waitSettled(picker, name: "the share picker", step: .picker, drawn: false)
        guard app.state == .runningForeground else {
            throw CApiUITestError(.notForeground, "the app is not in the foreground before the share picker's Escape")
        }
        guard OverlayCheck.frontmostPID() == (try app.appPID()) else {
            throw CApiUITestError(.keyFocus, "the app is not the frontmost app before the share picker's Escape")
        }
        picker.typeKey(XCUIKeyboardKey.escape.rawValue, modifierFlags: [])
        try app.session.checkInterruption()
    }

    /// Presses Copy (macOS 26 only; the sample's U-13). Fails without pressing when the picker has none. Copy writes
    /// the general pasteboard (`clipboard`).
    /// How long the picker may take to list Copy (the 26 VM: once in two runs Copy was not there when first looked for).
    static let copyTimeout: TimeInterval = 5

    /// Copy is looked for within `copyTimeout`, a `ReadLimit`: a read that ends at or after the limit never counts as
    /// finding it.
    func copy(_ clipboard: ClipboardToken) throws {
        let limit = ReadLimit()
        var picker = try app.exactlyOne(popovers, "share picker", step: .picker)
        while true {
            let listed = picker.buttons.matching(NSPredicate(format: "label IN %@", CApiSystemLabels.copy)).count > 0
            try limit.check(Self.copyTimeout,
                            CApiUITestError(.copyMissing, "the share picker has no Copy after \(Self.copyTimeout)s; its buttons: \(buttonsSeen(picker))"))
            if listed { break }
            Thread.sleep(forTimeInterval: 0.2)
            picker = try app.exactlyOne(popovers, "share picker", step: .picker)
        }
        let query = picker.buttons.matching(NSPredicate(format: "label IN %@", CApiSystemLabels.copy))
        let copy = try app.exactlyOne(query, "Copy", step: .copyMissing)
        try app.waitSettled(copy, name: "Copy", step: .picker)
        try app.guardedClick(copy, .appWindow, name: "Copy")
    }

    /// The picker's buttons for a failure: an identifier only when it is one of the system's fixed ones
    /// (`CApiSystemLabels.serviceIdentifiers`), a label only when it is a service title (`serviceTitles`); anything else
    /// (a person the picker suggests, a device, whatever an identifier may carry) is only its length (CC1/CH1 review
    /// v1 B-1). An empty identifier is "-".
    private func buttonsSeen(_ picker: XCUIElement) -> String {
        func shown(_ value: String, _ known: Set<String>) -> String {
            if value.isEmpty { return "-" }
            return known.contains(value) ? value : "<\(value.count) chars>"
        }
        let buttons = picker.buttons.allElementsBoundByIndex
        let seen = buttons.map { button in
            "[\(shown(button.identifier, CApiSystemLabels.serviceIdentifiers)) \(shown(button.label, CApiSystemLabels.serviceTitles))]"
        }
        return "\(buttons.count): " + seen.joined(separator: " ")
    }
}
