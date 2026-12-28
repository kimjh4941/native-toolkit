package com.jonghyunkim.nativetoolkit.notification.application.usecase

import com.jonghyunkim.nativetoolkit.notification.application.port.NotificationCommandRepository

/**
 * The notification operations of the library, one use case each. `AndroidNotificationManager` uses them; the deprecated
 * `NotificationUseCases` hands out the same ones.
 *
 * @param repository Executes the operations.
 */
internal class NotificationOperations(repository: NotificationCommandRepository) {
    val show = ShowNotificationUseCase(repository)
    val update = UpdateNotificationUseCase(repository)
    val cancel = CancelNotificationUseCase(repository)
    val cancelAll = CancelAllNotificationsUseCase(repository)

    val schedule = ScheduleNotificationUseCase(repository)
    val cancelScheduled = CancelScheduledNotificationUseCase(repository)
    val cancelAllScheduled = CancelAllScheduledNotificationsUseCase(repository)
    val restoreScheduled = RestoreScheduledNotificationsUseCase(repository)
    val isScheduled = IsNotificationScheduledUseCase(repository)

    val createChannel = CreateNotificationChannelUseCase(repository)
    val createChannels = CreateNotificationChannelsUseCase(repository)
    val deleteChannel = DeleteNotificationChannelUseCase(repository)

    val hasPermission = HasNotificationPermissionUseCase(repository)
    val areNotificationsEnabled = AreNotificationsEnabledUseCase(repository)
    val getActive = GetActiveNotificationsUseCase(repository)
}
