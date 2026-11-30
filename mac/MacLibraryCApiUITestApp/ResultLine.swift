//
//  ResultLine.swift
//  MacLibraryCApiUITestApp
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp", category: "ResultLine")

/// The one result line a UI test reads (`capi.result`): `#<n> <text>`, n counting from 1 every time a callback of
/// a row reports (C ABI design part 2, 12.2). A test waits for the next number and reads its text, so that an extra
/// completion shows as a number that moved too far.
@MainActor
final class ResultLine {
    static let shared = ResultLine()

    let field: NSTextField
    private var count = 0

    private init() {
        field = NSTextField(labelWithString: "#0 ready")
        field.setAccessibilityIdentifier("capi.result")
    }

    /// From the main thread only: the C callbacks of this app come there.
    func add(_ text: String) {
        count += 1
        logger.debug("[add] number: \(self.count, privacy: .public), length: \(text.utf8.count, privacy: .public)")
        field.stringValue = "#\(count) \(text)"
    }
}
