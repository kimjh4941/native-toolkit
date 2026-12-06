//
//  NotificationDispatchUseCasesTests.swift
//  MacLibraryTests
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import Testing
@testable import MacLibrary

struct NotificationDispatchUseCasesTests {

    private func makeUseCase(repo: MockNotificationRepository) -> NotificationDispatchUseCases {
        NotificationDispatchUseCases(port: repo)
    }

    private func validContent(id: String = "test-id") -> NotificationContent {
        NotificationContent(id: id, title: "Hello")
    }

    // MARK: - show: success

    @Test func showSuccessCallsAdd() async throws {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let result = Captured<Result<Void, NotificationDomainError>>()
        useCase.show(content: validContent(), trigger: .immediate) { result.value = $0 }
        #expect(repo.addCallCount == 1)
        if case .success = result.value! {} else { Issue.record("Expected success") }
    }

    // MARK: - show: invalid content

    @Test func showFailsOnEmptyTitle() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let content = NotificationContent(id: "id", title: "")
        let errorCode = Captured<Int>()
        useCase.show(content: content, trigger: .immediate) { r in
            if case .failure(let e) = r { errorCode.value = e.errorCode }
        }
        #expect(errorCode.value == 1101)
        #expect(repo.addCallCount == 0)
    }

    @Test func showFailsOnInvalidId() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let content = NotificationContent(id: "invalid id!", title: "Title")
        let errorCode = Captured<Int>()
        useCase.show(content: content, trigger: .immediate) { r in
            if case .failure(let e) = r { errorCode.value = e.errorCode }
        }
        #expect(errorCode.value == 1101)
    }

    /// The id must be the whole string: a line break before or after a valid id is rejected.
    /// This pins the behaviour; the `^...$` pattern of 1.x rejected these ids too (VM, 2026-12-05).
    @Test(arguments: ["abc\n", "abc\r\n", "\nabc"])
    func showFailsOnIdWithLineBreak(id: String) {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let errorCode = Captured<Int>()
        useCase.show(content: validContent(id: id), trigger: .immediate) { r in
            if case .failure(let e) = r { errorCode.value = e.errorCode }
        }
        #expect(errorCode.value == 1101)
        #expect(repo.addCallCount == 0)
    }

    @Test(arguments: ["a", "abc-DEF_012", String(repeating: "a", count: 128)])
    func showAcceptsValidId(id: String) {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let result = Captured<Result<Void, NotificationDomainError>>()
        useCase.show(content: validContent(id: id), trigger: .immediate) { result.value = $0 }
        #expect(repo.addCallCount == 1)
        if case .success = result.value {} else { Issue.record("Expected success") }
    }

    @Test func showFailsOnTriggerBelowOneSecond() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let errorCode = Captured<Int>()
        useCase.show(content: validContent(), trigger: .timeInterval(seconds: 0.5, repeats: false)) { r in
            if case .failure(let e) = r { errorCode.value = e.errorCode }
        }
        #expect(errorCode.value == 1102)
    }

    // MARK: - show: repository failure

    @Test func showPropagatesRepositoryError() {
        let repo = MockNotificationRepository()
        repo.shouldFail = true
        repo.stubError = .addFailed(underlying: FailureDetail(domain: "t", code: 0))
        let useCase = makeUseCase(repo: repo)
        let errorCode = Captured<Int>()
        useCase.show(content: validContent(), trigger: .immediate) { r in
            if case .failure(let e) = r { errorCode.value = e.errorCode }
        }
        #expect(errorCode.value == 1201)
    }

    // MARK: - update: success

    @Test func updateSuccessCallsAdd() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let result = Captured<Result<Void, NotificationDomainError>>()
        useCase.update(identifier: "test-id", content: validContent(), trigger: .immediate) { result.value = $0 }
        #expect(repo.addCallCount == 1)
        if case .success = result.value! {} else { Issue.record("Expected success") }
    }

    // MARK: - update: invalid content

    @Test func updateFailsOnInvalidContent() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let bad = NotificationContent(id: "id", title: "")
        let errorCode = Captured<Int>()
        useCase.update(identifier: "id", content: bad, trigger: .immediate) { r in
            if case .failure(let e) = r { errorCode.value = e.errorCode }
        }
        #expect(errorCode.value == 1101)
        #expect(repo.addCallCount == 0)
    }
}
