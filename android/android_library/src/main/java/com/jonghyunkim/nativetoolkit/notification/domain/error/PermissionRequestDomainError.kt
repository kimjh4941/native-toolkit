package com.jonghyunkim.nativetoolkit.notification.domain.error

import com.jonghyunkim.nativetoolkit.common.domain.CancelReason
import com.jonghyunkim.nativetoolkit.common.domain.UiUnavailableReason

/**
 * Thrown by the suspend version of `AndroidNotificationManager.requestPermission` when there is
 * no answer.
 */
public sealed class PermissionRequestDomainError : Exception() {
    /**
     * The request ended without an answer.
     *
     * @property reason Why.
     */
    public data class Canceled(val reason: CancelReason) : PermissionRequestDomainError()

    /**
     * The permission dialog could not be shown.
     *
     * @property reason Why.
     */
    public data class Unavailable(val reason: UiUnavailableReason) : PermissionRequestDomainError()
}
