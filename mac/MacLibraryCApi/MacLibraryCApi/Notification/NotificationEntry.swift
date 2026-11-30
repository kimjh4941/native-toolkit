//
//  NotificationEntry.swift
//  MacLibraryCApi
//

// The entry points of Notification.h (C ABI design part 2, 5.1, 8.1 OP-21 to OP-41, 8.2). Only @c @implementation
// functions; what they do is in NotificationReceiver.swift, NotificationMapping.swift, NotificationHandles.swift and
// NotificationContentBuilder.swift. TB-1 has the install, TB-5 the content builder, TB-6 the operations and events.

@c @implementation
public func ntk_notification_install() -> ntk_notification_error {
    NotificationReceiver.install()
}

// MARK: - The permission and the settings (OP-22 to OP-25)

@c @implementation
public func ntk_notification_request_permission_async(_ options: ntk_notification_permission_options, _ callback: ntk_notification_bool_fn?,
                                                      _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.requestPermission(options, callback, userData, release)
}

@c @implementation
public func ntk_notification_get_authorization_status_async(_ callback: ntk_notification_status_fn?, _ userData: UnsafeMutableRawPointer?,
                                                            _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.authorizationStatus(callback, userData, release)
}

@c @implementation
public func ntk_notification_has_permission_async(_ callback: ntk_notification_bool_fn?, _ userData: UnsafeMutableRawPointer?,
                                                  _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.hasPermission(callback, userData, release)
}

@c @implementation
public func ntk_notification_open_settings_async(_ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                                                 _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.openSettings(callback, userData, release)
}

// MARK: - Showing and scheduling (OP-26 to OP-30)

@c @implementation
public func ntk_notification_show_async(_ content: OpaquePointer?, _ trigger: UnsafePointer<ntk_notification_trigger>?,
                                        _ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                                        _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.show(content, trigger, callback, userData, release)
}

@c @implementation
public func ntk_notification_update_async(_ identifier: UnsafePointer<CChar>?, _ content: OpaquePointer?,
                                          _ trigger: UnsafePointer<ntk_notification_trigger>?, _ callback: ntk_notification_done_fn?,
                                          _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.update(identifier, content, trigger, callback, userData, release)
}

@c @implementation
public func ntk_notification_schedule_async(_ content: OpaquePointer?, _ trigger: UnsafePointer<ntk_notification_trigger>?,
                                            _ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                                            _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.schedule(content, trigger, callback, userData, release)
}

@c @implementation
public func ntk_notification_cancel_scheduled_async(_ identifier: UnsafePointer<CChar>?, _ callback: ntk_notification_done_fn?,
                                                    _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.cancelScheduled(identifier, callback, userData, release)
}

@c @implementation
public func ntk_notification_cancel_all_scheduled_async(_ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                                                        _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.cancelAllScheduled(callback, userData, release)
}

// MARK: - Listing and removing (OP-31 to OP-34)

@c @implementation
public func ntk_notification_get_scheduled_async(_ callback: ntk_notification_list_fn?, _ userData: UnsafeMutableRawPointer?,
                                                 _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.getScheduled(callback, userData, release)
}

@c @implementation
public func ntk_notification_get_delivered_async(_ callback: ntk_notification_list_fn?, _ userData: UnsafeMutableRawPointer?,
                                                 _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.getDelivered(callback, userData, release)
}

@c @implementation
public func ntk_notification_remove_delivered_async(_ identifier: UnsafePointer<CChar>?, _ callback: ntk_notification_done_fn?,
                                                    _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.removeDelivered(identifier, callback, userData, release)
}

@c @implementation
public func ntk_notification_remove_all_delivered_async(_ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                                                        _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.removeAllDelivered(callback, userData, release)
}

// MARK: - Categories and the badge (OP-35 to OP-37)

@c @implementation
public func ntk_notification_register_category_async(_ category: UnsafePointer<ntk_notification_category>?, _ callback: ntk_notification_done_fn?,
                                                     _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.registerCategory(category, callback, userData, release)
}

