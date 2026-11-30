//
//  ShareRequestTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
@testable import MacLibrary

/// The 2.0.0 picker requests of `MacShareManager` (Swift design 8.2; SW-11, SW-13; MM-5). The
/// manager is built with a repository stand-in (no window is resolved, no picker is shown) and
/// its own presentation queue on the main run loop.
@MainActor
struct ShareRequestTests {

    /// A repository whose picker stays "open" until the test lets it finish.
    @MainActor
    final class GatedRepository: ShareRepository {
        private(set) var presented = 0
        private var gates: [CheckedContinuation<Void, Never>] = []

        func presentPicker(content: ShareContent) async throws -> ShareResult {
            presented += 1
            await withCheckedContinuation { gates.append($0) }
            return ShareResult(completed: true, serviceName: "Stand-in")
        }

        func performService(content: ShareContent, serviceName: String) async throws -> ShareResult {
            ShareResult(completed: true, serviceName: serviceName)
        }

        func canPerformService(content: ShareContent, serviceName: String) async throws -> Bool { true }

        /// Lets every open picker finish.
        func release() {
            let pending = gates
            gates.removeAll()
            for gate in pending { gate.resume() }
        }
    }

    @MainActor
    final class Results {
        private(set) var all: [String] = []
        func add(_ result: Result<ShareResult, ShareError>) {
            switch result {
            case .success(let result): all.append("success(\(result.completed))")
            case .failure(let error): all.append(error.logName)
            }
        }
    }

    private func waitUntil(_ condition: @MainActor () -> Bool) async {
        let deadline = Date().addingTimeInterval(5)
        while !condition(), Date() < deadline {
            await drainMainQueue()
            try? await Task.sleep(nanoseconds: 10_000_000)
        }
    }

    /// Two picker requests at the same time: the second completes once with alreadyInProgress
    /// while the first is shown, the first completes once when it ends. Only one picker is
    /// presented. The order of the two completions is not checked (it is not guaranteed; MM-5).
    @Test func aSecondShareCompletesOnceWithAlreadyInProgress() async {
        let repository = GatedRepository()
        let manager = MacShareManager(repository: repository)
        let results = Results()
        let content = ShareContent(items: [.text("hi")])

        manager.share(content: content) { results.add($0) }
        manager.share(content: content) { results.add($0) }
        await waitUntil { results.all.count == 1 && repository.presented == 1 }
        #expect(results.all == ["alreadyInProgress"])

        repository.release()
        await waitUntil { results.all.count == 2 }
        await drainMainQueue(times: 3)
        #expect(results.all.sorted() == ["alreadyInProgress", "success(true)"])
        #expect(repository.presented == 1)
    }

    /// After a share ended, the next one is accepted.
    @Test func aShareAfterTheFirstEndedIsShown() async {
        let repository = GatedRepository()
        let manager = MacShareManager(repository: repository)
        let results = Results()
        let content = ShareContent(items: [.text("hi")])

        manager.share(content: content) { results.add($0) }
        await waitUntil { repository.presented == 1 }
        repository.release()
        await waitUntil { results.all.count == 1 }

        manager.share(content: content) { results.add($0) }
        await waitUntil { repository.presented == 2 }
        repository.release()
        await waitUntil { results.all.count == 2 }
        #expect(results.all == ["success(true)", "success(true)"])
    }

    @Test func emptyContentFailsOnceWithoutPresenting() async throws {
        let repository = GatedRepository()
        let manager = MacShareManager(repository: repository)
        do {
            _ = try await manager.share(content: ShareContent(items: []), presenter: .keyOrMainWindow, anchor: .presenter)
            Issue.record("expected noValidItems")
        } catch {
            #expect(error.logName == "noValidItems")
        }
        #expect(repository.presented == 0)
    }

    /// The 1.x async form goes through the same queue (and reports the same result).
    @Test func theOneXAsyncFormGoesThroughTheQueue() async throws {
        let repository = GatedRepository()
        let manager = MacShareManager(repository: repository)
        let task = Task { try await manager.share(content: ShareContent(items: [.text("hi")])) }
        await waitUntil { repository.presented == 1 }
        repository.release()
        let result = try await task.value
        #expect(result.completed)
    }

    // MARK: the named service (C ABI design part 2, MP2-20)

