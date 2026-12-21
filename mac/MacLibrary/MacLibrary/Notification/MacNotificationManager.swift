//
//  MacNotificationManager.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import Foundation
import os
import Synchronization
import UserNotifications

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "MacNotificationManager")


/// Facade for all macOS local notification operations.
///
/// The library's `UNUserNotificationCenterDelegate` is an internal proxy that
/// ``installDelegate()`` sets, keeping the delegate that was set before and forwarding to it the
/// notifications the library did not make (since 2.0.0; before, the manager itself replaced the
/// delegate). Responses reach ``events``.
///
/// ## OS Requirement
/// All APIs require macOS 15+. Calls on earlier OS versions return `unsupportedOS`.
///
/// ## Thread Safety
/// Public API can be called from any thread. All completion callbacks are dispatched to
/// the **main queue**, on every path (success and failure), and are called once, asynchronously.
/// The completion and action handler types are `@MainActor @Sendable`: a closure may be created
/// on any thread and runs on the main actor. The manager is `Sendable`; the two action handler
/// properties are guarded by a lock and can be read and written from any thread.
///
/// ## Usage
/// ```swift
/// // In `main`, or by `applicationWillFinishLaunching(_:)`:
/// MacNotificationManager.shared.installDelegate()
/// try MacNotificationManager.shared.events.add { event in
///     // runs on the main actor
/// }
///
/// MacNotificationManager.shared.requestPermission { result in
///     // runs on main queue
/// }
///
/// MacNotificationManager.shared.show(
///     content: NotificationContent(id: "hello", title: "Hello"),
///     trigger: .immediate
/// ) { result in
///     // runs on main queue
/// }
/// ```
public final class MacNotificationManager: NSObject, Sendable {


    /// Shared singleton instance.
    public static let shared = MacNotificationManager()

    private let repository: NotificationRepository
    private let dispatchUseCases: NotificationDispatchUseCases
    private let scheduleUseCases: NotificationScheduleUseCases
    private let queryUseCases: NotificationQueryUseCases
    private let badgeUseCases: NotificationBadgeUseCases
    /// Changes the categories one at a time (SW-22).
    private let categoryQueue: NotificationCategoryQueue
    /// Whether the process has an app bundle (8.5.4: `NotificationProcess.hasAppBundle()`, an identifier and an `.app` folder).
    private let hasAppBundle: @Sendable () -> Bool

    /// Receives what the library's delegate handles: the event hub and the deprecated receivers.
    private let eventSink: LibraryNotificationEventSink
    /// Installs the library's delegate proxy.
    private let delegateInstaller: NotificationDelegateInstaller

    /// Called on the main queue when a notification action is received (button tap).
    /// Signature: `(notificationId: String, actionId: String, userInfoJson: String)`
    ///
    /// - Important: Deprecated since 2.0.0: use ``events``. The JSON holds the string values of the
    ///   userInfo, without the library's own key. It is not an event handler: it takes no kept
    ///   event, and using it with ``events`` delivers a response to both.
    @available(*, deprecated, message: "Use events.add(_:) (NotificationEvent.response).")
    public var onActionReceived: (@MainActor @Sendable (String, String, String) -> Void)? {
        get { eventSink.handlers.withLock { $0.onAction } }
        set { eventSink.handlers.withLock { $0.onAction = newValue } }
    }

    /// Called on the main queue when a text-input notification action is received.
    /// Signature: `(notificationId: String, actionId: String, userText: String, userInfoJson: String)`
    ///
    /// - Important: Deprecated since 2.0.0: use ``events``.
    @available(*, deprecated, message: "Use events.add(_:) (NotificationEvent.response with userText).")
    public var onTextInputActionReceived: (@MainActor @Sendable (String, String, String, String) -> Void)? {
        get { eventSink.handlers.withLock { $0.onTextInputAction } }
        set { eventSink.handlers.withLock { $0.onTextInputAction = newValue } }
    }

    private static let minimumOS = "macOS 15.0"

    // MARK: - Init

