//
//  SharePresentationItem.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "SharePresentationItem")

/// One share picker request in ``ModalPresentationQueue`` (SW-13; Swift design 6.3.3).
///
/// It holds the presentation slot while its picker is shown: from its start until the picker
/// closed (a service took the items) or the share completed (closed without a choice, or failed),
/// whichever comes first. So a dialog requested meanwhile waits, and a share is never anchored on
/// a dialog of the library; once a service runs (a Mail window, for example), dialogs and panels
/// open again (stage 1b review v1, Claude A-1). The share itself runs in `perform` (resolving the
/// window and the anchor, then the picker); its result closes the box. A second share while the
/// first one's service runs is refused by the queue when it is accepted: the queue keeps the
/// accepted share's box apart from the slot (``ShareError/alreadyInProgress``; stage 1b review v2).
@MainActor
final class SharePresentationItem: ModalPresentationItem {
    let requestBox: RequestBox
    let kind: ModalPresentationKind = .share
    let modalSessionWindow: AnyObject? = nil

    private let perform: @MainActor (_ pickerClosed: @escaping @MainActor @Sendable () -> Void) async -> ShareItemResult
    private var task: Task<Void, Never>?

    init(box: RequestBox,
         perform: @escaping @MainActor (_ pickerClosed: @escaping @MainActor @Sendable () -> Void) async -> ShareItemResult) {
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
        // The queue ignores a second call of `finished`, so the slot is given back once: when the
        // picker closed, or at the end.
        task = Task { @MainActor in
            let result = await perform {
                logger.debug("[start] the picker closed; the slot is given back while the service runs")
                finished()
            }
            logger.debug("[start] share ended: \(result.logName, privacy: .public)")
            box.close(.completed(result))
            finished()
        }
    }

    /// Sharing has no cancellation: the queue calls this only for the shown item whose box was
    /// cancelled (a waiting item is removed without it), and a share has no cancel entry, so it is
    /// not reached (stage 1b review v1 C-3, v2 Codex C-1).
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
