//
//  DialogTestSupport.swift
//  MacLibraryCApiTests
//

import CoreFoundation
import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

// The C callbacks of Dialog.h, recording into a `ClipboardProbe` (the probe is not the clipboard's: it records any
// callback). A closure with no capture is a C function.

/// The completion: everything the result says, then the result freed.
let probeDialogResult: ntk_dialog_result_fn = { userData, id, error, systemCode, result in
    ClipboardProbe.from(userData)?.record("result id=\(id) error=\(error) system=\(systemCode) \(describeDialogResult(result))")
    ntk_dialog_result_free(result)
}

let probeDialogHelp: ntk_dialog_help_fn = { userData, id in
    ClipboardProbe.from(userData)?.record("help id=\(id)")
}

/// What a result handle reads as, in one line; "nil" for NULL.
func describeDialogResult(_ result: OpaquePointer?) -> String {
    guard result != nil else { return "result=nil" }
    func text(_ read: (UnsafeMutablePointer<Int>) -> UnsafePointer<CChar>?) -> String {
        var size = -1
        guard let value = read(&size) else { return "nil(\(size))" }
        let string = String(cString: value)
        return string.utf8.count == size ? string : "\(string)(size \(size))"
    }
    let paths = (0..<ntk_dialog_result_path_count(result)).map { index in text { ntk_dialog_result_path_at(result, index, $0) } }
    return "kind=\(ntk_dialog_result_answer_kind(result)) button=\(ntk_dialog_result_button_index(result))"
        + " title=\(text { ntk_dialog_result_button_title(result, $0) }) suppression=\(ntk_dialog_result_suppression_checked(result))"
        + " paths=\(paths) directory=\(text { ntk_dialog_result_directory(result, $0) }) save=\(text { ntk_dialog_result_save_path(result, $0) })"
}

let dialogNone = ntk_dialog_error(NTK_DIALOG_ERROR_NONE)
let dialogInvalid = ntk_dialog_error(NTK_DIALOG_ERROR_INVALID_PARAMETER)
let dialogCanceled = ntk_dialog_error(NTK_DIALOG_ERROR_CANCELED)

/// Stands for `MacDialogManager` (part 2, 12.1): `show` binds the box on the caller's thread and keeps the request,
/// the library's answer comes on the main queue, and a cancel completes once with `cancelled` from a block of the
/// main run loop (common modes), as the library's cancellation of a dialog does. Nothing of AppKit is used.
final class FakeDialogManager: @unchecked Sendable {
    struct Shown {
        let request: DialogRequest
        let box: RequestBox
        let onMain: Bool
        /// What the caller's out_request_id held while the library was called.
        let publishedID: UInt64?
    }

    private let lock = NSLock()
    private var shownRequests: [Shown] = []
    private var pending: [ObjectIdentifier: DialogReceiver.Operations.Completion] = [:]
    /// Every completion `show` was given, kept after the cancel and the answer (`deliverLate`).
    private var everyCompletion: [ObjectIdentifier: DialogReceiver.Operations.Completion] = [:]
    private var cancelCount = 0
    private var lateCount = 0

    /// Read during `show`, to see whether the ID was already published.
    var watchedID: UnsafeMutablePointer<UInt64>?

    var shown: [Shown] { lock.withLock { shownRequests } }
    var cancels: Int { lock.withLock { cancelCount } }
    var pendingCount: Int { lock.withLock { pending.count } }
    /// How many `deliverLate` answers reached the receiver's completion.
    var lateDeliveries: Int { lock.withLock { lateCount } }

    func operations() -> DialogReceiver.Operations {
        DialogReceiver.Operations(
            show: { [self] request, box, completion in
                let id = watchedID?.pointee
                lock.withLock {
                    shownRequests.append(Shown(request: request, box: box, onMain: Thread.isMainThread, publishedID: id))
                    pending[ObjectIdentifier(box)] = completion
                    everyCompletion[ObjectIdentifier(box)] = completion
                }
            },
            cancel: { [self] box in cancel(box) })
    }

    /// Any thread. A box that completed, or was never shown, does nothing.
    func cancel(_ box: RequestBox) {
        let completion = lock.withLock { () -> DialogReceiver.Operations.Completion? in
            cancelCount += 1
            return pending.removeValue(forKey: ObjectIdentifier(box))
        }
        guard let completion else { return }
        CFRunLoopPerformBlock(CFRunLoopGetMain(), CFRunLoopMode.commonModes.rawValue) {
            MainActor.assumeIsolated { completion(.failure(.cancelled)) }
        }
        CFRunLoopWakeUp(CFRunLoopGetMain())
    }

