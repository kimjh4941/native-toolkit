//
//  DetectMetadataUseCase.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "DetectMetadataUseCase")

/// OP-11. Reads the limited metadata the system exposes without the contents.
@MainActor
public struct DetectMetadataUseCase {


    private let repository: any ClipboardRepository

    /// Creates the use case with the ports it needs. Dependencies are injected so a test can substitute mocks.
    public init(repository: any ClipboardRepository) {
        self.repository = repository
    }

    /// Reads the metadata the system can report.
    public func callAsFunction(scope: PasteboardScope) async throws -> ClipboardDetectedMetadata {
        logger.debug("[callAsFunction] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try await repository.detectMetadata(scope: scope)
    }
}
