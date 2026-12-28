package com.jonghyunkim.nativetoolkit.clipboard.application.usecase

import com.jonghyunkim.nativetoolkit.clipboard.application.port.ClipboardRepository
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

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
        NtkLog.d(TAG) { "[invoke]" }
        return repository.hasClip()
    }

    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.clipboard.application.usecase.HasClipUseCase" }
}
