package com.jonghyunkim.nativetoolkit.notification

import android.Manifest
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import androidx.core.content.ContextCompat
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.jonghyunkim.nativetoolkit.common.event.EventHub
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.data.repository.JsonNotificationScheduleStore
import com.jonghyunkim.nativetoolkit.notification.data.repository.ScheduleIdentity
import com.jonghyunkim.nativetoolkit.notification.data.repository.ScheduledNotificationEntry
import com.jonghyunkim.nativetoolkit.notification.domain.error.NotificationDomainError
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationChannel
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationContent
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSchedule
import com.jonghyunkim.nativetoolkit.testing.ScheduleTestSupport
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeFalse
import org.junit.Before
import org.junit.FixMethodOrder
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.runners.MethodSorters
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit

/**
 * What the manager does while the app may not show notifications. The runner revokes the permission
 * before the class starts (scripts/android/test_android.sh). The methods run in name order, and the
 * last one grants the permission, so all are skipped when it is granted at the start.
 */
@RunWith(AndroidJUnit4::class)
@FixMethodOrder(MethodSorters.NAME_ASCENDING)
class NotificationDeniedTest {

    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val context: Context = instrumentation.targetContext
    private val support = ScheduleTestSupport(instrumentation)
    private val manager = AndroidNotificationManager.getInstance(context)
    private val store = JsonNotificationScheduleStore(context)
    private val channel = NotificationChannel(id = "ntk_it_denied", name = "IT denied", importance = 4)
    private val shown = LinkedBlockingQueue<Int>()
    private var registration: EventHub.Registration? = null

    @Before
    fun setUp() {
        assumeFalse("the permission is granted; revoke it before the class", granted())
        support.shell("appops set ${context.packageName} SCHEDULE_EXACT_ALARM allow")
        manager.createChannel(channel)
        clear()
        instrumentation.runOnMainSync {
            registration = manager.shown.addListener { event, _ -> shown.add(event.notificationId) }
        }
    }

    @After
    fun tearDown() {
        instrumentation.runOnMainSync { registration?.remove() }
        clear()
    }

    private fun clear() {
        (1301..1306).forEach { manager.cancelScheduled(it) }
        context.getSystemService(NotificationManager::class.java).cancelAll()
    }

    private fun granted() = ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) ==
        PackageManager.PERMISSION_GRANTED

    private fun command(id: Int) =
        AndroidNotificationCommand(NotificationContent(id = id, title = "Denied $id", message = "IT", channel = channel))

    private fun at(offsetMs: Long, persist: Boolean = true) =
        NotificationSchedule(triggerAtMillis = System.currentTimeMillis() + offsetMs, persistAcrossBoot = persist)

    private fun assertDenied(result: Result<Unit>) =
        assertEquals(NotificationDomainError.PermissionDenied, result.exceptionOrNull())

    private fun assertNothingShown(id: Int) {
        assertNull("shown was reported", shown.poll(2, TimeUnit.SECONDS))
        assertTrue(support.waitPosted(id, null, posted = false, timeoutMs = 0))
    }

    @Test
    fun a_showAndUpdate_fail() {
        assertDenied(manager.show(command(1301)))
        assertDenied(manager.update(command(1301)))
        assertNothingShown(1301)
    }

    @Test
    fun b_aPastSchedule_fails_andLeavesTheEarlierOne() {
        for (persist in listOf(true, false)) {
            val earlier = at(600_000, persist)
            assertTrue(manager.schedule(command(1302), earlier).isSuccess)
            assertDenied(manager.schedule(command(1302), at(-1_000)))
            assertTrue("the Alarm is gone; persist: $persist", support.isAlarmSet(earlier.triggerAtMillis))
            assertEquals(persist, manager.isScheduled(1302))
        }
        assertNothingShown(1302)
    }

    @Test
    fun c_whenTheTimeComes_nothingIsShown_andNothingIsReported() {
        assertTrue(manager.schedule(command(1303), at(600_000)).isSuccess)
        support.fire(1303, null)
        assertNothingShown(1303)
        assertFalse("the saved schedule stays", manager.isScheduled(1303))
    }

    @Test
    fun d_restore_dropsWhatPassed_andSetsTheOthers() {
        val later = at(600_000)
        for ((id, schedule) in listOf(1304 to at(-1_000), 1305 to later)) {
            store.put(
                ScheduledNotificationEntry(
                    command(id), schedule, ScheduleIdentity.newGeneration(), false,
                    ScheduleIdentity.installId(context), ScheduleIdentity.bootCount(context)
                )
            )
        }
        assertTrue(manager.restoreScheduled().isSuccess)
        assertNothingShown(1304)
        assertFalse(manager.isScheduled(1304))
        assertTrue(manager.isScheduled(1305))
        assertTrue(support.isAlarmSet(later.triggerAtMillis))
    }

    @Test
    fun e_allowedBeforeTheTime_isShown() {
        assertTrue(manager.schedule(command(1306), at(600_000)).isSuccess)
        instrumentation.uiAutomation.grantRuntimePermission(context.packageName, Manifest.permission.POST_NOTIFICATIONS)
        support.fire(1306, null)
        assertTrue(support.waitPosted(1306, null))
        assertEquals(1306, shown.poll(10, TimeUnit.SECONDS))
    }
}
