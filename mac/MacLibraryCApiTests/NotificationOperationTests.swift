//
//  NotificationOperationTests.swift
//  MacLibraryCApiTests
//

import Foundation
@testable import MacLibrary
import UserNotifications
import XCTest
@testable import MacLibraryCApi

/// The operations of Notification.h (OP-22 to OP-37) through C (C ABI design part 2, 6.3, 11.2, 12.1: 入口の検査, 完了,
/// 権限の事前の確かめ (MP2-13), the table of 11.2, system_code). **Nothing here reaches the notification center**: the
/// receiver's calls of the manager are replaced in `setUp` by a fake, and by a closed one (`FakeNotifications.failing`)
/// after each test. What needs the center is in the UI tests (12.2).
@MainActor
final class NotificationOperationTests: VMGatedTestCase {
    private var fake: FakeNotifications!
    private var inputs: CInputs!
    private var builders: [OpaquePointer] = []

    override func setUp() async throws {
        fake = FakeNotifications()
        inputs = CInputs()
        NotificationReceiver.use(fake.operations())
    }

    /// `settleMainAsync` runs what the test queued on the main queue before the fake is closed.
    override func tearDown() async throws {
        await settleMainAsync()
        NotificationReceiver.use(FakeNotifications.failing)
        builders.forEach { ntk_notification_content_free($0) }
        builders = []
        inputs.free()
    }

    // MARK: - Helpers

    private func builder(id: String = "n1", title: String = "Title", file: StaticString = #filePath, line: UInt = #line) -> OpaquePointer? {
        var out: OpaquePointer?
        XCTAssertEqual(ntk_notification_content_create(id, title, &out), notificationNone, file: file, line: line)
        if let out { builders.append(out) }
        return out
    }

    private func trigger(kind: Int, seconds: Double = 0, repeats: Bool = false) -> UnsafePointer<ntk_notification_trigger> {
        var value = ntk_notification_trigger()
        value.struct_size = UInt32(MemoryLayout<ntk_notification_trigger>.size)
        value.kind = ntk_notification_trigger_kind(kind)
        value.seconds = seconds
        value.repeats = repeats ? 1 : 0
        return inputs.one(value)
    }

    private var fiveSeconds: UnsafePointer<ntk_notification_trigger> {
        trigger(kind: Int(NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL), seconds: 5)
    }

    /// Accepted: NONE, nothing inside the call, then the completion once on the main thread and the release once after
    /// it. The probe's lines, the release last.
    private func completed(file: StaticString = #filePath, line: UInt = #line,
                           _ call: (ClipboardProbe) -> ntk_notification_error) -> [String] {
        let probe = ClipboardProbe()
        XCTAssertEqual(call(probe), notificationNone, "rejected at the entry", file: file, line: line)
        XCTAssertEqual(probe.calls, [], "something ran inside the call", file: file, line: line)
        runMainUntil({ probe.releases.count == 1 }, file: file, line: line)
        settleMain()
        XCTAssertEqual(probe.releases, [true], "one release, on the main thread", file: file, line: line)
        XCTAssertEqual(probe.calls.count, 2, "one completion, then the release: \(probe.calls)", file: file, line: line)
        XCTAssertEqual(probe.calls.last, "release", file: file, line: line)
        return probe.calls
    }

    /// The first line of `completed`.
    private func completion(file: StaticString = #filePath, line: UInt = #line,
                            _ call: (ClipboardProbe) -> ntk_notification_error) -> String {
        completed(file: file, line: line, call).first ?? "none"
    }

    /// Rejected: `expected`, the release on this thread before the return, and nothing ever after.
    private func rejected(_ expected: ntk_notification_error, _ name: String, file: StaticString = #filePath, line: UInt = #line,
                          _ call: (ClipboardProbe) -> ntk_notification_error) {
        let probe = ClipboardProbe()
        XCTAssertEqual(call(probe), expected, name, file: file, line: line)
        XCTAssertEqual(probe.calls, ["release"], name, file: file, line: line)
        XCTAssertEqual(probe.releases, [true], name, file: file, line: line)
        settleMain()
        XCTAssertEqual(probe.calls, ["release"], "\(name): something came after the rejection", file: file, line: line)
    }

