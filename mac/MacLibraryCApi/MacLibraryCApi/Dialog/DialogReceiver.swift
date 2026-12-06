//
//  DialogReceiver.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary
import Synchronization

/// What the functions of Dialog.h do (C ABI design part 2, 5.1 to 5.3, 6.2; MP2-19): the entry's checks and copies
/// in `DialogMapping`, then the request is registered and started on the caller's thread (`acceptStartingHere`):
/// `MacDialogManager.show` binds the registration's box before the ID is published, with `.foreground` (part 1,
/// MP1-11). A cancel only asks the manager to close the box (`cancelWaitingForLibrary`) and waits for the library's
/// completion, CANCELED from a block of the main run loop; so the completion and the release always come through
/// `complete`, once. Titles, messages and paths are never logged.
enum DialogReceiver {
    /// The calls of the manager. Tests replace them (`use(_:)`), so that what the receiver does is seen without
    /// a dialog where that is the point (part 2, 12.1).
    struct Operations: Sendable {
        typealias Completion = @MainActor @Sendable (Result<DialogAnswer, DialogError>) -> Void

        /// Any thread: the box is bound to the request before this returns.
        var show: @Sendable (DialogRequest, RequestBox, @escaping Completion) -> Void
        /// Any thread; never waits.
        var cancel: @Sendable (RequestBox) -> Void

        static let manager = Operations(
            show: { request, box, completion in
                MacDialogManager.shared.show(request, presenter: .foreground, requestBox: box, completion: completion)
            },
            cancel: { box in MacDialogManager.shared.cancel(box) })
    }

    /// From any thread: a show and a cancel may come from any thread.
    private static let current = Mutex<Operations>(.manager)

    static var operations: Operations {
        current.withLock { $0 }
    }

    /// Replaces the calls of the manager (tests).
    static func use(_ replacement: Operations) {
        CApiLog.dialog.debug("[use] operations: provided")
        current.withLock { $0 = replacement }
    }

    /// A Dialog request closes its box through the manager (part 2, 5.3; OP-20).
    static let cancelKind = CancellableKind(name: "dialog") { box in operations.cancel(box) }

    private static let none = ntk_dialog_error(NTK_DIALOG_ERROR_NONE)
    private static let unknown = ntk_dialog_error(NTK_DIALOG_ERROR_UNKNOWN)
    private static let systemCode: UInt32 = 0

    // MARK: - Accepting

    /// Steps 2 to 7 of acceptance (part 1, 5.7) the MP2-19 way: a NULL callback and what `input` throws are
    /// rejected with `release` on this thread and the output 0. What `input` returns holds no pointer of the
    /// caller.
    private static func show(_ help: ntk_dialog_help_fn?, _ callback: ntk_dialog_result_fn?, _ userData: UnsafeMutableRawPointer?,
                             _ release: ntk_release_fn?, _ outRequestID: UnsafeMutablePointer<UInt64>?, function: String = #function,
                             input: () throws(EntryError) -> DialogInput) -> ntk_dialog_error {
        outRequestID?.pointee = 0
        guard let callback else {
            CApiLog.dialog.error("[show] \(function, privacy: .public): the callback is NULL")
            return Entry.reject(.invalidParameter, userData: userData, release: release, function: function)
        }
        do throws(EntryError) {
            let value = try input()
            let operations = operations
            return Registry.acceptStartingHere(callback: callback, userData: userData, release: release, cancellable: cancelKind,
                                              outRequestID: outRequestID) { registration in
                start(value, help, registration, operations)
            }
        } catch {
            return Entry.reject(error, userData: userData, release: release, function: function)
        }
    }

    /// On the caller's thread, inside `acceptStartingHere`.
    private static func start(_ input: DialogInput, _ help: ntk_dialog_help_fn?, _ registration: Registration<ntk_dialog_result_fn>,
                              _ operations: Operations) {
        CApiLog.dialog.debug("[start] id: \(registration.id, privacy: .public), help: \(help == nil ? "nil" : "provided", privacy: .public)")
        // A request that can be cancelled has its box from the moment it is registered.
        guard let box = registration.requestBox else {
            CApiLog.dialog.error("[start] no request box")
            MainQueue.async { registration.complete { callback, userData, id in callback(userData, id, unknown, systemCode, nil) } }
            return
        }
        let onHelp = help.map { help in helpHandler(help, registration) }
        operations.show(input.request(onHelp: onHelp), box) { finish(registration, $0) }
    }

