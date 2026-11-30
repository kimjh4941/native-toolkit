//
//  NotificationEntry.swift
//  MacLibraryCApi
//

// The entry points of Notification.h (C ABI design part 2, 5.1). Only @c @implementation functions; what they do
// is in NotificationReceiver.swift and NotificationContentBuilder.swift. TB-1 has the install, TB-5 the content
// builder; the operations and events come in TB-6.

@c @implementation
public func ntk_notification_install() -> ntk_notification_error {
    NotificationReceiver.install()
}

// MARK: - The content builder (TB-5)

@c @implementation
public func ntk_notification_content_create(_ id: UnsafePointer<CChar>?, _ title: UnsafePointer<CChar>?,
                                            _ outContent: UnsafeMutablePointer<OpaquePointer?>?) -> ntk_notification_error {
    NotificationContentBuilders.create(id, title, outContent)
}

@c @implementation
public func ntk_notification_content_set_body(_ content: OpaquePointer?, _ body: UnsafePointer<CChar>?) -> ntk_notification_error {
    NotificationContentBuilders.setBody(content, body)
}

@c @implementation
public func ntk_notification_content_set_subtitle(_ content: OpaquePointer?, _ subtitle: UnsafePointer<CChar>?) -> ntk_notification_error {
    NotificationContentBuilders.setSubtitle(content, subtitle)
}

@c @implementation
public func ntk_notification_content_set_category(_ content: OpaquePointer?, _ categoryId: UnsafePointer<CChar>?) -> ntk_notification_error {
    NotificationContentBuilders.setCategory(content, categoryId)
}

@c @implementation
public func ntk_notification_content_add_user_info(_ content: OpaquePointer?, _ key: UnsafePointer<CChar>?,
                                                   _ value: UnsafePointer<CChar>?) -> ntk_notification_error {
    NotificationContentBuilders.addUserInfo(content, key, value)
}

@c @implementation
public func ntk_notification_content_set_badge(_ content: OpaquePointer?, _ badge: Int32) -> ntk_notification_error {
    NotificationContentBuilders.setBadge(content, badge)
}

@c @implementation
public func ntk_notification_content_free(_ content: OpaquePointer?) {
    Handle.free(content)
}
