//
//  ClipboardCallbackFormsFromOutsideTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
// Not `@testable`: this file sees what an app sees.
import MacLibrary

/// The two callback forms side by side in an app's code. That this file compiles is the point: the
/// `onResult:` forms must not make a call or a reference to a `completion:` form ambiguous.
@Suite("Clipboard callback forms from outside")
@MainActor
struct ClipboardCallbackFormsFromOutsideTests {
    @Test("references to the completion forms resolve")
    func references() {
        let manager = MacClipboardManager.shared
        _ = manager.copy(_:options:scope:completion:)
        _ = manager.append(_:ownership:completion:)
        _ = manager.read(scope:completion:)
        _ = manager.readData(utType:scope:completion:)
        _ = manager.snapshot(matchingTypes:scope:completion:)
        _ = manager.clear(scope:completion:)
        _ = manager.createPasteboard(_:completion:)
        _ = manager.removePasteboard(_:completion:)
        _ = manager.detectPatterns(_:scope:requestBox:completion:)
        _ = manager.detectValues(_:scope:requestBox:completion:)
        _ = manager.detectMetadata(scope:requestBox:completion:)
        _ = manager.detectMetadata(scope:completion:)
        _ = manager.read(scope:onResult:)
        _ = manager.detectMetadata(scope:requestBox:onResult:)
    }

    /// A trailing closure picks its form by its parameters. Runs on a unique pasteboard.
    @Test("both forms work with trailing closures")
    func trailingClosures() async throws {
        let manager = MacClipboardManager.shared
        let scope = try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<PasteboardScope, any Error>) in
            manager.createPasteboard(.unique) { result in continuation.resume(with: result.mapError { $0 as any Error }) }
        }
        let content = ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("both".utf8)])])
        let copied = await withCheckedContinuation { continuation in
            manager.copy(content, scope: scope) { isSuccess, _, _, _ in continuation.resume(returning: isSuccess) }
        }
        #expect(copied)
        let old: Int? = await withCheckedContinuation { continuation in
            manager.read(scope: scope) { _, result, _, _ in continuation.resume(returning: result?.items.count) }
        }
        let new: Int? = await withCheckedContinuation { continuation in
            manager.read(scope: scope) { result in continuation.resume(returning: try? result.get().items.count) }
        }
        #expect(old == 1 && new == 1)
        manager.clear(scope: scope, completion: nil)
        manager.removePasteboard(scope) { _, _, _ in }
    }
}
