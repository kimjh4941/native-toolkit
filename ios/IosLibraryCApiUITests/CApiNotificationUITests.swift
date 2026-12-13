//
//  CApiNotificationUITests.swift
//  IosLibraryCApiUITests
//

import XCTest

/// The operations and the events of Notification.h in a real app, with the permission (TB-7, TB-8).
final class CApiNotificationUITests: CApiUITestCase {

    // MARK: - Notification.h: the permission and the order of the operations (part 2, 12.2; TB-7)

    // This class runs after CApiNotificationFreshInstallUITests, whose tests run each on a new install
    // (`CAPI_UI_CLASSES` in `scripts/ios/ios_ui_runner.py`), and keeps the install of the last of them: the
    // permission is undetermined unless that test allowed it, and the test below asks for it only then. The
    // permission dialog itself is in that class.

    /// Reads the row until its line holds `value`: the system updates the lists after the completion.
    private func waitForList(_ app: CApiUITestApp, _ row: String, _ value: String, timeout: TimeInterval = 10) throws -> String {
        let deadline = Date().addingTimeInterval(timeout)
        var last = ""
        repeat {
            last = try app.run("notification.\(row)")
            if last == notificationLine(row, value) {
                return last
            }
            Thread.sleep(forTimeInterval: 0.5)
        } while Date() < deadline
        return last
    }

    /// 12.2, "通知の順序と許可の後": with the permission the three adds stay, `update` replaces the request of its
    /// identifier, and the request added in the completion of `cancel_all_scheduled_async` stays (M6). A missing
    /// attachment fails in the completion (M4). The three removals take "" and remove nothing (6.3). Every other
    /// operation completes once.
    func testTheNotificationOperationsInOrderAfterThePermission() throws {
        let app = try launchApp(section: .notification)
        if try app.run("notification.status") == notificationLine("status", "0 0 status=\(NotificationStatus.notDetermined)") {
            try app.start("notification.requestPermission")
            try app.allowNotifications()
            XCTAssertEqual(try app.waitForLine(ofRow: "notification.requestPermission"), notificationLine("requestPermission", "0 0 granted=1"))
        }
        let done = "0 0"
        XCTAssertEqual(try app.run("notification.cancelAll"), notificationLine("cancelAll", done))
        XCTAssertEqual(try app.run("notification.removeAll"), notificationLine("removeAll", done))
        XCTAssertEqual(try app.run("notification.scheduleFirst"), notificationLine("scheduleFirst", done))
        XCTAssertEqual(try waitForList(app, "scheduled", "0 0 count=1 [ntk.order|First|NULL|NULL||0]"),
                       notificationLine("scheduled", "0 0 count=1 [ntk.order|First|NULL|NULL||0]"))
        XCTAssertEqual(try app.run("notification.updateSecond"), notificationLine("updateSecond", done))
        XCTAssertEqual(try waitForList(app, "scheduled", "0 0 count=1 [ntk.order|Second|NULL|NULL||0]"),
                       notificationLine("scheduled", "0 0 count=1 [ntk.order|Second|NULL|NULL||0]"))
        XCTAssertEqual(try app.run("notification.showLater"), notificationLine("showLater", done))
        let both = "0 0 count=2 [ntk.later|Later|NULL|NULL||0][ntk.order|Second|NULL|NULL||0]"
        XCTAssertEqual(try waitForList(app, "scheduled", both), notificationLine("scheduled", both))
        XCTAssertEqual(try app.run("notification.cancelLater"), notificationLine("cancelLater", done))
        XCTAssertEqual(try waitForList(app, "scheduled", "0 0 count=1 [ntk.order|Second|NULL|NULL||0]"),
                       notificationLine("scheduled", "0 0 count=1 [ntk.order|Second|NULL|NULL||0]"))

        try app.start("notification.cancelAllThenSchedule")
        XCTAssertEqual(try app.waitForLine(ofRow: "notification.cancelAllThenSchedule"), notificationLine("cancelAllThenSchedule", "0 0 schedule=0"))
        XCTAssertEqual(try app.waitForLine(ofRow: "notification.cancelAllThenSchedule", occurrence: 1), notificationLine("cancelAllThenSchedule", done))
        XCTAssertEqual(try waitForList(app, "scheduled", "0 0 count=1 [ntk.after|After|NULL|NULL||0]"),
                       notificationLine("scheduled", "0 0 count=1 [ntk.after|After|NULL|NULL||0]"))

        XCTAssertEqual(try app.run("notification.showMissingAttachment"),
                       notificationLine("showMissingAttachment", "\(NotificationError.attachmentLoadFailed) 0"))
        XCTAssertEqual(try app.run("notification.showNow"), notificationLine("showNow", done))
        XCTAssertEqual(try waitForList(app, "delivered", "0 0 count=1 [ntk.now|Now|NULL|Body||set]"),
                       notificationLine("delivered", "0 0 count=1 [ntk.now|Now|NULL|Body||set]"))
        XCTAssertEqual(try app.run("notification.removeNow"), notificationLine("removeNow", done))
        XCTAssertEqual(try waitForList(app, "delivered", "0 0 count=0 "), notificationLine("delivered", "0 0 count=0 "))

        XCTAssertEqual(try app.run("notification.removeEmpty"), notificationLine("removeEmpty", done))
        XCTAssertEqual(try app.run("notification.cancelScheduledEmpty"), notificationLine("cancelScheduledEmpty", done))
        XCTAssertEqual(try app.run("notification.removeCategoryEmpty"), notificationLine("removeCategoryEmpty", done))
        XCTAssertEqual(try waitForList(app, "scheduled", "0 0 count=1 [ntk.after|After|NULL|NULL||0]"),
                       notificationLine("scheduled", "0 0 count=1 [ntk.after|After|NULL|NULL||0]"), "\"\" removed nothing")
        XCTAssertEqual(try app.run("notification.badge"), notificationLine("badge", done))
        XCTAssertEqual(try app.run("notification.registerCategory"), notificationLine("registerCategory", done))
        XCTAssertEqual(try app.run("notification.removeCategory"), notificationLine("removeCategory", done))
        XCTAssertEqual(try app.run("notification.cancelAll"), notificationLine("cancelAll", done))
        XCTAssertEqual(try app.run("notification.removeAll"), notificationLine("removeAll", done))
        XCTAssertEqual(try waitForList(app, "scheduled", "0 0 count=0 "), notificationLine("scheduled", "0 0 count=0 "))
    }

