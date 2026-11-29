//
//  ClipboardCancellableDetectionTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
@testable import MacLibrary

/// The `requestBox:` forms of the detections and `cancelLoad(_:)` (SW-15, Swift design 8.6), and
/// the mapping of a refused detection (1a-11). The manager runs over `MockClipboardRepository`,
/// whose detections wait on a gate the test opens; no pasteboard is touched.
@Suite("Clipboard cancellable detection")
@MainActor
struct ClipboardCancellableDetectionTests {

    @MainActor
    final class Gate {
        private var waiters: [CheckedContinuation<Void, Never>] = []
        private(set) var waiting = 0

        func wait() async {
            waiting += 1
            await withCheckedContinuation { waiters.append($0) }
        }

        func open() {
            let pending = waiters
            waiters.removeAll()
            for waiter in pending { waiter.resume() }
        }
    }

    @MainActor
    final class Calls {
        private(set) var all: [String] = []
        func add(_ isSuccess: Bool, _ code: Int) { all.append(isSuccess ? "success" : "error \(code)") }
    }

    private func makeManager() -> (MacClipboardManager, MockClipboardRepository) {
        let repository = MockClipboardRepository()
        let typeValidator = MockClipboardTypeIdentifierValidating()
        let useCases = ClipboardUseCases(repository: repository, registry: MockClipboardPromiseRegistry(),
                                         typeValidator: typeValidator)
        let manager = MacClipboardManager(coordinator: ClipboardSystemCoordinator(), useCases: useCases,
                                          typeValidator: typeValidator)
        return (manager, repository)
    }

    private func waitUntil(_ condition: @MainActor () -> Bool) async {
        let deadline = Date().addingTimeInterval(5)
        while !condition(), Date() < deadline {
            await drainMainQueue()
            try? await Task.sleep(nanoseconds: 10_000_000)
        }
    }

    @Test("a detection with a box answers once when not cancelled")
    func answersWhenNotCancelled() async throws {
        let (manager, _) = makeManager()
        let values = try await manager.detectValues([.probableWebURL], requestBox: RequestBox())
        #expect(values == ClipboardDetectedValues(patterns: []))
    }

    @Test("cancelling a waiting detection completes it at once and drops the late answer")
    func cancelWhileWaiting() async {
        let (manager, repository) = makeManager()
        let gate = Gate()
        repository.detectionGate = { await gate.wait() }
        let calls = Calls()
        let box = RequestBox()

        manager.detectPatterns([.probableWebURL], requestBox: box) { isSuccess, _, code, _ in calls.add(isSuccess, code) }
        await waitUntil { gate.waiting == 1 }
        manager.cancelLoad(box)
        await waitUntil { !calls.all.isEmpty }
        #expect(calls.all == ["error \(ClipboardError.cancelled.errorCode)"])

        // The system's late answer changes nothing.
        gate.open()
        await drainMainQueue(times: 3)
        #expect(calls.all == ["error \(ClipboardError.cancelled.errorCode)"])
    }

    @Test("the async form throws cancelled when cancelled from another thread")
    func cancelFromAnotherThread() async {
        let (manager, repository) = makeManager()
        let gate = Gate()
        repository.detectionGate = { await gate.wait() }
        let box = RequestBox()
        let task = Task { @MainActor in try await manager.detectMetadata(requestBox: box) }
        await waitUntil { gate.waiting == 1 }
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            Thread.detachNewThread {
                manager.cancelLoad(box)
                continuation.resume()
            }
        }
        do {
            _ = try await task.value
            Issue.record("expected cancelled")
        } catch {
            #expect(error as? ClipboardError == .cancelled)
        }
        gate.open()
    }

    @Test("a cancellation before the detection never starts it")
    func cancelBeforeStart() async {
        let (manager, repository) = makeManager()
        let box = RequestBox()
        manager.cancelLoad(box)
        let calls = Calls()

        manager.detectValues([.probableWebURL], requestBox: box) { isSuccess, _, code, _ in calls.add(isSuccess, code) }
        await waitUntil { !calls.all.isEmpty }
        await drainMainQueue(times: 3)
        #expect(calls.all == ["error \(ClipboardError.cancelled.errorCode)"])
        #expect(repository.detectionCallCount == 0)
    }

    /// Stage 1b review v1, Codex A-3: accepted and then cancelled in the same main-actor turn,
    /// before the task that runs the detection started. The detection is never called and the
    /// cancellation completes once.
    @Test("a cancellation right after the call never starts the detection")
    func cancelRightAfterTheCall() async {
        let (manager, repository) = makeManager()
        let box = RequestBox()
        let calls = Calls()

        manager.detectPatterns([.probableWebURL], requestBox: box) { isSuccess, _, code, _ in calls.add(isSuccess, code) }
        manager.cancelLoad(box)
        await waitUntil { !calls.all.isEmpty }
        await drainMainQueue(times: 3)
        try? await Task.sleep(nanoseconds: 50_000_000)
        await drainMainQueue(times: 3)
        #expect(calls.all == ["error \(ClipboardError.cancelled.errorCode)"])
        #expect(repository.detectionCallCount == 0)
    }

    @Test("a box already used fails the second request only")
    func reusedBox() async {
        let (manager, repository) = makeManager()
        let gate = Gate()
        repository.detectionGate = { await gate.wait() }
        let box = RequestBox()
        let first = Calls(), second = Calls()

        manager.detectPatterns([.probableWebURL], requestBox: box) { isSuccess, _, code, _ in first.add(isSuccess, code) }
        manager.detectPatterns([.probableWebURL], requestBox: box) { isSuccess, _, code, _ in second.add(isSuccess, code) }
        await waitUntil { !second.all.isEmpty }
        #expect(second.all == ["error \(ClipboardError.invalidConfiguration("").errorCode)"])
        #expect(first.all.isEmpty)
        gate.open()
        await waitUntil { !first.all.isEmpty }
        #expect(first.all == ["success"])
    }

    @Test("a failure of the detection passes through once")
    func failurePassesThrough() async {
        let (manager, repository) = makeManager()
        repository.shouldFail = .detectionDenied
        do {
            _ = try await manager.detectValues([.probableWebURL], requestBox: RequestBox())
            Issue.record("expected detectionDenied")
        } catch {
            #expect(error as? ClipboardError == .detectionDenied)
        }
    }

    // MARK: the refusal (1a-11)

    @Test("67587 and NSUserCancelledError are refusals; other errors are failures")
    func refusalMapping() {
        #expect(ClipboardRepositoryImpl.detectionError(from: NSError(domain: NSCocoaErrorDomain, code: 67587)) == .detectionDenied)
        #expect(ClipboardRepositoryImpl.detectionError(from: NSError(domain: NSCocoaErrorDomain, code: NSUserCancelledError)) == .detectionDenied)
        #expect(ClipboardRepositoryImpl.detectionError(from: CancellationError()) == .cancelled)
        if case .detectionFailed = ClipboardRepositoryImpl.detectionError(from: NSError(domain: "other", code: 67587)) {} else {
            Issue.record("67587 of another domain is not a refusal")
        }
        if case .detectionFailed = ClipboardRepositoryImpl.detectionError(from: NSError(domain: NSCocoaErrorDomain, code: 1)) {} else {
            Issue.record("another Cocoa error is not a refusal")
        }
    }
}
