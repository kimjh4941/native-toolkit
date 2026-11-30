//
//  NotificationRows.swift
//  MacLibraryCApiUITestApp
//

import AppKit
import MacLibraryCApi
import os
import UserNotifications

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp", category: "NotificationRows")

/// The app's name, which a banner shows first and, as every notification of this app's subtitle, third: its label is
/// `<app>, <title>, <app>, <body>` (the sample's form; UI test design 5.3).
let notificationAppName = "MacLibraryCApiUITestApp"

/// What a request's `user_data` is: the step that runs with the completion's values, on the main thread. Retained for
/// the request and released in `release` (the C contract: free `user_data` there). `@unchecked Sendable`: its one
/// property is immutable and runs on the main actor only.
final class NotificationStep: @unchecked Sendable {
    let run: @MainActor (_ error: Int32, _ value: Int32, _ handle: OpaquePointer?) -> Void

    init(_ run: @escaping @MainActor (_ error: Int32, _ value: Int32, _ handle: OpaquePointer?) -> Void) {
        self.run = run
    }

    func retained() -> UnsafeMutableRawPointer {
        Unmanaged.passRetained(self).toOpaque()
    }

    static func from(_ userData: UnsafeMutableRawPointer?) -> NotificationStep? {
        userData.map { Unmanaged<NotificationStep>.fromOpaque($0).takeUnretainedValue() }
    }
}

// The callbacks of Notification.h. A closure with no capture is a C function. They come on the main thread.

private let stepRelease: ntk_release_fn = { userData in
    guard let userData else { return }
    Unmanaged<NotificationStep>.fromOpaque(userData).release()
}

private let stepDone: ntk_notification_done_fn = { userData, error, _ in
    let step = NotificationStep.from(userData)
    MainActor.assumeIsolated { step?.run(error, 0, nil) }
}

private let stepBool: ntk_notification_bool_fn = { userData, error, _, value in
    let step = NotificationStep.from(userData)
    MainActor.assumeIsolated { step?.run(error, value, nil) }
}

private let stepStatus: ntk_notification_status_fn = { userData, error, _, status in
    let step = NotificationStep.from(userData)
    MainActor.assumeIsolated { step?.run(error, Int32(bitPattern: status), nil) }
}

/// The step reads the list (passed by its address); it is freed here after.
private let stepList: ntk_notification_list_fn = { userData, error, _, list in
    let step = NotificationStep.from(userData)
    let address = UInt(bitPattern: list)
    MainActor.assumeIsolated { step?.run(error, 0, OpaquePointer(bitPattern: address)) }
    ntk_notification_list_free(list)
}

/// The step reads the interaction (passed by its address); it is freed here after.
private let stepLaunch: ntk_notification_launch_fn = { userData, error, _, interaction in
    let step = NotificationStep.from(userData)
    let address = UInt(bitPattern: interaction)
    MainActor.assumeIsolated { step?.run(error, 0, OpaquePointer(bitPattern: address)) }
    ntk_notification_interaction_free(interaction)
}

/// An interaction listener's event: one result line.
private let interactionEvent: ntk_notification_interaction_fn = { _, interaction in
    let line = "event " + NotificationRows.describe(interaction)
    ntk_notification_interaction_free(interaction)
    MainActor.assumeIsolated { ResultLine.shared.add(line) }
}

private let settingsEvent: ntk_notification_settings_request_fn = { _, request in
    let identifier = ntk_notification_settings_request_notification_id(request, nil).map { String(cString: $0) } ?? "nil"
    ntk_notification_settings_request_free(request)
    MainActor.assumeIsolated { ResultLine.shared.add("settings id=\(identifier)") }
}

/// The delegate the app sets before the library's (MM-7, the C form): it is asked to present, and gets the response
/// of, only the notifications the library did not make (`showHost`). Each call is a result line.
final class HostNotificationDelegate: NSObject, UNUserNotificationCenterDelegate, Sendable {
    static let shared = HostNotificationDelegate()

