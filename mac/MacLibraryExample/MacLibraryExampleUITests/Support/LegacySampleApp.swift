//
//  LegacySampleApp.swift
//  MacLibraryExampleUITests
//
//  The upgrade test's own Support (artifact/topics/macos-c-abi/designs/2026-12-05-macos-c-abi-upgrade-test-design.md,
//  UG-6, UG-12, UG-15): the gate of the steps, the times the script hands over, and the 1.x sample (1.14.0) driven
//  by text, wrapped around the ordinary `SampleApp`. Trusted Support file.
//
//  The 1.x sample has no accessibility identifier (F-3): its menu card, its buttons and its one result text are
//  found by their text, and the result text is read whole. Every press goes through `SampleApp.guardedClick` (the
//  check before every press); only the scrolling is done here, because the ordinary scrolling finds the scroll
//  view by the element's identifier, which the 1.x buttons do not have.
//

import XCTest
import Foundation
import AppKit

// MARK: - The step gate (UG-12)

/// The steps of the upgrade test (5.5). A test runs only when the runner named its step in
/// `TEST_RUNNER_NTK_UPGRADE_STEP` (received as `NTK_UPGRADE_STEP`); otherwise it is skipped, and the runner counts a
/// skip as a failure (6). The ordinary runs never pass the variable.
enum UpgradeStep: String, CaseIterable {
    case ua1 = "UA1"
    case ua2 = "UA2"
    case ub1 = "UB1"
    case ub2 = "UB2"
    case uc1 = "UC1"
    case uc2 = "UC2"
    case uc2b = "UC2b"

    static let stepVariable = "NTK_UPGRADE_STEP"
    static let fireAtVariable = "NTK_UPGRADE_FIRE_AT"
    static let installedAtVariable = "NTK_UPGRADE_INSTALLED_AT"
    static let expectedCopyVariable = "NTK_EXPECTED_COPY"

    /// The 1.x half of its group (5.5): UA1, UB1 and UC1.
    var isLegacy: Bool {
        switch self {
        case .ua1, .ub1, .uc1: return true
        case .ua2, .ub2, .uc2, .uc2b: return false
        }
    }

    /// Throws `XCTSkip` unless `NTK_UPGRADE_STEP` names this step exactly. The skip carries `NTK-STEP:upgradeStep`, so
    /// that a half the runner did not name is told from one that failed elsewhere (the runner fails the skip; UM-5).
    func enter(environment: [String: String] = ProcessInfo.processInfo.environment) throws {
        guard Self.isEntered(self, environment: environment) else {
            throw XCTSkip("NTK-STEP:\(StepCode.upgradeStep.rawValue) the runner did not name \(rawValue)")
        }
    }

    static func isEntered(_ step: UpgradeStep, environment: [String: String]) -> Bool {
        environment[stepVariable] == step.rawValue
    }

    /// The copy the script placed (`copy=<12 hex>` of the place's real path. UG-5 (5)).
    static func expectedCopy(environment: [String: String] = ProcessInfo.processInfo.environment) throws -> String {
        let value = environment[expectedCopyVariable] ?? ""
        guard LaunchCopy.isWellFormed(value) else {
            throw SampleUITestError(.upgradeStep, "\(expectedCopyVariable) is missing or not copy=<12 hex>")
        }
        return value
    }

    /// The line the script takes the running copy's mark from (exactly one per half. UG-20).
    static func printRunningCopy(_ mark: String) {
        print("NTK-UPGRADE-COPY \(mark)")
    }
}

// MARK: - Times (UG-6)

