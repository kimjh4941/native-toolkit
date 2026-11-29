//
//  NotificationPermissionHelper.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import AppKit
import os
import UserNotifications

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationPermissionHelper")

/// Requests notification permission, reads the authorization status, and opens the system
/// notification settings.
///
/// - Important: Deprecated since 2.0.0: use ``MacNotificationManager``
///   (``MacNotificationManager/requestPermission(options:presenter:completion:)``,
///   ``MacNotificationManager/getAuthorizationStatus(completion:)``,
///   ``MacNotificationManager/openNotificationSettings(completion:)``). Kept until after 2.x
///   (Swift design SW-21); it keeps its 1.x meaning (a denial is ``NotificationDomainError/permissionDenied``).
@available(*, deprecated, message: "Use MacNotificationManager.")
public final class NotificationPermissionHelper: Sendable {

    private let repository: NotificationRepository

    /// Creates the helper over `repository`.
    public init(repository: NotificationRepository) {
        logger.debug("[init]")
        self.repository = repository
    }

    // MARK: - Public API

    /// Requests notification authorization. The completion runs on the main queue.
    public func requestPermission(
        options: UNAuthorizationOptions = [.alert, .sound, .badge],
        completion: @escaping @MainActor @Sendable (Result<Bool, NotificationDomainError>) -> Void
    ) {
        logger.debug("[requestPermission] options: \(options.rawValue, privacy: .public)")
        repository.requestAuthorization(options: options) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// Reads the authorization status. The completion runs on the main queue.
    public func getAuthorizationStatus(
        completion: @escaping @MainActor @Sendable (Result<NotificationAuthorizationStatus, NotificationDomainError>) -> Void
    ) {
        logger.debug("[getAuthorizationStatus]")
        repository.getAuthorizationStatus { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// Opens the system notification settings. The completion runs on the main queue.
    public func openNotificationSettings(
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("[openNotificationSettings]")
        DispatchQueue.main.async {
            completion(NotificationSettingsOpener.open())
        }
    }
}

/// Opens the system notification settings (System Settings > Notifications).
enum NotificationSettingsOpener {
    /// The detail of a failure that has no system error: `NSWorkspace.open(_:)` returned `false`.
    static let notOpenedDetail = FailureDetail(domain: "NSWorkspace", code: 0)

    @MainActor
    static func open() -> Result<Void, NotificationDomainError> {
        logger.debug("[NotificationSettingsOpener.open]")
        guard let url = URL(string: "x-apple.systempreferences:com.apple.preference.notifications"),
              NSWorkspace.shared.open(url) else {
            logger.error("[NotificationSettingsOpener.open] the settings could not be opened")
            return .failure(.openSettingsFailed(underlying: notOpenedDetail))
        }
        return .success(())
    }
}
