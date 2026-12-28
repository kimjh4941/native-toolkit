package com.jonghyunkim.nativetoolkit.notification.presentation.progress

import android.content.Context
import android.util.Log
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand

/**
 * The progress notifications of 1.x in a foreground service.
 *
 * Deprecated since 3.0.0: use `startProgress`, `updateProgress`, `completeProgress` and `stopProgress` of
 * `AndroidNotificationManager`. It still works, and a later major version removes it.
 */
@Deprecated("Use startProgress, updateProgress, completeProgress and stopProgress of AndroidNotificationManager")
public object ProgressForegroundNotifications {

    private const val TAG = "ProgressForegroundNotifications"

    /**
     * Starts the service with a progress notification.
     *
     * @param context Any Context.
     * @param command The notification.
     */
    public fun start(context: Context, command: AndroidNotificationCommand) {
        Log.d(TAG, "[start] id: ${command.content.id}")
        ProgressForegroundStarter.start(context, command)
    }

    /**
     * Updates the progress notification.
     *
     * @param context Any Context.
     * @param command The notification.
     */
    public fun update(context: Context, command: AndroidNotificationCommand) {
        Log.d(TAG, "[update] id: ${command.content.id}")
        ProgressForegroundStarter.update(context, command)
    }

    /**
     * Ends the service and shows the completed notification.
     *
     * @param context Any Context.
     * @param command The notification.
     */
    public fun complete(context: Context, command: AndroidNotificationCommand) {
        Log.d(TAG, "[complete] id: ${command.content.id}")
        ProgressForegroundStarter.complete(context, command)
    }

    /**
     * Ends the service and removes its notification.
     *
     * @param context Any Context.
     */
    public fun stop(context: Context) {
        Log.d(TAG, "[stop]")
        ProgressForegroundStarter.stop(context)
    }
}
