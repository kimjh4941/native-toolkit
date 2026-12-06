//
//  ClipboardHandles.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary

/// What an `ntk_clipboard_read_result*` points to: the change count, and per item its types (sorted, so that the
/// order is the same every time) and the data of each.
final class ClipboardReadResultHandle {
    struct Item {
        let types: [HandleBuffer]
        let data: [String: HandleBuffer]
    }

    let changeCount: Int64
    let items: [Item]

    init(_ result: ClipboardReadResult) {
        changeCount = Int64(result.changeCount)
        // Every type is listed under the name the C ABI gives out (U+0000 becomes U+FFFD, part 1, 5.9), as on iOS, and
        // its data is kept under that same name, so that ntk_clipboard_read_result_data finds every type the result
        // lists. When two names become the same, both are listed and the name finds the data of the type whose own
        // name it is (as ntk_clipboard_read_data_async would read it), or else of the first in the sorted order of the
        // pasteboard's names.
        items = result.items.map { item in
            var types: [HandleBuffer] = []
            var data: [String: HandleBuffer] = [:]
            for (name, value) in item.representations.sorted(by: { $0.key < $1.key }) {
                let bytes = CApiString.outputUTF8(name)
                types.append(HandleBuffer(bytes))
                let given = String(decoding: bytes, as: UTF8.self)
                if data[given] == nil || name == given { data[given] = HandleBuffer(value) }
            }
            return Item(types: types, data: data)
        }
    }
}

/// What an `ntk_clipboard_snapshot*` points to.
final class ClipboardSnapshotHandle {
    let changeCount: Int64
    let itemTypes: [[HandleBuffer]]
    let matching: [Int]

    init(_ snapshot: ClipboardSnapshot) {
        changeCount = Int64(snapshot.changeCount)
        itemTypes = snapshot.itemTypes.map { $0.map(ClipboardHandles.buffer) }
        matching = snapshot.matchingItemIndexes
    }
}

/// What an `ntk_clipboard_change*` points to.
final class ClipboardChangeHandle {
    let scopeKind: ntk_clipboard_scope_kind
    let scopeName: HandleBuffer?
    let changeCount: Int64

    init(_ change: ClipboardChange) {
        scopeKind = change.scopeKind
        scopeName = change.scopeName.map(ClipboardHandles.buffer)
        changeCount = change.changeCount
    }
}

/// What a change event says, as the C ABI can say it: each listener gets a handle of its own.
struct ClipboardChange: Sendable, Equatable {
    let scopeKind: ntk_clipboard_scope_kind
    let scopeName: String?
    let changeCount: Int64
}

/// The handles of Clipboard.h and the reads of them (part 2, 6.1). A handle of another type, NULL and an index out
/// of range read as NULL, 0 or -1. Pasteboard names and types are what the user copied: never logged.
enum ClipboardHandles {
    static func buffer(_ text: String) -> HandleBuffer {
        HandleBuffer(CApiString.outputUTF8(text))
    }

    static func makeReadResult(_ result: ClipboardReadResult) -> OpaquePointer {
        CApiLog.clipboard.debug("[makeReadResult] items: \(result.items.count, privacy: .public)")
        return Handle.retained(ClipboardReadResultHandle(result))
    }

    static func makeSnapshot(_ snapshot: ClipboardSnapshot) -> OpaquePointer {
        CApiLog.clipboard.debug("[makeSnapshot] items: \(snapshot.itemTypes.count, privacy: .public)")
        return Handle.retained(ClipboardSnapshotHandle(snapshot))
    }

    static func makeChange(_ change: ClipboardChange) -> OpaquePointer {
        CApiLog.clipboard.debug("[makeChange] scopeKind: \(change.scopeKind, privacy: .public)")
        return Handle.retained(ClipboardChangeHandle(change))
    }

    /// The change an event says, or nil for a scope this version does not know (it reaches no listener).
    static func change(of event: ClipboardChangeEvent) -> ClipboardChange? {
        CApiLog.clipboard.debug("[change] changeCount: \(event.changeCount, privacy: .public)")
        guard let parts = ClipboardMapping.parts(of: event.scope) else {
            CApiLog.clipboard.error("[change] dropped: a scope this version does not know")
            return nil
        }
        return ClipboardChange(scopeKind: parts.kind, scopeName: parts.name, changeCount: Int64(event.changeCount))
    }

