//
//  NotificationDelegateProxy.swift
//  MacLibrary
//

import Foundation
import os
import Synchronization
import UserNotifications

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationDelegateProxy")

/// The library's `UNUserNotificationCenterDelegate` (part 1, 5.12; Swift design 8.3; the iOS
/// library's proxy without UIKit).
///
/// It implements the three methods always, turns each `UNNotification` into the small values of
/// ``NotificationDelegateRouter`` and lets the router decide; when the previous delegate
/// implements the method (`responds(to:)`, checked on every call), the router gets a closure that
/// calls it. The previous delegate is held weakly, like `UNUserNotificationCenter.delegate`; when
/// it is gone it is as if there were none.
///
/// It also watches `UNUserNotificationCenter.delegate` with key-value observing and logs a warning
/// when another object replaces it; its own assignment is not a replacement. It does not install
/// itself again: calling `MacNotificationManager.installDelegate()` again does. And it receives
/// `NSApplication.didBecomeActiveNotification` for the launch response (SW-18).
///
/// ## Threading
/// The system documents no thread for the delegate methods, so nothing here assumes one: the
/// class and its methods are nonisolated, and the state is behind `Mutex`es that are never held
/// while outside code runs. There is no `isolated deinit` (Swift design 6.2), and no `deinit`
/// work: the library's proxy is never freed.
final class NotificationDelegateProxy: NSObject, UNUserNotificationCenterDelegate, Sendable {
    static let willPresentSelector = #selector(UNUserNotificationCenterDelegate.userNotificationCenter(_:willPresent:withCompletionHandler:))
    static let didReceiveSelector = #selector(UNUserNotificationCenterDelegate.userNotificationCenter(_:didReceive:withCompletionHandler:))
    static let openSettingsSelector = #selector(UNUserNotificationCenterDelegate.userNotificationCenter(_:openSettingsFor:))

    /// The key path watched on the center.
    static let delegateKeyPath = "delegate"

    /// The options the library presents its own notifications with in the foreground (as before
    /// 2.0.0, when the manager was the delegate).
    static let libraryPresentationOptions: UNNotificationPresentationOptions = [.list, .banner, .sound, .badge]

    let router: NotificationDelegateRouter
    /// The holder of the previous delegate, replaced on every install.
    private let previous = Mutex(WeakNotificationDelegate(nil))
    private let replacements = Atomic<Int>(0)

    init(router: NotificationDelegateRouter) {
        logger.debug("[init] router: provided")
        self.router = router
        super.init()
    }

    // MARK: Previous delegate

    /// The previous delegate, or `nil` when there is none or it is gone.
    var previousDelegate: (any UNUserNotificationCenterDelegate)? {
        previous.withLock { $0 }.delegate
    }

    /// Replaces the previous delegate (the installer, when it installs the proxy).
    func setPreviousDelegate(_ delegate: sending (any UNUserNotificationCenterDelegate)?) {
        logger.debug("[setPreviousDelegate] delegate: \(Self.typeName(delegate), privacy: .public)")
        let holder = WeakNotificationDelegate(delegate)
        previous.withLock { $0 = holder }
    }

    /// The previous delegate when it implements `selector`; read under the lock, used outside.
    func previousDelegate(responding selector: Selector) -> (any UNUserNotificationCenterDelegate)? {
        logger.debug("[previousDelegate] selector: \(NSStringFromSelector(selector), privacy: .public)")
        guard let delegate = previousDelegate, delegate.responds(to: selector) else { return nil }
        return delegate
    }

    /// How many times another object replaced the proxy as the center's delegate (log, tests).
    var replacementCount: Int {
        replacements.load(ordering: .relaxed)
    }

    // MARK: UNUserNotificationCenterDelegate

