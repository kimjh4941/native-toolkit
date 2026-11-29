//
//  NotificationQueryUseCasesTests.swift
//  MacLibraryTests
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import Testing
@testable import MacLibrary

struct NotificationQueryUseCasesTests {

    private func makeUseCase(repo: MockNotificationRepository) -> NotificationQueryUseCases {
        NotificationQueryUseCases(port: repo)
    }

    // MARK: - getDelivered

    @Test func getDeliveredSuccessReturnsEmpty() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        let notifications = Captured<[ActiveNotification]>()
        useCase.getDelivered { r in
            if case .success(let list) = r { notifications.value = list }
        }
        #expect(notifications.value != nil)
        #expect(notifications.value?.isEmpty == true)
    }

    @Test func getDeliveredPropagatesQueryFailure() {
        let repo = MockNotificationRepository()
        repo.shouldFail = true
        repo.stubError = .addFailed(underlying: FailureDetail(domain: "t", code: 0))
        let useCase = makeUseCase(repo: repo)
        let errorCode = Captured<Int>()
        useCase.getDelivered { r in
            if case .failure(let e) = r { errorCode.value = e.errorCode }
        }
        // The repository's own failure comes through unchanged (`queryFailed` (1203) was removed in
        // C6: nothing made it; the stub fails with addFailed).
        #expect(errorCode.value == 1201)
    }

    // MARK: - removeDelivered

    @Test func removeDeliveredCallsRepositoryWithIdentifier() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        useCase.removeDelivered(identifier: "notif-123")
        #expect(repo.removeDeliveredCallCount == 1)
        #expect(repo.removeDeliveredIdentifiers == ["notif-123"])
    }

    // MARK: - removeAllDelivered

    @Test func removeAllDeliveredCallsRepository() {
        let repo = MockNotificationRepository()
        let useCase = makeUseCase(repo: repo)
        useCase.removeAllDelivered()
        #expect(repo.removeAllDeliveredCallCount == 1)
    }
}
