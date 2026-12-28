package com.jonghyunkim.nativetoolkit.notification.domain.error

/** Why a notification was not shown. The failure of the `Result` of `AndroidNotificationManager`. */
public sealed class NotificationDomainError : Exception() {
    /**
     * The app may not show notifications: `POST_NOTIFICATIONS` is not granted, or the notifications of the app are
     * turned off in the settings.
     */
    public data object PermissionDenied : NotificationDomainError()
}
