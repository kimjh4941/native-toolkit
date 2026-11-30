//
//  NotificationRepositoryImpl.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import AppKit
import os
import UserNotifications

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationRepositoryImpl")

/// Concrete implementation of `NotificationRepository` backed by `UNUserNotificationCenter`.
///
/// All domain ↔ platform-type conversions are concentrated here so that higher
/// layers (Application, Domain) remain free of UserNotifications imports.
///
/// - Important: Public for source compatibility; `MacNotificationManager` is the entry point
///   (Swift design SW-21; to be removed after 2.x).
/// - Note: Requires macOS 15+. All completions are called on an unspecified internal queue.
///   `MacNotificationManager` is responsible for dispatching to the main queue before
///   surfacing results to callers.
///
/// ## Threading
/// The class is `Sendable` and can be used from any thread. It does not store the notification
/// center: each operation reads it (`UNUserNotificationCenter.current()`) when it runs, so creating
/// the repository never touches the notification center (SW-25; in a process without an app
/// bundle, `current()` stops the process). Every operation checks the app bundle right before it
/// takes the center (``NotificationProcess``): without one, an operation with a completion fails
/// with ``NotificationDomainError/unavailableInProcess`` (asynchronously, on a background queue,
/// as the center's own completions) and the others do nothing, also when the
/// repository is used directly or through the deprecated use cases and permission helper (stage 1b
/// review v1, Codex A-2).
public final class NotificationRepositoryImpl: NotificationRepository {

    /// Returns the center for this process (`UNUserNotificationCenter.current()`; tests pass
    /// their own to see that it is not read).
    private let centerProvider: @Sendable () -> UNUserNotificationCenter
    /// Whether the process may touch the center (``NotificationProcess/hasAppBundle()``; tests pass
    /// their own).
    private let hasAppBundle: @Sendable () -> Bool

    /// The center, or `nil` without an app bundle (the center is then not taken).
    private func takeCenter(_ operation: String) -> UNUserNotificationCenter? {
        guard hasAppBundle() else {
            logger.error("[takeCenter] operation: \(operation, privacy: .public): the process has no app bundle; the center is not touched")
            return nil
        }
        return centerProvider()
    }

    /// Creates the repository without touching the notification center.
    public init() {
        logger.debug("[init]")
        self.centerProvider = { .current() }
        self.hasAppBundle = { NotificationProcess.hasAppBundle() }
    }

    /// Creates the repository with the function that returns the center and the app-bundle check
    /// (tests).
    init(centerProvider: @escaping @Sendable () -> UNUserNotificationCenter,
         hasAppBundle: @escaping @Sendable () -> Bool = { NotificationProcess.hasAppBundle() }) {
        logger.debug("[init] centerProvider: provided, hasAppBundle: provided")
        self.centerProvider = centerProvider
        self.hasAppBundle = hasAppBundle
    }

    /// Creates the repository. `center` is not used: every operation reads the center itself.
    /// - Parameter center: Ignored.
    @available(*, deprecated, message: "The center is not used; call init().")
    public convenience init(center: UNUserNotificationCenter) {
        self.init()
    }

    // MARK: - Permission

    public func requestAuthorization(
        options: UNAuthorizationOptions,
        completion: @escaping @Sendable (Result<Bool, NotificationDomainError>) -> Void
    ) {
        logger.debug("[requestAuthorization] options: \(options.rawValue, privacy: .public)")
        guard let center = takeCenter("requestAuthorization") else {
            // Asynchronous, as the center's own completions (stage 1b review v2, Claude C-3).
            DispatchQueue.global().async { completion(.failure(.unavailableInProcess)) }
            return
        }
        center.requestAuthorization(options: options) { granted, error in
            completion(Self.requestResult(granted: granted, error: error))
        }
    }

    /// The system's answer to `requestAuthorization` in the 1.x meaning (K-9), which every path of the repository
    /// returns: an error first (`permissionRequestFailed`; the system reports a denial as `granted == false` with
    /// `UNError.notificationsNotAllowed`, which 1.x returned as this failure too), then `false` as `permissionDenied`,
    /// then `true`. The new request of ``MacNotificationManager`` reads the denial out of it (SW-26).
    static func requestResult(granted: Bool, error: (any Error)?) -> Result<Bool, NotificationDomainError> {
        logger.debug("[requestResult] granted: \(granted, privacy: .public), error: \(error != nil, privacy: .public)")
        if let error {
            let detail = FailureDetail(systemError: error)
            logger.error("[requestAuthorization] failed: \(detail.domain, privacy: .public) \(detail.code, privacy: .public)")
            return .failure(.permissionRequestFailed(underlying: detail))
        } else if !granted {
            logger.info("[requestAuthorization] denied")
            return .failure(.permissionDenied)
        } else {
            logger.debug("[requestAuthorization] granted")
            return .success(granted)
        }
    }

