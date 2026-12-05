//
//  NotificationScheduleUseCases.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationScheduleUseCases")

/// Use cases for managing pending (scheduled) notifications.
public final class NotificationScheduleUseCases: Sendable {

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

    private func validateTriggerForSchedule(_ trigger: NotificationTrigger) -> NotificationDomainError? {
        switch trigger {
        case .immediate:
            return .invalidTrigger(reason: "schedule requires a non-immediate trigger")
        case .timeInterval(let seconds, _):
            if seconds < 1 {
                return .invalidTrigger(reason: "timeInterval must be >= 1 second")
            }
            return nil
        case .calendar:
            return nil
        }
    }

    // MARK: - Use Cases

    /// Schedules a future notification.
    ///
    /// - Parameters:
    ///   - content: The notification payload.
    ///   - trigger: When to fire. Must not be `.immediate`.
    ///   - completion: Called with `.success` or `.failure(NotificationDomainError)`.
    public func schedule(
        content: NotificationContent,
        trigger: NotificationTrigger,
        completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("schedule called with id: \(content.id, privacy: .private), trigger: \(NotificationRepositoryImpl.triggerName(trigger), privacy: .public)")
        if let error = validateContent(content) {
            logger.error("schedule validation failed: \(error.logName, privacy: .public)")
            completion(.failure(error))
            return
        }
        if let error = validateTriggerForSchedule(trigger) {
            logger.error("schedule trigger invalid: \(error.logName, privacy: .public)")
            completion(.failure(error))
            return
        }
        repository.add(content: content, trigger: trigger, completion: completion)
    }

    /// Cancels the pending notification with the given identifier.
    ///
    /// - Parameter identifier: The notification identifier to cancel.
    public func cancelScheduled(identifier: String) {
        logger.debug("cancelScheduled called with identifier: \(identifier, privacy: .private)")
        repository.removePending(identifiers: [identifier])
    }

    /// Cancels all pending notifications.
    public func cancelAllScheduled() {
        logger.debug("cancelAllScheduled called")
        repository.removeAllPending()
    }

    /// Returns all pending (scheduled) notifications.
    ///
    /// - Parameter completion: Called with the list of scheduled notifications or a domain error.
    public func getScheduled(
        completion: @escaping @Sendable (Result<[ScheduledNotification], NotificationDomainError>) -> Void
    ) {
        logger.debug("getScheduled called")
        repository.getScheduled(completion: completion)
    }
}
