//
//  ClipboardPasteLoaderTests.swift
//  MacLibraryTests
//

import Synchronization
import Testing
import AppKit
import Foundation
@testable import MacLibrary

@Suite("Paste loading")
@MainActor
struct ClipboardPasteLoaderTests {

    private let text = "public.utf8-plain-text"
    private let png = "public.png"

    /// A source with scripted behaviour, so timing and failure can be driven exactly.
    private struct FakeSource: ClipboardPasteLoader.Source {
        let available: [String: Data]
        var delay: Duration = .zero
        var failure: (any Error)?

        func conforms(to identifier: String) async -> Bool {
            available[identifier] != nil
        }

        func loadData(for identifier: String) async throws -> Data {
            if delay > .zero { try? await Task.sleep(for: delay) }
            if let failure { throw failure }
            guard let data = available[identifier] else {
                throw ClipboardError.pasteLoadFailed("missing")
            }
            return data
        }
    }

    private final class Recorder {
        var results: [ClipboardPasteResult] = []
        var callCount: Int { results.count }
    }

    private func makeLoader(acceptedTypes: [String]? = nil,
                            timeout: TimeInterval = 5,
                            recorder: Recorder) throws -> ClipboardPasteLoader {
        try ClipboardPasteLoader(acceptedTypes: acceptedTypes ?? [text, png],
                                 timeout: timeout,
                                 validator: MockClipboardTypeIdentifierValidating(),
                                 onPaste: { recorder.results.append($0) })
    }

    /// Waits for `count` results, and for one more that would come with them.
    private func waitForResults(_ recorder: Recorder, count: Int = 1) async throws {
        let deadline = Date().addingTimeInterval(10)
        while recorder.callCount < count, Date() < deadline {
            try await Task.sleep(for: .milliseconds(5))
        }
        #expect(recorder.callCount == count)
        await drainMainQueue(times: 3)
    }

    /// Holds a provider's answer until the test lets it go, and says when it was asked.
    @MainActor
    private final class Gate {
        private(set) var wasAsked = false
        private var isOpen = false

        func answer() { isOpen = true }

        /// Ignores a cancellation, as the callback of a real provider does.
        func pass() async {
            wasAsked = true
            while !isOpen { try? await Task.detached { try await Task.sleep(for: .milliseconds(2)) }.value }
        }

        func waitUntilAsked() async {
            await waitUntil { wasAsked }
            #expect(wasAsked)
        }
    }

    /// Counts the answers the loader has dealt with, so that a test of a late answer waits until that
    /// answer has had its effect, and not for a time.
    @MainActor
    private final class Answers {
        private(set) var count = 0

        init(of loader: ClipboardPasteLoader) {
            loader.afterRecordForTesting = { [weak self] in self?.count += 1 }
        }

        func wait(for expected: Int) async {
            await waitUntil { count == expected }
            #expect(count == expected)
        }
    }

    private struct GatedSource: ClipboardPasteLoader.Source {
        let available: [String: Data]
        let gate: Gate

        func conforms(to identifier: String) async -> Bool { available[identifier] != nil }

        func loadData(for identifier: String) async throws -> Data {
            await gate.pass()
            return available[identifier] ?? Data()
        }
    }

    // MARK: - PT-01

    @Test("PT-01: every provider is loaded and returned")
    func loadsEveryProvider() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(recorder: recorder)

        loader.load(from: [
            FakeSource(available: [text: Data("a".utf8)]),
            FakeSource(available: [text: Data("b".utf8)]),
            FakeSource(available: [png: Data("c".utf8)]),
        ])
        try await waitForResults(recorder)

