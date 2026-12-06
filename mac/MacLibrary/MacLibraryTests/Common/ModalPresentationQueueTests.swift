//
//  ModalPresentationQueueTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
@testable import MacLibrary

/// The presentation queue of dialogs, panels and share pickers (Swift design 6.3.3; SW-3, SW-4,
/// SW-13). A fake environment keeps the run-loop blocks and the before-waiting observers until the
/// test runs them, and fake items stand in for the dialogs and the pickers, so nothing of AppKit
/// is shown or touched.
@MainActor
struct ModalPresentationQueueTests {

    // MARK: fakes

    @MainActor
    final class FakeEnvironment: ModalPresentationEnvironment {
        var modalWindow: AnyObject?
        private(set) var blocks: [@MainActor () -> Void] = []
        private(set) var observers: [FakeObservation] = []

        func performOnMainRunLoop(_ body: @escaping @MainActor () -> Void) {
            blocks.append(body)
        }

        func observeBeforeWaiting(_ handler: @escaping @MainActor () -> Bool) -> any ModalPresentationObservation {
            let observation = FakeObservation(handler)
            observers.append(observation)
            return observation
        }

        /// Runs the blocks queued so far, as the main run loop would on its next turn.
        func runBlocks() {
            let pending = blocks
            blocks.removeAll()
            for block in pending { block() }
        }

        /// The run loop is about to sleep: calls every live observer once.
        func beforeWaiting() {
            for observer in observers where observer.isLive { observer.fire() }
        }

        var liveObservers: Int { observers.filter(\.isLive).count }
    }

    @MainActor
    final class FakeObservation: ModalPresentationObservation {
        private let handler: @MainActor () -> Bool
        private(set) var isLive = true

        init(_ handler: @escaping @MainActor () -> Bool) {
            self.handler = handler
        }

        func fire() {
            guard isLive else { return }
            if handler() { isLive = false }
        }

        func invalidate() {
            isLive = false
        }
    }

    /// A dialog (`.modal`) or a share picker (`.share`). A modal item's window becomes the modal
    /// window when it starts; `endPresentation` aborts it (its `runModal()` returns at once).
    @MainActor
    final class FakeItem: ModalPresentationItem {
        let requestBox: RequestBox
        let kind: ModalPresentationKind
        let name: String
        private let environment: FakeEnvironment
        private let events: EventLog
        private let window = NSObject()
        private var finished: (@MainActor () -> Void)?
        private var windowBelow: AnyObject?
        private(set) var endPresentationCalls = 0

        init(_ name: String, _ kind: ModalPresentationKind = .modal, box: RequestBox = RequestBox(),
             environment: FakeEnvironment, events: EventLog) {
            self.name = name
            self.kind = kind
            self.requestBox = box
            self.environment = environment
            self.events = events
        }

        var modalSessionWindow: AnyObject? { kind == .modal && finished != nil ? window : nil }

        func start(finished: @escaping @MainActor () -> Void) {
            events.append("start \(name)")
            self.finished = finished
            if kind == .modal {
                windowBelow = environment.modalWindow
                environment.modalWindow = window
            }
        }

        func endPresentation() {
            endPresentationCalls += 1
            events.append("end \(name)")
            end(with: "aborted")
        }

        /// The dialog or the picker ends with `result` (a button, a choice, or the host closing it).
        func end(with result: String) {
            requestBox.close(.completed(result))
            if kind == .modal { environment.modalWindow = windowBelow }
            finished?()
        }

        /// Calls the queue's `finished` once more (a bug of an item); the queue must ignore it.
        func finishAgain() {
            finished?()
        }
    }

    @MainActor
    final class EventLog {
        private(set) var all: [String] = []
        func append(_ event: String) { all.append(event) }
    }

    private let environment = FakeEnvironment()
    private let events = EventLog()

    private func item(_ name: String, _ kind: ModalPresentationKind = .modal, box: RequestBox = RequestBox()) -> FakeItem {
        FakeItem(name, kind, box: box, environment: environment, events: events)
    }

    // MARK: order and the slot (SW-3)

    /// Nothing starts inside `enqueue`: the head starts from a run-loop block (D-8 A').
    @Test func theHeadStartsFromARunLoopBlockNotInsideEnqueue() {
        let queue = ModalPresentationQueue(environment: environment)
        #expect(queue.enqueue(item("A")) == .accepted)

        #expect(events.all.isEmpty)
        #expect(environment.blocks.count == 1)
        environment.runBlocks()
        #expect(events.all == ["start A"])
        #expect(queue.isPresenting)
    }

