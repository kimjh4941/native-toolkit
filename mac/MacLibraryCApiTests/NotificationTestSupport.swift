//
//  NotificationTestSupport.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

// The C callbacks of Notification.h, one per callback type, over `ClipboardProbe` (its lines, its releases, and its
// count of what comes after a release). A closure with no capture is a C function. Every handle is read through C and
// freed inside the callback, so a handle shared between two calls would be read after it was freed (ASan).

let notificationNone = ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
let notificationInvalid = ntk_notification_error(NTK_NOTIFICATION_ERROR_INVALID_PARAMETER)
let notificationNotInitialized = ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_INITIALIZED)
let notificationNotSupported = ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED)
let notificationPermissionDenied = ntk_notification_error(NTK_NOTIFICATION_ERROR_PERMISSION_DENIED)

/// A C string of a reader, checked against its `out_size`: NULL reads as "nil" and must say 0.
func notificationText(_ read: (UnsafeMutablePointer<Int>) -> UnsafePointer<CChar>?) -> String {
    var size = -7
    guard let pointer = read(&size) else {
        precondition(size == 0, "out_size is not 0 for NULL")
        return "nil"
    }
    let text = String(cString: pointer)
    precondition(size == text.utf8.count, "out_size is not the length")
    return text
}

/// An interaction in one line, read through C.
func describeInteraction(_ interaction: OpaquePointer?) -> String {
    let id = notificationText { ntk_notification_interaction_notification_id(interaction, $0) }
    let action = notificationText { ntk_notification_interaction_action_id(interaction, $0) }
    let text = notificationText { ntk_notification_interaction_user_text(interaction, $0) }
    let json = notificationText { ntk_notification_interaction_user_info_json(interaction, $0) }
    return "id=\(id) action=\(action) text=\(text) json=\(json) launch=\(ntk_notification_interaction_is_launch(interaction))"
}

/// A list in one line, read through C: `id|title|body|date` per notification, joined with `;`.
func describeList(_ list: OpaquePointer?) -> String {
    (0..<ntk_notification_list_count(list)).map { index in
        let id = notificationText { ntk_notification_list_identifier_at(list, index, $0) }
        let title = notificationText { ntk_notification_list_title_at(list, index, $0) }
        let body = notificationText { ntk_notification_list_body_at(list, index, $0) }
        return "\(id)|\(title)|\(body)|\(ntk_notification_list_date_millis_at(list, index))"
    }.joined(separator: ";")
}

let probeNotificationDone: ntk_notification_done_fn = { userData, error, systemCode in
    ClipboardProbe.from(userData)?.record("done error=\(error) system=\(systemCode)")
}
let probeNotificationBool: ntk_notification_bool_fn = { userData, error, systemCode, value in
    ClipboardProbe.from(userData)?.record("bool error=\(error) system=\(systemCode) value=\(value)")
}
let probeNotificationStatus: ntk_notification_status_fn = { userData, error, systemCode, status in
    ClipboardProbe.from(userData)?.record("status error=\(error) system=\(systemCode) status=\(status)")
}
let probeNotificationList: ntk_notification_list_fn = { userData, error, systemCode, list in
    let text = list == nil ? "nil" : describeList(list)
    ntk_notification_list_free(list)
    ClipboardProbe.from(userData)?.record("list error=\(error) system=\(systemCode) items=\(text)")
}
let probeNotificationLaunch: ntk_notification_launch_fn = { userData, error, systemCode, interaction in
    let text = interaction == nil ? "nil" : describeInteraction(interaction)
    ntk_notification_interaction_free(interaction)
    ClipboardProbe.from(userData)?.record("launch error=\(error) system=\(systemCode) \(text)")
}
let probeNotificationInteraction: ntk_notification_interaction_fn = { userData, interaction in
    let text = describeInteraction(interaction)
    ntk_notification_interaction_free(interaction)
    ClipboardProbe.from(userData)?.record("interaction \(text)")
}
let probeNotificationSettingsRequest: ntk_notification_settings_request_fn = { userData, request in
    let text = notificationText { ntk_notification_settings_request_notification_id(request, $0) }
    ntk_notification_settings_request_free(request)
    ClipboardProbe.from(userData)?.record("settings id=\(text)")
}

/// What a trigger is, in a few words.
func describeTrigger(_ trigger: NotificationTrigger) -> String {
    switch trigger {
    case .immediate:
        return "immediate"
    case .timeInterval(let seconds, let repeats):
        return "interval \(seconds) repeats=\(repeats)"
    case .calendar(_, let repeats):
        return "calendar repeats=\(repeats)"
    @unknown default:
        return "unknown"
    }
}