    private func done(_ error: Int) -> String {
        "done error=\(error) system=0"
    }

    // MARK: - 入口の検査

    /// A NULL callback is INVALID_PARAMETER for every operation, with the release before the return.
    func testEveryOperationRejectsANullCallback() {
        let content = builder()
        let calls: [(String, (ClipboardProbe) -> ntk_notification_error)] = [
            ("request_permission", { ntk_notification_request_permission_async(0, nil, $0.userData, probeRelease) }),
            ("get_authorization_status", { ntk_notification_get_authorization_status_async(nil, $0.userData, probeRelease) }),
            ("has_permission", { ntk_notification_has_permission_async(nil, $0.userData, probeRelease) }),
            ("open_settings", { ntk_notification_open_settings_async(nil, $0.userData, probeRelease) }),
            ("show", { ntk_notification_show_async(content, nil, nil, $0.userData, probeRelease) }),
            ("update", { ntk_notification_update_async("n1", content, nil, nil, $0.userData, probeRelease) }),
            ("schedule", { ntk_notification_schedule_async(content, self.fiveSeconds, nil, $0.userData, probeRelease) }),
            ("cancel_scheduled", { ntk_notification_cancel_scheduled_async("n1", nil, $0.userData, probeRelease) }),
            ("cancel_all_scheduled", { ntk_notification_cancel_all_scheduled_async(nil, $0.userData, probeRelease) }),
            ("get_scheduled", { ntk_notification_get_scheduled_async(nil, $0.userData, probeRelease) }),
            ("get_delivered", { ntk_notification_get_delivered_async(nil, $0.userData, probeRelease) }),
            ("remove_delivered", { ntk_notification_remove_delivered_async("n1", nil, $0.userData, probeRelease) }),
            ("remove_all_delivered", { ntk_notification_remove_all_delivered_async(nil, $0.userData, probeRelease) }),
            ("remove_category", { ntk_notification_remove_category_async("c", nil, $0.userData, probeRelease) }),
            ("set_badge_count", { ntk_notification_set_badge_count_async(1, nil, $0.userData, probeRelease) }),
        ]
        for (name, call) in calls {
            rejected(notificationInvalid, name, call)
        }
        XCTAssertEqual(fake.calls, [])
    }

