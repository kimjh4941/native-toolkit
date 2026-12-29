//
//  MacClipboardManager.swift
//  MacLibrary
//

import AppKit
import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "MacClipboardManager")

/// Callback for an operation that produces a value.
///
/// The four argument shape is the same for every operation, so one handler can take the
/// result of any of them. Success is `(true, value, 0, nil)`; failure is
/// `(false, nil, code, message)`, with the ``ClipboardError/errorCode`` and
/// ``ClipboardError/errorMessage`` of the error.
public typealias ClipboardCallbackResult<T> =
    @MainActor (_ isSuccess: Bool, _ value: T?, _ errorCode: Int, _ errorMessage: String?) -> Void

/// Callback for an operation that produces no value.
///
/// Success is `(true, 0, nil)`; failure is `(false, code, message)`, as for
/// ``ClipboardCallbackResult``.
public typealias ClipboardVoidCallback =
    @MainActor (_ isSuccess: Bool, _ errorCode: Int, _ errorMessage: String?) -> Void

/// Clipboard entry point for macOS.
///
/// Reading and writing are `async throws`, and each also has callback forms for callers that
/// take a callback rather than Swift error handling: `onResult:` takes a `Result` with a
/// ``ClipboardError``, and `completion:` the values of ``ClipboardCallbackResult``. Operations that complete
/// immediately are synchronous and have no callback form: ``accessBehavior(scope:)``,
/// ``startObserving(scope:interval:onEvent:)``, ``stopObserving()``,
/// ``checkForegroundChange(scope:)`` and ``makePasteButton(acceptedTypes:timeout:onPaste:)``.
///
/// - Important: The whole type is main actor isolated because `NSPasteboard` is not
///   `Sendable`. Callbacks are therefore always delivered on the main actor.
///
/// ## What this API does not guarantee
///
/// These are limits of the platform, not of this wrapper. Each was measured rather than
/// assumed, and none of them can be worked around from here.
///
/// - **No operation guarantees the person using the app is not told.** macOS may show a
///   pasteboard access alert for any read. ``snapshot(matchingTypes:scope:)`` and
///   ``detectPatterns(_:scope:)`` avoid reading the payload, which is an optimisation and not
///   a privacy contract. The alert could not be reproduced in any tested configuration, and
///   that absence is **not** evidence it will not appear.
/// - **A read can report more than was written.** The pasteboard derives convertible types:
///   writing `public.rtf` alone makes plain text readable as well. Do not assume
///   ``read(scope:)`` mirrors ``copy(_:options:scope:)``.
/// - **Appending needs ownership.** Unlike the iOS clipboard of the same name,
///   ``append(_:ownership:)`` fails with ``ClipboardError/ownershipLost(expected:actual:)``
///   once another app has taken the pasteboard. It does not silently do nothing.
/// - **Named and unique pasteboards outlive this process.** They live in the pasteboard
///   server. Release a unique one with ``removePasteboard(_:)`` and never place confidential
///   data on a named one.
/// - **`localOnly` is unverified.** ``ClipboardCopyOptions/localOnly`` expresses the intent
///   through `NSPasteboard.ContentsOptions`, but its effect on Universal Clipboard has not
///   been confirmed on real hardware.
/// - **The paste button does not follow the pasteboard.** ``makePasteButton(acceptedTypes:timeout:onPaste:)``
///   is not disabled when the pasteboard holds no accepted type, unlike its iOS counterpart. But a
///   button made while the general pasteboard is empty is disabled, and stays so after something
///   is copied (seen on macOS 15.8.3): make the view when the pasteboard holds something.
/// - **Metadata detection can fail where you would expect an empty answer.**
///   ``detectMetadata(scope:)`` reports a failure for a pasteboard the system cannot
///   describe, which includes plain text. "Nothing to report" and "could not report" are not
///   distinguishable: measured on macOS 15 and 26, it reports ``ClipboardError/detectionDenied``
///   without asking the user, the same value as a refusal.
/// - **A refused read is not an error.** When the user refuses the system's question,
///   ``detectValues(_:scope:)`` and ``detectPatterns(_:scope:)`` throw
///   ``ClipboardError/detectionDenied``, but ``read(scope:)``, ``readData(utType:scope:)`` and
///   ``snapshot(matchingTypes:scope:)`` find no value, which cannot be told apart from an empty
///   pasteboard.
/// - **The question does not block the app.** While the system's question is open the main
///   thread keeps running and other completions arrive; a detection completes when the user
///   answered. Use the `requestBox:` forms and ``cancelLoad(_:)`` to stop waiting.
@MainActor
public final class MacClipboardManager {


    /// Shared instance using the real pasteboard.
    public static let shared = MacClipboardManager()

    /// Default poll interval for ``startObserving(scope:interval:onEvent:)``.
    ///
    /// Half a second is fast enough to feel immediate for a paste affordance without
    /// waking the process constantly.
    ///
    /// Declared `nonisolated` because it is the default argument of
    /// ``startObserving(scope:interval:onEvent:)``: a default argument is evaluated in the
    /// caller's context, which is not the main actor. Without this the reference is a
    /// warning under Swift 5 and an error under the Swift 6 language mode.
    nonisolated public static let defaultObservationInterval: TimeInterval = 0.5

