package com.jonghyunkim.nativetoolkit.notification.application.usecase

import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.application.port.NotificationCommandRepository
import android.util.Log

/**
 * Use case for showing a notification.
 *
 * @return Result of the operation. Failures are returned via [Result.failure]:
 *   `NotificationDomainError.PermissionDenied` when the app may not show notifications.
 */
public class ShowNotificationUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(command: AndroidNotificationCommand): Result<Unit> {
        Log.d(TAG, "[invoke] command: $command")
        return runCatching { repository.send(command) }
    }
    public companion object { private const val TAG = "ShowNotificationUseCase" }
}

/**
 * Use case for updating a notification.
 *
 * @return Result of the operation. Failures are returned via [Result.failure]:
 *   `NotificationDomainError.PermissionDenied` when the app may not show notifications.
 */
public class UpdateNotificationUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(command: AndroidNotificationCommand): Result<Unit> {
        Log.d(TAG, "[invoke] command: $command")
        return runCatching { repository.update(command) }
    }
    public companion object { private const val TAG = "UpdateNotificationUseCase" }
}

/**
 * Use case for canceling a specific notification.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class CancelNotificationUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(id: Int, tag: String? = null): Result<Unit> {
        Log.d(TAG, "[invoke] id: $id, tag: $tag")
        return runCatching { repository.cancel(id, tag) }
    }
    public companion object { private const val TAG = "CancelNotificationUseCase" }
}

/**
 * Use case for canceling all notifications.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class CancelAllNotificationsUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(): Result<Unit> {
        Log.d(TAG, "[invoke]")
        return runCatching { repository.cancelAll() }
    }
    public companion object { private const val TAG = "CancelAllNotificationsUseCase" }
}