    /// The entry's checks of the inputs (6.3; AP-19): each is INVALID_PARAMETER at the entry, and nothing reaches the
    /// library. A NULL `release` is allowed.
    func testTheEntryRejectsItsInputs() {
        let content = builder()
        let other = Handle.makeString("not a content")
        defer { ntk_string_free(other) }
        let immediate = trigger(kind: Int(NTK_NOTIFICATION_TRIGGER_IMMEDIATE))
        // 0 is TIME_INTERVAL, as on iOS: a zero-filled trigger is an interval of 0 seconds (2026-12-01).
        let zeroFilled = trigger(kind: 0)
        let nan = trigger(kind: Int(NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL), seconds: .nan)
        let shortRepeat = trigger(kind: Int(NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL), seconds: 59.9, repeats: true)
        let longId = String(repeating: "c", count: 65)
        let calls: [(String, (ClipboardProbe) -> ntk_notification_error)] = [
            ("show NULL content", { ntk_notification_show_async(nil, nil, probeNotificationDone, $0.userData, probeRelease) }),
            ("show another handle", { ntk_notification_show_async(other, nil, probeNotificationDone, $0.userData, probeRelease) }),
            ("show NaN", { ntk_notification_show_async(content, nan, probeNotificationDone, $0.userData, probeRelease) }),
            ("show a repeat below 60 s", { ntk_notification_show_async(content, shortRepeat, probeNotificationDone, $0.userData, probeRelease) }),
            ("show zero-filled trigger", { ntk_notification_show_async(content, zeroFilled, probeNotificationDone, $0.userData, probeRelease) }),
            ("update zero-filled trigger", {
                ntk_notification_update_async("n1", content, zeroFilled, probeNotificationDone, $0.userData, probeRelease)
            }),
            ("update NULL identifier", { ntk_notification_update_async(nil, content, nil, probeNotificationDone, $0.userData, probeRelease) }),
            ("update empty identifier", { ntk_notification_update_async("", content, nil, probeNotificationDone, $0.userData, probeRelease) }),
            ("update NULL content", { ntk_notification_update_async("n1", nil, nil, probeNotificationDone, $0.userData, probeRelease) }),
            ("schedule NULL trigger", { ntk_notification_schedule_async(content, nil, probeNotificationDone, $0.userData, probeRelease) }),
            ("schedule IMMEDIATE", { ntk_notification_schedule_async(content, immediate, probeNotificationDone, $0.userData, probeRelease) }),
            ("schedule zero-filled trigger", {
                ntk_notification_schedule_async(content, zeroFilled, probeNotificationDone, $0.userData, probeRelease)
            }),
            ("cancel_scheduled NULL", { ntk_notification_cancel_scheduled_async(nil, probeNotificationDone, $0.userData, probeRelease) }),
            ("remove_delivered NULL", { ntk_notification_remove_delivered_async(nil, probeNotificationDone, $0.userData, probeRelease) }),
            ("register_category NULL", { ntk_notification_register_category_async(nil, probeNotificationDone, $0.userData, probeRelease) }),
            ("remove_category NULL", { ntk_notification_remove_category_async(nil, probeNotificationDone, $0.userData, probeRelease) }),
            // A limit of macOS, kept on purpose (part 2, 16 章: the input limits that differ from iOS).
            ("remove_category 65", { ntk_notification_remove_category_async(longId, probeNotificationDone, $0.userData, probeRelease) }),
            ("set_badge_count -1", { ntk_notification_set_badge_count_async(-1, probeNotificationDone, $0.userData, probeRelease) }),
            ("request_permission unknown bit", {
                ntk_notification_request_permission_async(1 << 5, probeNotificationBool, $0.userData, probeRelease)
            }),
        ]
        for (name, call) in calls {
            rejected(notificationInvalid, name, call)
        }
        XCTAssertEqual(ntk_notification_show_async(nil, nil, probeNotificationDone, nil, nil), notificationInvalid, "NULL release")
        settleMain()
        XCTAssertEqual(fake.calls, [])
    }

    /// The content is copied at the entry: changing and freeing the builder right after the call changes nothing.
    func testTheContentIsCopiedAtTheEntry() throws {
        var out: OpaquePointer?
        XCTAssertEqual(ntk_notification_content_create("n7", "Title", &out), notificationNone)
        let content = try XCTUnwrap(out)
        XCTAssertEqual(ntk_notification_content_set_body(content, "Body"), notificationNone)
        XCTAssertEqual(ntk_notification_content_add_user_info(content, "k", "v"), notificationNone)
        XCTAssertEqual(ntk_notification_content_set_badge(content, 2), notificationNone)
        let line = completion {
            let error = ntk_notification_show_async(content, self.fiveSeconds, probeNotificationDone, $0.userData, probeRelease)
            XCTAssertEqual(ntk_notification_content_set_body(content, "Changed"), notificationNone)
            ntk_notification_content_free(content)
            return error
        }
        XCTAssertEqual(line, done(0))
        XCTAssertEqual(fake.calls, ["status", "show n7 interval 5.0 repeats=false"])
        XCTAssertEqual(fake.contents, [NotificationContentValue(id: "n7", title: "Title", body: "Body", userInfo: ["k": "v"], badge: 2)])
    }

    // MARK: - 権限の事前の確かめ (MP2-13)

    private func addCalls() -> [(String, String, (ClipboardProbe) -> ntk_notification_error)] {
        let content = builder()
        let interval = fiveSeconds
        return [
            ("show", "show n1 immediate", { ntk_notification_show_async(content, nil, probeNotificationDone, $0.userData, probeRelease) }),
            // The notification of the identifier, as on iOS: the content's id is not used (AP-5, 2026-12-01).
            ("update", "update old old immediate", {
                ntk_notification_update_async("old", content, nil, probeNotificationDone, $0.userData, probeRelease)
            }),
            ("schedule", "schedule n1 interval 5.0 repeats=false", {
                ntk_notification_schedule_async(content, interval, probeNotificationDone, $0.userData, probeRelease)
            }),
        ]
    }

