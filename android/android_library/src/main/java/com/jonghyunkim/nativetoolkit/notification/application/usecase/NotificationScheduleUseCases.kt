package com.jonghyunkim.nativetoolkit.notification.application.usecase

import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.application.model.logSafeDescription
import com.jonghyunkim.nativetoolkit.notification.application.port.NotificationCommandRepository
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSchedule

/**
 * Use case for scheduling a notification.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class ScheduleNotificationUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(command: AndroidNotificationCommand, schedule: NotificationSchedule): Result<Unit> {
        NtkLog.d(TAG) { "[invoke] command: ${command.logSafeDescription()}, schedule: $schedule" }
        return runCatching { repository.schedule(command, schedule) }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.ScheduleNotificationUseCase" }
}

/**
 * Use case for canceling a specific scheduled notification.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class CancelScheduledNotificationUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(id: Int, tag: String? = null): Result<Unit> {
        NtkLog.d(TAG) { "[invoke] id: $id, tag: $tag" }
        return runCatching { repository.cancelScheduled(id, tag) }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.CancelScheduledNotificationUseCase" }
}

/**
 * Use case for canceling all scheduled notifications.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class CancelAllScheduledNotificationsUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(): Result<Unit> {
        NtkLog.d(TAG) { "[invoke]" }
        return runCatching { repository.cancelAllScheduled() }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.CancelAllScheduledNotificationsUseCase" }
}

/**
 * Use case for restoring previously scheduled notifications, mainly after reboot.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class RestoreScheduledNotificationsUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(): Result<Unit> {
        NtkLog.d(TAG) { "[invoke]" }
        return runCatching { repository.restoreScheduled() }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.RestoreScheduledNotificationsUseCase" }
}

/**
 * Use case for checking whether a schedule with `persistAcrossBoot` is saved.
 */
internal class IsNotificationScheduledUseCase(private val repository: NotificationCommandRepository) {
    operator fun invoke(id: Int, tag: String? = null): Boolean {
        NtkLog.d(TAG) { "[invoke] id: $id, tag: $tag" }
        return repository.isScheduled(id, tag)
    }
    companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.IsNotificationScheduledUseCase" }
}
