//
//  ClipboardTypedCallbackTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
@testable import MacLibrary

/// The results one form reported, with the thread they arrived on.
@MainActor
private final class Received<Value> {
    private(set) var results: [Result<Value, ClipboardError>] = []
    private(set) var onMain = true

    func add(_ result: Result<Value, ClipboardError>) {
        results.append(result)
        onMain = onMain && Thread.isMainThread
    }

    /// The one value; nil when nothing, a failure, more than one result, or one off the main thread arrived.
    var value: Value? { results.count == 1 && onMain ? try? results[0].get() : nil }
    /// The one error; nil when nothing, a value, more than one result, or one off the main thread arrived.
    var error: ClipboardError? {
        guard results.count == 1, onMain, case .failure(let error) = results[0] else { return nil }
        return error
    }
}

/// The callback forms that report a `Result` (`onResult:`). The manager runs over
/// `MockClipboardRepository`; no pasteboard is touched.
@Suite("Clipboard typed callbacks")
@MainActor
struct ClipboardTypedCallbackTests {
    private let repository = MockClipboardRepository()
    private let text = "public.utf8-plain-text"

    private func makeManager() -> MacClipboardManager {
        let typeValidator = MockClipboardTypeIdentifierValidating()
        let useCases = ClipboardUseCases(repository: repository, registry: MockClipboardPromiseRegistry(),
                                         typeValidator: typeValidator)
        return MacClipboardManager(coordinator: ClipboardSystemCoordinator(), useCases: useCases, typeValidator: typeValidator)
    }

    private func sample() -> ClipboardContent {
        ClipboardContent(items: [ClipboardItemData(representations: [text: Data("v".utf8)])])
    }

    private func waitUntil(_ condition: @MainActor () -> Bool) async {
        let deadline = Date().addingTimeInterval(5)
        while !condition(), Date() < deadline {
            try? await Task.sleep(for: .milliseconds(5))
        }
        // A second result would come on one of the next turns.
        try? await Task.sleep(for: .milliseconds(50))
    }

    @Test("the synchronous forms report their value once, before the call returns")
    func synchronousForms() {
        let manager = makeManager()
        repository.stubbedClearChangeCount = 11
        repository.stubbedData = Data([1, 2])
        let copy = Received<PasteboardOwnership>(), append = Received<PasteboardOwnership>()
        let read = Received<ClipboardReadResult>(), data = Received<Data?>(), snapshot = Received<ClipboardSnapshot>()
        let clear = Received<Int>(), create = Received<PasteboardScope>(), remove = Received<Void>()

        manager.copy(sample(), onResult: { copy.add($0) })
        manager.append(sample(), ownership: repository.stubbedOwnership, onResult: { append.add($0) })
        manager.read(onResult: { read.add($0) })
        manager.readData(utType: text, onResult: { data.add($0) })
        manager.snapshot(onResult: { snapshot.add($0) })
        manager.clear(onResult: { clear.add($0) })
        manager.createPasteboard(.unique, onResult: { create.add($0) })
        manager.removePasteboard(.unique("x"), onResult: { remove.add($0) })

        #expect(copy.value == repository.stubbedOwnership && append.value == repository.stubbedOwnership)
        #expect(read.value == repository.stubbedReadResult)
        #expect(data.value == .some(Data([1, 2])))
        #expect(snapshot.value == repository.stubbedSnapshot)
        #expect(clear.value == 11)
        #expect(create.value == repository.stubbedScope)
        #expect(remove.value != nil)
    }

    @Test("a missing type is a success with no data")
    func noData() {
        let data = Received<Data?>()
        makeManager().readData(utType: text, onResult: { data.add($0) })
        #expect(data.value == .some(nil))
    }

