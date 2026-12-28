package com.jonghyunkim.nativetoolkit.clipboard.application.usecase

import com.jonghyunkim.nativetoolkit.clipboard.application.port.ClipboardRepository
import com.jonghyunkim.nativetoolkit.clipboard.domain.error.ClipboardDomainError
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * Use case for copying HTML text to the clipboard.
 *
 * @param repository Clipboard repository.
 */
public class CopyHtmlTextUseCase internal constructor(private val repository: ClipboardRepository) {
    /**
     * Validates and copies [content] to the clipboard.
     *
     * @param content HTML text content to copy.
     */
    public operator fun invoke(content: ClipContent.HtmlText) {
        NtkLog.d(TAG) {
            "[invoke] plainTextLength: ${content.plainText.length}, htmlTextLength: ${content.htmlText.length}, " +
                "label: ${content.label}, isSensitive: ${content.isSensitive}"
        }
        if (content.htmlText.isBlank()) throw ClipboardDomainError.EmptyContent
        repository.copy(content)
    }

    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.clipboard.application.usecase.CopyHtmlTextUseCase" }
}
