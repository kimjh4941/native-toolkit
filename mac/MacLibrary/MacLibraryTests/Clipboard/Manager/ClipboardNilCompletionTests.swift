//
//  ClipboardNilCompletionTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
@testable import MacLibrary

/// The callback forms with a nil `completion`: the documentation promises that the operation is
/// still performed, only its result is not reported. Until 2.0.0 the value forms skipped the
/// work, because `completion?(true, try work(), 0, nil)` does not evaluate its arguments when
/// `completion` is nil. The manager runs over `MockClipboardRepository`, which counts the calls
/// that reach it; every scope is a unique one the mock only records, so no pasteboard is touched.
@Suite("Clipboard nil completion")
@MainActor
struct ClipboardNilCompletionTests {

    private let scope = PasteboardScope.unique("nil-completion")
    private let text = "public.utf8-plain-text"

    private func makeManager() -> (MacClipboardManager, MockClipboardRepository) {
        let repository = MockClipboardRepository()
        let typeValidator = MockClipboardTypeIdentifierValidating()
        let useCases = ClipboardUseCases(repository: repository, registry: MockClipboardPromiseRegistry(),
                                         typeValidator: typeValidator)
        let manager = MacClipboardManager(coordinator: ClipboardSystemCoordinator(), useCases: useCases,
                                          typeValidator: typeValidator)
        return (manager, repository)
    }

    private func sample() -> ClipboardContent {
        ClipboardContent(items: [ClipboardItemData(representations: [text: Data("v".utf8)])])
    }

    @Test("a synchronous callback form with a nil completion still performs the operation")
    func synchronousFormsPerformTheWork() {
        let (manager, repository) = makeManager()

        manager.copy(sample(), scope: scope, completion: nil)
        manager.append(sample(), ownership: PasteboardOwnership(scope: scope, changeCount: 1), completion: nil)
        manager.read(scope: scope, completion: nil)
        manager.readData(utType: text, scope: scope, completion: nil)
        manager.snapshot(matchingTypes: nil, scope: scope, completion: nil)
        manager.clear(scope: scope, completion: nil)
        manager.createPasteboard(.unique, completion: nil)
        manager.removePasteboard(scope, completion: nil)

        #expect(repository.writeCallCount == 1)
        #expect(repository.appendCallCount == 1)
        #expect(repository.readCallCount == 1)
        #expect(repository.readDataCallCount == 1)
        #expect(repository.snapshotCallCount == 1)
        #expect(repository.clearCallCount == 1)
        #expect(repository.createPasteboardCallCount == 1)
        #expect(repository.removePasteboardCallCount == 1)
    }

    @Test("an asynchronous callback form with a nil completion still performs the operation")
    func asynchronousFormsPerformTheWork() async {
        let (manager, repository) = makeManager()

        manager.detectPatterns([.links], scope: scope, completion: nil)
        manager.detectValues([.links], scope: scope, completion: nil)
        manager.detectMetadata(scope: scope, completion: nil)

        // The detections hop through a Task; wait for the three to reach the repository.
        let deadline = Date().addingTimeInterval(5)
        while repository.detectionCallCount < 3, Date() < deadline {
            await drainMainQueue()
            try? await Task.sleep(nanoseconds: 10_000_000)
        }
        #expect(repository.detectionCallCount == 3)
    }
}