        let result = try #require(recorder.results.first)
        #expect(result.items.count == 3)
        #expect(result.failures.isEmpty)
        #expect(!result.isPartial)
    }

    @Test("no providers means an empty result, not a failure")
    func emptyInputIsEmptyResult() throws {
        let recorder = Recorder()
        let loader = try makeLoader(recorder: recorder)

        loader.load(from: [])

        let result = try #require(recorder.results.first)
        #expect(result.isEmpty)
        #expect(!result.isCompleteFailure)
    }

    // MARK: - PT-02 / PT-07

    @Test("PT-02: one failure does not stop the others")
    func partialFailure() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(recorder: recorder)

        loader.load(from: [
            FakeSource(available: [text: Data("a".utf8)]),
            FakeSource(available: [text: Data("b".utf8)],
                       failure: ClipboardError.pasteLoadFailed("boom")),
            FakeSource(available: [text: Data("c".utf8)]),
        ])
        try await waitForResults(recorder)

        let result = try #require(recorder.results.first)
        #expect(result.items.count == 2)
        #expect(result.failures.count == 1)
        #expect(result.isPartial)
        #expect(!result.isCompleteFailure)
    }

    @Test("PT-07: every provider failing is a complete failure, not a partial one")
    func completeFailure() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(recorder: recorder)

        loader.load(from: [
            FakeSource(available: [text: Data("a".utf8)],
                       failure: ClipboardError.pasteLoadFailed("boom")),
            FakeSource(available: [text: Data("b".utf8)],
                       failure: ClipboardError.pasteLoadFailed("boom")),
        ])
        try await waitForResults(recorder)

        let result = try #require(recorder.results.first)
        #expect(result.isCompleteFailure)
        // Partial means "some worked", so it must be false when none did.
        #expect(!result.isPartial)
    }

    @Test("a provider with no accepted type is a failure, not a silent drop")
    func unmatchedProviderFails() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(acceptedTypes: [text], recorder: recorder)

        loader.load(from: [FakeSource(available: ["public.rtf": Data("a".utf8)])])
        try await waitForResults(recorder)

        let result = try #require(recorder.results.first)
        #expect(result.failures.count == 1)
        #expect(result.items.isEmpty)
    }

    // MARK: - PT-03

    @Test("PT-03: a provider that never answers is timed out and onPaste still runs once")
    func timeoutDeliversOnce() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(timeout: 0.1, recorder: recorder)

        loader.load(from: [
            FakeSource(available: [text: Data("fast".utf8)]),
            FakeSource(available: [text: Data("slow".utf8)], delay: .seconds(10)),
        ])
        try await waitForResults(recorder)

        #expect(recorder.callCount == 1)
        let result = try #require(recorder.results.first)
        #expect(result.items.count == 1)
        #expect(result.failures.count == 1)
        #expect(result.failures.first?.error == .pasteLoadTimedOut(seconds: 0))
    }

    @Test("PT-03: every provider index appears exactly once in the result")
    func everyIndexAccountedFor() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(timeout: 0.1, recorder: recorder)

        loader.load(from: [
            FakeSource(available: [text: Data("a".utf8)]),
            FakeSource(available: [text: Data("b".utf8)], delay: .seconds(10)),
            FakeSource(available: [text: Data("c".utf8)],
                       failure: ClipboardError.pasteLoadFailed("boom")),
        ])
        try await waitForResults(recorder)

        let result = try #require(recorder.results.first)
        let indexes = result.items.map(\.providerIndex) + result.failures.map(\.providerIndex)
        #expect(Set(indexes) == [0, 1, 2])
        #expect(indexes.count == 3)
    }

    // MARK: - PT-04

    @Test("PT-04: the accepted type order decides which representation is loaded")
    func typePriorityIsDeterministic() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(acceptedTypes: [png, text], recorder: recorder)

        // The provider can supply both; the caller's first choice must win.
        loader.load(from: [FakeSource(available: [text: Data("t".utf8), png: Data("p".utf8)])])
        try await waitForResults(recorder)

        let item = try #require(recorder.results.first?.items.first)
        #expect(item.data.representations.keys.sorted() == [png])
        #expect(item.data.representations[png] == Data("p".utf8))
    }

    @Test("PT-04: reversing the priority reverses the choice")
    func typePriorityReversed() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(acceptedTypes: [text, png], recorder: recorder)

        loader.load(from: [FakeSource(available: [text: Data("t".utf8), png: Data("p".utf8)])])
        try await waitForResults(recorder)

        let item = try #require(recorder.results.first?.items.first)
        #expect(item.data.representations.keys.sorted() == [text])
    }

    // MARK: - PT-05 / PT-06

    @Test("PT-06: results are in input order, not completion order")
    func resultsAreInInputOrder() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(timeout: 5, recorder: recorder)

        // The last provider finishes first.
        loader.load(from: [
            FakeSource(available: [text: Data("a".utf8)], delay: .milliseconds(80)),
            FakeSource(available: [text: Data("b".utf8)], delay: .milliseconds(40)),
            FakeSource(available: [text: Data("c".utf8)]),
        ])
        try await waitForResults(recorder)

        let result = try #require(recorder.results.first)
        #expect(result.items.map(\.providerIndex) == [0, 1, 2])
        #expect(result.items.map { $0.data.representations[self.text] }
                == [Data("a".utf8), Data("b".utf8), Data("c".utf8)])
    }

    @Test("PT-05: cancelling suppresses delivery")
    func cancelSuppressesDelivery() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(timeout: 5, recorder: recorder)

        let gate = Gate()
        let answers = Answers(of: loader)
        loader.load(from: [GatedSource(available: [text: Data("a".utf8)], gate: gate)])
        await gate.waitUntilAsked()
        loader.cancel()
        gate.answer()
        await answers.wait(for: 1)

        // The view that asked for the paste is gone; there is nobody to hand a result to.
        #expect(recorder.callCount == 0)
    }

    @Test("PT-05: cancelling twice is a no-op")
    func cancelIsIdempotent() throws {
        let recorder = Recorder()
        let loader = try makeLoader(recorder: recorder)
        loader.cancel()
        loader.cancel()
        #expect(recorder.callCount == 0)
    }

    @Test("cancelling after delivery does not undo it")
    func cancelAfterDelivery() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(recorder: recorder)

        loader.load(from: [FakeSource(available: [text: Data("a".utf8)])])
        try await waitForResults(recorder)
        loader.cancel()

        #expect(recorder.callCount == 1)
    }

    // MARK: - H-4 repeated presses

    @Test("H-4: a second press delivers its own result")
    func secondPressDelivers() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(recorder: recorder)

        loader.load(from: [FakeSource(available: [text: Data("first".utf8)])])
        try await waitForResults(recorder)
        loader.load(from: [FakeSource(available: [text: Data("second".utf8)])])
        try await waitForResults(recorder, count: 2)

        // The button stays on screen, so the loader outlives one press. Exactly-once is per
        // press, not per loader.
        #expect(recorder.callCount == 2)
        #expect(recorder.results.last?.items.first?.data.representations[text] == Data("second".utf8))
    }

    @Test("H-4: a new press supersedes one still running")
    func newPressSupersedesRunning() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(timeout: 5, recorder: recorder)

        let gate = Gate()
        let answers = Answers(of: loader)
        loader.load(from: [GatedSource(available: [text: Data("slow".utf8)], gate: gate)])
        await gate.waitUntilAsked()
        loader.load(from: [FakeSource(available: [text: Data("fast".utf8)])])
        try await waitForResults(recorder)
        gate.answer()
        await answers.wait(for: 2)

        // The superseded press must not deliver: its result is for a payload the user has
        // already replaced.
        #expect(recorder.callCount == 1)
        #expect(recorder.results.first?.items.first?.data.representations[text] == Data("fast".utf8))
    }

    @Test("H-4: cancelling still suppresses a later press")
    func cancelSuppressesSubsequentPresses() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(recorder: recorder)

        loader.cancel()
        let gate = Gate()
        gate.answer()
        loader.load(from: [GatedSource(available: [text: Data("a".utf8)], gate: gate)])
        // The provider is not even asked. A load that began would ask it on the next turns.
        await drainMainQueue(times: 10)
        #expect(!gate.wasAsked)

        // cancel means the owning view is gone, so nothing may be delivered afterwards.
        #expect(recorder.callCount == 0)
    }

    // MARK: - H-1 unresponsive providers

    /// Never resumes, and ignores cancellation. Stands in for a provider whose callback never
    /// arrives, which a `Task.sleep` based fake cannot represent because sleeping *is*
    /// cancellable.
    private struct HangingSource: ClipboardPasteLoader.Source {
        let available: [String: Data]

        func conforms(to identifier: String) async -> Bool { available[identifier] != nil }

        func loadData(for identifier: String) async throws -> Data {
            await withCheckedContinuation { (_: CheckedContinuation<Void, Never>) in
                // Deliberately dropped: no resume, no cancellation handler.
            }
            return Data()
        }
    }

    @Test("H-1: a provider that never calls back still hits the deadline", .timeLimit(.minutes(1)))
    func hangingProviderStillTimesOut() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(timeout: 0.2, recorder: recorder)

        loader.load(from: [
            FakeSource(available: [text: Data("ok".utf8)]),
            HangingSource(available: [text: Data("never".utf8)]),
        ])
        try await waitForResults(recorder)

        // Waiting for the group to drain would hang here forever.
        #expect(recorder.callCount == 1)
        let result = try #require(recorder.results.first)
        #expect(result.items.count == 1)
        #expect(result.failures.first?.error == .pasteLoadTimedOut(seconds: 0))
    }

    @Test("H-1: every provider hanging still produces a result", .timeLimit(.minutes(1)))
    func allHangingStillTimesOut() async throws {
        let recorder = Recorder()
        let loader = try makeLoader(timeout: 0.2, recorder: recorder)

        loader.load(from: [
            HangingSource(available: [text: Data("a".utf8)]),
            HangingSource(available: [text: Data("b".utf8)]),
        ])
        try await waitForResults(recorder)

        #expect(recorder.callCount == 1)
        #expect(recorder.results.first?.isCompleteFailure == true)
    }

    // MARK: - M-4 / M-5 the production adapter boundary

    /// Exercises `ItemProviderSource` against a real `NSItemProvider`.
    ///
    /// PT-12 and PT-13 inject a fake source, so they never run the adapter, the progress box
    /// or the gate that H-1 also changed. That is the same shape of gap the first review
    /// found: a test that agrees with the implementation's assumptions instead of checking
    /// them.
    @Suite("Item provider adapter")
    @MainActor
    struct ItemProviderSourceTests {

        private let text = "public.utf8-plain-text"

        @Test("the adapter loads through a real NSItemProvider")
        func loadsThroughRealProvider() async throws {
            let provider = NSItemProvider()
            provider.registerDataRepresentation(forTypeIdentifier: text, visibility: .all) { completion in
                completion(Data("real".utf8), nil)
                return nil
            }
            let source = PasteButtonFactory.ItemProviderSource(provider: provider)

            #expect(await source.conforms(to: text))
            #expect(try await source.loadData(for: text) == Data("real".utf8))
        }

        @Test("M-4: cancelling before the Progress exists still cancels the provider work",
              .timeLimit(.minutes(1)))
        func cancelBeforeProgressInstalled() async throws {
            // The provider hands back its Progress only after the load has started, so a task
            // cancelled at the wrong moment can leave a Progress nobody ever cancels. The
            // caller returns either way, which is exactly why this needs its own test.
            let observed = ProgressObserver()
            let provider = NSItemProvider()
            provider.registerDataRepresentation(forTypeIdentifier: text, visibility: .all) { _ in
                let progress = Progress(totalUnitCount: 1)
                observed.value = progress
                // Never completes: only cancellation can end this.
                return progress
            }
            let source = PasteButtonFactory.ItemProviderSource(provider: provider)

            let task = Task { try await source.loadData(for: self.text) }
            // Cancel while the load is starting, so the race is the one described above.
            task.cancel()
            _ = try? await task.value
            try await Task.sleep(for: .milliseconds(300))

            let progress = try #require(observed.value, "the provider should have started")
            #expect(progress.isCancelled, "a Progress installed after cancellation must still be cancelled")
        }

        @Test("M-4: cancelling after the Progress exists cancels it", .timeLimit(.minutes(1)))
        func cancelAfterProgressInstalled() async throws {
            let observed = ProgressObserver()
            let provider = NSItemProvider()
            provider.registerDataRepresentation(forTypeIdentifier: text, visibility: .all) { _ in
                let progress = Progress(totalUnitCount: 1)
                observed.value = progress
                return progress
            }
            let source = PasteButtonFactory.ItemProviderSource(provider: provider)

            let task = Task { try await source.loadData(for: self.text) }
            try await Task.sleep(for: .milliseconds(200))
            task.cancel()
            _ = try? await task.value
            try await Task.sleep(for: .milliseconds(200))

            let progress = try #require(observed.value)
            #expect(progress.isCancelled)
        }

        @Test("a cancelled load reports cancellation rather than hanging", .timeLimit(.minutes(1)))
        func cancelledLoadThrows() async throws {
            let provider = NSItemProvider()
            provider.registerDataRepresentation(forTypeIdentifier: text, visibility: .all) { _ in
                Progress(totalUnitCount: 1)
            }
            let source = PasteButtonFactory.ItemProviderSource(provider: provider)

            let task = Task { try await source.loadData(for: self.text) }
            try await Task.sleep(for: .milliseconds(100))
            task.cancel()

            await #expect(throws: (any Error).self) { _ = try await task.value }
        }
    }

    /// Captures the `Progress` a provider creates, from whichever thread creates it.
    private final class ProgressObserver: @unchecked Sendable {
        private let lock = NSLock()
        private var stored: Progress?
        var value: Progress? {
            get { lock.withLock { stored } }
            set { lock.withLock { stored = newValue } }
        }
    }

    // MARK: - Validation

    @Test("an empty accepted type list is rejected")
    func rejectsEmptyAcceptedTypes() {
        let recorder = Recorder()
        #expect(throws: ClipboardError.invalidTypeIdentifier("")) {
            _ = try self.makeLoader(acceptedTypes: [], recorder: recorder)
        }
    }

    @Test("a malformed accepted type is rejected")
    func rejectsMalformedAcceptedType() throws {
        let validator = MockClipboardTypeIdentifierValidating()
        validator.invalidIdentifiers = ["bad"]
        #expect(throws: ClipboardError.invalidTypeIdentifier("bad")) {
            _ = try ClipboardPasteLoader(acceptedTypes: ["bad"], timeout: 5,
                                         validator: validator, onPaste: { _ in })
        }
    }

    @Test("a timeout outside the allowed range is rejected", arguments: [0.0, -1.0, 301.0])
    func rejectsInvalidTimeout(timeout: TimeInterval) {
        let recorder = Recorder()
        #expect(throws: ClipboardError.invalidConfiguration(
            "Paste timeout must be greater than 0 and at most 300 seconds.")) {
            _ = try self.makeLoader(timeout: timeout, recorder: recorder)
        }
    }
}

