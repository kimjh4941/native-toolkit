//
//  RequestBoxTests.swift
//  MacLibraryTests
//

import Foundation
import Synchronization
import Testing
@testable import MacLibrary

/// The request box (Swift design 6.3.2; the iOS UT-03).
struct RequestBoxTests {

    @Test func aNewBoxIsOpenAndTheFirstCloseWins() {
        let box = RequestBox()
        #expect(!box.isClosed)
        #expect(box.outcome == nil)

        #expect(box.close(.canceled))
        #expect(box.isClosed)
        #expect(!box.close(.dismissedBySystem))
        #expect(!box.close(.completed("late")))
        #expect(box.outcome?.testName == "canceled")
    }

    /// The log name is the case name only: the result of `completed` (which can hold user values)
    /// never reaches the logs.
    @Test func everyOutcomeLogsItsCaseNameOnly() {
        let secret = "sentinel-user-value-5d2a"
        let outcomes: [RequestBoxOutcome] = [.completed(secret), .canceled, .notForeground, .noPresenter,
                                             .presentationFailed, .dismissedBySystem]
        #expect(outcomes.map(\.logName) == ["completed", "canceled", "notForeground", "noPresenter",
                                            "presentationFailed", "dismissedBySystem"])
        #expect(!outcomes.contains { $0.logName.contains(secret) })
    }

    @MainActor
    @Test func theCloseHandlerRunsOnceOnMainAfterTheClosingCall() async {
        let box = RequestBox()
        let recorder = OutcomeRecorder()
        #expect(box.attach { recorder.record($0) })

        box.close(.completed("answer"))
        // Queued, not run inside `close` (also when `close` runs on the main thread).
        #expect(recorder.all.isEmpty)
        box.close(.canceled)
        await drainMainQueue(times: 2)

        #expect(recorder.names == ["completed(answer)"])
        #expect(recorder.all.allSatisfy { $0.isMainThread })
    }

    @MainActor
    @Test func attachingToAClosedBoxDeliversTheEarlierOutcomeLater() async {
        // Cancelled before the request started (the C ABI creates the box first, part 1 5.7).
        let box = RequestBox()
        box.close(.canceled)
        let recorder = OutcomeRecorder()

        #expect(box.attach { recorder.record($0) })
        // The same path as an open box: queued on main, not run inside `attach`.
        #expect(recorder.all.isEmpty)
        await drainMainQueue()

        #expect(recorder.names == ["canceled"])
        #expect(recorder.all.allSatisfy { $0.isMainThread })
    }

    /// D21 (stage 1b C6b): with `cancellationOnMainRunLoop`, a cancellation reaches the main thread
    /// while a block of the main queue runs a nested run loop (as the host's `runModal()` from
    /// `DispatchQueue.main.async` does), from a background thread or the main thread; it is not
    /// run inside `close`. Another outcome still goes through the main queue (after that block).
    @MainActor
    @Test func aCancellationReachesMainWhileAMainQueueBlockRunsANestedRunLoop() async {
        let fromBackground = RequestBox()
        let fromMain = RequestBox()
        let other = RequestBox()
        let backgroundRecorder = OutcomeRecorder()
        let mainRecorder = OutcomeRecorder()
        let otherRecorder = OutcomeRecorder()
        #expect(fromBackground.attach(cancellationOnMainRunLoop: true) { backgroundRecorder.record($0) })
        #expect(fromMain.attach(cancellationOnMainRunLoop: true) { mainRecorder.record($0) })
        #expect(other.attach(cancellationOnMainRunLoop: true) { otherRecorder.record($0) })

        let seen = await withCheckedContinuation { (continuation: CheckedContinuation<(Bool, Bool, Bool, Bool), Never>) in
            DispatchQueue.main.async {
                MainActor.assumeIsolated {
                    DispatchQueue.global().async { fromBackground.close(.canceled) }
                    fromMain.close(.canceled)
                    let notInsideClose = mainRecorder.all.isEmpty
                    other.close(.completed("answer"))
                    let deadline = Date().addingTimeInterval(5)
                    while backgroundRecorder.all.isEmpty || mainRecorder.all.isEmpty, Date() < deadline {
                        _ = CFRunLoopRunInMode(.defaultMode, 0.05, true)
                    }
                    continuation.resume(returning: (notInsideClose, !backgroundRecorder.all.isEmpty,
                                                    !mainRecorder.all.isEmpty, otherRecorder.all.isEmpty))
                }
            }
        }
        #expect(seen.0, "the cancellation ran inside close")
        #expect(seen.1, "the cancellation from a background thread waited for the main queue block")
        #expect(seen.2, "the cancellation from the main thread waited for the main queue block")
        #expect(seen.3, "another outcome left the main queue")
        await drainMainQueue(times: 2)
        #expect(backgroundRecorder.names == ["canceled"])
        #expect(mainRecorder.names == ["canceled"])
        #expect(otherRecorder.names == ["completed(answer)"])
        #expect((backgroundRecorder.all + mainRecorder.all + otherRecorder.all).allSatisfy { $0.isMainThread })
    }

    @MainActor
    @Test func aSecondAttachIsRefusedAndNeverCalled() async {
        let box = RequestBox()
        let first = OutcomeRecorder()
        let second = OutcomeRecorder()
        #expect(box.attach { first.record($0) })
        #expect(!box.attach { second.record($0) })

        box.close(.notForeground)
        await drainMainQueue()

        #expect(first.names == ["notForeground"])
        #expect(second.all.isEmpty)
    }

    @MainActor
    @Test func aSecondAttachToAClosedBoxIsAlsoRefused() async {
        let box = RequestBox()
        let first = OutcomeRecorder()
        let second = OutcomeRecorder()
        #expect(box.attach { first.record($0) })
        box.close(.presentationFailed)
        #expect(!box.attach { second.record($0) })
        await drainMainQueue()

        #expect(first.names == ["presentationFailed"])
        #expect(second.all.isEmpty)
    }

    /// The close handler is nonisolated and only queues on main, so closing from a background
    /// thread neither traps (Swift 6 checks the isolation of a main-actor closure at run time)
    /// nor runs the handler there (Swift design 6.2).
    @Test func closingFromABackgroundThreadDeliversOnMain() async {
        let box = RequestBox()
        let recorder = OutcomeRecorder()
        let attached = await MainActor.run { box.attach { recorder.record($0) } }
        #expect(attached)

        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            Thread.detachNewThread {
                box.close(.canceled)
                continuation.resume()
            }
        }
        await drainMainQueue()

        #expect(recorder.names == ["canceled"])
        #expect(recorder.all.allSatisfy { $0.isMainThread })
    }

    /// 8 threads close the same box 25 times each, in many rounds: exactly one close wins per
    /// round and the handler runs exactly once per round. The threads of a round wait for one
    /// another before their first close, so that the first closes really overlap.
    ///
    /// The 8 are threads of their own (not `concurrentPerform`, which runs as many at once as the
    /// machine has CPUs: with 4 CPUs the wait for 8 never ended, 2026-11-29 in the 4-CPU VMs), and
    /// the wait has a deadline: a round whose threads did not all arrive, or did not all finish,
    /// fails the test instead of hanging it.
    @Test func concurrentClosesLeaveExactlyOneWinner() async {
        let rounds = 1000
        let threads = 8
        let closesPerThread = 25
        let recorders = (0..<rounds).map { _ in OutcomeRecorder() }
        let boxes = (0..<rounds).map { _ in RequestBox() }
        let attachedAll = await MainActor.run {
            zip(boxes, recorders).allSatisfy { box, recorder in box.attach { recorder.record($0) } }
        }
        #expect(attachedAll)

        let winners = WinnerCounts(rounds: rounds)
        let unfinishedRounds = Self.closeInRounds(boxes, threads: threads, closesPerThread: closesPerThread, winners: winners)
        #expect(unfinishedRounds == 0, "a round's threads did not all arrive or finish in time")
        await drainMainQueue()

        let counts = winners.snapshot
        let wrongRounds = counts.enumerated().filter { $0.element != 1 }.map(\.offset)
        #expect(wrongRounds.isEmpty, "rounds with another number of winners than 1: \(wrongRounds.count)")
        #expect(recorders.allSatisfy { $0.all.count == 1 })
        #expect(zip(boxes, recorders).allSatisfy { box, recorder in box.outcome?.testName == recorder.names.first })
    }

    /// One round per box: `threads` threads of their own meet at a barrier, then close the box
    /// `closesPerThread` times each. Synchronous (it waits for each round's threads with a
    /// deadline); returns the number of rounds that did not finish in time (it stops at the first).
    private static func closeInRounds(_ boxes: [RequestBox], threads: Int, closesPerThread: Int,
                                      winners: WinnerCounts) -> Int {
        for (round, box) in boxes.enumerated() {
            let barrier = RoundBarrier(parties: threads)
            let finished = DispatchGroup()
            for thread in 0..<threads {
                finished.enter()
                Thread {
                    barrier.arriveAndWait(deadline: .now + .seconds(5))
                    var won = 0
                    for attempt in 0..<closesPerThread {
                        let outcome: RequestBoxOutcome = (thread + attempt).isMultiple(of: 2) ? .canceled : .completed("t\(thread)")
                        if box.close(outcome) { won += 1 }
                    }
                    winners.add(won, round: round)
                    finished.leave()
                }.start()
            }
            if finished.wait(timeout: .now() + 10) == .timedOut || barrier.timedOut {
                return 1
            }
        }
        return 0
    }
}

/// The threads of one round wait here until all `parties` arrived, or until the deadline (then
/// `timedOut`; the test fails rather than waits forever).
private final class RoundBarrier: Sendable {
    let parties: Int
    private let arrived = Atomic<Int>(0)
    private let late = Atomic<Bool>(false)

    init(parties: Int) {
        self.parties = parties
    }

    var timedOut: Bool { late.load(ordering: .acquiring) }

    func arriveAndWait(deadline: ContinuousClock.Instant) {
        arrived.add(1, ordering: .acquiringAndReleasing)
        while arrived.load(ordering: .acquiring) < parties {
            if ContinuousClock.now >= deadline {
                late.store(true, ordering: .releasing)
                return
            }
            sched_yield()
        }
    }
}

/// The wins of each round, added from the round's threads.
private final class WinnerCounts: Sendable {
    private let counts: Mutex<[Int]>

    init(rounds: Int) {
        counts = Mutex(Array(repeating: 0, count: rounds))
    }

    func add(_ wins: Int, round: Int) {
        counts.withLock { $0[round] += wins }
    }

    var snapshot: [Int] { counts.withLock { $0 } }
}
