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

    /// The line's fixed width: inside the window (1000 wide, 12 of margin each side) on the VM's 1024 x 768 display. A
    /// label sized by its text widened the window past the display on a long line (TB-6's VM runs: 1167 to 1200).
    static let width: CGFloat = 960

    private init() {
        field = NSTextField(labelWithString: "#0 ready")
        field.setAccessibilityIdentifier("capi.result")
        // One line of a fixed width, cut at its end on the screen: the window never changes size. The whole text stays
        // the accessibility value the UI tests read (`add`).
        field.lineBreakMode = .byTruncatingTail
        field.maximumNumberOfLines = 1
        field.cell?.truncatesLastVisibleLine = true
        field.translatesAutoresizingMaskIntoConstraints = false
        field.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)
        field.setContentHuggingPriority(.defaultLow, for: .horizontal)
        field.widthAnchor.constraint(equalToConstant: Self.width).isActive = true
        field.setAccessibilityValue("#0 ready")
    }

    /// From the main thread only: the C callbacks of this app come there. The screen may show the line cut; its
    /// accessibility value is always the whole line.
    func add(_ text: String) {
        count += 1
        logger.debug("[add] number: \(self.count, privacy: .public), length: \(text.utf8.count, privacy: .public)")
        let line = "#\(count) \(text)"
        field.stringValue = line
        field.setAccessibilityValue(line)
    }
}
