@file:Suppress("DEPRECATION") // The point of this file: the deprecated 1.x entries still compile.

package com.jonghyunkim.nativetoolkit.kotlinconsumer

import androidx.fragment.app.FragmentActivity
import com.jonghyunkim.nativetoolkit.clipboard.data.repository.ClipboardUseCases
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent
import com.jonghyunkim.nativetoolkit.clipboard.presentation.ClipboardChangeMonitor
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogFragment
import com.jonghyunkim.nativetoolkit.notification.data.repository.NotificationUseCases
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.presentation.permission.NotificationPermissionHelper
import com.jonghyunkim.nativetoolkit.notification.presentation.progress.ProgressForegroundNotifications
import com.jonghyunkim.nativetoolkit.share.data.repository.ShareUseCases
import com.jonghyunkim.nativetoolkit.share.domain.model.ShareContent

/** Calls the 1.x entries that 3.0.0 deprecates and keeps. Compiling is the check; nothing runs this. */
object Uses1x {
    fun touch(activity: FragmentActivity, command: AndroidNotificationCommand, content: ShareContent) {
        ClipboardUseCases(activity).copyPlainText(ClipContent.PlainText("kotlin consumer"))
        ClipboardChangeMonitor().start(activity) {}
        NotificationUseCases(activity).show(command)
        ShareUseCases(activity).shareText(content)
        AndroidDialogFragment.newInstance(title = "title", message = "message")
            .show(activity.supportFragmentManager, "dialog")
        ProgressForegroundNotifications.start(activity, command)
        ProgressForegroundNotifications.stop(activity)
        val helper = NotificationPermissionHelper(activity)
        helper.requestPermission { granted -> check(granted || !helper.hasPermission()) }
        helper.shouldShowPermissionRationale()
    }
}
