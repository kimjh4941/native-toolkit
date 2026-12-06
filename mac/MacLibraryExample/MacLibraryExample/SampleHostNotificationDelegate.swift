//
//  SampleHostNotificationDelegate.swift
//  MacLibraryExample
//

import Foundation
import os
import UserNotifications

private let logger = Logger(subsystem: "com.jonghyunkim.mac.nativetoolkit.example", category: "SampleHostNotificationDelegate")

/// The sample's own notification delegate, set before `MacNotificationManager.installDelegate()`
/// so that the library keeps it as the delegate it forwards to (MM-7, Swift design SW-17).
///
/// It handles only what the library forwards: the notifications the library did not make (the
/// "host" notification of `ShowHostNotification`). The library's own notifications never reach it.
/// Each response is kept in ``HostNotificationLog`` (`notification.hostEvent`).
final class SampleHostNotificationDelegate: NSObject, UNUserNotificationCenterDelegate, Sendable {
    static let shared = SampleHostNotificationDelegate()

    /// The identifier of the host notification the sample posts without the library.
    static let notificationIdentifier = "mac-sample-host"

    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
                                withCompletionHandler completionHandler: @escaping @Sendable (UNNotificationPresentationOptions) -> Void) {
        logger.debug("[willPresent] identifier: \(notification.request.identifier, privacy: .public)")
        HostNotificationLog.shared.recordPresented(notificationId: notification.request.identifier)
        completionHandler([.banner, .list])
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                withCompletionHandler completionHandler: @escaping @Sendable () -> Void) {
        logger.debug("[didReceive] identifier: \(response.notification.request.identifier, privacy: .public), action: \(response.actionIdentifier, privacy: .public)")
        HostNotificationLog.shared.record(notificationId: response.notification.request.identifier,
                                          actionId: response.actionIdentifier)
        completionHandler()
    }

    /// Posts the host notification directly with `UNUserNotificationCenter` (no library marker).
    static func postHostNotification(completion: @escaping @Sendable (Error?) -> Void) {
        logger.debug("[postHostNotification]")
        let content = UNMutableNotificationContent()
        content.title = "Host Notification"
        content.subtitle = "MacLibraryExample"
        content.body = "Posted without the library"
        content.userInfo = ["source": "host"]
        let request = UNNotificationRequest(identifier: notificationIdentifier, content: content, trigger: nil)
        UNUserNotificationCenter.current().add(request, withCompletionHandler: completion)
    }
}

/// What the sample's own delegate received: the responses (`notification.hostEvent`) and the
/// notifications it was asked to present (`notification.hostPresented`). `@unchecked Sendable`: both
/// lists are only read and written under the lock.
final class HostNotificationLog: @unchecked Sendable {
    static let shared = HostNotificationLog()
    /// Posted on the main thread after each record.
    static let didRecord = Notification.Name("HostNotificationLog.didRecord")

    private let lock = NSLock()
    private var entries: [String] = []
    private var presented: [String] = []

    /// The value of `notification.hostEvent`: `#<n> notificationId=<id> actionId=<id>` for the last
    /// response, or `-`.
    var displayValue: String {
        lock.withLock { entries.last.map { "#\(entries.count) \($0)" } ?? "-" }
    }

    /// The value of `notification.hostPresented`: `#<n> notificationIds=<id>,<id>` (every `willPresent`
    /// in order), or `-`.
    var presentedValue: String {
        lock.withLock { presented.isEmpty ? "-" : "#\(presented.count) notificationIds=\(presented.joined(separator: ","))" }
    }

    func record(notificationId: String, actionId: String) {
        logger.debug("[record] notificationId: \(notificationId, privacy: .public), actionId: \(actionId, privacy: .public)")
        lock.withLock { entries.append("notificationId=\(notificationId) actionId=\(actionId)") }
        postDidRecord()
    }

    func recordPresented(notificationId: String) {
        logger.debug("[recordPresented] notificationId: \(notificationId, privacy: .public)")
        lock.withLock { presented.append(notificationId) }
        postDidRecord()
    }

    private func postDidRecord() {
        logger.debug("[postDidRecord]")
        DispatchQueue.main.async {
            NotificationCenter.default.post(name: Self.didRecord, object: nil)
        }
    }
}

/// How the sample set up the library's delegate in `App.init` (`notification.setup`):
/// `installDelegate=<result> events=<added|failed:<error>>`, so that a test sees a failed install or
/// event registration instead of only a log line. Written once, before any view reads it.
/// `@unchecked Sendable`: the value is only read and written under the lock.
final class NotificationSetupStatus: @unchecked Sendable {
    static let shared = NotificationSetupStatus()

    private let lock = NSLock()
    private var installResult = "-"
    private var eventsResult = "-"

    var displayValue: String {
        lock.withLock { "installDelegate=\(installResult) events=\(eventsResult)" }
    }

    func record(installResult: String) {
        logger.debug("[record] installResult: \(installResult, privacy: .public)")
        lock.withLock { self.installResult = installResult }
    }

    func record(eventsResult: String) {
        logger.debug("[record] eventsResult: \(eventsResult, privacy: .public)")
        lock.withLock { self.eventsResult = eventsResult }
    }
}
