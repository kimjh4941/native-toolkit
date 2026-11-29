//
//  NotificationEvents.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationResponseEvent")

/// An event of ``MacNotificationManager/events`` (SW-19).
public enum NotificationEvent: Sendable {
    /// A response to a notification the library handles: a click on the body, an action button,
    /// or a text input reply.
    case response(NotificationResponseEvent)
    /// A request from the system to show the app's own notification settings
    /// (`userNotificationCenter(_:openSettingsFor:)`). `notificationIdentifier` is `nil` when the
    /// request did not come from a notification. The library does not open anything: show your
    /// settings.
    case openSettings(notificationIdentifier: String?)
}

/// A response to a notification the library handles.
///
/// Delivered by ``MacNotificationManager/events`` on the main actor, after the system's
/// `userNotificationCenter(_:didReceive:withCompletionHandler:)` call has returned and before the
/// library calls the system's completion handler.
///
/// The reply and the userInfo values are the user's content: the library never logs them.
public struct NotificationResponseEvent: Sendable, Equatable {
    /// The identifier of the notification request.
    public let notificationIdentifier: String
    /// The identifier of the action: the category's action, or the system's
    /// `UNNotificationDefaultActionIdentifier` (a click on the body).
    public let actionIdentifier: String
    /// The reply of a text input action; `nil` for any other response. An empty reply is `""`.
    public let userText: String?
    /// The notification's userInfo, without the library's own key. Only string values: a value
    /// that is not a string (possible only in a notification the library did not make) is left
    /// out (SW-20).
    public let userInfo: [String: String]
    /// Whether this is the response that launched the app (see
    /// ``MacNotificationManager/launchResponse()``).
    public let isLaunchResponse: Bool

    init(notificationIdentifier: String, actionIdentifier: String, userText: String?,
         userInfo: [String: String], isLaunchResponse: Bool) {
        logger.debug("[init] notificationIdentifier: \(notificationIdentifier, privacy: .private), actionIdentifier: \(actionIdentifier, privacy: .private), userTextLength: \(userText?.utf8.count ?? -1, privacy: .public), userInfoKeys: \(userInfo.count, privacy: .public), isLaunchResponse: \(isLaunchResponse, privacy: .public)")
        self.notificationIdentifier = notificationIdentifier
        self.actionIdentifier = actionIdentifier
        self.userText = userText
        self.userInfo = userInfo
        self.isLaunchResponse = isLaunchResponse
    }
}