    public func getAuthorizationStatus(
        completion: @escaping @Sendable (Result<NotificationAuthorizationStatus, NotificationDomainError>) -> Void
    ) {
        logger.debug("[getAuthorizationStatus]")
        guard let center = takeCenter("getAuthorizationStatus") else {
            // Asynchronous, as the center's own completions (stage 1b review v2, Claude C-3).
            DispatchQueue.global().async { completion(.failure(.unavailableInProcess)) }
            return
        }
        center.getNotificationSettings { settings in
            let status = Self.mapAuthorizationStatus(settings.authorizationStatus)
            logger.debug("[getAuthorizationStatus] status: \(String(describing: status), privacy: .public)")
            completion(.success(status))
        }
    }

    // MARK: - Add / Remove

    public func add(
        content: NotificationContent,
        trigger: NotificationTrigger,
        completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("[add] id: \(content.id, privacy: .private), trigger: \(Self.triggerName(trigger), privacy: .public), userInfoKeys: \(content.userInfo?.count ?? 0, privacy: .public)")
        // The library's own key is reserved (Swift design 8.3.3, 8.5.3).
        if content.userInfo?[NotificationMarker.key] != nil {
            logger.error("[add] the userInfo uses the reserved key")
            completion(.failure(.invalidUserInfo))
            return
        }
        let requestResult = Self.makeRequest(content: content, trigger: trigger)
        switch requestResult {
        case .failure(let e):
            completion(.failure(e))
        case .success(let request):
            guard let center = takeCenter("add") else {
                DispatchQueue.global().async { completion(.failure(.unavailableInProcess)) }
                return
            }
            center.add(request) { error in
                if let error {
                    let detail = FailureDetail(systemError: error)
                    logger.error("[add] failed: \(detail.domain, privacy: .public) \(detail.code, privacy: .public)")
                    completion(.failure(.addFailed(underlying: detail)))
                } else {
                    logger.debug("[add] added")
                    completion(.success(()))
                }
            }
        }
    }

    public func removePending(identifiers: [String]) {
        logger.debug("[removePending] identifiers: \(identifiers.count, privacy: .public)")
        takeCenter("removePending")?.removePendingNotificationRequests(withIdentifiers: identifiers)
    }

    public func removeAllPending() {
        logger.debug("[removeAllPending]")
        takeCenter("removeAllPending")?.removeAllPendingNotificationRequests()
    }

    public func removeDelivered(identifiers: [String]) {
        logger.debug("[removeDelivered] identifiers: \(identifiers.count, privacy: .public)")
        takeCenter("removeDelivered")?.removeDeliveredNotifications(withIdentifiers: identifiers)
    }

    public func removeAllDelivered() {
        logger.debug("[removeAllDelivered]")
        takeCenter("removeAllDelivered")?.removeAllDeliveredNotifications()
    }

    // MARK: - Query

    public func getScheduled(
        completion: @escaping @Sendable (Result<[ScheduledNotification], NotificationDomainError>) -> Void
    ) {
        logger.debug("[getScheduled]")
        guard let center = takeCenter("getScheduled") else {
            // Asynchronous, as the center's own completions (stage 1b review v2, Claude C-3).
            DispatchQueue.global().async { completion(.failure(.unavailableInProcess)) }
            return
        }
        center.getPendingNotificationRequests { requests in
            let scheduled = requests.map { Self.mapScheduledNotification($0) }
            logger.debug("[getScheduled] count: \(scheduled.count, privacy: .public)")
            completion(.success(scheduled))
        }
    }

    public func getDelivered(
        completion: @escaping @Sendable (Result<[ActiveNotification], NotificationDomainError>) -> Void
    ) {
        logger.debug("[getDelivered]")
        guard let center = takeCenter("getDelivered") else {
            // Asynchronous, as the center's own completions (stage 1b review v2, Claude C-3).
            DispatchQueue.global().async { completion(.failure(.unavailableInProcess)) }
            return
        }
        center.getDeliveredNotifications { notifications in
            let active = notifications.map { Self.mapActiveNotification($0) }
            logger.debug("[getDelivered] count: \(active.count, privacy: .public)")
            completion(.success(active))
        }
    }

    // MARK: - Category

    /// Replaces the whole set of categories (the 1.x behavior). `MacNotificationManager` does not
    /// use it: it changes one category at a time through ``NotificationCategoryQueue`` (SW-22).
    public func setCategories(_ categories: [NotificationCategory]) {
        logger.debug("[setCategories] count: \(categories.count, privacy: .public)")
        let unCategories = Set(categories.map { NotificationCategoryQueue.makeUNCategory(from: $0) })
        takeCenter("setCategories")?.setNotificationCategories(unCategories)
    }

