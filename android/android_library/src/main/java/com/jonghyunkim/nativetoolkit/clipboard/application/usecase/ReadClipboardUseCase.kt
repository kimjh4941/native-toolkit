package com.jonghyunkim.nativetoolkit.clipboard.application.usecase

import com.jonghyunkim.nativetoolkit.clipboard.application.port.ClipboardRepository
import com.jonghyunkim.nativetoolkit.clipboard.domain.error.ClipboardDomainError
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipReadResult
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * Use case for reading the current clipboard content.
 *
 * @param repository Clipboard repository.
 */
public class ReadClipboardUseCase internal constructor(private val repository: ClipboardRepository) {
    /**
     * Reads the clipboard content.
     *
     * An empty clipboard is a normal case and yields null; it is not an error.
     * [ClipboardDomainError.ReadNotAllowed] is thrown only when the system explicitly denies the
     * read (SecurityException).
     *
     * @return The clip content, or null if the clipboard is empty.
     */
    public operator fun invoke(): ClipReadResult? {
        NtkLog.d(TAG) { "[invoke]" }
        return repository.read()
    }

    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.clipboard.application.usecase.ReadClipboardUseCase" }
}
