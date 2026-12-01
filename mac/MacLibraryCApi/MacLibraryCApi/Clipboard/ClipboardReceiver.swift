//
//  ClipboardReceiver.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary
import Synchronization

/// The manager the cancels reach from any thread: `MacClipboardManager` is the main actor's, and `cancelLoad` is
/// not. Set on the main thread before a detection gives the library its box, so a cancel that can matter finds it.
private let sharedManager = Mutex<MacClipboardManager?>(nil)

/// What the functions of Clipboard.h do (C ABI design part 2, 5.1, 5.2, 6.1): the entry's checks and copies in
/// `ClipboardMapping`, the accepted request to the main thread, the call of the manager, the handle and the
/// completion. Pasteboard names, types and contents are never logged.
enum ClipboardReceiver {
    /// The calls of the manager. Tests replace them (`use(_:)`), so that what the receiver does is seen without a
    /// pasteboard where that is the point (part 2, 12.1).
    struct Operations: Sendable {
        typealias Done<Value> = ClipboardCallbackResult<Value>
        typealias Patterns = Set<ClipboardDetectionPattern>

        var copy: @MainActor @Sendable (ClipboardContent, ClipboardCopyOptions, PasteboardScope, @escaping Done<PasteboardOwnership>) -> Void
        var append: @MainActor @Sendable (ClipboardContent, PasteboardOwnership, @escaping Done<PasteboardOwnership>) -> Void
        var read: @MainActor @Sendable (PasteboardScope, @escaping Done<ClipboardReadResult>) -> Void
        var readData: @MainActor @Sendable (String, PasteboardScope, @escaping Done<Data>) -> Void
        var snapshot: @MainActor @Sendable ([String]?, PasteboardScope, @escaping Done<ClipboardSnapshot>) -> Void
        var clear: @MainActor @Sendable (PasteboardScope, @escaping Done<Int>) -> Void
        var createPasteboard: @MainActor @Sendable (PasteboardCreationRequest, @escaping Done<PasteboardScope>) -> Void
        var removePasteboard: @MainActor @Sendable (PasteboardScope, @escaping ClipboardVoidCallback) -> Void
        var detectPatterns: @MainActor @Sendable (Patterns, PasteboardScope, RequestBox, @escaping Done<Patterns>) -> Void
        var detectValues: @MainActor @Sendable (Patterns, PasteboardScope, RequestBox, @escaping Done<ClipboardDetectedValues>) -> Void
        var detectMetadata: @MainActor @Sendable (PasteboardScope, RequestBox, @escaping Done<ClipboardDetectedMetadata>) -> Void
        var accessBehavior: @MainActor @Sendable (PasteboardScope) throws -> ClipboardAccessBehavior
        var checkForegroundChange: @MainActor @Sendable (PasteboardScope) throws -> Bool
        /// Adds a handler to the change hub; what it returns removes that handler.
        var addChangeHandler: @MainActor @Sendable (PasteboardScope, TimeInterval,
                                                    @escaping @MainActor @Sendable (ClipboardChangeEvent) -> Void) throws -> @MainActor @Sendable () -> Void
        /// From any thread.
        var cancelLoad: @Sendable (RequestBox) -> Void

        @MainActor
        private static func shared() -> MacClipboardManager {
            let manager = MacClipboardManager.shared
            sharedManager.withLock { $0 = manager }
            return manager
        }