    /// Requests start in the order they were queued, one at a time; the next one starts only after
    /// the shown one gave the slot back, and again from a run-loop block (never inside the return
    /// of the previous `runModal()`).
    @Test func itemsStartInOrderOneAtATime() {
        let queue = ModalPresentationQueue(environment: environment)
        let a = item("A"), b = item("B"), c = item("C")
        for next in [a, b, c] { #expect(queue.enqueue(next) == .accepted) }
        // One block for the head, however many were queued.
        #expect(environment.blocks.count == 1)

        environment.runBlocks()
        #expect(events.all == ["start A"])
        #expect(queue.waitingCount == 2)

        a.end(with: "OK")
        #expect(events.all == ["start A"])
        environment.runBlocks()
        #expect(events.all == ["start A", "start B"])

        b.end(with: "OK")
        environment.runBlocks()
        c.end(with: "OK")
        environment.runBlocks()
        #expect(events.all == ["start A", "start B", "start C"])
        #expect(!queue.isPresenting)
        #expect(environment.blocks.isEmpty)
    }

    /// A request queued from the completion of the shown one (a dialog opened from a completion)
    /// waits for the slot like any other.
    @Test func aRequestQueuedWhileOneIsShownWaits() {
        let queue = ModalPresentationQueue(environment: environment)
        let a = item("A")
        _ = queue.enqueue(a)
        environment.runBlocks()

        _ = queue.enqueue(item("B"))
        #expect(environment.blocks.isEmpty)
        a.end(with: "OK")
        environment.runBlocks()
        #expect(events.all == ["start A", "start B"])
    }

    @Test func anItemWhoseBoxClosedBeforeItStartedIsDropped() {
        let queue = ModalPresentationQueue(environment: environment)
        let a = item("A"), b = item("B"), c = item("C")
        for next in [a, b, c] { _ = queue.enqueue(next) }
        environment.runBlocks()

        b.requestBox.close(.canceled)
        a.end(with: "OK")
        environment.runBlocks()
        #expect(events.all == ["start A", "start C"])
    }

    @Test func aSecondFinishedCallIsIgnored() {
        let queue = ModalPresentationQueue(environment: environment)
        let a = item("A"), b = item("B"), c = item("C")
        for next in [a, b, c] { _ = queue.enqueue(next) }
        environment.runBlocks()
        a.end(with: "OK")
        environment.runBlocks()

        // B is shown; A's late second call must not free B's slot.
        a.finishAgain()
        environment.runBlocks()
        #expect(events.all == ["start A", "start B"])
        #expect(queue.isPresenting)
    }

    // MARK: cancelling (SW-4)

    /// (a) A waiting request is removed and never starts. Its completion comes from the box at the
    /// time of the cancellation, once.
    @Test func cancellingAWaitingRequestRemovesIt() async {
        let queue = ModalPresentationQueue(environment: environment)
        let a = item("A"), b = item("B")
        let recorder = OutcomeRecorder()
        #expect(b.requestBox.attach { recorder.record($0) })
        _ = queue.enqueue(a)
        _ = queue.enqueue(b)
        environment.runBlocks()

        b.requestBox.close(.canceled)
        queue.cancel(b.requestBox)
        #expect(queue.waitingCount == 0)
        a.end(with: "OK")
        environment.runBlocks()
        await drainMainQueue()

        #expect(events.all == ["start A"])
        #expect(b.endPresentationCalls == 0)
        #expect(recorder.names == ["canceled"])
    }

    /// (b) The shown dialog is the innermost modal one: it is aborted at once. The completion is
    /// the cancellation, once; the later return of `runModal()` adds nothing.
    @Test func cancellingTheInnermostShownDialogAbortsItAtOnce() async {
        let queue = ModalPresentationQueue(environment: environment)
        let a = item("A"), b = item("B")
        let recorder = OutcomeRecorder()
        #expect(a.requestBox.attach { recorder.record($0) })
        _ = queue.enqueue(a)
        _ = queue.enqueue(b)
        environment.runBlocks()

        a.requestBox.close(.canceled)
        queue.cancel(a.requestBox)
        #expect(a.endPresentationCalls == 1)
        #expect(environment.liveObservers == 0)
        environment.runBlocks()
        await drainMainQueue()

        #expect(recorder.names == ["canceled"])
        #expect(events.all == ["start A", "end A", "start B"])
    }

    /// (c) A modal of the host is above the shown dialog: the dialog is not closed under it (that
    /// would close the host's modal), but as soon as it is the innermost one again, checked each
    /// time the run loop is about to sleep. The completion came at the cancellation already (MM-3).
    @Test func cancellingUnderAModalOfTheHostClosesWhenFrontAgain() async {
        let queue = ModalPresentationQueue(environment: environment)
        let a = item("A")
        let recorder = OutcomeRecorder()
        #expect(a.requestBox.attach { recorder.record($0) })
        _ = queue.enqueue(a)
        environment.runBlocks()
        let ours = environment.modalWindow
        let host = NSObject()
        environment.modalWindow = host

        a.requestBox.close(.canceled)
        queue.cancel(a.requestBox)
        await drainMainQueue()
        #expect(recorder.names == ["canceled"])
        #expect(a.endPresentationCalls == 0)
        #expect(environment.liveObservers == 1)

        // The host's modal is still open: nothing happens.
        environment.beforeWaiting()
        environment.beforeWaiting()
        #expect(a.endPresentationCalls == 0)

        // The host closed its modal: ours is the innermost one again.
        environment.modalWindow = ours
        environment.beforeWaiting()
        #expect(a.endPresentationCalls == 1)
        #expect(environment.liveObservers == 0)
        environment.beforeWaiting()
        #expect(a.endPresentationCalls == 1)
        await drainMainQueue()
        #expect(recorder.names == ["canceled"])
        #expect(!queue.isPresenting)
    }

    /// (c), but the dialog ends another way first (the host aborts it): the observation stops.
    @Test func theFrontWatchStopsWhenTheDialogEndsAnotherWay() {
        let queue = ModalPresentationQueue(environment: environment)
        let a = item("A"), b = item("B")
        _ = queue.enqueue(a)
        _ = queue.enqueue(b)
        environment.runBlocks()
        environment.modalWindow = NSObject()

        a.requestBox.close(.canceled)
        queue.cancel(a.requestBox)
        #expect(environment.liveObservers == 1)
        a.end(with: "abortedByTheHost")
        #expect(environment.liveObservers == 0)
        environment.runBlocks()
        #expect(events.all == ["start A", "start B"])
    }

    @Test func cancellingTheShownShareEndsItsPresentation() {
        let queue = ModalPresentationQueue(environment: environment)
        let share = item("S", .share)
        _ = queue.enqueue(share)
        environment.runBlocks()

        share.requestBox.close(.canceled)
        queue.cancel(share.requestBox)
        #expect(share.endPresentationCalls == 1)
        #expect(environment.liveObservers == 0)
    }

    @Test func cancellingABoxTheQueueDoesNotHaveDoesNothing() {
        let queue = ModalPresentationQueue(environment: environment)
        let a = item("A")
        _ = queue.enqueue(a)
        environment.runBlocks()

        let other = RequestBox()
        other.close(.canceled)
        queue.cancel(other)
        #expect(a.endPresentationCalls == 0)
        #expect(queue.isPresenting)
    }

    // MARK: dialogs and shares in one queue (SW-13)

    /// A second share, while one waits or is shown, is refused (the caller completes it once with
    /// `alreadyInProgress`); a share after the first ended is accepted.
    @Test func aSecondShareIsRefusedWhileOneWaitsOrIsShown() {
        let queue = ModalPresentationQueue(environment: environment)
        let first = item("S1", .share)
        #expect(queue.enqueue(first) == .accepted)
        #expect(queue.enqueue(item("S2", .share)) == .shareAlreadyInProgress)

        environment.runBlocks()
        #expect(queue.enqueue(item("S3", .share)) == .shareAlreadyInProgress)

        first.end(with: "chosen")
        #expect(queue.enqueue(item("S4", .share)) == .accepted)
        environment.runBlocks()
        #expect(events.all == ["start S1", "start S4"])
    }

    /// Dialog -> Share -> Dialog: the share starts after the first dialog closed, the second
    /// dialog after the share ended (MM-11: a share is never anchored on a library alert).
    @Test func dialogShareDialogRunInOrder() {
        let queue = ModalPresentationQueue(environment: environment)
        let d1 = item("D1"), share = item("S", .share), d2 = item("D2")
        for next in [d1, share, d2] { #expect(queue.enqueue(next) == .accepted) }
        environment.runBlocks()
        #expect(events.all == ["start D1"])

        d1.end(with: "OK")
        environment.runBlocks()
        #expect(events.all == ["start D1", "start S"])
        #expect(environment.modalWindow == nil)

        share.end(with: "chosen")
        environment.runBlocks()
        #expect(events.all == ["start D1", "start S", "start D2"])
    }

    /// Dialog -> Share1 -> Share2: Share2 is refused at once, Share1 waits for the dialog.
    @Test func dialogThenTwoSharesRefusesTheSecondShare() {
        let queue = ModalPresentationQueue(environment: environment)
        let dialog = item("D")
        #expect(queue.enqueue(dialog) == .accepted)
        #expect(queue.enqueue(item("S1", .share)) == .accepted)
        #expect(queue.enqueue(item("S2", .share)) == .shareAlreadyInProgress)

        environment.runBlocks()
        dialog.end(with: "OK")
        environment.runBlocks()
        #expect(events.all == ["start D", "start S1"])
    }

    @MainActor
    final class PickerControl {
        var close: (@MainActor @Sendable () -> Void)?
        private var waiter: CheckedContinuation<Void, Never>?
        func waitForResult() async { await withCheckedContinuation { waiter = $0 } }
        func sendResult() { waiter?.resume(); waiter = nil }
    }

    /// Stage 1b review v1, Claude A-1: a share holds the slot only while its picker is shown. Once
    /// a service took the items (the picker closed), a dialog that waited starts although the
    /// service still runs; the share's result comes later, once, and gives nothing back twice.
    @Test func aDialogStartsWhenTheSharesPickerClosed() async {
        let queue = ModalPresentationQueue(environment: environment)
        let box = RequestBox()
        let control = PickerControl()
        let share = SharePresentationItem(box: box) { pickerClosed in
            control.close = pickerClosed
            await control.waitForResult()
            return .success(ShareResult(completed: true, serviceName: "Mail"))
        }
        _ = queue.enqueue(share)
        environment.runBlocks()
        let deadline = Date().addingTimeInterval(5)
        while control.close == nil, Date() < deadline { await Task.yield() }

        let dialog = item("D")
        #expect(queue.enqueue(dialog) == .accepted)
        environment.runBlocks()
        #expect(events.all.isEmpty, "the dialog started while the picker was shown")

        control.close?()
        environment.runBlocks()
        #expect(events.all == ["start D"])
        #expect(!box.isClosed)

        // Stage 1b review v2, Codex A-1: while the first share's service runs (its slot given
        // back, the dialog shown), a second share is refused when it is accepted, not later.
        #expect(queue.enqueue(item("S2", .share)) == .shareAlreadyInProgress)

        control.sendResult()
        while !box.isClosed, Date() < deadline { await Task.yield() }
        environment.runBlocks()
        #expect(box.isClosed)
        #expect(events.all == ["start D"], "the share's end started nothing more")
        dialog.end(with: "OK")
        environment.runBlocks()

        // Once the first share completed, a share is accepted again.
        #expect(queue.enqueue(item("S3", .share)) == .accepted)
        environment.runBlocks()
        #expect(events.all == ["start D", "start S3"])
    }

    /// The reverse: a dialog requested while a share picker is shown waits for the share to end
    /// (MM-11a: an alert would close the picker as `didChoose(nil)`).
    @Test func aDialogWaitsForTheShownShare() {
        let queue = ModalPresentationQueue(environment: environment)
        let share = item("S", .share)
        _ = queue.enqueue(share)
        environment.runBlocks()

        #expect(queue.enqueue(item("D")) == .accepted)
        environment.runBlocks()
        #expect(events.all == ["start S"])

        share.end(with: "chosen")
        environment.runBlocks()
        #expect(events.all == ["start S", "start D"])
    }

    // MARK: the real run loop

    /// The real environment runs the block later on the main run loop (in the common modes), on
    /// the main thread, and not inside the call. Nothing of AppKit's UI is used.
    @Test func theRealEnvironmentRunsTheBlockLaterOnTheMainRunLoop() async {
        let real = AppKitModalPresentationEnvironment()
        let ran = RunFlag()

        real.performOnMainRunLoop { ran.mark() }
        #expect(!ran.didRun)
        let deadline = Date().addingTimeInterval(5)
        while !ran.didRun, Date() < deadline {
            await drainMainQueue()
        }
        #expect(ran.didRun)
        #expect(ran.ranOnMainThread)
    }

    @MainActor
    final class RunFlag {
        private(set) var didRun = false
        private(set) var ranOnMainThread = false

        func mark() {
            didRun = true
            ranOnMainThread = Thread.isMainThread
        }
    }
}