/// The seconds window of the 1.x `ScheduleCalendar(+1m)` press and the fire time it gives (UG-6, F-4). The 1.x
/// sample cuts "now + 1 minute" to the minute, so a press at second s fires at the next minute's 0 second. The press
/// must fall in seconds 1 to 4 (1.0 ≤ s < 5.0): never right before a minute's edge, so the sample's own reading of
/// the clock is in the minute of the click, and early in the minute, so the 2.0.0 half has the most time.
enum UpgradeWindow {
    static let start: Double = 1
    static let end: Double = 5
    /// A wait aims this far inside the window, not at its edge (as `SecondsWindow.aimInside`).
    static let aimInside: Double = 0.5
    /// The room a wait leaves before the end of the window for the press (the checks before the click).
    static let room: Double = 2
    /// The longest wait (from second `end - room` to the next `start + aimInside`) and 3.5 s more.
    static let deadline: TimeInterval = 60 - (end - room) + start + aimInside + 3.5
    /// How many times the window is waited for (the wall clock may be stepped during a wait. `SecondsWindow.waits`).
    static let waits = 2

    static func contains(second: Double) -> Bool {
        second >= start && second < end
    }

    /// How long to wait from `second` (0 ≤ second < 60, with fractions) until the press may start.
    static func delay(fromSecond second: Double) -> TimeInterval {
        if second >= start && second < end - room { return 0 }
        if second < start { return start + aimInside - second }
        return 60 - second + start + aimInside
    }

    /// The epoch second the OS fires a 1.x `ScheduleCalendar(+1m)` clicked at `clickedAt` (epoch seconds): the 0 second
    /// of the next minute.
    static func fireAt(clickedAt: TimeInterval) -> Int {
        (Int(clickedAt.rounded(.down)) / 60) * 60 + 60
    }
}

/// The times the script hands to a 2.0.0 half (UG-6, 5.1): when the 1.x request fires, and when the 2.0.0 app was
/// placed. Both are epoch seconds of 10 digits; a missing or malformed value fails the half (never a skip).
struct UpgradeTiming: Equatable {
    let fireAt: Int
    let installedAt: Int

    /// The steps before the fire must end this long before it (UG-6).
    static let fireMargin: TimeInterval = 5
    /// The banner of the 1.x request is waited for until this long after the fire.
    static let rootWait: TimeInterval = 20
    /// "No banner" is watched until this long after the fire.
    static let quietAfterFire: TimeInterval = 5

    static func read(environment: [String: String] = ProcessInfo.processInfo.environment) throws -> UpgradeTiming {
        guard let fireAt = epochSecond(environment[UpgradeStep.fireAtVariable]), fireAt % 60 == 0 else {
            throw SampleUITestError(.upgradeStep, "\(UpgradeStep.fireAtVariable) is missing or not the 0 second of a minute")
        }
        guard let installedAt = epochSecond(environment[UpgradeStep.installedAtVariable]) else {
            throw SampleUITestError(.upgradeStep, "\(UpgradeStep.installedAtVariable) is missing or malformed")
        }
        return UpgradeTiming(fireAt: fireAt, installedAt: installedAt)
    }

    /// A 10-digit epoch second, or nil.
    static func epochSecond(_ text: String?) -> Int? {
        guard let text, text.count == 10, text.allSatisfy({ $0.isASCII && $0.isNumber }) else { return nil }
        return Int(text)
    }

    var fireDate: Date { Date(timeIntervalSince1970: TimeInterval(fireAt)) }
    /// Until when the 1.x request's banner is waited for.
    var rootDeadline: Date { fireDate.addingTimeInterval(Self.rootWait) }
    /// Until when "no banner" is watched.
    var quietDeadline: Date { fireDate.addingTimeInterval(Self.quietAfterFire) }

    /// The seconds from `done` to the fire (negative after it).
    func margin(at done: Date) -> TimeInterval {
        TimeInterval(fireAt) - done.timeIntervalSince1970
    }

    /// The verdict of a step that must end before the fire (pure, for `SupportRuleTests`): nil when `done` is more
    /// than `fireMargin` before `fireAt`, otherwise the precondition's text.
    func lateness(of what: String, doneAt done: Date) -> String? {
        let margin = margin(at: done)
        guard margin <= Self.fireMargin else { return nil }
        return "NTK-PRECONDITION:upgradeTiming \(what) ended \(String(format: "%.1f", margin))s before the fire, not more than \(Int(Self.fireMargin))s"
    }

