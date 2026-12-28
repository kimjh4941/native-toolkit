package com.jonghyunkim.nativetoolkit.notification.application.usecase

import android.app.Notification
import android.app.Service
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.application.model.logSafeDescription
import com.jonghyunkim.nativetoolkit.notification.application.port.AndroidNotificationRuntimeRepository
import com.jonghyunkim.nativetoolkit.notification.application.port.NotificationCommandRepository

/**
 * Use case for building a notification object.
 */
internal class BuildNotificationUseCase(private val repository: AndroidNotificationRuntimeRepository) {
    operator fun invoke(command: AndroidNotificationCommand): Notification {
        NtkLog.d(TAG) { "[invoke] command: ${command.logSafeDescription()}" }
        return repository.build(command)
    }
    companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.BuildNotificationUseCase" }
}

/**
 * Use case for starting foreground mode and showing a notification.
 */
internal class StartForegroundNotificationUseCase(private val repository: AndroidNotificationRuntimeRepository) {
    operator fun invoke(
        service: Service,
        command: AndroidNotificationCommand,
        foregroundServiceType: Int? = null
    ) {
        NtkLog.d(TAG) { "[invoke] id: ${command.content.id}, foregroundServiceType: $foregroundServiceType" }
        repository.startForeground(service, command, foregroundServiceType)
    }
    companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.StartForegroundNotificationUseCase" }
}

/**
 * Use case for updating a foreground notification.
 */
internal class UpdateForegroundNotificationUseCase(private val repository: AndroidNotificationRuntimeRepository) {
    operator fun invoke(
        service: Service,
        command: AndroidNotificationCommand,
        foregroundServiceType: Int? = null
    ) {
        NtkLog.d(TAG) { "[invoke] id: ${command.content.id}, foregroundServiceType: $foregroundServiceType" }
        repository.updateForeground(service, command, foregroundServiceType)
    }
    companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.UpdateForegroundNotificationUseCase" }
}

/**
 * Use case for stopping foreground mode.
 */
internal class StopForegroundNotificationUseCase(private val repository: AndroidNotificationRuntimeRepository) {
    operator fun invoke(service: Service, removeNotification: Boolean = true) {
        NtkLog.d(TAG) { "[invoke] removeNotification: $removeNotification" }
        repository.stopForeground(service, removeNotification)
    }
    companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.notification.application.usecase.StopForegroundNotificationUseCase" }
}

/**
 * The use cases of the library's foreground services (Kotlin API design 8.14).
 *
 * @param commands Shows notifications.
 * @param runtime Starts, updates and stops foreground mode.
 */
internal class ForegroundServiceUseCases(
    commands: NotificationCommandRepository,
    runtime: AndroidNotificationRuntimeRepository
) {
    val show = ShowNotificationUseCase(commands)
    val startForeground = StartForegroundNotificationUseCase(runtime)
    val updateForeground = UpdateForegroundNotificationUseCase(runtime)
    val stopForeground = StopForegroundNotificationUseCase(runtime)
}