        static let manager = Operations(
            copy: { content, options, scope, done in shared().copy(content, options: options, scope: scope, completion: done) },
            append: { content, ownership, done in shared().append(content, ownership: ownership, completion: done) },
            read: { scope, done in shared().read(scope: scope, completion: done) },
            readData: { type, scope, done in shared().readData(utType: type, scope: scope, completion: done) },
            snapshot: { types, scope, done in shared().snapshot(matchingTypes: types, scope: scope, completion: done) },
            clear: { scope, done in shared().clear(scope: scope, completion: done) },
            createPasteboard: { request, done in shared().createPasteboard(request, completion: done) },
            removePasteboard: { scope, done in shared().removePasteboard(scope, completion: done) },
            detectPatterns: { patterns, scope, box, done in shared().detectPatterns(patterns, scope: scope, requestBox: box, completion: done) },
            detectValues: { patterns, scope, box, done in shared().detectValues(patterns, scope: scope, requestBox: box, completion: done) },
            detectMetadata: { scope, box, done in shared().detectMetadata(scope: scope, requestBox: box, completion: done) },
            accessBehavior: { scope in try shared().accessBehavior(scope: scope) },
            checkForegroundChange: { scope in try shared().checkForegroundChange(scope: scope) },
            addChangeHandler: { scope, interval, handler in
                let hub = shared().changes
                let observation = try hub.add(scope: scope, interval: interval, handler: handler)
                return { hub.remove(observation) }
            },
            cancelLoad: { box in sharedManager.withLock { $0 }?.cancelLoad(box) })
    }

    @MainActor private(set) static var operations = Operations.manager
    /// The cancel of the operations in use, for the threads that are not the main one.
    private static let cancelHook = Mutex<@Sendable (RequestBox) -> Void>(Operations.manager.cancelLoad)

    /// Replaces the calls of the manager (tests).
    @MainActor
    static func use(_ replacement: Operations) {
        CApiLog.clipboard.debug("[use] operations: provided")
        operations = replacement
        cancelHook.withLock { $0 = replacement.cancelLoad }
    }

    /// A detection closes its box through the manager, from any thread (part 2, 5.3; OP-14).
    static let loadCancelKind = CancellableKind(name: "clipboardLoad") { box in cancelHook.withLock { $0 }(box) }

    /// How a completion of one callback type carries an error, with no value: a handle is NULL, a count -1 and
    /// other values 0. The id is the request's; only a detection's callback takes it.
    typealias Failure<Callback> = @MainActor @Sendable (Callback, UnsafeMutableRawPointer?, UInt64, ntk_clipboard_error) -> Void

