//
//  NotificationInstallTests.swift
//  MacLibraryCApiTests
//

import MacLibrary
import UserNotifications
import XCTest
@testable import MacLibraryCApi

private final class HostDelegate: NSObject, UNUserNotificationCenterDelegate {}

/// `ntk_notification_install` (part 1, 1.4) in the test host, which has an app bundle. What the delegate forwards
/// is tested in `MacLibraryTests`; the process without a bundle is `MacLibraryCApiHostlessTests`'.
final class NotificationInstallTests: VMGatedTestCase {
    private let none = ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
    private let wrongThread = ntk_notification_error(NTK_NOTIFICATION_ERROR_WRONG_THREAD)
    private var delegateBefore: (any UNUserNotificationCenterDelegate)?

    override func setUp() {
        super.setUp()
        delegateBefore = UNUserNotificationCenter.current().delegate
    }

    override func tearDown() {
        UNUserNotificationCenter.current().delegate = delegateBefore
        super.tearDown()
    }

    func testTheNumbersAreThoseOfTheTable() {
        XCTAssertEqual(none, 0)
        XCTAssertEqual(wrongThread, 16)
    }

    func testOnTheMainThreadTheDelegateIsInstalledBeforeItReturns() {
        let center = UNUserNotificationCenter.current()
        let host = HostDelegate()
        center.delegate = host

        XCTAssertEqual(ntk_notification_install(), none)

        XCTAssertNotNil(center.delegate)
        XCTAssertFalse(center.delegate === host)
        // Once true it stays true, so this says something only when this test runs alone.
        XCTAssertTrue(MacNotificationManager.isDelegateInstalled)
    }

    func testSecondCallChangesNothing() {
        let center = UNUserNotificationCenter.current()
        XCTAssertEqual(ntk_notification_install(), none)
        let proxy = center.delegate
        XCTAssertNotNil(proxy)

        XCTAssertEqual(ntk_notification_install(), none)

        XCTAssertTrue(center.delegate === proxy)
    }

    func testCallAfterTheHostReplacedTheDelegateInstallsItAgain() {
        let center = UNUserNotificationCenter.current()
        XCTAssertEqual(ntk_notification_install(), none)
        let proxy = center.delegate
        XCTAssertNotNil(proxy)
        let host = HostDelegate()
        center.delegate = host

        XCTAssertEqual(ntk_notification_install(), none)

        XCTAssertTrue(center.delegate === proxy)
    }

    /// The main thread waits while the other thread calls, so a call that needed it would time out.
    func testOffTheMainThreadItReturnsWrongThreadAtOnceAndChangesNothing() {
        let center = UNUserNotificationCenter.current()
        let host = HostDelegate()
        center.delegate = host

        XCTAssertEqual(onAnotherThread { ntk_notification_install() }, wrongThread)

        XCTAssertTrue(center.delegate === host)
        // Nothing was queued for later either.
        RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.1))
        XCTAssertTrue(center.delegate === host)
    }

    /// The thread decides, not the queue (part 1, 1.3).
    func testInsideASerialQueueOnTheMainThreadItIsTheMainThread() {
        let center = UNUserNotificationCenter.current()
        let host = HostDelegate()
        center.delegate = host

        let (onMain, error) = DispatchQueue(label: "NotificationInstallTests").sync {
            (Thread.isMainThread, ntk_notification_install())
        }

        XCTAssertTrue(onMain, "this test needs sync to stay on the main thread")
        XCTAssertEqual(error, none)
        XCTAssertFalse(center.delegate === host)
    }

    /// MP2-22: the receiver's events read the library's install state, so a delegate installed from Swift lets the
    /// C listeners in (`NOT_INITIALIZED` only before any install; that row is `NotificationEventTests`', over a fake).
    func testTheReceiverReadsAnInstallMadeFromSwift() {
        let result = MainActor.assumeIsolated { MacNotificationManager.shared.installDelegate() }
        XCTAssertNotEqual(NotificationReceiver.error(for: result), ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED))
        XCTAssertTrue(MacNotificationManager.isDelegateInstalled)
        XCTAssertTrue(NotificationReceiver.Events.library.isDelegateInstalled())
    }

    /// Every result of `installDelegate()` (part 2, 6.3): the library's delegate in place is NONE, no app bundle is
    /// NOT_SUPPORTED. WRONG_THREAD is the receiver's own check, before the library is called.
    func testEveryResultOfTheLibraryIsMapped() {
        XCTAssertEqual(NotificationReceiver.error(for: .installed), none)
        XCTAssertEqual(NotificationReceiver.error(for: .alreadyInstalled), none)
        XCTAssertEqual(NotificationReceiver.error(for: .reinstalled), none)
        XCTAssertEqual(NotificationReceiver.error(for: .unavailable), ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED))
    }
}