    nonisolated func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
                                            withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void) {
        logger.debug("[willPresent] center: provided, notification: provided")
        let identifier = notification.request.identifier
        DispatchQueue.main.async {
            MainActor.assumeIsolated { ResultLine.shared.add("host presented id=\(identifier)") }
        }
        completionHandler([.banner, .list])
    }

    nonisolated func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                            withCompletionHandler completionHandler: @escaping () -> Void) {
        logger.debug("[didReceive] center: provided, response: provided")
        let line = "host response id=\(response.notification.request.identifier) action=\(response.actionIdentifier)"
        DispatchQueue.main.async {
            MainActor.assumeIsolated { ResultLine.shared.add(line) }
        }
        completionHandler()
    }
}

/// The Notification rows of the C ABI's UI tests (C ABI design part 2, 12.2 "通知のイベント", "前の delegate", "通知の順序";
/// MP2-13). Each button calls only the C functions of `MacLibraryCApi` (but `showHost`, which posts without the library
/// on purpose); its completion writes the result line. Button identifiers are `notification.<row>`.
@MainActor
enum NotificationRows {
    /// The rows, in the order of the window.
    static let rows: [(identifier: String, title: String, action: @MainActor () -> Void)] = [
        ("notification.requestPermission", "Request the notification permission", requestPermission),
        ("notification.status", "Read the permission", status),
        ("notification.registerCategory", "Register the category", registerCategory),
        ("notification.showImmediate", "Show a notification now", showImmediate),
        ("notification.showWithActions", "Show a notification with actions", showWithActions),
        ("notification.showHost", "Post a notification without the library", showHost),
        ("notification.showLater", "Schedule a notification in 10 seconds", showLater),
        ("notification.scheduleAfterCancel", "Schedule in the completion of cancel all", scheduleAfterCancel),
        ("notification.lists", "List scheduled and delivered", lists),
        ("notification.clear", "Remove delivered, cancel scheduled", clear),
        ("notification.launchResponse", "Read the launch response", launchResponse),
    ]

    static let immediateId = "capi-immediate"
    static let actionsId = "capi-actions"
    static let hostId = "capi-host"
    static let laterId = "capi-later"
    static let categoryId = "capi-category"

    /// Before `ntk_notification_install`, in `main`: the host's own delegate, which the library keeps and forwards to.
    static func setHostDelegate() {
        logger.debug("[setHostDelegate]")
        UNUserNotificationCenter.current().delegate = HostNotificationDelegate.shared
    }

    /// After `ntk_notification_install`, in `main`: one listener of each kind for the life of the app, so that a
    /// response that launched the app reaches the result line too (5.4).
    static func addListeners() {
        var interaction: OpaquePointer?
        var settings: OpaquePointer?
        let first = ntk_notification_add_interaction_listener(interactionEvent, nil, nil, &interaction)
        let second = ntk_notification_add_settings_request_listener(settingsEvent, nil, nil, &settings)
        logger.debug("[addListeners] interaction: \(first, privacy: .public), settings: \(second, privacy: .public)")
    }

    /// An interaction in one line.
    nonisolated static func describe(_ interaction: OpaquePointer?) -> String {
        func text(_ value: UnsafePointer<CChar>?) -> String { value.map { String(cString: $0) } ?? "nil" }
        return "id=\(text(ntk_notification_interaction_notification_id(interaction, nil)))"
            + " action=\(text(ntk_notification_interaction_action_id(interaction, nil)))"
            + " text=\(text(ntk_notification_interaction_user_text(interaction, nil)))"
            + " json=\(text(ntk_notification_interaction_user_info_json(interaction, nil)))"
            + " launch=\(ntk_notification_interaction_is_launch(interaction))"
    }

    /// The identifiers of a list, joined with `,` (sorted: the system's order is not a contract).
    nonisolated static func identifiers(_ list: OpaquePointer?) -> String {
        (0..<ntk_notification_list_count(list)).map { index in
            ntk_notification_list_identifier_at(list, index, nil).map { String(cString: $0) } ?? "nil"
        }.sorted().joined(separator: ",")
    }

    /// A content with this app's subtitle; the caller frees it after the call (the call copies it).
    static func content(id: String, title: String, body: String, category: String? = nil, userInfo: [(String, String)] = []) -> OpaquePointer? {
        var content: OpaquePointer?
        guard ntk_notification_content_create(id, title, &content) == 0 else { return nil }
        _ = ntk_notification_content_set_subtitle(content, notificationAppName)
        _ = ntk_notification_content_set_body(content, body)
        if let category {
            _ = ntk_notification_content_set_category(content, category)
        }
        for (key, value) in userInfo {
            _ = ntk_notification_content_add_user_info(content, key, value)
        }
        return content
    }