    /// The line of a margin (as NC1's `NTK-TIMING`: seconds only, never a record; the script shows it on the console):
    /// `NTK-TIMING upgradeMargin <label> <seconds>`, the label one lower-case word.
    static func marginLine(label: String, margin: TimeInterval) -> String {
        "NTK-TIMING upgradeMargin \(label) \(String(format: "%.1f", margin))"
    }

    /// Prints the margin of `label` and throws the precondition `upgradeTiming` unless `what` ended more than 5 s
    /// before the fire.
    func requireBeforeFire(_ what: String, label: String, now: Date = Date()) throws {
        print(Self.marginLine(label: label, margin: margin(at: now)))
        if let late = lateness(of: what, doneAt: now) {
            throw SampleUITestError(.precondition, late)
        }
    }

    /// The script placed the 2.0.0 app before this half began (else its own mistake: `upgradeStep`) and more than
    /// 5 s before the fire (else `upgradeTiming`. 5.1).
    func requireInstalled(before started: Date) throws {
        guard TimeInterval(installedAt) <= started.timeIntervalSince1970 else {
            throw SampleUITestError(.upgradeStep, "the app was placed after the half began")
        }
        try requireBeforeFire("the replacement", label: "replacement",
                              now: Date(timeIntervalSince1970: TimeInterval(installedAt)))
    }
}

// MARK: - The 1.x result text (5.1, F-3)

/// The 1.x sample's result text: `✅ \nResult: <body>` (`❌` on a failure), with no number. A press is read as done
/// when the whole text is the expected one; a step whose expected text is already shown cannot be told apart from
/// the one before it, so it is refused (iOS K-12: no two steps in a row with the same text).
enum LegacyResultRule {

    enum Verdict: Equatable {
        /// The text is still the one before the press.
        case pending
        /// The text is the expected one.
        case done
        /// The text became another one.
        case other
    }

    static func verdict(now: String, before: String, expected: String) -> Verdict {
        if now == expected { return .done }
        if now == before { return .pending }
        return .other
    }

    /// Whether a press expecting `expected` can be told from the text shown `before` it.
    static func canTell(before: String, expected: String) -> Bool {
        before != expected
    }

    /// The indexes of the steps in `texts` (expected texts in order, after `initial`) that repeat the one before.
    static func repeatedSteps(_ texts: [String], initial: String = ResultLine.initial) -> [Int] {
        var previous = initial
        var repeated: [Int] = []
        for (index, text) in texts.enumerated() {
            if text == previous { repeated.append(index) }
            previous = text
        }
        return repeated
    }
}

/// The 1.x sample's buttons used by the upgrade test, by their titles (1.14.0's `NotificationSampleView`).
enum LegacyButton: String, CaseIterable {
    case requestPermission = "RequestPermission"
    case authorizationStatus = "AuthorizationStatus"
    case showImmediate = "ShowImmediate"
    case showTimeInterval = "ShowTimeInterval(10s)"
    case removeAllDelivered = "RemoveAllDelivered"
    case registerCategory = "RegisterCategory"
    case scheduleCalendar = "ScheduleCalendar(+1m)"
    case getScheduled = "GetScheduled"
    case getDelivered = "GetDelivered"
}

/// One press of a 1.x half and the body of the result text it must show.
struct LegacyStep: Equatable {
    let button: LegacyButton
    let body: String

    init(_ button: LegacyButton, _ body: String) {
        self.button = button
        self.body = body
    }

    /// The whole result text the press must show.
    var expectedText: String { ResultLine.expected(success: true, body) }
}

