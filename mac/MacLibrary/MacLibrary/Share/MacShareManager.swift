//
//  MacShareManager.swift
//  MacLibrary
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "MacShareManager")

/// # MacShareManager
///
/// Central entry point for presenting the macOS sharing service picker and performing
/// individual sharing services.
///
/// ## Overview
/// * Provides a singleton (`shared`) for global access.
/// * User cancellation is not an error: `completed == false` (the callback forms also report
///   `isSuccess == true`).
/// * Every method can be called from any thread; completions run on the main thread, once.
///
/// ## The picker and the library's dialogs (2.0.0)
/// A picker request waits in the library's presentation queue with its dialogs and panels: it is
/// shown after a dialog of the library closed, and a dialog requested while a picker is shown
/// waits until the picker closed (when a service was chosen, at that moment; the service then
/// runs while dialogs open). One share is in progress at a time: a second picker request, while
/// one waits, is shown or its service has not reported yet, completes once with
/// ``ShareError/alreadyInProgress``, decided when the request is accepted (when two
/// requests are made at the same time, which of the two completions comes first is not
/// guaranteed). While a modal window of the app itself is open, a picker is not shown and the
/// request fails with ``ShareError/noPresenter`` (``ShareError/noAnchorView`` for the 1.x entry
/// points).
///
/// ## When the service reports nothing
/// The share completes when the user closes the picker or when the service reports its result.
/// The release of the service object is not a sign that the share ended (on macOS 26 the system
/// reports through another object and releases the one that performs before its result), so the
/// share waits for the result without a timer. The result is taken by the stage of the share in
/// progress (a service has taken the items), not by the service object.
///
/// Outside the contract (known weak points):
/// - A service that never reports a result: the share stays in progress, and later shares fail
///   with ``ShareError/alreadyInProgress``. Dialogs and panels are not held up: a share gives the
///   presentation slot back when its picker closes. None was found on macOS 26 (Mail and Copy were
///   checked).
/// - A service that reports a second time after its result, while a later share's service is
///   performing: the second report cannot be told apart from the later share's result.
///
/// ## Example
/// ```swift
/// MacShareManager.shared.share(content: ShareContent(items: [.text("Hello")]),
///                              anchor: .view({ [weak button] in button }, rect: nil)) { result in
///     print(result)
/// }
/// ```
public final class MacShareManager: NSObject, Sendable {

    /// Shared singleton instance.
    public static let shared = MacShareManager()

    private let repository: ShareRepository
    private let serviceUseCase: ShareServiceUseCase
    private let queryUseCase: ShareServiceQueryUseCase
    /// Presents one picker: resolves the window and the anchor, then shows it. The last argument
    /// is called when the picker closed (a service took the items): the request then gives the
    /// presentation slot back while the service runs (stage 1b review v1, Claude A-1).
    private let presentPicker: @MainActor @Sendable (ShareContent, PresenterSelection, ShareAnchor,
                                                     @escaping @MainActor @Sendable () -> Void) async -> ShareItemResult
    /// Performs one named service through the queue (MP2-20): checks the presenter, then the
    /// service. The last argument is called when the service starts (the slot is given back).
    private let performNamed: @MainActor @Sendable (ShareContent, String, PresenterSelection,
                                                    @escaping @MainActor @Sendable () -> Void) async -> ShareItemResult
    /// The queue of the picker requests: the library's one queue, or the tests' own.
    private let queue: @MainActor @Sendable () -> ModalPresentationQueue

    private override init() {
        logger.debug("[init]")
        let repo = ShareRepositoryImpl()
        self.repository = repo
        self.serviceUseCase = ShareServiceUseCase(repository: repo)
        self.queryUseCase = ShareServiceQueryUseCase(repository: repo)
        self.presentPicker = { content, presenter, anchor, pickerClosed in
            await repo.presentPicker(content: content, presenter: presenter, anchor: anchor, pickerClosed: pickerClosed)
        }
        self.performNamed = Self.namedService(repo) { AppKitPresenterEnvironment.shared }
        self.queue = { ModalPresentationQueue.shared }
        super.init()
    }

    /// The named service of ``shareViaService(content:serviceName:presenter:completion:)`` over
    /// `repository`: the presenter is checked against `environment` (`NSApp` in the library), then
    /// the service runs. The library and the tests of this path build it here.
    private static func namedService(
        _ repository: ShareRepositoryImpl,
        environment: @escaping @MainActor @Sendable () -> any PresenterEnvironment
    ) -> @MainActor @Sendable (ShareContent, String, PresenterSelection, @escaping @MainActor @Sendable () -> Void) async -> ShareItemResult {
        { content, serviceName, presenter, serviceStarting in
            await repository.performService(content: content, serviceName: serviceName, presenter: presenter,
                                            environment: environment(), serviceStarting: serviceStarting)
        }
    }

