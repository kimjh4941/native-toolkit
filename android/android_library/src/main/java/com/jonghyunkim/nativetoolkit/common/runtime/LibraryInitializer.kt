package com.jonghyunkim.nativetoolkit.common.runtime

import android.content.Context
import androidx.startup.Initializer
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * Initializes the library at app start through androidx.startup (Kotlin API design 8.1).
 *
 * Registered in the library manifest. Apps that disable Startup call
 * [LibraryRuntime.ensureInitialized] themselves.
 */
public class LibraryInitializer : Initializer<Unit> {

    override fun create(context: Context) {
        NtkLog.d(TAG) { "[create] context: $context" }
        LibraryRuntime.ensureInitialized(context)
    }

    override fun dependencies(): List<Class<out Initializer<*>>> {
        NtkLog.d(TAG) { "[dependencies]" }
        return emptyList()
    }

    private companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.common.runtime.LibraryInitializer"
    }
}