    private let coordinator: ClipboardSystemCoordinator
    /// Injected rather than constructed here. `common.md` keeps the manager layer off the data
    /// layer's concrete types, and a hard coded one cannot be replaced by a test (R11-M5).
    private let typeValidator: any ClipboardTypeIdentifierValidating
    private let useCases: ClipboardUseCases
    /// The receivers of pasteboard changes (SW-16).
    private let hub: ClipboardChangeHub
    /// The hub registration of ``startObserving(scope:interval:onEvent:)``: each start replaces it.
    private var startObservingSlot: ClipboardObservation?

    /// Builds the default object graph.
    ///
    /// The order matters and is fixed here rather than left to callers: the coordinator has to
    /// exist before the repository that resolves handles through it.
    public convenience init(limits: ClipboardLimits = .default) {
        // 1. The coordinator owns every registered system object.
        let coordinator = ClipboardSystemCoordinator()
        // 2. The repository converts domain values to pasteboard calls and resolves handles
        //    through the coordinator without owning anything.
        let repository = ClipboardRepositoryImpl(validator: ClipboardTypeIdentifierValidator(),
                                                 lookup: coordinator)
        // 3. The use cases take the repository and the coordinator as the registry port.
        let typeValidator = ClipboardTypeIdentifierValidator()
        let useCases = ClipboardUseCases(repository: repository,
                                         registry: coordinator,
                                         typeValidator: typeValidator,
                                         limits: limits)
        self.init(coordinator: coordinator, useCases: useCases, typeValidator: typeValidator)
    }

    /// Injecting initializer, used by tests and by the convenience initializer above.
    init(coordinator: ClipboardSystemCoordinator,
         useCases: ClipboardUseCases,
         typeValidator: any ClipboardTypeIdentifierValidating) {
        logger.debug("[init]")
        self.coordinator = coordinator
        self.useCases = useCases
        self.typeValidator = typeValidator
        // Shares the aggregate's tracker, so a change already seen by the one-shot foreground
        // check is not reported again by the poller.
        // Through the use case, never the repository: `common.md` forbids a manager reaching
        // the data layer directly, because logic added on that path is unreachable by tests.
        self.hub = ClipboardChangeHub(makeMonitor: { [useCases] in
            ClipboardChangeMonitor(
                readChangeCount: { [useCases] scope in try useCases.changeCount(scope: scope) },
                tracker: useCases.changeTracker)
        })
    }

    /// The receivers of pasteboard changes: register as many as needed, each with its scope and
    /// interval. ``startObserving(scope:interval:onEvent:)`` manages one registration of
    /// it.
    public var changes: ClipboardChangeHub { hub }

    // MARK: - Error conversion

    /// The typed result of a synchronous operation, made inside the call: the callback forms of these
    /// operations report before they return, and a `Task` here would change the order against the other
    /// synchronous operations.
    private static func result<T>(of work: () throws -> T) -> Result<T, ClipboardError> {
        do {
            return .success(try work())
        } catch let error as ClipboardError {
            return .failure(error)
        } catch {
            return .failure(.unknown(String(describing: error)))
        }
    }

    /// `result(of:)` for an operation that waits for the system.
    private static func result<T>(of work: () async throws -> T) async -> Result<T, ClipboardError> {
        do {
            return .success(try await work())
        } catch let error as ClipboardError {
            return .failure(error)
        } catch {
            return .failure(.unknown(String(describing: error)))
        }
    }

    /// The shape of ``ClipboardCallbackResult`` on top of a typed result: only the `completion:` forms
    /// turn a `ClipboardError` into a numeric code (R6-M7).
    private static func report<T>(_ result: Result<T, ClipboardError>, to completion: ClipboardCallbackResult<T>?) {
        switch result {
        case .success(let value): completion?(true, value, 0, nil)
        case .failure(let error): completion?(false, nil, error.errorCode, error.errorMessage)
        }
    }

    /// The shape of ``ClipboardVoidCallback`` on top of a typed result.
    private static func report(_ result: Result<Void, ClipboardError>, to completion: ClipboardVoidCallback?) {
        switch result {
        case .success: completion?(true, 0, nil)
        case .failure(let error): completion?(false, error.errorCode, error.errorMessage)
        }
    }

    // MARK: - OP-01 copy

