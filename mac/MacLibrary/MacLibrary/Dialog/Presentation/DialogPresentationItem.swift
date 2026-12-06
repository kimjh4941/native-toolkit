//
//  DialogPresentationItem.swift
//  MacLibrary
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "DialogPresentationItem")

/// One dialog or panel request in ``ModalPresentationQueue`` (SW-3, SW-4, SW-5; Swift design 6.3.3).
///
/// When the queue starts it (from a block of the main run loop), the item resolves its presenter
/// (`applicationModal` resolves to nothing; a failure completes the request without showing
/// anything), builds its session, runs `runModal()` and closes the box with the result. The box
/// delivers the completion on the main queue, never inside `runModal()`'s return. A box closed by a
/// cancellation keeps its outcome (`canceled`), whatever `runModal()` returns (8.1.5).
@MainActor
final class DialogPresentationItem: ModalPresentationItem {
    let requestBox: RequestBox
    let kind: ModalPresentationKind = .modal

    private let presenter: PresenterSelection
    private let makeSession: @MainActor () -> any DialogModalSession
    private let resolve: @MainActor (PresenterSelection) -> PresenterResolution
    private let abortModal: @MainActor () -> Void
    private var session: (any DialogModalSession)?

    /// - Parameters:
    ///   - resolve: Resolves the presenter (``PresenterResolver`` over `NSApp`; the tests pass a fake).
    ///   - abortModal: Ends the innermost modal session (`NSApp.abortModal()`; the tests pass a fake).
    init(box: RequestBox, presenter: PresenterSelection,
         makeSession: @escaping @MainActor () -> any DialogModalSession,
         resolve: @escaping @MainActor (PresenterSelection) -> PresenterResolution = { PresenterResolver.resolve($0, for: .modal) },
         abortModal: @escaping @MainActor () -> Void = { NSApp.abortModal() }) {
        logger.debug("[init] presenter: \(presenter.logName, privacy: .public)")
        self.requestBox = box
        self.presenter = presenter
        self.makeSession = makeSession
        self.resolve = resolve
        self.abortModal = abortModal
    }

    var modalSessionWindow: AnyObject? { session?.window }

    func start(finished: @escaping @MainActor () -> Void) {
        logger.debug("[start] presenter: \(self.presenter.logName, privacy: .public), isClosed: \(self.requestBox.isClosed, privacy: .public)")
        defer { finished() }
        guard !requestBox.isClosed else { return }
        if case .failed(let failure) = resolve(presenter) {
            logger.error("[start] not presented: \(failure.logName, privacy: .public)")
            requestBox.close(failure.outcome)
            return
        }
        let session = makeSession()
        self.session = session
        let result = session.run()
        self.session = nil
        logger.debug("[start] runModal returned: \(result.logName, privacy: .public), isClosed: \(self.requestBox.isClosed, privacy: .public)")
        switch result {
        case .answer(let answer):
            requestBox.close(.completed(DialogItemResult.success(answer)))
        case .cancelledBySystem:
            requestBox.close(.dismissedBySystem)
        case .executionFailed:
            requestBox.close(.completed(DialogItemResult.failure(.executionFailed(nil))))
        }
    }

    /// The queue calls this only while this item's window is the innermost modal one (SW-4 (b)).
    func endPresentation() {
        logger.debug("[endPresentation] hasSession: \(self.session != nil, privacy: .public)")
        guard session != nil else { return }
        abortModal()
    }
}

/// The value a dialog item closes its box with (`RequestBoxOutcome.completed`).
typealias DialogItemResult = Result<DialogAnswer, DialogError>

extension DialogItemResult {
    /// The request's result for each way its box can close.
    static func of(_ outcome: RequestBoxOutcome) -> DialogItemResult {
        switch outcome {
        case .completed(let value):
            return (value as? DialogItemResult) ?? .failure(.executionFailed(nil))
        case .canceled: return .failure(.cancelled)
        case .notForeground: return .failure(.notForeground)
        case .noPresenter: return .failure(.noPresenter)
        case .presentationFailed: return .failure(.executionFailed(nil))
        case .dismissedBySystem: return .failure(.cancelledBySystem)
        }
    }
}