    /// How many times ``shared`` was made in this process (0 or 1): lets the tests see that a
    /// query does not make it (MP2-22).
    static let libraryInstances = Atomic<Int>(0)

    /// The installer of the library's own manager: its flag is the process state that
    /// ``isDelegateInstalled`` reads (MP2-22).
    static func libraryInstaller(sink: any NotificationDelegateEventSink) -> NotificationDelegateInstaller {
        logger.debug("[libraryInstaller]")
        return NotificationDelegateInstaller(sink: sink, state: .process)
    }

    /// Touches no notification center (SW-25): the repository reads it in each operation, after
    /// the app-bundle check.
    private override init() {
        logger.debug("[init]")
        Self.libraryInstances.add(1, ordering: .relaxed)
        let repo = NotificationRepositoryImpl()
        let sink = LibraryNotificationEventSink()
        let installer = Self.libraryInstaller(sink: sink)
        sink.bind(isDelegateInstalled: { installer.isInstalled })
        self.eventSink = sink
        self.delegateInstaller = installer
        self.repository = repo
        self.dispatchUseCases = NotificationDispatchUseCases(port: repo)
        self.scheduleUseCases = NotificationScheduleUseCases(port: repo)
        self.queryUseCases = NotificationQueryUseCases(port: repo)
        self.badgeUseCases = NotificationBadgeUseCases(port: repo)
        self.categoryQueue = NotificationCategoryQueue(center: repo.categoryCenter)
        self.hasAppBundle = { NotificationProcess.hasAppBundle() }
        super.init()
    }

    /// Initializer for dependency injection (testing).
    ///
    /// - Parameters:
    ///   - categoryCenter: Where the category queue reads and writes. Required: a missing one is
    ///     never filled with the system's center (stage 1b review v2, Codex B-2, Claude C-4).
    ///   - hasAppBundle: Whether the process has an app bundle.
    internal init(repository: NotificationRepository, categoryCenter: any NotificationCategoryCenter,
                  hasAppBundle: @escaping @Sendable () -> Bool = { true }) {
        logger.debug("[init] repository: provided")
        let sink = LibraryNotificationEventSink()
        let installer = NotificationDelegateInstaller(sink: sink)
        sink.bind(isDelegateInstalled: { installer.isInstalled })
        self.eventSink = sink
        self.delegateInstaller = installer
        self.repository = repository
        self.dispatchUseCases = NotificationDispatchUseCases(port: repository)
        self.scheduleUseCases = NotificationScheduleUseCases(port: repository)
        self.queryUseCases = NotificationQueryUseCases(port: repository)
        self.badgeUseCases = NotificationBadgeUseCases(port: repository)
        self.categoryQueue = NotificationCategoryQueue(center: categoryCenter)
        self.hasAppBundle = hasAppBundle
        super.init()
    }

    // MARK: - Setup

    /// Installs the library's notification delegate (``installDelegate()``).
    ///
    /// - Important: Deprecated since 2.0.0: call ``installDelegate()`` on the main actor. Called
    ///   off the main thread, this installs from the main queue later.
    @available(*, deprecated, message: "Call installDelegate() on the main actor.")
    public func setup() {
        logger.debug("[setup] isMainThread: \(Thread.isMainThread, privacy: .public)")
        if Thread.isMainThread {
            MainActor.assumeIsolated { _ = installDelegate() }
        } else {
            DispatchQueue.main.async {
                MainActor.assumeIsolated { _ = self.installDelegate() }
            }
        }
    }

    // MARK: - Delegate and events (SW-17, SW-18, SW-19)

