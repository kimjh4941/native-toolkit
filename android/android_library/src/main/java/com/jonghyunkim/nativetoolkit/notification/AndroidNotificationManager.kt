package com.jonghyunkim.nativetoolkit.notification

import android.content.Context
import com.jonghyunkim.nativetoolkit.common.event.EventHub
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.application.model.logSafeDescription
import com.jonghyunkim.nativetoolkit.notification.application.port.NotificationSettingsPort
import com.jonghyunkim.nativetoolkit.notification.application.usecase.CanScheduleExactAlarmsUseCase
import com.jonghyunkim.nativetoolkit.notification.application.usecase.CancelNotificationPermissionRequestUseCase
import com.jonghyunkim.nativetoolkit.notification.application.usecase.NotificationOperations
import com.jonghyunkim.nativetoolkit.notification.application.usecase.OpenNotificationSettingsUseCase
import com.jonghyunkim.nativetoolkit.notification.application.usecase.RequestNotificationPermissionUseCase
import com.jonghyunkim.nativetoolkit.notification.data.repository.NotificationUseCasesFactory
import com.jonghyunkim.nativetoolkit.notification.domain.error.PermissionRequestDomainError
import com.jonghyunkim.nativetoolkit.notification.domain.model.ActiveNotification
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationChannel
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSchedule
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSettingsOpenResult
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSettingsTarget
import com.jonghyunkim.nativetoolkit.notification.domain.model.PermissionRequestResult
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationEvents
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationInteraction
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationShown
import com.jonghyunkim.nativetoolkit.notification.presentation.permission.FragmentPermissionRequester
import com.jonghyunkim.nativetoolkit.notification.presentation.progress.ProgressForegroundStarter
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException
import kotlinx.coroutines.suspendCancellableCoroutine

/**
 * The entry point for notifications (Kotlin API design 6.3).
 *
 * The existing operations take the same arguments and give the same results and exceptions as
 * the use cases of 1.x. This class only delegates; it keeps the Application Context only.
 *
 * @param appContext The Application Context.
 * @param operations The notification operations.
 * @param requestPermissionUseCase Requests the notification permission.
 * @param cancelPermissionRequestUseCase Cancels a permission request.
 * @param settingsPort Builds the settings port that opens screens from a Context.
 */
