//
//  NotificationContentBuilder.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary

/// What an operation takes from the builder: a copy, so that the caller may change or free the builder as soon as the
/// call returns (part 1, 1.1; part 2, 6.3, MP2-11).
struct NotificationContentValue: Sendable, Equatable {
    var id: String
    var title: String
    var body: String?
    var subtitle: String?
    var categoryIdentifier: String?
    var userInfo: [String: String] = [:]
    var badge: Int?

    /// The library's content. No entry is no userInfo.
    func makeContent() -> NotificationContent {
        CApiLog.notification.debug("[makeContent] userInfo keys: \(self.userInfo.count, privacy: .public), badge: \(self.badge != nil, privacy: .public)")
        return NotificationContent(id: id, title: title, body: body, subtitle: subtitle, categoryIdentifier: categoryIdentifier,
                                   userInfo: userInfo.isEmpty ? nil : userInfo, badge: badge)
    }
}

/// What an `ntk_notification_content*` points to. Not thread safe, as the header says: the caller builds it on one
/// thread. A setter that rejects its value leaves the builder as it was.
final class NotificationContentBuilder {
    private(set) var value: NotificationContentValue

    init(_ value: NotificationContentValue) {
        CApiLog.notification.debug("[NotificationContentBuilder.init] id length: \(value.id.utf8.count, privacy: .public)")
        self.value = value
    }

    func update(_ change: (inout NotificationContentValue) -> Void) {
        change(&value)
    }
}

/// The builder's functions (part 2, 6.3; MP2-11). The id, title, texts and userInfo may be the user's: only whether
/// they are there and their length are logged.
enum NotificationContentBuilders {
    private static let none = ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
    private static let invalid = ntk_notification_error(NTK_NOTIFICATION_ERROR_INVALID_PARAMETER)

    /// The userInfo key `MacLibrary` puts on its own notifications (its internal `NotificationMarker.key`; a test
    /// compares the two). A userInfo with it is refused here, where Swift's `show` completes with `invalidUserInfo`.
    static let reservedUserInfoKey = "com.jonghyunkim.nativetoolkit"

    private static func builder(_ handle: OpaquePointer?) -> NotificationContentBuilder? {
        Handle.borrow(handle, as: NotificationContentBuilder.self)
    }

    /// The copy an operation takes on the calling thread, or nil for NULL and a handle of another type.
    static func snapshot(_ handle: OpaquePointer?) -> NotificationContentValue? {
        CApiLog.notification.debug("[snapshot] content: \(handle == nil ? "nil" : "provided", privacy: .public)")
        return builder(handle)?.value
    }

