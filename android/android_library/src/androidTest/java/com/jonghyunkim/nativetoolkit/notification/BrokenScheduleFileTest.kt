package com.jonghyunkim.nativetoolkit.notification

import android.content.Context
import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.data.repository.JsonNotificationScheduleStore
import com.jonghyunkim.nativetoolkit.notification.data.repository.ScheduledNotificationEntry
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationContent
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationMessage
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSchedule
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationStyle
import org.json.JSONArray
import org.json.JSONObject
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.util.Random

/**
 * The file of the saved schedules, broken at random from a fixed seed: a broken entry never stops the restore after a
 * reboot and never costs the other entries (Kotlin API design 8.6).
 *
 * The number of the case is logged before the read, so that one that crashes is the last line of "ntk_broken".
 */
@RunWith(AndroidJUnit4::class)
class BrokenScheduleFileTest {

    private val context: Context = InstrumentationRegistry.getInstrumentation().targetContext
    private val directory = File(context.filesDir, "ntk")
    private val file = File(directory, JsonNotificationScheduleStore.FILE_NAME)

    @Before
    fun setUp() {
        directory.listFiles()?.filter { it.name.startsWith("notification_schedules") }?.forEach { it.delete() }
    }

    @After
    fun tearDown() = setUp()

    private fun entry(id: Int, style: NotificationStyle): ScheduledNotificationEntry {
        val content = NotificationContent(id = id, title = "title $id", message = "message", tag = "tag$id", style = style)
        return ScheduledNotificationEntry(AndroidNotificationCommand(content), NotificationSchedule(1_000L + id), generation = 100L + id)
    }

    /** The text of a file with four entries, and those entries. */
    private fun saved(): Pair<String, List<ScheduledNotificationEntry>> {
        val entries = listOf(
            entry(1, NotificationStyle.BigText("big")),
            entry(2, NotificationStyle.Inbox(listOf("one", "two"))),
            entry(3, NotificationStyle.Messaging("me", listOf(NotificationMessage("hi", 5L, "you")))),
            entry(4, NotificationStyle.BigText("last"))
        )
        val store = JsonNotificationScheduleStore(context)
        entries.forEach { store.put(it) }
        assertEquals(entries, store.loadAll())
        return file.readText() to entries
    }

    private fun log(target: String, case: Int) {
        Log.i("ntk_broken", "$target seed=$SEED case=$case")
    }

    private fun brokenValue(random: Random): Any = when (random.nextInt(9)) {
        0 -> JSONObject.NULL
        1 -> "not what is expected"
        2 -> 1e300
        3 -> Long.MIN_VALUE
        4 -> -1
        5 -> true
        6 -> JSONArray(listOf(1, JSONObject.NULL, "x"))
        7 -> JSONObject().put("x", JSONObject().put("y", JSONArray()))
        else -> ""
    }

    /** Replaces, removes or adds one value somewhere in [node]. */
    private fun breakOne(node: Any, random: Random) {
        val children = when (node) {
            is JSONObject -> node.keys().asSequence().toList().mapNotNull { node.opt(it) }
            is JSONArray -> (0 until node.length()).mapNotNull { node.opt(it) }
            else -> emptyList()
        }.filter { it is JSONObject || it is JSONArray }
        if (children.isNotEmpty() && random.nextInt(3) != 0) {
            breakOne(children[random.nextInt(children.size)], random)
            return
        }
        if (node is JSONObject) {
            val keys = node.keys().asSequence().toList()
            if (keys.isEmpty() || random.nextInt(8) == 0) {
                node.put("added", brokenValue(random))
            } else {
                val key = keys[random.nextInt(keys.size)]
                if (random.nextInt(3) == 0) node.remove(key) else node.put(key, brokenValue(random))
            }
        } else if (node is JSONArray) {
            if (node.length() == 0) node.put(brokenValue(random)) else node.put(random.nextInt(node.length()), brokenValue(random))
        }
    }

    @Test
    fun aBrokenEntry_neverCostsTheOthers_alsoWhenTheFileIsRewritten() {
        val (text, entries) = saved()
        val random = Random(SEED)
        val added = entry(9, NotificationStyle.BigText("new"))
        var unreadable = 0
        repeat(CASES) { case ->
            val root = JSONObject(text)
            val array = root.getJSONArray("entries")
            val broken = random.nextInt(array.length())
            repeat(1 + random.nextInt(3)) { breakOne(array.getJSONObject(broken), random) }
            file.writeText(root.toString())
            val others = entries.filterIndexed { index, _ -> index != broken }

            log("entry", case)
            val store = JsonNotificationScheduleStore(context)
            val read = store.loadAll()
            // A broken entry that can still be read may be there too, with whatever its values say now.
            assertEquals("case $case", others, read.filter { it in others })
            assertTrue("case $case", read.size == others.size || read.size == entries.size)
            if (read.size == others.size) unreadable++

            store.put(added)
            assertEquals("case $case", others + added, JsonNotificationScheduleStore(context).loadAll().filter { it in others || it == added })
            assertEquals("case $case: an entry is gone from the file", entries.size + 1, JSONObject(file.readText()).getJSONArray("entries").length())
        }
        // Both happened often: an entry that could not be read, and one that could.
        assertTrue("$unreadable of $CASES", unreadable in CASES / 5..CASES * 9 / 10)
    }

    @Test
    fun aFileWithBrokenBytes_isReadOrMovedAside_andTheStoreWorksOn() {
        val (text, entries) = saved()
        val bytes = text.toByteArray()
        val random = Random(SEED)
        val added = entry(9, NotificationStyle.BigText("new"))
        repeat(CASES) { case ->
            val broken = if (random.nextInt(2) == 0) {
                bytes.copyOf(random.nextInt(bytes.size))
            } else {
                bytes.copyOf().also { copy -> repeat(1 + random.nextInt(4)) { copy[random.nextInt(copy.size)] = random.nextInt(256).toByte() } }
            }
            file.writeBytes(broken)

            log("bytes", case)
            val store = JsonNotificationScheduleStore(context)
            assertTrue("case $case", store.loadAll().size <= entries.size)
            store.put(added)
            assertTrue("case $case", JsonNotificationScheduleStore(context).loadAll().any { it == added })
        }
    }

    @Test
    fun aFileNestedTooDeep_isMovedAside() {
        directory.mkdirs()
        val depth = 200_000
        file.writeText("""{"v":1,"entries":[{"command":""" + "[".repeat(depth) + "]".repeat(depth) + "}]}")
        val store = JsonNotificationScheduleStore(context)
        assertTrue(store.loadAll().isEmpty())
        store.put(entry(9, NotificationStyle.BigText("new")))
        assertEquals(1, JsonNotificationScheduleStore(context).loadAll().size)
    }

    private companion object {
        const val SEED = 20261228L
        const val CASES = 300
    }
}