    private static let none = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_NONE)
    private static let canceled = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_CANCELED)
    private static let systemCode: UInt32 = 0

    static let changeCountFailure: Failure<ntk_clipboard_change_count_fn> = { callback, userData, _, error in callback(userData, error, systemCode, -1) }
    static let doneFailure: Failure<ntk_clipboard_done_fn> = { callback, userData, _, error in callback(userData, error, systemCode) }
    static let readFailure: Failure<ntk_clipboard_read_fn> = { callback, userData, _, error in callback(userData, error, systemCode, nil) }
    static let bytesFailure: Failure<ntk_clipboard_bytes_fn> = { callback, userData, _, error in callback(userData, error, systemCode, nil) }
    static let snapshotFailure: Failure<ntk_clipboard_snapshot_fn> = { callback, userData, _, error in callback(userData, error, systemCode, nil) }
    static let scopeFailure: Failure<ntk_clipboard_scope_fn> = { callback, userData, _, error in callback(userData, error, systemCode, 0, nil) }
    static let patternsFailure: Failure<ntk_clipboard_patterns_fn> = { callback, userData, id, error in callback(userData, id, error, systemCode, 0) }
    static let valuesFailure: Failure<ntk_clipboard_values_fn> = { callback, userData, id, error in callback(userData, id, error, systemCode, nil) }
    static let metadataFailure: Failure<ntk_clipboard_metadata_fn> = { callback, userData, id, error in callback(userData, id, error, systemCode, 0, nil) }
    static let accessFailure: Failure<ntk_clipboard_access_behavior_fn> = { callback, userData, _, error in
        callback(userData, error, systemCode, ntk_clipboard_access_behavior(NTK_CLIPBOARD_ACCESS_UNAVAILABLE))
    }
    static let boolFailure: Failure<ntk_clipboard_bool_fn> = { callback, userData, _, error in callback(userData, error, systemCode, 0) }

    // MARK: - Accepting

    /// Steps 2 to 7 of acceptance (part 1, 5.7): a NULL callback and what `input` throws are rejected, with
    /// `release` on this thread. What `input` returns holds no pointer of the caller. Not the MP2-19 way: the
    /// request starts on the main queue, and a cancel moves the registration (part 2, 5.3).
    private static func accept<Input: Sendable, Callback>(
        _ callback: Callback?, _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
        failure: @escaping Failure<Callback>, cancellable: CancellableKind? = nil,
        outRequestID: UnsafeMutablePointer<UInt64>? = nil, function: String = #function,
        input: () throws(ClipboardRejection) -> Input,
        start: @escaping @MainActor @Sendable (Input, Registration<Callback>) -> Void
    ) -> ntk_clipboard_error {
        outRequestID?.pointee = 0
        guard let callback else {
            CApiLog.clipboard.error("[accept] \(function, privacy: .public): the callback is NULL")
            return Entry.reject(.invalidParameter, userData: userData, release: release, function: function)
        }
        do throws(ClipboardRejection) {
            let value = try input()
            return Registry.accept(callback: callback, userData: userData, release: release, cancellable: cancellable,
                                   canceled: { callback, userData, id in failure(callback, userData, id, canceled) },
                                   outRequestID: outRequestID, start: { start(value, $0) })
        } catch {
            return Entry.reject(error.value, userData: userData, release: release, function: function)
        }
    }

    /// What the callback forms of the manager report: a value, or an `errorCode` (11.3). The handle is made in
    /// `deliver`, so that one nobody would receive is not made.
    @MainActor
    private static func finish<Value, Callback>(
        _ registration: Registration<Callback>, succeeded: Bool, value: Value?, errorCode: Int,
        failure: @escaping Failure<Callback>, function: String = #function,
        deliver: @MainActor (Callback, UnsafeMutableRawPointer?, UInt64, Value) -> Void
    ) {
        CApiLog.clipboard.debug("[finish] function: \(function, privacy: .public), succeeded: \(succeeded, privacy: .public), errorCode: \(errorCode, privacy: .public)")
        guard succeeded, let value else {
            let error = succeeded ? ntk_clipboard_error(NTK_CLIPBOARD_ERROR_UNKNOWN) : ClipboardMapping.error(forCode: errorCode)
            CApiLog.clipboard.error("[finish] function: \(function, privacy: .public), error: \(error, privacy: .public)")
            registration.complete { callback, userData, id in failure(callback, userData, id, error) }
            return
        }
        registration.complete { callback, userData, id in deliver(callback, userData, id, value) }
    }

    /// A synchronous call of the manager on the main thread, completed at once.
    @MainActor
    private static func finishThrowing<Value, Callback>(
        _ registration: Registration<Callback>, failure: @escaping Failure<Callback>, function: String = #function,
        call: () throws -> Value, deliver: @MainActor (Callback, UnsafeMutableRawPointer?, Value) -> Void
    ) {
        CApiLog.clipboard.debug("[finishThrowing] function: \(function, privacy: .public)")
        do {
            let value = try call()
            registration.complete { callback, userData, _ in deliver(callback, userData, value) }
        } catch {
            let value = ClipboardMapping.error(for: error)
            CApiLog.clipboard.error("[finishThrowing] function: \(function, privacy: .public), error: \(value, privacy: .public)")
            registration.complete { callback, userData, id in failure(callback, userData, id, value) }
        }
    }

    // MARK: - OP-01, OP-02, OP-06

    static func copy(_ content: UnsafePointer<ntk_clipboard_write_content>?, _ options: UnsafePointer<ntk_clipboard_write_options>?,
                     _ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_change_count_fn?,
                     _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[copy] content: \(content == nil ? "nil" : "provided", privacy: .public), options: \(options == nil ? "nil" : "provided", privacy: .public), scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: changeCountFailure, input: { () throws(ClipboardRejection) in
            (try ClipboardMapping.content(content), try ClipboardMapping.options(options), try ClipboardMapping.scope(scope))
        }, start: { input, registration in
            operations.copy(input.0, input.1, input.2) { succeeded, ownership, errorCode, _ in
                finish(registration, succeeded: succeeded, value: ownership, errorCode: errorCode, failure: changeCountFailure) { callback, userData, _, ownership in
                    callback(userData, none, systemCode, Int64(ownership.changeCount))
                }
            }
        })
    }

    static func append(_ content: UnsafePointer<ntk_clipboard_write_content>?, _ ownership: UnsafePointer<ntk_clipboard_ownership>?,
                       _ callback: ntk_clipboard_change_count_fn?, _ userData: UnsafeMutableRawPointer?,
                       _ release: ntk_release_fn?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[append] content: \(content == nil ? "nil" : "provided", privacy: .public), ownership: \(ownership == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: changeCountFailure, input: { () throws(ClipboardRejection) in
            (try ClipboardMapping.content(content), try ClipboardMapping.ownership(ownership))
        }, start: { input, registration in
            operations.append(input.0, input.1) { succeeded, ownership, errorCode, _ in
                finish(registration, succeeded: succeeded, value: ownership, errorCode: errorCode, failure: changeCountFailure) { callback, userData, _, ownership in
                    callback(userData, none, systemCode, Int64(ownership.changeCount))
                }
            }
        })
    }

    static func clear(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_change_count_fn?,
                      _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[clear] scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: changeCountFailure, input: { () throws(ClipboardRejection) in
            try ClipboardMapping.scope(scope)
        }, start: { scope, registration in
            operations.clear(scope) { succeeded, count, errorCode, _ in
                finish(registration, succeeded: succeeded, value: count, errorCode: errorCode, failure: changeCountFailure) { callback, userData, _, count in
                    callback(userData, none, systemCode, Int64(count))
                }
            }
        })
    }

    // MARK: - OP-03, OP-04, OP-05

    static func read(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_read_fn?,
                     _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[read] scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: readFailure, input: { () throws(ClipboardRejection) in
            try ClipboardMapping.scope(scope)
        }, start: { scope, registration in
            operations.read(scope) { succeeded, result, errorCode, _ in
                finish(registration, succeeded: succeeded, value: result, errorCode: errorCode, failure: readFailure) { callback, userData, _, result in
                    callback(userData, none, systemCode, ClipboardHandles.makeReadResult(result))
                }
            }
        })
    }

    static func readData(_ type: UnsafePointer<CChar>?, _ scope: UnsafePointer<ntk_clipboard_scope>?,
                         _ callback: ntk_clipboard_bytes_fn?, _ userData: UnsafeMutableRawPointer?,
                         _ release: ntk_release_fn?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[readData] type: \(type == nil ? "nil" : "provided", privacy: .public), scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: bytesFailure, input: { () throws(ClipboardRejection) in
            (try ClipboardMapping.type(type), try ClipboardMapping.scope(scope))
        }, start: { input, registration in
            operations.readData(input.0, input.1) { succeeded, data, errorCode, _ in
                // Success with no data is a value here: NULL with NONE, when no item has the type (as in 1.x).
                finish(registration, succeeded: succeeded, value: succeeded ? .some(data) : nil, errorCode: errorCode, failure: bytesFailure) { callback, userData, _, data in
                    callback(userData, none, systemCode, data.map { Handle.makeBytes($0) })
                }
            }
        })
    }

    static func snapshot(_ matchingTypes: UnsafePointer<UnsafePointer<CChar>?>?, _ matchingTypeCount: Int,
                         _ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_snapshot_fn?,
                         _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[snapshot] matchingTypes: \(matchingTypes == nil ? "nil" : "provided", privacy: .public), matchingTypeCount: \(matchingTypeCount, privacy: .public), scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: snapshotFailure, input: { () throws(ClipboardRejection) in
            (try ClipboardMapping.matchingTypes(matchingTypes, count: matchingTypeCount), try ClipboardMapping.scope(scope))
        }, start: { input, registration in
            operations.snapshot(input.0, input.1) { succeeded, snapshot, errorCode, _ in
                finish(registration, succeeded: succeeded, value: snapshot, errorCode: errorCode, failure: snapshotFailure) { callback, userData, _, snapshot in
                    callback(userData, none, systemCode, ClipboardHandles.makeSnapshot(snapshot))
                }
            }
        })
    }

    // MARK: - OP-07, OP-08

    static func createPasteboard(_ request: UnsafePointer<ntk_clipboard_create_request>?, _ callback: ntk_clipboard_scope_fn?,
                                 _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[createPasteboard] request: \(request == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: scopeFailure, input: { () throws(ClipboardRejection) in
            try ClipboardMapping.creationRequest(request)
        }, start: { request, registration in
            operations.createPasteboard(request) { succeeded, scope, errorCode, _ in
                let parts = scope.flatMap(ClipboardMapping.parts)
                finish(registration, succeeded: succeeded, value: parts, errorCode: errorCode, failure: scopeFailure) { callback, userData, _, parts in
                    callback(userData, none, systemCode, parts.kind, parts.name.map { Handle.makeString($0) })
                }
            }
        })
    }

    static func removePasteboard(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_done_fn?,
                                 _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[removePasteboard] scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(ClipboardRejection) in
            try ClipboardMapping.requiredScope(scope)
        }, start: { scope, registration in
            operations.removePasteboard(scope) { succeeded, errorCode, _ in
                finish(registration, succeeded: succeeded, value: succeeded ? () : nil, errorCode: errorCode, failure: doneFailure) { callback, userData, _, _ in
                    callback(userData, none, systemCode)
                }
            }
        })
    }

    // MARK: - OP-09, OP-10, OP-11, OP-14

    /// The box of a detection: a request that can be cancelled has it from the moment it is registered.
    @MainActor
    private static func box<Callback>(of registration: Registration<Callback>, failure: @escaping Failure<Callback>) -> RequestBox? {
        guard let box = registration.requestBox else {
            CApiLog.clipboard.error("[box] no request box")
            registration.complete { callback, userData, id in failure(callback, userData, id, ntk_clipboard_error(NTK_CLIPBOARD_ERROR_UNKNOWN)) }
            return nil
        }
        return box
    }

    static func detectPatterns(_ patterns: ntk_clipboard_patterns, _ scope: UnsafePointer<ntk_clipboard_scope>?,
                               _ callback: ntk_clipboard_patterns_fn?, _ userData: UnsafeMutableRawPointer?,
                               _ release: ntk_release_fn?, _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[detectPatterns] patterns: \(patterns, privacy: .public), scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public), outRequestID: \(outRequestID == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: patternsFailure, cancellable: loadCancelKind, outRequestID: outRequestID,
                      input: { () throws(ClipboardRejection) in
            (try ClipboardMapping.patterns(patterns), try ClipboardMapping.scope(scope))
        }, start: { input, registration in
            guard let box = box(of: registration, failure: patternsFailure) else { return }
            operations.detectPatterns(input.0, input.1, box) { succeeded, found, errorCode, _ in
                finish(registration, succeeded: succeeded, value: found, errorCode: errorCode, failure: patternsFailure) { callback, userData, id, found in
                    callback(userData, id, none, systemCode, ClipboardMapping.bits(of: found))
                }
            }
        })
    }

    static func detectValues(_ patterns: ntk_clipboard_patterns, _ scope: UnsafePointer<ntk_clipboard_scope>?,
                             _ callback: ntk_clipboard_values_fn?, _ userData: UnsafeMutableRawPointer?,
                             _ release: ntk_release_fn?, _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[detectValues] patterns: \(patterns, privacy: .public), scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public), outRequestID: \(outRequestID == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: valuesFailure, cancellable: loadCancelKind, outRequestID: outRequestID,
                      input: { () throws(ClipboardRejection) in
            (try ClipboardMapping.patterns(patterns), try ClipboardMapping.scope(scope))
        }, start: { input, registration in
            guard let box = box(of: registration, failure: valuesFailure) else { return }
            operations.detectValues(input.0, input.1, box) { succeeded, values, errorCode, _ in
                let text = values.flatMap(ClipboardValuesJson.text)
                finish(registration, succeeded: succeeded, value: text, errorCode: errorCode, failure: valuesFailure) { callback, userData, id, text in
                    callback(userData, id, none, systemCode, Handle.makeString(text))
                }
            }
        })
    }

    static func detectMetadata(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_metadata_fn?,
                               _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                               _ outRequestID: UnsafeMutablePointer<UInt64>?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[detectMetadata] scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public), outRequestID: \(outRequestID == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: metadataFailure, cancellable: loadCancelKind, outRequestID: outRequestID,
                      input: { () throws(ClipboardRejection) in
            try ClipboardMapping.scope(scope)
        }, start: { scope, registration in
            guard let box = box(of: registration, failure: metadataFailure) else { return }
            operations.detectMetadata(scope, box) { succeeded, metadata, errorCode, _ in
                finish(registration, succeeded: succeeded, value: metadata, errorCode: errorCode, failure: metadataFailure) { callback, userData, id, metadata in
                    let type = metadata.metadataTypes.contains(.contentType) ? metadata.contentTypeIdentifier.map { Handle.makeString($0) } : nil
                    callback(userData, id, none, systemCode, ClipboardMapping.bits(of: metadata.metadataTypes), type)
                }
            }
        })
    }

    /// From any thread; does not wait. An id that is unknown, finished or of another kind does nothing (part 2, 5.3).
    static func cancelLoad(_ requestID: UInt64) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[cancelLoad] requestID: \(requestID, privacy: .public)")
        Registry.cancel(id: requestID, request: loadCancelKind)
        return none
    }

    // MARK: - OP-12, OP-13

    static func accessBehavior(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_access_behavior_fn?,
                               _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[accessBehavior] scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: accessFailure, input: { () throws(ClipboardRejection) in
            try ClipboardMapping.scope(scope)
        }, start: { scope, registration in
            finishThrowing(registration, failure: accessFailure, call: { try operations.accessBehavior(scope) }) { callback, userData, behavior in
                callback(userData, none, systemCode, ClipboardMapping.value(of: behavior))
            }
        })
    }

    static func checkForegroundChange(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ callback: ntk_clipboard_bool_fn?,
                                      _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[checkForegroundChange] scope: \(scope == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: boolFailure, input: { () throws(ClipboardRejection) in
            try ClipboardMapping.scope(scope)
        }, start: { scope, registration in
            finishThrowing(registration, failure: boolFailure, call: { try operations.checkForegroundChange(scope) }) { callback, userData, changed in
                callback(userData, none, systemCode, changed ? 1 : 0)
            }
        })
    }

    // MARK: - OP-15, OP-16

    /// Registers a change listener (part 2, 6.1 and its table of the states of a registration, MP2-8). The output is
    /// NULL on every path but acceptance. Accepted, `done` comes once from the main thread with whether watching
    /// started, before any event.
    static func addChangeListener(_ scope: UnsafePointer<ntk_clipboard_scope>?, _ intervalSeconds: Double,
                                  _ callback: ntk_clipboard_change_fn?, _ done: ntk_clipboard_done_fn?,
                                  _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                                  _ outListener: UnsafeMutablePointer<OpaquePointer?>?) -> ntk_clipboard_error {
        CApiLog.clipboard.debug("[addChangeListener] scope: \(scope == nil ? "nil" : "provided", privacy: .public), intervalSeconds: \(intervalSeconds, privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), done: \(done == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public), outListener: \(outListener == nil ? "nil" : "provided", privacy: .public)")
        outListener?.pointee = nil
        guard let callback, let done, let outListener else {
            CApiLog.clipboard.error("[addChangeListener] rejected: the callback, done or the output is NULL")
            return Entry.reject(.invalidParameter, userData: userData, release: release)
        }
        let input: (PasteboardScope, TimeInterval)
        do throws(ClipboardRejection) {
            input = (try ClipboardMapping.scope(scope), try ClipboardMapping.interval(intervalSeconds))
        } catch {
            return Entry.reject(error.value, userData: userData, release: release)
        }
        VersionCheck.run()
        let listener = ClipboardListener(callback: callback, done: done, userData: userData, release: release,
                                         scope: input.0, interval: input.1)
        outListener.pointee = OpaquePointer(Unmanaged.passRetained(listener).toOpaque())
        MainQueue.async { listener.start() }
        return none
    }

    /// From any thread; does not wait. NULL does nothing; a handle that is not a change listener's, or one removed
    /// already, is outside the contract and does nothing here while its object lives (MP2-24).
    static func removeListener(_ handle: OpaquePointer?) {
        CApiLog.clipboard.debug("[removeListener] handle: \(handle == nil ? "nil" : "provided", privacy: .public)")
        guard let handle else { return }
        let reference = Unmanaged<AnyObject>.fromOpaque(UnsafeRawPointer(handle))
        guard let listener = reference.takeUnretainedValue() as? ClipboardListener, listener.markRemoved() else {
            CApiLog.clipboard.error("[removeListener] not a change listener, or removed already")
            return
        }
        // The block holds the listener; the caller's reference goes now.
        MainQueue.async { listener.finishRemoval() }
        reference.release()
    }
}

