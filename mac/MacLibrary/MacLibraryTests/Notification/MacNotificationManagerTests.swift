//
//  MacNotificationManagerTests.swift
//  MacLibraryTests
//
import Foundation
import Testing
@testable import MacLibrary

/// Completion contract of `MacNotificationManager` (stage 0e): started from a background thread,
/// each operation's `@MainActor @Sendable` completion arrives on the main thread exactly once, on
/// the success and the failure path. Uses `MockNotificationRepository`, so nothing reaches the
/// notification center. `openNotificationSettings` is not covered (it opens System Settings).
struct MacNotificationManagerTests {

    private func makeManager(shouldFail: Bool = false,
                             categoryCenter: any NotificationCategoryCenter = FakeNotificationCategoryCenter()) -> MacNotificationManager {
        let repo = MockNotificationRepository()
        repo.shouldFail = shouldFail
        return MacNotificationManager(repository: repo, categoryCenter: categoryCenter)
    }

    private let content = NotificationContent(id: "test-id", title: "Hello")
    private let invalidContent = NotificationContent(id: "", title: "Hello")

    @Test(arguments: [false, true])
    func showCompletesOnMainOnce(shouldFail: Bool) async throws {
        let manager = makeManager(shouldFail: shouldFail)
        let content = content
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.show(content: content) { _ in recorder.record() }
        }
        #expect(flags == [true])
    }

    @Test func showValidationFailureCompletesOnMainOnce() async throws {
        let manager = makeManager()
        let content = invalidContent
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.show(content: content) { result in
                if case .failure = result {} else { Issue.record("Expected failure") }
                recorder.record()
            }
        }
        #expect(flags == [true])
    }

    @Test func updateCompletesOnMainOnce() async throws {
        let manager = makeManager()
        let content = content
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.update(identifier: "test-id", content: content) { _ in recorder.record() }
        }
        #expect(flags == [true])
    }

    @Test(arguments: [false, true])
    func scheduleCompletesOnMainOnce(shouldFail: Bool) async throws {
        let manager = makeManager(shouldFail: shouldFail)
        let content = content
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.schedule(content: content, trigger: .timeInterval(seconds: 60, repeats: false)) { _ in recorder.record() }
        }
        #expect(flags == [true])
    }

    @Test func getScheduledCompletesOnMainOnce() async throws {
        let manager = makeManager()
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.getScheduled { _ in recorder.record() }
        }
        #expect(flags == [true])
    }

    @Test func getDeliveredCompletesOnMainOnce() async throws {
        let manager = makeManager()
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.getDelivered { _ in recorder.record() }
        }
        #expect(flags == [true])
    }

    @Test(arguments: [false, true])
    func requestPermissionCompletesOnMainOnce(shouldFail: Bool) async throws {
        let manager = makeManager(shouldFail: shouldFail)
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.requestPermission { _ in recorder.record() }
        }
        #expect(flags == [true])
    }

    @Test func getAuthorizationStatusCompletesOnMainOnce() async throws {
        let manager = makeManager()
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.getAuthorizationStatus { _ in recorder.record() }
        }
        #expect(flags == [true])
    }

    @Test(arguments: ["cat-1", ""])
    func registerCategoryCompletesOnMainOnce(id: String) async throws {
        // The categories go to an in-memory center (C7: the default reached the real center).
        let manager = makeManager(categoryCenter: FakeNotificationCategoryCenter())
        let category = NotificationCategory(id: id, actions: [])
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.registerCategory(category) { _ in recorder.record() }
        }
        #expect(flags == [true])
    }

    @Test func removeCategoryCompletesOnMainOnce() async throws {
        let manager = makeManager(categoryCenter: FakeNotificationCategoryCenter())
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.removeCategory(identifier: "cat-1") { _ in recorder.record() }
        }
        #expect(flags == [true])
    }

    @Test(arguments: [false, true])
    func setBadgeCountCompletesOnMainOnce(shouldFail: Bool) async throws {
        let manager = makeManager(shouldFail: shouldFail)
        let flags = try await MainThreadCallRecorder.run { recorder in
            manager.setBadgeCount(1) { _ in recorder.record() }
        }
        #expect(flags == [true])
    }

    /// The action handler properties can be written on one thread and read on another
    /// (deprecated since 2.0.0; still kept working).
    @available(*, deprecated)
    @Test func actionHandlersCanBeSetFromAnotherThread() async {
        let manager = makeManager()
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            DispatchQueue.global().async {
                manager.setActionReceivedHandler { _, _, _ in }
                manager.setTextInputActionReceivedHandler { _, _, _, _ in }
                continuation.resume()
            }
        }
        #expect(manager.onActionReceived != nil)
        #expect(manager.onTextInputActionReceived != nil)
        manager.onActionReceived = nil
        #expect(manager.onActionReceived == nil)
    }
}
