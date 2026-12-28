package com.jonghyunkim.nativetoolkit.notification.presentation.permission

import android.Manifest
import android.app.AlarmManager
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.annotation.ChecksSdkIntAtLeast
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * Helper for notification permission and alarm settings.
 *
 * Provides permission checks, permission requests, and transitions to settings screens.
 *
 * @param activity [ComponentActivity] used for permission requests and settings navigation.
 */
public class NotificationPermissionHelper(private val activity: ComponentActivity) {

    private var onPermissionResult: ((Boolean) -> Unit)? = null

    private val permissionLauncher = activity.registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { isGranted: Boolean ->
        onPermissionResult?.invoke(isGranted)
    }

    /**
     * Checks whether notification permission is granted.
     *
     * @return True if granted. Always true on Android 12 and below.
     */
    @Deprecated("Use AndroidNotificationManager.getInstance(context).hasPermission()")
    public fun hasPermission(): Boolean {
        NtkLog.d(TAG) { "[hasPermission]" }
        return isPermissionGranted()
    }

    /**
     * Checks whether app notifications are enabled.
     *
     * @return True if enabled.
     */
    @Deprecated("Use AndroidNotificationManager.getInstance(context).areNotificationsEnabled()")
    public fun areNotificationsEnabled(): Boolean {
        NtkLog.d(TAG) { "[areNotificationsEnabled]" }
        return NotificationManagerCompat.from(activity).areNotificationsEnabled()
    }

    /**
     * Checks whether exact alarms can be scheduled.
     *
     * @return True if exact alarm scheduling is allowed.
     */
    @Deprecated("Use AndroidNotificationManager.getInstance(context).canScheduleExactAlarms()")
    public fun canScheduleExactAlarms(): Boolean {
        NtkLog.d(TAG) { "[canScheduleExactAlarms]" }
        return activity.getSystemService(AlarmManager::class.java)?.canScheduleExactAlarms() == true
    }

    /**
     * Checks whether notification permission can be requested (Android 13+ only).
     *
     * @return True on Android 13 and above.
     */
    @ChecksSdkIntAtLeast(api = Build.VERSION_CODES.TIRAMISU)
    public fun canRequestPermission(): Boolean {
        return Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
    }

    /**
     * Checks whether the notification permission rationale should be shown.
     *
     * @return True if rationale should be shown.
     */
    public fun shouldShowPermissionRationale(): Boolean {
        NtkLog.d(TAG) { "[shouldShowPermissionRationale]" }
        return Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            activity.shouldShowRequestPermissionRationale(Manifest.permission.POST_NOTIFICATIONS)
    }

    /**
     * Requests notification permission.
     *
     * Immediately calls callback(true) when permission is already granted or cannot be requested.
     *
     * @param callback Callback receiving the permission result.
     */
    @Deprecated("Use AndroidNotificationManager.getInstance(context).requestPermission(onResult), or its suspend version")
    public fun requestPermission(callback: (Boolean) -> Unit) {
        NtkLog.d(TAG) { "[requestPermission]" }
        if (!canRequestPermission() || isPermissionGranted()) {
            callback(true)
            return
        }

        onPermissionResult = callback
        permissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
    }

    /**
     * Opens notification settings.
     *
     * Navigates to app notification settings and falls back to app details settings when unavailable.
     *
     * @return True when navigation succeeds.
     */
    @Deprecated("Use AndroidNotificationManager.getInstance(context).openSettings(NotificationSettingsTarget.NOTIFICATIONS, activity)")
    public fun openNotificationSettings(): Boolean {
        NtkLog.d(TAG) { "[openNotificationSettings]" }
        val openedNotificationSettings = startSafely(
            Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).apply {
                putExtra(Settings.EXTRA_APP_PACKAGE, activity.packageName)
                data = packageUri()
            }
        )

        return openedNotificationSettings || openAppDetails()
    }

    /**
     * Opens app details settings.
     *
     * @return True when navigation succeeds.
     */
    @Deprecated("Use AndroidNotificationManager.getInstance(context).openSettings(NotificationSettingsTarget.APP_DETAILS, activity)")
    public fun openAppDetailsSettings(): Boolean {
        NtkLog.d(TAG) { "[openAppDetailsSettings]" }
        return openAppDetails()
    }

    /**
     * Opens exact alarm settings.
     *
     * Falls back to app details settings when unavailable.
     *
     * @return True when navigation succeeds.
     */
    @Deprecated("Use AndroidNotificationManager.getInstance(context).openSettings(NotificationSettingsTarget.EXACT_ALARM, activity)")
    public fun openExactAlarmSettings(): Boolean {
        NtkLog.d(TAG) { "[openExactAlarmSettings]" }
        val openedExactAlarmSettings = startSafely(
            Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM).apply {
                data = packageUri()
            }
        )

        return openedExactAlarmSettings || openAppDetails()
    }

    public companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.notification.presentation.permission.NotificationPermissionHelper"
    }

    private fun isPermissionGranted(): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            ContextCompat.checkSelfPermission(
                activity,
                Manifest.permission.POST_NOTIFICATIONS
            ) == android.content.pm.PackageManager.PERMISSION_GRANTED
        } else {
            true
        }
    }

    private fun openAppDetails(): Boolean {
        return startSafely(
            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                data = packageUri()
            }
        )
    }

    private fun startSafely(intent: Intent): Boolean {
        return try {
            activity.startActivity(intent)
            true
        } catch (_: ActivityNotFoundException) {
            false
        } catch (_: SecurityException) {
            false
        }
    }

    private fun packageUri(): Uri {
        return Uri.fromParts("package", activity.packageName, null)
    }
}