/// One registration of `ntk_clipboard_add_change_listener_async`, from its acceptance until the main thread has
/// handled its removal (part 2, 6.1, the table of the states). It holds one handler of the library's change hub
/// while it watches: one C listener, one hub registration (5.4).
///
/// The release never overlaps a call of `done` or `callback` (part 1, 5.7, as `Registration.runCallback`): a callback
/// can remove its listener and run the run loop, and the removal queued on the main queue can then run inside it (an
/// event the hub delivers outside a block of the main queue, as the library's catch-up when the app becomes active).
/// The removal's mark and the hub's handler go at once; the release waits until the outermost call returned.
///
/// `@unchecked Sendable` is P1-17's (1) and (2), as for `Registration`: `callback`, `done`, `userData` and `release`
/// are C values only called and passed on, on the main thread, and the safety of `user_data` is the caller's by the C
/// ABI's contract. `removed` is atomic; the state is the main actor's.
final class ClipboardListener: @unchecked Sendable {
    enum State {
        /// Accepted; the main thread has not tried to start yet.
        case pending
        /// The hub's handler is in place and the successful `done` is being called: no event goes to `callback` yet.
        case starting
        /// The hub's handler is in place and `done` returned: events go to `callback`.
        case watching
        /// `done` was called with a failure, or with CANCELED, or the removal was handled: `release` has run or comes
        /// when the outermost callback returns.
        case ended
    }

