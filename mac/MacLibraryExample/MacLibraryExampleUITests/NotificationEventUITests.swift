//
//  NotificationEventUITests.swift
//  MacLibraryExampleUITests
//
//  N20〜N24 of the UI test design (5.3): the category and the events the sample receives from its
//  banner. Only the sample's banner root is operated: its body, its `Options` and the items of the
//  menu that `Options` opened, and the reply field inside it (U-2, U-5). The event is read from
//  `notification.lastEvent` (U-4) and must not be followed by another one for 2 seconds.
//

import XCTest
import Foundation

final class NotificationEventUITests: SampleUITestCase {

    private var sample: SampleApp!
    private var screen: NotificationScreen!
    private var token: NotificationToken?
    /// N20 removes the category; it is registered again at the end even when the test fails.
    private var categoryRemoved = false

    private static let tenSecondBanner: TimeInterval = 25
    /// The banner hides itself after about 5 seconds.
    private static let bannerGone: TimeInterval = 15

    override func setUpAfterGate() throws {
        sample = try launchSample()
        try sample.open(.notification)
        screen = NotificationScreen(sample)
        let token = try notificationToken()
        self.token = token
        try NotificationCleanup.prepare(screen, token)
    }

    override func tearDownAfterGate() throws {
        if let token, let screen {
            if categoryRemoved, sample.state != .notRunning {
                try sample.activate()
                try screen.run(.registerCategory)
            }
            try NotificationCleanup.finish(screen, token)
        }
        sample = nil
        screen = nil
        token = nil
    }

    private func requireToken() throws -> NotificationToken {
        guard let token else {
            throw SampleUITestError(.gate, "the test holds no notification token")
        }
        return token
    }

    private func ok(_ body: String) -> String {
        ResultLine.expected(success: true, body)
    }

    // MARK: - Category

    /// Without the category the root shows no `Options`; with it, `Options` opens a menu with
    /// `Open` and `Reply` once each. The category is registered again at the end.
    @MainActor
    func testN20_categoryAddsOptions() throws {
        let token = try requireToken()
        let center = NotificationCenterUI(sample, token)

        XCTAssertEqual(try screen.run(.removeCategory), ok("[removeCategory] success"))
        categoryRemoved = true
        XCTAssertEqual(try screen.run(.showTimeInterval, token), ok("[showTimeInterval] success"))
        var pressed = try screen.lastClickTime()
        let first = try center.waitForRoot(.tenSeconds,
                                           timeout: NotificationScreen.timeLeft(since: pressed, total: Self.tenSecondBanner))
        try center.expectNoOptions(first, for: 2, sampleIs: .foreground)
        try sample.activate()
        try sample.hoverOnResult(.notification)
        try center.waitRootGone(first, timeout: Self.bannerGone)
        XCTAssertEqual(try screen.run(.removeAllDelivered), ok("[removeAllDelivered] called"))
        XCTAssertEqual(try screen.run(.registerCategory), ok(SampleNotification.registeredText))
        categoryRemoved = false

        XCTAssertEqual(try screen.run(.showTimeInterval, token), ok("[showTimeInterval] success"))
        pressed = try screen.lastClickTime()
        let second = try center.waitForRoot(.tenSeconds,
                                            timeout: NotificationScreen.timeLeft(since: pressed, total: Self.tenSecondBanner))
        try center.openOptions(second, sampleIs: .foreground)
        XCTAssertEqual(try center.menuItemCount(SampleNotification.openTitle), 1)
        XCTAssertEqual(try center.menuItemCount(SampleNotification.replyTitle), 1)
        try center.escapeMenu(of: second, anyItemTitle: SampleNotification.openTitle)
        try sample.activate()
        XCTAssertEqual(try screen.run(.registerCategory), ok(SampleNotification.registeredText))
        XCTAssertEqual(try sample.lastEvent().sequence, 0, "an event arrived")
        XCTAssertEqual(try sample.lastEventLaunch(), "-", "an event arrived")
    }

    // MARK: - Body

    @MainActor
    func testN21_bodyClickInTheBackground() throws {
        let token = try requireToken()
        let center = NotificationCenterUI(sample, token)
        let before = try showImmediate(token)
        try FinderFront(token).bringToFront(behind: sample)
        let root = try center.waitForRoot(.immediate, timeout: SampleApp.elementTimeout)
        try center.clickBody(root, sampleIs: .background,
                             rightBeforeClick: { try self.requireNothingDelivered(before: "the body click") })
        try sample.waitForState(.runningForeground, timeout: SampleApp.elementTimeout, step: .notificationState)
        // XCUITest's state may be a stale foreground from before the press; AppKit must see it too.
        try SampleStateAtPress.waitForSampleInFront(timeout: SampleApp.elementTimeout, after: "the body click")
        try assertEvent(kind: "action", actionId: ExpectedEvent.defaultAction, userText: "-", resultBefore: before)
    }