/// The presses of each 1.x half in order (5.2〜5.4): the one table that the halves follow (`LegacySampleApp` takes
/// the next step at each press and fails on another button or a step left over) and that `SupportRuleTests` checks
/// for a step that would show the text already shown (5.1, iOS K-12).
enum LegacySteps {
    /// The start the reset must have left (UG-10), and the permission answered Allow (as NP1).
    static let start: [LegacyStep] = [
        LegacyStep(.authorizationStatus, "[authorizationStatus] notDetermined"),
        LegacyStep(.getScheduled, "[getScheduled] count=0, ids=[]"),
        LegacyStep(.getDelivered, "[getDelivered] count=0, ids=[]"),
        LegacyStep(.requestPermission, "[requestPermission] granted"),
    ]
    /// `ScheduleCalendar(+1m)` in the seconds window, and the request read back.
    static let schedule: [LegacyStep] = [
        LegacyStep(.scheduleCalendar, "[scheduleCalendar] success"),
        LegacyStep(.getScheduled, "[getScheduled] count=1, ids=[\(SampleNotification.scheduledId)]"),
    ]
    static let ua1: [LegacyStep] = start + [
        LegacyStep(.showTimeInterval, "[showTimeInterval] success"),
        LegacyStep(.getDelivered, "[getDelivered] count=1, ids=[\(SampleNotification.notificationId)]"),
    ] + schedule
    static let ub1: [LegacyStep] = start + schedule
    static let uc1: [LegacyStep] = start + [
        LegacyStep(.showImmediate, "[showImmediate] success"),
        LegacyStep(.removeAllDelivered, "[removeAllDelivered] called"),
        LegacyStep(.registerCategory, SampleNotification.registeredText),
        LegacyStep(.showTimeInterval, "[showTimeInterval] success"),
        LegacyStep(.removeAllDelivered, "[removeAllDelivered] called"),
    ] + schedule

    /// The table of a 1.x half (nil for a 2.0.0 half).
    static func of(_ step: UpgradeStep) -> [LegacyStep]? {
        switch step {
        case .ua1: return ua1
        case .ub1: return ub1
        case .uc1: return uc1
        case .ua2, .ub2, .uc2, .uc2b: return nil
        }
    }
}

// MARK: - SHA-256 (the copy mark)

/// SHA-256 (FIPS 180-4) of bytes, for the copy mark `copy=<12 hex>` (the sample's `SampleLaunchCopy` and the
/// runner's `copy_mark` hash the real path of the bundle). Written here because the trusted part imports only
/// XCTest, Foundation, AppKit, Darwin and CoreGraphics (6.1).
enum CopyMarkDigest {
    private static let k: [UInt32] = [
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
        0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
        0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
        0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
        0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
        0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
        0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
        0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
    ]

    static func hex(_ bytes: [UInt8]) -> String {
        var h: [UInt32] = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]
        var message = bytes
        let bitLength = UInt64(bytes.count) * 8
        message.append(0x80)
        while message.count % 64 != 56 { message.append(0) }
        for shift in stride(from: 56, through: 0, by: -8) { message.append(UInt8((bitLength >> UInt64(shift)) & 0xff)) }
        func rotate(_ x: UInt32, _ n: UInt32) -> UInt32 { (x >> n) | (x << (32 - n)) }
        var w = [UInt32](repeating: 0, count: 64)
        for chunk in stride(from: 0, to: message.count, by: 64) {
            for i in 0..<16 {
                let j = chunk + i * 4
                w[i] = UInt32(message[j]) << 24 | UInt32(message[j + 1]) << 16 | UInt32(message[j + 2]) << 8 | UInt32(message[j + 3])
            }
            for i in 16..<64 {
                let s0 = rotate(w[i - 15], 7) ^ rotate(w[i - 15], 18) ^ (w[i - 15] >> 3)
                let s1 = rotate(w[i - 2], 17) ^ rotate(w[i - 2], 19) ^ (w[i - 2] >> 10)
                w[i] = w[i - 16] &+ s0 &+ w[i - 7] &+ s1
            }
            var (a, b, c, d, e, f, g, hh) = (h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7])
            for i in 0..<64 {
                let s1 = rotate(e, 6) ^ rotate(e, 11) ^ rotate(e, 25)
                let choice = (e & f) ^ (~e & g)
                let t1 = hh &+ s1 &+ choice &+ k[i] &+ w[i]
                let s0 = rotate(a, 2) ^ rotate(a, 13) ^ rotate(a, 22)
                let majority = (a & b) ^ (a & c) ^ (b & c)
                let t2 = s0 &+ majority
                (hh, g, f, e, d, c, b, a) = (g, f, e, d &+ t1, c, b, a, t1 &+ t2)
            }
            h = [h[0] &+ a, h[1] &+ b, h[2] &+ c, h[3] &+ d, h[4] &+ e, h[5] &+ f, h[6] &+ g, h[7] &+ hh]
        }
        return h.map { String(format: "%08x", $0) }.joined()
    }

    /// `copy=<the first 12 hex digits>` of the SHA-256 of `path`'s UTF-8 bytes.
    static func copyMark(ofPath path: String) -> String {
        "copy=" + String(hex(Array(path.utf8)).prefix(12))
    }
}

