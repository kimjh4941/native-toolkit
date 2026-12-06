//
//  ShareReceiver.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary

/// What the functions of Share.h do (C ABI design part 2, 5.1, 5.2, 6.4; MP2-20): the entry's checks and copies in
/// `ShareMapping`, the accepted request to the main thread, the manager with `.foreground` and the picker anchored to
/// the presenter (MP1-18), the result handle and the completion. A share cannot be cancelled. The content and the
/// service's name are never logged.
enum ShareReceiver {
    /// The calls of the manager. Tests replace them (`use(_:)`), with a manager over a repository of their own, so that
    /// nothing is shown (part 2, 12.1 "Share の同時の 2 つ目").
    struct Operations: Sendable {
        typealias Done = @MainActor @Sendable (Result<ShareResult, ShareError>) -> Void

        var share: @MainActor @Sendable (ShareContent, @escaping Done) -> Void
        var shareViaService: @MainActor @Sendable (ShareContent, String, @escaping Done) -> Void

        /// `manager`'s 2.0.0 entry points: the foreground window (MP2-1), the picker on its content view (MP1-18), the
        /// library's one queue (a share accepted and not completed makes the next one `alreadyInProgress`).
        static func manager(_ manager: MacShareManager) -> Operations {
            Operations(
                share: { content, done in manager.share(content: content, presenter: .foreground, anchor: .presenter, completion: done) },
                shareViaService: { content, name, done in
                    manager.shareViaService(content: content, serviceName: name, presenter: .foreground, completion: done)
                })
        }

        static let library = manager(.shared)
    }

    @MainActor private(set) static var operations = Operations.library

    /// Replaces the calls of the manager (tests).
    @MainActor
    static func use(_ replacement: Operations) {
        CApiLog.share.debug("[use] operations: provided")
        operations = replacement
    }

    private static let none = ntk_share_error(NTK_SHARE_ERROR_NONE)
    private static let systemCode: UInt32 = 0

    @MainActor
    static func finish(_ registration: Registration<ntk_share_result_fn>, _ result: Result<ShareResult, ShareError>,
                       function: String = #function) {
        switch result {
        case .success(let value):
            let mapped = ShareMapping.result(of: value)
            CApiLog.share.debug("[finish] function: \(function, privacy: .public), id: \(registration.id, privacy: .public), completed: \(mapped.completed, privacy: .public)")
            // The handle is made in the delivery, so that one nobody would receive is not made.
            registration.complete { callback, userData, _ in callback(userData, none, systemCode, ShareHandles.makeResult(mapped)) }
        case .failure(let failure):
            let error = ShareMapping.error(for: failure)
            CApiLog.share.error("[finish] function: \(function, privacy: .public), id: \(registration.id, privacy: .public), error: \(error, privacy: .public)")
            registration.complete { callback, userData, _ in callback(userData, error, systemCode, nil) }
        }
    }

    /// Steps 2 to 7 of acceptance (part 1, 5.7): a NULL callback and what `input` throws are rejected, with `release`
    /// on this thread. What `input` returns holds no pointer of the caller. A share cannot be cancelled, so the
    /// CANCELED row of the registry never runs for it.
    private static func accept<Input: Sendable>(
        _ callback: ntk_share_result_fn?, _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
        function: String = #function, input: () throws(ShareRejection) -> Input,
        start: @escaping @MainActor @Sendable (Input, Registration<ntk_share_result_fn>) -> Void
    ) -> ntk_share_error {
        guard let callback else {
            CApiLog.share.error("[accept] \(function, privacy: .public): the callback is NULL")
            return Entry.reject(.invalidParameter, userData: userData, release: release, function: function)
        }
        do throws(ShareRejection) {
            let value = try input()
            return Registry.accept(callback: callback, userData: userData, release: release,
                                   canceled: { callback, userData, _ in callback(userData, ntk_share_error(NTK_SHARE_ERROR_UNKNOWN), systemCode, nil) },
                                   start: { start(value, $0) })
        } catch {
            return Entry.reject(error.value, userData: userData, release: release, function: function)
        }
    }

    /// OP-42: the picker. While another share was accepted and has not completed, the library completes this one at
    /// once with `alreadyInProgress` (SHOW_FAILED); in the background, `notForeground` (NOT_FOREGROUND).
    static func share(_ request: UnsafePointer<ntk_share_request>?, _ callback: ntk_share_result_fn?,
                      _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_share_error {
        CApiLog.share.debug("[share] request: \(request == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, input: { () throws(ShareRejection) in
            try ShareMapping.content(request)
        }, start: { content, registration in
            operations.share(content) { finish(registration, $0) }
        })
    }

    /// OP-43: a named service, with the picker's rules (MP2-20). The name is checked before the request: NULL and ""
    /// are INVALID_PARAMETER.
    static func shareWithService(_ serviceName: UnsafePointer<CChar>?, _ request: UnsafePointer<ntk_share_service_request>?,
                                 _ callback: ntk_share_result_fn?, _ userData: UnsafeMutableRawPointer?,
                                 _ release: ntk_release_fn?) -> ntk_share_error {
        CApiLog.share.debug("[shareWithService] serviceName: \(serviceName == nil ? "nil" : "provided", privacy: .public), request: \(request == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, input: { () throws(ShareRejection) in
            (try ShareMapping.serviceName(serviceName), try ShareMapping.serviceContent(request))
        }, start: { input, registration in
            operations.shareViaService(input.1, input.0) { finish(registration, $0) }
        })
    }
}
