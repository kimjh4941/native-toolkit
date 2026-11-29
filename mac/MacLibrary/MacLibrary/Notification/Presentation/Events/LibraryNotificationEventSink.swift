//
//  LibraryNotificationEventSink.swift
//  MacLibrary
//

import Foundation
import os
import Synchronization

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "LibraryNotificationEventSink")

/// Receives what the library's delegate handles (``NotificationDelegateEventSink``) and hands it
/// to ``MacNotificationManager/events`` and to the deprecated receivers (SW-19).
///
/// `Sendable` without `@unchecked`: the hub is main-actor isolated, and the receivers and the
/// installed check are behind `Mutex`es.
final class LibraryNotificationEventSink: NotificationDelegateEventSink {

    /// The deprecated receivers of ``MacNotificationManager``.
    struct LegacyHandlers: Sendable {
        var onAction: (@MainActor @Sendable (String, String, String) -> Void)?
        var onTextInputAction: (@MainActor @Sendable (String, String, String, String) -> Void)?
    }

    let handlers = Mutex(LegacyHandlers())
    let hub: NotificationEventHub
    private let box: InstalledCheckBox

    init() {
        logger.debug("[init]")
        // The hub asks the box, which asks the installer bound later (the installer needs the sink).
        let box = InstalledCheckBox()
        hub = NotificationEventHub(isDelegateInstalled: { box.isInstalled() })
        self.box = box
    }

    /// Ties the sink to the installer's flag (``MacNotificationManager`` calls it once, at init).
    func bind(isDelegateInstalled: @escaping @Sendable () -> Bool) {
        logger.debug("[bind] isDelegateInstalled: provided")
        box.set(isDelegateInstalled)
    }

    // MARK: NotificationDelegateEventSink

    @MainActor
    func deliver(response: NotificationDelegateResponse, isLaunchResponse: Bool) {
        logger.debug("[deliver response] isLaunchResponse: \(isLaunchResponse, privacy: .public), userInfoKeys: \(response.userInfo.count, privacy: .public), hasUserText: \(response.userText != nil, privacy: .public)")
        let event = Self.event(of: response, isLaunchResponse: isLaunchResponse)
        hub.deliver(.response(event))
        let legacy = handlers.withLock { $0 }
        guard legacy.onAction != nil || legacy.onTextInputAction != nil else { return }
        let json = Self.json(of: event.userInfo)
        if let userText = event.userText {
            legacy.onTextInputAction?(event.notificationIdentifier, event.actionIdentifier, userText, json)
        } else {
            legacy.onAction?(event.notificationIdentifier, event.actionIdentifier, json)
        }
    }

    @MainActor
    func deliver(settingsRequestFor notificationIdentifier: String?) {
        logger.debug("[deliver settingsRequest] hasNotification: \(notificationIdentifier != nil, privacy: .public)")
        hub.deliver(.openSettings(notificationIdentifier: notificationIdentifier))
    }

    // MARK: Values

    static func event(of response: NotificationDelegateResponse, isLaunchResponse: Bool) -> NotificationResponseEvent {
        logger.debug("[event] isLaunchResponse: \(isLaunchResponse, privacy: .public)")
        return NotificationResponseEvent(notificationIdentifier: response.notification.identifier,
                                  actionIdentifier: response.actionIdentifier,
                                  userText: response.userText,
                                  userInfo: response.userInfo,
                                  isLaunchResponse: isLaunchResponse)
    }

    /// The deprecated receivers' JSON of a userInfo (a JSON object of strings; `{}` when it cannot
    /// be made, which a dictionary of strings never causes).
    static func json(of userInfo: [String: String]) -> String {
        logger.debug("[json] keys: \(userInfo.count, privacy: .public)")
        guard JSONSerialization.isValidJSONObject(userInfo),
              let data = try? JSONSerialization.data(withJSONObject: userInfo, options: [.sortedKeys]),
              let text = String(data: data, encoding: .utf8) else {
            return "{}"
        }
        return text
    }
}

/// The installed check, set once after the installer exists.
private final class InstalledCheckBox: Sendable {
    private let check = Mutex<(@Sendable () -> Bool)?>(nil)

    func set(_ isInstalled: @escaping @Sendable () -> Bool) {
        check.withLock { $0 = isInstalled }
    }

    func isInstalled() -> Bool {
        check.withLock { $0 }?() ?? false
    }
}
