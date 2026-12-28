package com.jonghyunkim.nativetoolkit.clipboard.application.usecase

import com.jonghyunkim.nativetoolkit.clipboard.application.port.ClipboardRepository
import com.jonghyunkim.nativetoolkit.clipboard.domain.error.ClipboardDomainError
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * Use case for copying a URI (content://, including image and file references) to the clipboard.
 *
 * @param repository Clipboard repository.
 */
public class CopyUriUseCase internal constructor(private val repository: ClipboardRepository) {
    /**
     * Validates and copies [content] to the clipboard.
     *
     * The URI must be non-blank and use one of [ALLOWED_URI_SCHEMES]. `android.net.Uri` is not
     * used here (Application layer stays platform-agnostic); the actual platform-level URI
     * resolution happens in the Data layer when the clip is built.
     *
     * @param content URI content to copy.
     */
    public operator fun invoke(content: ClipContent.UriContent) {
        NtkLog.d(TAG) { "[invoke] uriScheme: ${schemeOf(content.uri)}, label: ${content.label}, isSensitive: ${content.isSensitive}" }
        if (content.uri.isBlank()) throw ClipboardDomainError.InvalidUri(content.uri)
        if (schemeOf(content.uri) !in ALLOWED_URI_SCHEMES) throw ClipboardDomainError.InvalidUri(content.uri)
        repository.copy(content)
    }

    private fun schemeOf(uri: String): String =
        uri.substringBefore("://", missingDelimiterValue = "")

    public companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.clipboard.application.usecase.CopyUriUseCase"
        private val ALLOWED_URI_SCHEMES = setOf("content", "file")
    }
}
