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

    private let TAG = "MacNotificationManager"

    /// Shared singleton instance.
    public static let shared = MacNotificationManager()

    private let permissionHelper: NotificationPermissionHelper
    private let dispatchUseCases: NotificationDispatchUseCases
    private let scheduleUseCases: NotificationScheduleUseCases
    private let queryUseCases: NotificationQueryUseCases
    private let categoryUseCases: NotificationCategoryUseCases
    private let badgeUseCases: NotificationBadgeUseCases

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

    private override init() {
        Log.d("MacNotificationManager", "init")
        let repo = NotificationRepositoryImpl()
        let sink = LibraryNotificationEventSink()
        let installer = NotificationDelegateInstaller(sink: sink)
        sink.bind(isDelegateInstalled: { installer.isInstalled })
        self.eventSink = sink
        self.delegateInstaller = installer
        self.permissionHelper = NotificationPermissionHelper(repository: repo)
        self.dispatchUseCases = NotificationDispatchUseCases(repository: repo)
        self.scheduleUseCases = NotificationScheduleUseCases(repository: repo)
        self.queryUseCases = NotificationQueryUseCases(repository: repo)
        self.categoryUseCases = NotificationCategoryUseCases(repository: repo)
        self.badgeUseCases = NotificationBadgeUseCases(repository: repo)
        super.init()
    }

    /// Initializer for dependency injection (testing).
    internal init(repository: NotificationRepository) {
        Log.d("MacNotificationManager", "init(repository:)")
        let sink = LibraryNotificationEventSink()
        let installer = NotificationDelegateInstaller(sink: sink)
        sink.bind(isDelegateInstalled: { installer.isInstalled })
        self.eventSink = sink
        self.delegateInstaller = installer
        self.permissionHelper = NotificationPermissionHelper(repository: repository)
        self.dispatchUseCases = NotificationDispatchUseCases(repository: repository)
        self.scheduleUseCases = NotificationScheduleUseCases(repository: repository)
        self.queryUseCases = NotificationQueryUseCases(repository: repository)
        self.categoryUseCases = NotificationCategoryUseCases(repository: repository)
        self.badgeUseCases = NotificationBadgeUseCases(repository: repository)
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
        guard Bundle.main.bundleIdentifier != nil else {
            logger.error("[installDelegate] the process has no app bundle; notifications are unavailable")
            return .unavailable
        }
        let result = delegateInstaller.install(on: { UNUserNotificationCenter.current() },
                                               launchFinished: NotificationDelegateInstaller.isFinishedLaunching())
        logger.debug("[installDelegate] result: \(String(describing: result), privacy: .public)")
        return result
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

    // MARK: - OS Guard

    @discardableResult
    private func guardOS<T>(
        _ completion: @escaping @MainActor @Sendable (Result<T, NotificationDomainError>) -> Void
    ) -> Bool {
        if #available(macOS 15.0, *) { return true }
        Log.e(TAG, "unsupportedOS")
        DispatchQueue.main.async {
            completion(.failure(.unsupportedOS(minimum: Self.minimumOS)))
        }
        return false
    }

    // MARK: - Permission

    /// Requests notification authorization from the user.
    ///
    /// - Parameters:
    ///   - options: Desired authorization options. Defaults to alert, sound, and badge.
    ///   - completion: Called on the main queue.
    public func requestPermission(
        options: UNAuthorizationOptions = [.alert, .sound, .badge],
        completion: @escaping @MainActor @Sendable (Result<Bool, NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "requestPermission called with options: \(options.rawValue)")
        guard guardOS(completion) else { return }
        permissionHelper.requestPermission(options: options, completion: completion)
    }

    /// Returns the current notification authorization status.
    ///
    /// - Parameter completion: Called on the main queue.
    public func getAuthorizationStatus(
        completion: @escaping @MainActor @Sendable (Result<NotificationAuthorizationStatus, NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "getAuthorizationStatus called")
        guard guardOS(completion) else { return }
        permissionHelper.getAuthorizationStatus(completion: completion)
    }

    /// Opens the system Notification Settings page.
    ///
    /// - Parameter completion: Called on the main queue.
    public func openNotificationSettings(
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "openNotificationSettings called")
        guard guardOS(completion) else { return }
        permissionHelper.openNotificationSettings(completion: completion)
    }

    // MARK: - Show / Update

    /// Displays a notification immediately or at the specified trigger time.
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
        Log.d(TAG, "show called with id: \(content.id), trigger: \(trigger)")
        guard guardOS(completion) else { return }
        dispatchUseCases.show(content: content, trigger: trigger) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// Updates an existing pending notification.
    ///
    /// - Parameters:
    ///   - identifier: Identifier of the notification to replace.
    ///   - content: New notification payload.
    ///   - trigger: New trigger.
    ///   - completion: Called on the main queue.
    public func update(
        identifier: String,
        content: NotificationContent,
        trigger: NotificationTrigger = .immediate,
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "update called with identifier: \(identifier), content.id: \(content.id), trigger: \(trigger)")
        guard guardOS(completion) else { return }
        dispatchUseCases.update(identifier: identifier, content: content, trigger: trigger) { result in
            DispatchQueue.main.async { completion(result) }
        }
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
        Log.d(TAG, "schedule called with id: \(content.id), trigger: \(trigger)")
        guard guardOS(completion) else { return }
        scheduleUseCases.schedule(content: content, trigger: trigger) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// Cancels the pending notification with the given identifier.
    ///
    /// - Parameter identifier: The notification identifier to cancel.
    public func cancelScheduled(identifier: String) {
        Log.d(TAG, "cancelScheduled called with identifier: \(identifier)")
        scheduleUseCases.cancelScheduled(identifier: identifier)
    }

    /// Cancels all pending notifications.
    public func cancelAllScheduled() {
        Log.d(TAG, "cancelAllScheduled called")
        scheduleUseCases.cancelAllScheduled()
    }

    /// Returns all pending (scheduled) notifications.
    ///
    /// - Parameter completion: Called on the main queue.
    public func getScheduled(
        completion: @escaping @MainActor @Sendable (Result<[ScheduledNotification], NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "getScheduled called")
        guard guardOS(completion) else { return }
        scheduleUseCases.getScheduled { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    // MARK: - Delivered

    /// Returns all delivered (already shown) notifications.
    ///
    /// - Parameter completion: Called on the main queue.
    public func getDelivered(
        completion: @escaping @MainActor @Sendable (Result<[ActiveNotification], NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "getDelivered called")
        guard guardOS(completion) else { return }
        queryUseCases.getDelivered { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// Removes a delivered notification by identifier.
    ///
    /// - Parameter identifier: The notification identifier.
    public func removeDelivered(identifier: String) {
        Log.d(TAG, "removeDelivered called with identifier: \(identifier)")
        queryUseCases.removeDelivered(identifier: identifier)
    }

    /// Removes all delivered notifications.
    public func removeAllDelivered() {
        Log.d(TAG, "removeAllDelivered called")
        queryUseCases.removeAllDelivered()
    }

    // MARK: - Category

    /// Registers a notification category (overwrites existing with the same id).
    ///
    /// - Parameters:
    ///   - category: The category to register.
    ///   - completion: Called on the main queue.
    public func registerCategory(
        _ category: NotificationCategory,
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "registerCategory called with id: \(category.id)")
        categoryUseCases.registerCategory(category) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    /// Removes a registered category by identifier.
    ///
    /// - Parameters:
    ///   - identifier: The category identifier to remove.
    ///   - completion: Called on the main queue.
    public func removeCategory(
        identifier: String,
        completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        Log.d(TAG, "removeCategory called with identifier: \(identifier)")
        categoryUseCases.removeCategory(identifier: identifier) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }

    // MARK: - Action Handlers

    /// Sets the handler called when the user taps a notification action button.
    ///
    /// - Parameter handler: Receives `(notificationId, actionId, userInfoJson)` on the main queue.
    /// - Important: Deprecated since 2.0.0: use ``events``.
    @available(*, deprecated, message: "Use events.add(_:) (NotificationEvent.response).")
    public func setActionReceivedHandler(_ handler: @escaping @MainActor @Sendable (String, String, String) -> Void) {
        Log.d(TAG, "setActionReceivedHandler called")
        onActionReceived = handler
    }

    /// Sets the handler called when the user submits text in a text-input action.
    ///
    /// - Parameter handler: Receives `(notificationId, actionId, userText, userInfoJson)` on the main queue.
    /// - Important: Deprecated since 2.0.0: use ``events``.
    @available(*, deprecated, message: "Use events.add(_:) (NotificationEvent.response with userText).")
    public func setTextInputActionReceivedHandler(_ handler: @escaping @MainActor @Sendable (String, String, String, String) -> Void) {
        Log.d(TAG, "setTextInputActionReceivedHandler called")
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
        Log.d(TAG, "setBadgeCount called with count: \(count)")
        guard guardOS(completion) else { return }
        badgeUseCases.setBadgeCount(count) { result in
            DispatchQueue.main.async { completion(result) }
        }
    }
}
