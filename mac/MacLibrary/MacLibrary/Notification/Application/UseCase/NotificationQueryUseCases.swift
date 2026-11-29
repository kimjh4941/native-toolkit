//
//  NotificationQueryUseCases.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationQueryUseCases")

/// Use cases for querying and removing delivered notifications.
public final class NotificationQueryUseCases: Sendable {

    private let repository: NotificationRepository

    /// Creates the use cases.
    ///
    /// - Important: Deprecated since 2.0.0: use ``MacNotificationManager``. The type stays until
    ///   after 2.x (Swift design SW-21).
    @available(*, deprecated, message: "Use MacNotificationManager.")
    public convenience init(repository: NotificationRepository) {
        self.init(port: repository)
    }

    /// The library's initializer (``MacNotificationManager``).
    init(port repository: NotificationRepository) {
        logger.debug("init")
        self.repository = repository
    }

    // MARK: - Use Cases

    /// Returns all delivered (already shown) notifications.
    ///
    /// - Parameter completion: Called with the list of active notifications or a domain error.
    public func getDelivered(
        completion: @escaping @Sendable (Result<[ActiveNotification], NotificationDomainError>) -> Void
    ) {
        logger.debug("getDelivered called")
        repository.getDelivered(completion: completion)
    }

    /// Removes a delivered notification by identifier.
    ///
    /// - Parameter identifier: The notification identifier to remove.
    public func removeDelivered(identifier: String) {
        logger.debug("removeDelivered called with identifier: \(identifier, privacy: .private)")
        repository.removeDelivered(identifiers: [identifier])
    }

    /// Removes all delivered notifications.
    public func removeAllDelivered() {
        logger.debug("removeAllDelivered called")
        repository.removeAllDelivered()
    }
}