    func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        willPresent notification: UNNotification,
        withCompletionHandler completionHandler: @escaping @Sendable (UNNotificationPresentationOptions) -> Void
    ) {
        logger.debug("[willPresent] isMainThread: \(Thread.isMainThread, privacy: .public)")
        let forward: NotificationDelegateRouter.ForwardWillPresent<UNNotificationPresentationOptions>? = previousDelegate(responding: Self.willPresentSelector).map { delegate in
            { handler in delegate.userNotificationCenter?(center, willPresent: notification, withCompletionHandler: handler) }
        }
        router.willPresent(Self.value(of: notification), previous: forward,
                           libraryOptions: { Self.libraryPresentationOptions }, completion: completionHandler)
    }

    func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        didReceive response: UNNotificationResponse,
        withCompletionHandler completionHandler: @escaping @Sendable () -> Void
    ) {
        logger.debug("[didReceive] isMainThread: \(Thread.isMainThread, privacy: .public)")
        let forward: NotificationDelegateRouter.ForwardDidReceive? = previousDelegate(responding: Self.didReceiveSelector).map { delegate in
            { handler in delegate.userNotificationCenter?(center, didReceive: response, withCompletionHandler: handler) }
        }
        router.didReceive(Self.value(of: response), previous: forward, completion: completionHandler)
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, openSettingsFor notification: UNNotification?) {
        logger.debug("[openSettingsFor] hasNotification: \(notification != nil, privacy: .public), isMainThread: \(Thread.isMainThread, privacy: .public)")
        let forward: NotificationDelegateRouter.ForwardOpenSettings? = previousDelegate(responding: Self.openSettingsSelector).map { delegate in
            { delegate.userNotificationCenter?(center, openSettingsFor: notification) }
        }
        router.openSettings(for: notification.map(Self.value(of:)), previous: forward)
    }

    // MARK: Application state and replacement

    /// `NSApplication.didBecomeActiveNotification` (registered on the first install).
    @objc func applicationDidBecomeActive(_ notification: Notification) {
        logger.debug("[applicationDidBecomeActive]")
        router.noteDidBecomeActive()
    }

    /// Key-value observing of the center's `delegate` (registered on the first install). Logs a
    /// warning when another object replaced the proxy; never installs the proxy again.
    override func observeValue(
        forKeyPath keyPath: String?,
        of object: Any?,
        change: [NSKeyValueChangeKey: Any]?,
        context: UnsafeMutableRawPointer?
    ) {
        let newValue = change?[.newKey] as AnyObject?
        let newObject: AnyObject? = newValue is NSNull ? nil : newValue
        logger.debug("[observeValue] keyPath: \(keyPath ?? "nil", privacy: .public), new: \(Self.typeName(newObject), privacy: .public)")
        guard keyPath == Self.delegateKeyPath else {
            super.observeValue(forKeyPath: keyPath, of: object, change: change, context: context)
            return
        }
        guard newObject !== self else { return }
        let count = replacements.wrappingAdd(1, ordering: .relaxed).newValue
        logger.error("[observeValue] warning: UNUserNotificationCenter.delegate was replaced by \(Self.typeName(newObject), privacy: .public) (replacement \(count, privacy: .public)); the library's notification callbacks stop until installDelegate() is called again")
    }

    // MARK: Values for the router

    /// The router's value of `notification`.
    static func value(of notification: UNNotification) -> NotificationDelegateNotification {
        logger.debug("[value(of: notification)]")
        return NotificationDelegateNotification(
            identifier: notification.request.identifier,
            date: notification.date,
            isPush: notification.request.trigger is UNPushNotificationTrigger,
            hasMarker: NotificationMarker.isPresent(in: notification.request.content.userInfo)
        )
    }

    /// The router's value of `response`.
    static func value(of response: UNNotificationResponse) -> NotificationDelegateResponse {
        logger.debug("[value(of: response)]")
        let content = response.notification.request.content
        let (userInfo, dropped) = userInfoStrings(of: content.userInfo)
        return NotificationDelegateResponse(
            notification: value(of: response.notification),
            actionIdentifier: response.actionIdentifier,
            userText: (response as? UNTextInputNotificationResponse)?.userText,
            userInfo: userInfo,
            droppedUserInfoCount: dropped
        )
    }

    /// The string entries of a delivered userInfo without the library's marker, and how many
    /// entries were left out because the key or the value is not a string (SW-20; only a
    /// notification the library did not make can have them). The values are never logged.
    static func userInfoStrings(of userInfo: [AnyHashable: Any]) -> (values: [String: String], dropped: Int) {
        logger.debug("[userInfoStrings] keyCount: \(userInfo.count, privacy: .public)")
        var values: [String: String] = [:]
        var dropped = 0
        for (key, item) in NotificationMarker.removing(from: userInfo) {
            guard let name = key.base as? String, let string = item as? String else {
                dropped += 1
                continue
            }
            values[name] = string
        }
        logger.debug("[userInfoStrings] kept: \(values.count, privacy: .public), dropped: \(dropped, privacy: .public)")
        if dropped > 0 {
            logger.info("[userInfoStrings] left out \(dropped, privacy: .public) userInfo entries that are not strings")
        }
        return (values, dropped)
    }

    /// The type name of a delegate or another object, for the log (never its content).
    static func typeName(_ object: Any?) -> String {
        logger.debug("[typeName] object: \(object == nil ? "nil" : "provided", privacy: .public)")
        guard let object else { return "nil" }
        return String(describing: type(of: object))
    }
}

/// A weak reference to a delegate, fixed when it is created (``NotificationDelegateProxy``).
///
/// The weak reference lives in a heap object, not inline in the `Mutex`: an Objective-C weak
/// reference is registered at its address and must not be moved, and the `Mutex` initializer
/// moves its value.
final class WeakNotificationDelegate: Sendable {
    private final class Reference {
        weak var delegate: (any UNUserNotificationCenterDelegate)?

        init(_ delegate: (any UNUserNotificationCenterDelegate)?) {
            self.delegate = delegate
        }
    }

    private let reference: Mutex<Reference>

    /// - Parameter delegate: The delegate, handed over (not used by the caller afterwards).
    init(_ delegate: sending (any UNUserNotificationCenterDelegate)?) {
        logger.debug("[WeakNotificationDelegate.init] delegate: \(NotificationDelegateProxy.typeName(delegate), privacy: .public)")
        reference = Mutex(Reference(delegate))
    }

    /// The delegate, or `nil` when there was none or it is gone.
    var delegate: (any UNUserNotificationCenterDelegate)? {
        reference.withLock { $0.delegate }
    }
}