    /// `notDetermined`, `denied` and `unsupported`: the library's add is never called (an `update` leaves what it
    /// would replace) and the completion is PERMISSION_DENIED once, the release once.
    func testWithoutPermissionTheAddIsNotCalled() {
        for status in [NotificationAuthorizationStatus.notDetermined, .denied, .unsupported] {
            for (name, _, call) in addCalls() {
                fake = FakeNotifications()
                fake.status = .success(status)
                NotificationReceiver.use(fake.operations())
                XCTAssertEqual(completion(call), done(Int(NTK_NOTIFICATION_ERROR_PERMISSION_DENIED)), "\(name) \(status)")
                XCTAssertEqual(fake.calls, ["status"], "\(name) \(status)")
            }
        }
    }

    /// `authorized` and `provisional`: the status, then the library's add, with the copy and the trigger.
    func testWithPermissionTheAddIsCalled() {
        for status in [NotificationAuthorizationStatus.authorized, .provisional] {
            for (name, expected, call) in addCalls() {
                fake = FakeNotifications()
                fake.status = .success(status)
                NotificationReceiver.use(fake.operations())
                XCTAssertEqual(completion(call), done(0), "\(name) \(status)")
                XCTAssertEqual(fake.calls, ["status", expected], "\(name) \(status)")
            }
        }
    }

    /// The status cannot be read: its error (11.2), and no add.
    func testAStatusThatCannotBeReadStopsTheAdd() {
        fake.status = .failure(.unavailableInProcess)
        for (name, _, call) in addCalls() {
            XCTAssertEqual(completion(call), done(Int(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED)), name)
        }
        XCTAssertEqual(fake.calls, ["status", "status", "status"])
    }

    /// What the library's add reports (AP-19: the library's own checks come back as the completion).
    func testTheAddsFailureIsItsError() {
        for (failure, expected) in [(NotificationDomainError.invalidContent(reason: "x"), NTK_NOTIFICATION_ERROR_INVALID_PARAMETER),
                                    (.addFailed(underlying: FailureDetail(domain: "d", code: 1)), NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED),
                                    (.invalidUserInfo, NTK_NOTIFICATION_ERROR_INVALID_PARAMETER)] {
            fake.result = .failure(failure)
            for (name, _, call) in addCalls() {
                XCTAssertEqual(completion(call), done(Int(expected)), "\(name) \(failure.errorCode)")
            }
        }
    }

    // MARK: - The permission and the settings

    func testThePermissionRequest() {
        fake.answer = .success(true)
        XCTAssertEqual(completion { ntk_notification_request_permission_async(0, probeNotificationBool, $0.userData, probeRelease) },
                       "bool error=0 system=0 value=1")
        fake.answer = .success(false)
        let bits = UInt32(NTK_NOTIFICATION_PERMISSION_ALERT) | UInt32(NTK_NOTIFICATION_PERMISSION_PROVISIONAL)
            | UInt32(NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS)
        XCTAssertEqual(completion { ntk_notification_request_permission_async(bits, probeNotificationBool, $0.userData, probeRelease) },
                       "bool error=0 system=0 value=0", "a denial is NONE with 0")
        fake.answer = .failure(.permissionRequestFailed(underlying: FailureDetail(domain: "d", code: 1)))
        XCTAssertEqual(completion { ntk_notification_request_permission_async(0, probeNotificationBool, $0.userData, probeRelease) },
                       "bool error=\(NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED) system=0 value=0")
        let defaults = UNAuthorizationOptions([.alert, .sound, .badge]).rawValue
        let asked = UNAuthorizationOptions([.alert, .provisional, .providesAppNotificationSettings]).rawValue
        XCTAssertEqual(fake.calls, ["requestPermission \(defaults)", "requestPermission \(asked)", "requestPermission \(defaults)"])
    }

