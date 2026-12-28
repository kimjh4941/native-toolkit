package com.jonghyunkim.nativetoolkit.clipboard.application.usecase

import com.jonghyunkim.nativetoolkit.clipboard.application.port.ClipboardRepository
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * Use case for clearing the clipboard.
 *
 * @param repository Clipboard repository.
 */
public class ClearClipboardUseCase internal constructor(private val repository: ClipboardRepository) {
    /**
     * Clears the clipboard.
     */
    public operator fun invoke() {
        NtkLog.d(TAG) { "[invoke]" }
        repository.clear()
    }

    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.clipboard.application.usecase.ClearClipboardUseCase" }
}
