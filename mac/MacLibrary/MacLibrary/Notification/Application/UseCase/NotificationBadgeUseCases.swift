//
//  NotificationBadgeUseCases.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/10.
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationBadgeUseCases")

/// Use cases for managing the application badge count.
public final class NotificationBadgeUseCases: Sendable {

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

    /// Sets the application badge count.
    ///
    /// - Parameters:
    ///   - count: Badge count in the range `0...9999`. Use `0` to clear.
    ///   - completion: Called with `.success` or `.failure(NotificationDomainError)`.
    public func setBadgeCount(
        _ count: Int,
        completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("setBadgeCount called with count: \(count, privacy: .public)")
        repository.setBadgeCount(count, completion: completion)
    }
}
