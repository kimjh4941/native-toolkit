//
//  ClearClipboardUseCase.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ClearClipboardUseCase")

/// OP-06. Empties a pasteboard.
@MainActor
public struct ClearClipboardUseCase {


    private let repository: any ClipboardRepository

    /// Creates the use case with the ports it needs. Dependencies are injected so a test can substitute mocks.
    public init(repository: any ClipboardRepository) {
        self.repository = repository
    }

    /// - Returns: The change count after clearing.
    public func callAsFunction(scope: PasteboardScope) throws -> Int {
        logger.debug("[callAsFunction] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try repository.clear(scope: scope)
    }
}