    /// The header's bits are mapped one by one; 0 is alert, sound and badge; an unknown bit is refused.
    func testThePermissionBits() throws {
        XCTAssertEqual(try NotificationMapping.permissionOptions(0), [.alert, .sound, .badge])
        XCTAssertEqual(try NotificationMapping.permissionOptions(UInt32(NTK_NOTIFICATION_PERMISSION_SOUND)), [.sound])
        XCTAssertEqual(try NotificationMapping.permissionOptions(UInt32(NTK_NOTIFICATION_PERMISSION_BADGE)), [.badge])
        XCTAssertEqual(try NotificationMapping.permissionOptions(0x1f), [.alert, .sound, .badge, .provisional, .providesAppNotificationSettings])
        for bit in [UInt32(1) << 5, 1 << 31] {
            XCTAssertThrowsError(try NotificationMapping.permissionOptions(bit))
        }
    }

    func testTheStatus() {
        // 4 and 5 are iOS's EPHEMERAL and UNKNOWN: UNSUPPORTED takes a value of its own (2026-12-01), in a signed type.
        XCTAssertEqual(NTK_NOTIFICATION_STATUS_UNSUPPORTED, 6)
        XCTAssertEqual(ntk_notification_authorization_status(-1), -1)
        let rows: [(NotificationAuthorizationStatus, Int)] = [(.notDetermined, Int(NTK_NOTIFICATION_STATUS_NOT_DETERMINED)),
                                                              (.denied, Int(NTK_NOTIFICATION_STATUS_DENIED)),
                                                              (.authorized, Int(NTK_NOTIFICATION_STATUS_AUTHORIZED)),
                                                              (.provisional, Int(NTK_NOTIFICATION_STATUS_PROVISIONAL)),
                                                              (.unsupported, Int(NTK_NOTIFICATION_STATUS_UNSUPPORTED))]
        for (status, value) in rows {
            fake.status = .success(status)
            XCTAssertEqual(completion { ntk_notification_get_authorization_status_async(probeNotificationStatus, $0.userData, probeRelease) },
                           "status error=0 system=0 status=\(value)")
        }
        fake.status = .failure(.unsupportedOS(minimum: "15.0"))
        XCTAssertEqual(completion { ntk_notification_get_authorization_status_async(probeNotificationStatus, $0.userData, probeRelease) },
                       "status error=\(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED) system=0 status=0")
    }

    func testHasPermissionAndTheSettings() {
        fake.answer = .success(true)
        XCTAssertEqual(completion { ntk_notification_has_permission_async(probeNotificationBool, $0.userData, probeRelease) },
                       "bool error=0 system=0 value=1")
        fake.answer = .success(false)
        XCTAssertEqual(completion { ntk_notification_has_permission_async(probeNotificationBool, $0.userData, probeRelease) },
                       "bool error=0 system=0 value=0")
        XCTAssertEqual(completion { ntk_notification_open_settings_async(probeNotificationDone, $0.userData, probeRelease) }, done(0))
        fake.result = .failure(.openSettingsFailed(underlying: FailureDetail(domain: "d", code: 1)))
        XCTAssertEqual(completion { ntk_notification_open_settings_async(probeNotificationDone, $0.userData, probeRelease) },
                       done(Int(NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED)))
        XCTAssertEqual(fake.calls, ["hasPermission", "hasPermission", "openSettings", "openSettings"])
    }

    // MARK: - Removals, lists, categories and the badge

    /// The removals reach the library with their identifier ("" too) and complete after it (MP2-10).
    func testTheRemovals() {
        XCTAssertEqual(completion { ntk_notification_cancel_scheduled_async("s1", probeNotificationDone, $0.userData, probeRelease) }, done(0))
        XCTAssertEqual(completion { ntk_notification_cancel_all_scheduled_async(probeNotificationDone, $0.userData, probeRelease) }, done(0))
        XCTAssertEqual(completion { ntk_notification_remove_delivered_async("", probeNotificationDone, $0.userData, probeRelease) }, done(0))
        XCTAssertEqual(completion { ntk_notification_remove_all_delivered_async(probeNotificationDone, $0.userData, probeRelease) }, done(0))
        XCTAssertEqual(fake.calls, ["cancelScheduled s1", "cancelAllScheduled", "removeDelivered ", "removeAllDelivered"])
        fake.result = .failure(.unavailableInProcess)
        XCTAssertEqual(completion { ntk_notification_cancel_all_scheduled_async(probeNotificationDone, $0.userData, probeRelease) },
                       done(Int(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED)))
    }

