//
//  IosClipboardManagerPasteboardTests.swift
//  IosLibraryTests
//
//  The public entries of the manager over a real pasteboard of its own (`withUniqueName()`, never
//  `.general`): what the other tests reach through a mock, here down to the system and back.
//

import Foundation
import Testing
import UIKit
import UniformTypeIdentifiers
@testable import IosLibrary

@MainActor
@Suite(.serialized)
struct IosClipboardManagerPasteboardTests {
    private let manager = IosClipboardManager(timeouts: .default, limits: .default)

    /// Runs `body` with a new pasteboard and removes it afterwards.
    private func withPasteboard(_ body: (PasteboardScope) async throws -> Void) async throws {
        let scope = try await manager.createPasteboard(.unique)
        do {
            try await body(scope)
        } catch {
            try await manager.removePasteboard(scope)
            throw error
        }
        try await manager.removePasteboard(scope)
    }

    @Test func theAsyncFormsWriteReadAndClear() async throws {
        try await withPasteboard { scope in
            try await manager.copy(.plainText("first"), scope: scope)
            try await manager.append(.plainText("second"), scope: scope)

            let read = try await manager.read(scope: scope)
            #expect(read.numberOfItems == 2)
            #expect(read.items.map(\.text) == ["first", "second"])
            let data = try #require(try await manager.readData(utType: UTType.plainText.identifier, scope: scope))
            #expect(String(decoding: data, as: UTF8.self) == "first")
            let snapshot = try await manager.snapshot(matchingTypes: [UTType.plainText.identifier], scope: scope)
            #expect(snapshot.hasStrings)
            #expect(snapshot.numberOfItems == 2)
            #expect(snapshot.matchingItemIndexes == [0, 1])

            try await manager.clear(scope: scope)
            #expect(try await manager.read(scope: scope).numberOfItems == 0)
        }
    }

    @Test func theAsyncDetectionsFindAnAddressOfTheWeb() async throws {
        try await withPasteboard { scope in
            try await manager.copy(.plainText("https://example.com/path"), scope: scope)
            #expect(try await manager.detectPatterns([.probableWebURL, .number], scope: scope) == [.probableWebURL])
            let values = try await manager.detectValues([.probableWebURL], scope: scope)
            #expect(values.detectedPatterns == [.probableWebURL])
            #expect(values.probableWebURL == "https://example.com/path")
        }
    }

    @Test func theDeprecatedCompletionsReportWhatTheSystemHolds() async throws {
        let (created, scope, code): (Bool, PasteboardScope?, String?) = await withCheckedContinuation { continuation in
            manager.createPasteboard(.unique) { isSuccess, scope, code, _ in continuation.resume(returning: (isSuccess, scope, code)) }
        }
        #expect(created)
        #expect(code == nil)
        let made = try #require(scope)
        let copied: Bool = await withCheckedContinuation { continuation in
            manager.copy(.plainText("https://example.com"), scope: made) { isSuccess, _, _ in continuation.resume(returning: isSuccess) }
        }
        #expect(copied)
        let appended: Bool = await withCheckedContinuation { continuation in
            manager.append(.plainText("second"), scope: made) { isSuccess, _, _ in continuation.resume(returning: isSuccess) }
        }
        #expect(appended)
        let snapshot: ClipboardSnapshot? = await withCheckedContinuation { continuation in
            manager.snapshot(scope: made) { _, snapshot, _, _ in continuation.resume(returning: snapshot) }
        }
        #expect(snapshot?.numberOfItems == 2)
        let patterns: Set<ClipboardDetectionPattern>? = await withCheckedContinuation { continuation in
            manager.detectPatterns([.probableWebURL], scope: made) { _, patterns, _, _ in continuation.resume(returning: patterns) }
        }
        #expect(patterns == [.probableWebURL])
        let values: ClipboardDetectedValues? = await withCheckedContinuation { continuation in
            manager.detectValues([.probableWebURL], scope: made) { _, values, _, _ in continuation.resume(returning: values) }
        }
        #expect(values?.probableWebURL == "https://example.com")
        let removed: Bool = await withCheckedContinuation { continuation in
            manager.removePasteboard(made) { isSuccess, _, _ in continuation.resume(returning: isSuccess) }
        }
        #expect(removed)
    }

    @Test func thePasteControlTakesTheTypesItWasMadeFor() throws {
        let view = try manager.makePasteControl(acceptedTypes: [UTType.plainText.identifier], onPaste: { _ in })
        let control = try #require(view.subviews.compactMap { $0 as? UIPasteControl }.first)
        #expect(view.intrinsicContentSize == control.intrinsicContentSize)
        let receiver = try #require(control.target)
        #expect(receiver.canPaste?([NSItemProvider(object: "text" as NSString)]) == true)
        #expect(receiver.canPaste?([NSItemProvider(object: UIColor.red)]) == false)
    }

    @Test func thePasteControlRefusesNoTypesAndABrokenOne() {
        #expect(throws: ClipboardError.self) { try manager.makePasteControl(acceptedTypes: [], onPaste: { _ in }) }
        #expect(throws: ClipboardError.self) { try manager.makePasteControl(acceptedTypes: ["not a type"], onPaste: { _ in }) }
    }
}
