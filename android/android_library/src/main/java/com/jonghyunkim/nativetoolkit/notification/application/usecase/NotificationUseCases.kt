package com.jonghyunkim.nativetoolkit.notification.application.usecase

import android.content.Context
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * The notification operations of 1.x, one use case each.
 *
 * Deprecated since 3.0.0: use `AndroidNotificationManager`, which has the same operations. It still works, and a later
 * major version removes it.
 */
@Deprecated("Use AndroidNotificationManager.getInstance(context)")
public class NotificationUseCases internal constructor(private val operations: NotificationOperations) {
    public val show: ShowNotificationUseCase = operations.show
    public val update: UpdateNotificationUseCase = operations.update
    public val cancel: CancelNotificationUseCase = operations.cancel
    public val cancelAll: CancelAllNotificationsUseCase = operations.cancelAll

    public val schedule: ScheduleNotificationUseCase = operations.schedule
    public val cancelScheduled: CancelScheduledNotificationUseCase = operations.cancelScheduled
    public val cancelAllScheduled: CancelAllScheduledNotificationsUseCase = operations.cancelAllScheduled
    public val restoreScheduled: RestoreScheduledNotificationsUseCase = operations.restoreScheduled

    public val createChannel: CreateNotificationChannelUseCase = operations.createChannel
    public val createChannels: CreateNotificationChannelsUseCase = operations.createChannels
    public val deleteChannel: DeleteNotificationChannelUseCase = operations.deleteChannel

    public val hasPermission: HasNotificationPermissionUseCase = operations.hasPermission
    public val areNotificationsEnabled: AreNotificationsEnabledUseCase = operations.areNotificationsEnabled
    public val getActive: GetActiveNotificationsUseCase = operations.getActive

    /**
     * Returns whether a schedule with `persistAcrossBoot` is saved for [id] and [tag].
     *
     * @param context Not used: the schedules are those of the app.
     * @param id The notification ID.
     * @param tag The notification tag.
     */
    public fun isScheduled(context: Context, id: Int, tag: String? = null): Boolean {
        NtkLog.d(TAG) { "[isScheduled] context: $context, id: $id, tag: $tag" }
        return operations.isScheduled(id, tag)
    }

    private companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.NotificationUseCases"
    }
}
