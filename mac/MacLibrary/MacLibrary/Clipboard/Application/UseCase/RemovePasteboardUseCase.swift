//
//  RemovePasteboardUseCase.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "RemovePasteboardUseCase")

/// OP-08. Releases a pasteboard's server side resources.
@MainActor
public struct RemovePasteboardUseCase {


    private let repository: any ClipboardRepository

    /// Creates the use case with the ports it needs. Dependencies are injected so a test can substitute mocks.
    public init(repository: any ClipboardRepository) {
        self.repository = repository
    }

    /// - Throws: ``ClipboardError/cannotReleaseStandardPasteboard(name:)`` for the general
    ///   pasteboard and the other standard names. Releasing one would break other apps, so the
    ///   refusal is unconditional (RK-07).
    public func callAsFunction(_ scope: PasteboardScope) throws {
        logger.debug("[callAsFunction] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        try repository.removePasteboard(scope)
    }
}
