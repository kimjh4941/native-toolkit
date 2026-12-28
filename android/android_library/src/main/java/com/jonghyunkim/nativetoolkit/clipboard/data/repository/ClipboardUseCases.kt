@file:Suppress("DEPRECATION") // It makes the deprecated suite.

package com.jonghyunkim.nativetoolkit.clipboard.data.repository

import android.content.Context
import com.jonghyunkim.nativetoolkit.clipboard.application.usecase.ClipboardOperations
import com.jonghyunkim.nativetoolkit.clipboard.application.usecase.ClipboardUseCases

/**
 * Returns the clipboard operations of 1.x.
 *
 * Deprecated since 3.0.0: use `AndroidClipboardManager`.
 *
 * @param context Any Context; only its Application Context is kept.
 */
@Deprecated("Use AndroidClipboardManager.getInstance(context)")
public fun ClipboardUseCases(context: Context): ClipboardUseCases =
    ClipboardUseCases(ClipboardOperations(ClipboardRepositoryImpl(context.applicationContext)))
