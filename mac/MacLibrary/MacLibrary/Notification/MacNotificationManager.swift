//
//  MacNotificationManager.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import Synchronization
import UserNotifications

/// Facade for all macOS local notification operations.
///
/// `MacNotificationManager` is the **sole owner** of `UNUserNotificationCenterDelegate`.
/// No other layer should set the delegate on `UNUserNotificationCenter`.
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
/// MacNotificationManager.shared.setup()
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

    private let actionHandlers = Mutex<ActionHandlers>(ActionHandlers())

    /// The two action handlers, kept together under one lock.
    private struct ActionHandlers: Sendable {
        var onAction: (@MainActor @Sendable (String, String, String) -> Void)?
        var onTextInputAction: (@MainActor @Sendable (String, String, String, String) -> Void)?
    }

    /// Called on the main queue when a notification action is received (button tap).
    /// Signature: `(notificationId: String, actionId: String, userInfoJson: String)`
    public var onActionReceived: (@MainActor @Sendable (String, String, String) -> Void)? {
        get { actionHandlers.withLock { $0.onAction } }
        set { actionHandlers.withLock { $0.onAction = newValue } }
    }

    /// Called on the main queue when a text-input notification action is received.
    /// Signature: `(notificationId: String, actionId: String, userText: String, userInfoJson: String)`
    public var onTextInputActionReceived: (@MainActor @Sendable (String, String, String, String) -> Void)? {
        get { actionHandlers.withLock { $0.onTextInputAction } }
        set { actionHandlers.withLock { $0.onTextInputAction = newValue } }
    }

    private static let minimumOS = "macOS 15.0"

    // MARK: - Init

    private override init() {
        Log.d("MacNotificationManager", "init")
        let repo = NotificationRepositoryImpl()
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
        self.permissionHelper = NotificationPermissionHelper(repository: repository)
        self.dispatchUseCases = NotificationDispatchUseCases(repository: repository)
        self.scheduleUseCases = NotificationScheduleUseCases(repository: repository)
        self.queryUseCases = NotificationQueryUseCases(repository: repository)
        self.categoryUseCases = NotificationCategoryUseCases(repository: repository)
        self.badgeUseCases = NotificationBadgeUseCases(repository: repository)
        super.init()
    }

    // MARK: - Setup

    /// Registers this manager as the `UNUserNotificationCenter` delegate.
    ///
    /// Call once at application startup before using any notification API.
    public func setup() {
        Log.d(TAG, "setup called")
        UNUserNotificationCenter.current().delegate = self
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
    public func setActionReceivedHandler(_ handler: @escaping @MainActor @Sendable (String, String, String) -> Void) {
        Log.d(TAG, "setActionReceivedHandler called")
        onActionReceived = handler
    }

    /// Sets the handler called when the user submits text in a text-input action.
    ///
    /// - Parameter handler: Receives `(notificationId, actionId, userText, userInfoJson)` on the main queue.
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

// MARK: - UNUserNotificationCenterDelegate

extension MacNotificationManager: UNUserNotificationCenterDelegate {

    /// Determines presentation options for notifications that arrive while the app is in the foreground.
    public func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        willPresent notification: UNNotification,
        withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void
    ) {
        Log.d(TAG, "willPresent called for id: \(notification.request.identifier)")
        completionHandler([.list, .banner, .sound, .badge])
    }

    /// Handles the user's response to a delivered notification (action taps, text input).
    public func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        didReceive response: UNNotificationResponse,
        withCompletionHandler completionHandler: @escaping () -> Void
    ) {
        Log.d(TAG, "didReceive called for id: \(response.notification.request.identifier), action: \(response.actionIdentifier)")
        defer { completionHandler() }
        let notificationId = response.notification.request.identifier
        let actionId = response.actionIdentifier
        let rawUserInfo = response.notification.request.content.userInfo
        let userInfoJson = (try? JSONSerialization.data(withJSONObject: rawUserInfo))
            .flatMap { String(data: $0, encoding: .utf8) } ?? "{}"
        if let textResponse = response as? UNTextInputNotificationResponse {
            let userText = textResponse.userText
            DispatchQueue.main.async { [weak self] in
                self?.onTextInputActionReceived?(notificationId, actionId, userText, userInfoJson)
            }
        } else {
            DispatchQueue.main.async { [weak self] in
                self?.onActionReceived?(notificationId, actionId, userInfoJson)
            }
        }
    }
}
