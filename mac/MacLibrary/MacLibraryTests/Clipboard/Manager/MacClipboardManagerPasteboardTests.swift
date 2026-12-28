//
//  MacClipboardManagerPasteboardTests.swift
//  MacLibraryTests
//
//  The public entries of the manager over a real pasteboard of its own (a unique one, never the
//  general one): what the other tests reach through a mock, here down to the system and back.
//

import Foundation
import Testing
@testable import MacLibrary

@Suite("MacClipboardManager over a real pasteboard", .serialized)
@MainActor
struct MacClipboardManagerPasteboardTests {

    private let manager = MacClipboardManager()
    private let text = "public.utf8-plain-text"

    private func content(_ value: String) -> ClipboardContent {
        ClipboardContent(items: [ClipboardItemData(representations: [text: Data(value.utf8)])])
    }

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

    @Test("the async forms write, add, read and clear")
    func writeReadClear() async throws {
        try await withPasteboard { scope in
            let owned = try await manager.copy(content("first"), scope: scope)
            _ = try await manager.append(content("second"), ownership: owned)

            let read = try await manager.read(scope: scope)
            #expect(read.items.map { $0.representations[text] } == [Data("first".utf8), Data("second".utf8)])
            #expect(try await manager.readData(utType: text, scope: scope) == Data("first".utf8))
            let snapshot = try await manager.snapshot(matchingTypes: [text], scope: scope)
            #expect(snapshot.itemTypes.count == 2)
            #expect(snapshot.matchingItemIndexes == [0, 1])
            #expect(try await manager.snapshot(matchingTypes: ["public.png"], scope: scope).matchingItemIndexes == [])

            let cleared = try await manager.clear(scope: scope)
            #expect(cleared > owned.changeCount)
            #expect(try await manager.read(scope: scope).items.isEmpty)
        }
    }

    @Test("readData takes the first item that has the type, not the first item")
    func readDataFromALaterItem() async throws {
        try await withPasteboard { scope in
            let html = "public.html"
            let items = [[html: "<b>a</b>"], [text: "b"], [text: "c", html: "<b>c</b>"]]
                .map { ClipboardItemData(representations: $0.mapValues { Data($0.utf8) }) }
            _ = try await manager.copy(ClipboardContent(items: items), scope: scope)
            #expect(try await manager.readData(utType: text, scope: scope) == Data("b".utf8))
            #expect(try await manager.readData(utType: html, scope: scope) == Data("<b>a</b>".utf8))
            #expect(try await manager.readData(utType: "public.png", scope: scope) == nil)
        }
    }

    @Test("adding after another write is refused")
    func staleOwnership() async throws {
        try await withPasteboard { scope in
            let owned = try await manager.copy(content("first"), scope: scope)
            _ = try await manager.copy(content("other"), scope: scope)
            await #expect(throws: ClipboardError.self) {
                _ = try await manager.append(content("second"), ownership: owned)
            }
            #expect(try await manager.read(scope: scope).items.count == 1)
        }
    }

    @Test("a pattern is found without reading the contents")
    func detectPatterns() async throws {
        guard #available(macOS 15.4, *) else { return }
        try await withPasteboard { scope in
            _ = try await manager.copy(content("https://example.com/path"), scope: scope)
            #expect(try await manager.detectPatterns([.probableWebURL, .number], scope: scope) == [.probableWebURL])
            #expect(try await manager.detectPatterns([.probableWebURL], scope: scope, requestBox: RequestBox()) == [.probableWebURL])
        }
    }

    @Test("the paste button refuses no types, an unknown one and a wrong timeout")
    func pasteButtonArguments() throws {
        _ = try manager.makePasteButton(acceptedTypes: [text], onPaste: { _ in })
        #expect(throws: ClipboardError.self) { try manager.makePasteButton(acceptedTypes: [], onPaste: { _ in }) }
        #expect(throws: ClipboardError.self) { try manager.makePasteButton(acceptedTypes: ["not a type"], onPaste: { _ in }) }
        #expect(throws: ClipboardError.self) { try manager.makePasteButton(acceptedTypes: [text], timeout: 0, onPaste: { _ in }) }
    }
}
