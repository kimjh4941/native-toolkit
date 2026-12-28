package com.jonghyunkim.nativetoolkit.clipboard

import android.content.Context
import androidx.annotation.MainThread
import com.jonghyunkim.nativetoolkit.clipboard.application.usecase.ClipboardOperations
import com.jonghyunkim.nativetoolkit.clipboard.data.repository.ClipboardRepositoryImpl
import com.jonghyunkim.nativetoolkit.clipboard.domain.error.ClipboardErrorCode
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipDescriptionInfo
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipReadResult
import com.jonghyunkim.nativetoolkit.clipboard.presentation.ClipboardEvents
import com.jonghyunkim.nativetoolkit.clipboard.presentation.ClipboardObserver
import com.jonghyunkim.nativetoolkit.common.event.EventHub
import com.jonghyunkim.nativetoolkit.common.logging.LogRedaction
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * The entry point for the clipboard (Kotlin API design 6.3, 8.10).
 *
 * The existing operations take the same arguments and give the same results and exceptions as
 * the use cases of 1.x. Observation is one per process and shared by every listener of [changes].
 * This class only delegates; it keeps the Application Context only.
 *
 * @param appContext The Application Context.
 * @param operations The clipboard operations.
 */
public class AndroidClipboardManager internal constructor(
    private val appContext: Context,
    private val operations: ClipboardOperations
) {

    /** Clipboard changes while observing. Main thread. */
    public val changes: EventHub<Unit> get() = ClipboardEvents.changes

    /**
     * Copies plain text.
     *
     * @param content The text.
     */
    public fun copyPlainText(content: ClipContent.PlainText) {
        NtkLog.d(TAG) { "[copyPlainText] textLength: ${content.text.length}, label: ${content.label}" }
        operations.copyPlainText(content)
    }

    /**
     * Copies HTML text.
     *
     * @param content The HTML and its plain text.
     */
    public fun copyHtmlText(content: ClipContent.HtmlText) {
        NtkLog.d(TAG) { "[copyHtmlText] htmlLength: ${content.htmlText.length}, plainTextLength: ${content.plainText.length}, label: ${content.label}" }
        operations.copyHtmlText(content)
    }

    /**
     * Copies a URI.
     *
     * @param content The URI.
     */
    public fun copyUri(content: ClipContent.UriContent) {
        NtkLog.d(TAG) { "[copyUri] content: ${LogRedaction.redact(content.uri)}, label: ${content.label}" }
        operations.copyUri(content)
    }

    /**
     * Copies several texts as one clip.
     *
     * @param content The texts.
     */
    public fun copyMultipleText(content: ClipContent.MultipleText) {
        NtkLog.d(TAG) { "[copyMultipleText] itemCount: ${content.texts.size}, label: ${content.label}" }
        operations.copyMultipleText(content)
    }

    /** Clears the clipboard. */
    public fun clear() {
        NtkLog.d(TAG) { "[clear]" }
        operations.clear()
    }

    /** Reads the clipboard, or `null` when it is empty or not readable without an error. */
    public fun read(): ClipReadResult? {
        NtkLog.d(TAG) { "[read]" }
        return operations.read()
    }

    /** Returns whether the clipboard has a clip. */
    public fun hasClip(): Boolean {
        NtkLog.d(TAG) { "[hasClip]" }
        return operations.hasClip()
    }

    /** Returns the description of the clip, or `null`. */
    public fun getDescription(): ClipDescriptionInfo? {
        NtkLog.d(TAG) { "[getDescription]" }
        return operations.getDescription()
    }

    /**
     * Starts observing clipboard changes. Does nothing when already observing.
     *
     * @throws IllegalStateException When not called on the main thread.
     */
    @MainThread
    public fun startObserving() {
        NtkLog.d(TAG) { "[startObserving]" }
        ClipboardObserver.start(appContext)
    }

    /**
     * Stops observing. Does nothing when not observing.
     *
     * @throws IllegalStateException When not called on the main thread.
     */
    @MainThread
    public fun stopObserving() {
        NtkLog.d(TAG) { "[stopObserving]" }
        ClipboardObserver.stop()
    }

    /**
     * Returns whether clipboard changes are observed.
     *
     * @throws IllegalStateException When not called on the main thread.
     */
    @MainThread
    public fun isObserving(): Boolean {
        NtkLog.d(TAG) { "[isObserving]" }
        return ClipboardObserver.isObserving()
    }

    /**
     * Classifies a failure of a clipboard operation.
     *
     * @param error The failure.
     */
    public fun errorCodeOf(error: Throwable): ClipboardErrorCode {
        NtkLog.d(TAG) { "[errorCodeOf] error: ${error.javaClass.name}" }
        return ClipboardErrorCode.of(error)
    }

    public companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.clipboard.AndroidClipboardManager"

        @Volatile
        private var instance: AndroidClipboardManager? = null

        /**
         * Returns the process-wide instance.
         *
         * @param context Any Context; only its Application Context is kept.
         */
        @JvmStatic
        public fun getInstance(context: Context): AndroidClipboardManager {
            NtkLog.d(TAG) { "[getInstance] context: $context" }
            return instance ?: synchronized(this) {
                instance ?: create(context.applicationContext).also { instance = it }
            }
        }

        private fun create(appContext: Context): AndroidClipboardManager {
            NtkLog.d(TAG) { "[create] appContext: $appContext" }
            return AndroidClipboardManager(appContext, ClipboardOperations(ClipboardRepositoryImpl(appContext)))
        }
    }
}
