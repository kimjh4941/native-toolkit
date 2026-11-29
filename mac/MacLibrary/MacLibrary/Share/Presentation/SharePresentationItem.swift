//
//  SharePresentationItem.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "SharePresentationItem")

/// One share picker request in ``ModalPresentationQueue`` (SW-13; Swift design 6.3.3).
///
/// It holds the presentation slot from its start until the share completed (chosen, closed,
/// or failed), so a dialog requested meanwhile waits, and a share is never
/// anchored on a dialog of the library. The share itself runs in `perform` (resolving the window
/// and the anchor, then the picker); its result closes the box.
@MainActor
final class SharePresentationItem: ModalPresentationItem {
    let requestBox: RequestBox
    let kind: ModalPresentationKind = .share
    let modalSessionWindow: AnyObject? = nil

    private let perform: @MainActor () async -> ShareItemResult
    private var task: Task<Void, Never>?

    init(box: RequestBox, perform: @escaping @MainActor () async -> ShareItemResult) {
        logger.debug("[init]")
        self.requestBox = box
        self.perform = perform
    }

    func start(finished: @escaping @MainActor () -> Void) {
        logger.debug("[start] isClosed: \(self.requestBox.isClosed, privacy: .public)")
        guard !requestBox.isClosed else {
            finished()
            return
        }
        let box = requestBox
        let perform = perform
        task = Task { @MainActor in
            let result = await perform()
            logger.debug("[start] share ended: \(result.logName, privacy: .public)")
            box.close(.completed(result))
            finished()
        }
    }

    /// Sharing has no cancellation (the queue never calls this for a share).
    func endPresentation() {
        logger.debug("[endPresentation] nothing to end for a share")
    }
}

/// The value a share item closes its box with (`RequestBoxOutcome.completed`).
typealias ShareItemResult = Result<ShareResult, ShareError>

extension ShareItemResult {
    /// The failure for a way a share's box never closes (a share has no cancellation and no
    /// release watch, and only the share closes its box, with a share result; SW-12 A'): the
    /// library's own domain, not a system error.
    static let unexpectedOutcome = ShareItemResult.failure(.presentationFailed(FailureDetail(domain: "MacLibrary.Share", code: 0)))

    /// The request's result for each way its box can close.
    static func of(_ outcome: RequestBoxOutcome) -> ShareItemResult {
        switch outcome {
        case .completed(let value):
            return (value as? ShareItemResult) ?? unexpectedOutcome
        case .notForeground: return .failure(.notForeground)
        case .noPresenter: return .failure(.noPresenter)
        case .canceled, .presentationFailed, .dismissedBySystem: return unexpectedOutcome
        }
    }

    var logName: String {
        switch self {
        case .success(let result): return "success(completed: \(result.completed))"
        case .failure(let error): return error.logName
        }
    }
}
