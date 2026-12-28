package com.jonghyunkim.nativetoolkit.notification

import android.Manifest
import android.content.Context
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.data.repository.NotificationUseCases
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationChannel
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationContent
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSchedule
import com.jonghyunkim.nativetoolkit.testing.ScheduleTestSupport
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

// IT-23 of the Kotlin API design (notification part): the 1.x suite NotificationUseCases(context), deprecated since
// 3.0.0, still works on the same schedules as the manager.
@Suppress("DEPRECATION")
@RunWith(AndroidJUnit4::class)
class ExistingNotificationApiTest {

    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val context: Context = instrumentation.targetContext
    private val library = NotificationUseCases(context)
    private val channel = NotificationChannel(id = "ntk_it23", name = "IT-23", importance = 4)

    @Before
    fun setUp() {
        instrumentation.uiAutomation.grantRuntimePermission(context.packageName, Manifest.permission.POST_NOTIFICATIONS)
        ScheduleTestSupport(instrumentation).shell("appops set ${context.packageName} SCHEDULE_EXACT_ALARM allow")
        library.createChannel(channel)
        library.cancelAllScheduled()
    }

    @After
    fun tearDown() {
        library.cancelAllScheduled()
    }

    @Test
    fun theSuiteAndTheManager_answerIsScheduledFromTheSameStore() {
        val manager = AndroidNotificationManager.getInstance(context)
        fun answers(id: Int, tag: String?): List<Boolean> = listOf(library.isScheduled(context, id, tag), manager.isScheduled(id, tag))
        assertEquals(listOf(false, false), answers(2301, "it23"))
        val command = AndroidNotificationCommand(NotificationContent(id = 2301, title = "IT-23", message = "m", tag = "it23", channel = channel))
        assertTrue(library.schedule(command, NotificationSchedule(System.currentTimeMillis() + 600_000, persistAcrossBoot = true)).isSuccess)
        assertEquals(listOf(true, true), answers(2301, "it23"))
        assertEquals(listOf(false, false), answers(2301, null))
        assertEquals(listOf(false, false), answers(2302, "it23"))
        manager.cancelScheduled(2301, "it23")
        assertEquals(listOf(false, false), answers(2301, "it23"))
    }
}
