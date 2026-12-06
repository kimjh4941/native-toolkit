//
//  RegistryStartingHereTests.swift
//  MacLibraryCApiTests
//

import CoreFoundation
import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

/// Stands for `MacDialogManager` (C ABI design part 2, MP2-19; part 1, 5.7): `show` takes the request box on
/// the caller's thread, the library's result comes on the main queue, and a cancel makes the library
/// complete once with CANCELED from a block of the main run loop (common modes), as the library's
/// cancellation of a dialog does. Nothing of AppKit is used.
final class FakeDialogLibrary: @unchecked Sendable {
    typealias Completion = @MainActor @Sendable (Int32) -> Void

    private let lock = NSLock()
    private var pending: [ObjectIdentifier: Completion] = [:]
    private var showCount = 0
    private var cancelCount = 0

    var shows: Int { lock.withLock { showCount } }
    var cancels: Int { lock.withLock { cancelCount } }

    /// Any thread: the box is bound before this returns.
    func show(box: RequestBox, completion: @escaping Completion) {
        lock.withLock {
            showCount += 1
            pending[ObjectIdentifier(box)] = completion
        }
    }

    /// Any thread. A box that completed, or was never shown, does nothing.
    func cancel(_ box: RequestBox) {
        let completion = lock.withLock { () -> Completion? in
            cancelCount += 1
            return pending.removeValue(forKey: ObjectIdentifier(box))
        }
        guard let completion else { return }
        CFRunLoopPerformBlock(CFRunLoopGetMain(), CFRunLoopMode.commonModes.rawValue) {
            MainActor.assumeIsolated { completion(canceledValue) }
        }
        CFRunLoopWakeUp(CFRunLoopGetMain())
    }

    /// The user answered: the result on the main queue, unless it was cancelled first.
    func finish(_ box: RequestBox, with value: Int32 = successValue) {
        let completion = lock.withLock { pending.removeValue(forKey: ObjectIdentifier(box)) }
        guard let completion else { return }
        DispatchQueue.main.async { MainActor.assumeIsolated { completion(value) } }
    }

    var kind: CancellableKind {
        CancellableKind(name: "dialog") { [self] in cancel($0) }
    }
}

/// The two explicit choices of the marked block of `Registry.swift` (part 2, MP2-19, 5.3, 12.1 "Dialog の取り消し"):
/// a request started on the caller's thread, whose ID is published after its box is bound, and a cancel that
/// only asks the library and waits for its completion. The completion and the release come exactly once, on
/// the main thread, the release after the callback returned: when the library completes, when the cancel
/// comes right after the ID, from inside the completion callback, from another thread beside the
/// completion, and before or after a completion of the main queue.
final class RegistryStartingHereTests: VMGatedTestCase {

    /// Accepts one request the way the dialogs will (TB-4), over `library`.
    @discardableResult
    private static func accept(_ recorder: Recorder, _ library: FakeDialogLibrary,
                               whileStarting: ((Registration<OperationCallback>) -> Void)? = nil) -> Int32 {
        Registry.acceptStartingHere(callback: recordingOperationCallback as OperationCallback, userData: recorder.userData,
                                    release: recordingRelease, cancellable: library.kind, outRequestID: recorder.outRequestID) { registration in
            whileStarting?(registration)
            guard let box = registration.requestBox else { return XCTFail("a cancellable registration has a box") }
            library.show(box: box) { value in
                registration.complete { callback, userData, id in callback(userData, id, value, 0) }
            }
        }
    }

    private func box(_ recorder: Recorder) throws -> RequestBox {
        try XCTUnwrap(Registry.requestBox(id: recorder.outRequestID.pointee))
    }

