//
//  NotificationCategoryUseCases.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import Synchronization
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationCategoryUseCases")

/// Use cases for registering and removing notification categories and actions.
public final class NotificationCategoryUseCases: Sendable {

    private let repository: NotificationRepository
    /// The categories registered through this instance. Guarded by a `Mutex` so the use case can be
    /// `Sendable` and called from any thread; the read, the change and `setCategories` happen under
    /// the lock, so two calls cannot write back a stale set.
    private let registeredCategories = Mutex<[NotificationCategory]>([])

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

    /// Registers a notification category (overwrites any existing category with the same id).
    ///
    /// - Parameters:
    ///   - category: The category to register.
    ///   - completion: Called with `.success` or `.failure(NotificationDomainError)`.
    public func registerCategory(
        _ category: NotificationCategory,
        completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("registerCategory called with id: \(category.id, privacy: .private)")
        guard !category.id.isEmpty, category.id.count <= 64 else {
            let error = NotificationDomainError.invalidCategory(reason: "id must be 1-64 characters")
            logger.error("registerCategory validation failed: \(error.logName, privacy: .public)")
            completion(.failure(error))
            return
        }
        registeredCategories.withLock { categories in
            categories = categories.filter { $0.id != category.id }
            categories.append(category)
            repository.setCategories(categories)
        }
        completion(.success(()))
    }

    /// Removes the category with the given identifier.
    ///
    /// - Parameters:
    ///   - identifier: The category identifier to remove.
    ///   - completion: Called with `.success` or `.failure(NotificationDomainError)`.
    public func removeCategory(
        identifier: String,
        completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("removeCategory called with identifier: \(identifier, privacy: .private)")
        guard !identifier.isEmpty else {
            let error = NotificationDomainError.invalidCategory(reason: "identifier must not be empty")
            logger.error("removeCategory validation failed: \(error.logName, privacy: .public)")
            completion(.failure(error))
            return
        }
        registeredCategories.withLock { categories in
            categories = categories.filter { $0.id != identifier }
            repository.setCategories(categories)
        }
        completion(.success(()))
    }
}