@Suite("Paste button lifetime")
@MainActor
struct PasteButtonLifetimeTests {

    private func makeCoordinator() -> ClipboardSystemCoordinator {
        ClipboardSystemCoordinator()
    }

    @Test("PT-08: releasing the container view cancels the paste")
    func deinitCancelsPaste() async throws {
        var cancelled: [ClipboardPasteHandle] = []
        let handle = ClipboardPasteHandle()

        // An explicit nil-out rather than scope exit: NSView subclasses are autoreleased, so
        // leaving the scope does not by itself guarantee deinit has run.
        autoreleasepool {
            var view: ClipboardPasteContainerView? = ClipboardPasteContainerView(
                handle: handle, content: NSView(), onCancel: { cancelled.append($0) })
            view = nil
            #expect(view == nil)
        }

        // The view is the only thing whose lifetime tracks "this paste is still wanted".
        #expect(cancelled == [handle])
    }

    @Test("PT-08: releasing the cancellation holder on main cancels before the release returns")
    func cancellationReleasedOnMainRunsInPlace() {
        var cancelled: [ClipboardPasteHandle] = []
        let handle = ClipboardPasteHandle()
        var holder: PasteCancellation? = PasteCancellation(handle: handle, onCancel: { cancelled.append($0) })
        holder = nil
        #expect(holder == nil)
        #expect(cancelled == [handle])
    }