// MARK: - The 1.x sample (UG-15)

/// The 1.x sample, launched by the ordinary `launchSample()` (it does not depend on identifiers) and driven by text.
final class LegacySampleApp {

    let sample: SampleApp
    private let app: XCUIApplication
    /// The presses still to come, from the half's table (`LegacySteps`).
    private var steps: [LegacyStep]

    /// The card of the Notification screen (its label is `<title>, <subtitle>`).
    static let notificationCardTitle = "Notification Example"
    /// The result text is found by this word (the initial text and every result hold it; nothing else does).
    static let resultWord = "Result"
    /// How long a result may take, and how often it is read (5.1).
    static let resultTimeout: TimeInterval = 10
    static let readInterval: TimeInterval = 0.5
    /// The prefixes of the 2.0.0 sample's identifiers (UG-5 (3)): none may be on the 1.x screen.
    static let upgradedIdentifierPrefixes = ["menu.", "notification."]

    /// The 1.x half `step` (UA1, UB1 or UC1), which drives the sample by its table.
    init(_ sample: SampleApp, _ token: NotificationToken, step: UpgradeStep) throws {
        guard let steps = LegacySteps.of(step) else {
            throw SampleUITestError(.upgradeStep, "\(step.rawValue) is not a 1.x half")
        }
        self.sample = sample
        self.steps = steps
        app = sample.supportRoot
    }

    // MARK: What runs

    /// UG-5 (3): no element of the 1.x screen has an identifier of the 2.0.0 sample.
    func expectNoUpgradedIdentifiers(at moment: String) throws {
        let predicate = NSPredicate(format: "identifier BEGINSWITH %@ OR identifier BEGINSWITH %@",
                                    Self.upgradedIdentifierPrefixes[0], Self.upgradedIdentifierPrefixes[1])
        let count = app.descendants(matching: .any).matching(predicate).count
        guard count == 0 else {
            throw SampleUITestError(.legacyApp, "\(count) elements carry an identifier of the 2.0.0 sample at \(moment)")
        }
        try sample.session.checkInterruption()
    }

    /// UG-5 (5): the mark of the running sample's bundle (its real path), exactly one process.
    func runningCopy() throws -> String {
        let running = NSRunningApplication.runningApplications(withBundleIdentifier: SystemLabels.sampleBundleIdentifier)
        guard running.count == 1, let url = running[0].bundleURL else {
            throw SampleUITestError(.legacyApp, "expected exactly one running sample with a bundle, found \(running.count)")
        }
        // realpath(3), as the runner's os.path.realpath (`resolvingSymlinksInPath` also drops a leading `/private`).
        guard let real = realpath(url.path, nil) else {
            throw SampleUITestError(.legacyApp, "the running sample's path cannot be resolved")
        }
        defer { free(real) }
        return CopyMarkDigest.copyMark(ofPath: String(cString: real))
    }

    /// Prints the running copy's mark and checks that it is the placed one (UG-5 (5)).
    func expectPlacedCopy(_ expected: String) throws {
        let mark = try runningCopy()
        UpgradeStep.printRunningCopy(mark)
        guard mark == expected else {
            throw SampleUITestError(.legacyApp, "the running 1.x sample is not the placed copy")
        }
    }

    // MARK: Navigation

