//
//  GetSnapshotUseCase.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "GetSnapshotUseCase")

/// Describes a pasteboard's types without reading any payload.
///
/// - Important: Not reading the payload does **not** guarantee the system will refrain from
///   telling the user the pasteboard was accessed.
@MainActor
public struct GetSnapshotUseCase {


    private let repository: any ClipboardRepository

    /// Creates the use case with the ports it needs. Dependencies are injected so a test can substitute mocks.
    public init(repository: any ClipboardRepository) {
        self.repository = repository
    }

    /// - Parameters:
    ///   - matchingTypes: `nil` disables filtering; matching is by UTI conformance.
    ///   - scope: The pasteboard to read.
    /// - Throws: ``ClipboardError/emptyTypeFilter`` for an empty array, which would otherwise
    ///   be indistinguishable from an empty pasteboard at the call site.
    public func callAsFunction(matchingTypes: [String]?,
                               scope: PasteboardScope) throws -> ClipboardSnapshot {
        logger.debug("[callAsFunction] matchingTypes: \(matchingTypes.map(ClipboardLog.types) ?? "nil", privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try repository.snapshot(matchingTypes: matchingTypes, scope: scope)
    }
}