    /// A done step that writes `<name> error=<e>`.
    static func reportDone(_ name: String) -> UnsafeMutableRawPointer {
        NotificationStep { error, _, _ in ResultLine.shared.add("\(name) error=\(error)") }.retained()
    }

    /// The entry's own refusal is a line too (the release has run).
    static func rejected(_ name: String, _ error: Int32) {
        if error != 0 {
            ResultLine.shared.add("\(name) rejected=\(error)")
        }
    }

    static func requestPermission() {
        let step = NotificationStep { error, granted, _ in ResultLine.shared.add("requestPermission error=\(error) granted=\(granted)") }
        rejected("requestPermission", ntk_notification_request_permission_async(0, stepBool, step.retained(), stepRelease))
    }

    /// The status, then whether the app has the permission, in one line.
    static func status() {
        let step = NotificationStep { error, status, _ in
            let next = NotificationStep { hasError, has, _ in
                ResultLine.shared.add("status error=\(error) status=\(status) has=\(has) hasError=\(hasError)")
            }
            rejected("status", ntk_notification_has_permission_async(stepBool, next.retained(), stepRelease))
        }
        rejected("status", ntk_notification_get_authorization_status_async(stepStatus, step.retained(), stepRelease))
    }

    /// `open` (to the front) and `reply` (text input).
    static func registerCategory() {
        let open = strdup("open")!, openTitle = strdup("Open")!
        let reply = strdup("reply")!, replyTitle = strdup("Reply")!, placeholder = strdup("\(notificationAppName) reply")!
        let identifier = strdup(categoryId)!
        defer {
            for pointer in [open, openTitle, reply, replyTitle, placeholder, identifier] {
                Foundation.free(pointer)
            }
        }
        var first = ntk_notification_action()
        first.struct_size = UInt32(MemoryLayout<ntk_notification_action>.size)
        first.id = UnsafePointer(open)
        first.title = UnsafePointer(openTitle)
        first.is_foreground = 1
        var second = ntk_notification_action()
        second.struct_size = UInt32(MemoryLayout<ntk_notification_action>.size)
        second.id = UnsafePointer(reply)
        second.title = UnsafePointer(replyTitle)
        second.is_text_input = 1
        second.text_input_placeholder = UnsafePointer(placeholder)
        var actions = [first, second]
        let error = actions.withUnsafeMutableBufferPointer { buffer -> Int32 in
            var category = ntk_notification_category()
            category.struct_size = UInt32(MemoryLayout<ntk_notification_category>.size)
            category.id = UnsafePointer(identifier)
            category.actions = UnsafePointer(buffer.baseAddress)
            category.action_count = buffer.count
            return ntk_notification_register_category_async(&category, stepDone, reportDone("registerCategory"), stepRelease)
        }
        rejected("registerCategory", error)
    }

    static func showImmediate() {
        let made = content(id: immediateId, title: "C ABI Immediate", body: "Shown now", userInfo: [("kind", "immediate"), ("path", "a/b")])
        defer { ntk_notification_content_free(made) }
        rejected("showImmediate", ntk_notification_show_async(made, nil, stepDone, reportDone("showImmediate"), stepRelease))
    }

    static func showWithActions() {
        let made = content(id: actionsId, title: "C ABI Actions", body: "Open or reply", category: categoryId)
        defer { ntk_notification_content_free(made) }
        rejected("showWithActions", ntk_notification_show_async(made, nil, stepDone, reportDone("showWithActions"), stepRelease))
    }

    /// Scheduled 10 seconds ahead, for the cold start (part 2, 12.2): the test stops the app before it comes, and its
    /// press launches the app, whose listener gets it as the launch response.
    static func showLater() {
        var trigger = ntk_notification_trigger()
        trigger.struct_size = UInt32(MemoryLayout<ntk_notification_trigger>.size)
        trigger.kind = ntk_notification_trigger_kind(NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL)
        trigger.seconds = 10
        let made = content(id: laterId, title: "C ABI Later", body: "Shown after 10 seconds")
        defer { ntk_notification_content_free(made) }
        rejected("showLater", ntk_notification_schedule_async(made, &trigger, stepDone, reportDone("showLater"), stepRelease))
    }

