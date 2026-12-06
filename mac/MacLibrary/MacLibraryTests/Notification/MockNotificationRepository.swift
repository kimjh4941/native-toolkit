//
//  MockNotificationRepository.swift
//  MacLibraryTests
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import Synchronization
import UserNotifications
@testable import MacLibrary

/// A mock implementation of `NotificationRepository` for unit testing.
///
/// `NotificationRepository` is `Sendable` and its requirements are synchronous and nonisolated, so the
/// stubs and counters live in one `State` value behind a `Mutex`. Tests read and write them as before
/// (`repo.shouldFail = true`, `repo.addCallCount`) through `@dynamicMemberLookup`.
@dynamicMemberLookup
final class MockNotificationRepository: NotificationRepository {

    struct State: Sendable {
        // MARK: - Stubs
        var shouldFail = false
        var stubError: NotificationDomainError = .addFailed(underlying: FailureDetail(domain: "test", code: -1))
        var stubAuthorizationStatus: NotificationAuthorizationStatus = .authorized
        var stubScheduled: [ScheduledNotification] = []
        var stubDelivered: [ActiveNotification] = []

        // MARK: - Call Counts
        var requestAuthorizationCallCount = 0
        var getAuthorizationStatusCallCount = 0
        var addCallCount = 0
        var lastAddContent: NotificationContent?
        var lastAddTrigger: NotificationTrigger?
        var removePendingCallCount = 0
        var removePendingIdentifiers: [String] = []
        var removeAllPendingCallCount = 0
        var removeDeliveredCallCount = 0
        var removeDeliveredIdentifiers: [String] = []
        var removeAllDeliveredCallCount = 0
        var getScheduledCallCount = 0
        var getDeliveredCallCount = 0
        var setCategoriesCallCount = 0
        var lastSetCategories: [NotificationCategory] = []
        var setBadgeCountCallCount = 0
        var lastBadgeCount: Int = 0
    }

    private let state = Mutex(State())
    /// Called by each removal after it counted, on the caller's thread, before it returns: a test
    /// can hold the synchronous removal there (C ABI design part 2, MP2-10).
    private let duringRemoval: (@Sendable () -> Void)?

    init(duringRemoval: (@Sendable () -> Void)? = nil) {
        self.duringRemoval = duringRemoval
    }

    subscript<T: Sendable>(dynamicMember keyPath: WritableKeyPath<State, T>) -> T {
        get { state.withLock { $0[keyPath: keyPath] } }
        set { state.withLock { $0[keyPath: keyPath] = newValue } }
    }

    // MARK: - NotificationRepository

    func requestAuthorization(
        options: UNAuthorizationOptions,
        completion: @escaping @Sendable (Result<Bool, NotificationDomainError>) -> Void
    ) {
        let result: Result<Bool, NotificationDomainError> = state.withLock {
            $0.requestAuthorizationCallCount += 1
            return $0.shouldFail ? .failure($0.stubError) : .success(true)
        }
        completion(result)
    }

    func getAuthorizationStatus(
        completion: @escaping @Sendable (Result<NotificationAuthorizationStatus, NotificationDomainError>) -> Void
    ) {
        let result: Result<NotificationAuthorizationStatus, NotificationDomainError> = state.withLock {
            $0.getAuthorizationStatusCallCount += 1
            return $0.shouldFail ? .failure($0.stubError) : .success($0.stubAuthorizationStatus)
        }
        completion(result)
    }

    func add(
        content: NotificationContent,
        trigger: NotificationTrigger,
        completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        let result: Result<Void, NotificationDomainError> = state.withLock {
            $0.addCallCount += 1
            $0.lastAddContent = content
            $0.lastAddTrigger = trigger
            return $0.shouldFail ? .failure($0.stubError) : .success(())
        }
        completion(result)
    }

    func removePending(identifiers: [String]) {
        state.withLock {
            $0.removePendingCallCount += 1
            $0.removePendingIdentifiers = identifiers
        }
        duringRemoval?()
    }

    func removeAllPending() {
        state.withLock { $0.removeAllPendingCallCount += 1 }
        duringRemoval?()
    }

    func removeDelivered(identifiers: [String]) {
        state.withLock {
            $0.removeDeliveredCallCount += 1
            $0.removeDeliveredIdentifiers = identifiers
        }
        duringRemoval?()
    }

    func removeAllDelivered() {
        state.withLock { $0.removeAllDeliveredCallCount += 1 }
        duringRemoval?()
    }

    func getScheduled(
        completion: @escaping @Sendable (Result<[ScheduledNotification], NotificationDomainError>) -> Void
    ) {
        let result: Result<[ScheduledNotification], NotificationDomainError> = state.withLock {
            $0.getScheduledCallCount += 1
            return $0.shouldFail ? .failure($0.stubError) : .success($0.stubScheduled)
        }
        completion(result)
    }

    func getDelivered(
        completion: @escaping @Sendable (Result<[ActiveNotification], NotificationDomainError>) -> Void
    ) {
        let result: Result<[ActiveNotification], NotificationDomainError> = state.withLock {
            $0.getDeliveredCallCount += 1
            return $0.shouldFail ? .failure($0.stubError) : .success($0.stubDelivered)
        }
        completion(result)
    }

    func setCategories(_ categories: [NotificationCategory]) {
        state.withLock {
            $0.setCategoriesCallCount += 1
            $0.lastSetCategories = categories
        }
    }

    func setBadgeCount(
        _ count: Int,
        completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        let result: Result<Void, NotificationDomainError> = state.withLock {
            $0.setBadgeCountCallCount += 1
            $0.lastBadgeCount = count
            return $0.shouldFail ? .failure($0.stubError) : .success(())
        }
        completion(result)
    }
}

/// A value written by a `@Sendable` completion and read by the test afterwards.
///
/// The use cases' completions are `@Sendable`, so a test cannot assign to a captured `var`.
/// The mock calls them synchronously, so the value is set by the time the test reads it.
final class Captured<Value: Sendable>: Sendable {
    private let storage = Mutex<Value?>(nil)

    var value: Value? {
        get { storage.withLock { $0 } }
        set { storage.withLock { $0 = newValue } }
    }
}
