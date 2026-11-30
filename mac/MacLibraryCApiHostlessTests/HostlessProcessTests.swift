//
//  HostlessProcessTests.swift
//  MacLibraryCApiHostlessTests
//

import Foundation
import MacLibraryCApi
import Synchronization
import XCTest

/// The C ABI in a process without an app bundle (C ABI design part 2, 12.1 "bundle の無いプロセス"; MP1-7):
/// this target has no host, so it runs in the test runner's process. The notification functions that could
/// reach the notification center return NOT_SUPPORTED and the process does not stop (the install, the content
/// builder's `_create` from TB-5, and OP-22 to OP-40 from TB-6, with their release before the return); the readers,
/// the `_free` functions and the listener removal keep their contract; Common.h works as anywhere.
final class HostlessProcessTests: VMGatedTestCase {

    func testThisProcessHasNoAppBundle() {
        XCTAssertNotEqual(Bundle.main.bundleURL.pathExtension, "app")
    }

    func testInstallIsNotSupportedOnTheMainThread() {
        XCTAssertTrue(Thread.isMainThread)
        XCTAssertEqual(ntk_notification_install(), ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED))
        XCTAssertEqual(ntk_notification_install(), ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED),
                       "and again: nothing was installed")
    }

    func testInstallOffTheMainThreadIsWrongThread() {
        let done = expectation(description: "returned")
        let error = ResultHolder()
        Thread.detachNewThread {
            error.value.store(ntk_notification_install(), ordering: .releasing)
            done.fulfill()
        }
        wait(for: [done], timeout: 5)
        XCTAssertEqual(error.value.load(ordering: .acquiring), ntk_notification_error(NTK_NOTIFICATION_ERROR_WRONG_THREAD))
    }

    /// The content builder starts a notification (MP1-7): its `_create` is NOT_SUPPORTED here, and the output NULL.
    /// The setters and `_free` touch no notification center and keep their contract with no handle.
    func testTheContentBuilderIsNotSupported() {
        var content: OpaquePointer? = OpaquePointer(bitPattern: 8)
        XCTAssertEqual(ntk_notification_content_create("id", "title", &content), ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED))
        XCTAssertNil(content)
        XCTAssertEqual(ntk_notification_content_set_body(nil, "body"), ntk_notification_error(NTK_NOTIFICATION_ERROR_INVALID_PARAMETER))
        ntk_notification_content_free(nil)
    }

    /// OP-22 to OP-40 (part 2, 6.3, MP1-7): NOT_SUPPORTED before any other check (a NULL callback too), the output
    /// NULL, the release once on this thread before the return, and nothing later.
    func testEveryNotificationOperationIsNotSupported() {
        let notSupported = ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED)
        let done: ntk_notification_done_fn = { _, _, _ in fatalError("a completion came") }
        let bool: ntk_notification_bool_fn = { _, _, _, _ in fatalError("a completion came") }
        let status: ntk_notification_status_fn = { _, _, _, _ in fatalError("a completion came") }
        let list: ntk_notification_list_fn = { _, _, _, _ in fatalError("a completion came") }
        let launch: ntk_notification_launch_fn = { _, _, _, _ in fatalError("a completion came") }
        let interaction: ntk_notification_interaction_fn = { _, _ in fatalError("an event came") }
        let settings: ntk_notification_settings_request_fn = { _, _ in fatalError("an event came") }
        let calls: [(String, (UnsafeMutableRawPointer?, ntk_release_fn?) -> ntk_notification_error)] = [
            ("request_permission", { ntk_notification_request_permission_async(0, bool, $0, $1) }),
            ("request_permission NULL callback", { ntk_notification_request_permission_async(0, nil, $0, $1) }),
            ("get_authorization_status", { ntk_notification_get_authorization_status_async(status, $0, $1) }),
            ("has_permission", { ntk_notification_has_permission_async(bool, $0, $1) }),
            ("open_settings", { ntk_notification_open_settings_async(done, $0, $1) }),
            ("show", { ntk_notification_show_async(nil, nil, done, $0, $1) }),
            ("update", { ntk_notification_update_async("n1", nil, nil, done, $0, $1) }),
            ("schedule", { ntk_notification_schedule_async(nil, nil, done, $0, $1) }),
            ("cancel_scheduled", { ntk_notification_cancel_scheduled_async("n1", done, $0, $1) }),
            ("cancel_all_scheduled", { ntk_notification_cancel_all_scheduled_async(done, $0, $1) }),
            ("get_scheduled", { ntk_notification_get_scheduled_async(list, $0, $1) }),
            ("get_delivered", { ntk_notification_get_delivered_async(list, $0, $1) }),
            ("remove_delivered", { ntk_notification_remove_delivered_async("n1", done, $0, $1) }),
            ("remove_all_delivered", { ntk_notification_remove_all_delivered_async(done, $0, $1) }),
            ("register_category", { ntk_notification_register_category_async(nil, done, $0, $1) }),
            ("remove_category", { ntk_notification_remove_category_async("c", done, $0, $1) }),
            ("set_badge_count", { ntk_notification_set_badge_count_async(1, done, $0, $1) }),
            ("get_launch_response", { ntk_notification_get_launch_response_async(launch, $0, $1) }),
        ]
        for (name, call) in calls {
            let releases = Releases()
            XCTAssertEqual(call(releases.userData, Releases.release), notSupported, name)
            XCTAssertEqual(releases.count.load(ordering: .relaxed), 1, name)
        }
        for (name, add) in [("interaction", { (out: UnsafeMutablePointer<OpaquePointer?>, userData: UnsafeMutableRawPointer?) in
                                 ntk_notification_add_interaction_listener(interaction, userData, Releases.release, out) }),
                            ("settings", { (out: UnsafeMutablePointer<OpaquePointer?>, userData: UnsafeMutableRawPointer?) in
                                 ntk_notification_add_settings_request_listener(settings, userData, Releases.release, out) })] {
            let releases = Releases()
            var out: OpaquePointer? = OpaquePointer(bitPattern: 8)
            XCTAssertEqual(add(&out, releases.userData), notSupported, name)
            XCTAssertNil(out, name)
            XCTAssertEqual(releases.count.load(ordering: .relaxed), 1, name)
        }
        RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.2))
    }

    /// The readers, the `_free` functions and the removal touch no notification center: NULL reads as nothing.
    func testTheReadersWorkWithoutABundle() {
        var size = 9
        XCTAssertEqual(ntk_notification_list_count(nil), 0)
        XCTAssertNil(ntk_notification_list_identifier_at(nil, 0, &size))
        XCTAssertEqual(size, 0)
        XCTAssertEqual(ntk_notification_list_date_millis_at(nil, 0), -1)
        XCTAssertNil(ntk_notification_interaction_notification_id(nil, nil))
        XCTAssertEqual(ntk_notification_interaction_is_launch(nil), 0)
        XCTAssertNil(ntk_notification_settings_request_notification_id(nil, nil))
        ntk_notification_list_free(nil)
        ntk_notification_interaction_free(nil)
        ntk_notification_settings_request_free(nil)
        ntk_notification_listener_remove(nil)
    }

    func testCommonFunctionsWork() {
        XCTAssertEqual(ntk_version(), UInt32(NTK_VERSION))
        XCTAssertEqual(ntk_last_system_code(), 0)
        XCTAssertNil(ntk_string_data(nil))
        XCTAssertEqual(ntk_string_size(nil), 0)
        ntk_string_free(nil)
    }
}

/// The releases of one call: `user_data` is this object, unretained (the test keeps it).
private final class Releases: Sendable {
    let count = Atomic<Int>(0)

    var userData: UnsafeMutableRawPointer { Unmanaged.passUnretained(self).toOpaque() }

    static let release: ntk_release_fn = { userData in
        guard let userData else { return }
        Unmanaged<Releases>.fromOpaque(userData).takeUnretainedValue().count.add(1, ordering: .relaxed)
    }
}

/// What another thread returned. `Sendable` without `@unchecked`: an `Atomic`.
private final class ResultHolder: Sendable {
    let value = Atomic<Int32>(-1)
}