    /// The lists through C: identifier, title, body (NULL for none), and the date (0 for a scheduled one, as on iOS).
    func testTheLists() {
        fake.scheduled = .success([NotificationListEntry(identifier: "s1", title: "Later", body: nil, dateMillis: 0)])
        fake.delivered = .success([NotificationListEntry(identifier: "d1", title: "Now", body: "Body", dateMillis: 1_700_000_000_123),
                                   NotificationListEntry(identifier: "d2", title: "Ünïcode ✓", body: "", dateMillis: 0)])
        XCTAssertEqual(completion { ntk_notification_get_scheduled_async(probeNotificationList, $0.userData, probeRelease) },
                       "list error=0 system=0 items=s1|Later|nil|0")
        XCTAssertEqual(completion { ntk_notification_get_delivered_async(probeNotificationList, $0.userData, probeRelease) },
                       "list error=0 system=0 items=d1|Now|Body|1700000000123;d2|Ünïcode ✓||0")
        fake.delivered = .success([])
        XCTAssertEqual(completion { ntk_notification_get_delivered_async(probeNotificationList, $0.userData, probeRelease) },
                       "list error=0 system=0 items=")
        fake.scheduled = .failure(.unavailableInProcess)
        XCTAssertEqual(completion { ntk_notification_get_scheduled_async(probeNotificationList, $0.userData, probeRelease) },
                       "list error=\(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED) system=0 items=nil")
    }

    /// The library's lists as the C list holds them: a scheduled one has no date, a delivered one its milliseconds.
    func testTheListEntriesOfTheLibrary() {
        let scheduled = NotificationMapping.entries(of: [ScheduledNotification(identifier: "s", title: "T", body: nil, trigger: .immediate)])
        XCTAssertEqual(scheduled, [NotificationListEntry(identifier: "s", title: "T", body: nil, dateMillis: 0)])
        let delivered = NotificationMapping.entries(of: [ActiveNotification(identifier: "d", title: "T", body: "B",
                                                                            date: Date(timeIntervalSince1970: 1.5))])
        XCTAssertEqual(delivered, [NotificationListEntry(identifier: "d", title: "T", body: "B", dateMillis: 1500)])
        // As on iOS (AP-5, 2026-12-01): before 1970 is negative, and what Int64 cannot hold is 0.
        XCTAssertEqual(NotificationMapping.millis(of: Date(timeIntervalSince1970: -1)), -1000)
        XCTAssertEqual(NotificationMapping.millis(of: Date(timeIntervalSince1970: 1e300)), 0)
        XCTAssertEqual(NotificationMapping.millis(of: .distantFuture), 64_092_211_200_000)
    }

    /// NULL, another handle and an index out of range read as nothing.
    func testTheListReadersOfNothing() {
        let list = NotificationHandles.makeList([NotificationListEntry(identifier: "a", title: "b", body: "c", dateMillis: 5)])
        let other = Handle.makeString("another type")
        defer {
            ntk_notification_list_free(list)
            ntk_string_free(other)
        }
        XCTAssertEqual(describeList(list), "a|b|c|5")
        for (handle, index) in [(nil, 0), (other, 0), (list, 1), (list, -1)] as [(OpaquePointer?, Int)] {
            if handle != list {
                XCTAssertEqual(ntk_notification_list_count(handle), 0)
            }
            XCTAssertEqual(notificationText { ntk_notification_list_identifier_at(handle, index, $0) }, "nil")
            XCTAssertEqual(notificationText { ntk_notification_list_title_at(handle, index, $0) }, "nil")
            XCTAssertEqual(notificationText { ntk_notification_list_body_at(handle, index, $0) }, "nil")
            XCTAssertEqual(ntk_notification_list_date_millis_at(handle, index), 0)
        }
        ntk_notification_list_free(nil)
    }

