package com.jonghyunkim.nativetoolkit.notification.data.repository

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.util.Log
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.application.port.NotificationCommandRepository
import com.jonghyunkim.nativetoolkit.notification.domain.error.NotificationDomainError
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationEvents
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationShown
import java.io.IOException

/**
 * Shows a scheduled notification when its Alarm fires (Kotlin API design 8.6). The class name is
 * a compatibility identifier: Alarms set by one version are delivered to the next one.
 */
internal class ScheduledNotificationReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        NtkLog.d(TAG) { "[onReceive] intent: $intent" }
        val appContext = context.applicationContext
        val generation = ScheduledAlarmExtras.generationOf(intent)
        val command: AndroidNotificationCommand = try {
            ScheduledAlarmExtras.commandOf(intent)
        } catch (e: Exception) {
            // Only the class: the message of a JSON exception repeats the text it could not read.
            Log.e(TAG, "[onReceive] cannot read the scheduled notification; not showing it: ${e.javaClass.name}")
            NotificationSchedulerSupport.idAndTagOf(intent)?.let { (id, tag) -> removeSaved(appContext, id, tag, generation) }
            return
        }

        val repository: NotificationCommandRepository = NotificationRepositoryImpl(appContext)
        val shown = try {
            repository.send(command)
            true
        } catch (_: NotificationDomainError.PermissionDenied) {
            Log.w(TAG, "[onReceive] not shown: notifications are not allowed; id: ${command.content.id}, tag: ${command.content.tag}")
            false
        }
        removeSaved(appContext, command.content.id, command.content.tag, generation)
        if (!shown) return

        NotificationEvents.shown.emit(
            NotificationShown(command.content.id, command.content.tag, command.content.channel.id)
        )
    }

    // Removes the saved schedule only when it is still the one this Alarm was set for.
    private fun removeSaved(context: Context, id: Int, tag: String?, generation: Long?) {
        NtkLog.d(TAG) { "[removeSaved] id: $id, tag: $tag, generation: $generation" }
        if (generation == null) return
        try {
            JsonNotificationScheduleStore(context).removeIfGeneration(id, tag, generation)
        } catch (e: IOException) {
            Log.e(TAG, "[removeSaved] could not remove the saved schedule; id: $id, tag: $tag", e)
        }
    }

    companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.notification.data.repository.ScheduledNotificationReceiver"
    }
}
