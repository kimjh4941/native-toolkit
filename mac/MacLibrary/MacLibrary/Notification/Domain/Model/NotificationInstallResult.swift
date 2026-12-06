//
//  NotificationInstallResult.swift
//  MacLibrary
//

import Foundation

/// The result of ``MacNotificationManager/installDelegate()``.
public enum NotificationInstallResult: Sendable {
    /// The library's delegate was installed for the first time in this process.
    case installed
    /// The library's delegate already was the notification center's delegate. Nothing changed.
    case alreadyInstalled
    /// Another object had replaced the library's delegate; the library's delegate is installed
    /// again, in front of that object (which becomes the delegate it forwards to).
    case reinstalled
    /// The process has no app bundle (a command line tool): notifications are unavailable, and the
    /// notification center was not touched.
    case unavailable
}
