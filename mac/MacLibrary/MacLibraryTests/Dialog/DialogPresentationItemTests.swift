//
//  DialogPresentationItemTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
@testable import MacLibrary

/// One dialog request in the presentation queue (Swift design 6.3.3, 8.1.3, 8.1.5; SW-1, SW-4,
/// SW-5, SW-7). Fake sessions stand in for the alert and the panels (their `run()` returns a
/// chosen result at once), the presenter is resolved against a fake environment, and the queue
/// runs on a fake run loop: nothing of AppKit is created or shown.
@MainActor
struct DialogPresentationItemTests {

    // MARK: fakes

    /// A dialog's modal session. While `run()` runs, its window is the modal window of the fake
    /// queue environment, and `during` runs (what happens while the dialog is open).
    @MainActor
    final class FakeSession: DialogModalSession {
        let window: AnyObject = NSObject()
        private let result: DialogResponseResult
        private let environment: ModalPresentationQueueTests.FakeEnvironment?
        var during: (() -> Void)?
        private(set) var runs = 0

        init(_ result: DialogResponseResult, environment: ModalPresentationQueueTests.FakeEnvironment? = nil) {
            self.result = result
            self.environment = environment
        }

        func run() -> DialogResponseResult {
            runs += 1
            let below = environment?.modalWindow
            environment?.modalWindow = window
            during?()
            environment?.modalWindow = below
            return result
        }
    }

    @MainActor
    final class Counter {
        private(set) var count = 0
        func add() { count += 1 }
    }

    /// The presenter is resolved against an environment without any window (an app with no
    /// window, or a menu bar app).
    private let windowless = PresenterResolverTests.FakeEnvironment()

    private func item(_ box: RequestBox, _ session: FakeSession, presenter: PresenterSelection = .applicationModal,
                      sessionsMade: Counter? = nil, aborts: Counter? = nil) -> DialogPresentationItem {
        let environment = windowless
        return DialogPresentationItem(box: box, presenter: presenter,
                                      makeSession: { sessionsMade?.add(); return session },
                                      resolve: { PresenterResolver.resolve($0, for: .modal, environment: environment) },
                                      abortModal: { aborts?.add() })
    }

    /// Starts `item` the way the queue does and returns how many times `finished` was called.
    private func start(_ item: DialogPresentationItem) -> Int {
        let finished = Counter()
        item.start { finished.add() }
        return finished.count
    }

    private func results(of box: RequestBox) async -> [String] {
        let recorder = OutcomeRecorder()
        #expect(box.attach { recorder.record($0) })
        await drainMainQueue()
        return recorder.names
    }

    private func result(_ box: RequestBox) -> DialogItemResult? {
        box.outcome.map(DialogItemResult.of)
    }

    // MARK: presenting and answering

    /// The default presenter needs no window: the dialog runs in an app without any window
    /// (SW-1, SW-7), and gives the slot back once.
    @Test func applicationModalRunsWithoutAnyWindow() {
        let box = RequestBox()
        let session = FakeSession(.answer(.button(index: 1, title: "Cancel", suppressionChecked: false)))

        #expect(start(item(box, session)) == 1)
        #expect(session.runs == 1)
        #expect(result(box).flatMap { try? $0.get() } == .button(index: 1, title: "Cancel", suppressionChecked: false))
    }

    @Test func foregroundOrAMissingWindowFailsWithoutBuildingTheDialog() {
        for (presenter, expected) in [(PresenterSelection.foreground, "notForeground"), (.keyOrMainWindow, "noPresenter")] {
            let box = RequestBox()
            let session = FakeSession(.answer(.savePanel(path: nil)))
            let made = Counter()
            #expect(start(item(box, session, presenter: presenter, sessionsMade: made)) == 1)
            #expect(made.count == 0)
            #expect(box.outcome?.logName == expected)
        }
    }

    @Test func aBoxClosedBeforeTheStartIsNotPresented() {
        let box = RequestBox()
        box.close(.canceled)
        let made = Counter()

        #expect(start(item(box, FakeSession(.answer(.savePanel(path: nil))), sessionsMade: made)) == 1)
        #expect(made.count == 0)
        #expect(box.outcome?.logName == "canceled")
    }

