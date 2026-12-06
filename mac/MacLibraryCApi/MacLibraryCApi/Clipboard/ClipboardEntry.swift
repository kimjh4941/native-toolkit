//
//  ClipboardEntry.swift
//  MacLibraryCApi
//

// The entry points of Clipboard.h (C ABI design part 2, 5.1, 8.1 OP-01 to OP-16, 8.2). Only @c @implementation
// functions; what they do is in ClipboardReceiver.swift, ClipboardMapping.swift and ClipboardHandles.swift.

// MARK: - Operations

@c @implementation
public func ntk_clipboard_copy_async(_ content: UnsafePointer<ntk_clipboard_write_content>?, _ options: UnsafePointer<ntk_clipboard_write_options>?,
                                     _ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_change_count_fn?,
                                     _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
    ClipboardReceiver.copy(content, options, scope, callback, userData, release)
}

@c @implementation
public func ntk_clipboard_append_async(_ content: UnsafePointer<ntk_clipboard_write_content>?, _ ownership: UnsafePointer<ntk_clipboard_ownership>?,
                                       _ callback: ntk_clipboard_change_count_fn?, _ userData: UnsafeMutableRawPointer?,
                                       _ release: ntk_release_fn?) -> ntk_clipboard_error {
    ClipboardReceiver.append(content, ownership, callback, userData, release)
}

@c @implementation
public func ntk_clipboard_read_async(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_read_fn?,
                                     _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
    ClipboardReceiver.read(scope, callback, userData, release)
}

@c @implementation
public func ntk_clipboard_read_data_async(_ type: UnsafePointer<CChar>?, _ scope: UnsafePointer<ntk_clipboard_scope>?,
                                          _ callback: ntk_clipboard_bytes_fn?, _ userData: UnsafeMutableRawPointer?,
                                          _ release: ntk_release_fn?) -> ntk_clipboard_error {
    ClipboardReceiver.readData(type, scope, callback, userData, release)
}

@c @implementation
public func ntk_clipboard_get_snapshot_async(_ matchingTypes: UnsafePointer<UnsafePointer<CChar>?>?, _ matchingTypeCount: Int,
                                             _ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_snapshot_fn?,
                                             _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
    ClipboardReceiver.snapshot(matchingTypes, matchingTypeCount, scope, callback, userData, release)
}

@c @implementation
public func ntk_clipboard_clear_async(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_change_count_fn?,
                                      _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
    ClipboardReceiver.clear(scope, callback, userData, release)
}

@c @implementation
public func ntk_clipboard_create_pasteboard_async(_ request: UnsafePointer<ntk_clipboard_create_request>?, _ callback: ntk_clipboard_scope_fn?,
                                                  _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
    ClipboardReceiver.createPasteboard(request, callback, userData, release)
}

@c @implementation
public func ntk_clipboard_remove_pasteboard_async(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_done_fn?,
                                                  _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
    ClipboardReceiver.removePasteboard(scope, callback, userData, release)
}