    // MARK: - Notification.h: the events (part 2, 12.2, "通知のイベント"; TB-8)

    // The event notification of the app ("Event", category `ntk.events` with `Open` and `Reply`) is shown 3 seconds
    // after the row, so that the test can leave the app first. The app's listener registered inside the launch
    // writes each event as a `launch.interaction` line (`LaunchShape` in the app).

    private func ensureNotificationPermission(_ app: CApiUITestApp) throws {
        if try app.run("notification.status") == notificationLine("status", "0 0 status=\(NotificationStatus.notDetermined)") {
            try app.start("notification.requestPermission")
            try app.allowNotifications()
            XCTAssertEqual(try app.waitForLine(ofRow: "notification.requestPermission"), notificationLine("requestPermission", "0 0 granted=1"))
        }
        XCTAssertEqual(try app.run("notification.status"), notificationLine("status", "0 0 status=\(NotificationStatus.authorized)"),
                       "the events need the permission")
    }

    /// The scheduled and delivered notifications go when the test ends, also when it failed on the way.
    private func removeTheNotificationsAtTheEnd(_ app: CApiUITestApp) {
        // The block runs on the test's thread, after the test body, like the body itself.
        nonisolated(unsafe) let app = app
        addTeardownBlock {
            _ = try? app.activate()
            _ = try? app.run("notification.cancelAll")
            _ = try? app.run("notification.removeAll")
        }
    }

    private func showTheEventSoon(_ app: CApiUITestApp) throws {
        XCTAssertEqual(try app.run("notification.registerEventCategory"), notificationLine("registerEventCategory", "0 0"))
        XCTAssertEqual(try app.run("notification.showEventSoon"), notificationLine("showEventSoon", "0 0"))
    }

    private func interaction(kind: Int, action: String, text: String = "NULL", launch: Int = 0) -> String {
        "kind=\(kind) id=ntk.event action=\(action) category=ntk.events text=\(text) userInfo={\"k\":1} launch=\(launch)"
    }