    /// Internal initializer for the tests of the named service (MP2-20): the library's path of
    /// ``shareViaService(content:serviceName:presenter:completion:)`` over `repository` (a
    /// repository with a stand-in presenter), with the app state of `environment` and the
    /// requests in `queue`. Pickers are not for this manager: they fail with
    /// ``ShareError/presentationFailed``.
    @MainActor
    init(namedServiceRepository repository: ShareRepositoryImpl,
         environment: @escaping @MainActor @Sendable () -> any PresenterEnvironment,
         queue: ModalPresentationQueue) {
        logger.debug("[init:namedService]")
        self.repository = repository
        self.serviceUseCase = ShareServiceUseCase(repository: repository)
        self.queryUseCase = ShareServiceQueryUseCase(repository: repository)
        self.presentPicker = { _, _, _, _ in .failure(.presentationFailed(FailureDetail(domain: "MacLibrary.Share", code: 0))) }
        self.performNamed = Self.namedService(repository, environment: environment)
        self.queue = { queue }
        super.init()
    }

    /// Internal initializer for tests to inject a repository. The picker requests go through the
    /// repository's ``ShareRepository/presentPicker(content:)`` (no window is resolved) and wait in
    /// a queue of their own.
    init(repository: ShareRepository) {
        logger.debug("[init:test]")
        self.repository = repository
        self.serviceUseCase = ShareServiceUseCase(repository: repository)
        self.queryUseCase = ShareServiceQueryUseCase(repository: repository)
        self.presentPicker = { content, _, _, _ in
            do {
                return .success(try await repository.presentPicker(content: content))
            } catch {
                return .failure(ShareError.from(error))
            }
        }
        // No presenter is resolved in the tests; the slot is given back as the service starts.
        self.performNamed = { content, serviceName, _, serviceStarting in
            serviceStarting()
            do {
                return .success(try await repository.performService(content: content, serviceName: serviceName))
            } catch {
                return .failure(ShareError.from(error))
            }
        }
        let ownQueue = OwnQueue()
        self.queue = { ownQueue.queue }
        super.init()
    }

    // MARK: - The 2.0.0 picker entry points

    /// Presents the sharing service picker.
    ///
    /// The request waits in the library's presentation queue (see ``MacShareManager``). Then
    /// `presenter` chooses the window (``PresenterSelection/keyOrMainWindow`` by default;
    /// ``PresenterSelection/applicationModal`` is not accepted and fails with
    /// ``ShareError/noPresenter``), and `anchor` the view the picker is attached to.
    ///
    /// - Parameters:
    ///   - content: The content to share. Its `recipients` and `subject` are not used by the picker.
    ///   - presenter: How the window is chosen and checked.
    ///   - anchor: Where the picker appears.
    ///   - completion: Called once on the main thread: the result (`completed == false` when the
    ///     user closed the picker or cancelled the service), or the error.
    public func share(content: ShareContent, presenter: PresenterSelection = .keyOrMainWindow,
                      anchor: ShareAnchor = .presenter,
                      completion: @escaping @MainActor @Sendable (Result<ShareResult, ShareError>) -> Void) {
        logger.debug("[share] items: \(content.items.count, privacy: .public), presenter: \(presenter.logName, privacy: .public), anchor: \(anchor.logName, privacy: .public)")
        request(content, presenter: presenter, anchor: anchor, completion: completion)
    }

    /// Presents the sharing service picker and returns the result. See
    /// ``share(content:presenter:anchor:completion:)``.
    ///
    /// - Parameters:
    ///   - content: The content to share.
    ///   - presenter: How the window is chosen and checked.
    ///   - anchor: Where the picker appears.
    /// - Returns: The interaction result (`completed == false` when the user cancelled).
    /// - Throws: ``ShareError``.
    public func share(content: ShareContent, presenter: PresenterSelection = .keyOrMainWindow,
                      anchor: ShareAnchor = .presenter) async throws(ShareError) -> ShareResult {
        logger.debug("[share async] items: \(content.items.count, privacy: .public), presenter: \(presenter.logName, privacy: .public), anchor: \(anchor.logName, privacy: .public)")
        return try await withCheckedContinuation { (continuation: CheckedContinuation<ShareItemResult, Never>) in
            request(content, presenter: presenter, anchor: anchor) { continuation.resume(returning: $0) }
        }.get()
    }

    // MARK: - The 2.0.0 named-service entry points (MP2-20)