    @MainActor
    func testN22_bodyClickInTheForeground() throws {
        let token = try requireToken()
        let center = NotificationCenterUI(sample, token)
        let before = try showImmediate(token)
        let root = try center.waitForRoot(.immediate, timeout: SampleApp.elementTimeout)
        try center.clickBody(root, sampleIs: .foreground,
                             rightBeforeClick: { try self.requireNothingDelivered(before: "the body click") })
        try assertEvent(kind: "action", actionId: ExpectedEvent.defaultAction, userText: "-", resultBefore: before)
    }

    // MARK: - Actions

    @MainActor
    func testN23_openAction() throws {
        let token = try requireToken()
        let center = NotificationCenterUI(sample, token)
        XCTAssertEqual(try screen.run(.registerCategory), ok(SampleNotification.registeredText))
        let before = try showImmediate(token)
        try FinderFront(token).bringToFront(behind: sample)
        let root = try center.waitForRoot(.immediate, timeout: SampleApp.elementTimeout)
        try center.openOptions(root, sampleIs: .background)
        try expectNoEventYet(before: "Open")
        try center.choose(SampleNotification.openTitle, of: root, sampleIs: .background)
        try sample.waitForState(.runningForeground, timeout: SampleApp.elementTimeout, step: .notificationState)
        // XCUITest's state may be a stale foreground from before the press; AppKit must see it too.
        try SampleStateAtPress.waitForSampleInFront(timeout: SampleApp.elementTimeout, after: "Open")
        try assertEvent(kind: "action", actionId: SampleNotification.openAction, userText: "-", resultBefore: before)
    }

    /// After Return the sample stays behind (stage 0a 5.1); it is activated only after the event.
    @MainActor
    func testN24_replyAction() throws {
        let token = try requireToken()
        let center = NotificationCenterUI(sample, token)
        XCTAssertEqual(try screen.run(.registerCategory), ok(SampleNotification.registeredText))
        let before = try showImmediate(token)
        try FinderFront(token).bringToFront(behind: sample)
        let root = try center.waitForRoot(.immediate, timeout: SampleApp.elementTimeout)
        try center.openOptions(root, sampleIs: .background)
        try center.choose(SampleNotification.replyTitle, of: root, sampleIs: .background)
        try expectNoEventYet(before: "sending the reply")
        try center.reply("hello reply", in: root)
        try screen.waitForEvent(expected(kind: "textInput", actionId: SampleNotification.replyAction,
                                         userText: "hello reply"))
        XCTAssertTrue(SampleStateAtPress.sampleIsBehind(), "the sample came to the front after the reply")
        try sample.activate()
        try assertEvent(kind: "textInput", actionId: SampleNotification.replyAction, userText: "hello reply",
                        resultBefore: before)
    }

    // MARK: - The delegate set before the library's (stage 1b C6, MM-7)

    /// The sample sets its own delegate before `installDelegate()` (and shows that both the install
    /// and the event handler succeeded). A notification the library made goes to the library only:
    /// the delegate set before is neither asked to present it nor gets its response. A notification
    /// posted without the library is forwarded to that delegate: it is asked to present it once and
    /// gets its response once (`notification.hostEvent`), and the library makes no event of it. A
    /// library that did not replace the delegate fails the first half (Codex C6 review v1 A-1).
    @MainActor
    func testN25_aNotificationNotMadeByTheLibraryGoesToTheDelegateSetBefore() throws {
        let token = try requireToken()
        let center = NotificationCenterUI(sample, token)
        XCTAssertEqual(try sample.notificationSetup(), "installDelegate=installed events=added")
        try screen.expectDelivered(librarySequence: 0, hostEvent: "-", hostPresented: "-", at: "the start")

        // The control: the library's own notification.
        let before = try showImmediate(token)
        let libraryRoot = try center.waitForRoot(.immediate, timeout: SampleApp.elementTimeout)
        try center.clickBody(libraryRoot, sampleIs: .foreground,
                             rightBeforeClick: { try self.requireNothingDelivered(before: "the body click of the library's notification") })
        try assertEvent(kind: "action", actionId: ExpectedEvent.defaultAction, userText: "-", resultBefore: before)

        // The host's notification.
        let presented = "#1 notificationIds=\(SampleNotification.hostNotificationId)"
        XCTAssertEqual(try screen.run(.showHostNotification, token, quiet: false), ok("[showHostNotification] success"))
        let hostRoot = try center.waitForRoot(.host, timeout: SampleApp.elementTimeout)
        try waitForHostValue("the presented notifications", presented) { try self.sample.hostPresented() }
        try center.clickBody(hostRoot, sampleIs: .foreground, rightBeforeClick: {
            try self.screen.expectDelivered(librarySequence: 1, hostEvent: "-", hostPresented: presented,
                                            at: "right before the body click of the host's notification")
        })
        let expected = "#1 notificationId=\(SampleNotification.hostNotificationId) actionId=\(ExpectedEvent.defaultAction)"
        try waitForHostValue("the responses", expected) { try self.sample.hostEvent() }
        try screen.expectNoFurtherDelivery(librarySequence: 1, hostEvent: expected, hostPresented: presented)
        XCTAssertEqual(try sample.lastEventLaunch(), "#1 isLaunchResponse=false", "the library's event changed")
    }

