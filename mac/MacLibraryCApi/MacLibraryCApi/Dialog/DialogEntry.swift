//
//  DialogEntry.swift
//  MacLibraryCApi
//

// The entry points of Dialog.h (C ABI design part 2, 5.1, 8.1 OP-17 to OP-20, 8.2). Only @c @implementation
// functions; what they do is in DialogReceiver.swift, DialogMapping.swift and DialogHandles.swift.

@c @implementation
public func ntk_dialog_show_alert_async(_ request: UnsafePointer<ntk_dialog_alert_request>?, _ help: ntk_dialog_help_fn?,
                                        _ callback: ntk_dialog_result_fn?, _ userData: UnsafeMutableRawPointer?,
                                        _ release: ntk_release_fn?, _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_dialog_error {
    DialogReceiver.alert(request, help, callback, userData, release, outRequestID)
}

@c @implementation
public func ntk_dialog_show_open_panel_async(_ request: UnsafePointer<ntk_dialog_open_panel_request>?, _ callback: ntk_dialog_result_fn?,
                                             _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                                             _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_dialog_error {
    DialogReceiver.openPanel(request, callback, userData, release, outRequestID)
}

@c @implementation
public func ntk_dialog_show_save_panel_async(_ request: UnsafePointer<ntk_dialog_save_panel_request>?, _ callback: ntk_dialog_result_fn?,
                                             _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                                             _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_dialog_error {
    DialogReceiver.savePanel(request, callback, userData, release, outRequestID)
}

@c @implementation
public func ntk_dialog_cancel(_ requestID: UInt64) -> ntk_dialog_error {
    DialogReceiver.cancel(requestID)
}

// MARK: - The result

@c @implementation
public func ntk_dialog_result_answer_kind(_ result: OpaquePointer?) -> ntk_dialog_answer_kind {
    DialogHandles.answerKind(result)
}

@c @implementation
public func ntk_dialog_result_button_index(_ result: OpaquePointer?) -> Int32 {
    DialogHandles.button(result)
}

@c @implementation
public func ntk_dialog_result_button_title(_ result: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    DialogHandles.buttonTitle(result, outSize)
}

@c @implementation
public func ntk_dialog_result_suppression_checked(_ result: OpaquePointer?) -> Int32 {
    DialogHandles.suppressionChecked(result)
}

@c @implementation
public func ntk_dialog_result_path_count(_ result: OpaquePointer?) -> Int {
    DialogHandles.pathCount(result)
}

@c @implementation
public func ntk_dialog_result_path_at(_ result: OpaquePointer?, _ index: Int, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    DialogHandles.pathAt(result, index, outSize)
}

@c @implementation
public func ntk_dialog_result_directory(_ result: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    DialogHandles.directory(result, outSize)
}

@c @implementation
public func ntk_dialog_result_save_path(_ result: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    DialogHandles.savePath(result, outSize)
}

@c @implementation
public func ntk_dialog_result_free(_ result: OpaquePointer?) {
    Handle.free(result)
}
