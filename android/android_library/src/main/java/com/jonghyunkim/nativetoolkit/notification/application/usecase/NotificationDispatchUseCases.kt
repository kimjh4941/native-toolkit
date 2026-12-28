package com.jonghyunkim.nativetoolkit.notification.application.usecase

import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.application.model.logSafeDescription
import com.jonghyunkim.nativetoolkit.notification.application.port.NotificationCommandRepository

/**
 * Use case for showing a notification.
 *
 * @return Result of the operation. Failures are returned via [Result.failure]:
 *   `NotificationDomainError.PermissionDenied` when the app may not show notifications.
 */
public class ShowNotificationUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(command: AndroidNotificationCommand): Result<Unit> {
        NtkLog.d(TAG) { "[invoke] command: ${command.logSafeDescription()}" }
        return runCatching { repository.send(command) }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.ShowNotificationUseCase" }
}

/**
 * Use case for updating a notification.
 *
 * @return Result of the operation. Failures are returned via [Result.failure]:
 *   `NotificationDomainError.PermissionDenied` when the app may not show notifications.
 */
public class UpdateNotificationUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(command: AndroidNotificationCommand): Result<Unit> {
        NtkLog.d(TAG) { "[invoke] command: ${command.logSafeDescription()}" }
        return runCatching { repository.update(command) }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.UpdateNotificationUseCase" }
}

/**
 * Use case for canceling a specific notification.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class CancelNotificationUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(id: Int, tag: String? = null): Result<Unit> {
        NtkLog.d(TAG) { "[invoke] id: $id, tag: $tag" }
        return runCatching { repository.cancel(id, tag) }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.CancelNotificationUseCase" }
}

/**
 * Use case for canceling all notifications.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class CancelAllNotificationsUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(): Result<Unit> {
        NtkLog.d(TAG) { "[invoke]" }
        return runCatching { repository.cancelAll() }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.CancelAllNotificationsUseCase" }
}
