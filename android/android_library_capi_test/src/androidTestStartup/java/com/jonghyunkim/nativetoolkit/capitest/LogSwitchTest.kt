package com.jonghyunkim.nativetoolkit.capitest

import android.Manifest
import android.app.NotificationManager
import android.os.ParcelFileDescriptor
import android.os.Process
import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.util.UUID

/**
 * The debug log of the C ABI: silent unless `log.tag.NativeToolkit` asks for it, and without the texts of a
 * notification when it is on.
 */
@RunWith(AndroidJUnit4::class)
class LogSwitchTest {

    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val sentinel = "ntkSentinel" + UUID.randomUUID().toString().replace("-", "")

    @Before
    fun setUp() {
        NtkTestNative.load()
        instrumentation.uiAutomation.grantRuntimePermission(appContext.packageName, Manifest.permission.POST_NOTIFICATIONS)
    }

    @After
    fun tearDown() {
        setLevel("INFO")
        appContext.getSystemService(NotificationManager::class.java).cancel(NOTIFICATION_ID)
    }

    @Test
    fun theDebugLogIsSilentByDefault_andHidesTheTextsWhenItIsOn() {
        setLevel("INFO")
        val before = debugLines().size
        show()
        assertEquals("debug lines while the log is off", before, debugLines().size)

        setLevel("DEBUG")
        show()
        val lines = debugLines().drop(before)
        assertTrue("no line of the C++ code", lines.any { "[ntk_notification_show]" in it })
        assertTrue("no line of the Kotlin code", lines.any { "NotificationBridge" in it && "[show]" in it })
        assertFalse("a text of the notification is in the log", ownLog().any { sentinel in it })
    }

    private fun show() {
        assertEquals(0, NtkTestNative.showNotification(NOTIFICATION_ID, "title-$sentinel", "message-$sentinel", "data-$sentinel"))
    }

    private fun setLevel(level: String) {
        val output = instrumentation.uiAutomation.executeShellCommand("setprop log.tag.NativeToolkit $level")
        ParcelFileDescriptor.AutoCloseInputStream(output).use { it.readBytes() }
    }

    private fun debugLines() = ownLog().filter { DEBUG_LINE.containsMatchIn(it) }

    // Every line of this process until now, also those the test itself does not cause. logd takes the lines in on its own
    // time and in their order, so this waits for a line written now.
    private fun ownLog(): List<String> {
        val mark = "upToNow-" + UUID.randomUUID()
        Log.i("LogSwitchTest", mark)
        val end = System.currentTimeMillis() + 10_000
        while (System.currentTimeMillis() < end) {
            readLog().let { lines -> if (lines.any { mark in it }) return lines }
            Thread.sleep(50)
        }
        throw AssertionError("the log does not take in the lines of this process")
    }

    private fun readLog(): List<String> {
        val process = ProcessBuilder("logcat", "-d", "-v", "brief", "--pid", Process.myPid().toString())
            .redirectErrorStream(true).start()
        return process.inputStream.bufferedReader().readLines().also { process.waitFor() }
    }

    private companion object {
        const val NOTIFICATION_ID = 330

        // In the brief format a line is "D/<tag>(<pid>): <text>". The tests' own lines have the tag ntk_test.
        val DEBUG_LINE = Regex("""^D/(ntk|com\.jonghyunkim\.nativetoolkit\.(?!capitest)[\w.]+)\s*\(""")
    }
}
