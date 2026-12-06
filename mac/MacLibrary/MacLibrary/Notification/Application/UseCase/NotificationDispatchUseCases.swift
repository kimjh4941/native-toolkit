//
//  NotificationDispatchUseCases.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationDispatchUseCases")

/// Use cases for dispatching (showing / updating) notifications immediately or with a trigger.
public final class NotificationDispatchUseCases: Sendable {

    private let repository: NotificationRepository

    /// Creates the use cases.
    ///
    /// - Important: Deprecated since 2.0.0: use ``MacNotificationManager``. The type stays until
    ///   after 2.x.
    @available(*, deprecated, message: "Use MacNotificationManager.")
    public convenience init(repository: NotificationRepository) {
        self.init(port: repository)
    }

    /// The library's initializer (``MacNotificationManager``).
    init(port repository: NotificationRepository) {
        logger.debug("init")
        self.repository = repository
    }

    // MARK: - Validation

    private func validateContent(_ content: NotificationContent) -> NotificationDomainError? {
        // `\A` and `\z` say that the id is the whole string. `^` and `$` already rejected "abc\n"
        // with this API on macOS 15.8.3 and 26.6 (checked in the VMs, 2026-12-05); `\z` does not
        // depend on how `$` treats a final line break.
        let idPattern = "\\A[A-Za-z0-9\\-_]{1,128}\\z"
        guard content.id.range(of: idPattern, options: .regularExpression) != nil else {
            return .invalidContent(reason: "id must be 1-128 chars using [A-Za-z0-9\\-_]")
        }
        guard !content.title.isEmpty, content.title.count <= 128 else {
            return .invalidContent(reason: "title must be 1-128 characters")
        }
        if let body = content.body, body.count > 1024 {
            return .invalidContent(reason: "body must not exceed 1024 characters")
        }
        return nil
    }

    private func validateTriggerForShow(_ trigger: NotificationTrigger) -> NotificationDomainError? {
        if case .timeInterval(let seconds, _) = trigger, seconds < 1 {
            return .invalidTrigger(reason: "timeInterval must be >= 1 second")
        }
        return nil
    }

    // MARK: - Use Cases

    /// Dispatches a notification immediately or with the given trigger.
    ///
    /// - Parameters:
    ///   - content: The notification payload.
    ///   - trigger: When to fire the notification.
    ///   - completion: Called with `.success` or `.failure(NotificationDomainError)`.
    public func show(
        content: NotificationContent,
        trigger: NotificationTrigger,
        completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("show called with id: \(content.id, privacy: .private), trigger: \(NotificationRepositoryImpl.triggerName(trigger), privacy: .public)")
        if let error = validateContent(content) {
            logger.error("show validation failed: \(error.logName, privacy: .public)")
            completion(.failure(error))
            return
        }
        if let error = validateTriggerForShow(trigger) {
            logger.error("show trigger invalid: \(error.logName, privacy: .public)")
            completion(.failure(error))
            return
        }
        repository.add(content: content, trigger: trigger, completion: completion)
    }

    /// Updates an existing pending notification by replacing it with new content.
    ///
    /// `UNUserNotificationCenter` replaces requests with the same identifier on `add`.
    ///
    /// - Parameters:
    ///   - identifier: The identifier of the pending notification to replace.
    ///   - content: New notification payload.
    ///   - trigger: New trigger.
    ///   - completion: Called with `.success` or `.failure(NotificationDomainError)`.
    public func update(
        identifier: String,
        content: NotificationContent,
        trigger: NotificationTrigger,
        completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("update called with identifier: \(identifier, privacy: .private), content.id: \(content.id, privacy: .private), trigger: \(NotificationRepositoryImpl.triggerName(trigger), privacy: .public)")
        if let error = validateContent(content) {
            logger.error("update validation failed: \(error.logName, privacy: .public)")
            completion(.failure(error))
            return
        }
        repository.add(content: content, trigger: trigger, completion: completion)
    }
}