    /// Runs the main run loop (its blocks and the main queue) until `condition` holds.
    @MainActor
    private func runMain(until condition: () -> Bool, file: StaticString = #filePath, line: UInt = #line) {
        let deadline = Date(timeIntervalSinceNow: 10)
        while !condition(), Date() < deadline {
            RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.001))
        }
        XCTAssertTrue(condition(), "the main thread did not get there", file: file, line: line)
    }

    @MainActor
    private func assertCompletedOnce(_ recorder: Recorder, with value: Int32, file: StaticString = #filePath, line: UInt = #line) {
        runMain(until: { !recorder.releases.isEmpty }, file: file, line: line)
        runMainQueue(file: file, line: line)
        XCTAssertEqual(recorder.completions.map(\.error), [value], file: file, line: line)
        XCTAssertEqual(recorder.completions.map(\.onMain), [true], file: file, line: line)
        XCTAssertEqual(recorder.releases, [true], file: file, line: line)
        XCTAssertEqual(recorder.calls, ["completion", "release"], file: file, line: line)
        assertReleasedOnceOutsideCallbacks(recorder, file: file, line: line)
    }

    @MainActor
    func testItStartsOnTheCallersThreadAndPublishesTheIDAfterTheBoxIsBound() throws {
        let recorder = Recorder()
        let library = FakeDialogLibrary()
        var idWhileStarting: UInt64?
        let accepted = Self.accept(recorder, library) { _ in idWhileStarting = recorder.outRequestID.pointee }

        XCTAssertEqual(accepted, Entry.accepted)
        XCTAssertEqual(library.shows, 1, "started before the function returned, with no main-queue hop")
        XCTAssertEqual(idWhileStarting, 0, "the ID is not published before the box is bound")
        XCTAssertNotEqual(recorder.outRequestID.pointee, 0)
        XCTAssertNotNil(Registry.requestBox(id: recorder.outRequestID.pointee))

        library.finish(try box(recorder))
        assertCompletedOnce(recorder, with: successValue)
        XCTAssertNil(Registry.requestBox(id: recorder.outRequestID.pointee), "released means out of the table")
    }

    @MainActor
    func testFromAnotherThreadTheStartIsThereBeforeTheFunctionReturns() throws {
        let recorder = Recorder()
        let library = FakeDialogLibrary()
        let shows = onAnotherThread { () -> Int in
            Self.accept(recorder, library)
            return library.shows
        }
        XCTAssertEqual(shows, 1)
        library.finish(try box(recorder))
        assertCompletedOnce(recorder, with: successValue)
    }

    /// "ID を受け取ってすぐの取り消し": the box is bound, so the library completes with CANCELED, from a run-loop block.
    @MainActor
    func testACancelRightAfterTheIDCompletesOnceWithCanceled() throws {
        let recorder = Recorder()
        let library = FakeDialogLibrary()
        Self.accept(recorder, library)

        Registry.cancelWaitingForLibrary(id: recorder.outRequestID.pointee, request: library.kind)

        XCTAssertEqual(library.cancels, 1)
        assertCompletedOnce(recorder, with: canceledValue)
    }

    /// The cancel does not move the state and queues no removal: the registration stays ACTIVE until the library
    /// completes, so the release has the one path of `complete`.
    @MainActor
    func testACancelLeavesTheStateToTheLibrary() throws {
        let recorder = Recorder()
        let library = FakeDialogLibrary()
        let holder = MainHolder<Registration<OperationCallback>>()
        Self.accept(recorder, library) { registration in MainActor.assumeIsolated { holder.value = registration } }
        let registration = try XCTUnwrap(holder.value)

        Registry.cancelWaitingForLibrary(id: recorder.outRequestID.pointee, request: library.kind)
        // Registry.cancel would have moved it to CANCEL_REQUESTED here, before returning.
        XCTAssertEqual(registration.currentState, .active)
        XCTAssertTrue(recorder.calls.isEmpty)

        assertCompletedOnce(recorder, with: canceledValue)
        XCTAssertEqual(registration.currentState, .released)
    }

    /// "完了のコールバックの中からの取り消し".
    @MainActor
    func testACancelFromInsideTheCompletionCallbackChangesNothing() throws {
        let recorder = Recorder()
        let library = FakeDialogLibrary()
        Self.accept(recorder, library)
        let id = recorder.outRequestID.pointee
        recorder.onCompletion = { _ in Registry.cancelWaitingForLibrary(id: id, request: library.kind) }

        library.finish(try box(recorder))

        assertCompletedOnce(recorder, with: successValue)
        XCTAssertEqual(library.cancels, 1, "the cancel reached the library, which had nothing left to cancel")
    }

    /// "完了と並ぶ別のスレッドからの取り消し", many times: whichever comes first, one completion and one release.
    @MainActor
    func testCancelsFromAnotherThreadBesideTheCompletion() throws {
        for round in 0..<50 {
            let recorder = Recorder()
            let library = FakeDialogLibrary()
            Self.accept(recorder, library)
            let id = recorder.outRequestID.pointee
            let started = DispatchSemaphore(value: 0)
            let stop = AtomicFlag()
            Thread.detachNewThread {
                started.signal()
                while !stop.isSet {
                    Registry.cancelWaitingForLibrary(id: id, request: library.kind)
                }
            }
            started.wait()
            library.finish(try box(recorder))
            runMain(until: { !recorder.releases.isEmpty })
            stop.set()
            runMainQueue()
            RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.01))
            XCTAssertEqual(recorder.completions.count, 1, "round \(round)")
            XCTAssertTrue([successValue, canceledValue].contains(recorder.completions.first?.error ?? -1), "round \(round)")
            XCTAssertEqual(recorder.releases, [true], "round \(round)")
            assertReleasedOnceOutsideCallbacks(recorder)
        }
    }

    /// "完了と並ぶ別のスレッドからの取り消し", made to happen (TB-2 review v1 B-1): the completion callback wakes another
    /// thread and holds on until that thread's cancel has returned. During the callback the registration stays ACTIVE
    /// and nothing is released; afterwards the completion and the release have come once each.
    @MainActor
    func testACancelOnAnotherThreadWhileTheCompletionCallbackRuns() throws {
        let recorder = Recorder()
        let library = FakeDialogLibrary()
        let holder = LockedBox<Registration<OperationCallback>>()
        Self.accept(recorder, library) { holder.value = $0 }
        let registration = try XCTUnwrap(holder.value)
        let id = recorder.outRequestID.pointee
        let seen = LockedBox<String>()
        recorder.onCompletion = { _ in
            let cancelReturned = DispatchSemaphore(value: 0)
            let workerEnded = DispatchSemaphore(value: 0)
            Thread.detachNewThread {
                Registry.cancelWaitingForLibrary(id: id, request: library.kind)
                cancelReturned.signal()
                workerEnded.signal()
            }
            let returned = cancelReturned.wait(timeout: .now() + 5) == .success
            let ended = workerEnded.wait(timeout: .now() + 5) == .success
            let state = MainActor.assumeIsolated { registration.currentState }
            seen.value = "cancel returned: \(returned), worker ended: \(ended), state: \(state), releases: \(recorder.releases.count), cancels: \(library.cancels)"
        }

        library.finish(try box(recorder))
        assertCompletedOnce(recorder, with: successValue)

        XCTAssertEqual(seen.value, "cancel returned: true, worker ended: true, state: active, releases: 0, cancels: 1",
                       "inside the callback: the other thread's cancel ran to its end, and nothing moved")
        XCTAssertEqual(registration.currentState, .released)
    }

    /// The cancel's completion comes from a run-loop block, not the main queue, so it can come before or after a
    /// completion queued earlier (part 1, 5.7). Both orders are made to happen, by holding the queued request until the
    /// other has finished, and the order of the two requests' calls is checked: each completes and is released once,
    /// and no `user_data` is touched twice.
    @MainActor
    func testACancelAndAMainQueueCompletionInEitherOrder() throws {
        for cancelFirst in [true, false] {
            let order = LockedBox<[String]>()
            order.value = []
            let queued = Recorder()
            queued.onCompletion = { _ in order.append("queued completion") }
            queued.onRelease = { order.append("queued release") }
            let held = MainHolder<Registration<OperationCallback>>()
            acceptTestOperation(queued, cancellable: nil) { held.value = $0 }
            runMainQueue()
            let queuedRegistration = try XCTUnwrap(held.value, "the queued request started")
            let dialog = Recorder()
            dialog.onCompletion = { _ in order.append("dialog completion") }
            dialog.onRelease = { order.append("dialog release") }
            let library = FakeDialogLibrary()
            Self.accept(dialog, library)

            if cancelFirst {
                Registry.cancelWaitingForLibrary(id: dialog.outRequestID.pointee, request: library.kind)
                runMain(until: { !dialog.releases.isEmpty })
                MainQueue.async { queuedRegistration.completeWithSuccess() }
                runMain(until: { !queued.releases.isEmpty })
            } else {
                MainQueue.async { queuedRegistration.completeWithSuccess() }
                runMain(until: { !queued.releases.isEmpty })
                Registry.cancelWaitingForLibrary(id: dialog.outRequestID.pointee, request: library.kind)
                runMain(until: { !dialog.releases.isEmpty })
            }
            runMainQueue()

            let dialogCalls = ["dialog completion", "dialog release"]
            let queuedCalls = ["queued completion", "queued release"]
            XCTAssertEqual(order.value, cancelFirst ? dialogCalls + queuedCalls : queuedCalls + dialogCalls, "cancel first: \(cancelFirst)")
            XCTAssertEqual(dialog.completions.map(\.error), [canceledValue], "cancel first: \(cancelFirst)")
            XCTAssertEqual(queued.completions.map(\.error), [successValue], "cancel first: \(cancelFirst)")
        }
    }

    @MainActor
    func testAnUnknownCompletedOrOtherKindOfIDDoesNothing() throws {
        let recorder = Recorder()
        let library = FakeDialogLibrary()
        Self.accept(recorder, library)
        let id = recorder.outRequestID.pointee
        library.finish(try box(recorder))
        assertCompletedOnce(recorder, with: successValue)

        Registry.cancelWaitingForLibrary(id: id, request: library.kind)
        Registry.cancelWaitingForLibrary(id: 0, request: library.kind)
        Registry.cancelWaitingForLibrary(id: UInt64.max, request: library.kind)
        XCTAssertEqual(library.cancels, 0, "a completed request is out of the table")

        let other = Recorder()
        let otherLibrary = FakeDialogLibrary()
        Self.accept(other, otherLibrary)
        Registry.cancelWaitingForLibrary(id: other.outRequestID.pointee, request: TestKinds.load)
        XCTAssertEqual(otherLibrary.cancels, 0, "a load's cancel does not reach a dialog")
        otherLibrary.finish(try box(other))
        assertCompletedOnce(other, with: successValue)
    }

    /// The default way stays as it was: `Registry.accept` starts on the main queue, and `Registry.cancel` moves the
    /// state and queues the removal (the copy of iOS's `Registry`, `RegistryTests`).
    @MainActor
    func testTheDefaultAcceptStillStartsOnTheMainQueue() {
        let recorder = Recorder()
        let started = MainHolder<Bool>()
        acceptTestOperation(recorder) { _ in started.value = true }
        XCTAssertNil(started.value)
        runMainQueue()
        XCTAssertEqual(started.value, true)
    }
}

/// A flag one thread sets and another reads.
final class AtomicFlag: @unchecked Sendable {
    private let lock = NSLock()
    private var value = false
    var isSet: Bool { lock.withLock { value } }
    func set() { lock.withLock { value = true } }
}

/// A value one thread writes and another reads (tests).
final class LockedBox<Value>: @unchecked Sendable {
    private let lock = NSLock()
    private var stored: Value?

    var value: Value? {
        get { lock.withLock { stored } }
        set { lock.withLock { stored = newValue } }
    }
}

extension LockedBox where Value == [String] {
    func append(_ item: String) {
        lock.withLock { stored = (stored ?? []) + [item] }
    }
}
