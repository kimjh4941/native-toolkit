//
//  NotificationColdStartCApiUITests.swift
//  MacLibraryCApiUITests
//
//  The cold start through Notification.h (C ABI design part 2, 12.2 "コールドスタートと `_is_launch`"; the sample's
//  NC1): a notification wakes the stopped app, whose `main` installs the delegate and adds the listeners, so the
//  response is the launch response: the listener's event has `launch=1`, and `get_launch_response_async` returns
//  the same response. The steps of the sample's NC1:
//
//  1. Launch, `authorized`, the cleanup, and the copy mark and the bundle's real path are the runner's copy
//     (`NTK_EXPECTED_COPY`; U-21).
//  2. A notification scheduled 10 s ahead at T0 (`showLater`).
//  3. `terminate()`; T0 to `notRunning` within 6 s, or `NTK-PRECONDITION:coldStartTiming` before any press in
//     Notification Center.
//  4. The root within 25 s of T0, one second, then the click on its body (the app is not running).
//  5. The foreground within 15 s, without `launch()` or `activate()` (the woken app passed its gate by the run's
//     marker: Notification Center gives it no environment of the runner).
//  6. The woken app is the runner's copy (its mark and its bundle's real path); its first line is the event, with
//     `launch=1`; then the launch response; nothing else.
//
//  VM only (`coldstart`, 12.5).
//

import XCTest
import Foundation

final class NotificationColdStartCApiUITests: CApiUITestCase {

    private var app: CApiApp!
    private var token: NotificationToken?

    private static let notRunningBudget: TimeInterval = 6
    private static let laterBanner: TimeInterval = 25
    private static let wakeTimeout: TimeInterval = 15
    private static let noRootTimeout: TimeInterval = 15

    override func setUpAfterGate() throws {
        app = try launchApp()
        let token = try notificationToken()
        self.token = token
        guard try run(.notificationStatus) == "status error=0 status=2 has=1 hasError=0" else {
            throw CApiUITestError(.precondition, "NTK-PRECONDITION:notAuthorized the app's notifications are not authorized")
        }
        XCTAssertEqual(try run(.clearNotifications, token), "clear errors=0,0")
        try app.waitUntil("no root of the app", timeout: Self.noRootTimeout, step: .notificationRoot) {
            NotificationCenterRead.appRootCount() == 0
        }
    }

    override func tearDownAfterGate() throws {
        if let token, let app, app.state == .runningForeground || app.state == .runningBackground {
            try app.activate()
            _ = try run(.clearNotifications, token)
        }
        app = nil
        token = nil
    }

    private func run(_ row: CApiRow) throws -> String {
        let before = try app.currentResult().number
        try app.press(row)
        let text = try app.nextResult(after: before)
        try app.assertQuiet(after: before + 1)
        return text
    }

    private func run(_ row: CApiRow, _ token: NotificationToken) throws -> String {
        let before = try app.currentResult().number
        try app.press(row, token)
        let text = try app.nextResult(after: before)
        try app.assertQuiet(after: before + 1)
        return text
    }

    private func seconds(_ value: TimeInterval) -> String {
        String(format: "%.1f", value)
    }

    /// CC1: a click on the body of the scheduled notification launches the stopped app; its listener gets the response
    /// as the launch response, and `get_launch_response_async` returns it too.
    @MainActor
    func testCC1_bodyClickLaunchesTheApp() throws {
        guard let token else {
            throw CApiUITestError(.gate, "the test holds no notification token")
        }
        let coldToken = try coldStartToken()
        let center = app.notificationCenter(token)

        // 1: the app is the copy the runner built (U-21; TB-7 review v1 A-1).
        let expected = try expectedLaunchCopy(coldToken)
        try app.checkLaunchCopy(expected, at: "before the stop")

        // 2 (no 2-second check: the budget of 3 counts from T0)
        let before = try app.currentResult().number
        try app.press(.showLater, token)
        let pressed = Date()
        XCTAssertEqual(try app.nextResult(after: before), "showLater error=0")

        // 3
        let stopped = try app.terminateForColdStart(coldToken)
        let toStop = stopped.timeIntervalSince(pressed)
        guard toStop <= Self.notRunningBudget else {
            throw CApiUITestError(.precondition, "NTK-PRECONDITION:coldStartTiming notRunning \(seconds(toStop))s after T0")
        }

        // 4
        let left = max(0, Self.laterBanner - Date().timeIntervalSince(pressed))
        let root = try center.waitForRoot(.later, timeout: left)
        let seen = root.appearedAt.timeIntervalSince(pressed)
        try center.clickBody(root, appIs: .notRunning)
        let operated = Date().timeIntervalSince(pressed)

        // 5
        try app.adoptWokenProcess(coldToken, expected: expected, timeout: Self.wakeTimeout)
        let foreground = Date().timeIntervalSince(pressed)
        print("NTK-TIMING \(name) notRunning=\(seconds(toStop)) rootSeen=\(seconds(seen)) operated=\(seconds(operated)) foreground=\(seconds(foreground))")

        // 6: the woken process counts its lines from 1.
        let launched = "id=\(CApiNotification.laterId) action=\(CApiNotification.defaultAction) text=nil json={} launch=1"
        XCTAssertEqual(try app.nextResult(after: 0), "event " + launched)
        try app.assertQuiet(after: 1)
        XCTAssertEqual(try run(.launchResponse), "launchResponse error=0 " + launched)
    }
}
