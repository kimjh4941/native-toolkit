package com.jonghyunkim.nativetoolkit.notification.application.usecase

import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.notification.application.port.NotificationCommandRepository
import com.jonghyunkim.nativetoolkit.notification.domain.model.ActiveNotification

/**
 * Use case for retrieving currently active notifications.
 */
public class GetActiveNotificationsUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(): List<ActiveNotification> {
        NtkLog.d(TAG) { "[invoke]" }
        return repository.getActive()
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.GetActiveNotificationsUseCase" }
}

/**
 * Use case for checking notification permission state.
 */
public class HasNotificationPermissionUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(): Boolean {
        NtkLog.d(TAG) { "[invoke]" }
        return repository.hasPermission()
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.HasNotificationPermissionUseCase" }
}

/**
 * Use case for checking whether app notifications are enabled.
 */
public class AreNotificationsEnabledUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(): Boolean {
        NtkLog.d(TAG) { "[invoke]" }
        return repository.areNotificationsEnabled()
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.AreNotificationsEnabledUseCase" }
}