    /// Opens the Notification screen from the menu by the card's text and waits for the result text.
    func openNotificationScreen() throws {
        try expectNoUpgradedIdentifiers(at: "the menu")
        let card = try exactlyOne(app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", Self.notificationCardTitle)),
                                  "1.x card \(Self.notificationCardTitle)", step: .legacyApp)
        try scrollIntoView(card, name: "1.x card")
        try sample.guardedClick(card, .sampleWindow, name: "1.x card")
        try sample.waitForExactlyOne(resultQuery, "1.x result text", timeout: SampleApp.elementTimeout, step: .legacyApp)
        guard try resultText() == ResultLine.initial else {
            throw SampleUITestError(.legacyResult, "the 1.x result text is not the initial one")
        }
        try expectNoUpgradedIdentifiers(at: "the Notification screen")
    }

    // MARK: Result text

    private var resultQuery: XCUIElementQuery {
        app.staticTexts.matching(NSPredicate(format: "value CONTAINS %@ OR label CONTAINS %@", Self.resultWord, Self.resultWord))
    }

    /// The whole result text now.
    func resultText() throws -> String {
        let element = try exactlyOne(resultQuery, "1.x result text", step: .legacyResult)
        if let value = element.value as? String, !value.isEmpty { return value }
        return element.label
    }

    /// Brings the 1.x sample to the front and moves the pointer onto its result text (F-17: a banner under the
    /// pointer does not hide itself). Not a click.
    func hoverOnLegacyResult() throws {
        try sample.activate()
        let element = try exactlyOne(resultQuery, "1.x result text", step: .legacyResult)
        try sample.checkWithoutPressing(element, .sampleWindow, name: "hover on the 1.x result text")
        element.hover()
        try sample.session.checkInterruption()
    }

    // MARK: Buttons

    /// The next step of the table, which must be a press of `button`.
    private func nextStep(_ button: LegacyButton) throws -> LegacyStep {
        guard let step = steps.first else {
            throw SampleUITestError(.legacyResult, "\(button.rawValue) is past the end of the half's steps")
        }
        guard step.button == button else {
            throw SampleUITestError(.legacyResult, "\(button.rawValue) where the half's steps have \(step.button.rawValue)")
        }
        steps.removeFirst()
        return step
    }

    /// At the end of a 1.x half: every step of its table was pressed.
    func expectAllStepsDone() throws {
        guard steps.isEmpty else {
            throw SampleUITestError(.legacyResult, "\(steps.count) steps of the half were not pressed")
        }
    }

    /// Presses `button`, the next step of the table, and waits until the result text is the step's whole (success).
    /// `afterPress` runs right after the click (answering the permission prompt); `quiet`: the text then stays for 2
    /// seconds.
    @discardableResult
    func run(_ button: LegacyButton, quiet: Bool = true, afterPress: (() throws -> Void)? = nil) throws -> String {
        let expected = try nextStep(button).expectedText
        let before = try resultText()
        guard LegacyResultRule.canTell(before: before, expected: expected) else {
            throw SampleUITestError(.legacyResult, "\(button.rawValue) would show the text already shown; the step cannot be told apart")
        }
        let element = try buttonElement(button)
        try scrollIntoView(element, name: button.rawValue)
        try sample.guardedClick(element, .sampleWindow, name: button.rawValue)
        try afterPress?()
        try waitForResult(of: button, before: before, expected: expected)
        if quiet {
            try QuietWatch.check(until: Date().addingTimeInterval(SampleApp.quietPeriod), every: 0.1) {
                guard try resultText() == expected else {
                    throw SampleUITestError(.legacyResult, "the 1.x result text changed after \(button.rawValue)")
                }
            }
        }
        try sample.session.checkInterruption()
        return expected
    }