    private let callback: ntk_clipboard_change_fn
    private let done: ntk_clipboard_done_fn
    private let userData: UnsafeMutableRawPointer?
    private let release: ntk_release_fn?
    private let scope: PasteboardScope
    private let interval: TimeInterval
    private let removed = Atomic<Bool>(false)

    @MainActor private(set) var state = State.pending
    @MainActor private var removeHandler: (@MainActor @Sendable () -> Void)?
    @MainActor private var isReleased = false
    /// How many calls of `done` and `callback` are on the stack: a callback can reach this listener again.
    @MainActor private var callbackDepth = 0
    /// The release came due during a callback.
    @MainActor private var isReleaseDeferred = false

    init(callback: @escaping ntk_clipboard_change_fn, done: @escaping ntk_clipboard_done_fn, userData: UnsafeMutableRawPointer?,
         release: ntk_release_fn?, scope: PasteboardScope, interval: TimeInterval) {
        CApiLog.clipboard.debug("[ClipboardListener.init] callback: provided, done: provided, userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public), interval: \(interval, privacy: .public)")
        self.callback = callback
        self.done = done
        self.userData = userData
        self.release = release
        self.scope = scope
        self.interval = interval
    }

    /// The first removal only: whether this call is it.
    func markRemoved() -> Bool {
        CApiLog.clipboard.debug("[markRemoved]")
        return !removed.exchange(true, ordering: .acquiringAndReleasing)
    }

