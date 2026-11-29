//
//  NotificationMarker.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationMarker")

/// The userInfo marker of the notifications the library makes (Swift design 8.3.3; the iOS
/// library's P1-9).
///
/// The delegate router tells the library's notifications from the others by this key (part 1,
/// 5.12.2). The repository adds it to every request it adds (show, schedule, update), and the
/// library removes it from every userInfo it hands back (the events and the deprecated receivers;
/// the scheduled and delivered lists carry no userInfo). Rejecting a userInfo that already has the
/// key is the C6 step of stage 1b.
///
/// Internal: the key and its value are not part of the public API, and they are never logged
/// with a user's values (only whether the key is there).
enum NotificationMarker {
    /// The reserved userInfo key.
    static let key = "com.jonghyunkim.nativetoolkit"
    /// The value the library stores under ``key`` (the form of the marker). A string: the
    /// notification content of the macOS library holds `[String: String]`.
    static let value = "1"

    /// Whether `userInfo` carries the marker key (any value: the key alone is reserved).
    static func isPresent(in userInfo: [AnyHashable: Any]) -> Bool {
        let present = userInfo[key] != nil
        logger.debug("[isPresent] keyCount: \(userInfo.count, privacy: .public), present: \(present, privacy: .public)")
        return present
    }

    /// `userInfo` with the marker added, for the request the library adds.
    static func attaching(to userInfo: [String: String]?) -> [String: String] {
        logger.debug("[attaching] keyCount: \(userInfo?.count ?? 0, privacy: .public)")
        var marked = userInfo ?? [:]
        marked[key] = value
        return marked
    }

    /// `userInfo` without the marker, for what the library hands back.
    static func removing(from userInfo: [AnyHashable: Any]) -> [AnyHashable: Any] {
        logger.debug("[removing] keyCount: \(userInfo.count, privacy: .public), hasMarker: \(isPresent(in: userInfo), privacy: .public)")
        var unmarked = userInfo
        unmarked[key] = nil
        return unmarked
    }
}
