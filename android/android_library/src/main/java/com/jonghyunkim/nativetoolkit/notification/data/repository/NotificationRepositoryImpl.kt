package com.jonghyunkim.nativetoolkit.notification.data.repository

import android.Manifest
import android.annotation.SuppressLint
import android.app.AlarmManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationChannelGroup
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.ImageDecoder
import android.graphics.drawable.BitmapDrawable
import android.graphics.drawable.Drawable
import android.os.Build
import android.widget.RemoteViews
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.app.Person
import androidx.core.content.ContextCompat
import androidx.core.graphics.drawable.IconCompat
import androidx.core.graphics.createBitmap
import androidx.core.net.toUri
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationAction
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationPlatformOptions
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidPendingIntentRequest
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidPendingIntentType
import com.jonghyunkim.nativetoolkit.notification.application.model.RemoteViewAction
import com.jonghyunkim.nativetoolkit.notification.application.model.logSafeDescription
import com.jonghyunkim.nativetoolkit.notification.application.port.AndroidNotificationRuntimeRepository
import com.jonghyunkim.nativetoolkit.notification.application.port.NotificationCommandRepository
import com.jonghyunkim.nativetoolkit.notification.domain.error.NotificationDomainError
import com.jonghyunkim.nativetoolkit.notification.domain.model.ActiveNotification
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationCallType
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationCustomViewStyleData
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationChannel as DomainNotificationChannel
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSchedule
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationStyle
import android.util.Log
import java.io.IOException