    /// Stage 0f: the view's nonisolated `deinit` used `MainActor.assumeIsolated` and stopped the
    /// process when the last reference went away off the main thread. The holder's `isolated
    /// deinit` is enqueued on the main actor instead. The holder is released off main directly,
    /// so no `NSView` is deallocated off the main thread here.
    @Test("PT-08: releasing the cancellation holder off main cancels on main, once, without stopping")
    func cancellationReleasedOffMainRunsOnMainOnce() async throws {
        let handle = ClipboardPasteHandle()
        let recorder = MainThreadCallRecorder()
        let seen = Captured<ClipboardPasteHandle>()
        let box = CancellationBox(PasteCancellation(handle: handle, onCancel: { cancelledHandle in
            seen.value = cancelledHandle
            recorder.record()
        }))
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            Thread {
                box.release()
                continuation.resume()
            }.start()
        }
        for _ in 0..<500 where recorder.mainThreadFlags.isEmpty {
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        try await Task.sleep(nanoseconds: 200_000_000)
        #expect(recorder.mainThreadFlags == [true])
        #expect(seen.value == handle)
    }

    /// 0f review v1/v2, Codex A-1 and B-1: released off the main thread, the view's cancellation
    /// reaches the main actor a little later, so the loader can be delivering a result while the
    /// view is already gone. The test releases the lifetime on another thread from inside the
    /// loader's delivery, after the result is built and before the last gate check (a test
    /// hook), and waits for that release: the order "the result is being delivered, then the
    /// view goes away, then the cancellation runs" is fixed, not left to timing. The gate,
    /// closed synchronously on the releasing thread, keeps the result from `onPaste`. The real
    /// loader and coordinator are used with a synthetic provider; no `NSView` is involved.
    @Test("PT-08: a view released off main while a result is delivered stops it before onPaste")
    func viewReleasedOffMainDuringDeliveryDropsTheResult() async throws {
        let coordinator = makeCoordinator()
        let gate = PasteLifetimeGate()
        let deliveries = Captured<Int>()
        let delivered = Captured<Bool>()
        let loader = try ClipboardPasteLoader(acceptedTypes: ["public.utf8-plain-text"],
                                              timeout: 5,
                                              validator: MockClipboardTypeIdentifierValidating(),
                                              gate: gate,
                                              onPaste: { _ in deliveries.value = (deliveries.value ?? 0) + 1 })
        let handle = coordinator.registerPasteLoader(loader)
        let box = LifetimeBox(PasteViewLifetime(
            gate: gate,
            cancellation: PasteCancellation(handle: handle, onCancel: { coordinator.cancelPaste($0) })))
        let stillRegisteredAtRelease = Captured<Bool>()
        let gateClosedAtRelease = Captured<Bool>()
        loader.beforeFinalGateCheckForTesting = {
            // The result for this press is built; the view goes away now, on another thread.
            Self.releaseOnAnotherThreadAndWait(box)
            gateClosedAtRelease.value = !gate.isOpen
            // The cancellation was queued behind this delivery, so it has not run yet.
            stillRegisteredAtRelease.value = coordinator.registeredPasteLoaderCount == 1
            delivered.value = true
        }

        loader.load(from: [ImmediateSource()])
        // The delivery runs on the main actor; wait until it has (the hook ran).
        for _ in 0..<500 where delivered.value == nil {
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        #expect(delivered.value == true)
        #expect(gateClosedAtRelease.value == true)
        #expect(stillRegisteredAtRelease.value == true)
        #expect(deliveries.value == nil)  // stopped by the gate, before onPaste
        // The cancellation then runs on the main actor.
        for _ in 0..<500 where coordinator.registeredPasteLoaderCount != 0 {
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        #expect(coordinator.registeredPasteLoaderCount == 0)
        #expect(deliveries.value == nil)
    }

    @Test("PT-08: releasing the lifetime on main closes the gate and cancels before returning")
    func lifetimeReleasedOnMainClosesAndCancelsInPlace() throws {
        let coordinator = makeCoordinator()
        let gate = PasteLifetimeGate()
        let loader = try ClipboardPasteLoader(acceptedTypes: ["public.utf8-plain-text"],
                                              timeout: 5,
                                              validator: MockClipboardTypeIdentifierValidating(),
                                              gate: gate,
                                              onPaste: { _ in })
        let handle = coordinator.registerPasteLoader(loader)
        var lifetime: PasteViewLifetime? = PasteViewLifetime(
            gate: gate,
            cancellation: PasteCancellation(handle: handle, onCancel: { coordinator.cancelPaste($0) }))
        #expect(lifetime != nil)
        lifetime = nil
        #expect(!gate.isOpen)
        #expect(coordinator.registeredPasteLoaderCount == 0)
    }

    /// Releases the box's lifetime on another thread and waits for that release. Synchronous
    /// on purpose: the main actor does not run in between.
    private static func releaseOnAnotherThreadAndWait(_ box: LifetimeBox) {
        let released = DispatchSemaphore(value: 0)
        Thread {
            box.release()
            released.signal()
        }.start()
        released.wait()
    }

    @Test("PT-16: an accepted type the system cannot resolve is rejected, not dropped")
    func undeclaredAcceptedTypeThrows() {
        // The pasteboard takes any well formed identifier, but PasteButton is built from
        // UTType values. An earlier revision ran `compactMap { UTType($0) }` and returned a
        // button that accepted nothing at all (R11-H2).
        let coordinator = makeCoordinator()

        #expect(throws: ClipboardError.invalidTypeIdentifier("com.mycompany.myformat")) {
            _ = try PasteButtonFactory.makePasteButton(
                acceptedTypes: ["public.utf8-plain-text", "com.mycompany.myformat"],
                timeout: 5,
                validator: MockClipboardTypeIdentifierValidating(),
                register: { coordinator.registerPasteLoader($0) },
                cancel: { coordinator.cancelPaste($0) },
                onPaste: { _ in })
        }
        // The throw happens before registration, so nothing is left for the caller to release.
        #expect(coordinator.registeredPasteLoaderCount == 0)
    }

    @Test("PT-16: system declared types build a button and register one loader")
    func declaredAcceptedTypesSucceed() throws {
        let coordinator = makeCoordinator()

        let view = try PasteButtonFactory.makePasteButton(
            acceptedTypes: ["public.utf8-plain-text", "public.png"],
            timeout: 5,
            validator: MockClipboardTypeIdentifierValidating(),
            register: { coordinator.registerPasteLoader($0) },
            cancel: { coordinator.cancelPaste($0) },
            onPaste: { _ in })

        #expect(view is ClipboardPasteContainerView)
        #expect(coordinator.registeredPasteLoaderCount == 1)
    }

    @Test("PT-08: cancelling a paste twice does not crash")
    func cancelPasteIsIdempotent() throws {
        let coordinator = makeCoordinator()
        let loader = try ClipboardPasteLoader(acceptedTypes: ["public.utf8-plain-text"],
                                              timeout: 5,
                                              validator: MockClipboardTypeIdentifierValidating(),
                                              onPaste: { _ in })
        let handle = coordinator.registerPasteLoader(loader)
        #expect(coordinator.registeredPasteLoaderCount == 1)

        coordinator.cancelPaste(handle)
        coordinator.cancelPaste(handle)
        coordinator.cancelPaste(ClipboardPasteHandle())

        #expect(coordinator.registeredPasteLoaderCount == 0)
    }

    @Test("the coordinator holds the loader until the paste is cancelled")
    func coordinatorOwnsLoader() throws {
        let coordinator = makeCoordinator()
        let loader = try ClipboardPasteLoader(acceptedTypes: ["public.utf8-plain-text"],
                                              timeout: 5,
                                              validator: MockClipboardTypeIdentifierValidating(),
                                              onPaste: { _ in })
        _ = coordinator.registerPasteLoader(loader)
        #expect(coordinator.registeredPasteLoaderCount == 1)
    }
}

/// Carries the only reference to a `PasteCancellation` to another thread, so that the release
/// happens there.
private final class CancellationBox: Sendable {
    private let holder: Mutex<PasteCancellation?>

    init(_ holder: PasteCancellation) {
        self.holder = Mutex(holder)
    }

    func release() {
        holder.withLock { $0 = nil }
    }
}

/// Carries the only reference to a `PasteViewLifetime` to another thread, so that the release
/// happens there.
private final class LifetimeBox: Sendable {
    private let lifetime: Mutex<PasteViewLifetime?>

    init(_ lifetime: PasteViewLifetime) {
        self.lifetime = Mutex(lifetime)
    }

    func release() {
        lifetime.withLock { $0 = nil }
    }
}

/// A provider that returns its data at once.
private struct ImmediateSource: ClipboardPasteLoader.Source {
    func conforms(to identifier: String) async -> Bool {
        true
    }

    func loadData(for identifier: String) async throws -> Data {
        Data("x".utf8)
    }
}