    @Test func aNamedServiceGoesThroughTheQueueAndCompletes() async throws {
        let manager = MacShareManager(repository: GatedRepository())
        let result = try await manager.shareViaService(content: ShareContent(items: [.text("hi")]), serviceName: "svc",
                                                       presenter: .keyOrMainWindow)
        #expect(result.completed)
        #expect(result.serviceName == "svc")
    }

    /// A named service follows the picker's acceptance rule: while another share was accepted and
    /// has not completed, it completes once with alreadyInProgress at once; afterwards it runs.
    @Test func aNamedServiceIsRefusedWhileAShareIsInProgress() async throws {
        let repository = GatedRepository()
        let manager = MacShareManager(repository: repository)
        let picker = Results()
        manager.share(content: ShareContent(items: [.text("hi")]), presenter: .keyOrMainWindow, anchor: .presenter) { picker.add($0) }
        await waitUntil { repository.presented == 1 }

        let named = Results()
        manager.shareViaService(content: ShareContent(items: [.text("hi")]), serviceName: "svc",
                                presenter: .keyOrMainWindow) { named.add($0) }
        await waitUntil { !named.all.isEmpty }
        #expect(named.all == ["alreadyInProgress"])
        #expect(picker.all.isEmpty)

        repository.release()
        await waitUntil { !picker.all.isEmpty }
        #expect(picker.all == ["success(true)"])
        let again = try await manager.shareViaService(content: ShareContent(items: [.text("hi")]), serviceName: "svc",
                                                      presenter: .keyOrMainWindow)
        #expect(again.completed)
    }

    @Test func aNamedServiceWithoutItemsFailsOnce() async {
        let manager = MacShareManager(repository: GatedRepository())
        do {
            _ = try await manager.shareViaService(content: ShareContent(items: []), serviceName: "svc", presenter: .keyOrMainWindow)
            Issue.record("expected noValidItems")
        } catch {
            #expect(error.logName == "noValidItems")
        }
    }

    // MARK: the named service through the library's path (TB-0 Codex v1 B-1)

    /// The presenter of `ShareRepositoryImpl`, standing in for the system's sharing service: a named service
    /// waits until the test lets it finish. No picker is shown.
    @MainActor
    final class GatedServicePresenter: SharePickerPresenting {
        private(set) var performed = 0
        private var gates: [CheckedContinuation<Void, Never>] = []

        func presentPicker(items: [Any], excludedServiceTitles: [String], target: ShareAnchorTarget,
                           pickerClosed: @escaping @MainActor @Sendable () -> Void) async throws -> ShareResult {
            Issue.record("no picker is presented by these tests")
            throw ShareError.noPresenter
        }

        func performService(items: [Any], serviceName: String, recipients: [String], subject: String?) async throws -> ShareResult {
            performed += 1
            await withCheckedContinuation { gates.append($0) }
            return ShareResult(completed: true, serviceName: serviceName)
        }

        func canPerform(items: [Any], serviceName: String) async -> Bool { true }

        func release() {
            let pending = gates
            gates.removeAll()
            for gate in pending { gate.resume() }
        }
    }

    /// A manager on the library's named-service path (`ShareRepositoryImpl.performService` with
    /// its presenter check and its `serviceStarting`), over a stand-in presenter, a fake app state
    /// and a queue whose run-loop blocks the test runs.
    @MainActor
    private struct NamedServiceRig {
        let presenter: GatedServicePresenter
        let app: PresenterResolverTests.FakeEnvironment
        let runLoop: ModalPresentationQueueTests.FakeEnvironment
        let events = ModalPresentationQueueTests.EventLog()
        let queue: ModalPresentationQueue
        let manager: MacShareManager

        init() {
            let presenter = GatedServicePresenter()
            let app = PresenterResolverTests.FakeEnvironment()
            let runLoop = ModalPresentationQueueTests.FakeEnvironment()
            let queue = ModalPresentationQueue(environment: runLoop)
            app.keyWindow = app.window()
            self.presenter = presenter
            self.app = app
            self.runLoop = runLoop
            self.queue = queue
            self.manager = MacShareManager(namedServiceRepository: ShareRepositoryImpl(presenter: presenter),
                                           environment: { app }, queue: queue)
        }