@c @implementation
public func ntk_notification_remove_category_async(_ identifier: UnsafePointer<CChar>?, _ callback: ntk_notification_done_fn?,
                                                   _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.removeCategory(identifier, callback, userData, release)
}

@c @implementation
public func ntk_notification_set_badge_count_async(_ count: Int32, _ callback: ntk_notification_done_fn?,
                                                   _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.setBadgeCount(count, callback, userData, release)
}

// MARK: - Events (OP-38 to OP-41)

@c @implementation
public func ntk_notification_get_launch_response_async(_ callback: ntk_notification_launch_fn?, _ userData: UnsafeMutableRawPointer?,
                                                       _ release: ntk_release_fn?) -> ntk_notification_error {
    NotificationReceiver.launchResponse(callback, userData, release)
}

@c @implementation
public func ntk_notification_add_interaction_listener(_ callback: ntk_notification_interaction_fn?, _ userData: UnsafeMutableRawPointer?,
                                                      _ release: ntk_release_fn?,
                                                      _ outListener: UnsafeMutablePointer<OpaquePointer?>?) -> ntk_notification_error {
    NotificationReceiver.addInteractionListener(callback, userData, release, outListener)
}

@c @implementation
public func ntk_notification_add_settings_request_listener(_ callback: ntk_notification_settings_request_fn?, _ userData: UnsafeMutableRawPointer?,
                                                           _ release: ntk_release_fn?,
                                                           _ outListener: UnsafeMutablePointer<OpaquePointer?>?) -> ntk_notification_error {
    NotificationReceiver.addSettingsRequestListener(callback, userData, release, outListener)
}

@c @implementation
public func ntk_notification_listener_remove(_ listener: OpaquePointer?) {
    NotificationReceiver.removeListener(listener)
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

// MARK: - The readers of the results

@c @implementation
public func ntk_notification_list_count(_ list: OpaquePointer?) -> Int {
    NotificationHandles.count(list)
}

@c @implementation
public func ntk_notification_list_identifier_at(_ list: OpaquePointer?, _ index: Int, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    NotificationHandles.identifier(list, index, outSize)
}

@c @implementation
public func ntk_notification_list_title_at(_ list: OpaquePointer?, _ index: Int, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    NotificationHandles.title(list, index, outSize)
}

@c @implementation
public func ntk_notification_list_body_at(_ list: OpaquePointer?, _ index: Int, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    NotificationHandles.body(list, index, outSize)
}

@c @implementation
public func ntk_notification_list_date_millis_at(_ list: OpaquePointer?, _ index: Int) -> Int64 {
    NotificationHandles.dateMillis(list, index)
}

@c @implementation
public func ntk_notification_list_free(_ list: OpaquePointer?) {
    Handle.free(list)
}

@c @implementation
public func ntk_notification_interaction_notification_id(_ interaction: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    NotificationHandles.interactionNotificationId(interaction, outSize)
}

@c @implementation
public func ntk_notification_interaction_action_id(_ interaction: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    NotificationHandles.interactionActionId(interaction, outSize)
}

@c @implementation
public func ntk_notification_interaction_user_text(_ interaction: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    NotificationHandles.interactionUserText(interaction, outSize)
}

@c @implementation
public func ntk_notification_interaction_user_info_json(_ interaction: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    NotificationHandles.interactionUserInfoJson(interaction, outSize)
}

@c @implementation
public func ntk_notification_interaction_is_launch(_ interaction: OpaquePointer?) -> Int32 {
    NotificationHandles.interactionIsLaunch(interaction)
}

@c @implementation
public func ntk_notification_interaction_free(_ interaction: OpaquePointer?) {
    Handle.free(interaction)
}

@c @implementation
public func ntk_notification_settings_request_notification_id(_ request: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    NotificationHandles.settingsRequestNotificationId(request, outSize)
}

@c @implementation
public func ntk_notification_settings_request_free(_ request: OpaquePointer?) {
    Handle.free(request)
}
