@file:Suppress("DEPRECATION") // It makes the deprecated suite.

package com.jonghyunkim.nativetoolkit.share.data.repository

import android.content.Context
import com.jonghyunkim.nativetoolkit.share.application.usecase.ShareOperations
import com.jonghyunkim.nativetoolkit.share.application.usecase.ShareUseCases

/**
 * Returns the share operations of 1.x.
 *
 * Deprecated since 3.0.0: use `AndroidShareManager`.
 *
 * @param context Any Context; only its Application Context is kept.
 */
@Deprecated("Use AndroidShareManager.getInstance(context)")
public fun ShareUseCases(context: Context): ShareUseCases =
    ShareUseCases(ShareOperations(ShareRepositoryImpl(context.applicationContext)))