    /// Performs a named sharing service as a share request.
    ///
    /// The request follows the picker's rules: it waits in the library's presentation queue,
    /// `presenter` is checked before the service starts (``PresenterSelection/foreground`` fails
    /// with ``ShareError/notForeground`` when the app is not in the foreground;
    /// ``PresenterSelection/applicationModal`` is not accepted), and while another share was
    /// accepted and has not completed it completes once with ``ShareError/alreadyInProgress``.
    /// The service gives the presentation slot back as it starts, so dialogs are not held up while
    /// it runs (see ``MacShareManager``).
    ///
    /// - Parameters:
    ///   - content: The content to share. Its `excludedServiceTitles` are not used.
    ///   - serviceName: Raw `NSSharingService.Name` value (e.g. "com.apple.share.Mail.compose").
    ///   - presenter: How the window is chosen and checked.
    ///   - completion: Called once on the main thread with the result or the error.
    public func shareViaService(content: ShareContent, serviceName: String, presenter: PresenterSelection,
                                completion: @escaping @MainActor @Sendable (Result<ShareResult, ShareError>) -> Void) {
        logger.debug("[shareViaService] serviceName: \(serviceName, privacy: .public), items: \(content.items.count, privacy: .public), presenter: \(presenter.logName, privacy: .public)")
        let performNamed = performNamed
        enqueue(content, completion: completion) { slotReleased in
            await performNamed(content, serviceName, presenter, slotReleased)
        }
    }

    /// The `async` form of ``shareViaService(content:serviceName:presenter:completion:)``.
    public func shareViaService(content: ShareContent, serviceName: String,
                                presenter: PresenterSelection) async throws(ShareError) -> ShareResult {
        logger.debug("[shareViaService async] serviceName: \(serviceName, privacy: .public), items: \(content.items.count, privacy: .public), presenter: \(presenter.logName, privacy: .public)")
        return try await withCheckedContinuation { (continuation: CheckedContinuation<ShareItemResult, Never>) in
            shareViaService(content: content, serviceName: serviceName, presenter: presenter) { continuation.resume(returning: $0) }
        }.get()
    }

    /// The one path of every picker request: checks the content and queues the request on main.
    private func request(_ content: ShareContent, presenter: PresenterSelection, anchor: ShareAnchor,
                         completion: @escaping @MainActor @Sendable (ShareItemResult) -> Void) {
        logger.debug("[request] items: \(content.items.count, privacy: .public)")
        let presentPicker = presentPicker
        enqueue(content, completion: completion) { pickerClosed in
            await presentPicker(content, presenter, anchor, pickerClosed)
        }
    }

    /// Checks the content and queues one share request (a picker or a named service) on main.
    private func enqueue(_ content: ShareContent, completion: @escaping @MainActor @Sendable (ShareItemResult) -> Void,
                         perform: @escaping @MainActor @Sendable (_ slotReleased: @escaping @MainActor @Sendable () -> Void) async -> ShareItemResult) {
        logger.debug("[enqueue] items: \(content.items.count, privacy: .public)")
        let box = RequestBox()
        _ = box.attach { completion(ShareItemResult.of($0)) }
        guard !content.items.isEmpty else {
            box.close(.completed(ShareItemResult.failure(.noValidItems)))
            return
        }
        let queue = queue
        DispatchQueue.main.async {
            MainActor.assumeIsolated {
                let item = SharePresentationItem(box: box, perform: perform)
                if queue().enqueue(item) == .shareAlreadyInProgress {
                    logger.info("[enqueue] another share was accepted and has not completed")
                    box.close(.completed(ShareItemResult.failure(.alreadyInProgress)))
                }
            }
        }
    }

    // MARK: - The 1.x entry points

    /// Presents the sharing service picker for the given content.
    ///
    /// The same request as ``share(content:presenter:anchor:completion:)`` with the key or main
    /// window's content view as the anchor; no window is reported as ``ShareError/noAnchorView``.
    ///
    /// - Note: `completion` is always invoked on the main thread (main actor), regardless of
    ///   the calling thread. Its type is `@MainActor @Sendable`: the closure may be created on any
    ///   thread and runs on the main actor.
    /// - Parameters:
    ///   - content: The content to share.
    ///   - completion: `(isSuccess, completed, serviceName, errorMessage)`.
    ///     * `isSuccess`: presentation succeeded (user could interact).
    ///     * `completed`: user finished a service (`false` means cancelled).
    ///     * `serviceName`: the chosen service's display name, or `nil`.
    ///     * `errorMessage`: set only when `isSuccess == false`.
    @available(*, deprecated, message: "Use share(content:presenter:anchor:completion:) or its async form")
    public func share(
        content: ShareContent,
        completion: (@MainActor @Sendable (Bool, Bool, String?, String?) -> Void)? = nil
    ) {
        logger.debug("[share 1.x] items: \(content.items.count, privacy: .public), completion: \(completion != nil, privacy: .public)")
        request(content, presenter: .keyOrMainWindow, anchor: .presenter) { result in
            switch result.mapError(ShareError.legacy) {
            case .success(let result):
                completion?(true, result.completed, result.serviceName, nil)
            case .failure(let error):
                logger.error("[share 1.x] error: \(error.logName, privacy: .public)")
                completion?(false, false, nil, error.errorMessage)
            }
        }
    }