    /// Posted without the library: the delegate set before it gets it (MM-7). Only a failure is a line here: the
    /// delegate's `host presented` is the line of a success (one press, one line).
    static func showHost() {
        let content = UNMutableNotificationContent()
        content.title = "Host Notification"
        content.subtitle = notificationAppName
        content.body = "Posted without the library"
        let request = UNNotificationRequest(identifier: hostId, content: content, trigger: nil)
        UNUserNotificationCenter.current().add(request) { error in
            guard error != nil else { return }
            DispatchQueue.main.async {
                MainActor.assumeIsolated { ResultLine.shared.add("showHost failed") }
            }
        }
    }

    /// 通知の順序 (part 2, 12.2; MP2-10): A is scheduled, all are cancelled, B is scheduled inside that completion,
    /// and the scheduled list read after it holds B only.
    static func scheduleAfterCancel() {
        var trigger = ntk_notification_trigger()
        trigger.struct_size = UInt32(MemoryLayout<ntk_notification_trigger>.size)
        trigger.kind = ntk_notification_trigger_kind(NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL)
        trigger.seconds = 600
        let first = content(id: "capi-order-a", title: "C ABI Order A", body: "Scheduled first")
        defer { ntk_notification_content_free(first) }
        let afterA = NotificationStep { errorA, _, _ in
            let afterCancel = NotificationStep { errorCancel, _, _ in
                var later = trigger
                let second = content(id: "capi-order-b", title: "C ABI Order B", body: "Scheduled after the cancel")
                defer { ntk_notification_content_free(second) }
                let afterB = NotificationStep { errorB, _, _ in
                    let read = NotificationStep { errorList, _, list in
                        ResultLine.shared.add("scheduleAfterCancel errors=\(errorA),\(errorCancel),\(errorB),\(errorList) scheduled=\(identifiers(list))")
                    }
                    rejected("scheduleAfterCancel", ntk_notification_get_scheduled_async(stepList, read.retained(), stepRelease))
                }
                rejected("scheduleAfterCancel", ntk_notification_schedule_async(second, &later, stepDone, afterB.retained(), stepRelease))
            }
            rejected("scheduleAfterCancel", ntk_notification_cancel_all_scheduled_async(stepDone, afterCancel.retained(), stepRelease))
        }
        rejected("scheduleAfterCancel", ntk_notification_schedule_async(first, &trigger, stepDone, afterA.retained(), stepRelease))
    }

    /// The scheduled and the delivered identifiers in one line.
    static func lists() {
        let scheduled = NotificationStep { errorScheduled, _, list in
            let ids = identifiers(list)
            let delivered = NotificationStep { errorDelivered, _, deliveredList in
                ResultLine.shared.add("lists errors=\(errorScheduled),\(errorDelivered) scheduled=\(ids) delivered=\(identifiers(deliveredList))")
            }
            rejected("lists", ntk_notification_get_delivered_async(stepList, delivered.retained(), stepRelease))
        }
        rejected("lists", ntk_notification_get_scheduled_async(stepList, scheduled.retained(), stepRelease))
    }

    /// Removes this app's delivered notifications and cancels its scheduled ones (the cleanup of every test).
    static func clear() {
        let removed = NotificationStep { errorRemove, _, _ in
            let cancelled = NotificationStep { errorCancel, _, _ in ResultLine.shared.add("clear errors=\(errorRemove),\(errorCancel)") }
            rejected("clear", ntk_notification_cancel_all_scheduled_async(stepDone, cancelled.retained(), stepRelease))
        }
        rejected("clear", ntk_notification_remove_all_delivered_async(stepDone, removed.retained(), stepRelease))
    }

    static func launchResponse() {
        let step = NotificationStep { error, _, interaction in
            ResultLine.shared.add("launchResponse error=\(error) " + (interaction == nil ? "none" : describe(interaction)))
        }
        rejected("launchResponse", ntk_notification_get_launch_response_async(stepLaunch, step.retained(), stepRelease))
    }
}