    private let bodyTapAction = "com.apple.UNNotificationDefaultActionIdentifier"

    /// A tap on the banner, the `Open` action and a reply, each reaching the C listener once with its kind.
    func testNotificationEventsReachTheListenerOfC() throws {
        let app = try launchApp(section: .notification, listensAtLaunch: true)
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.shape"), "[launch.shape@none] source=environment section=notification listen=1 saved=1")
        removeTheNotificationsAtTheEnd(app)
        try ensureNotificationPermission(app)

        try showTheEventSoon(app)
        try app.pressHome()
        try app.eventBanner().tap()
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.interaction", timeout: 15),
                       "[launch.interaction@none] \(interaction(kind: NotificationEventKind.bodyTap, action: bodyTapAction))")

        try showTheEventSoon(app)
        try app.pressHome()
        try app.expandEventBanner()
        try app.tapEventAction("Open")
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.interaction", occurrence: 1, timeout: 15),
                       "[launch.interaction@none] \(interaction(kind: NotificationEventKind.action, action: "ntk.open"))")

        try showTheEventSoon(app)
        try app.pressHome()
        try app.expandEventBanner()
        try app.tapEventAction("Reply")
        try app.sendEventReply("hello from C")
        try app.activate()
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.interaction", occurrence: 2, timeout: 15),
                       "[launch.interaction@none] \(interaction(kind: NotificationEventKind.textInput, action: "ntk.reply", text: "hello from C"))")
        XCTAssertFalse(app.isDrawnLine(ofRow: "launch.interaction", occurrence: 3), "one event per response")
    }

    /// 12.2 "通知のイベント" (TB-10): clearing the event notification in Notification Center reaches the C listener once as
    /// DISMISS, with the system's dismiss action identifier (the category asks for the custom dismiss action).
    func testClearingTheNotificationReachesCAsDismiss() throws {
        let app = try launchApp(section: .notification, listensAtLaunch: true)
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.shape"), "[launch.shape@none] source=environment section=notification listen=1 saved=1")
        removeTheNotificationsAtTheEnd(app)
        try ensureNotificationPermission(app)
        try showTheEventSoon(app)
        try app.pressHome()
        try app.clearEventInNotificationCenter()
        try app.pressHome()
        try app.activate()
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.interaction", timeout: 15),
                       "[launch.interaction@none] \(interaction(kind: NotificationEventKind.dismiss, action: "com.apple.UNNotificationDismissActionIdentifier"))")
        Thread.sleep(forTimeInterval: 1)
        XCTAssertFalse(app.isDrawnLine(ofRow: "launch.interaction", occurrence: 1), "one event for the clear")
    }

    /// A banner tapped after the app was terminated starts it: the listener registered inside that launch gets
    /// the tap with `_is_launch`, and `get_launch_response_async` gives the same response, also when asked again
    /// (P2-19).
    func testATapThatStartsTheAppReachesCAsTheLaunch() throws {
        let app = try launchApp(section: .notification, listensAtLaunch: true)
        // The cold start reads what this launch saved.
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.shape"), "[launch.shape@none] source=environment section=notification listen=1 saved=1")
        removeTheNotificationsAtTheEnd(app)
        try ensureNotificationPermission(app)
        try showTheEventSoon(app)
        try app.terminate()
        try app.eventBanner().tap()
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.shape", timeout: 20), "[launch.shape@none] source=file section=notification listen=1 saved=-")
        let launched = interaction(kind: NotificationEventKind.bodyTap, action: bodyTapAction, launch: 1)
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.interaction", timeout: 15), "[launch.interaction@none] \(launched)")
        XCTAssertEqual(try app.run("notification.launchResponse"), notificationLine("launchResponse", "0 0 response=\(launched)"))
        XCTAssertEqual(try app.run("notification.launchResponse"), notificationLine("launchResponse", "0 0 response=\(launched)"))
        XCTAssertFalse(app.isDrawnLine(ofRow: "launch.interaction", occurrence: 1), "one event for the tap")
        XCTAssertFalse(app.isDrawnLine(ofRow: "launch.settings", occurrence: 0), "the settings listener was not rejected")
    }
}
