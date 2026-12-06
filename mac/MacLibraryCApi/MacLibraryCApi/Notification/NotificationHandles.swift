//
//  NotificationHandles.swift
//  MacLibraryCApi
//

/// One notification of a listing (OP-31, OP-32): what `ntk_notification_list_*_at` read. `dateMillis` is 0 for a
/// scheduled one (part 2, 6.3; as on iOS).
struct NotificationListEntry: Sendable, Equatable {
    var identifier: String
    var title: String
    var body: String?
    var dateMillis: Int64
}

/// A response to a notification as the C handle carries it (part 2, 6.3): the userInfo is already the JSON of its
/// string values.
struct NotificationInteractionValue: Sendable, Equatable {
    var notificationIdentifier: String
    var actionIdentifier: String
    var userText: String?
    var userInfoJson: String
    var isLaunch: Bool
}

/// What an `ntk_notification_list*` points to.
final class NotificationListHandle {
    final class Item {
        let identifier: HandleBuffer
        let title: HandleBuffer
        let body: HandleBuffer?
        let dateMillis: Int64

        init(_ entry: NotificationListEntry) {
            identifier = NotificationHandles.buffer(entry.identifier)
            title = NotificationHandles.buffer(entry.title)
            body = entry.body.map(NotificationHandles.buffer)
            dateMillis = entry.dateMillis
        }
    }

    let items: [Item]

    init(_ entries: [NotificationListEntry]) {
        items = entries.map(Item.init)
    }
}

/// What an `ntk_notification_interaction*` points to.
final class NotificationInteractionHandle {
    let notificationIdentifier: HandleBuffer
    let actionIdentifier: HandleBuffer
    let userText: HandleBuffer?
    let userInfoJson: HandleBuffer
    let isLaunch: Bool

    init(_ value: NotificationInteractionValue) {
        notificationIdentifier = NotificationHandles.buffer(value.notificationIdentifier)
        actionIdentifier = NotificationHandles.buffer(value.actionIdentifier)
        userText = value.userText.map(NotificationHandles.buffer)
        userInfoJson = NotificationHandles.buffer(value.userInfoJson)
        isLaunch = value.isLaunch
    }
}

/// What an `ntk_notification_settings_request*` points to.
final class NotificationSettingsRequestHandle {
    let notificationIdentifier: HandleBuffer?

    init(_ notificationIdentifier: String?) {
        self.notificationIdentifier = notificationIdentifier.map(NotificationHandles.buffer)
    }
}

/// The readers of the handles of Notification.h (part 2, 6.3). NULL, a handle of another type and an index out of
/// range read as nothing: NULL with an `out_size` of 0, 0 for a count, `_is_launch` and a date (as on iOS).
/// Reads and frees are not logged (part 1, 5.15), and the values never are: titles, bodies, replies and userInfo may
/// be secrets.
enum NotificationHandles {
    static func buffer(_ value: String) -> HandleBuffer {
        HandleBuffer(CApiString.outputUTF8(value))
    }

    // MARK: - Lists

    static func makeList(_ entries: [NotificationListEntry]) -> OpaquePointer {
        CApiLog.notification.debug("[makeList] count: \(entries.count, privacy: .public)")
        return Handle.retained(NotificationListHandle(entries))
    }

    /// `size_t` arrives as `Int`: an index above `Int.max` is negative here, and out of range like any other.
    private static func item(_ handle: OpaquePointer?, _ index: Int) -> NotificationListHandle.Item? {
        guard let items = Handle.borrow(handle, as: NotificationListHandle.self)?.items, items.indices.contains(index) else {
            return nil
        }
        return items[index]
    }

    static func count(_ handle: OpaquePointer?) -> Int {
        Handle.borrow(handle, as: NotificationListHandle.self)?.items.count ?? 0
    }

    static func identifier(_ handle: OpaquePointer?, _ index: Int, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: item(handle, index)?.identifier, outSize)
    }

    static func title(_ handle: OpaquePointer?, _ index: Int, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: item(handle, index)?.title, outSize)
    }

    /// NULL when the notification has no body.
    static func body(_ handle: OpaquePointer?, _ index: Int, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: item(handle, index)?.body, outSize)
    }

    /// 0 for a scheduled notification and for an index out of range (as on iOS).
    static func dateMillis(_ handle: OpaquePointer?, _ index: Int) -> Int64 {
        item(handle, index)?.dateMillis ?? 0
    }

    // MARK: - Events

    static func makeInteraction(_ value: NotificationInteractionValue) -> OpaquePointer {
        CApiLog.notification.debug("[makeInteraction] userText: \(value.userText == nil ? "nil" : "provided", privacy: .public), isLaunch: \(value.isLaunch, privacy: .public)")
        return Handle.retained(NotificationInteractionHandle(value))
    }

    static func makeSettingsRequest(_ notificationIdentifier: String?) -> OpaquePointer {
        CApiLog.notification.debug("[makeSettingsRequest] notificationIdentifier: \(notificationIdentifier == nil ? "nil" : "provided", privacy: .public)")
        return Handle.retained(NotificationSettingsRequestHandle(notificationIdentifier))
    }

    private static func interaction(_ handle: OpaquePointer?) -> NotificationInteractionHandle? {
        Handle.borrow(handle, as: NotificationInteractionHandle.self)
    }

    static func interactionNotificationId(_ handle: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: interaction(handle)?.notificationIdentifier, outSize)
    }

    static func interactionActionId(_ handle: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: interaction(handle)?.actionIdentifier, outSize)
    }

    /// NULL unless the action asked for text (an empty reply is "").
    static func interactionUserText(_ handle: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: interaction(handle)?.userText, outSize)
    }

    static func interactionUserInfoJson(_ handle: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: interaction(handle)?.userInfoJson, outSize)
    }

    static func interactionIsLaunch(_ handle: OpaquePointer?) -> Int32 {
        interaction(handle)?.isLaunch == true ? 1 : 0
    }

    /// NULL when the request came from the settings, not from a notification.
    static func settingsRequestNotificationId(_ handle: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
        Handle.text(of: Handle.borrow(handle, as: NotificationSettingsRequestHandle.self)?.notificationIdentifier, outSize)
    }
}
