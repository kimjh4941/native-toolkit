//
//  ClipboardUseCases.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ClipboardUseCases")

/// Every clipboard use case, assembled once and handed to the manager.
///
/// The aggregate exists so that ``MacClipboardManager`` takes one dependency instead of
/// seventeen, and so that the wiring order is expressed in a single place. It holds no state
/// and calls no port itself: it only builds the use cases and hands them out.
@MainActor
public struct ClipboardUseCases {


    // MARK: Content

    /// Replaces the pasteboard contents.
    public let copy: CopyContentUseCase
    /// Adds items to a pasteboard this app still owns.
    public let append: AppendContentUseCase
    /// Reads every item and representation.
    public let read: ReadContentUseCase
    /// Reads the bytes for one type identifier.
    public let readData: ReadDataUseCase
    /// Describes the types present without reading any payload.
    public let snapshot: GetSnapshotUseCase
    /// Empties the pasteboard.
    public let clear: ClearClipboardUseCase

    // MARK: Pasteboard lifetime

    /// Creates or fetches a pasteboard.
    public let createPasteboard: CreatePasteboardUseCase
    /// Releases a pasteboard's server side resources.
    public let removePasteboard: RemovePasteboardUseCase

    // MARK: Detection

    /// Reports which patterns the pasteboard matches.
    public let detectPatterns: DetectPatternsUseCase
    /// Reads the matched values themselves.
    public let detectValues: DetectValuesUseCase
    /// Reads limited metadata.
    public let detectMetadata: DetectMetadataUseCase
    /// Current pasteboard access behaviour.
    public let accessBehavior: GetAccessBehaviorUseCase

    // MARK: Observation

    /// One-shot change check for returning to the foreground.
    public let checkForegroundChange: CheckForegroundChangeUseCase
    /// Internal. Current change count, for the change monitor.
    public let changeCount: GetChangeCountUseCase
    /// Shared with the polling monitor so both see the same last observed change count.
    public let changeTracker: ClipboardChangeTracker

    /// Builds every use case from the three ports.
    ///
    /// - Parameters:
    ///   - repository: The pasteboard port every use case reads and writes through.
    ///   - registry: The port that owns the system objects a copy registers (lazy data providers).
    ///   - typeValidator: The port that validates and compares uniform type identifiers.
    ///   - limits: Size thresholds for the content validator. Injectable so tests can use small
    ///     values without allocating large payloads.
    public init(repository: any ClipboardRepository,
                registry: any ClipboardPromiseRegistry,
                typeValidator: any ClipboardTypeIdentifierValidating,
                limits: ClipboardLimits = .default) {
        logger.debug("[init] limits: \(limits.maxTotalBytes, privacy: .public)")
        let validator = ClipboardContentValidator(limits: limits, typeValidator: typeValidator)
        let tracker = ClipboardChangeTracker()

        self.copy = CopyContentUseCase(repository: repository, registry: registry,
                                       validator: validator)
        self.append = AppendContentUseCase(repository: repository, validator: validator)
        self.read = ReadContentUseCase(repository: repository)
        self.readData = ReadDataUseCase(repository: repository)
        self.snapshot = GetSnapshotUseCase(repository: repository)
        self.clear = ClearClipboardUseCase(repository: repository)

        self.createPasteboard = CreatePasteboardUseCase(repository: repository)
        self.removePasteboard = RemovePasteboardUseCase(repository: repository)

        self.detectPatterns = DetectPatternsUseCase(repository: repository)
        self.detectValues = DetectValuesUseCase(repository: repository)
        self.detectMetadata = DetectMetadataUseCase(repository: repository)
        self.accessBehavior = GetAccessBehaviorUseCase(repository: repository)

        self.changeTracker = tracker
        self.checkForegroundChange = CheckForegroundChangeUseCase(repository: repository,
                                                                  tracker: tracker)
        self.changeCount = GetChangeCountUseCase(repository: repository)
    }
}