    /// Performs a named sharing service directly (callback form).
    ///
    /// The service performs at once: it does not wait in the presentation queue, does not check
    /// the foreground and is not refused while another share is in progress.
    ///
    /// - Important: Deprecated since 2.0.0: use
    ///   ``shareViaService(content:serviceName:presenter:completion:)``, which follows the
    ///   picker's rules.
    /// - Note: `completion` is always invoked on the main thread (main actor). Its type is
    ///   `@MainActor @Sendable`: the closure may be created on any thread and runs on the main actor.
    /// - Parameters:
    ///   - content: The content to share.
    ///   - serviceName: Raw `NSSharingService.Name` value (e.g. "com.apple.share.Mail.compose").
    ///   - completion: `(isSuccess, completed, serviceName, errorMessage)`.
    @available(*, deprecated, message: "Use shareViaService(content:serviceName:presenter:completion:).")
    public func share(
        content: ShareContent,
        serviceName: String,
        completion: (@MainActor @Sendable (Bool, Bool, String?, String?) -> Void)? = nil
    ) {
        logger.debug("[share:service] serviceName: \(serviceName, privacy: .public), items: \(content.items.count, privacy: .public)")
        Task { @MainActor in
            do {
                let result = try await serviceUseCase.execute(content: content, serviceName: serviceName)
                completion?(true, result.completed, result.serviceName, nil)
            } catch {
                let shareError = ShareError.from(error)
                logger.error("[share:service] error: \(shareError.logName, privacy: .public)")
                completion?(false, false, nil, shareError.errorMessage)
            }
        }
    }

    /// Presents the sharing service picker for the given content.
    ///
    /// The same request as ``share(content:presenter:anchor:completion:)`` with the key or main
    /// window's content view as the anchor; no window is reported as ``ShareError/noAnchorView``.
    ///
    /// - Parameter content: The content to share.
    /// - Returns: The interaction result. `result.completed == false` means the user cancelled
    ///   (not an error).
    /// - Throws: `ShareError` on failure before or during presentation.
    @discardableResult
    public func share(content: ShareContent) async throws -> ShareResult {
        logger.debug("[share:async 1.x] items: \(content.items.count, privacy: .public)")
        let result = await withCheckedContinuation { (continuation: CheckedContinuation<ShareItemResult, Never>) in
            request(content, presenter: .keyOrMainWindow, anchor: .presenter) { continuation.resume(returning: $0) }
        }
        return try result.mapError(ShareError.legacy).get()
    }

    /// Performs a named sharing service directly.
    ///
    /// The service performs at once: it does not wait in the presentation queue, does not check
    /// the foreground and is not refused while another share is in progress (unless the same
    /// presenter is busy). The call returns when the service reports its result (see "When the
    /// service reports nothing").
    ///
    /// - Important: Deprecated since 2.0.0: use
    ///   ``shareViaService(content:serviceName:presenter:completion:)``, which follows the
    ///   picker's rules.
    ///
    /// - Parameters:
    ///   - content: The content to share.
    ///   - serviceName: Raw `NSSharingService.Name` value.
    /// - Returns: The interaction result.
    /// - Throws: `ShareError` on failure before or during the service call.
    @available(*, deprecated, message: "Use shareViaService(content:serviceName:presenter:) or its completion form.")
    @discardableResult
    public func shareViaService(content: ShareContent, serviceName: String) async throws -> ShareResult {
        logger.debug("[shareViaService:async] serviceName: \(serviceName, privacy: .public), items: \(content.items.count, privacy: .public)")
        return try await serviceUseCase.execute(content: content, serviceName: serviceName)
    }

    /// Reports whether a named service can share the content (native async form).
    /// - Parameters:
    ///   - content: The content to share.
    ///   - serviceName: Raw `NSSharingService.Name` value.
    /// - Returns: `true` if the service exists and can share the content.
    /// - Throws: `ShareError` on conversion failure.
    public func canPerform(content: ShareContent, serviceName: String) async throws -> Bool {
        logger.debug("[canPerform] serviceName: \(serviceName, privacy: .public), items: \(content.items.count, privacy: .public)")
        return try await queryUseCase.canPerform(content: content, serviceName: serviceName)
    }
}

/// The tests' own presentation queue, made on the main actor the first time it is used.
@MainActor
private final class OwnQueue: Sendable {
    nonisolated init() {}

    lazy var queue = ModalPresentationQueue(environment: AppKitModalPresentationEnvironment())
}
