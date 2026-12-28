package com.jonghyunkim.nativetoolkit.notification.application.usecase

import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.notification.application.port.NotificationCommandRepository
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationChannel

/**
 * Use case for creating a notification channel.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class CreateNotificationChannelUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(channel: NotificationChannel): Result<Unit> {
        NtkLog.d(TAG) { "[invoke] channel: $channel" }
        return runCatching { repository.createChannel(channel) }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.CreateNotificationChannelUseCase" }
}

/**
 * Use case for creating multiple notification channels in a batch.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class CreateNotificationChannelsUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(channels: List<NotificationChannel>): Result<Unit> {
        NtkLog.d(TAG) { "[invoke] channels: $channels" }
        return runCatching { repository.createChannels(channels) }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.CreateNotificationChannelsUseCase" }
}

/**
 * Use case for deleting a notification channel.
 *
 * @return Result of the operation. Failures are returned via [Result.failure].
 */
public class DeleteNotificationChannelUseCase internal constructor(private val repository: NotificationCommandRepository) {
    public operator fun invoke(channelId: String): Result<Unit> {
        NtkLog.d(TAG) { "[invoke] channelId: $channelId" }
        return runCatching { repository.deleteChannel(channelId) }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.DeleteNotificationChannelUseCase" }
}