    private var isRemoved: Bool {
        removed.load(ordering: .acquiring)
    }

    /// The start row (main thread): removed before it, CANCELED; the hub refused, its error; else NONE, before any
    /// event. After a failure or CANCELED the release follows `done`; after NONE it waits for the removal.
    @MainActor
    func start() {
        CApiLog.clipboard.debug("[start] removed: \(self.isRemoved, privacy: .public)")
        guard state == .pending else { return }
        guard !isRemoved else {
            state = .ended
            runCallback { done(userData, ntk_clipboard_error(NTK_CLIPBOARD_ERROR_CANCELED), 0) }
            releaseOnce()
            return
        }
        do {
            removeHandler = try ClipboardReceiver.operations.addChangeHandler(scope, interval) { [self] event in deliver(event) }
        } catch {
            state = .ended
            let value = ClipboardMapping.error(for: error)
            CApiLog.clipboard.error("[start] not started: \(value, privacy: .public)")
            runCallback { done(userData, value, 0) }
            releaseOnce()
            return
        }
        // A removal handled inside `done` (the main queue ran inside it) finds the handler and ends the listener; its
        // release waits for `done` to return.
        state = .starting
        runCallback { done(userData, ntk_clipboard_error(NTK_CLIPBOARD_ERROR_NONE), 0) }
        // An event the hub delivers is the hub's next turn of the main thread, after `done` returned; one that came
        // while `done` ran the run loop is not this listener's yet.
        if state == .starting {
            state = .watching
        }
    }

