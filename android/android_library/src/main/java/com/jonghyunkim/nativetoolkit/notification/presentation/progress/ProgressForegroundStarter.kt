package com.jonghyunkim.nativetoolkit.notification.presentation.progress

import android.content.Context
import androidx.core.content.ContextCompat
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand

/** Sends the progress operations of the notification manager to [ProgressForegroundService]. */
internal object ProgressForegroundStarter {

    private const val TAG = "com.jonghyunkim.nativetoolkit.notification.presentation.progress.ProgressForegroundStarter"

    /**
     * Starts the service with a progress notification.
     *
     * @param context Any Context.
     * @param command The notification.
     */
    fun start(context: Context, command: AndroidNotificationCommand) {
        NtkLog.d(TAG) { "[start] context: $context, id: ${command.content.id}" }
        ContextCompat.startForegroundService(context, ProgressForegroundServiceIntents.createStartIntent(context, command))
    }

    /**
     * Updates the progress notification.
     *
     * @param context Any Context.
     * @param command The notification.
     */
    fun update(context: Context, command: AndroidNotificationCommand) {
        NtkLog.d(TAG) { "[update] context: $context, id: ${command.content.id}" }
        context.startService(ProgressForegroundServiceIntents.createUpdateIntent(context, command))
    }

    /**
     * Ends the service and shows the completed notification.
     *
     * @param context Any Context.
     * @param command The notification.
     */
    fun complete(context: Context, command: AndroidNotificationCommand) {
        NtkLog.d(TAG) { "[complete] context: $context, id: ${command.content.id}" }
        context.startService(ProgressForegroundServiceIntents.createCompleteIntent(context, command))
    }

    /**
     * Ends the service and removes its notification.
     *
     * @param context Any Context.
     */
    fun stop(context: Context) {
        NtkLog.d(TAG) { "[stop] context: $context" }
        context.startService(ProgressForegroundServiceIntents.createStopIntent(context))
    }
}