    @Test("the detections report their value once, on a later turn")
    func detections() async {
        let manager = makeManager()
        let patterns = Received<Set<ClipboardDetectionPattern>>(), values = Received<ClipboardDetectedValues>()
        let metadata = Received<ClipboardDetectedMetadata>()
        manager.detectPatterns([.number], requestBox: RequestBox(), onResult: { patterns.add($0) })
        manager.detectValues([.number], requestBox: RequestBox(), onResult: { values.add($0) })
        manager.detectMetadata(requestBox: RequestBox(), onResult: { metadata.add($0) })
        #expect(patterns.results.isEmpty && values.results.isEmpty && metadata.results.isEmpty)
        await waitUntil { !patterns.results.isEmpty && !values.results.isEmpty && !metadata.results.isEmpty }
        #expect(patterns.value == [])
        #expect(values.value == ClipboardDetectedValues(patterns: []))
        #expect(metadata.value == ClipboardDetectedMetadata(metadataTypes: [], contentTypeIdentifier: nil))
    }

    @Test("every form reports the error itself; one of the system arrives as unknown")
    func errors() async {
        let system = NSError(domain: "test", code: 1)
        for isSystem in [false, true] {
            let manager = makeManager()
            repository.shouldFail = isSystem ? nil : .contentTooLarge(bytes: 9, limit: 4)
            repository.systemError = system
            let copy = Received<PasteboardOwnership>(), append = Received<PasteboardOwnership>()
            let read = Received<ClipboardReadResult>(), data = Received<Data?>(), snapshot = Received<ClipboardSnapshot>()
            let clear = Received<Int>(), create = Received<PasteboardScope>(), remove = Received<Void>()
            let patterns = Received<Set<ClipboardDetectionPattern>>(), values = Received<ClipboardDetectedValues>()
            let metadata = Received<ClipboardDetectedMetadata>()

            manager.copy(sample(), onResult: { copy.add($0) })
            manager.append(sample(), ownership: repository.stubbedOwnership, onResult: { append.add($0) })
            manager.read(onResult: { read.add($0) })
            manager.readData(utType: text, onResult: { data.add($0) })
            manager.snapshot(onResult: { snapshot.add($0) })
            manager.clear(onResult: { clear.add($0) })
            manager.createPasteboard(.unique, onResult: { create.add($0) })
            manager.removePasteboard(.unique("x"), onResult: { remove.add($0) })
            manager.detectPatterns([.number], requestBox: RequestBox(), onResult: { patterns.add($0) })
            manager.detectValues([.number], requestBox: RequestBox(), onResult: { values.add($0) })
            manager.detectMetadata(requestBox: RequestBox(), onResult: { metadata.add($0) })
            await waitUntil { !patterns.results.isEmpty && !values.results.isEmpty && !metadata.results.isEmpty }

            let expected = isSystem ? ClipboardError.unknown(String(describing: system)) : .contentTooLarge(bytes: 9, limit: 4)
            #expect([copy.error, append.error, read.error, data.error, snapshot.error, clear.error, create.error, remove.error]
                    == Array(repeating: expected, count: 8))
            // A detection names only the type of a system error, as before.
            let detection = isSystem ? ClipboardError.unknown("NSError") : expected
            #expect([patterns.error, values.error, metadata.error] == Array(repeating: detection, count: 3))
        }
    }

    @Test("a cancelled detection and a used box report their errors")
    func cancelledAndUsed() async {
        let manager = makeManager()
        let gate = ClipboardCancellableDetectionTests.Gate()
        repository.detectionGate = { await gate.wait() }
        let box = RequestBox()
        let cancelled = Received<ClipboardDetectedValues>(), refused = Received<ClipboardDetectedValues>()
        manager.detectValues([.number], requestBox: box, onResult: { cancelled.add($0) })
        manager.detectValues([.number], requestBox: box, onResult: { refused.add($0) })
        await waitUntil { gate.waiting == 1 }
        manager.cancelLoad(box)
        await waitUntil { !cancelled.results.isEmpty && !refused.results.isEmpty }
        // The system's late answer is not a second result.
        gate.open()
        await waitUntil { true }
        #expect(cancelled.error == .cancelled)
        #expect(refused.error?.errorCode == ClipboardError.invalidConfiguration("").errorCode)
    }
}
