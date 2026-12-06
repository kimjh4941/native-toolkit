//
//  NotificationCApiUITests.swift
//  MacLibraryCApiUITests
//
//  The notification rows of the C ABI's UI tests (C ABI design part 2, 12.2 "通知のイベント", "前の delegate", "通知の
//  順序"): notifications shown through Notification.h, their banners pressed here (the body, `Open` and `Reply` of the
//  menu `Options` opens), and the events the app's listener (OP-39, added in `main`) reported; a notification posted
//  without the library goes to the delegate the app set before the library's; a schedule made in the completion of
//  cancel all stays. Each test starts authorized (CP2 ran before) with the app's notifications cleared, and clears them
//  at the end. VM only (12.5).
//

import XCTest
import Foundation

final class NotificationCApiUITests: CApiUITestCase {

    private var app: CApiApp!
    private var token: NotificationToken?

    /// The banner of a notification shown now hides itself after about 5 seconds; a root is looked for right away.
    private static let rootTimeout: TimeInterval = 10
    /// No root of the app before a test starts (the sample's cleanup).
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

    private func requireToken() throws -> NotificationToken {
        guard let token else {
            throw CApiUITestError(.gate, "the test holds no notification token")
        }
        return token
    }

    /// One press of a row that needs no token, its one result, and no other for the quiet period.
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

    /// Presses a row that shows a banner at once: its result, then the root right away (the 2-second check comes at the
    /// end of the test, after the event, so that the banner is still shown).
    private func show(_ row: CApiRow, _ anchor: BannerAnchor, _ token: NotificationToken,
                      expecting result: String) throws -> (before: Int, root: NotificationRoot) {
        let before = try app.currentResult().number
        try app.press(row, token)
        XCTAssertEqual(try app.nextResult(after: before), result)
        let root = try app.notificationCenter(token).waitForRoot(anchor, timeout: Self.rootTimeout)
        return (before + 1, root)
    }

    /// Right before a press that makes the response: nothing came after `number` (the shown notification alone must
    /// not deliver anything). Reads only; throwing stops the press.
    private func requireNothingAfter(_ number: Int) throws {
        let now = try app.currentResult().number
        guard now == number else {
            throw CApiUITestError(.lastEvent, "a result came before the press: #\(now)")
        }
    }

    private func event(_ id: String, action: String, text: String = "nil", json: String = "{}") -> String {
        "event id=\(id) action=\(action) text=\(text) json=\(json) launch=0"
    }

    // MARK: - The watch (U-20)

    /// CN0: the watch of a run that selects `notification` (the sample's N4, U-20): a notification shown now has its
    /// banner within 10 seconds and is in the delivered list. When it fails, the runner stops the rest of the
    /// notification tests (the path of the banners does not hold).
    @MainActor
    func testCN0_showImmediateBanner() throws {
        let token = try requireToken()
        let (shown, _) = try show(.showImmediate, .immediate, token, expecting: "showImmediate error=0")
        try app.assertQuiet(after: shown)
        XCTAssertEqual(try run(.notificationLists), "lists errors=0,0 scheduled= delivered=\(CApiNotification.immediateId)")
    }

    // MARK: - Events (OP-39)

    /// CN1: a click on the body of the library's notification is one interaction event, with the notification's
    /// userInfo as JSON (string values, keys sorted) and not the launch response; the delegate set before gets
    /// nothing (no other line); the launch response stays none.
    @MainActor
    func testCN1_bodyClickIsAnInteraction() throws {
        let token = try requireToken()
        let center = app.notificationCenter(token)
        let (shown, root) = try show(.showImmediate, .immediate, token, expecting: "showImmediate error=0")
        try center.clickBody(root, appIs: .foreground, rightBeforeClick: { try self.requireNothingAfter(shown) })
        XCTAssertEqual(try app.nextResult(after: shown),
                       event(CApiNotification.immediateId, action: CApiNotification.defaultAction, json: "{\"kind\":\"immediate\",\"path\":\"a/b\"}"))
        try app.assertQuiet(after: shown + 1)
        XCTAssertEqual(try run(.launchResponse), "launchResponse error=0 none")
    }

    /// CN2: `Open` of the category's menu is an interaction with that action's id.
    @MainActor
    func testCN2_openActionIsAnInteraction() throws {
        let token = try requireToken()
        let center = app.notificationCenter(token)
        XCTAssertEqual(try run(.registerCategory, token), "registerCategory error=0")
        let (shown, root) = try show(.showWithActions, .actions, token, expecting: "showWithActions error=0")
        try center.openOptions(root, appIs: .foreground)
        try requireNothingAfter(shown)
        try center.choose(CApiNotification.openTitle, of: root, appIs: .foreground)
        XCTAssertEqual(try app.nextResult(after: shown), event(CApiNotification.actionsId, action: CApiNotification.openAction))
        try app.assertQuiet(after: shown + 1)
    }

    /// CN3: `Reply` and the text sent with Return are an interaction with the reply's id and the text. The app stays
    /// behind after Return (the sample's stage 0a 5.1); it is brought to the front only after the event.
    @MainActor
    func testCN3_replyIsAnInteractionWithItsText() throws {
        let token = try requireToken()
        let center = app.notificationCenter(token)
        XCTAssertEqual(try run(.registerCategory, token), "registerCategory error=0")
        let (shown, root) = try show(.showWithActions, .actions, token, expecting: "showWithActions error=0")
        try center.openOptions(root, appIs: .foreground)
        try center.choose(CApiNotification.replyTitle, of: root, appIs: .foreground)
        try requireNothingAfter(shown)
        try center.reply("hello capi", in: root)
        XCTAssertEqual(try app.nextResult(after: shown),
                       event(CApiNotification.actionsId, action: CApiNotification.replyAction, text: "hello capi"))
        try app.activate()
        try app.assertQuiet(after: shown + 1)
    }

    // MARK: - The delegate set before the library's (MM-7, the C form)

    /// CN4: a notification posted without the library goes to the delegate the app set before `ntk_notification_install`:
    /// it is asked to present it and gets its response, once each, and the library's listener gets nothing.
    @MainActor
    func testCN4_aNotificationNotMadeByTheLibraryGoesToTheDelegateSetBefore() throws {
        let token = try requireToken()
        let center = app.notificationCenter(token)
        let (presented, root) = try show(.showHost, .host, token, expecting: "host presented id=\(CApiNotification.hostId)")
        try center.clickBody(root, appIs: .foreground, rightBeforeClick: { try self.requireNothingAfter(presented) })
        XCTAssertEqual(try app.nextResult(after: presented),
                       "host response id=\(CApiNotification.hostId) action=\(CApiNotification.defaultAction)")
        try app.assertQuiet(after: presented + 1)
    }

    // MARK: - The order of the calls (MP2-10)

    /// CN5: a schedule made inside the completion of `cancel_all_scheduled_async` stays: the scheduled list holds it
    /// alone, and nothing was delivered.
    @MainActor
    func testCN5_aScheduleInTheCompletionOfCancelAllStays() throws {
        let token = try requireToken()
        XCTAssertEqual(try run(.scheduleAfterCancel, token), "scheduleAfterCancel errors=0,0,0,0 scheduled=capi-order-b")
        XCTAssertEqual(try run(.notificationLists), "lists errors=0,0 scheduled=capi-order-b delivered=")
        XCTAssertEqual(try run(.clearNotifications, token), "clear errors=0,0")
        XCTAssertEqual(try run(.notificationLists), "lists errors=0,0 scheduled= delivered=")
    }
}