    /// The categories of the center, for ``NotificationCategoryQueue``.
    var categoryCenter: any NotificationCategoryCenter {
        ProvidedNotificationCategoryCenter(hasAppBundle: hasAppBundle, provider: centerProvider)
    }

    // MARK: - Badge

    public func setBadgeCount(
        _ count: Int,
        completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void
    ) {
        logger.debug("[setBadgeCount] count: \(count, privacy: .public)")
        guard let center = takeCenter("setBadgeCount") else {
            // Asynchronous, as the center's own completions (stage 1b review v2, Claude C-3).
            DispatchQueue.global().async { completion(.failure(.unavailableInProcess)) }
            return
        }
        center.setBadgeCount(count) { error in
            if let error {
                let detail = FailureDetail(systemError: error)
                logger.error("[setBadgeCount] failed: \(detail.domain, privacy: .public) \(detail.code, privacy: .public)")
                completion(.failure(.setBadgeFailed(underlying: detail)))
            } else {
                logger.debug("[setBadgeCount] set")
                completion(.success(()))
            }
        }
    }

    /// The case of a trigger, for the log (never its dates).
    static func triggerName(_ trigger: NotificationTrigger) -> String {
        switch trigger {
        case .immediate: return "immediate"
        case .timeInterval: return "timeInterval"
        case .calendar: return "calendar"
        }
    }

    // MARK: - Private: Domain → Platform

    private static func makeRequest(
        content: NotificationContent,
        trigger: NotificationTrigger
    ) -> Result<UNNotificationRequest, NotificationDomainError> {
        let triggerResult = makeUNTrigger(from: trigger)
        switch triggerResult {
        case .failure(let e): return .failure(e)
        case .success(let unTrigger):
            let unContent = UNMutableNotificationContent()
            unContent.title = content.title
            if let body = content.body { unContent.body = body }
            if let subtitle = content.subtitle { unContent.subtitle = subtitle }
            if let categoryIdentifier = content.categoryIdentifier { unContent.categoryIdentifier = categoryIdentifier }
            if let badge = content.badge { unContent.badge = NSNumber(value: badge) }
            // The library's marker on every request it adds (Swift design 8.3.3).
            unContent.userInfo = NotificationMarker.attaching(to: content.userInfo)
            let request = UNNotificationRequest(
                identifier: content.id,
                content: unContent,
                trigger: unTrigger
            )
            return .success(request)
        }
    }

    private static func makeUNTrigger(
        from trigger: NotificationTrigger
    ) -> Result<UNNotificationTrigger?, NotificationDomainError> {
        // A trigger the system raises an exception for is never made (MP2-21): checked here, so
        // that every path to `add` (the manager, the deprecated use cases, the repository) has it.
        guard trigger.isValid else {
            logger.error("[makeUNTrigger] trigger: \(triggerName(trigger), privacy: .public) is not valid")
            return .failure(.invalidTrigger(reason: "timeInterval must be above 0, and at least 60 seconds when repeating"))
        }
        switch trigger {
        case .immediate:
            return .success(nil)
        case .timeInterval(let seconds, let repeats):
            return .success(UNTimeIntervalNotificationTrigger(timeInterval: seconds, repeats: repeats))
        case .calendar(let components, let repeats):
            return .success(UNCalendarNotificationTrigger(dateMatching: components, repeats: repeats))
        }
    }

    // MARK: - Private: Platform → Domain

    private static func mapAuthorizationStatus(_ status: UNAuthorizationStatus) -> NotificationAuthorizationStatus {
        switch status {
        case .notDetermined:  return .notDetermined
        case .denied:         return .denied
        case .authorized:     return .authorized
        case .provisional:    return .provisional
        case .ephemeral:      return .authorized
        @unknown default:     return .unsupported
        }
    }

    private static func mapScheduledNotification(_ request: UNNotificationRequest) -> ScheduledNotification {
        ScheduledNotification(
            identifier: request.identifier,
            title: request.content.title,
            body: request.content.body.isEmpty ? nil : request.content.body,
            trigger: mapNotificationTrigger(request.trigger)
        )
    }

    private static func mapActiveNotification(_ notification: UNNotification) -> ActiveNotification {
        ActiveNotification(
            identifier: notification.request.identifier,
            title: notification.request.content.title,
            body: notification.request.content.body.isEmpty ? nil : notification.request.content.body,
            date: notification.date
        )
    }

    private static func mapNotificationTrigger(_ trigger: UNNotificationTrigger?) -> NotificationTrigger? {
        switch trigger {
        case let t as UNTimeIntervalNotificationTrigger:
            return .timeInterval(seconds: t.timeInterval, repeats: t.repeats)
        case let t as UNCalendarNotificationTrigger:
            return .calendar(dateComponents: t.dateComponents, repeats: t.repeats)
        default:
            return nil
        }
    }
}
