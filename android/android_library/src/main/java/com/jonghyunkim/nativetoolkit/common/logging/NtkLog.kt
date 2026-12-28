package com.jonghyunkim.nativetoolkit.common.logging

import android.annotation.SuppressLint
import android.util.Log
import androidx.annotation.RestrictTo
import com.jonghyunkim.nativetoolkit.common.InternalNativeToolkitApi

/**
 * The debug log of the library, silent unless it is asked for:
 *
 * `adb shell setprop log.tag.NativeToolkit DEBUG`
 *
 * Works in a released app too. The setting lasts until the device restarts. Warnings and errors do not come through
 * here: they are always logged, with [Log].
 */
@InternalNativeToolkitApi
@RestrictTo(RestrictTo.Scope.LIBRARY_GROUP)
public object NtkLog {

    /** The tag whose level decides. The lines themselves keep the tag of the class they come from. */
    public const val SWITCH_TAG: String = "NativeToolkit"

    /**
     * Logs [message] at the debug level when the debug log is on. Otherwise [message] is not even built.
     *
     * @param tag The tag of the line.
     * @param message Builds the line. Values that may be secret go through [LogRedaction] or show their length only.
     */
    @SuppressLint("LogTagMismatch") // One switch for every tag, on purpose.
    public inline fun d(tag: String, message: () -> String) {
        if (Log.isLoggable(SWITCH_TAG, Log.DEBUG)) Log.d(tag, message())
    }

    /**
     * [error] and its causes for a warning or error line: the class names and where it was thrown, without the
     * messages. An exception from the app's code (a callback, a listener, a ContentProvider) may repeat a secret.
     */
    public fun describe(error: Throwable): String =
        generateSequence(error) { it.cause }.take(MAX_CAUSES).joinToString("\nCaused by: ") { cause ->
            cause.stackTrace.take(MAX_FRAMES).joinToString("", cause.javaClass.name) { "\n    at $it" }
        }

    private const val MAX_CAUSES = 4
    private const val MAX_FRAMES = 12
}
