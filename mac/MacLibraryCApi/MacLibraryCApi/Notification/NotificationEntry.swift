//
//  NotificationEntry.swift
//  MacLibraryCApi
//

// The entry points of Notification.h (C ABI design part 2, 5.1). Only @c @implementation functions;
// what they do is in NotificationReceiver.swift. TB-1 has the install alone; the others come in TB-6.

@c @implementation
public func ntk_notification_install() -> ntk_notification_error {
    NotificationReceiver.install()
}