    // MARK: - Helpers

    /// Presses ShowImmediate and returns the result number before it. The 2-second check for an
    /// extra completion is made at the end, after the event (`assertEvent`), so that the banner is
    /// still shown when the test reaches it.
    private func showImmediate(_ token: NotificationToken) throws -> Int {
        let before = try sample.resultSequence(.notification)
        XCTAssertEqual(try screen.run(.showImmediate, token, quiet: false), ok("[showImmediate] success"))
        return before
    }

    /// Right before the press that makes the response: no event has arrived yet (the shown
    /// notification alone must not deliver one), so the event read after the press is its own.
    private func expectNoEventYet(before press: String) throws {
        XCTAssertEqual(try sample.lastEvent().sequence, 0, "an event arrived before \(press)")
        XCTAssertEqual(try sample.lastEventLaunch(), "-", "an event arrived before \(press)")
    }

    /// The same as `expectNoEventYet`, and nothing at the delegate set before either, throwing so that
    /// nothing is pressed: for `clickBody`'s `rightBeforeClick`, after every wait of the press (Codex
    /// C6 review v1 A-2).
    private func requireNothingDelivered(before press: String) throws {
        try screen.expectDelivered(librarySequence: 0, hostEvent: "-", hostPresented: "-", at: "right before \(press)")
        let launch = try sample.lastEventLaunch()
        guard launch == "-" else {
            throw SampleUITestError(.lastEvent, "an event arrived before \(press): \(launch)")
        }
    }

    /// Waits until a value of the sample's own delegate (`name` for the message) is `expected`; it must not pass it.
    private func waitForHostValue(_ name: String, _ expected: String, read: () throws -> String) throws {
        let deadline = Date().addingTimeInterval(SampleApp.elementTimeout)
        while true {
            let shown = try read()
            if shown == expected { return }
            guard shown == "-", Date() < deadline else {
                throw SampleUITestError(.lastEvent, "\(name) is \(shown), waiting for \(expected)")
            }
            Thread.sleep(forTimeInterval: 0.1)
        }
    }

    private func expected(kind: String, actionId: String, userText: String) -> ExpectedEvent {
        ExpectedEvent(sequence: 1, kind: kind, notificationId: .immediate, actionId: actionId, userText: userText)
    }

    /// The last event is the expected one and stays the only one for 2 seconds; the result line holds
    /// ShowImmediate's result and then the event's line (the screen shows each event), with nothing
    /// after it for 2 seconds. The delegate set before the library's gets nothing in those 2 seconds.
    private func assertEvent(kind: String, actionId: String, userText: String, resultBefore: Int) throws {
        try screen.waitForEvent(expected(kind: kind, actionId: actionId, userText: userText))
        // The sample was running before the response: not the launch response (SW-18).
        XCTAssertEqual(try sample.lastEventLaunch(), "#1 isLaunchResponse=false")
        let eventLine = kind == "textInput" ? "[textActionReceived] " : "[actionReceived] "
        try sample.waitForNextResult(.notification, after: resultBefore + 1, marker: eventLine)
        // The library's notification never reaches the delegate set before (MM-7; Codex C6 review v1 A-1).
        try screen.expectNoFurtherDelivery(librarySequence: 1, hostEvent: "-", hostPresented: "-")
        try sample.expectNoFurtherResult(.notification, sequence: resultBefore + 2)
    }
}
