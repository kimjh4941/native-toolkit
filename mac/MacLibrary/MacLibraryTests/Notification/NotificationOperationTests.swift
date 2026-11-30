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
    private var previous: Set<UNNotificationCategory> = []
    private var staleLeft = 0
    private(set) var writes = 0
    private(set) var reads = 0
    /// How many reads after each write still answer the set from before it (a center that is
    /// late; stage 1b review v1, Codex B-1).
    var staleReadsAfterWrite = 0
    /// A center that never applies a write.
    var ignoresWrites = false

    init(_ categories: Set<UNNotificationCategory> = []) {
        stored = categories
    }

    var identifiers: [String] { lock.withLock { stored.map(\.identifier).sorted() } }

    func categories() async -> Set<UNNotificationCategory> {
        await Task.yield()
        return lock.withLock {
            reads += 1
            if staleLeft > 0 {
                staleLeft -= 1
                return previous
            }
            return stored
        }
    }

    func setCategories(_ categories: Set<UNNotificationCategory>) {
        lock.withLock {
            writes += 1
            guard !ignoresWrites else { return }
            previous = stored
            stored = categories
            staleLeft = staleReadsAfterWrite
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

    /// A center provider that must never be called: it counts its calls.
    private func countedProvider(_ reads: Reads) -> @Sendable () -> UNUserNotificationCenter {
        {
            reads.add()
            return UNUserNotificationCenter.current()
        }
    }

    /// A repository whose center provider must never be called.
    private func untouchedRepository(_ reads: Reads) -> NotificationRepositoryImpl {
        NotificationRepositoryImpl(centerProvider: countedProvider(reads))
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
        let manager = MacNotificationManager(repository: MockNotificationRepository(), categoryCenter: FakeNotificationCategoryCenter(),
                                             hasAppBundle: { false })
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
        let manager = MacNotificationManager(repository: repository, categoryCenter: FakeNotificationCategoryCenter())
        #expect(try await manager.requestPermission(options: [.alert], presenter: .applicationModal))

        repository.shouldFail = true
        repository.stubError = .permissionDenied
        #expect(try await manager.requestPermission(options: [.alert], presenter: .keyOrMainWindow) == false)

        // TB-6's VM runs (CP1): "Don't Allow" comes as granted false with UNError.notificationsNotAllowed: a denial.
        repository.stubError = .permissionRequestFailed(underlying: FailureDetail(domain: "UNErrorDomain", code: 1))
        #expect(try await manager.requestPermission(options: [.alert], presenter: .applicationModal) == false)

        // Every other failure of the system stays a failure.
        for detail in [FailureDetail(domain: "UNErrorDomain", code: 2), FailureDetail(domain: "NSCocoaErrorDomain", code: 1)] {
            repository.stubError = .permissionRequestFailed(underlying: detail)
            do {
                _ = try await manager.requestPermission(options: [.alert], presenter: .applicationModal)
                Issue.record("expected permissionRequestFailed for \(detail.domain) \(detail.code)")
            } catch {
                #expect(error.logName == "permissionRequestFailed")
            }
        }
    }

    /// The system's answers in the repository's 1.x meaning (K-9), and what the new and the 1.x requests make of them:
    /// "Don't Allow" (granted false with `UNError.notificationsNotAllowed`) is a failure for 1.x and `false` for the
    /// new request; another error is a failure for both; a grant is `true` for both.
    @MainActor
    @Test func theSystemsDenialIsFalseOnlyForTheNewRequest() async throws {
        let denial = NSError(domain: UNErrorDomain, code: UNError.Code.notificationsNotAllowed.rawValue)
        let other = NSError(domain: UNErrorDomain, code: UNError.Code.attachmentInvalidURL.rawValue)
        let repositoryDenial = NotificationRepositoryImpl.requestResult(granted: false, error: denial)
        guard case .failure(.permissionRequestFailed(let detail)) = repositoryDenial else {
            Issue.record("the 1.x meaning of the system's denial is permissionRequestFailed")
            return
        }
        #expect(detail == FailureDetail(domain: UNErrorDomain, code: 1))
        guard case .failure(.permissionRequestFailed) = NotificationRepositoryImpl.requestResult(granted: false, error: other) else {
            Issue.record("another error is permissionRequestFailed")
            return
        }
        guard case .failure(.permissionDenied) = NotificationRepositoryImpl.requestResult(granted: false, error: nil) else {
            Issue.record("false without an error is permissionDenied")
            return
        }
        #expect(try NotificationRepositoryImpl.requestResult(granted: true, error: nil).get())

        // Through the manager over a repository that answers so.
        for (error, newAnswer) in [(denial, Optional(false)), (other, nil)] as [(NSError, Bool?)] {
            let repository = MockNotificationRepository()
            repository.shouldFail = true
            guard case .failure(let failure) = NotificationRepositoryImpl.requestResult(granted: false, error: error) else { continue }
            repository.stubError = failure
            let manager = MacNotificationManager(repository: repository, categoryCenter: FakeNotificationCategoryCenter())
            do {
                let answer = try await manager.requestPermission(options: [.alert], presenter: .applicationModal)
                #expect(answer == newAnswer, "\(error.code)")
            } catch {
                #expect(newAnswer == nil, "\(error.logName)")
            }
            // The 1.x request keeps the failure.
            let calls = Calls()
            manager.requestPermission { result in
                if case .failure(let failure) = result { calls.add(failure.logName) }
            }
            await waitUntil { !calls.all.isEmpty }
            #expect(calls.all == ["permissionRequestFailed"])
        }
        #expect((try? MacNotificationManager.newRequestAnswer(.success(true)).get()) == true)
    }

    /// The 1.x request keeps its meaning: a denial is a failure.
    @MainActor
    @Test func theOneXPermissionRequestKeepsTheDenialAsAFailure() async {
        let repository = MockNotificationRepository()
        repository.shouldFail = true
        repository.stubError = .permissionDenied
        let manager = MacNotificationManager(repository: repository, categoryCenter: FakeNotificationCategoryCenter())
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
        let manager = MacNotificationManager(repository: repository, categoryCenter: FakeNotificationCategoryCenter())
        #expect(try await manager.hasPermission() == expected)
        #expect(try await manager.getAuthorizationStatus() == status)
    }

    @Test func theAsyncFormsReturnWhatTheCallbacksDo() async throws {
        let repository = MockNotificationRepository()
        repository.stubScheduled = [ScheduledNotification(identifier: "s", title: "T", body: nil, trigger: nil)]
        repository.stubDelivered = [ActiveNotification(identifier: "d", title: "T", body: nil, date: Date())]
        let manager = MacNotificationManager(repository: repository, categoryCenter: FakeNotificationCategoryCenter())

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

    // MARK: SW-25 at the category center (stage 1b C7)

    /// The category center checks the app bundle right before it takes the center: without one,
    /// registering and removing fail with unavailableInProcess and the provider is never called,
    /// also when the manager's own entry check passed.
    @Test func theCategoryCenterDoesNotTouchTheCenterWithoutAnAppBundle() async {
        let reads = Reads()
        let center = ProvidedNotificationCategoryCenter(hasAppBundle: { false }, provider: countedProvider(reads))
        let manager = MacNotificationManager(repository: MockNotificationRepository(), categoryCenter: center,
                                             hasAppBundle: { true })
        for change in ["register", "remove"] {
            do {
                if change == "register" {
                    try await manager.registerCategory(NotificationCategory(id: "c", actions: []))
                } else {
                    try await manager.removeCategory(identifier: "c")
                }
                Issue.record("\(change): expected unavailableInProcess")
            } catch {
                #expect(error.logName == "unavailableInProcess", "\(change)")
            }
        }
        #expect(reads.value == 0, "the notification center was read")
    }

    /// The stage 1b VM case: the test process is the `xctest` tool, which has a bundle identifier
    /// but no `.app` folder, and touching the center stopped it. With the manager's entry check
    /// passed, the system's category center with its own check (the real one) fails without
    /// touching the center.
    @Test func theSystemsCategoryCenterDoesNotStopAProcessWithoutAnAppBundle() async {
        #expect(!NotificationProcess.hasAppBundle(), "the unit tests run in the xctest tool, not in an app")
        let reads = Reads()
        let manager = MacNotificationManager(repository: MockNotificationRepository(),
                                             categoryCenter: ProvidedNotificationCategoryCenter(provider: countedProvider(reads)),
                                             hasAppBundle: { true })
        do {
            try await manager.registerCategory(NotificationCategory(id: "c", actions: []))
            Issue.record("expected unavailableInProcess")
        } catch {
            #expect(error.logName == "unavailableInProcess")
        }
        #expect(reads.value == 0)
    }

    // MARK: SW-25 off the manager (stage 1b review v1, Codex A-2)

    /// Every public way to the center that does not go through the manager checks the app bundle:
    /// the deprecated permission helper at its entries, and the repository (also under the
    /// deprecated use cases) right before it takes the center. Without a bundle each completes
    /// with unavailableInProcess, the void operations do nothing, and the center is never read.
    @available(*, deprecated)
    @Test func theHelperTheRepositoryAndTheUseCasesDoNotTouchTheCenterWithoutAnAppBundle() async {
        let reads = Reads()
        let open = NotificationRepositoryImpl(centerProvider: countedProvider(reads), hasAppBundle: { true })
        let closed = NotificationRepositoryImpl(centerProvider: countedProvider(reads), hasAppBundle: { false })

        // The helper's own check, over a repository that would take the center.
        let helper = NotificationPermissionHelper(repository: open, hasAppBundle: { false })
        var names: [String] = []
        names.append(await Self.outcome { helper.requestPermission(completion: $0) })
        names.append(await Self.outcome { helper.getAuthorizationStatus(completion: $0) })
        names.append(await Self.outcome { helper.openNotificationSettings(completion: $0) })

        // The repository's check, through the helper's public initializer and the use cases.
        let publicHelper = NotificationPermissionHelper(repository: closed)
        names.append(await Self.outcome { publicHelper.requestPermission(completion: $0) })
        let content = NotificationContent(id: "a", title: "T")
        names.append(await Self.outcome { done in NotificationDispatchUseCases(repository: closed).show(content: content, trigger: .immediate) { result in Task { @MainActor in done(result) } } })
        names.append(await Self.outcome { done in NotificationQueryUseCases(repository: closed).getDelivered { result in Task { @MainActor in done(result) } } })
        names.append(await Self.outcome { done in NotificationScheduleUseCases(repository: closed).getScheduled { result in Task { @MainActor in done(result) } } })
        names.append(await Self.outcome { done in NotificationBadgeUseCases(repository: closed).setBadgeCount(1) { result in Task { @MainActor in done(result) } } })
        closed.removeAllPending()
        closed.removeDelivered(identifiers: ["a"])
        closed.setCategories([])

        #expect(names == Array(repeating: "unavailableInProcess", count: 8), "\(names)")
        #expect(reads.value == 0, "the notification center was read")
    }

    /// The case name a completion-style call ends with (`success` for a success).
    @MainActor
    private static func outcome<T: Sendable>(
        _ call: (@escaping @MainActor @Sendable (Result<T, NotificationDomainError>) -> Void) -> Void
    ) async -> String {
        await withCheckedContinuation { (continuation: CheckedContinuation<String, Never>) in
            call { result in
                switch result {
                case .success: continuation.resume(returning: "success")
                case .failure(let error): continuation.resume(returning: error.logName)
                }
            }
        }
    }

    // MARK: C ABI design part 2, MP2-10

    @MainActor
    final class Completions {
        private(set) var all: [String] = []
        func add(_ text: String) { all.append(text) }
    }

    /// One of the four removals with a completion, called by name.
    enum Removal: String, CaseIterable, Sendable {
        case cancelScheduled, cancelAllScheduled, removeDelivered, removeAllDelivered

        func run(on manager: MacNotificationManager,
                 _ completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void) {
            switch self {
            case .cancelScheduled: manager.cancelScheduled(identifier: "a", completion: completion)
            case .cancelAllScheduled: manager.cancelAllScheduled(completion: completion)
            case .removeDelivered: manager.removeDelivered(identifier: "b", completion: completion)
            case .removeAllDelivered: manager.removeAllDelivered(completion: completion)
            }
        }

        func calls(_ repository: MockNotificationRepository) -> Int {
            switch self {
            case .cancelScheduled: repository.removePendingCallCount
            case .cancelAllScheduled: repository.removeAllPendingCallCount
            case .removeDelivered: repository.removeDeliveredCallCount
            case .removeAllDelivered: repository.removeAllDeliveredCallCount
            }
        }
    }

    /// Where the stand-in's synchronous removal waits: the test sees it enter, holds it there and
    /// lets it return. `Sendable` without `@unchecked`: semaphores and an `Atomic`.
    final class RemovalGate: Sendable {
        private let entered = DispatchSemaphore(value: 0)
        private let release = DispatchSemaphore(value: 0)
        private let returned = Atomic<Bool>(false)

        /// Whether the removal has finished waiting (it then returns to the manager).
        var hasReturned: Bool { returned.load(ordering: .acquiring) }

        /// Called by the removal, on the caller's thread.
        func hold() {
            entered.signal()
            _ = release.wait(timeout: .now() + 10)
            returned.store(true, ordering: .releasing)
        }

        /// Waits off the main thread until the removal is inside its call; false after 5 seconds.
        func waitUntilEntered() async -> Bool {
            await withCheckedContinuation { continuation in
                DispatchQueue.global().async { continuation.resume(returning: self.entered.wait(timeout: .now() + 5) == .success) }
            }
        }

        func letReturn() {
            release.signal()
        }
    }

    /// MP2-10, called from a background thread as the C entry points do: while the system's
    /// synchronous removal has not returned, the completion is not called even with main free;
    /// after it returned, the completion is called once, on main. The order of the calls is what
    /// is promised, not the system's view.
    @MainActor
    @Test(arguments: Removal.allCases)
    func aRemovalFromTheBackgroundCompletesOnMainOnlyAfterItsCallReturned(_ removal: Removal) async {
        let gate = RemovalGate()
        let repository = MockNotificationRepository(duringRemoval: { gate.hold() })
        let manager = MacNotificationManager(repository: repository, categoryCenter: FakeNotificationCategoryCenter())
        let completions = Completions()
        let completion: @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void = { result in
            if case .failure(let error) = result {
                completions.add(error.logName)
            } else {
                completions.add("success returned=\(gate.hasReturned) main=\(Thread.isMainThread)")
            }
        }
        DispatchQueue.global().async { removal.run(on: manager, completion) }

        let entered = await gate.waitUntilEntered()
        #expect(entered, "the removal did not reach the repository")
        await drainMainQueue(times: 5)
        #expect(completions.all.isEmpty, "a completion came before the removal returned")
        #expect(!gate.hasReturned)

        gate.letReturn()
        let deadline = Date().addingTimeInterval(5)
        while completions.all.isEmpty, Date() < deadline { await drainMainQueue() }
        await drainMainQueue(times: 3)
        #expect(completions.all == ["success returned=true main=true"])
        #expect(removal.calls(repository) == 1)
        switch removal {
        case .cancelScheduled: #expect(repository.removePendingIdentifiers == ["a"])
        case .removeDelivered: #expect(repository.removeDeliveredIdentifiers == ["b"])
        case .cancelAllScheduled, .removeAllDelivered: break
        }
    }

    /// K-9 (TB-0 Codex v1 A-1): the 1.x removals stay as they were, so references to them keep
    /// their function types; the completion forms are separate overloads. This compiles the
    /// references and calls none of them.
    @MainActor
    @Test func theOneXRemovalsKeepTheirFunctionTypes() {
        let manager = MacNotificationManager(repository: MockNotificationRepository(), categoryCenter: FakeNotificationCategoryCenter())
        let cancelAll: () -> Void = manager.cancelAllScheduled
        let cancelOne: (String) -> Void = manager.cancelScheduled(identifier:)
        let removeAll: () -> Void = manager.removeAllDelivered
        let removeOne: (String) -> Void = manager.removeDelivered(identifier:)
        // Without a type the name still means the 1.x form (the completion forms are disfavoured).
        let unannotated = manager.cancelAllScheduled
        let withCompletion: (@escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void) -> Void
            = manager.cancelAllScheduled(completion:)
        _ = (cancelAll, cancelOne, removeAll, removeOne, withCompletion)
        let unannotatedType: () -> Void = unannotated
        _ = unannotatedType
    }

    /// Without an app bundle the removals with a completion do nothing and fail once.
    @MainActor
    @Test func theRemovalsWithoutAnAppBundleFailWithTheirCompletion() async {
        let repository = MockNotificationRepository()
        let manager = MacNotificationManager(repository: repository, categoryCenter: FakeNotificationCategoryCenter(),
                                             hasAppBundle: { false })
        let completions = Completions()
        let record: @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void = { result in
            if case .failure(let error) = result { completions.add(error.logName) } else { completions.add("success") }
        }
        manager.cancelScheduled(identifier: "a", completion: record)
        manager.cancelAllScheduled(completion: record)
        manager.removeDelivered(identifier: "a", completion: record)
        manager.removeAllDelivered(completion: record)
        let deadline = Date().addingTimeInterval(5)
        while completions.all.count < 4, Date() < deadline { await drainMainQueue() }
        await drainMainQueue(times: 3)

        #expect(completions.all == Array(repeating: "unavailableInProcess", count: 4))
        #expect(repository.removePendingCallCount + repository.removeAllPendingCallCount
                + repository.removeDeliveredCallCount + repository.removeAllDeliveredCallCount == 0)
    }

    // MARK: C ABI design part 2, MP2-21

    /// `isValid` is `false` only for the time intervals the system raises an exception for (the
    /// iOS rule): not above 0 (NaN included), or below 60 when repeating.
    @Test(arguments: [
        (NotificationTrigger.immediate, true),
        (.timeInterval(seconds: 1, repeats: false), true),
        (.timeInterval(seconds: 0.5, repeats: false), true),
        (.timeInterval(seconds: 0, repeats: false), false),
        (.timeInterval(seconds: -1, repeats: false), false),
        (.timeInterval(seconds: .nan, repeats: false), false),
        (.timeInterval(seconds: .infinity, repeats: false), true),
        (.timeInterval(seconds: 59.9, repeats: true), false),
        (.timeInterval(seconds: 60, repeats: true), true),
        (.calendar(dateComponents: DateComponents(), repeats: false), true),
        (.calendar(dateComponents: DateComponents(month: 13), repeats: true), true),
    ])
    func isValidIsFalseOnlyForTheTriggersTheSystemRaisesFor(trigger: NotificationTrigger, expected: Bool) {
        #expect(trigger.isValid == expected)
    }

    /// The repository refuses such a trigger before it takes the center, on every path to `add`.
    @Test func theRepositoryRefusesAnInvalidTriggerBeforeTheCenter() async {
        let reads = Reads()
        let repository = NotificationRepositoryImpl(centerProvider: countedProvider(reads), hasAppBundle: { true })
        let content = NotificationContent(id: "a", title: "T")
        for trigger in [NotificationTrigger.timeInterval(seconds: .nan, repeats: false), .timeInterval(seconds: 59.9, repeats: true)] {
            let result = await withCheckedContinuation { (continuation: CheckedContinuation<Result<Void, NotificationDomainError>, Never>) in
                repository.add(content: content, trigger: trigger) { continuation.resume(returning: $0) }
            }
            guard case .failure(.invalidTrigger) = result else {
                Issue.record("expected invalidTrigger for \(NotificationRepositoryImpl.triggerName(trigger))")
                continue
            }
        }
        #expect(reads.value == 0, "the notification center was read")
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

    /// Stage 1b review v1, Codex B-1: a center that answers late is read again until the change
    /// shows; one that never applies it fails the change instead of reporting it applied.
    @Test func aChangeIsReadBackBeforeItCompletes() async throws {
        let late = FakeNotificationCategoryCenter()
        late.staleReadsAfterWrite = 1
        let manager = MacNotificationManager(repository: MockNotificationRepository(), categoryCenter: late)
        try await manager.registerCategory(NotificationCategory(id: "lib", actions: []))
        #expect(late.identifiers == ["lib"])

        let deaf = FakeNotificationCategoryCenter()
        deaf.ignoresWrites = true
        let failing = MacNotificationManager(repository: MockNotificationRepository(), categoryCenter: deaf)
        do {
            try await failing.registerCategory(NotificationCategory(id: "lib", actions: []))
            Issue.record("expected invalidCategory")
        } catch {
            // Told apart from a check that failed before writing (v2, Claude B-2).
            guard case .invalidCategory(let reason) = error else {
                Issue.record("expected invalidCategory, got \(error.logName)")
                return
            }
            #expect(reason == NotificationCategoryQueue.notReadBackReason)
            // MP2-23: the public reading of the same.
            #expect(error.isCategoryNotReadBack)
        }
        #expect(deaf.reads == 1 + NotificationCategoryQueue.readBackAttempts)
    }

    /// A replacement that keeps the identifier and the action identifiers but changes a title, an
    /// option or the kind of an action is not taken as applied when the old one is read back.
    @Test func theReadBackComparesEveryValue() {
        func category(id: String = "a", title: String = "A", foreground: Bool = false, textInput: Bool = false) -> UNNotificationCategory {
            NotificationCategoryQueue.makeUNCategory(from: NotificationCategory(
                id: "c", actions: [NotificationAction(id: id, title: title, isForeground: foreground, isTextInput: textInput)]))
        }
        let written = category()
        #expect(NotificationCategoryQueue.isReadBack(written, identifier: "c", in: [category()]))
        #expect(!NotificationCategoryQueue.isReadBack(written, identifier: "c", in: [category(title: "B")]))
        #expect(!NotificationCategoryQueue.isReadBack(written, identifier: "c", in: [category(foreground: true)]))
        #expect(!NotificationCategoryQueue.isReadBack(written, identifier: "c", in: [category(textInput: true)]))
        // A separator inside a value does not make two categories equal (v2, Codex B-1).
        #expect(!NotificationCategoryQueue.isReadBack(category(id: "a|b", title: "c"), identifier: "c",
                                                      in: [category(id: "a", title: "b|c")]))
        #expect(NotificationCategoryQueue.isReadBack(nil, identifier: "c", in: []))
        #expect(!NotificationCategoryQueue.isReadBack(nil, identifier: "c", in: [written]))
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