/// Stands for the manager in the operation tests (part 2, 12.1): nothing reaches the notification center. Each call is
/// recorded in `calls`, and completes on the main queue (as the library's completions do) with the value set here.
@MainActor
final class FakeNotifications {
    typealias Result<Value> = Swift.Result<Value, NotificationDomainError>

    private(set) var calls: [String] = []
    private(set) var contents: [NotificationContentValue] = []
    private(set) var categories: [NotificationCategory] = []
    var status: Result<NotificationAuthorizationStatus> = .success(.authorized)
    var result: Result<Void> = .success(())
    var answer: Result<Bool> = .success(true)
    var scheduled: Result<[NotificationListEntry]> = .success([])
    var delivered: Result<[NotificationListEntry]> = .success([])

    private func later<Value>(_ done: @escaping @MainActor @Sendable (Result<Value>) -> Void, _ value: Result<Value>) {
        DispatchQueue.main.async { done(value) }
    }

    func operations() -> NotificationReceiver.Operations {
        NotificationReceiver.Operations(
            authorizationStatus: { [self] done in calls.append("status"); later(done, status) },
            requestPermission: { [self] raw, done in calls.append("requestPermission \(raw)"); later(done, answer) },
            hasPermission: { [self] done in calls.append("hasPermission"); later(done, answer) },
            openSettings: { [self] done in calls.append("openSettings"); later(done, result) },
            show: { [self] value, trigger, done in
                calls.append("show \(value.id) \(describeTrigger(trigger))")
                contents.append(value)
                later(done, result)
            },
            update: { [self] identifier, value, trigger, done in
                calls.append("update \(identifier) \(value.id) \(describeTrigger(trigger))")
                contents.append(value)
                later(done, result)
            },
            schedule: { [self] value, trigger, done in
                calls.append("schedule \(value.id) \(describeTrigger(trigger))")
                contents.append(value)
                later(done, result)
            },
            cancelScheduled: { [self] identifier, done in calls.append("cancelScheduled \(identifier)"); later(done, result) },
            cancelAllScheduled: { [self] done in calls.append("cancelAllScheduled"); later(done, result) },
            getScheduled: { [self] done in calls.append("getScheduled"); later(done, scheduled) },
            getDelivered: { [self] done in calls.append("getDelivered"); later(done, delivered) },
            removeDelivered: { [self] identifier, done in calls.append("removeDelivered \(identifier)"); later(done, result) },
            removeAllDelivered: { [self] done in calls.append("removeAllDelivered"); later(done, result) },
            registerCategory: { [self] category, done in
                calls.append("registerCategory \(category.id) \(category.actions.count)")
                categories.append(category)
                later(done, result)
            },
            removeCategory: { [self] identifier, done in calls.append("removeCategory \(identifier)"); later(done, result) },
            setBadgeCount: { [self] count, done in calls.append("setBadgeCount \(count)"); later(done, result) })
    }

    /// Closed: every call fails the test, and completes with NOT_SUPPORTED so that its release still comes. Set in
    /// every `setUp` and left after the tests, so that a block that runs late never reaches the notification center.
    static let failing: NotificationReceiver.Operations = {
        let no: NotificationDomainError = .unavailableInProcess
        return NotificationReceiver.Operations(
            authorizationStatus: { done in refuse("authorizationStatus"); done(.failure(no)) },
            requestPermission: { _, done in refuse("requestPermission"); done(.failure(no)) },
            hasPermission: { done in refuse("hasPermission"); done(.failure(no)) },
            openSettings: { done in refuse("openSettings"); done(.failure(no)) },
            show: { _, _, done in refuse("show"); done(.failure(no)) },
            update: { _, _, _, done in refuse("update"); done(.failure(no)) },
            schedule: { _, _, done in refuse("schedule"); done(.failure(no)) },
            cancelScheduled: { _, done in refuse("cancelScheduled"); done(.failure(no)) },
            cancelAllScheduled: { done in refuse("cancelAllScheduled"); done(.failure(no)) },
            getScheduled: { done in refuse("getScheduled"); done(.failure(no)) },
            getDelivered: { done in refuse("getDelivered"); done(.failure(no)) },
            removeDelivered: { _, done in refuse("removeDelivered"); done(.failure(no)) },
            removeAllDelivered: { done in refuse("removeAllDelivered"); done(.failure(no)) },
            registerCategory: { _, done in refuse("registerCategory"); done(.failure(no)) },
            removeCategory: { _, done in refuse("removeCategory"); done(.failure(no)) },
            setBadgeCount: { _, done in refuse("setBadgeCount"); done(.failure(no)) })
    }()

    private static func refuse(_ name: String) {
        XCTFail("\(name) reached the library without a fake")
    }
}