    /// The app's abortModal / stopModal: cancelledBySystem (SW-5).
    @Test func cancelledBySystemAndUnknownResponses() {
        let aborted = RequestBox()
        _ = start(item(aborted, FakeSession(.cancelledBySystem)))
        guard case .failure(.cancelledBySystem)? = result(aborted) else {
            Issue.record("expected cancelledBySystem, got \(String(describing: aborted.outcome?.logName))")
            return
        }

        let unknown = RequestBox()
        _ = start(item(unknown, FakeSession(.executionFailed)))
        guard case .failure(.executionFailed(nil))? = result(unknown) else {
            Issue.record("expected executionFailed, got \(String(describing: unknown.outcome?.logName))")
            return
        }
    }

    // MARK: cancelling (SW-4, 8.1.5)

    /// Cancelled while open, then a button comes back from `runModal()`: the result stays
    /// `cancelled`, and the completion comes once.
    @Test func aButtonReturnedAfterTheCancellationIsIgnored() async {
        let box = RequestBox()
        let session = FakeSession(.answer(.button(index: 0, title: "OK", suppressionChecked: false)))
        session.during = { box.close(.canceled) }

        _ = start(item(box, session))
        #expect(await results(of: box) == ["canceled"])
        guard case .failure(.cancelled)? = result(box) else {
            Issue.record("expected cancelled")
            return
        }
    }

    /// Through the queue: cancelling the open dialog aborts its modal session at once when it is
    /// the innermost one (b), and the next request starts afterwards from the run loop.
    @Test func cancellingTheOpenDialogAbortsItThroughTheQueue() async {
        let environment = ModalPresentationQueueTests.FakeEnvironment()
        let queue = ModalPresentationQueue(environment: environment)
        let first = RequestBox(), second = RequestBox()
        let aborts = Counter()
        let firstSession = FakeSession(.cancelledBySystem, environment: environment)
        let secondSession = FakeSession(.answer(.savePanel(path: nil)), environment: environment)
        firstSession.during = {
            first.close(.canceled)
            queue.cancel(first)
        }
        let recorder = OutcomeRecorder()
        #expect(first.attach { recorder.record($0) })

        _ = queue.enqueue(item(first, firstSession, aborts: aborts))
        _ = queue.enqueue(item(second, secondSession))
        environment.runBlocks()
        #expect(aborts.count == 1)
        #expect(secondSession.runs == 0)
        environment.runBlocks()
        #expect(secondSession.runs == 1)
        await drainMainQueue()

        #expect(recorder.names == ["canceled"])
        #expect(second.outcome?.logName == "completed")
    }

    /// endPresentation does nothing outside the modal session (before it started or after it ended).
    @Test func endPresentationOutsideTheSessionDoesNotAbort() {
        let box = RequestBox()
        let aborts = Counter()
        let dialog = item(box, FakeSession(.answer(.savePanel(path: nil))), aborts: aborts)

        dialog.endPresentation()
        _ = start(dialog)
        dialog.endPresentation()
        #expect(aborts.count == 0)
        #expect(dialog.modalSessionWindow == nil)
    }

    // MARK: outcomes

    @Test func everyOutcomeHasItsDialogError() {
        func name(_ outcome: RequestBoxOutcome) -> String {
            switch DialogItemResult.of(outcome) {
            case .success: return "success"
            case .failure(let error): return error.logName
            }
        }
        #expect(name(.completed(DialogItemResult.success(.savePanel(path: nil)))) == "success")
        #expect(name(.completed("not a dialog result")) == "executionFailed")
        #expect(name(.canceled) == "cancelled")
        #expect(name(.notForeground) == "notForeground")
        #expect(name(.noPresenter) == "noPresenter")
        #expect(name(.presentationFailed) == "executionFailed")
        #expect(name(.dismissedBySystem) == "cancelledBySystem")
    }
}