    /// An event of the hub: to the C listener while it watches and has not been removed.
    @MainActor
    private func deliver(_ event: ClipboardChangeEvent) {
        CApiLog.clipboard.debug("[deliver] state: \(String(describing: self.state), privacy: .public), removed: \(self.isRemoved, privacy: .public)")
        guard state == .watching, !isRemoved, let change = ClipboardHandles.change(of: event) else { return }
        runCallback { callback(userData, ClipboardHandles.makeChange(change)) }
    }

    /// The removal row (main thread, after every block queued before it): the hub's handler goes and the release
    /// follows, when no callback of this listener is on the stack. A listener that failed or ended does nothing more.
    @MainActor
    func finishRemoval() {
        CApiLog.clipboard.debug("[finishRemoval] state: \(String(describing: self.state), privacy: .public), depth: \(self.callbackDepth, privacy: .public)")
        guard state == .watching || state == .starting else { return }
        state = .ended
        removeHandler?()
        removeHandler = nil
        releaseOnce()
    }

    /// A call of `done` or `callback`. A release that came due inside happens when the outermost call returns.
    @MainActor
    private func runCallback(_ call: () -> Void) {
        CApiLog.clipboard.debug("[runCallback] depth: \(self.callbackDepth, privacy: .public), call: provided")
        callbackDepth += 1
        call()
        callbackDepth -= 1
        guard callbackDepth == 0, isReleaseDeferred else { return }
        isReleaseDeferred = false
        releaseOnce()
    }

    /// Once, and never during a callback of this listener: then it is left for `runCallback`.
    @MainActor
    private func releaseOnce() {
        CApiLog.clipboard.debug("[releaseOnce] depth: \(self.callbackDepth, privacy: .public)")
        guard !isReleased else { return }
        guard callbackDepth == 0 else {
            isReleaseDeferred = true
            return
        }
        isReleased = true
        release?(userData)
    }
}