    /// Installs the library's `UNUserNotificationCenterDelegate` in front of the current one.
    ///
    /// The delegate set before stays the one the library forwards to: it receives the
    /// notifications the library did not make (when it implements the method), and the library
    /// receives its own and those nobody else handles (``events``). Idempotent: calling it again
    /// while the library's delegate is set changes nothing; after another object replaced it, it
    /// installs it again in front of that object.
    ///
    /// - Important: **Call it in `main` or by `applicationWillFinishLaunching(_:)`** to have a
    ///   cold-start response classified as the launch response (``launchResponse()``,
    ///   ``NotificationResponseEvent/isLaunchResponse``). Installed later (from
    ///   `applicationDidFinishLaunching(_:)` on), responses are still delivered, but none is
    ///   classified as the launch response. It does not need `NSApp`.
    /// - Returns: What happened. In a process without an app bundle (a command line tool) it
    ///   returns ``NotificationInstallResult/unavailable`` without touching the notification
    ///   center.
    @MainActor
    public func installDelegate() -> NotificationInstallResult {
        logger.debug("[installDelegate]")
        guard hasAppBundle() else {
            logger.error("[installDelegate] the process has no app bundle; notifications are unavailable")
            return .unavailable
        }
        let installResult = delegateInstaller.install(on: { UNUserNotificationCenter.current() },
                                                      launchFinished: NotificationDelegateInstaller.isFinishedLaunching())
        logger.debug("[installDelegate] result: \(String(describing: installResult), privacy: .public)")
        return installResult
    }

    /// Whether the library's delegate has been installed in this process (by ``installDelegate()``
    /// of ``shared``, from Swift or from the C interface). It stays `true` once set. Can be read on
    /// any thread, and does not create ``shared``.
    nonisolated public static var isDelegateInstalled: Bool {
        let installed = NotificationInstallState.process.isInstalled
        logger.debug("[isDelegateInstalled] installed: \(installed ? "yes" : "no", privacy: .public)")
        return installed
    }

    /// The handlers of the notification events (responses and settings requests).
    ///
    /// Events that arrive while no handler is added are kept (up to 32) and handed to the first
    /// handler added: add one right after ``installDelegate()`` to receive a response that
    /// launched the app.
    @MainActor
    public var events: NotificationEventHub { eventSink.hub }

    /// The response that launched the app, or `nil`.
    ///
    /// The launch response is the first response of the process, when it arrived before the app
    /// first became active and the library handled it (not the delegate set before). It is
    /// classified only when ``installDelegate()`` was called in `main` or by
    /// `applicationWillFinishLaunching(_:)`; otherwise this is always `nil`. Right after launch it
    /// can still be `nil` before the response arrived: the response itself is delivered to
    /// ``events`` with ``NotificationResponseEvent/isLaunchResponse``.
    ///
    /// - Throws: ``NotificationDomainError/delegateNotInstalled`` before ``installDelegate()``
    ///   installed the library's delegate in this process.
    @MainActor
    public func launchResponse() throws(NotificationDomainError) -> NotificationResponseEvent? {
        logger.debug("[launchResponse]")
        guard delegateInstaller.isInstalled else { throw .delegateNotInstalled }
        return delegateInstaller.proxy.router.launchResponse.map { LibraryNotificationEventSink.event(of: $0, isLaunchResponse: true) }
    }

    // MARK: - Entry checks (8.5.4)