    /// The 1.x `ScheduleCalendar(+1m)` pressed in the window of seconds 1 to 4 (UG-6): the button is scrolled into
    /// view first, the clock is waited for, the click is checked to fall in the window, and after the result the
    /// fire time is printed as `NTK-UPGRADE-FIRE-AT <epoch second>` (one line; the script takes it). Returns it.
    @discardableResult
    func scheduleCalendarInWindow(now: () -> Date = Date.init) throws -> Int {
        let button = LegacyButton.scheduleCalendar
        let expected = try nextStep(button).expectedText
        let before = try resultText()
        guard LegacyResultRule.canTell(before: before, expected: expected) else {
            throw SampleUITestError(.legacyResult, "\(button.rawValue) would show the text already shown")
        }
        let element = try buttonElement(button)
        try scrollIntoView(element, name: button.rawValue)
        try waitForWindow(now: now)
        try sample.guardedClick(element, .sampleWindow, name: button.rawValue)
        guard let clicked = sample.lastClickAt else {
            throw SampleUITestError(.secondsWindow, "the click of \(button.rawValue) has no time")
        }
        let second = NotificationScreen.secondOfMinute(clicked)
        guard UpgradeWindow.contains(second: second) else {
            throw SampleUITestError(.secondsWindow, "the press was at second \(String(format: "%.1f", second)), outside 1 to 4")
        }
        try waitForResult(of: button, before: before, expected: expected)
        let fireAt = UpgradeWindow.fireAt(clickedAt: clicked.timeIntervalSince1970)
        print("NTK-UPGRADE-FIRE-AT \(fireAt)")
        try sample.session.checkInterruption()
        return fireAt
    }

    private func waitForWindow(now: () -> Date) throws {
        for _ in 0..<UpgradeWindow.waits {
            let delay = UpgradeWindow.delay(fromSecond: NotificationScreen.secondOfMinute(now()))
            guard delay <= UpgradeWindow.deadline else {
                throw SampleUITestError(.secondsWindow, "the computed wait \(delay)s is over the deadline")
            }
            if delay > 0 {
                Thread.sleep(forTimeInterval: delay)
            }
            let second = NotificationScreen.secondOfMinute(now())
            if second >= UpgradeWindow.start && second < UpgradeWindow.end - UpgradeWindow.room {
                try sample.session.checkInterruption()
                return
            }
        }
        throw SampleUITestError(.secondsWindow, "the clock is not in the window after waiting \(UpgradeWindow.waits) times")
    }

    private func waitForResult(of button: LegacyButton, before: String, expected: String) throws {
        let deadline = Date().addingTimeInterval(Self.resultTimeout)
        while true {
            let now = try resultText()
            switch LegacyResultRule.verdict(now: now, before: before, expected: expected) {
            case .done:
                return
            case .other:
                throw SampleUITestError(.legacyResult, "\(button.rawValue) showed another text: \(now)")
            case .pending:
                guard Date() < deadline else {
                    throw SampleUITestError(.legacyResult, "\(button.rawValue) showed no result in \(Self.resultTimeout)s")
                }
                Thread.sleep(forTimeInterval: Self.readInterval)
            }
        }
    }

    private func buttonElement(_ button: LegacyButton) throws -> XCUIElement {
        try exactlyOne(app.buttons.matching(NSPredicate(format: "title == %@ OR label == %@", button.rawValue, button.rawValue)),
                       "1.x button \(button.rawValue)", step: .legacyApp)
    }

    /// Scrolls until `element` lies wholly inside the one scroll view that holds it (as `SampleApp`'s scrolling, which
    /// finds the scroll view by an identifier the 1.x sample does not have). Each scroll is checked like a press.
    private func scrollIntoView(_ element: XCUIElement, name: String) throws {
        let holders = app.scrollViews.containing(NSPredicate(format: "title == %@ OR label == %@", element.label, element.label))
        guard holders.count > 0 else { return }
        let scrollView = try exactlyOne(holders, "scroll view holding \(name)", step: .scroll)
        var direction: CGFloat = -1
        var distances: [CGFloat] = []
        for _ in 0..<16 {
            let viewport = scrollView.frame
            let frame = element.frame
            if viewport.minY <= frame.minY && frame.maxY <= viewport.maxY { return }
            let offset = frame.midY - viewport.midY
            distances.append(abs(offset))
            if distances.count >= 2, distances[distances.count - 1] >= distances[distances.count - 2] {
                direction = -direction
            }
            try sample.checkWithoutPressing(scrollView, .sampleWindow, name: "scroll view holding \(name)")
            scrollView.scroll(byDeltaX: 0, deltaY: direction * min(abs(offset), 200))
            try sample.session.checkInterruption()
        }
        throw SampleUITestError(.scroll, "\(name) could not be scrolled into view")
    }
}
