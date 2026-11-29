//
//  NotificationOperationTests.swift
//  MacLibraryTests
//

import Foundation
import Synchronization
import Testing
import UserNotifications
@testable import MacLibrary

/// A category center kept in memory (stage 1b C6). `@unchecked Sendable` (test code only): the
/// set is only read and written under the lock, and `UNNotificationCategory` objects are never
/// changed after they are made.
final class FakeNotificationCategoryCenter: NotificationCategoryCenter, @unchecked Sendable {
    private let lock = NSLock()
    private var stored: Set<UNNotificationCategory>
    private(set) var writes = 0

    init(_ categories: Set<UNNotificationCategory> = []) {
        stored = categories
    }

    var identifiers: [String] { lock.withLock { stored.map(\.identifier).sorted() } }

    func categories() async -> Set<UNNotificationCategory> {
        await Task.yield()
        return lock.withLock { stored }
    }

    func setCategories(_ categories: Set<UNNotificationCategory>) {
        lock.withLock {
            stored = categories
            writes += 1
        }
    }
}

/// The notification operations of stage 1b C6 (Swift design 8.5): the app-bundle check without
/// touching the notification center (8.5.4, SW-25), the reserved userInfo key (8.5.3), the new
/// permission request (SW-26), `hasPermission` (8.5.8), the `async` forms (8.5.2) and the category
/// queue (SW-22). Only stand-ins are used: `MockNotificationRepository`, a repository whose center
/// provider counts its calls, and an in-memory category center.
struct NotificationOperationTests {

    @MainActor
    final class Calls {
        private(set) var all: [String] = []
        func add(_ text: String) { all.append(text) }
    }

    final class Reads: Sendable {
        private let count = Mutex(0)
        func add() { count.withLock { $0 += 1 } }
        var value: Int { count.withLock { $0 } }
    }

    /// A repository whose center provider must never be called.
    private func untouchedRepository(_ reads: Reads) -> NotificationRepositoryImpl {
        NotificationRepositoryImpl(centerProvider: {
            reads.add()
            return UNUserNotificationCenter.current()
        })
    }

    private func waitUntil(_ condition: @MainActor () -> Bool) async {
        let deadline = Date().addingTimeInterval(5)
        while await !condition(), Date() < deadline {
            await drainMainQueue()
            try? await Task.sleep(nanoseconds: 10_000_000)
        }
    }

    // MARK: 8.5.4, SW-25

    /// Without an app bundle every operation fails with unavailableInProcess (once, on main), the
    /// void ones do nothing, `installDelegate()` is `unavailable`, and the center is never read:
    /// neither when the manager is made nor by any operation.
    @MainActor
    @Test func withoutAnAppBundleNothingTouchesTheCenter() async {
        let reads = Reads()
        let manager = MacNotificationManager(repository: untouchedRepository(reads), categoryCenter: FakeNotificationCategoryCenter(),
                                             hasAppBundle: { false })
        let calls = Calls()
        let content = NotificationContent(id: "a", title: "T")
        func record<T>(_ name: String, _: T.Type = T.self) -> @MainActor @Sendable (Result<T, NotificationDomainError>) -> Void {
            { result in
                if case .failure(let error) = result { calls.add("\(name) \(error.logName)") } else { calls.add("\(name) success") }
            }
        }

        #expect(manager.installDelegate() == .unavailable)
        manager.requestPermission(completion: record("requestPermission", Bool.self))
        manager.requestPermission(options: [.alert], presenter: .applicationModal, completion: record("requestPermission2", Bool.self))
        manager.getAuthorizationStatus(completion: record("status", NotificationAuthorizationStatus.self))
        manager.hasPermission(completion: record("hasPermission", Bool.self))
        manager.show(content: content, completion: record("show", Void.self))
        manager.update(identifier: "a", content: content, completion: record("update", Void.self))
        manager.schedule(content: content, trigger: .timeInterval(seconds: 60, repeats: false), completion: record("schedule", Void.self))
        manager.getScheduled(completion: record("getScheduled", [ScheduledNotification].self))
        manager.getDelivered(completion: record("getDelivered", [ActiveNotification].self))
        manager.registerCategory(NotificationCategory(id: "c", actions: []), completion: record("registerCategory", Void.self))
        manager.removeCategory(identifier: "c", completion: record("removeCategory", Void.self))
        manager.setBadgeCount(1, completion: record("setBadgeCount", Void.self))
        manager.cancelScheduled(identifier: "a")
        manager.cancelAllScheduled()
        manager.removeDelivered(identifier: "a")
        manager.removeAllDelivered()
        #expect(calls.all.isEmpty, "the completions are asynchronous")
        await waitUntil { calls.all.count == 12 }
        await drainMainQueue(times: 3)

        #expect(calls.all.count == 12)
        #expect(calls.all.allSatisfy { $0.hasSuffix(" unavailableInProcess") }, "\(calls.all)")
        #expect(reads.value == 0, "the notification center was read")
    }

    @Test func theAsyncFormsThrowTheSameError() async {
        let manager = MacNotificationManager(repository: MockNotificationRepository(), hasAppBundle: { false })
        do {
            try await manager.show(content: NotificationContent(id: "a", title: "T"))
            Issue.record("expected unavailableInProcess")
        } catch {
            #expect(error.logName == "unavailableInProcess")
        }
    }

    // MARK: 8.5.3

    /// The reserved key is rejected before anything else; the center is not read.
    @Test func theReservedUserInfoKeyIsRejected() async {
        let reads = Reads()
        let repository = untouchedRepository(reads)
        let content = NotificationContent(id: "a", title: "T", userInfo: [NotificationMarker.key: "x", "k": "v"])
        let result = await withCheckedContinuation { (continuation: CheckedContinuation<Result<Void, NotificationDomainError>, Never>) in
            repository.add(content: content, trigger: NotificationTrigger.immediate) { continuation.resume(returning: $0) }
        }
        guard case .failure(.invalidUserInfo) = result else {
            Issue.record("expected invalidUserInfo")
            return
        }
        #expect(reads.value == 0)
    }

