package com.jonghyunkim.nativetoolkit.notification.presentation.call

import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.data.repository.NotificationUseCasesFactory
import android.os.Build
import android.os.IBinder
import android.util.Log

/**
 * Service that presents CallStyle notifications in foreground mode.
 *
 * Handles intents for incoming, answer, decline, and end-call transitions.
 */
public class CallStyleForegroundService : Service() {

    private val useCases by lazy { NotificationUseCasesFactory.foregroundServiceUseCases(this) }

    private var isForegroundStarted: Boolean = false
    private var currentType: CallStyleType = CallStyleType.INCOMING
    private val callForegroundServiceType: Int? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
        ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE
    } else {
        null
    }

    override fun onBind(intent: Intent?): IBinder? {
        NtkLog.d(TAG) { "[onBind] intent: $intent" }
        return null
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val action = intent?.action ?: ACTION_STOP_CALL
        NtkLog.d(TAG) { "[onStartCommand] action=$action currentType=$currentType" }

        when (action) {
            ACTION_START_INCOMING_CALL -> showCall(CallStyleType.INCOMING)
            ACTION_START_ONGOING_CALL -> showCall(CallStyleType.ONGOING)
            ACTION_START_SCREENING_CALL -> showCall(CallStyleType.SCREENING)
            ACTION_ANSWER_CALL -> showCall(CallStyleType.ONGOING)
            ACTION_DECLINE_CALL,
            ACTION_HANG_UP_CALL,
            ACTION_STOP_CALL -> stopCall()
        }

        return START_NOT_STICKY
    }

    override fun onDestroy() {
        NtkLog.d(TAG) { "[onDestroy]" }
        isForegroundStarted = false
        super.onDestroy()
    }

    private fun showCall(type: CallStyleType) {
        NtkLog.d(TAG) { "[showCall] type: $type" }
        val command = CallStyleNotificationFactory.createCommand(this, type)
        currentType = type

        runCatching {
            startOrUpdateForeground(command, foregroundServiceType = callForegroundServiceType)
        }.recoverCatching { throwable ->
            Log.w(TAG, "[showCall] retry without specialUse foregroundServiceType for type=$type: ${NtkLog.describe(throwable)}")
            startOrUpdateForeground(command, foregroundServiceType = null)
        }.onSuccess {
            isForegroundStarted = true
        }.onFailure { throwable ->
            Log.e(TAG, "[showCall] failed for type=$type: ${NtkLog.describe(throwable)}")
            stopCall()
        }
    }

    private fun startOrUpdateForeground(
        command: AndroidNotificationCommand,
        foregroundServiceType: Int?
    ) {
        NtkLog.d(TAG) { "[startOrUpdateForeground] id: ${command.content.id}, foregroundServiceType: $foregroundServiceType" }
        if (isForegroundStarted) {
            useCases.updateForeground(this, command, foregroundServiceType)
        } else {
            useCases.startForeground(this, command, foregroundServiceType)
        }
    }

    private fun stopCall() {
        NtkLog.d(TAG) { "[stopCall]" }
        runCatching {
            if (isForegroundStarted) {
                useCases.stopForeground(this, removeNotification = true)
            }
        }
        isForegroundStarted = false
        stopSelf()
    }

    public companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleForegroundService"

        public const val ACTION_START_INCOMING_CALL: String = "native.toolkit.call.START_INCOMING"
        public const val ACTION_START_ONGOING_CALL: String = "native.toolkit.call.START_ONGOING"
        public const val ACTION_START_SCREENING_CALL: String = "native.toolkit.call.START_SCREENING"
        public const val ACTION_ANSWER_CALL: String = "native.toolkit.call.ANSWER"
        public const val ACTION_DECLINE_CALL: String = "native.toolkit.call.DECLINE"
        public const val ACTION_HANG_UP_CALL: String = "native.toolkit.call.HANG_UP"
        public const val ACTION_STOP_CALL: String = "native.toolkit.call.STOP"

        public fun createIncomingStartIntent(context: Context): Intent {
            return Intent(context, CallStyleForegroundService::class.java).apply {
                action = ACTION_START_INCOMING_CALL
            }
        }

        public fun createOngoingStartIntent(context: Context): Intent {
            return Intent(context, CallStyleForegroundService::class.java).apply {
                action = ACTION_START_ONGOING_CALL
            }
        }

        public fun createScreeningStartIntent(context: Context): Intent {
            return Intent(context, CallStyleForegroundService::class.java).apply {
                action = ACTION_START_SCREENING_CALL
            }
        }

        public fun createStopIntent(context: Context): Intent {
            return Intent(context, CallStyleForegroundService::class.java).apply {
                action = ACTION_STOP_CALL
            }
        }
    }
}