@c @implementation
public func ntk_clipboard_detect_patterns_async(_ patterns: ntk_clipboard_patterns, _ scope: UnsafePointer<ntk_clipboard_scope>?,
                                                _ callback: ntk_clipboard_patterns_fn?, _ userData: UnsafeMutableRawPointer?,
                                                _ release: ntk_release_fn?, _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_clipboard_error {
    ClipboardReceiver.detectPatterns(patterns, scope, callback, userData, release, outRequestID)
}

@c @implementation
public func ntk_clipboard_detect_values_async(_ patterns: ntk_clipboard_patterns, _ scope: UnsafePointer<ntk_clipboard_scope>?,
                                              _ callback: ntk_clipboard_values_fn?, _ userData: UnsafeMutableRawPointer?,
                                              _ release: ntk_release_fn?, _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_clipboard_error {
    ClipboardReceiver.detectValues(patterns, scope, callback, userData, release, outRequestID)
}

@c @implementation
public func ntk_clipboard_detect_metadata_async(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_metadata_fn?,
                                                _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                                                _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_clipboard_error {
    ClipboardReceiver.detectMetadata(scope, callback, userData, release, outRequestID)
}

@c @implementation
public func ntk_clipboard_get_access_behavior_async(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_access_behavior_fn?,
                                                    _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
    ClipboardReceiver.accessBehavior(scope, callback, userData, release)
}

@c @implementation
public func ntk_clipboard_check_foreground_change_async(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_bool_fn?,
                                                        _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
    ClipboardReceiver.checkForegroundChange(scope, callback, userData, release)
}

@c @implementation
public func ntk_clipboard_cancel_detection(_ requestID: UInt64) -> ntk_clipboard_error {
    ClipboardReceiver.cancelLoad(requestID)
}

@c @implementation
public func ntk_clipboard_add_change_listener_async(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ intervalSeconds: Double,
                                                    _ callback: ntk_clipboard_change_fn?, _ done: ntk_clipboard_done_fn?,
                                                    _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                                                    _ outListener: UnsafeMutablePointer<OpaquePointer?>?) -> ntk_clipboard_error {
    ClipboardReceiver.addChangeListener(scope, intervalSeconds, callback, done, userData, release, outListener)
}

@c @implementation
public func ntk_clipboard_listener_remove(_ listener: OpaquePointer?) {
    ClipboardReceiver.removeListener(listener)
}

// MARK: - ntk_clipboard_read_result

@c @implementation
public func ntk_clipboard_read_result_change_count(_ result: OpaquePointer?) -> Int64 {
    ClipboardHandles.readChangeCount(result)
}

@c @implementation
public func ntk_clipboard_read_result_item_count(_ result: OpaquePointer?) -> Int {
    ClipboardHandles.readItemCount(result)
}

@c @implementation
public func ntk_clipboard_read_result_item_type_count(_ result: OpaquePointer?, _ item: Int) -> Int {
    ClipboardHandles.readTypeCount(result, item)
}

@c @implementation
public func ntk_clipboard_read_result_item_type_at(_ result: OpaquePointer?, _ item: Int, _ index: Int,
                                              _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    ClipboardHandles.readTypeAt(result, item, index, outSize)
}

@c @implementation
public func ntk_clipboard_read_result_data(_ result: OpaquePointer?, _ item: Int, _ type: UnsafePointer<CChar>?,
                                           _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<UInt8>? {
    ClipboardHandles.readData(result, item, type, outSize)
}

@c @implementation
public func ntk_clipboard_read_result_free(_ result: OpaquePointer?) {
    Handle.free(result)
}

// MARK: - ntk_clipboard_snapshot

@c @implementation
public func ntk_clipboard_snapshot_change_count(_ snapshot: OpaquePointer?) -> Int64 {
    ClipboardHandles.snapshotChangeCount(snapshot)
}

@c @implementation
public func ntk_clipboard_snapshot_item_count(_ snapshot: OpaquePointer?) -> Int {
    ClipboardHandles.snapshotItemCount(snapshot)
}

@c @implementation
public func ntk_clipboard_snapshot_item_type_count(_ snapshot: OpaquePointer?, _ item: Int) -> Int {
    ClipboardHandles.snapshotTypeCount(snapshot, item)
}

@c @implementation
public func ntk_clipboard_snapshot_item_type_at(_ snapshot: OpaquePointer?, _ item: Int, _ index: Int,
                                           _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    ClipboardHandles.snapshotTypeAt(snapshot, item, index, outSize)
}

@c @implementation
public func ntk_clipboard_snapshot_matching_count(_ snapshot: OpaquePointer?) -> Int {
    ClipboardHandles.snapshotMatchingCount(snapshot)
}

@c @implementation
public func ntk_clipboard_snapshot_matching_at(_ snapshot: OpaquePointer?, _ index: Int) -> Int64 {
    ClipboardHandles.snapshotMatchingAt(snapshot, index)
}

@c @implementation
public func ntk_clipboard_snapshot_free(_ snapshot: OpaquePointer?) {
    Handle.free(snapshot)
}

// MARK: - ntk_clipboard_change

@c @implementation
public func ntk_clipboard_change_scope_kind(_ change: OpaquePointer?) -> ntk_clipboard_scope_kind {
    ClipboardHandles.changeScopeKind(change)
}

@c @implementation
public func ntk_clipboard_change_scope_name(_ change: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    ClipboardHandles.changeScopeName(change, outSize)
}

@c @implementation
public func ntk_clipboard_change_count(_ change: OpaquePointer?) -> Int64 {
    ClipboardHandles.changeCount(change)
}

@c @implementation
public func ntk_clipboard_change_free(_ change: OpaquePointer?) {
    Handle.free(change)
}