internal class NotificationRepositoryImpl(context: Context) :
    NotificationCommandRepository,
    AndroidNotificationRuntimeRepository {

    private val appContext: Context = context.applicationContext
    private val notificationManager =
        appContext.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
    private val alarmManager = appContext.getSystemService(Context.ALARM_SERVICE) as AlarmManager
    private val scheduleStore = JsonNotificationScheduleStore(appContext)

    override fun hasPermission(): Boolean {
        NtkLog.d(TAG) { "[hasPermission]" }
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            ContextCompat.checkSelfPermission(
                appContext,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
        } else {
            true
        }
    }

    override fun areNotificationsEnabled(): Boolean {
        NtkLog.d(TAG) { "[areNotificationsEnabled]" }
        return NotificationManagerCompat.from(appContext).areNotificationsEnabled()
    }

    override fun send(command: AndroidNotificationCommand) {
        NtkLog.d(TAG) { "[send] command: ${command.logSafeDescription()}" }
        ScheduleTestHooks.beforeSend?.invoke(command)
        post(command, buildAllowed(command))
    }

    override fun update(command: AndroidNotificationCommand) {
        NtkLog.d(TAG) { "[update] command: ${command.logSafeDescription()}" }
        post(command, buildAllowed(command))
    }

    override fun cancel(id: Int, tag: String?) {
        NtkLog.d(TAG) { "[cancel] id: $id, tag: $tag" }
        if (tag.isNullOrBlank()) {
            notificationManager.cancel(id)
        } else {
            notificationManager.cancel(tag, id)
        }
    }

    override fun cancelAll() {
        NtkLog.d(TAG) { "[cancelAll]" }
        notificationManager.cancelAll()
    }

    override fun createChannel(channel: DomainNotificationChannel) {
        NtkLog.d(TAG) { "[createChannel] channel: $channel" }
        channel.groupId?.takeIf { it.isNotBlank() }?.let { groupId ->
            val groupName = channel.groupName ?: groupId
            notificationManager.createNotificationChannelGroup(
                NotificationChannelGroup(groupId, groupName)
            )
        }

        val notificationChannel = NotificationChannel(
            channel.id,
            channel.name,
            normalizeChannelImportance(channel.importance)
        ).apply {
            description = channel.description
            setShowBadge(channel.showBadge)
            enableLights(channel.enableLights)
            channel.lightColor?.let(::setLightColor)
            enableVibration(channel.enableVibration)
            vibrationPattern = channel.vibrationPattern?.toLongArray()
            lockscreenVisibility = normalizeVisibility(channel.lockscreenVisibility)
            group = channel.groupId
            channel.soundUri?.let { setSound(it.toUri(), null) }
        }
        notificationManager.createNotificationChannel(notificationChannel)
    }

    override fun createChannels(channels: List<DomainNotificationChannel>) {
        NtkLog.d(TAG) { "[createChannels] channels: $channels" }
        channels.forEach(::createChannel)
    }

    override fun deleteChannel(channelId: String) {
        NtkLog.d(TAG) { "[deleteChannel] channelId: $channelId" }
        notificationManager.deleteNotificationChannel(channelId)
    }

    override fun schedule(command: AndroidNotificationCommand, schedule: NotificationSchedule): Boolean {
        NtkLog.d(TAG) { "[schedule] command: ${command.logSafeDescription()}, schedule: $schedule" }
        val id = command.content.id
        val tag = command.content.tag
        if (schedule.triggerAtMillis <= System.currentTimeMillis()) {
            // Shown now, in place of an earlier schedule. Without the permission this throws and leaves that schedule.
            // Built before the lock: an image is read from the app's ContentProvider, which may call this API itself.
            ScheduleTestHooks.beforeSend?.invoke(command)
            val notification = buildAllowed(command)
            ScheduleLock.withLock {
                post(command, notification)
                alarmManager.cancel(createSchedulePendingIntent(id, tag))
                scheduleStore.remove(id, tag)
            }
            return true
        }

        val generation = ScheduleIdentity.newGeneration()
        val entry = if (schedule.persistAcrossBoot) {
            JsonNotificationScheduleStore.newEntry(appContext, command, schedule, generation)
        } else {
            null
        }
        ScheduleLock.withLock {
            scheduleAlarm(schedule, createSchedulePendingIntent(command, generation))
            if (entry != null) {
                scheduleStore.put(entry)
            } else {
                scheduleStore.remove(id, tag)
            }
        }
        return true
    }

    override fun cancelScheduled(id: Int, tag: String?) {
        NtkLog.d(TAG) { "[cancelScheduled] id: $id, tag: $tag" }
        ScheduleLock.withLock {
            alarmManager.cancel(createSchedulePendingIntent(id, tag))
            scheduleStore.remove(id, tag)
        }
    }

    override fun cancelAllScheduled() {
        NtkLog.d(TAG) { "[cancelAllScheduled]" }
        ScheduleLock.withLock {
            scheduleStore.loadAll().forEach { entry ->
                alarmManager.cancel(createSchedulePendingIntent(entry.command.content.id, entry.command.content.tag))
            }
            scheduleStore.clear()
        }
    }

    override fun isScheduled(id: Int, tag: String?): Boolean {
        NtkLog.d(TAG) { "[isScheduled] id: $id, tag: $tag" }
        return scheduleStore.get(id, tag) != null
    }

    override fun restoreScheduled() {
        NtkLog.d(TAG) { "[restoreScheduled]" }
        val now = System.currentTimeMillis()
        var writeFailure: IOException? = null
        scheduleStore.loadAll().forEach { entry ->
            val id = entry.command.content.id
            val tag = entry.command.content.tag
            try {
                if (entry.schedule.triggerAtMillis <= now) {
                    // Skip the entry when it was canceled or scheduled again meanwhile.
                    if (!isStillSaved(entry)) return@forEach
                    try {
                        send(entry.command)
                    } catch (_: NotificationDomainError.PermissionDenied) {
                        Log.w(TAG, "[restoreScheduled] not shown: notifications are not allowed; id: $id, tag: $tag")
                    }
                    scheduleStore.removeIfGeneration(id, tag, entry.generation)
                } else {
                    ScheduleLock.withLock {
                        if (!isStillSaved(entry)) return@withLock
                        if (entry.lossy && isAlarmAlive(entry)) {
                            NtkLog.d(TAG) { "[restoreScheduled] keeping the live Alarm of a lossy entry; id: $id, tag: $tag" }
                            return@withLock
                        }
                        scheduleAlarm(entry.schedule, createSchedulePendingIntent(entry.command, entry.generation))
                    }
                }
            } catch (e: IOException) {
                Log.e(TAG, "[restoreScheduled] could not write the saved schedule; id: $id, tag: $tag", e)
                writeFailure = e
            }
        }
        writeFailure?.let { throw it }
    }

    private fun isStillSaved(entry: ScheduledNotificationEntry): Boolean {
        NtkLog.d(TAG) { "[isStillSaved] id: ${entry.command.content.id}, tag: ${entry.command.content.tag}, generation: ${entry.generation}" }
        return scheduleStore.get(entry.command.content.id, entry.command.content.tag)?.generation == entry.generation
    }

    // The Alarm set in this install and this boot is still alive (Kotlin API design 8.6).
    private fun isAlarmAlive(entry: ScheduledNotificationEntry): Boolean {
        NtkLog.d(TAG) { "[isAlarmAlive] installId: ${entry.installId}, bootCount: ${entry.bootCount}" }
        return ScheduleIdentity.isAlarmAlive(
            entryInstallId = entry.installId,
            entryBootCount = entry.bootCount,
            installId = ScheduleIdentity.installId(appContext),
            bootCount = ScheduleIdentity.bootCount(appContext)
        )
    }

    override fun getActive(): List<ActiveNotification> {
        NtkLog.d(TAG) { "[getActive]" }
        return notificationManager.activeNotifications.map { statusBarNotification ->
            val notification = statusBarNotification.notification
            ActiveNotification(
                id = statusBarNotification.id,
                tag = statusBarNotification.tag,
                channelId = notification.channelId,
                title = notification.extras.getCharSequence(Notification.EXTRA_TITLE)?.toString(),
                message = notification.extras.getCharSequence(Notification.EXTRA_TEXT)?.toString(),
                isOngoing = notification.flags and Notification.FLAG_ONGOING_EVENT != 0,
                groupKey = statusBarNotification.groupKey
            )
        }
    }

    override fun build(command: AndroidNotificationCommand): Notification {
        NtkLog.d(TAG) { "[build] command: ${command.logSafeDescription()}" }
        val content = command.content
        val platform = command.platformOptions
        createChannel(content.channel)

        return NotificationCompat.Builder(appContext, content.channel.id).apply {
            setContentTitle(content.title)
            setContentText(content.message)
            setSmallIcon(content.smallIconResId ?: android.R.drawable.ic_dialog_info)
            setPriority(content.priority)
            setAutoCancel(content.autoCancel)
            setOngoing(content.ongoing)
            setShowWhen(content.showTimestamp)
            setVisibility(normalizeVisibility(content.visibility))
            setGroupAlertBehavior(content.groupAlertBehavior)
            setOnlyAlertOnce(content.onlyAlertOnce)
            setLocalOnly(content.localOnly)
            setSilent(content.silent)
            setUsesChronometer(content.usesChronometer)

            platform.contentIntent?.let { setContentIntent(createPendingIntent(it)) }
            platform.deleteIntent?.let { setDeleteIntent(createPendingIntent(it)) }
            platform.fullScreenIntent?.let { setFullScreenIntent(createPendingIntent(it), true) }
            content.subText?.let(::setSubText)
            platform.largeIconBitmap?.let(::setLargeIcon)
            content.largeIconResId?.let { resId -> loadBitmapFromResource(resId)?.let(::setLargeIcon) }
            content.timestampMillis?.let(::setWhen)
            content.soundUri?.let { setSound(it.toUri()) }
            content.category?.let(::setCategory)
            if (content.category == NotificationCompat.CATEGORY_CALL) {
                setForegroundServiceBehavior(NotificationCompat.FOREGROUND_SERVICE_IMMEDIATE)
            }
            content.color?.let(::setColor)
            content.number?.let(::setNumber)
            content.ticker?.let(::setTicker)
            content.groupKey?.let(::setGroup)
            if (content.isGroupSummary) {
                setGroupSummary(true)
            }
            content.sortKey?.let(::setSortKey)
            content.timeoutAfterMillis?.let(::setTimeoutAfter)
            content.progress?.let { progress ->
                setProgress(progress.max, progress.current, progress.indeterminate)
            }
            platform.actions.forEach { action -> addNotificationAction(action) }
            applyStyle(content.style, platform)
        }.build()
    }

    override fun startForeground(
        service: Service,
        command: AndroidNotificationCommand,
        foregroundServiceType: Int?
    ) {
        NtkLog.d(TAG) { "[startForeground] id: ${command.content.id}, foregroundServiceType: $foregroundServiceType" }
        val notification = build(command)
        if (foregroundServiceType != null) {
            service.startForeground(command.content.id, notification, foregroundServiceType)
        } else {
            service.startForeground(command.content.id, notification)
        }
    }

    override fun updateForeground(
        service: Service,
        command: AndroidNotificationCommand,
        foregroundServiceType: Int?
    ) {
        NtkLog.d(TAG) { "[updateForeground] id: ${command.content.id}, foregroundServiceType: $foregroundServiceType" }
        startForeground(service, command, foregroundServiceType)
    }

    override fun stopForeground(service: Service, removeNotification: Boolean) {
        NtkLog.d(TAG) { "[stopForeground] removeNotification: $removeNotification" }
        service.stopForeground(
            if (removeNotification) Service.STOP_FOREGROUND_REMOVE else Service.STOP_FOREGROUND_DETACH
        )
    }

    private fun buildAllowed(command: AndroidNotificationCommand): Notification {
        NtkLog.d(TAG) { "[buildAllowed] id: ${command.content.id}" }
        if (!areNotificationsEnabled() || !hasPermission()) throw NotificationDomainError.PermissionDenied
        return build(command)
    }

    private fun post(command: AndroidNotificationCommand, notification: Notification) {
        NtkLog.d(TAG) { "[post] id: ${command.content.id}" }
        val content = command.content
        if (content.tag.isNullOrBlank()) {
            notificationManager.notify(content.id, notification)
        } else {
            notificationManager.notify(content.tag, content.id, notification)
        }
    }

    // Request code 0: the data URI tells schedules apart (Kotlin API design 8.6).
    private fun createSchedulePendingIntent(command: AndroidNotificationCommand, generation: Long): PendingIntent {
        NtkLog.d(TAG) { "[createSchedulePendingIntent] command: ${command.logSafeDescription()}, generation: $generation" }
        return PendingIntent.getBroadcast(
            appContext,
            0,
            ScheduledAlarmExtras.intent(appContext, command, generation),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
    }

    private fun createSchedulePendingIntent(id: Int, tag: String?): PendingIntent {
        NtkLog.d(TAG) { "[createSchedulePendingIntent] id: $id, tag: $tag" }
        return PendingIntent.getBroadcast(
            appContext,
            0,
            NotificationSchedulerSupport.scheduleIntent(appContext, id, tag),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
    }

    @SuppressLint("ScheduleExactAlarm")
    private fun scheduleAlarm(
        schedule: NotificationSchedule,
        pendingIntent: PendingIntent
    ) {
        NtkLog.d(TAG) { "[scheduleAlarm] schedule: $schedule" }
        ScheduleTestHooks.beforeAlarm?.invoke()
        val exactAllowed = alarmManager.canScheduleExactAlarms()
        when {
            schedule.exact && schedule.allowWhileIdle && exactAllowed -> {
                alarmManager.setExactAndAllowWhileIdle(
                    schedule.alarmType,
                    schedule.triggerAtMillis,
                    pendingIntent
                )
            }
            schedule.exact && exactAllowed -> {
                alarmManager.setExact(
                    schedule.alarmType,
                    schedule.triggerAtMillis,
                    pendingIntent
                )
            }
            schedule.allowWhileIdle -> {
                alarmManager.setAndAllowWhileIdle(
                    schedule.alarmType,
                    schedule.triggerAtMillis,
                    pendingIntent
                )
            }
            else -> {
                alarmManager.set(
                    schedule.alarmType,
                    schedule.triggerAtMillis,
                    pendingIntent
                )
            }
        }
    }

    private fun createPendingIntent(request: AndroidPendingIntentRequest): PendingIntent {
        val flags = request.flags or if (request.mutable) PendingIntent.FLAG_MUTABLE else PendingIntent.FLAG_IMMUTABLE
        return when (request.type) {
            AndroidPendingIntentType.ACTIVITY -> PendingIntent.getActivity(
                appContext,
                request.requestCode,
                request.intent,
                flags
            )
            AndroidPendingIntentType.BROADCAST -> PendingIntent.getBroadcast(
                appContext,
                request.requestCode,
                request.intent,
                flags
            )
            AndroidPendingIntentType.SERVICE -> PendingIntent.getService(
                appContext,
                request.requestCode,
                request.intent,
                flags
            )
            AndroidPendingIntentType.FOREGROUND_SERVICE -> PendingIntent.getForegroundService(
                appContext,
                request.requestCode,
                request.intent,
                flags
            )
        }
    }

    private fun NotificationCompat.Builder.addNotificationAction(action: AndroidNotificationAction) {
        addAction(
            NotificationCompat.Action.Builder(
                action.iconResId,
                action.title,
                createPendingIntent(action.pendingIntent)
            )
                .setAllowGeneratedReplies(action.allowGeneratedReplies)
                .setSemanticAction(action.semanticAction)
                .setContextual(action.contextual)
                .setShowsUserInterface(action.showsUserInterface)
                .build()
        )
    }

    private fun NotificationCompat.Builder.applyStyle(
        style: NotificationStyle,
        platform: AndroidNotificationPlatformOptions
    ) {
        when (style) {
            NotificationStyle.Default -> Unit
            is NotificationStyle.BigText -> {
                setStyle(
                    NotificationCompat.BigTextStyle()
                        .bigText(style.bigText)
                        .also { builder ->
                            style.summaryText?.let(builder::setSummaryText)
                            style.bigContentTitle?.let(builder::setBigContentTitle)
                        }
                )
            }
            is NotificationStyle.Inbox -> {
                setStyle(
                    NotificationCompat.InboxStyle()
                        .also { builder ->
                            style.lines.forEach(builder::addLine)
                            style.summaryText?.let(builder::setSummaryText)
                            style.bigContentTitle?.let(builder::setBigContentTitle)
                        }
                )
            }
            is NotificationStyle.BigPicture -> {
                val picture = style.pictureResId?.let(::loadBitmapFromResource)
                    ?: style.pictureUriString?.let(::loadBitmapFromUri)
                if (picture != null) {
                    setStyle(
                        NotificationCompat.BigPictureStyle()
                            .bigPicture(picture)
                            .also { builder ->
                                style.summaryText?.let(builder::setSummaryText)
                                style.bigContentTitle?.let(builder::setBigContentTitle)
                                when {
                                    style.hideExpandedLargeIcon -> builder.bigLargeIcon(null as Bitmap?)
                                    style.largeIconResId != null -> builder.bigLargeIcon(loadBitmapFromResource(style.largeIconResId))
                                }
                            }
                    )
                }
            }
            is NotificationStyle.Messaging -> {
                val styleBuilder = NotificationCompat.MessagingStyle(
                    Person.Builder().setName(style.userDisplayName).build()
                ).also { builder ->
                    style.messages.forEach { message ->
                        builder.addMessage(
                            NotificationCompat.MessagingStyle.Message(
                                message.text,
                                message.timestampMillis,
                                message.senderName?.let { sender -> Person.Builder().setName(sender).build() }
                            )
                        )
                    }
                    style.conversationTitle?.let(builder::setConversationTitle)
                    style.isGroupConversation?.let(builder::setGroupConversation)
                }
                setStyle(styleBuilder)
            }
            is NotificationStyle.Media -> {
                // androidx.media is deprecated for androidx.media3, whose style needs a media session.
                @Suppress("DEPRECATION")
                val mediaStyle = androidx.media.app.NotificationCompat.MediaStyle()
                style.compactActionIndices
                    .filter { it in 0 until platform.actions.size }
                    .takeIf { it.isNotEmpty() }
                    ?.toIntArray()
                    ?.let { mediaStyle.setShowActionsInCompactView(*it) }
                setStyle(mediaStyle)
            }
            is NotificationStyle.DecoratedCustomView -> {
                val actions = platform.customViewOptions?.viewActions.orEmpty()
                setCustomContentView(buildRemoteViews(style.customView, viewActions = actions))
                style.customView.bigLayoutResId?.let { layoutResId ->
                    setCustomBigContentView(buildRemoteViews(style.customView, layoutResId, actions))
                }
                setStyle(NotificationCompat.DecoratedCustomViewStyle())
            }
            is NotificationStyle.DecoratedMediaCustomView -> {
                val actions = platform.customViewOptions?.viewActions.orEmpty()
                setCustomContentView(buildRemoteViews(style.customView, viewActions = actions))
                style.customView.bigLayoutResId?.let { layoutResId ->
                    setCustomBigContentView(buildRemoteViews(style.customView, layoutResId, actions))
                }
                // Deprecated as MediaStyle above.
                @Suppress("DEPRECATION")
                val mediaStyle = androidx.media.app.NotificationCompat.DecoratedMediaCustomViewStyle()
                style.compactActionIndices
                    .filter { it in 0 until platform.actions.size }
                    .takeIf { it.isNotEmpty() }
                    ?.toIntArray()
                    ?.let { mediaStyle.setShowActionsInCompactView(*it) }
                setStyle(mediaStyle)
            }
            is NotificationStyle.Call -> {
                buildCallStyle(style, platform)?.let(::setStyle)
            }
        }
    }

    private fun buildRemoteViews(
        styleData: NotificationCustomViewStyleData,
        layoutResId: Int = styleData.layoutResId,
        viewActions: List<RemoteViewAction> = emptyList()
    ): RemoteViews {
        NtkLog.d(TAG) { "[buildRemoteViews] layoutResId: $layoutResId, viewActions.size: ${viewActions.size}" }
        return RemoteViews(appContext.packageName, layoutResId).apply {
            viewActions.forEach { action ->
                when (action) {
                    is RemoteViewAction.SetText -> setTextViewText(action.viewId, action.text)
                    is RemoteViewAction.SetImage -> setImageViewResource(action.viewId, action.resId)
                    is RemoteViewAction.SetClickIntent -> setOnClickPendingIntent(action.viewId, createPendingIntent(action.pendingIntent))
                }
            }
        }
    }

    private fun buildCallStyle(
        style: NotificationStyle.Call,
        platform: AndroidNotificationPlatformOptions
    ): NotificationCompat.CallStyle? {
        val personBuilder = Person.Builder().setName(style.person.name)
        style.person.avatarResId?.let { avatarResId ->
            personBuilder.setIcon(IconCompat.createWithResource(appContext, avatarResId))
        }
        val person = personBuilder.build()
        val callOptions = platform.callStyleOptions ?: return null

        val callStyle = when (style.callType) {
            NotificationCallType.INCOMING -> {
                val declineIntent = callOptions.declineIntent ?: return null
                val answerIntent = callOptions.answerIntent ?: return null
                NotificationCompat.CallStyle.forIncomingCall(
                    person,
                    createPendingIntent(declineIntent),
                    createPendingIntent(answerIntent)
                )
            }
            NotificationCallType.ONGOING -> {
                val hangUpIntent = callOptions.hangUpIntent ?: return null
                NotificationCompat.CallStyle.forOngoingCall(
                    person,
                    createPendingIntent(hangUpIntent)
                )
            }
            NotificationCallType.SCREENING -> {
                val hangUpIntent = callOptions.hangUpIntent ?: return null
                val answerIntent = callOptions.answerIntent ?: return null
                NotificationCompat.CallStyle.forScreeningCall(
                    person,
                    createPendingIntent(hangUpIntent),
                    createPendingIntent(answerIntent)
                )
            }
        }

        return callStyle
            .setIsVideo(style.isVideo)
            .also { builder ->
                style.verificationText?.let(builder::setVerificationText)
            }
    }

    private fun loadBitmapFromResource(resId: Int): Bitmap? {
        return runCatching {
            ContextCompat.getDrawable(appContext, resId)?.toBitmapSafely()
                ?: BitmapFactory.decodeResource(appContext.resources, resId)
        }.getOrNull()
    }

    private fun Drawable.toBitmapSafely(): Bitmap? {
        val bitmapDrawable = this as? BitmapDrawable
        if (bitmapDrawable?.bitmap != null) {
            return bitmapDrawable.bitmap
        }

        val width = intrinsicWidth.takeIf { it > 0 } ?: 1
        val height = intrinsicHeight.takeIf { it > 0 } ?: 1
        val bitmap = createBitmap(width, height, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(bitmap)
        setBounds(0, 0, canvas.width, canvas.height)
        draw(canvas)
        return bitmap
    }

    private fun loadBitmapFromUri(uriString: String): Bitmap? {
        return runCatching {
            ImageDecoder.decodeBitmap(
                ImageDecoder.createSource(appContext.contentResolver, uriString.toUri())
            )
        }.getOrNull()
    }

    private fun normalizeChannelImportance(importance: Int): Int {
        return when (importance) {
            NotificationManager.IMPORTANCE_UNSPECIFIED,
            NotificationManager.IMPORTANCE_NONE,
            NotificationManager.IMPORTANCE_MIN,
            NotificationManager.IMPORTANCE_LOW,
            NotificationManager.IMPORTANCE_DEFAULT,
            NotificationManager.IMPORTANCE_HIGH -> importance
            else -> NotificationManager.IMPORTANCE_DEFAULT
        }
    }

    private fun normalizeVisibility(visibility: Int): Int {
        return when (visibility) {
            NotificationCompat.VISIBILITY_PUBLIC,
            NotificationCompat.VISIBILITY_PRIVATE,
            NotificationCompat.VISIBILITY_SECRET -> visibility
            else -> NotificationCompat.VISIBILITY_PUBLIC
        }
    }

    companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.notification.data.repository.NotificationRepositoryImpl"
    }
}
