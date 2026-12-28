//
//  ClipboardTypedCallbackTests.swift
//  IosLibraryTests
//

import Foundation
import Testing
@testable import IosLibrary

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
/// `MockClipboardRepository` and `PendingClipboardLoader`; no pasteboard is touched.
@MainActor
@Suite(.serialized)
struct ClipboardTypedCallbackTests {
    private let repository = MockClipboardRepository()
    private let loader = PendingClipboardLoader()

    private func makeManager() -> IosClipboardManager {
        IosClipboardManager(useCases: ClipboardUseCases(
            repository: repository, loader: loader, typeValidator: MockClipboardTypeIdentifierValidating()))
    }

    private func waitUntil(_ condition: @MainActor () -> Bool) async {
        let deadline = Date().addingTimeInterval(5)
        while !condition(), Date() < deadline {
            try? await Task.sleep(for: .milliseconds(5))
        }
        // A second result would come on one of the next turns.
        try? await Task.sleep(for: .milliseconds(50))
    }

    @Test func everyFormReportsItsValueOnce() async {
        let manager = makeManager()
        repository.stubbedReadResult = ClipboardReadResult(items: [], numberOfItems: 3)
        repository.stubbedData = Data([1, 2])
        repository.stubbedDetectedPatterns = [.number]
        let copy = Received<Void>(), append = Received<Void>(), clear = Received<Void>(), remove = Received<Void>()
        let read = Received<ClipboardReadResult>(), data = Received<Data?>(), snapshot = Received<ClipboardSnapshot>()
        let create = Received<PasteboardScope>()
        let patterns = Received<Set<ClipboardDetectionPattern>>(), values = Received<ClipboardDetectedValues>()

        manager.copy(.plainText("a"), onResult: { copy.add($0) })
        manager.append(.plainText("a"), onResult: { append.add($0) })
        manager.read(onResult: { read.add($0) })
        manager.readData(utType: "public.png", onResult: { data.add($0) })
        manager.snapshot(onResult: { snapshot.add($0) })
        manager.clear(onResult: { clear.add($0) })
        manager.createPasteboard(.unique, onResult: { create.add($0) })
        manager.removePasteboard(.unique("x"), onResult: { remove.add($0) })
        manager.detectPatterns([.number], onResult: { patterns.add($0) })
        manager.detectValues([.number], onResult: { values.add($0) })
        // As the `completion:` forms, on a later turn of the main actor.
        #expect(copy.results.isEmpty && read.results.isEmpty && remove.results.isEmpty)
        await waitUntil { !values.results.isEmpty && !patterns.results.isEmpty }

        #expect(copy.value != nil && append.value != nil && clear.value != nil && remove.value != nil)
        #expect(read.value?.numberOfItems == 3)
        #expect(data.value == .some(Data([1, 2])))
        #expect(snapshot.value == repository.stubbedSnapshot)
        #expect(create.value == repository.stubbedCreatedScope)
        #expect(patterns.value == [.number])
        #expect(values.value == .empty)
    }

    /// The error itself arrives, with its associated values; one of the system arrives as `unknown`.
    @Test func everyFormReportsTheTypedError() async {
        let system = CocoaError(.fileNoSuchFile)
        for (systemError, expected) in [(nil, ClipboardError.contentTooLarge(byteCount: 9, limit: 4)),
                                        (system, .unknown(ClipboardFailureDetail(systemError: system)))] as [(CocoaError?, ClipboardError)] {
            let manager = makeManager()
            repository.shouldFail = true
            repository.errorToThrow = .contentTooLarge(byteCount: 9, limit: 4)
            repository.systemError = systemError
            let done = (0..<4).map { _ in Received<Void>() }
            let read = Received<ClipboardReadResult>(), data = Received<Data?>(), snapshot = Received<ClipboardSnapshot>()
            let create = Received<PasteboardScope>()
            let patterns = Received<Set<ClipboardDetectionPattern>>(), values = Received<ClipboardDetectedValues>()

            manager.copy(.plainText("a"), onResult: { done[0].add($0) })
            manager.append(.plainText("a"), onResult: { done[1].add($0) })
            manager.clear(onResult: { done[2].add($0) })
            manager.removePasteboard(.unique("x"), onResult: { done[3].add($0) })
            manager.read(onResult: { read.add($0) })
            manager.readData(utType: "public.png", onResult: { data.add($0) })
            manager.snapshot(onResult: { snapshot.add($0) })
            manager.createPasteboard(.unique, onResult: { create.add($0) })
            manager.detectPatterns([.number], onResult: { patterns.add($0) })
            manager.detectValues([.number], onResult: { values.add($0) })
            await waitUntil { !values.results.isEmpty && !patterns.results.isEmpty }

            #expect(done.map(\.error) == Array(repeating: expected, count: 4))
            #expect([read.error, data.error, snapshot.error, create.error, patterns.error, values.error]
                    == Array(repeating: expected, count: 6))
        }
    }

    @Test func noDataIsASuccess() async {
        let data = Received<Data?>()
        makeManager().readData(utType: "public.png", onResult: { data.add($0) })
        await waitUntil { !data.results.isEmpty }
        #expect(data.value == .some(nil))
    }

    @Test func aLoadReportsItsItemItsCancellationAndAUsedBox() async {
        let manager = makeManager()
        let box = RequestBox()
        let item = Received<ClipboardLoadedItem>(), refused = Received<ClipboardLoadedItem>()
        manager.loadItem(.text, requestBox: box, onResult: { item.add($0) })
        manager.loadItem(.text, requestBox: box, onResult: { refused.add($0) })
        loader.deliver(.success(.text("t")), id: 0)
        #expect(item.results.isEmpty, "never inside the call")
        await waitUntil { !item.results.isEmpty && !refused.results.isEmpty }
        #expect(item.value == .text("t"))
        #expect(refused.error?.errorCode == ClipboardError.invalidRequest("").errorCode)

        let cancelBox = RequestBox()
        let cancelled = Received<ClipboardLoadedItem>()
        manager.loadItem(.text, requestBox: cancelBox, onResult: { cancelled.add($0) })
        manager.cancelLoad(cancelBox)
        await waitUntil { !cancelled.results.isEmpty }
        #expect(cancelled.error == .cancelled)
    }
}
