package com.jonghyunkim.nativetoolkit.clipboard.application.usecase

import com.jonghyunkim.nativetoolkit.clipboard.application.port.ClipboardRepository
import android.util.Log

/**
 * Use case for checking whether the clipboard currently holds data.
 *
 * @param repository Clipboard repository.
 */
public class HasClipUseCase internal constructor(private val repository: ClipboardRepository) {
    /**
     * Returns whether the clipboard currently holds data.
     */
    public operator fun invoke(): Boolean {
        Log.d(TAG, "[invoke]")
        return repository.hasClip()
    }

    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.clipboard.application.usecase.HasClipUseCase" }
}