    /// The help button's event (MP2-5): on the main thread inside the alert's modal session, while the request has
    /// not completed. The library calls it neither after the completion nor after a cancel; the state is checked
    /// as well, and the release never overlaps it.
    private static func helpHandler(_ help: @escaping ntk_dialog_help_fn,
                                    _ registration: Registration<ntk_dialog_result_fn>) -> @MainActor @Sendable () -> Void {
        let event = HelpEvent(call: help)
        return { @MainActor in
            CApiLog.dialog.debug("[help] id: \(registration.id, privacy: .public), state: \(String(describing: registration.currentState), privacy: .public)")
            guard registration.isActive else { return }
            registration.runCallback { event.call(registration.userData, registration.id) }
        }
    }

    /// The C help callback, carried to the main thread. `@unchecked Sendable` is P1-17's (1), as for the callback of
    /// a `Registration`: a C function pointer that is only called, on the main thread.
    private struct HelpEvent: @unchecked Sendable {
        let call: ntk_dialog_help_fn
    }

    @MainActor
    static func finish(_ registration: Registration<ntk_dialog_result_fn>, _ result: Result<DialogAnswer, DialogError>) {
        CApiLog.dialog.debug("[finish] id: \(registration.id, privacy: .public)")
        switch result {
        case .success(let answer):
            guard let value = DialogMapping.result(of: answer) else {
                registration.complete { callback, userData, id in callback(userData, id, unknown, systemCode, nil) }
                return
            }
            registration.complete { callback, userData, id in callback(userData, id, none, systemCode, DialogHandles.makeResult(value)) }
        case .failure(let failure):
            let error = DialogMapping.error(for: failure)
            CApiLog.dialog.error("[finish] error: \(error, privacy: .public), code: \(failure.errorCode, privacy: .public)")
            registration.complete { callback, userData, id in callback(userData, id, error, systemCode, nil) }
        }
    }

    // MARK: - OP-17 to OP-19

    static func alert(_ request: UnsafePointer<ntk_dialog_alert_request>?, _ help: ntk_dialog_help_fn?, _ callback: ntk_dialog_result_fn?,
                      _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                      _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_dialog_error {
        CApiLog.dialog.debug("[alert] request: \(request == nil ? "nil" : "provided", privacy: .public), help: \(help == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public), outRequestID: \(outRequestID == nil ? "nil" : "provided", privacy: .public)")
        return show(help, callback, userData, release, outRequestID) { () throws(EntryError) in .alert(try DialogMapping.alert(request)) }
    }

    static func openPanel(_ request: UnsafePointer<ntk_dialog_open_panel_request>?, _ callback: ntk_dialog_result_fn?,
                          _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                          _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_dialog_error {
        CApiLog.dialog.debug("[openPanel] request: \(request == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public), outRequestID: \(outRequestID == nil ? "nil" : "provided", privacy: .public)")
        return show(nil, callback, userData, release, outRequestID) { () throws(EntryError) in try DialogMapping.openPanel(request) }
    }

    static func savePanel(_ request: UnsafePointer<ntk_dialog_save_panel_request>?, _ callback: ntk_dialog_result_fn?,
                          _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                          _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_dialog_error {
        CApiLog.dialog.debug("[savePanel] request: \(request == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public), outRequestID: \(outRequestID == nil ? "nil" : "provided", privacy: .public)")
        return show(nil, callback, userData, release, outRequestID) { () throws(EntryError) in try DialogMapping.savePanel(request) }
    }

    // MARK: - OP-20

    /// From any thread; does not wait. An id that is unknown, completed or not a Dialog's does nothing (part 2,
    /// 5.3).
    static func cancel(_ requestID: UInt64) -> ntk_dialog_error {
        CApiLog.dialog.debug("[cancel] requestID: \(requestID, privacy: .public)")
        Registry.cancelWaitingForLibrary(id: requestID, request: cancelKind)
        return none
    }
}