    func testCategories() {
        var action = ntk_notification_action()
        action.struct_size = UInt32(MemoryLayout<ntk_notification_action>.size)
        action.id = inputs.text("reply")
        action.title = inputs.text("Reply")
        action.is_text_input = 1
        action.text_input_placeholder = inputs.text("Say")
        var category = ntk_notification_category()
        category.struct_size = UInt32(MemoryLayout<ntk_notification_category>.size)
        category.id = inputs.text("cat")
        category.actions = inputs.one(action)
        category.action_count = 1
        let pointer = inputs.one(category)
        XCTAssertEqual(completion { ntk_notification_register_category_async(pointer, probeNotificationDone, $0.userData, probeRelease) }, done(0))
        XCTAssertEqual(fake.categories.first?.actions.first?.textInputPlaceholder, "Say")
        XCTAssertEqual(completion { ntk_notification_remove_category_async("cat", probeNotificationDone, $0.userData, probeRelease) }, done(0))
        // The read-back did not show the change (MP2-16 (4), MP2-23): STORAGE_FAILED.
        fake.result = .failure(.invalidCategory(reason: NotificationCategoryQueue.notReadBackReason))
        XCTAssertEqual(completion { ntk_notification_register_category_async(pointer, probeNotificationDone, $0.userData, probeRelease) },
                       done(Int(NTK_NOTIFICATION_ERROR_STORAGE_FAILED)))
        XCTAssertEqual(completion { ntk_notification_remove_category_async("cat", probeNotificationDone, $0.userData, probeRelease) },
                       done(Int(NTK_NOTIFICATION_ERROR_STORAGE_FAILED)))
        // The library's check (before anything is written) is INVALID_PARAMETER, also in these completions.
        fake.result = .failure(.invalidCategory(reason: "id must be 1-64 characters"))
        XCTAssertEqual(completion { ntk_notification_register_category_async(pointer, probeNotificationDone, $0.userData, probeRelease) },
                       done(Int(NTK_NOTIFICATION_ERROR_INVALID_PARAMETER)))
        XCTAssertEqual(completion { ntk_notification_remove_category_async("cat", probeNotificationDone, $0.userData, probeRelease) },
                       done(Int(NTK_NOTIFICATION_ERROR_INVALID_PARAMETER)))
        XCTAssertEqual(fake.calls, ["registerCategory cat 1", "removeCategory cat", "registerCategory cat 1", "removeCategory cat",
                                    "registerCategory cat 1", "removeCategory cat"])
    }

    /// "" removes nothing and completes with NONE, without reaching the library (as on iOS; AP-5, 2026-12-01). Above
    /// 64 characters is still INVALID_PARAMETER at the entry.
    func testRemovingTheEmptyCategoryIsNone() {
        fake.result = .failure(.invalidCategory(reason: "id must be 1-64 characters"))
        XCTAssertEqual(completion { ntk_notification_remove_category_async("", probeNotificationDone, $0.userData, probeRelease) }, done(0))
        XCTAssertEqual(fake.calls, [])
    }

    /// The update replaces the notification of its identifier: the content goes to the library with that id.
    func testTheUpdateGivesTheContentItsIdentifier() {
        fake.status = .success(.authorized)
        var out: OpaquePointer?
        XCTAssertEqual(ntk_notification_content_create("content-id", "Title", &out), notificationNone)
        let content = out
        defer { ntk_notification_content_free(content) }
        XCTAssertEqual(completion { ntk_notification_update_async("target", content, nil, probeNotificationDone, $0.userData, probeRelease) },
                       done(0))
        XCTAssertEqual(fake.calls, ["status", "update target target immediate"])
        XCTAssertEqual(fake.contents.map(\.id), ["target"])
    }