        /// The main queue and the run-loop blocks, until `condition` holds (5 seconds at most).
        func pump(until condition: @MainActor () -> Bool) async {
            let deadline = Date().addingTimeInterval(5)
            repeat {
                await drainMainQueue()
                runLoop.runBlocks()
                try? await Task.sleep(nanoseconds: 5_000_000)
            } while !condition() && Date() < deadline
        }
    }

    private static var hi: ShareContent { ShareContent(items: [.text("hi")]) }

    /// `.foreground` in the background: notForeground, and the service is never performed.
    @Test func aNamedServiceForTheForegroundInTheBackgroundIsNotPerformed() async {
        let rig = NamedServiceRig()
        rig.app.isApplicationActive = false
        let results = Results()
        rig.manager.shareViaService(content: Self.hi, serviceName: "svc", presenter: .foreground) { results.add($0) }
        await rig.pump { !results.all.isEmpty }
        await drainMainQueue(times: 3)
        #expect(results.all == ["notForeground"])
        #expect(rig.presenter.performed == 0)
        #expect(!rig.queue.isPresenting)
    }

    /// `.applicationModal` is not a presenter for sharing: noPresenter, nothing performed.
    @Test func aNamedServiceForApplicationModalHasNoPresenter() async {
        let rig = NamedServiceRig()
        let results = Results()
        rig.manager.shareViaService(content: Self.hi, serviceName: "svc", presenter: .applicationModal) { results.add($0) }
        await rig.pump { !results.all.isEmpty }
        #expect(results.all == ["noPresenter"])
        #expect(rig.presenter.performed == 0)
    }

    /// Once the service starts, the slot is given back: a dialog queued behind it starts while the
    /// service runs. The share stays accepted until its result, so another share is refused with
    /// alreadyInProgress until then, and accepted afterwards.
    @Test func aStartedNamedServiceLetsADialogRunButNotAnotherShare() async {
        let rig = NamedServiceRig()
        let first = Results()
        rig.manager.shareViaService(content: Self.hi, serviceName: "svc", presenter: .foreground) { first.add($0) }
        await rig.pump { rig.queue.isPresenting }
        let dialog = ModalPresentationQueueTests.FakeItem("dialog", environment: rig.runLoop, events: rig.events)
        #expect(rig.queue.enqueue(dialog) == .accepted)

        await rig.pump { rig.presenter.performed == 1 && rig.events.all.contains("start dialog") }
        #expect(rig.presenter.performed == 1)
        #expect(rig.events.all == ["start dialog"], "the dialog starts while the service runs")
        #expect(first.all.isEmpty)

        let second = Results()
        rig.manager.shareViaService(content: Self.hi, serviceName: "svc", presenter: .foreground) { second.add($0) }
        await rig.pump { !second.all.isEmpty }
        #expect(second.all == ["alreadyInProgress"])
        #expect(rig.presenter.performed == 1)

        rig.presenter.release()
        await rig.pump { !first.all.isEmpty }
        #expect(first.all == ["success(true)"])

        dialog.end(with: "ok")
        let third = Results()
        rig.manager.shareViaService(content: Self.hi, serviceName: "svc", presenter: .foreground) { third.add($0) }
        await rig.pump { rig.presenter.performed == 2 }
        #expect(rig.presenter.performed == 2, "a share after the result is accepted")
        rig.presenter.release()
        await rig.pump { !third.all.isEmpty }
        #expect(third.all == ["success(true)"])
    }

    @Test func everyOutcomeHasItsShareError() {
        func name(_ outcome: RequestBoxOutcome) -> String { ShareItemResult.of(outcome).logName }
        #expect(name(.completed(ShareItemResult.success(ShareResult(completed: false, serviceName: nil)))) == "success(completed: false)")
        #expect(name(.completed("not a share result")) == "presentationFailed")
        #expect(name(.notForeground) == "notForeground")
        #expect(name(.noPresenter) == "noPresenter")
        #expect(name(.dismissedBySystem) == "presentationFailed")
        #expect(name(.canceled) == "presentationFailed")
        // The library's own domain, not a system error (SW-12 A').
        guard case .failure(.presentationFailed(let detail)) = ShareItemResult.of(.dismissedBySystem) else {
            Issue.record("expected presentationFailed")
            return
        }
        #expect(detail == FailureDetail(domain: "MacLibrary.Share", code: 0))
    }
}
