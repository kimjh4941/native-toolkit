//
//  ClipboardLog.swift
//  MacLibrary
//

import AppKit
import Foundation

/// Redaction helpers for clipboard logging.
///
/// Clipboard payloads routinely contain passwords, tokens and personal data, so the logging
/// rule that every method logs its parameters has to be satisfied without echoing the
/// contents. These helpers describe shape and size instead of value.
enum ClipboardLog {

    /// Describes a URL by scheme and host only. Path and query are never logged, and a file URL
    /// keeps nothing of its path (a file name can name a document; stage 1b review v1).
    static func url(_ value: URL?) -> String {
        guard let value else { return "url(nil)" }
        let scheme = value.scheme ?? "?"
        if value.isFileURL {
            return "url(file)"
        }
        return "url(\(scheme)://\(value.host() ?? "?"))"
    }

    /// Describes a file system path by its length only (mac.md: paths are never logged).
    static func path(_ value: String?) -> String {
        guard let value else { return "path(nil)" }
        return "path(len:\(value.count))"
    }

    /// Describes a pasteboard by its name: the general one verbatim, any other as the same short
    /// hash a scope uses (a name is chosen by the caller and can name a document; stage 1b review
    /// v1, Codex A-1).
    static func pasteboardName(_ value: String) -> String {
        if value == NSPasteboard.Name.general.rawValue { return "pasteboard(general)" }
        return "pasteboard(named:\(shortHash(value)))"
    }

    /// Describes a pasteboard scope. Named pasteboards are reduced to a short hash so that
    /// log lines can still be correlated without leaking the name.
    static func scope(_ value: PasteboardScope) -> String {
        switch value {
        case .general:
            return "scope(general)"
        case .named(let name):
            return "scope(named:\(shortHash(name)))"
        case .unique(let name):
            return "scope(unique:\(shortHash(name)))"
        }
    }

    /// Describes clipboard content by item and representation counts plus total size.
    static func content(_ value: ClipboardContent) -> String {
        let reps = value.items.reduce(0) { $0 + $1.representations.count }
        return "content(items:\(value.items.count), reps:\(reps), bytes:\(value.totalBytes))"
    }

    /// Describes uniform type identifiers by their count only: an identifier can be the app's
    /// own (mac.md: UTIs are a user's values, `.private`; stage 1b review v1, Codex B-4).
    static func types(_ value: [String]) -> String {
        "types(count:\(value.count))"
    }

    /// Describes a creation request. A requested name is reduced to the same short hash a
    /// resolved scope uses, so the two can be correlated without either leaking the name.
    ///
    /// Interpolating the request itself printed `named("secret")` verbatim at five call sites
    /// (R-S2-H1). These descriptions are logged with `privacy: .public`, so a name in them would
    /// reach whatever collects the logs.
    static func request(_ value: PasteboardCreationRequest) -> String {
        switch value {
        case .named(let name):
            return "request(named:\(shortHash(name)))"
        case .unique:
            return "request(unique)"
        }
    }

    private static func shortHash(_ value: String) -> String {
        var hasher = Hasher()
        hasher.combine(value)
        return String(format: "%08x", UInt32(truncatingIfNeeded: hasher.finalize()))
    }
}