public class AndroidNotificationManager internal constructor(
    private val appContext: Context,
    private val operations: NotificationOperations,
    private val requestPermissionUseCase: RequestNotificationPermissionUseCase,
    private val cancelPermissionRequestUseCase: CancelNotificationPermissionRequestUseCase,
    private val settingsPort: (Context) -> NotificationSettingsPort
) {

    /** Taps, actions and dismissals of notifications built with `NotificationEventIntents`. Main thread. */
    public val interactions: EventHub<NotificationInteraction> get() = NotificationEvents.interactions

    /** Scheduled notifications that were shown. Main thread. */
    public val shown: EventHub<NotificationShown> get() = NotificationEvents.shown

    /**
     * Shows a notification.
     *
     * @param command The notification.
     * @return The failure is `NotificationDomainError.PermissionDenied` when the app may not show notifications.
     */
    public fun show(command: AndroidNotificationCommand): Result<Unit> {
        NtkLog.d(TAG) { "[show] command: ${command.logSafeDescription()}" }
        return operations.show(command)
    }

    /**
     * Updates a notification.
     *
     * @param command The notification.
     * @return The failure is `NotificationDomainError.PermissionDenied` when the app may not show notifications.
     */
    public fun update(command: AndroidNotificationCommand): Result<Unit> {
        NtkLog.d(TAG) { "[update] command: ${command.logSafeDescription()}" }
        return operations.update(command)
    }

    /**
     * Removes a notification.
     *
     * @param id The notification ID.
     * @param tag The notification tag.
     */
    public fun cancel(id: Int, tag: String? = null): Result<Unit> {
        NtkLog.d(TAG) { "[cancel] id: $id, tag: $tag" }
        return operations.cancel(id, tag)
    }

    /** Removes every notification of the app. */
    public fun cancelAll(): Result<Unit> {
        NtkLog.d(TAG) { "[cancelAll]" }
        return operations.cancelAll()
    }

    /**
     * Creates a channel.
     *
     * @param channel The channel.
     */
    public fun createChannel(channel: NotificationChannel): Result<Unit> {
        NtkLog.d(TAG) { "[createChannel] channel: $channel" }
        return operations.createChannel(channel)
    }

    /**
     * Creates channels.
     *
     * @param channels The channels.
     */
    public fun createChannels(channels: List<NotificationChannel>): Result<Unit> {
        NtkLog.d(TAG) { "[createChannels] channels: $channels" }
        return operations.createChannels(channels)
    }

    /**
     * Deletes a channel.
     *
     * @param channelId The channel ID.
     */
    public fun deleteChannel(channelId: String): Result<Unit> {
        NtkLog.d(TAG) { "[deleteChannel] channelId: $channelId" }
        return operations.deleteChannel(channelId)
    }

    /**
     * Schedules a notification. Saving a schedule with `persistAcrossBoot` finishes before this
     * returns, so calling it on the main thread may wait for another thread's write.
     *
     * A time that has passed shows the notification now, in place of an earlier schedule of the same id and tag. A
     * later time needs no notification permission yet: when the time comes and the app may not show notifications,
     * nothing is shown and [shown] reports nothing.
     *
     * @param command The notification.
     * @param schedule When and how.
     * @return For a time that has passed, the failure is `NotificationDomainError.PermissionDenied` when the app may not
     *   show notifications; an earlier schedule stays then.
     */
    public fun schedule(command: AndroidNotificationCommand, schedule: NotificationSchedule): Result<Unit> {
        NtkLog.d(TAG) { "[schedule] command: ${command.logSafeDescription()}, schedule: $schedule" }
        return operations.schedule(command, schedule)
    }

    /**
     * Cancels a schedule.
     *
     * @param id The notification ID.
     * @param tag The notification tag.
     */
    public fun cancelScheduled(id: Int, tag: String? = null): Result<Unit> {
        NtkLog.d(TAG) { "[cancelScheduled] id: $id, tag: $tag" }
        return operations.cancelScheduled(id, tag)
    }

    /** Cancels every saved schedule. */
    public fun cancelAllScheduled(): Result<Unit> {
        NtkLog.d(TAG) { "[cancelAllScheduled]" }
        return operations.cancelAllScheduled()
    }

    /** Restores the saved schedules, as the library does after a reboot or an update. */
    public fun restoreScheduled(): Result<Unit> {
        NtkLog.d(TAG) { "[restoreScheduled]" }
        return operations.restoreScheduled()
    }

    /**
     * Returns whether a schedule with `persistAcrossBoot` is saved for [id] and [tag].
     *
     * @param id The notification ID.
     * @param tag The notification tag.
     */
    public fun isScheduled(id: Int, tag: String? = null): Boolean {
        NtkLog.d(TAG) { "[isScheduled] id: $id, tag: $tag" }
        return operations.isScheduled(id, tag)
    }

    /** Returns the notifications the app shows now. */
    public fun getActive(): List<ActiveNotification> {
        NtkLog.d(TAG) { "[getActive]" }
        return operations.getActive()
    }

    /** Returns whether the app holds the notification permission (always true on API 32 and lower). */
    public fun hasPermission(): Boolean {
        NtkLog.d(TAG) { "[hasPermission]" }
        return operations.hasPermission()
    }

    /** Returns whether notifications of the app are enabled. */
    public fun areNotificationsEnabled(): Boolean {
        NtkLog.d(TAG) { "[areNotificationsEnabled]" }
        return operations.areNotificationsEnabled()
    }

    /**
     * Starts a progress notification in a foreground service.
     *
     * @param command The notification.
     */
    public fun startProgress(command: AndroidNotificationCommand) {
        NtkLog.d(TAG) { "[startProgress] id: ${command.content.id}" }
        ProgressForegroundStarter.start(appContext, command)
    }

    /**
     * Updates the progress notification.
     *
     * @param command The notification.
     */
    public fun updateProgress(command: AndroidNotificationCommand) {
        NtkLog.d(TAG) { "[updateProgress] id: ${command.content.id}" }
        ProgressForegroundStarter.update(appContext, command)
    }

    /**
     * Ends the foreground service and shows [command] as the completed notification, when the app may show
     * notifications.
     *
     * @param command The notification.
     */
    public fun completeProgress(command: AndroidNotificationCommand) {
        NtkLog.d(TAG) { "[completeProgress] id: ${command.content.id}" }
        ProgressForegroundStarter.complete(appContext, command)
    }

    /** Ends the foreground service and removes its notification. */
    public fun stopProgress() {
        NtkLog.d(TAG) { "[stopProgress]" }
        ProgressForegroundStarter.stop(appContext)
    }

    /**
     * Requests the notification permission. Callable from any thread; [onResult] runs once on the
     * main thread, never inside this call. Requests made while one is in progress share its answer.
     *
     * @param onResult Receives the result.
     * @return The request ID, used with [cancelPermissionRequest].
     */
    public fun requestPermission(onResult: (PermissionRequestResult) -> Unit): Long {
        NtkLog.d(TAG) { "[requestPermission] onResult: $onResult" }
        return requestPermissionUseCase(onResult)
    }

    /**
     * Requests the notification permission and waits for the answer. Cancelling the coroutine
     * cancels the request.
     *
     * @return Whether the permission is granted.
     * @throws PermissionRequestDomainError.Canceled When the request ended without an answer.
     * @throws PermissionRequestDomainError.Unavailable When the system dialog could not be shown.
     */
    public suspend fun requestPermission(): Boolean {
        NtkLog.d(TAG) { "[requestPermission]" }
        return suspendCancellableCoroutine { continuation ->
            val requestId = requestPermissionUseCase { result ->
                when (result) {
                    PermissionRequestResult.Granted -> continuation.resume(true)
                    PermissionRequestResult.Denied -> continuation.resume(false)
                    is PermissionRequestResult.Canceled ->
                        continuation.resumeWithException(PermissionRequestDomainError.Canceled(result.reason))
                    is PermissionRequestResult.Failed ->
                        continuation.resumeWithException(PermissionRequestDomainError.Unavailable(result.reason))
                }
            }
            continuation.invokeOnCancellation { cancelPermissionRequestUseCase(requestId) }
        }
    }

    /**
     * Cancels a permission request. Its result becomes `Canceled(REQUESTED)` unless it already has
     * one; the system dialog stays for the other requests. Unknown IDs are ignored.
     *
     * @param requestId The ID returned by [requestPermission].
     */
    public fun cancelPermissionRequest(requestId: Long) {
        NtkLog.d(TAG) { "[cancelPermissionRequest] requestId: $requestId" }
        cancelPermissionRequestUseCase(requestId)
    }

    /** Returns whether the app may schedule exact alarms. */
    public fun canScheduleExactAlarms(): Boolean {
        NtkLog.d(TAG) { "[canScheduleExactAlarms]" }
        return CanScheduleExactAlarmsUseCase(settingsPort(appContext))()
    }

    /**
     * Opens a settings screen, falling back to the app details screen. Whether the app is in the
     * foreground is not checked.
     *
     * @param target The screen.
     * @param from The Activity to open it from; `null` opens it from the Application Context in a
     *   new task.
     */
    public fun openSettings(target: NotificationSettingsTarget, from: Context? = null): NotificationSettingsOpenResult {
        NtkLog.d(TAG) { "[openSettings] target: $target, from: $from" }
        return OpenNotificationSettingsUseCase(settingsPort(from ?: appContext))(target)
    }

    public companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.notification.AndroidNotificationManager"

        @Volatile
        private var instance: AndroidNotificationManager? = null

        /**
         * Returns the process-wide instance.
         *
         * @param context Any Context; only its Application Context is kept.
         */
        @JvmStatic
        public fun getInstance(context: Context): AndroidNotificationManager {
            NtkLog.d(TAG) { "[getInstance] context: $context" }
            return instance ?: synchronized(this) {
                instance ?: create(context.applicationContext).also { instance = it }
            }
        }

        private fun create(appContext: Context): AndroidNotificationManager {
            NtkLog.d(TAG) { "[create] appContext: $appContext" }
            val permissionPort = FragmentPermissionRequester.get(appContext)
            return AndroidNotificationManager(
                appContext = appContext,
                operations = NotificationUseCasesFactory.operations(appContext),
                requestPermissionUseCase = RequestNotificationPermissionUseCase(permissionPort),
                cancelPermissionRequestUseCase = CancelNotificationPermissionRequestUseCase(permissionPort),
                settingsPort = NotificationUseCasesFactory::settingsPort
            )
        }
    }
}
