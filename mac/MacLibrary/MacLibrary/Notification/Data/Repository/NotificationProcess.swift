//
//  NotificationProcess.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationProcess")

/// Whether this process may touch `UNUserNotificationCenter` (Swift design 8.5.4, SW-25).
///
/// `UNUserNotificationCenter.current()` stops a process that is not an app (1a-5). An identifier
/// alone does not tell: a command-line tool with an embedded `Info.plist` has one (the `xctest`
/// tool has `com.apple.dt.xctest.tool`, and touching the center stopped it in the stage 1b VM), so
/// the main bundle must also be an `.app` folder.
enum NotificationProcess {
    static func hasAppBundle() -> Bool {
        let bundle = Bundle.main
        let result = bundle.bundleIdentifier != nil && bundle.bundleURL.pathExtension == "app"
        logger.debug("[hasAppBundle] result: \(result ? "app" : "notApp", privacy: .public)")
        return result
    }
}
