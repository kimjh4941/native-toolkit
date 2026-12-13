package com.jonghyunkim.nativetoolkit.capitest

import androidx.test.core.app.ActivityScenario
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.After
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.runners.Parameterized

/**
 * The GoogleTest cases of libntk_test.so, one JUnit case each (AC-14), so that a failure names the
 * case and test_android.sh can count them. A failure's detail is in logcat under the tag ntk_test.
 */
@RunWith(Parameterized::class)
class NtkGoogleTest(private val case: String) {

    companion object {
        @JvmStatic
        @Parameterized.Parameters(name = "{0}")
        fun cases(): List<String> {
            NtkTestNative.load()
            return withoutSuites(
                NtkTestNative.listCases().toList(),
                InstrumentationRegistry.getArguments().getString("ntkSkipSuites"),
            )
        }

        /**
         * The cases without those of the comma-separated suites [skip]: the ones test_android.sh --feature leaves
         * out. A suite that does not exist is an error, so that a renamed one is not silently run or left out.
         */
        private fun withoutSuites(cases: List<String>, skip: String?): List<String> {
            if (skip.isNullOrEmpty()) return cases
            val suites = skip.split(",").toSet()
            val unknown = suites - cases.map { it.substringBefore(".") }.toSet()
            require(unknown.isEmpty()) { "ntkSkipSuites names suites that do not exist: $unknown" }
            return cases.filter { it.substringBefore(".") !in suites }
        }
    }

    private var scenario: ActivityScenario<FocusActivity>? = null

    // The clipboard cases read the clipboard and wait for its change events, which need the
    // window focus (design part 1, 5.8). Every case gets it; the others do not mind.
    @Before
    fun focus() {
        ClipboardControl.context = appContext
        val launched = ActivityScenario.launch(FocusActivity::class.java)
        scenario = launched
        assertTrue("the test Activity did not get the window focus", waitUntil {
            var focused = false
            launched.onActivity { focused = it.hasWindowFocus() }
            focused
        })
    }

    // A case that opened another app's screen (the settings, the Sharesheet) closes it with Back;
    // one that went Home brings the app back. The next case must not start while that screen is
    // still closing: once, its task was removed with the next case's process in it ("remove
    // task"), and that case's result was lost. A failure of the case itself is reported first.
    @After
    fun closeFocus() {
        val back = UiDriver.toFront()
        val gone = listOf("com.android.settings", "com.android.intentresolver").filterNot { UiDriver.packageGone(it) }
        scenario?.close()
        assertTrue("the app did not come back to the front after the case", back)
        assertTrue("still on the screen after the case: $gone", gone.isEmpty())
    }

    @Test
    fun run() {
        NtkTestNative.load()
        assertTrue("GoogleTest case $case failed; see logcat tag ntk_test", NtkTestNative.runCase(case))
    }
}