    /// The entry refuses every category the library's check refuses (64 characters, as the library counts them, pass
    /// both; 65 neither), so the check's INVALID_PARAMETER comes at the entry, as AP-19 asks, and not in a completion.
    func testTheCategoryEntryRefusesWhatTheLibraryRefuses() throws {
        let edge = String(repeating: "é", count: 64)
        XCTAssertEqual(try NotificationMapping.categoryIdentifier(inputs.text(edge)), edge)
        XCTAssertThrowsError(try NotificationMapping.categoryIdentifier(inputs.text(edge + "e")))
        XCTAssertThrowsError(try NotificationMapping.categoryIdentifier(inputs.text("")))
    }

    func testTheBadge() {
        XCTAssertEqual(completion { ntk_notification_set_badge_count_async(0, probeNotificationDone, $0.userData, probeRelease) }, done(0))
        XCTAssertEqual(completion { ntk_notification_set_badge_count_async(7, probeNotificationDone, $0.userData, probeRelease) }, done(0))
        fake.result = .failure(.setBadgeFailed(underlying: FailureDetail(domain: "d", code: 1)))
        XCTAssertEqual(completion { ntk_notification_set_badge_count_async(1, probeNotificationDone, $0.userData, probeRelease) },
                       done(Int(NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED)))
        XCTAssertEqual(fake.calls, ["setBadgeCount 0", "setBadgeCount 7", "setBadgeCount 1"])
    }

    // MARK: - 11.2, system_code, threads

    /// Every row of 11.2, from the case.
    func testTheTableOfErrors() {
        let detail = FailureDetail(domain: "d", code: 1)
        let rows: [(NotificationDomainError, Int)] = [
            (.unsupportedOS(minimum: "15.0"), 3), (.permissionDenied, 10), (.permissionRequestFailed(underlying: detail), 20),
            (.delegateNotInstalled, 2), (.unavailableInProcess, 3), (.notForeground, 8), (.invalidContent(reason: ""), 1),
            (.invalidTrigger(reason: ""), 1), (.invalidCategory(reason: ""), 1), (.invalidUserInfo, 1),
            (.addFailed(underlying: detail), 18), (.setBadgeFailed(underlying: detail), 19), (.openSettingsFailed(underlying: detail), 15),
        ]
        for (failure, expected) in rows {
            XCTAssertEqual(NotificationMapping.error(for: failure), ntk_notification_error(expected), "\(failure.errorCode)")
        }
        // The second row of invalidCategory (MP2-16 (4), MP2-23): written but not read back.
        XCTAssertEqual(NotificationMapping.error(for: NotificationDomainError.invalidCategory(reason: NotificationCategoryQueue.notReadBackReason)), 13)
        XCTAssertEqual(NotificationMapping.error(for: CocoaError(.fileNoSuchFile) as any Error), ntk_notification_error(NTK_NOTIFICATION_ERROR_UNKNOWN))
        XCTAssertEqual(NotificationMapping.error(for: NotificationDomainError.addFailed(underlying: detail) as any Error), 18)
    }

    /// D-13: always 0, after a failure too.
    func testTheSystemCodeIsZero() {
        fake.result = .failure(.addFailed(underlying: FailureDetail(domain: "d", code: 77)))
        XCTAssertEqual(completion { ntk_notification_show_async(self.builder(), nil, probeNotificationDone, $0.userData, probeRelease) },
                       done(Int(NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED)))
        XCTAssertEqual(ntk_last_system_code(), 0)
    }

    /// Called on another thread while the main thread waits for it: it returns at once, and the completion comes later
    /// on the main thread (part 1, 1.3).
    func testAnotherThreadDoesNotWaitForTheMainThread() throws {
        let content = try XCTUnwrap(builder())
        let probe = ClipboardProbe()
        let handle = UInt(bitPattern: content)
        let userData = UInt(bitPattern: probe.userData)
        let error = onAnotherThread {
            ntk_notification_show_async(OpaquePointer(bitPattern: handle), nil, probeNotificationDone,
                                        UnsafeMutableRawPointer(bitPattern: userData), probeRelease)
        }
        XCTAssertEqual(error, notificationNone)
        XCTAssertEqual(probe.calls, [])
        runMainUntil { probe.releases.count == 1 }
        XCTAssertEqual(probe.calls, [done(0), "release"])
        XCTAssertEqual(fake.calls, ["status", "show n1 immediate"])
    }
}
