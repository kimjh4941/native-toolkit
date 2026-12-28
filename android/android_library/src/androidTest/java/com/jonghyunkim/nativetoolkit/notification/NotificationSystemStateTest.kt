package com.jonghyunkim.nativetoolkit.notification

import android.Manifest
import android.app.Notification
import android.app.NotificationManager
import android.os.SystemClock
import androidx.core.app.NotificationCompat
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.data.repository.NotificationRepositoryImpl
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationChannel
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationContent
import com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleForegroundService
import com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleNotificationFactory
import com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleType
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/**
 * What the repository gives the system and reads back from it: several channels at once, the active
 * notifications, and the call notifications of [CallStyleNotificationFactory]. The sample's UI tests
 * see the same on the screen; here each field is compared.
 */
@RunWith(AndroidJUnit4::class)
class NotificationSystemStateTest {

    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val context = instrumentation.targetContext
    private val manager = context.getSystemService(NotificationManager::class.java)
    private val repository = NotificationRepositoryImpl(context)
    private val first = NotificationChannel(id = "ntk_it_state_1", name = "State 1", importance = NotificationManager.IMPORTANCE_LOW)
    private val second = NotificationChannel(id = "ntk_it_state_2", name = "State 2", importance = NotificationManager.IMPORTANCE_LOW)

    @Before
    fun setUp() {
        instrumentation.uiAutomation.grantRuntimePermission(context.packageName, Manifest.permission.POST_NOTIFICATIONS)
        manager.cancelAll()
    }

    @After
    fun tearDown() {
        manager.cancelAll()
        (listOf(first, second).map { it.id } + CallStyleNotificationFactory.createChannel().id).forEach(manager::deleteNotificationChannel)
    }

    private fun command(id: Int, tag: String?, channel: NotificationChannel, ongoing: Boolean) = AndroidNotificationCommand(
        NotificationContent(
            id = id, title = "title $id", message = "message $id", tag = tag, channel = channel, ongoing = ongoing,
            smallIconResId = android.R.drawable.ic_dialog_info
        )
    )

    @Test
    fun createChannels_makesEachOfThem() {
        repository.createChannels(listOf(first, second))

        assertEquals("State 1", manager.getNotificationChannel(first.id)?.name?.toString())
        assertEquals("State 2", manager.getNotificationChannel(second.id)?.name?.toString())
        repository.deleteChannel(first.id)
        assertNull(manager.getNotificationChannel(first.id))
        assertNotNull(manager.getNotificationChannel(second.id))
    }

    @Test
    fun getActive_reportsWhatWasShown() {
        repository.send(command(71, "tag", first, ongoing = false))
        repository.send(command(72, null, second, ongoing = true))
        // The system lists a notification a moment after it was posted.
        val end = SystemClock.uptimeMillis() + 10_000
        while (!repository.getActive().map { it.id }.containsAll(listOf(71, 72)) && SystemClock.uptimeMillis() < end) SystemClock.sleep(50)
        val listed = repository.getActive().map { it.id }.containsAll(listOf(71, 72))
        assertTrue("the notifications are not listed: ${repository.getActive().map { it.id }}", listed)

        val active = repository.getActive().associateBy { it.id }
        val tagged = active.getValue(71)
        assertEquals("tag", tagged.tag)
        assertEquals(first.id, tagged.channelId)
        assertEquals("title 71", tagged.title)
        assertEquals("message 71", tagged.message)
        assertFalse(tagged.isOngoing)
        val ongoing = active.getValue(72)
        assertNull(ongoing.tag)
        assertEquals(second.id, ongoing.channelId)
        assertTrue(ongoing.isOngoing)
    }

    @Test
    fun callStyle_hasTheTypeAndTheIntentsOfEachCall() {
        // The values of NotificationCompat.CallStyle: incoming 1, ongoing 2, screening 3.
        val expected = mapOf(
            CallStyleType.INCOMING to (1 to setOf(CallStyleForegroundService.ACTION_ANSWER_CALL, CallStyleForegroundService.ACTION_DECLINE_CALL)),
            CallStyleType.ONGOING to (2 to setOf(CallStyleForegroundService.ACTION_HANG_UP_CALL)),
            CallStyleType.SCREENING to (3 to setOf(CallStyleForegroundService.ACTION_ANSWER_CALL, CallStyleForegroundService.ACTION_HANG_UP_CALL))
        )
        for ((type, values) in expected) {
            val command = CallStyleNotificationFactory.createCommand(context, type)
            val options = command.platformOptions.callStyleOptions!!
            assertEquals(
                "$type", values.second,
                listOfNotNull(options.answerIntent, options.declineIntent, options.hangUpIntent).mapNotNull { it.intent.action }.toSet()
            )
            assertEquals("$type", type != CallStyleType.ONGOING, command.platformOptions.fullScreenIntent != null)

            val built = repository.build(command)
            assertEquals("$type", values.first, built.extras.getInt(NotificationCompat.EXTRA_CALL_TYPE))
            assertEquals("$type", type != CallStyleType.SCREENING, built.extras.getBoolean(NotificationCompat.EXTRA_CALL_IS_VIDEO))
            assertEquals("$type", CallStyleNotificationFactory.createChannel().id, built.channelId)
            assertEquals("$type", Notification.CATEGORY_CALL, built.category)
        }
    }

    @Test
    fun callIntents_startTheServiceWithTheirOwnAction() {
        val service = CallStyleForegroundService::class.java.name
        val intents = with(CallStyleForegroundService) {
            mapOf(
                ACTION_START_INCOMING_CALL to createIncomingStartIntent(context),
                ACTION_START_ONGOING_CALL to createOngoingStartIntent(context),
                ACTION_START_SCREENING_CALL to createScreeningStartIntent(context),
                ACTION_STOP_CALL to createStopIntent(context)
            )
        }
        intents.forEach { (action, intent) ->
            assertEquals(action, intent.action)
            assertEquals(service, intent.component?.className)
        }
    }
}