    // MARK: - ntk_clipboard_read_result

    static func readChangeCount(_ handle: OpaquePointer?) -> Int64 {
        Handle.borrow(handle, as: ClipboardReadResultHandle.self)?.changeCount ?? -1
    }

    static func readItemCount(_ handle: OpaquePointer?) -> Int {
        Handle.borrow(handle, as: ClipboardReadResultHandle.self)?.items.count ?? 0
    }

    private static func readItem(_ handle: OpaquePointer?, _ item: Int) -> ClipboardReadResultHandle.Item? {
        guard let items = Handle.borrow(handle, as: ClipboardReadResultHandle.self)?.items, items.indices.contains(item) else { return nil }
        return items[item]
    }

    static func readTypeCount(_ handle: OpaquePointer?, _ item: Int) -> Int {
        readItem(handle, item)?.types.count ?? 0
    }

    static func readTypeAt(_ handle: OpaquePointer?, _ item: Int, _ index: Int, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        guard let types = readItem(handle, item)?.types, types.indices.contains(index) else { return Handle.text(of: nil, outSize) }
        return Handle.text(of: types[index], outSize)
    }

    /// The data of `type` in `item`; NULL (size 0) when the item has no such type or `type` is not a string of the
    /// C ABI. Empty data is a pointer with size 0.
    static func readData(_ handle: OpaquePointer?, _ item: Int, _ type: UnsafePointer<CChar>?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<UInt8>? {
        outSize?.pointee = 0
        guard let entry = readItem(handle, item), let name = try? CApiString.required(type), let buffer = entry.data[name] else { return nil }
        outSize?.pointee = buffer.count
        return UnsafePointer(buffer.storage)
    }

    // MARK: - ntk_clipboard_snapshot

    static func snapshotChangeCount(_ handle: OpaquePointer?) -> Int64 {
        Handle.borrow(handle, as: ClipboardSnapshotHandle.self)?.changeCount ?? -1
    }

    static func snapshotItemCount(_ handle: OpaquePointer?) -> Int {
        Handle.borrow(handle, as: ClipboardSnapshotHandle.self)?.itemTypes.count ?? 0
    }

    private static func snapshotItem(_ handle: OpaquePointer?, _ item: Int) -> [HandleBuffer]? {
        guard let items = Handle.borrow(handle, as: ClipboardSnapshotHandle.self)?.itemTypes, items.indices.contains(item) else { return nil }
        return items[item]
    }

    static func snapshotTypeCount(_ handle: OpaquePointer?, _ item: Int) -> Int {
        snapshotItem(handle, item)?.count ?? 0
    }

    static func snapshotTypeAt(_ handle: OpaquePointer?, _ item: Int, _ index: Int, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        guard let types = snapshotItem(handle, item), types.indices.contains(index) else { return Handle.text(of: nil, outSize) }
        return Handle.text(of: types[index], outSize)
    }

    static func snapshotMatchingCount(_ handle: OpaquePointer?) -> Int {
        Handle.borrow(handle, as: ClipboardSnapshotHandle.self)?.matching.count ?? 0
    }

    static func snapshotMatchingAt(_ handle: OpaquePointer?, _ index: Int) -> Int64 {
        guard let matching = Handle.borrow(handle, as: ClipboardSnapshotHandle.self)?.matching, matching.indices.contains(index) else { return -1 }
        return Int64(matching[index])
    }

    // MARK: - ntk_clipboard_change

    /// -1 for NULL: 0 is GENERAL (iOS's rule, P2-29; as `ntk_dialog_result_answer_kind`).
    static func changeScopeKind(_ handle: OpaquePointer?) -> ntk_clipboard_scope_kind {
        Handle.borrow(handle, as: ClipboardChangeHandle.self)?.scopeKind ?? -1
    }

    static func changeScopeName(_ handle: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: Handle.borrow(handle, as: ClipboardChangeHandle.self)?.scopeName, outSize)
    }

    static func changeCount(_ handle: OpaquePointer?) -> Int64 {
        Handle.borrow(handle, as: ClipboardChangeHandle.self)?.changeCount ?? -1
    }
}
