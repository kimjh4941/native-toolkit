//
//  NotificationScheduleUseCasesTests.swift
//  MacLibraryTests
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import Testing
@testable import MacLibrary

struct NotificationScheduleUseCasesTests {

    private func makeUseCase(repo: MockNotificationRepository) -> NotificationScheduleUseCases {
        NotificationScheduleUseCases(port: repo)
    }

    private func validContent(id: String = "sched-id") -> NotificationContent {
        NotificationContent(id: id, title: "Schedule Test")
    }

    // MARK: - schedule: success

    @Test func scheduleSuccessWithTimeInterval() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let result = Captured<Result<Void, NotificationDomainError>>()
        useCase.schedule(content: validContent(), trigger: .timeInterval(seconds: 60, repeats: false)) { result.value = $0 }
        #expect(repo.addCallCount == 1)
        if case .success = result.value! {} else { Issue.record("Expected success") }
    }

    // MARK: - schedule: rejects immediate trigger

    @Test func scheduleRejectsImmediateTrigger() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let errorCode = Captured<Int>()
        useCase.schedule(content: validContent(), trigger: .immediate) { r in
            if case .failure(let e) = r { errorCode.value = e.errorCode }
        }
        #expect(errorCode.value == 1102)
        #expect(repo.addCallCount == 0)
    }

    // MARK: - schedule: the id must be the whole string

    /// A line break before or after a valid id is rejected. This pins the behaviour; the `^...$`
    /// pattern of 1.x rejected these ids too (VM, 2026-12-05).
    @Test(arguments: ["abc\n", "abc\r\n", "\nabc"])
    func scheduleFailsOnIdWithLineBreak(id: String) {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let errorCode = Captured<Int>()
        useCase.schedule(content: validContent(id: id), trigger: .timeInterval(seconds: 60, repeats: false)) { r in
            if case .failure(let e) = r { errorCode.value = e.errorCode }
        }
        #expect(errorCode.value == 1101)
        #expect(repo.addCallCount == 0)
    }

    @Test(arguments: ["a", "abc-DEF_012", String(repeating: "a", count: 128)])
    func scheduleAcceptsValidId(id: String) {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let result = Captured<Result<Void, NotificationDomainError>>()
        useCase.schedule(content: validContent(id: id), trigger: .timeInterval(seconds: 60, repeats: false)) { result.value = $0 }
        #expect(repo.addCallCount == 1)
        if case .success = result.value {} else { Issue.record("Expected success") }
    }

    // MARK: - cancelScheduled / cancelAllScheduled

    @Test func cancelScheduledCallsRemovePending() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        useCase.cancelScheduled(identifier: "sched-id")
        #expect(repo.removePendingCallCount == 1)
        #expect(repo.removePendingIdentifiers == ["sched-id"])
    }

    @Test func cancelAllScheduledCallsRemoveAllPending() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        useCase.cancelAllScheduled()
        #expect(repo.removeAllPendingCallCount == 1)
    }

    // MARK: - getScheduled

    @Test func getScheduledSuccessReturnsEmpty() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let notifications = Captured<[ScheduledNotification]>()
        useCase.getScheduled { r in
            if case .success(let list) = r { notifications.value = list }
        }
        #expect(notifications.value != nil)
        #expect(notifications.value?.isEmpty == true)
    }

    @Test func getScheduledPropagatesQueryFailure() {
        let repo = MockNotificationRepository()
        repo.shouldFail = true
        repo.stubError = .addFailed(underlying: FailureDetail(domain: "t", code: 0))
        let useCase = makeUseCase(repo: repo)
        let errorCode = Captured<Int>()
        useCase.getScheduled { r in
            if case .failure(let e) = r { errorCode.value = e.errorCode }
        }
        // The repository's own failure comes through unchanged (`queryFailed` (1203) was removed in
        // C6: nothing made it; the stub fails with addFailed).
        #expect(errorCode.value == 1201)
    }
}
