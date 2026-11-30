//
//  NotificationReceiver.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary

/// What the functions of Notification.h do (C ABI design part 2, 5.1, 6.3).
enum NotificationReceiver {

    // MARK: - OP-21

    /// `installDelegate()` of the library's manager, on the main thread only: another thread gets
    /// WRONG_THREAD at once and nothing is installed (part 2, 5.5). The manager is not touched off
    /// the main thread.
    static func install() -> ntk_notification_error {
        CApiLog.notification.debug("[install] main: \(Thread.isMainThread ? "yes" : "no", privacy: .public)")
        VersionCheck.run()
        guard Thread.isMainThread else {
            CApiLog.notification.error("[install] WRONG_THREAD: not on the main thread")
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_WRONG_THREAD)
        }
        let result = MainActor.assumeIsolated { MacNotificationManager.shared.installDelegate() }
        return error(for: result)
    }

    /// The error of Notification.h for each result of `installDelegate()` (part 2, 6.3): NONE when
    /// the library's delegate is in place, NOT_SUPPORTED without an app bundle.
    static func error(for result: NotificationInstallResult) -> ntk_notification_error {
        CApiLog.notification.debug("[error] result: \(String(describing: result), privacy: .public)")
        switch result {
        case .installed:
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
        case .alreadyInstalled:
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
        case .reinstalled:
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
        case .unavailable:
            CApiLog.notification.error("[install] NOT_SUPPORTED: the process has no app bundle")
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED)
        @unknown default:
            CApiLog.notification.error("[install] UNKNOWN: \(String(describing: result), privacy: .public)")
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_UNKNOWN)
        }
    }
}