    /// Replaces the pasteboard contents.
    ///
    /// - Returns: Proof of ownership, needed to ``append(_:ownership:)``.
    @discardableResult
    public func copy(_ content: ClipboardContent,
                     options: ClipboardCopyOptions = .default,
                     scope: PasteboardScope = .general) async throws -> PasteboardOwnership {
        logger.debug("[copy] content: \(ClipboardLog.content(content), privacy: .public), localOnly: \(options.localOnly, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try useCases.copy(content, options: options, scope: scope)
    }

    /// Callback form of ``copy(_:options:scope:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, value, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardCallbackResult``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use copy(_:options:scope:onResult:) or the async form")
    public func copy(_ content: ClipboardContent,
                     options: ClipboardCopyOptions = .default,
                     scope: PasteboardScope = .general,
                     completion: ClipboardCallbackResult<PasteboardOwnership>?) {
        logger.debug("[copy:completion] content: \(ClipboardLog.content(content), privacy: .public), localOnly: \(options.localOnly, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        Self.report(Self.result(of: { try useCases.copy(content, options: options, scope: scope) }), to: completion)
    }

    /// ``copy(_:options:scope:)`` with a callback that takes a typed result.
    /// `onResult` runs **exactly once** on the main actor, before this call returns.
    public func copy(
        _ content: ClipboardContent,
        options: ClipboardCopyOptions = .default,
        scope: PasteboardScope = .general,
        onResult: @escaping @MainActor @Sendable (Result<PasteboardOwnership, ClipboardError>) -> Void
    ) {
        logger.debug("[copy:onResult] content: \(ClipboardLog.content(content), privacy: .public), localOnly: \(options.localOnly, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        onResult(Self.result(of: { try useCases.copy(content, options: options, scope: scope) }))
    }

    // MARK: - OP-02 append

    /// Adds items to a pasteboard this app still owns.
    ///
    /// - Important: Unlike iOS, appending requires ownership. If another app has taken the
    ///   pasteboard this throws ``ClipboardError/ownershipLost(expected:actual:)`` rather than
    ///   silently doing nothing.
    @discardableResult
    public func append(_ content: ClipboardContent,
                       ownership: PasteboardOwnership) async throws -> PasteboardOwnership {
        logger.debug("[append] content: \(ClipboardLog.content(content), privacy: .public), scope: \(ClipboardLog.scope(ownership.scope), privacy: .public)")
        return try useCases.append(content, ownership: ownership)
    }

    /// Callback form of ``append(_:ownership:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, value, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardCallbackResult``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use append(_:ownership:onResult:) or the async form")
    public func append(_ content: ClipboardContent,
                       ownership: PasteboardOwnership,
                       completion: ClipboardCallbackResult<PasteboardOwnership>?) {
        logger.debug("[append:completion] content: \(ClipboardLog.content(content), privacy: .public), scope: \(ClipboardLog.scope(ownership.scope), privacy: .public)")
        Self.report(Self.result(of: { try useCases.append(content, ownership: ownership) }), to: completion)
    }

    /// ``append(_:ownership:)`` with a callback that takes a typed result.
    /// `onResult` runs **exactly once** on the main actor, before this call returns.
    public func append(
        _ content: ClipboardContent,
        ownership: PasteboardOwnership,
        onResult: @escaping @MainActor @Sendable (Result<PasteboardOwnership, ClipboardError>) -> Void
    ) {
        logger.debug("[append:onResult] content: \(ClipboardLog.content(content), privacy: .public), scope: \(ClipboardLog.scope(ownership.scope), privacy: .public)")
        onResult(Self.result(of: { try useCases.append(content, ownership: ownership) }))
    }

    // MARK: - OP-03 read

    /// Reads every item and every representation.
    ///
    /// - Important: The result can contain representations that were never written. The
    ///   pasteboard derives convertible types, so text written as `public.rtf` also reads back
    ///   as plain text. Do not assume a read mirrors a write.
    @discardableResult
    public func read(scope: PasteboardScope = .general) async throws -> ClipboardReadResult {
        logger.debug("[read] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try useCases.read(scope: scope)
    }

    /// Callback form of ``read(scope:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, value, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardCallbackResult``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use read(scope:onResult:) or the async form")
    public func read(scope: PasteboardScope = .general,
                     completion: ClipboardCallbackResult<ClipboardReadResult>?) {
        logger.debug("[read:completion] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        Self.report(Self.result(of: { try useCases.read(scope: scope) }), to: completion)
    }

    /// ``read(scope:)`` with a callback that takes a typed result.
    /// `onResult` runs **exactly once** on the main actor, before this call returns.
    public func read(
        scope: PasteboardScope = .general,
        onResult: @escaping @MainActor @Sendable (Result<ClipboardReadResult, ClipboardError>) -> Void
    ) {
        logger.debug("[read:onResult] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        onResult(Self.result(of: { try useCases.read(scope: scope) }))
    }

    // MARK: - OP-04 readData

    /// Reads the bytes for one uniform type identifier, from the first item that has it.
    ///
    /// - Returns: `nil` when the pasteboard has no such type. That is a normal outcome, not an
    ///   error, and the callback form reports it as `(true, nil, 0, nil)`.
    @discardableResult
    public func readData(utType: String,
                         scope: PasteboardScope = .general) async throws -> Data? {
        logger.debug("[readData] utType: \(utType, privacy: .private), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try useCases.readData(utType: utType, scope: scope)
    }

    /// Callback form of ``readData(utType:scope:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, value, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardCallbackResult``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use readData(utType:scope:onResult:) or the async form")
    public func readData(utType: String,
                         scope: PasteboardScope = .general,
                         completion: ClipboardCallbackResult<Data>?) {
        logger.debug("[readData:completion] utType: \(utType, privacy: .private), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        // Success with no data is a value here, not a missing result.
        switch Self.result(of: { try useCases.readData(utType: utType, scope: scope) }) {
        case .success(let data): completion?(true, data, 0, nil)
        case .failure(let error): completion?(false, nil, error.errorCode, error.errorMessage)
        }
    }

    /// ``readData(utType:scope:)`` with a callback that takes a typed result.
    /// `onResult` runs **exactly once** on the main actor, before this call returns.
    public func readData(
        utType: String,
        scope: PasteboardScope = .general,
        onResult: @escaping @MainActor @Sendable (Result<Data?, ClipboardError>) -> Void
    ) {
        logger.debug("[readData:onResult] utType: \(utType, privacy: .private), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        onResult(Self.result(of: { try useCases.readData(utType: utType, scope: scope) }))
    }

    // MARK: - OP-05 snapshot

    /// Describes the pasteboard's types without reading any payload.
    ///
    /// - Important: Avoiding a payload read does **not** guarantee the system will refrain
    ///   from telling the user the pasteboard was accessed.
    @discardableResult
    public func snapshot(matchingTypes: [String]? = nil,
                         scope: PasteboardScope = .general) async throws -> ClipboardSnapshot {
        logger.debug("[snapshot] matchingTypes: \(matchingTypes.map(ClipboardLog.types) ?? "nil", privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try useCases.snapshot(matchingTypes: matchingTypes, scope: scope)
    }

    /// Callback form of ``snapshot(matchingTypes:scope:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, value, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardCallbackResult``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use snapshot(matchingTypes:scope:onResult:) or the async form")
    public func snapshot(matchingTypes: [String]? = nil,
                         scope: PasteboardScope = .general,
                         completion: ClipboardCallbackResult<ClipboardSnapshot>?) {
        logger.debug("[snapshot:completion] matchingTypes: \(matchingTypes.map(ClipboardLog.types) ?? "nil", privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        Self.report(Self.result(of: { try useCases.snapshot(matchingTypes: matchingTypes, scope: scope) }), to: completion)
    }

    /// ``snapshot(matchingTypes:scope:)`` with a callback that takes a typed result.
    /// `onResult` runs **exactly once** on the main actor, before this call returns.
    public func snapshot(
        matchingTypes: [String]? = nil,
        scope: PasteboardScope = .general,
        onResult: @escaping @MainActor @Sendable (Result<ClipboardSnapshot, ClipboardError>) -> Void
    ) {
        logger.debug("[snapshot:onResult] matchingTypes: \(matchingTypes.map(ClipboardLog.types) ?? "nil", privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        onResult(Self.result(of: { try useCases.snapshot(matchingTypes: matchingTypes, scope: scope) }))
    }

    // MARK: - OP-06 clear

    /// Empties the pasteboard.
    ///
    /// - Parameter scope: Which pasteboard to empty.
    /// - Returns: The pasteboard's new change count, which is what `clearContents()` reports.
    ///   It is **not** a count of the items that were removed.
    @discardableResult
    public func clear(scope: PasteboardScope = .general) async throws -> Int {
        logger.debug("[clear] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try useCases.clear(scope: scope)
    }

    /// Callback form of ``clear(scope:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, value, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardCallbackResult``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use clear(scope:onResult:) or the async form")
    public func clear(scope: PasteboardScope = .general,
                      completion: ClipboardCallbackResult<Int>?) {
        logger.debug("[clear:completion] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        Self.report(Self.result(of: { try useCases.clear(scope: scope) }), to: completion)
    }

    /// ``clear(scope:)`` with a callback that takes a typed result.
    /// `onResult` runs **exactly once** on the main actor, before this call returns.
    public func clear(
        scope: PasteboardScope = .general,
        onResult: @escaping @MainActor @Sendable (Result<Int, ClipboardError>) -> Void
    ) {
        logger.debug("[clear:onResult] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        onResult(Self.result(of: { try useCases.clear(scope: scope) }))
    }

    // MARK: - OP-07 createPasteboard

    /// Creates or fetches a pasteboard.
    ///
    /// - Important: The pasteboard lives in the pasteboard server and outlives this app.
    ///   Release a unique one with ``removePasteboard(_:)``, and never place confidential data
    ///   on a named one.
    @discardableResult
    public func createPasteboard(_ request: PasteboardCreationRequest) async throws -> PasteboardScope {
        logger.debug("[createPasteboard] request: \(ClipboardLog.request(request), privacy: .public)")
        return try useCases.createPasteboard(request)
    }

    /// Callback form of ``createPasteboard(_:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, value, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardCallbackResult``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use createPasteboard(_:onResult:) or the async form")
    public func createPasteboard(_ request: PasteboardCreationRequest,
                                 completion: ClipboardCallbackResult<PasteboardScope>?) {
        logger.debug("[createPasteboard:completion] request: \(ClipboardLog.request(request), privacy: .public)")
        Self.report(Self.result(of: { try useCases.createPasteboard(request) }), to: completion)
    }

    /// ``createPasteboard(_:)`` with a callback that takes a typed result.
    /// `onResult` runs **exactly once** on the main actor, before this call returns.
    public func createPasteboard(
        _ request: PasteboardCreationRequest,
        onResult: @escaping @MainActor @Sendable (Result<PasteboardScope, ClipboardError>) -> Void
    ) {
        logger.debug("[createPasteboard:onResult] request: \(ClipboardLog.request(request), privacy: .public)")
        onResult(Self.result(of: { try useCases.createPasteboard(request) }))
    }

    // MARK: - OP-08 removePasteboard

    /// Releases a pasteboard's server side resources.
    ///
    /// - Throws: ``ClipboardError/cannotReleaseStandardPasteboard(name:)`` for the general
    ///   pasteboard and the other standard names.
    ///
    /// - Note: No `@discardableResult`, unlike the operations above: this returns `Void`, and
    ///   the attribute would produce a warning there.
    public func removePasteboard(_ scope: PasteboardScope) async throws {
        logger.debug("[removePasteboard] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        try useCases.removePasteboard(scope)
    }

    /// Callback form of ``removePasteboard(_:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardVoidCallback``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use removePasteboard(_:onResult:) or the async form")
    public func removePasteboard(_ scope: PasteboardScope,
                                 completion: ClipboardVoidCallback?) {
        logger.debug("[removePasteboard:completion] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        Self.report(Self.result(of: { try useCases.removePasteboard(scope) }), to: completion)
    }

    /// ``removePasteboard(_:)`` with a callback that takes a typed result.
    /// `onResult` runs **exactly once** on the main actor, before this call returns.
    public func removePasteboard(
        _ scope: PasteboardScope,
        onResult: @escaping @MainActor @Sendable (Result<Void, ClipboardError>) -> Void
    ) {
        logger.debug("[removePasteboard:onResult] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        onResult(Self.result(of: { try useCases.removePasteboard(scope) }))
    }

    // MARK: - OP-09 detectPatterns

    /// Reports which of the requested patterns the pasteboard contains.
    @discardableResult
    public func detectPatterns(_ patterns: Set<ClipboardDetectionPattern>,
                               scope: PasteboardScope = .general) async throws -> Set<ClipboardDetectionPattern> {
        logger.debug("[detectPatterns] patterns: \(patterns.count, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try await useCases.detectPatterns(patterns, scope: scope)
    }

    /// Callback form of ``detectPatterns(_:scope:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, value, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardCallbackResult``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use detectPatterns(_:scope:requestBox:onResult:) or the async form")
    public func detectPatterns(_ patterns: Set<ClipboardDetectionPattern>,
                               scope: PasteboardScope = .general,
                               completion: ClipboardCallbackResult<Set<ClipboardDetectionPattern>>?) {
        logger.debug("[detectPatterns:completion] patterns: \(patterns.count, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        Task { @MainActor in
            Self.report(await Self.result(of: { try await useCases.detectPatterns(patterns, scope: scope) }), to: completion)
        }
    }

    // MARK: - OP-10 detectValues

    /// Reads the detected values themselves.
    ///
    /// - Important: This reads the contents. The system notifies the user on a match and can
    ///   deny access, in which case this throws. Call it from a user action.
    @discardableResult
    public func detectValues(_ patterns: Set<ClipboardDetectionPattern>,
                             scope: PasteboardScope = .general) async throws -> ClipboardDetectedValues {
        logger.debug("[detectValues] patterns: \(patterns.count, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try await useCases.detectValues(patterns, scope: scope)
    }

    /// Callback form of ``detectValues(_:scope:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, value, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardCallbackResult``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use detectValues(_:scope:requestBox:onResult:) or the async form")
    public func detectValues(_ patterns: Set<ClipboardDetectionPattern>,
                             scope: PasteboardScope = .general,
                             completion: ClipboardCallbackResult<ClipboardDetectedValues>?) {
        logger.debug("[detectValues:completion] patterns: \(patterns.count, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        Task { @MainActor in
            Self.report(await Self.result(of: { try await useCases.detectValues(patterns, scope: scope) }), to: completion)
        }
    }

    // MARK: - OP-11 detectMetadata

    /// Reads the limited metadata the system exposes without the contents.
    @discardableResult
    public func detectMetadata(scope: PasteboardScope = .general) async throws -> ClipboardDetectedMetadata {
        logger.debug("[detectMetadata] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try await useCases.detectMetadata(scope: scope)
    }

    /// Callback form of ``detectMetadata(scope:)``,
    /// for callers that take a callback rather than `async throws`.
    ///
    /// The result arrives as `(isSuccess, value, errorCode, errorMessage)` instead of a thrown
    /// error (see ``ClipboardCallbackResult``). `completion` runs
    /// **exactly once** on the main actor, including on an early failure. Passing
    /// `nil` performs the operation without reporting the result.
    @available(*, deprecated, message: "Use detectMetadata(scope:requestBox:onResult:) or the async form")
    public func detectMetadata(scope: PasteboardScope = .general,
                               completion: ClipboardCallbackResult<ClipboardDetectedMetadata>?) {
        logger.debug("[detectMetadata:completion] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        Task { @MainActor in
            Self.report(await Self.result(of: { try await useCases.detectMetadata(scope: scope) }), to: completion)
        }
    }

    // MARK: - Cancellable detection (SW-15)

    /// ``detectPatterns(_:scope:)`` that can be cancelled with ``cancelLoad(_:)``.
    ///
    /// - Parameters:
    ///   - patterns: The patterns to look for.
    ///   - scope: The pasteboard to use (the general pasteboard by default).
    ///   - requestBox: The box to cancel the request with. A box belongs to one request: one
    ///     already used fails with ``ClipboardError/invalidConfiguration(_:)``.
    /// - Throws: ``ClipboardError/cancelled`` when cancelled before the system answered (the
    ///   system's answer is then dropped), or what ``detectPatterns(_:scope:)`` throws.
    public func detectPatterns(_ patterns: Set<ClipboardDetectionPattern>, scope: PasteboardScope = .general,
                               requestBox: RequestBox) async throws -> Set<ClipboardDetectionPattern> {
        logger.debug("[detectPatterns:box] patterns: \(patterns.count, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try await awaitCancellable(requestBox) { [useCases] in try await useCases.detectPatterns(patterns, scope: scope) }
    }

    /// Callback form of ``detectPatterns(_:scope:requestBox:)``. `completion` runs exactly once on
    /// the main actor: the result, the failure, or ``ClipboardError/cancelled``.
    @available(*, deprecated, message: "Use detectPatterns(_:scope:requestBox:onResult:) or the async form")
    public func detectPatterns(_ patterns: Set<ClipboardDetectionPattern>, scope: PasteboardScope = .general,
                               requestBox: RequestBox,
                               completion: ClipboardCallbackResult<Set<ClipboardDetectionPattern>>?) {
        logger.debug("[detectPatterns:box:completion] patterns: \(patterns.count, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        startCancellable(requestBox, work: { [useCases] in try await useCases.detectPatterns(patterns, scope: scope) },
                         deliver: { Self.report($0.result, to: completion) })
    }

    /// ``detectPatterns(_:scope:requestBox:)`` with a callback that takes a typed result.
    /// `onResult` runs exactly once on the main actor, never inside this call: the result, the failure, or ``ClipboardError/cancelled``.
    public func detectPatterns(
        _ patterns: Set<ClipboardDetectionPattern>,
        scope: PasteboardScope = .general,
        requestBox: RequestBox,
        onResult: @escaping @MainActor @Sendable (Result<Set<ClipboardDetectionPattern>, ClipboardError>) -> Void
    ) {
        logger.debug("[detectPatterns:box:onResult] patterns: \(patterns.count, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        startCancellable(requestBox, work: { [useCases] in try await useCases.detectPatterns(patterns, scope: scope) },
                         deliver: { onResult($0.result) })
    }

    /// ``detectValues(_:scope:)`` that can be cancelled with ``cancelLoad(_:)``.
    ///
    /// - Important: This reads the contents, and the system may ask the user first. While the
    ///   question is open the main thread keeps running and other completions arrive; this one
    ///   comes when the user answered, or at once with ``ClipboardError/cancelled`` after
    ///   ``cancelLoad(_:)``. A refusal is ``ClipboardError/detectionDenied``.
    /// - Parameters:
    ///   - patterns: The patterns whose values to detect.
    ///   - scope: The pasteboard to use (the general pasteboard by default).
    ///   - requestBox: The box to cancel the request with. A box belongs to one request: one
    ///     already used fails with ``ClipboardError/invalidConfiguration(_:)``.
    public func detectValues(_ patterns: Set<ClipboardDetectionPattern>, scope: PasteboardScope = .general,
                             requestBox: RequestBox) async throws -> ClipboardDetectedValues {
        logger.debug("[detectValues:box] patterns: \(patterns.count, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try await awaitCancellable(requestBox) { [useCases] in try await useCases.detectValues(patterns, scope: scope) }
    }

    /// Callback form of ``detectValues(_:scope:requestBox:)``. `completion` runs exactly once on
    /// the main actor: the result, the failure, or ``ClipboardError/cancelled``.
    @available(*, deprecated, message: "Use detectValues(_:scope:requestBox:onResult:) or the async form")
    public func detectValues(_ patterns: Set<ClipboardDetectionPattern>, scope: PasteboardScope = .general,
                             requestBox: RequestBox,
                             completion: ClipboardCallbackResult<ClipboardDetectedValues>?) {
        logger.debug("[detectValues:box:completion] patterns: \(patterns.count, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        startCancellable(requestBox, work: { [useCases] in try await useCases.detectValues(patterns, scope: scope) },
                         deliver: { Self.report($0.result, to: completion) })
    }

    /// ``detectValues(_:scope:requestBox:)`` with a callback that takes a typed result.
    /// `onResult` runs exactly once on the main actor, never inside this call: the result, the failure, or ``ClipboardError/cancelled``.
    public func detectValues(
        _ patterns: Set<ClipboardDetectionPattern>,
        scope: PasteboardScope = .general,
        requestBox: RequestBox,
        onResult: @escaping @MainActor @Sendable (Result<ClipboardDetectedValues, ClipboardError>) -> Void
    ) {
        logger.debug("[detectValues:box:onResult] patterns: \(patterns.count, privacy: .public), scope: \(ClipboardLog.scope(scope), privacy: .public)")
        startCancellable(requestBox, work: { [useCases] in try await useCases.detectValues(patterns, scope: scope) },
                         deliver: { onResult($0.result) })
    }

    /// ``detectMetadata(scope:)`` that can be cancelled with ``cancelLoad(_:)``.
    ///
    /// - Parameters:
    ///   - scope: The pasteboard to use (the general pasteboard by default).
    ///   - requestBox: The box to cancel the request with. A box belongs to one request: one
    ///     already used fails with ``ClipboardError/invalidConfiguration(_:)``.
    public func detectMetadata(scope: PasteboardScope = .general,
                               requestBox: RequestBox) async throws -> ClipboardDetectedMetadata {
        logger.debug("[detectMetadata:box] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try await awaitCancellable(requestBox) { [useCases] in try await useCases.detectMetadata(scope: scope) }
    }

    /// Callback form of ``detectMetadata(scope:requestBox:)``. `completion` runs exactly once on
    /// the main actor: the result, the failure, or ``ClipboardError/cancelled``.
    @available(*, deprecated, message: "Use detectMetadata(scope:requestBox:onResult:) or the async form")
    public func detectMetadata(scope: PasteboardScope = .general, requestBox: RequestBox,
                               completion: ClipboardCallbackResult<ClipboardDetectedMetadata>?) {
        logger.debug("[detectMetadata:box:completion] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        startCancellable(requestBox, work: { [useCases] in try await useCases.detectMetadata(scope: scope) },
                         deliver: { Self.report($0.result, to: completion) })
    }

    /// ``detectMetadata(scope:requestBox:)`` with a callback that takes a typed result.
    /// `onResult` runs exactly once on the main actor, never inside this call: the result, the failure, or ``ClipboardError/cancelled``.
    public func detectMetadata(
        scope: PasteboardScope = .general,
        requestBox: RequestBox,
        onResult: @escaping @MainActor @Sendable (Result<ClipboardDetectedMetadata, ClipboardError>) -> Void
    ) {
        logger.debug("[detectMetadata:box:onResult] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        startCancellable(requestBox, work: { [useCases] in try await useCases.detectMetadata(scope: scope) },
                         deliver: { onResult($0.result) })
    }

    /// Cancels the detection of `requestBox`: its completion comes at once with
    /// ``ClipboardError/cancelled`` (also when the detection has not started yet), and the
    /// system's answer is dropped when it comes. Nothing happens when it already completed.
    /// Any thread.
    nonisolated public func cancelLoad(_ requestBox: RequestBox) {
        logger.debug("[cancelLoad] isClosed: \(requestBox.isClosed, privacy: .public)")
        requestBox.close(.canceled)
    }

    /// One cancellable detection: the box decides the one completion (the answer, the failure,
    /// or the cancellation, whichever closes it first).
    private func startCancellable<T: Sendable>(_ box: RequestBox,
                                               work: @escaping @MainActor () async throws -> T,
                                               deliver: @escaping @MainActor @Sendable (CancellableOutcome<T>) -> Void) {
        logger.debug("[startCancellable] isClosed: \(box.isClosed, privacy: .public)")
        guard box.attach({ deliver(CancellableOutcome<T>($0)) }) else {
            let error = ClipboardError.invalidConfiguration("The request box is already used by another request.")
            DispatchQueue.main.async {
                MainActor.assumeIsolated { deliver(CancellableOutcome<T>(error)) }
            }
            return
        }
        guard !box.isClosed else { return }
        Task { @MainActor in
            // Checked again when the task runs: a cancellation right after the call (in the same
            // main-actor turn, before the task started) must not start the detection (stage 1b
            // review v1, Codex A-3). Its completion comes from the box.
            guard !box.isClosed else {
                logger.debug("[startCancellable] cancelled before the work started")
                return
            }
            do {
                let value = try await work()
                box.close(.completed(Result<T, ClipboardError>.success(value)))
            } catch {
                box.close(.completed(Result<T, ClipboardError>.failure(Self.clipboardError(error))))
            }
        }
    }

    private func awaitCancellable<T: Sendable>(_ box: RequestBox,
                                               work: @escaping @MainActor () async throws -> T) async throws -> T {
        let outcome = await withCheckedContinuation { (continuation: CheckedContinuation<CancellableOutcome<T>, Never>) in
            startCancellable(box, work: work) { continuation.resume(returning: $0) }
        }
        return try outcome.result.get()
    }

    nonisolated private static func clipboardError(_ error: any Error) -> ClipboardError {
        (error as? ClipboardError) ?? .unknown(String(describing: type(of: error)))
    }

    // MARK: - OP-12 accessBehavior

    /// Current pasteboard access behaviour for this app.
    ///
    /// Synchronous: an immediate control query, so it has no `async throws` or callback form.
    ///
    /// - Returns: ``ClipboardAccessBehavior/unavailable`` below macOS 15.4.
    public func accessBehavior(scope: PasteboardScope = .general) throws -> ClipboardAccessBehavior {
        logger.debug("[accessBehavior] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try useCases.accessBehavior(scope: scope)
    }

    // MARK: - OP-13 startObserving

    /// Starts reporting pasteboard changes.
    ///
    /// Synchronous: starting is an immediate control operation. Calling it again restarts
    /// observation with the new configuration rather than failing, so a caller never ends up
    /// silently observing an old scope.
    ///
    /// Since 2.0.0 this is one registration of ``changes``: each call replaces only that
    /// registration, and ``stopObserving()`` removes only it. Registrations added to ``changes``
    /// keep receiving (using both, the same change arrives twice).
    ///
    /// - Important: Polling is suspended while the app is inactive and catches up on
    ///   reactivation, so a change made by another app is reported when this app returns to
    ///   the foreground rather than as it happens.
    ///   The suspension begins when the app becomes inactive: an observation started while the app
    ///   is already inactive polls until the app has been active once and becomes inactive again.
    /// - Throws: ``ClipboardError/invalidConfiguration(_:)`` for an interval outside
    ///   `0 < interval <= 60`. A scope that cannot be resolved throws and leaves any existing
    ///   observation running.
    public func startObserving(scope: PasteboardScope = .general,
                               interval: TimeInterval = MacClipboardManager.defaultObservationInterval,
                               onEvent: @escaping @MainActor (ClipboardChangeEvent) -> Void) throws {
        logger.debug("[startObserving] scope: \(ClipboardLog.scope(scope), privacy: .public), interval: \(interval, privacy: .public)")
        let registration = try hub.add(scope: scope, interval: interval) { event in onEvent(event) }
        if let previous = startObservingSlot {
            hub.remove(previous)
        }
        startObservingSlot = registration
    }

    // MARK: - OP-14 stopObserving

    /// Stops reporting pasteboard changes to ``startObserving(scope:interval:onEvent:)``.
    /// Idempotent and non throwing. The registrations of ``changes`` keep receiving.
    public func stopObserving() {
        logger.debug("[stopObserving]")
        if let previous = startObservingSlot {
            hub.remove(previous)
            startObservingSlot = nil
        }
    }

    // MARK: - OP-15 checkForegroundChange

    /// Whether the pasteboard changed since this app last looked.
    ///
    /// "Last looked" is shared with ``startObserving(scope:interval:onEvent:)``: both move the
    /// same mark, so one change is never reported twice. **While observation is running this
    /// returns `false` almost always**, because the poll has already seen the change and
    /// reported it through `onEvent`. Use this instead of observation, not alongside it.
    ///
    /// - Returns: `true` on the first call for a scope, because the caller has not seen that
    ///   pasteboard before.
    public func checkForegroundChange(scope: PasteboardScope = .general) throws -> Bool {
        logger.debug("[checkForegroundChange] scope: \(ClipboardLog.scope(scope), privacy: .public)")
        return try useCases.checkForegroundChange(scope: scope)
    }

    // MARK: - OP-19 makePasteButton

    /// Builds a system paste button that loads the pasteboard into domain values.
    ///
    /// Synchronous: creating a view is an immediate factory operation. The load it starts when
    /// pressed is asynchronous and reports through `onPaste`.
    ///
    /// - Parameters:
    ///   - acceptedTypes: Priority order, highest first. The first type a provider can supply
    ///     is the one loaded, so the same pasteboard always yields the same representation.
    ///   - timeout: Overall deadline for the load. Providers still outstanding when it expires
    ///     are reported as ``ClipboardError/pasteLoadTimedOut(seconds:)``.
    ///   - onPaste: Called **exactly once** per press, with successes and failures together.
    ///     Release the returned view on the main thread: after that, `onPaste` is not called.
    ///     If the last reference goes away on another thread at the same moment a result is
    ///     being delivered on the main thread, that one result can still arrive.
    /// - Returns: A view to place in the hierarchy. Releasing it cancels a load in progress.
    /// - Important: Unlike iOS, the macOS paste button does not follow the pasteboard: it is not
    ///   disabled when the pasteboard holds no accepted type. But a button made while the general
    ///   pasteboard is empty is disabled, and stays so after something is copied (seen on
    ///   macOS 15.8.3): make the view when the pasteboard holds something.
    public func makePasteButton(acceptedTypes: [String],
                                timeout: TimeInterval = 15,
                                onPaste: @escaping @MainActor (ClipboardPasteResult) -> Void)
    throws -> NSView {
        logger.debug("[makePasteButton] acceptedTypes: \(ClipboardLog.types(acceptedTypes), privacy: .public), timeout: \(timeout, privacy: .public)")
        return try PasteButtonFactory.makePasteButton(
            acceptedTypes: acceptedTypes,
            timeout: timeout,
            validator: typeValidator,
            register: { [coordinator] loader in coordinator.registerPasteLoader(loader) },
            cancel: { [coordinator] handle in coordinator.cancelPaste(handle) },
            onPaste: onPaste)
    }

}

/// The one result of a cancellable detection, read from the outcome of its box.
struct CancellableOutcome<T: Sendable>: Sendable {
    let result: Result<T, ClipboardError>

    init(_ outcome: RequestBoxOutcome) {
        switch outcome {
        case .completed(let value as Result<T, ClipboardError>): result = value
        case .canceled: result = .failure(.cancelled)
        default: result = .failure(.cancelled)
        }
    }

    init(_ error: ClipboardError) {
        result = .failure(error)
    }
}
