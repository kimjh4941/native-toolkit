//
//  MockClipboardRepository.swift
//  MacLibraryTests
//

import Foundation
@testable import MacLibrary

/// Records every call and returns stubbed values.
///
/// Follows the repository convention of `shouldFail` / `xxxCallCount` / `stubbedXxx` so that a
/// test can assert both the result and the fact that the port was reached exactly once.
@MainActor
final class MockClipboardRepository: ClipboardRepository {

    /// Thrown by every operation when set. Lets a test prove a use case passes errors through
    /// rather than translating them.
    var shouldFail: ClipboardError?
    /// Thrown by every operation when set: an error of the system, not a `ClipboardError`.
    var systemError: (any Error)?
    /// Awaited by the three detections before they answer, so a test can act while one waits
    /// (stage 1b C4: cancelling a detection).
    var detectionGate: (@MainActor () async -> Void)?
    private(set) var detectionCallCount = 0

    // MARK: Recorded calls

    private(set) var createPasteboardCallCount = 0
    private(set) var removePasteboardCallCount = 0
    private(set) var writeCallCount = 0
    private(set) var writePromisedCallCount = 0
    private(set) var appendCallCount = 0
    private(set) var readCallCount = 0
    private(set) var readDataCallCount = 0
    private(set) var snapshotCallCount = 0
    private(set) var clearCallCount = 0
    private(set) var changeCountCallCount = 0

    private(set) var lastRequest: PasteboardCreationRequest?
    private(set) var lastRemovedScope: PasteboardScope?
    private(set) var lastContent: ClipboardContent?
    private(set) var lastOptions: ClipboardCopyOptions?
    private(set) var lastScope: PasteboardScope?
    private(set) var lastOwnership: PasteboardOwnership?
    private(set) var lastUTType: String?
    private(set) var lastMatchingTypes: [String]??

    // MARK: Stubs

    var stubbedScope: PasteboardScope = .unique("mock")
    var stubbedOwnership = PasteboardOwnership(scope: .general, changeCount: 1)
    var stubbedReadResult = ClipboardReadResult(items: [], changeCount: 0)
    var stubbedData: Data?
    var stubbedSnapshot = ClipboardSnapshot(changeCount: 0, itemTypes: [], matchingItemIndexes: [])
    var stubbedClearChangeCount = 1
    var stubbedChangeCount = 0

    private func failIfNeeded() throws {
        if let shouldFail { throw shouldFail }
        if let systemError { throw systemError }
    }

    // MARK: ClipboardRepository

    func createPasteboard(_ request: PasteboardCreationRequest) throws -> PasteboardScope {
        createPasteboardCallCount += 1
        lastRequest = request
        try failIfNeeded()
        return stubbedScope
    }

    func removePasteboard(_ scope: PasteboardScope) throws {
        removePasteboardCallCount += 1
        lastRemovedScope = scope
        try failIfNeeded()
    }

    func write(_ content: ClipboardContent,
               options: ClipboardCopyOptions,
               scope: PasteboardScope) throws -> PasteboardOwnership {
        writeCallCount += 1
        lastContent = content
        lastOptions = options
        lastScope = scope
        try failIfNeeded()
        return stubbedOwnership
    }

    func writePromised(handle: PasteboardPromiseHandle,
                       types: [String],
                       options: ClipboardCopyOptions,
                       scope: PasteboardScope) throws -> PasteboardOwnership {
        writePromisedCallCount += 1
        lastScope = scope
        try failIfNeeded()
        return stubbedOwnership
    }

    func append(_ content: ClipboardContent,
                ownership: PasteboardOwnership) throws -> PasteboardOwnership {
        appendCallCount += 1
        lastContent = content
        lastOwnership = ownership
        try failIfNeeded()
        return stubbedOwnership
    }

    func read(scope: PasteboardScope) throws -> ClipboardReadResult {
        readCallCount += 1
        lastScope = scope
        try failIfNeeded()
        return stubbedReadResult
    }

    func readData(utType: String, scope: PasteboardScope) throws -> Data? {
        readDataCallCount += 1
        lastUTType = utType
        lastScope = scope
        try failIfNeeded()
        return stubbedData
    }

    func snapshot(matchingTypes: [String]?, scope: PasteboardScope) throws -> ClipboardSnapshot {
        snapshotCallCount += 1
        lastMatchingTypes = .some(matchingTypes)
        lastScope = scope
        try failIfNeeded()
        return stubbedSnapshot
    }

    func clear(scope: PasteboardScope) throws -> Int {
        clearCallCount += 1
        lastScope = scope
        try failIfNeeded()
        return stubbedClearChangeCount
    }

    func changeCount(scope: PasteboardScope) throws -> Int {
        changeCountCallCount += 1
        lastScope = scope
        try failIfNeeded()
        return stubbedChangeCount
    }

    func detectPatterns(_ patterns: Set<ClipboardDetectionPattern>,
                        scope: PasteboardScope) async throws -> Set<ClipboardDetectionPattern> {
        detectionCallCount += 1
        await detectionGate?()
        try failIfNeeded()
        return []
    }

    func detectValues(_ patterns: Set<ClipboardDetectionPattern>,
                      scope: PasteboardScope) async throws -> ClipboardDetectedValues {
        detectionCallCount += 1
        await detectionGate?()
        try failIfNeeded()
        return ClipboardDetectedValues(patterns: [])
    }

    func detectMetadata(scope: PasteboardScope) async throws -> ClipboardDetectedMetadata {
        detectionCallCount += 1
        await detectionGate?()
        try failIfNeeded()
        return ClipboardDetectedMetadata(metadataTypes: [], contentTypeIdentifier: nil)
    }

    func accessBehavior(scope: PasteboardScope) throws -> ClipboardAccessBehavior {
        try failIfNeeded()
        return .unavailable
    }
}
