package com.jonghyunkim.nativetoolkit.testing

import android.app.Instrumentation
import androidx.test.runner.lifecycle.ActivityLifecycleMonitorRegistry
import androidx.test.runner.lifecycle.Stage
import androidx.test.uiautomator.UiDevice
import org.junit.Assert.assertTrue

private val VISIBLE = listOf(Stage.STARTED, Stage.RESUMED, Stage.PAUSED)

/**
 * Goes to the home screen and waits until every activity of this app has stopped.
 *
 * The system stops an activity some time after the home screen shows, and until then the library
 * still takes it as the foreground activity.
 */
internal fun goToTheBackground(instrumentation: Instrumentation, device: UiDevice) {
    device.pressHome()
    val deadline = System.currentTimeMillis() + 10_000
    var visible = true
    while (visible && System.currentTimeMillis() < deadline) {
        instrumentation.runOnMainSync {
            val monitor = ActivityLifecycleMonitorRegistry.getInstance()
            visible = VISIBLE.any { monitor.getActivitiesInStage(it).isNotEmpty() }
        }
        if (visible) Thread.sleep(50)
    }
    assertTrue("an activity of the app did not stop within 10 s of going home", !visible)
}
