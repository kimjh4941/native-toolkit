package com.jonghyunkim.nativetoolkit.clipboard.presentation

import android.content.ClipboardManager
import android.content.Context
import android.util.Log
import androidx.core.content.ContextCompat
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * Owns the system [ClipboardManager.OnPrimaryClipChangedListener] registration for clipboard
 * change observation.
 *
 * This class is the single owner of the system listener (common.md: a system Delegate/Listener is
 * owned by exactly one class, never by RepositoryImpl and never by a Unity-Bridge-only class).
 * It lives in the native library so that every consumer — the native sample app, other native
 * callers, the C ABI (`android_library_capi`) — observes clipboard changes through it, and none owns
 * a listener of its own.
 *
 * The Data layer (`ClipboardRepositoryImpl`) intentionally holds no listener; it covers only the
 * synchronous copy/read/metadata/clear operations.
 *
 * Note: Android 10+ (API 29+) restricts clipboard reads to the foreground app or the default IME,
 * so observation is only reliable while the app is in the foreground.
 *
 * Deprecated since 3.0.0 for apps: use `AndroidClipboardManager.startObserving` and `changes`. It still works, and a
 * later major version hides it; the library keeps using it.
 */
@Deprecated("Use AndroidClipboardManager.startObserving(), changes and stopObserving()")
public class ClipboardChangeMonitor {

    private var clipboardManager: ClipboardManager? = null
    private var systemListener: ClipboardManager.OnPrimaryClipChangedListener? = null

    /**
     * Starts observing clipboard changes. A second call while already observing is a no-op
     * (no duplicate system listener registration).
     *
     * @param context Android context.
     * @param onChange Called on the system listener's callback thread when the clipboard changes.
     *   Callers that update UI state must marshal to the main thread themselves.
     */
    public fun start(context: Context, onChange: () -> Unit) {
        NtkLog.d(TAG) { "[start] context: $context" }
        if (systemListener != null) {
            NtkLog.d(TAG) { "[start] already observing, ignoring duplicate start" }
            return
        }
        val manager = ContextCompat.getSystemService(context.applicationContext, ClipboardManager::class.java)
        if (manager == null) {
            Log.w(TAG, "[start] ClipboardManager is unavailable")
            return
        }
        val listener = ClipboardManager.OnPrimaryClipChangedListener { onChange() }
        manager.addPrimaryClipChangedListener(listener)
        clipboardManager = manager
        systemListener = listener
    }

    /**
     * Stops observing clipboard changes. A no-op if not currently observing.
     */
    public fun stop() {
        NtkLog.d(TAG) { "[stop]" }
        val manager = clipboardManager
        val listener = systemListener
        if (manager != null && listener != null) {
            manager.removePrimaryClipChangedListener(listener)
        }
        clipboardManager = null
        systemListener = null
    }

    /**
     * Returns whether observation is currently active.
     */
    public fun isObserving(): Boolean = systemListener != null

    private companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.clipboard.presentation.ClipboardChangeMonitor"
    }
}
