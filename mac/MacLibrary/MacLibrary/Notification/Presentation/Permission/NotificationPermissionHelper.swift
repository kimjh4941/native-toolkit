//
//  NotificationPermissionHelper.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import UserNotifications
import AppKit

/// Helper that wraps permission-related notification operations.
///
/// All completion callbacks are dispatched to the **main queue**. Their type is
/// `@MainActor @Sendable`: the closure may be created on any thread and runs on the main actor.
/// The helper is `Sendable` and can be called from any thread.
public final class NotificationPermissionHelper: Sendable {

    private let TAG = "NotificationPermissionHelper"
    private let repository: NotificationRepository

    public init(repository: NotificationRepository) {
        Log.d(TAG, "init")
        self.repository = repository
    }

    // MARK: - Public API

    /// Requests notification authorization with the specified options.
    ///
    /// - Parameters:
    ///   - options: The authorization options (alert, sound, badge, etc.).
    ///   - completion: Called on the main queue with `true` if granted, or a domain error.
    public func requestPermission(
        options: UNAuthorizationOptions = [.alert, .sound, .badge],
        completion: @escaping @MainActor @Sendable (Result<Bool, NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "requestPermission called with options: \(options.rawValue)")
        repository.requestAuthorization(options: options) { result in
            DispatchQueue.main.async {
                completion(result)
            }
        }
    }

    /// Returns the current authorization status.
    ///
    /// - Parameter completion: Called on the main queue with the domain status value.
    public func getAuthorizationStatus(
        completion: @escaping @MainActor @Sendable (Result<NotificationAuthorizationStatus, NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "getAuthorizationStatus called")
        repository.getAuthorizationStatus { result in
            DispatchQueue.main.async {
                completion(result)
            }
        }
    }

    /// Opens the system Notification Settings for this application.
    ///
    /// - Parameter completion: Called on the main queue with `.success` or a domain error.
    public func openNotificationSettings(
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "openNotificationSettings called")
        DispatchQueue.main.async {
            if let url = URL(string: "x-apple.systempreferences:com.apple.preference.notifications") {
                let opened = NSWorkspace.shared.open(url)
                if opened {
                    Log.d(self.TAG, "openNotificationSettings opened successfully")
                    completion(.success(()))
                } else {
                    Log.e(self.TAG, "openNotificationSettings failed to open URL")
                    let error = NSError(
                        domain: "NotificationPermissionHelper",
                        code: -1,
                        userInfo: [NSLocalizedDescriptionKey: "Failed to open notification settings URL"]
                    )
                    completion(.failure(.openSettingsFailed(underlying: error)))
                }
            } else {
                Log.e(self.TAG, "openNotificationSettings invalid URL")
                let error = NSError(
                    domain: "NotificationPermissionHelper",
                    code: -1,
                    userInfo: [NSLocalizedDescriptionKey: "Invalid settings URL"]
                )
                completion(.failure(.openSettingsFailed(underlying: error)))
            }
        }
    }
}