    /// The output is NULL on every path but success. NOT_SUPPORTED in a process without an app bundle (MP1-7: the
    /// content is the start of a notification). An empty id or title is rejected.
    static func create(_ id: UnsafePointer<CChar>?, _ title: UnsafePointer<CChar>?,
                       _ outContent: UnsafeMutablePointer<OpaquePointer?>?) -> ntk_notification_error {
        CApiLog.notification.debug("[create] id: \(id == nil ? "nil" : "provided", privacy: .public), title: \(title == nil ? "nil" : "provided", privacy: .public), outContent: \(outContent == nil ? "nil" : "provided", privacy: .public)")
        outContent?.pointee = nil
        guard NotificationMapping.processHasAppBundle() else {
            CApiLog.notification.error("[create] NOT_SUPPORTED: the process has no app bundle")
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED)
        }
        guard let outContent else {
            CApiLog.notification.error("[create] rejected: the output is NULL")
            return invalid
        }
        do throws(EntryError) {
            let identifier = try NotificationMapping.requiredIdentifier(id)
            let text = try CApiString.required(title)
            guard !text.isEmpty else {
                CApiLog.notification.error("[create] rejected: the title is empty")
                return invalid
            }
            outContent.pointee = Handle.retained(NotificationContentBuilder(NotificationContentValue(id: identifier, title: text)))
            return none
        } catch {
            return error.rawValue
        }
    }

    /// The common shape of a setter: NULL or a handle of another type is rejected, and so is what `change` throws,
    /// before anything changes.
    private static func set(_ handle: OpaquePointer?, function: String = #function,
                            _ change: () throws(EntryError) -> (inout NotificationContentValue) -> Void) -> ntk_notification_error {
        guard let builder = builder(handle) else {
            CApiLog.notification.error("[\(function, privacy: .public)] rejected: not a content")
            return invalid
        }
        do throws(EntryError) {
            builder.update(try change())
            return none
        } catch {
            CApiLog.notification.error("[\(function, privacy: .public)] rejected: \(error.rawValue, privacy: .public)")
            return error.rawValue
        }
    }

    // MARK: - Texts: NULL removes

    static func setBody(_ handle: OpaquePointer?, _ text: UnsafePointer<CChar>?) -> ntk_notification_error {
        CApiLog.notification.debug("[setBody] content: \(handle == nil ? "nil" : "provided", privacy: .public), body: \(text == nil ? "nil" : "provided", privacy: .public)")
        return set(handle) { () throws(EntryError) in
            let value = try CApiString.optional(text)
            return { $0.body = value }
        }
    }

    static func setSubtitle(_ handle: OpaquePointer?, _ text: UnsafePointer<CChar>?) -> ntk_notification_error {
        CApiLog.notification.debug("[setSubtitle] content: \(handle == nil ? "nil" : "provided", privacy: .public), subtitle: \(text == nil ? "nil" : "provided", privacy: .public)")
        return set(handle) { () throws(EntryError) in
            let value = try CApiString.optional(text)
            return { $0.subtitle = value }
        }
    }

    static func setCategory(_ handle: OpaquePointer?, _ text: UnsafePointer<CChar>?) -> ntk_notification_error {
        CApiLog.notification.debug("[setCategory] content: \(handle == nil ? "nil" : "provided", privacy: .public), categoryId: \(text == nil ? "nil" : "provided", privacy: .public)")
        return set(handle) { () throws(EntryError) in
            // NULL and "" take the category off, as on iOS (AP-5, 2026-12-01). Above 64 characters stays
            // INVALID_PARAMETER: a limit of macOS, the library's for category ids (part 2, 16 章).
            var value: String?
            if let text, !(try CApiString.required(text)).isEmpty {
                value = try NotificationMapping.categoryIdentifier(text)
            }
            return { $0.categoryIdentifier = value }
        }
    }

    // MARK: - Values

    /// The same key is replaced. The key must not be empty and must not be the library's (MP2-11).
    static func addUserInfo(_ handle: OpaquePointer?, _ key: UnsafePointer<CChar>?, _ value: UnsafePointer<CChar>?) -> ntk_notification_error {
        CApiLog.notification.debug("[addUserInfo] content: \(handle == nil ? "nil" : "provided", privacy: .public), key: \(key == nil ? "nil" : "provided", privacy: .public), value: \(value == nil ? "nil" : "provided", privacy: .public)")
        return set(handle) { () throws(EntryError) in
            let name = try CApiString.required(key)
            let text = try CApiString.required(value)
            guard !name.isEmpty, name != reservedUserInfoKey else { throw .invalidParameter }
            return { $0.userInfo[name] = text }
        }
    }

    /// 0 or more; -1 is "not set" (the badge does not change, as without a call); below -1 is INVALID_PARAMETER. As on
    /// iOS (AP-5, 2026-12-01).
    static func setBadge(_ handle: OpaquePointer?, _ badge: Int32) -> ntk_notification_error {
        CApiLog.notification.debug("[setBadge] content: \(handle == nil ? "nil" : "provided", privacy: .public), badge: \(badge, privacy: .public)")
        return set(handle) { () throws(EntryError) in
            guard badge >= -1 else { throw .invalidParameter }
            let value = badge == -1 ? nil : Int(badge)
            return { $0.badge = value }
        }
    }
}
