//
//  NotificationPermissionCApiUITests.swift
//  MacLibraryCApiUITests
//
//  The permission prompt through Notification.h (C ABI design part 2, 12.2; MP2-13; the sample's NP1 and NP2). VM
//  only (`ncsettings`): the runner resets the app's notification setting in the VM before each test, in the order
//  CP1, CP2, ending with the permission granted for the notification tests after. Each test first reads
//  `notDetermined` and stops with `NTK-PRECONDITION:notNotDetermined` otherwise. The app is not stopped before the
//  prompt is answered (an unanswered prompt becomes a denial).
//

import XCTest
import Foundation

final class NotificationPermissionCApiUITests: CApiUITestCase {

    private var app: CApiApp!

    private static let promptTimeout: TimeInterval = 10

    override func setUpAfterGate() throws {
        app = try launchApp()
    }

    override func tearDownAfterGate() throws {
        app = nil
    }

    /// The status row: `status` and `has` (`has_permission`).
    private func status() throws -> String {
        let before = try app.currentResult().number
        try app.press(.notificationStatus)
        let text = try app.nextResult(after: before)
        try app.assertQuiet(after: before + 1)
        return text
    }

    private func requireNotDetermined() throws {
        guard try status() == "status error=0 status=0 has=0 hasError=0" else {
            throw CApiUITestError(.precondition, "NTK-PRECONDITION:notNotDetermined the permission was not reset")
        }
    }

    /// Presses the request row, answers the prompt and returns the completion's line.
    private func requestAndAnswer(allow: Bool, _ token: NotificationToken, _ settings: NCSettingsToken) throws -> String {
        let center = app.notificationCenter(token)
        let before = try app.currentResult().number
        try app.press(.requestPermission, token)
        let prompt = try center.waitForPermissionPrompt(settings, timeout: Self.promptTimeout)
        try center.answerPermissionPrompt(prompt, allow: allow, settings)
        let text = try app.nextResult(after: before)
        try app.assertQuiet(after: before + 1)
        return text
    }

    /// CP1: Don't Allow is NONE with granted 0 (SW-26); then a notification is not added: the pre-check completes with
    /// PERMISSION_DENIED (10) and no banner comes (MP2-13).
    @MainActor
    func testCP1_requestPermissionDontAllow() throws {
        let token = try notificationToken()
        let settings = try ncSettingsToken()
        let center = app.notificationCenter(token)
        try requireNotDetermined()
        XCTAssertEqual(try requestAndAnswer(allow: false, token, settings), "requestPermission error=0 granted=0")
        XCTAssertEqual(try status(), "status error=0 status=1 has=0 hasError=0")
        let before = try app.currentResult().number
        try app.press(.showImmediate, token)
        XCTAssertEqual(try app.nextResult(after: before), "showImmediate error=10")
        try center.expectNoRoot(.immediate, until: Date().addingTimeInterval(5))
        try app.assertQuiet(after: before + 1)
    }

    /// CP2: Allow is NONE with granted 1; the status reads authorized. The last of the two, so the VM ends authorized.
    @MainActor
    func testCP2_requestPermissionAllow() throws {
        let token = try notificationToken()
        let settings = try ncSettingsToken()
        try requireNotDetermined()
        XCTAssertEqual(try requestAndAnswer(allow: true, token, settings), "requestPermission error=0 granted=1")
        XCTAssertEqual(try status(), "status error=0 status=2 has=1 hasError=0")
    }
}