    /// The checks of every operation that completes: the OS, then the app bundle (without one,
    /// `UNUserNotificationCenter.current()` stops the process, so it is never reached). On a
    /// failure the completion is queued on the main queue and `false` is returned.
    private func checkEntry<T>(_ operation: StaticString,
                               _ completion: @escaping @MainActor @Sendable (Result<T, NotificationDomainError>) -> Void) -> Bool {
        logger.debug("[checkEntry] operation: \(operation, privacy: .public)")
        let failure: NotificationDomainError?
        if #unavailable(macOS 15.0) {
            failure = .unsupportedOS(minimum: Self.minimumOS)
        } else if !hasAppBundle() {
            failure = .unavailableInProcess
        } else {
            failure = nil
        }
        guard let failure else { return true }
        logger.error("[checkEntry] operation: \(operation, privacy: .public), error: \(failure.logName, privacy: .public)")
        DispatchQueue.main.async { completion(.failure(failure)) }
        return false
    }

    /// The check of an operation without a completion: it does nothing in a process without an
    /// app bundle (logged).
    private func checkEntry(_ operation: StaticString) -> Bool {
        logger.debug("[checkEntry] operation: \(operation, privacy: .public)")
        guard hasAppBundle() else {
            logger.error("[checkEntry] operation: \(operation, privacy: .public): the process has no app bundle; nothing is done")
            return false
        }
        return true
    }

    /// The `async` form of a callback operation.
    private func awaitResult<T: Sendable>(
        _ start: (@escaping @MainActor @Sendable (Result<T, NotificationDomainError>) -> Void) -> Void
    ) async throws(NotificationDomainError) -> T {
        let result = await withCheckedContinuation { (continuation: CheckedContinuation<Result<T, NotificationDomainError>, Never>) in
            start { continuation.resume(returning: $0) }
        }
        return try result.get()
    }

    // MARK: - Permission

    /// Requests notification authorization from the user (the 1.x meaning: a denial is a failure).
    ///
    /// - Parameters:
    ///   - options: Desired authorization options. Defaults to alert, sound, and badge.
    ///   - completion: Called on the main queue: `true`, or ``NotificationDomainError/permissionDenied``
    ///     when the user denied.
    public func requestPermission(
        options: UNAuthorizationOptions = [.alert, .sound, .badge],
        completion: @escaping @MainActor @Sendable (Result<Bool, NotificationDomainError>) -> Void
    ) {
        logger.debug("[requestPermission] options: \(options.rawValue, privacy: .public)")
        guard checkEntry("requestPermission", completion) else { return }
        repository.requestAuthorization(options: options) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// Requests notification authorization: a denial is an answer, not a failure.
    ///
    /// The request is always handed to the system, also when the user already decided, so that
    /// options added later can be requested; the result is the system's answer. The system's
    /// question appears in Notification Center, also while the app is in the background, so the
    /// foreground is not needed. Only ``PresenterSelection/foreground`` checks it (and fails with
    /// ``NotificationDomainError/notForeground``); the other values check nothing.
    ///
    /// - Parameters:
    ///   - options: The authorization options to request.
    ///   - presenter: ``PresenterSelection/foreground`` to require the foreground.
    ///   - completion: Called once on the main queue: `true` (allowed), `false` (denied, also when
    ///     the system reports the denial as the error `UNError.notificationsNotAllowed`), or the
    ///     error (``NotificationDomainError/permissionRequestFailed(underlying:)`` for another failure
    ///     of the system, ``NotificationDomainError/unavailableInProcess`` without an app bundle).
    public func requestPermission(
        options: UNAuthorizationOptions, presenter: PresenterSelection,
        completion: @escaping @MainActor @Sendable (Result<Bool, NotificationDomainError>) -> Void
    ) {
        logger.debug("[requestPermission] options: \(options.rawValue, privacy: .public), presenter: \(presenter.logName, privacy: .public)")
        guard checkEntry("requestPermission", completion) else { return }
        let repository = self.repository
        DispatchQueue.main.async {
            MainActor.assumeIsolated {
                if case .foreground = presenter.kind,
                   case .failed = PresenterResolver.resolve(presenter, for: .modal) {
                    logger.error("[requestPermission] not in the foreground")
                    completion(.failure(.notForeground))
                    return
                }
                repository.requestAuthorization(options: options) { result in
                    let answer = Self.newRequestAnswer(result)
                    DispatchQueue.main.async { completion(answer) }
                }
            }
        }
    }

    /// The answer of the new request (SW-26) from the repository's 1.x result: a denial is `false`, both the plain
    /// one (`permissionDenied`) and the one the system reports as the error `UNError.notificationsNotAllowed` with
    /// `granted == false` (`permissionRequestFailed` of `UNErrorDomain` 1; the VM runs of TB-6, CP1: macOS answers
    /// "Don't Allow" so). Every other failure stays as it is. The 1.x request keeps the repository's result.
    static func newRequestAnswer(_ result: Result<Bool, NotificationDomainError>) -> Result<Bool, NotificationDomainError> {
        switch result {
        case .failure(.permissionDenied):
            logger.debug("[newRequestAnswer] result: denied")
            return .success(false)
        case .failure(.permissionRequestFailed(let detail))
            where detail.domain == UNErrorDomain && detail.code == UNError.Code.notificationsNotAllowed.rawValue:
            logger.debug("[newRequestAnswer] result: denied by the system (UNErrorDomain \(detail.code, privacy: .public))")
            return .success(false)
        default:
            logger.debug("[newRequestAnswer] result: as it is")
            return result
        }
    }

    /// The `async` form of ``requestPermission(options:presenter:completion:)``.
    ///
    /// - Returns: `true` when allowed, `false` when denied.
    public func requestPermission(options: UNAuthorizationOptions,
                                  presenter: PresenterSelection) async throws(NotificationDomainError) -> Bool {
        logger.debug("[requestPermission async] options: \(options.rawValue, privacy: .public), presenter: \(presenter.logName, privacy: .public)")
        return try await awaitResult { requestPermission(options: options, presenter: presenter, completion: $0) }
    }

    /// Returns the current notification authorization status.
    ///
    /// - Parameter completion: Called on the main queue.
    public func getAuthorizationStatus(
        completion: @escaping @MainActor @Sendable (Result<NotificationAuthorizationStatus, NotificationDomainError>) -> Void
    ) {
        logger.debug("[getAuthorizationStatus]")
        guard checkEntry("getAuthorizationStatus", completion) else { return }
        repository.getAuthorizationStatus { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// The `async` form of ``getAuthorizationStatus(completion:)``.
    public func getAuthorizationStatus() async throws(NotificationDomainError) -> NotificationAuthorizationStatus {
        logger.debug("[getAuthorizationStatus async]")
        return try await awaitResult { getAuthorizationStatus(completion: $0) }
    }

    /// Whether the app may show notifications: the status is authorized or provisional
    /// (8.5.8; macOS has no ephemeral status).
    ///
    /// - Parameter completion: Called on the main queue.
    public func hasPermission(completion: @escaping @MainActor @Sendable (Result<Bool, NotificationDomainError>) -> Void) {
        logger.debug("[hasPermission]")
        getAuthorizationStatus { result in
            completion(result.map { $0 == .authorized || $0 == .provisional })
        }
    }

    /// The `async` form of ``hasPermission(completion:)``.
    public func hasPermission() async throws(NotificationDomainError) -> Bool {
        logger.debug("[hasPermission async]")
        return try await awaitResult { hasPermission(completion: $0) }
    }

    /// Opens the system Notification Settings page.
    ///
    /// - Parameter completion: Called on the main queue.
    public func openNotificationSettings(
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("[openNotificationSettings]")
        guard checkEntry("openNotificationSettings", completion) else { return }
        DispatchQueue.main.async {
            completion(NotificationSettingsOpener.open())
        }
    }

    // MARK: - Show / Update

    /// Displays a notification immediately or at the specified trigger time.
    ///
    /// The userInfo must not use the key `com.jonghyunkim.nativetoolkit`, which the library adds to
    /// its own notifications (``NotificationDomainError/invalidUserInfo``; since 2.0.0).
    ///
    /// - Parameters:
    ///   - content: Notification payload.
    ///   - trigger: When to fire. Use `.immediate` to show right away.
    ///   - completion: Called on the main queue.
    public func show(
        content: NotificationContent,
        trigger: NotificationTrigger = .immediate,
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("[show] id: \(content.id, privacy: .private), trigger: \(NotificationRepositoryImpl.triggerName(trigger), privacy: .public)")
        guard checkEntry("show", completion) else { return }
        dispatchUseCases.show(content: content, trigger: trigger) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// The `async` form of ``show(content:trigger:completion:)``.
    public func show(content: NotificationContent, trigger: NotificationTrigger = .immediate) async throws(NotificationDomainError) {
        logger.debug("[show async] id: \(content.id, privacy: .private)")
        try await awaitResult { show(content: content, trigger: trigger, completion: $0) }
    }

    /// Updates an existing pending notification.
    ///
    /// Adds a request with the identifier `content.id`, which replaces the pending and the
    /// delivered notification with that identifier. `identifier` is not used: pass the same value
    /// as `content.id`.
    ///
    /// - Parameters:
    ///   - identifier: Identifier of the notification to replace; the same value as `content.id`.
    ///   - content: New notification payload.
    ///   - trigger: New trigger.
    ///   - completion: Called on the main queue.
    public func update(
        identifier: String,
        content: NotificationContent,
        trigger: NotificationTrigger = .immediate,
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("[update] identifier: \(identifier, privacy: .private), id: \(content.id, privacy: .private), trigger: \(NotificationRepositoryImpl.triggerName(trigger), privacy: .public)")
        guard checkEntry("update", completion) else { return }
        dispatchUseCases.update(identifier: identifier, content: content, trigger: trigger) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// The `async` form of ``update(identifier:content:trigger:completion:)``.
    public func update(identifier: String, content: NotificationContent,
                       trigger: NotificationTrigger = .immediate) async throws(NotificationDomainError) {
        logger.debug("[update async] identifier: \(identifier, privacy: .private)")
        try await awaitResult { update(identifier: identifier, content: content, trigger: trigger, completion: $0) }
    }

    // MARK: - Schedule

    /// Schedules a future notification.
    ///
    /// - Parameters:
    ///   - content: Notification payload.
    ///   - trigger: When to fire. Must not be `.immediate`.
    ///   - completion: Called on the main queue.
    public func schedule(
        content: NotificationContent,
        trigger: NotificationTrigger,
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("[schedule] id: \(content.id, privacy: .private), trigger: \(NotificationRepositoryImpl.triggerName(trigger), privacy: .public)")
        guard checkEntry("schedule", completion) else { return }
        scheduleUseCases.schedule(content: content, trigger: trigger) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// The `async` form of ``schedule(content:trigger:completion:)``.
    public func schedule(content: NotificationContent, trigger: NotificationTrigger) async throws(NotificationDomainError) {
        logger.debug("[schedule async] id: \(content.id, privacy: .private)")
        try await awaitResult { schedule(content: content, trigger: trigger, completion: $0) }
    }

    /// Cancels the pending notification with the given identifier. Does nothing in a process
    /// without an app bundle.
    ///
    /// - Parameter identifier: The notification identifier to cancel.
    public func cancelScheduled(identifier: String) {
        logger.debug("[cancelScheduled] identifier: \(identifier, privacy: .private)")
        guard checkEntry("cancelScheduled") else { return }
        scheduleUseCases.cancelScheduled(identifier: identifier)
    }

    /// Cancels all pending notifications. Does nothing in a process without an app bundle.
    public func cancelAllScheduled() {
        logger.debug("[cancelAllScheduled]")
        guard checkEntry("cancelAllScheduled") else { return }
        scheduleUseCases.cancelAllScheduled()
    }

    /// Cancels the pending notification with the given identifier, then calls `completion`
    /// (since 2.0.0).
    ///
    /// ``cancelScheduled(identifier:)`` stays as it was; this form is disfavoured so that an
    /// unannotated reference to the name still means that one.
    ///
    /// - Parameters:
    ///   - identifier: The notification identifier to cancel.
    ///   - completion: Called once on the main queue after the system's removal call returned. It
    ///     tells the order of the calls, not that the system has applied the removal. In a process
    ///     without an app bundle nothing is done and it gets
    ///     ``NotificationDomainError/unavailableInProcess``.
    @_disfavoredOverload
    public func cancelScheduled(identifier: String,
                                completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void) {
        logger.debug("[cancelScheduled] identifier: \(identifier, privacy: .private), completion: yes")
        runRemoval("cancelScheduled", completion) { scheduleUseCases.cancelScheduled(identifier: identifier) }
    }

    /// Cancels all pending notifications, then calls `completion` (since 2.0.0).
    ///
    /// - Parameter completion: As for ``cancelScheduled(identifier:completion:)``.
    @_disfavoredOverload
    public func cancelAllScheduled(completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void) {
        logger.debug("[cancelAllScheduled] completion: yes")
        runRemoval("cancelAllScheduled", completion) { scheduleUseCases.cancelAllScheduled() }
    }

    /// A removal with a completion (MP2-10): the entry checks, the system's synchronous call, and
    /// the completion once on the main queue after that call returned.
    private func runRemoval(_ operation: StaticString,
                            _ completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void,
                            _ remove: () -> Void) {
        logger.debug("[runRemoval] operation: \(operation, privacy: .public)")
        guard checkEntry(operation, completion) else { return }
        remove()
        DispatchQueue.main.async { completion(.success(())) }
    }

    /// Returns all pending (scheduled) notifications.
    ///
    /// - Parameter completion: Called on the main queue.
    public func getScheduled(
        completion: @escaping @MainActor @Sendable (Result<[ScheduledNotification], NotificationDomainError>) -> Void
    ) {
        logger.debug("[getScheduled]")
        guard checkEntry("getScheduled", completion) else { return }
        scheduleUseCases.getScheduled { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// The `async` form of ``getScheduled(completion:)``.
    public func getScheduled() async throws(NotificationDomainError) -> [ScheduledNotification] {
        logger.debug("[getScheduled async]")
        return try await awaitResult { getScheduled(completion: $0) }
    }

    // MARK: - Delivered

    /// Returns all delivered (already shown) notifications.
    ///
    /// - Parameter completion: Called on the main queue.
    public func getDelivered(
        completion: @escaping @MainActor @Sendable (Result<[ActiveNotification], NotificationDomainError>) -> Void
    ) {
        logger.debug("[getDelivered]")
        guard checkEntry("getDelivered", completion) else { return }
        queryUseCases.getDelivered { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// The `async` form of ``getDelivered(completion:)``.
    public func getDelivered() async throws(NotificationDomainError) -> [ActiveNotification] {
        logger.debug("[getDelivered async]")
        return try await awaitResult { getDelivered(completion: $0) }
    }

    /// Removes a delivered notification by identifier. Does nothing in a process without an app
    /// bundle.
    ///
    /// - Parameter identifier: The notification identifier.
    public func removeDelivered(identifier: String) {
        logger.debug("[removeDelivered] identifier: \(identifier, privacy: .private)")
        guard checkEntry("removeDelivered") else { return }
        queryUseCases.removeDelivered(identifier: identifier)
    }

    /// Removes all delivered notifications. Does nothing in a process without an app bundle.
    public func removeAllDelivered() {
        logger.debug("[removeAllDelivered]")
        guard checkEntry("removeAllDelivered") else { return }
        queryUseCases.removeAllDelivered()
    }

    /// Removes a delivered notification by identifier, then calls `completion` (since 2.0.0).
    ///
    /// - Parameters:
    ///   - identifier: The notification identifier.
    ///   - completion: As for ``cancelScheduled(identifier:completion:)``.
    @_disfavoredOverload
    public func removeDelivered(identifier: String,
                                completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void) {
        logger.debug("[removeDelivered] identifier: \(identifier, privacy: .private), completion: yes")
        runRemoval("removeDelivered", completion) { queryUseCases.removeDelivered(identifier: identifier) }
    }

    /// Removes all delivered notifications, then calls `completion` (since 2.0.0).
    ///
    /// - Parameter completion: As for ``cancelScheduled(identifier:completion:)``.
    @_disfavoredOverload
    public func removeAllDelivered(completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void) {
        logger.debug("[removeAllDelivered] completion: yes")
        runRemoval("removeAllDelivered", completion) { queryUseCases.removeAllDelivered() }
    }

    // MARK: - Category (SW-22)

    /// Registers a notification category, replacing a registered one with the same identifier.
    ///
    /// Since 2.0.0 the other categories stay (the host's and those registered before this run):
    /// the library reads the current categories, changes only this one, writes them back and reads
    /// them again; then the completion is called. Changes are applied in the order they were made.
    /// When the read-back never shows the change, the completion fails with
    /// ``NotificationDomainError/invalidCategory(reason:)``, for which
    /// ``NotificationDomainError/isCategoryNotReadBack`` is `true`: the change was written and may
    /// still take effect.
    ///
    /// - Parameters:
    ///   - category: The category to register (an identifier of 1 to 64 characters).
    ///   - completion: Called on the main queue: after the change was written and read back, or at
    ///     once when the call is refused before that (an invalid identifier, or a call the entry
    ///     checks refuse).
    public func registerCategory(
        _ category: NotificationCategory,
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("[registerCategory] id: \(category.id, privacy: .private), actions: \(category.actions.count, privacy: .public)")
        guard checkEntry("registerCategory", completion) else { return }
        guard !category.id.isEmpty, category.id.count <= 64 else {
            DispatchQueue.main.async { completion(.failure(.invalidCategory(reason: "id must be 1-64 characters"))) }
            return
        }
        categoryQueue.enqueue(.register(category)) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// The `async` form of ``registerCategory(_:completion:)``.
    public func registerCategory(_ category: NotificationCategory) async throws(NotificationDomainError) {
        logger.debug("[registerCategory async] id: \(category.id, privacy: .private)")
        try await awaitResult { registerCategory(category, completion: $0) }
    }

    /// Removes a registered category by identifier; the other categories stay.
    ///
    /// Written and read back as in ``registerCategory(_:completion:)``: when the read-back still
    /// shows the category, the completion fails with ``NotificationDomainError/isCategoryNotReadBack``
    /// `true`, and the removal may still take effect.
    ///
    /// - Parameters:
    ///   - identifier: The category identifier to remove.
    ///   - completion: Called on the main queue: after the change was written and read back, or at
    ///     once when the call is refused before that (an invalid identifier, or a call the entry
    ///     checks refuse).
    public func removeCategory(
        identifier: String,
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("[removeCategory] identifier: \(identifier, privacy: .private)")
        guard checkEntry("removeCategory", completion) else { return }
        guard !identifier.isEmpty else {
            DispatchQueue.main.async { completion(.failure(.invalidCategory(reason: "identifier must not be empty"))) }
            return
        }
        categoryQueue.enqueue(.remove(identifier: identifier)) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// The `async` form of ``removeCategory(identifier:completion:)``.
    public func removeCategory(identifier: String) async throws(NotificationDomainError) {
        logger.debug("[removeCategory async] identifier: \(identifier, privacy: .private)")
        try await awaitResult { removeCategory(identifier: identifier, completion: $0) }
    }

    // MARK: - Action Handlers

    /// Sets the handler called when the user taps a notification action button.
    ///
    /// - Parameter handler: Receives `(notificationId, actionId, userInfoJson)` on the main queue.
    /// - Important: Deprecated since 2.0.0: use ``events``.
    @available(*, deprecated, message: "Use events.add(_:) (NotificationEvent.response).")
    public func setActionReceivedHandler(_ handler: @escaping @MainActor @Sendable (String, String, String) -> Void) {
        logger.debug("setActionReceivedHandler called")
        onActionReceived = handler
    }

    /// Sets the handler called when the user submits text in a text-input action.
    ///
    /// - Parameter handler: Receives `(notificationId, actionId, userText, userInfoJson)` on the main queue.
    /// - Important: Deprecated since 2.0.0: use ``events``.
    @available(*, deprecated, message: "Use events.add(_:) (NotificationEvent.response with userText).")
    public func setTextInputActionReceivedHandler(_ handler: @escaping @MainActor @Sendable (String, String, String, String) -> Void) {
        logger.debug("setTextInputActionReceivedHandler called")
        onTextInputActionReceived = handler
    }

    // MARK: - Badge

    /// Sets the application badge count.
    ///
    /// - Parameters:
    ///   - count: Badge count. Use `0` to clear.
    ///   - completion: Called on the main queue.
    public func setBadgeCount(
        _ count: Int,
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("[setBadgeCount] count: \(count, privacy: .public)")
        guard checkEntry("setBadgeCount", completion) else { return }
        badgeUseCases.setBadgeCount(count) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// The `async` form of ``setBadgeCount(_:completion:)``.
    public func setBadgeCount(_ count: Int) async throws(NotificationDomainError) {
        logger.debug("[setBadgeCount async] count: \(count, privacy: .public)")
        try await awaitResult { setBadgeCount(count, completion: $0) }
    }
}