    // MARK: SW-26, 8.5.8

    @Test func theNewPermissionRequestAnswersFalseForADenial() async throws {
        let repository = MockNotificationRepository()
        let manager = MacNotificationManager(repository: repository)
        #expect(try await manager.requestPermission(options: [.alert], presenter: .applicationModal))

        repository.shouldFail = true
        repository.stubError = .permissionDenied
        #expect(try await manager.requestPermission(options: [.alert], presenter: .keyOrMainWindow) == false)

        repository.stubError = .permissionRequestFailed(underlying: FailureDetail(domain: "UNErrorDomain", code: 1))
        do {
            _ = try await manager.requestPermission(options: [.alert], presenter: .applicationModal)
            Issue.record("expected permissionRequestFailed")
        } catch {
            #expect(error.logName == "permissionRequestFailed")
        }
    }

    /// The 1.x request keeps its meaning: a denial is a failure.
    @MainActor
    @Test func theOneXPermissionRequestKeepsTheDenialAsAFailure() async {
        let repository = MockNotificationRepository()
        repository.shouldFail = true
        repository.stubError = .permissionDenied
        let manager = MacNotificationManager(repository: repository)
        let calls = Calls()
        manager.requestPermission { result in
            if case .failure(let error) = result { calls.add(error.logName) }
        }
        await waitUntil { !calls.all.isEmpty }
        #expect(calls.all == ["permissionDenied"])
    }

    @Test(arguments: [(NotificationAuthorizationStatus.authorized, true), (.provisional, true), (.denied, false),
                      (.notDetermined, false)])
    func hasPermissionFollowsTheStatus(status: NotificationAuthorizationStatus, expected: Bool) async throws {
        let repository = MockNotificationRepository()
        repository.stubAuthorizationStatus = status
        let manager = MacNotificationManager(repository: repository)
        #expect(try await manager.hasPermission() == expected)
        #expect(try await manager.getAuthorizationStatus() == status)
    }

    @Test func theAsyncFormsReturnWhatTheCallbacksDo() async throws {
        let repository = MockNotificationRepository()
        repository.stubScheduled = [ScheduledNotification(identifier: "s", title: "T", body: nil, trigger: nil)]
        repository.stubDelivered = [ActiveNotification(identifier: "d", title: "T", body: nil, date: Date())]
        let manager = MacNotificationManager(repository: repository)

        try await manager.show(content: NotificationContent(id: "a", title: "T"))
        try await manager.update(identifier: "a", content: NotificationContent(id: "a", title: "T"))
        try await manager.schedule(content: NotificationContent(id: "b", title: "T"), trigger: .timeInterval(seconds: 60, repeats: false))
        try await manager.setBadgeCount(0)
        #expect(try await manager.getScheduled().map(\.identifier) == ["s"])
        #expect(try await manager.getDelivered().map(\.identifier) == ["d"])
        #expect(repository.addCallCount == 3)
        #expect(repository.setBadgeCountCallCount == 1)
        do {
            try await manager.show(content: NotificationContent(id: "", title: "T"))
            Issue.record("expected invalidContent")
        } catch {
            #expect(error.logName == "invalidContent")
        }
    }

    // MARK: SW-22

    /// Registering keeps the host's categories and replaces one with the same identifier; removing
    /// takes out only that one. Each completion comes after the write.
    @Test func categoriesChangeOneAtATimeAndKeepTheOthers() async throws {
        let host = UNNotificationCategory(identifier: "host", actions: [], intentIdentifiers: [], options: [])
        let center = FakeNotificationCategoryCenter([host])
        let manager = MacNotificationManager(repository: MockNotificationRepository(), categoryCenter: center)

        try await manager.registerCategory(NotificationCategory(id: "lib", actions: [NotificationAction(id: "a", title: "A")]))
        #expect(center.identifiers == ["host", "lib"])
        try await manager.registerCategory(NotificationCategory(id: "lib", actions: [NotificationAction(id: "b", title: "B")]))
        #expect(center.identifiers == ["host", "lib"])
        try await manager.removeCategory(identifier: "lib")
        #expect(center.identifiers == ["host"])
    }

    /// Changes made at once are applied in order, none undoing another (iOS lesson 5).
    @Test func changesMadeAtOnceAreAllApplied() async {
        let center = FakeNotificationCategoryCenter()
        let manager = MacNotificationManager(repository: MockNotificationRepository(), categoryCenter: center)
        await withTaskGroup(of: Void.self) { group in
            for index in 0..<8 {
                group.addTask {
                    try? await manager.registerCategory(NotificationCategory(id: "c\(index)", actions: []))
                }
            }
        }
        #expect(center.identifiers == (0..<8).map { "c\($0)" }.sorted())
        #expect(center.writes == 8)
    }

    @Test func invalidCategoriesFailWithoutWriting() async {
        let center = FakeNotificationCategoryCenter()
        let manager = MacNotificationManager(repository: MockNotificationRepository(), categoryCenter: center)
        do {
            try await manager.registerCategory(NotificationCategory(id: "", actions: []))
            Issue.record("expected invalidCategory")
        } catch {
            #expect(error.logName == "invalidCategory")
        }
        do {
            try await manager.removeCategory(identifier: "")
            Issue.record("expected invalidCategory")
        } catch {
            #expect(error.logName == "invalidCategory")
        }
        #expect(center.writes == 0)
    }
}
