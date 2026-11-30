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
/// reach the notification center return NOT_SUPPORTED and the process does not stop (the install, and the
/// content builder's `_create` from TB-5). TB-6 adds the rest of the table of 6.3; Common.h works as anywhere.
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

    func testCommonFunctionsWork() {
        XCTAssertEqual(ntk_version(), UInt32(NTK_VERSION))
        XCTAssertEqual(ntk_last_system_code(), 0)
        XCTAssertNil(ntk_string_data(nil))
        XCTAssertEqual(ntk_string_size(nil), 0)
        ntk_string_free(nil)
    }
}

/// What another thread returned. `Sendable` without `@unchecked`: an `Atomic`.
private final class ResultHolder: Sendable {
    let value = Atomic<Int32>(-1)
}
