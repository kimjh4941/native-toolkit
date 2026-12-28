package com.jonghyunkim.nativetoolkit.clipboard.application.usecase

import com.jonghyunkim.nativetoolkit.clipboard.application.port.ClipboardRepository
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * Use case for copying plain text to the clipboard.
 *
 * @param repository Clipboard repository.
 */
public class CopyPlainTextUseCase internal constructor(private val repository: ClipboardRepository) {
    /**
     * Copies [content] to the clipboard. Blank text is allowed.
     *
     * @param content Plain text content to copy.
     */
    public operator fun invoke(content: ClipContent.PlainText) {
        NtkLog.d(TAG) { "[invoke] textLength: ${content.text.length}, label: ${content.label}, isSensitive: ${content.isSensitive}" }
        repository.copy(content)
    }

    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.clipboard.application.usecase.CopyPlainTextUseCase" }
}