    /// Ends every request still waiting, as cancelled, so that no registration outlives its test.
    func cancelAll() {
        shown.forEach { cancel($0.box) }
    }

    /// The library's answer for the last request shown, on the main queue, unless it was cancelled first.
    func finish(_ result: Result<DialogAnswer, DialogError>) {
        guard let box = shown.last?.box else { return XCTFail("nothing was shown") }
        let completion = lock.withLock { pending.removeValue(forKey: ObjectIdentifier(box)) }
        guard let completion else { return }
        DispatchQueue.main.async { MainActor.assumeIsolated { completion(result) } }
    }

    /// The completion `show` was given for the last request shown, called again on the main queue whatever happened to
    /// the request: after its cancel or its answer, as a library that broke its "once" would. The answer reaches the
    /// receiver (`lateDeliveries` counts it), which must drop it (TB-3〜TB-5 review C-1).
    func deliverLate(_ result: Result<DialogAnswer, DialogError>) {
        guard let box = shown.last?.box else { return XCTFail("nothing was shown") }
        guard let completion = lock.withLock({ everyCompletion[ObjectIdentifier(box)] }) else { return XCTFail("no completion was kept") }
        DispatchQueue.main.async { [self] in
            MainActor.assumeIsolated { completion(result) }
            lock.withLock { lateCount += 1 }
        }
    }

    /// The help button of the last request shown, on the main thread; false when it has no help handler.
    @MainActor
    func pressHelp() -> Bool {
        guard case .alert(_, _, _, _, _, _, let onHelp)? = shown.last?.request, let onHelp else { return false }
        onHelp()
        return true
    }
}

/// Builds the C requests of Dialog.h. What it allocates lives until `free`.
extension CInputs {
    func button(_ title: String?, key: String? = nil, isDefault: Bool = false) -> ntk_dialog_alert_button {
        var button = ntk_dialog_alert_button()
        button.struct_size = UInt32(MemoryLayout<ntk_dialog_alert_button>.size)
        button.title = title.map(text)
        button.key_equivalent = key.map(text)
        button.is_default = isDefault ? 1 : 0
        return button
    }

    func alert(title: String? = "Title", buttons: [ntk_dialog_alert_button]? = nil,
               edit: (inout ntk_dialog_alert_request) -> Void = { _ in }) -> UnsafePointer<ntk_dialog_alert_request> {
        var request = ntk_dialog_alert_request()
        request.struct_size = UInt32(MemoryLayout<ntk_dialog_alert_request>.size)
        request.title = title.map(text)
        let made = buttons ?? [button("OK")]
        request.buttons = made.isEmpty ? nil : array(made)
        request.button_count = made.count
        edit(&request)
        return one(request)
    }

    func icon(kind: Int, value: String? = nil, edit: (inout ntk_dialog_icon) -> Void = { _ in }) -> UnsafePointer<ntk_dialog_icon> {
        var icon = ntk_dialog_icon()
        icon.struct_size = UInt32(MemoryLayout<ntk_dialog_icon>.size)
        icon.kind = ntk_dialog_icon_kind(kind)
        icon.value = value.map(text)
        edit(&icon)
        return one(icon)
    }

    func texts(_ values: [String]) -> UnsafePointer<UnsafePointer<CChar>?> {
        array(values.map { Optional(text($0)) })
    }

    func openPanel(edit: (inout ntk_dialog_open_panel_request) -> Void = { _ in }) -> UnsafePointer<ntk_dialog_open_panel_request> {
        var request = ntk_dialog_open_panel_request()
        request.struct_size = UInt32(MemoryLayout<ntk_dialog_open_panel_request>.size)
        edit(&request)
        return one(request)
    }

    func savePanel(edit: (inout ntk_dialog_save_panel_request) -> Void = { _ in }) -> UnsafePointer<ntk_dialog_save_panel_request> {
        var request = ntk_dialog_save_panel_request()
        request.struct_size = UInt32(MemoryLayout<ntk_dialog_save_panel_request>.size)
        edit(&request)
        return one(request)
    }
}
