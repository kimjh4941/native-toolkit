package com.jonghyunkim.nativetoolkit.share.application.usecase

import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.share.application.port.ShareRepository
import com.jonghyunkim.nativetoolkit.share.application.port.RichPreviewShareRepository
import com.jonghyunkim.nativetoolkit.share.domain.error.ShareDomainError
import com.jonghyunkim.nativetoolkit.share.domain.model.ShareContent
import com.jonghyunkim.nativetoolkit.share.domain.model.logSafeDescription
import com.jonghyunkim.nativetoolkit.share.domain.model.SharePreviewOptions

/**
 * Use case for sharing text content and receiving the selected app package name via callback.
 *
 * @param repository Share repository.
 */
public class ShareWithCallbackUseCase internal constructor(private val repository: ShareRepository) {
    /**
     * Validates and executes the share with callback operation.
     *
     * [onResult] is called when the user selects an app. Cancel, Copy, and Edit do not trigger it.
     *
     * @param content Text content to share. text must not be blank.
     * @param onResult Called with the selected package name, or null if unavailable.
     */
    public operator fun invoke(content: ShareContent, onResult: (String?) -> Unit) {
        NtkLog.d(TAG) { "[invoke] content: ${content.logSafeDescription()}, onResult: $onResult" }
        if (content.text.isBlank()) throw ShareDomainError.EmptyContent
        repository.shareWithCallback(content, onResult)
    }

    /**
     * Validates and executes callback sharing with rich-preview options.
     *
     * @param content Text content to share. text must not be blank.
     * @param preview Rich-preview options.
     * @param onResult Called with the selected package name, or null if unavailable.
     * @param onFinished Called after any chooser callback is handled.
     */
    public operator fun invoke(
        content: ShareContent,
        preview: SharePreviewOptions,
        onResult: (String?) -> Unit,
        onFinished: () -> Unit = {}
    ) {
        NtkLog.d(TAG) { "[invoke] content: ${content.logSafeDescription()}, preview: (${preview.logSafeDescription()}), onResult: $onResult, onFinished: $onFinished" }
        if (content.text.isBlank()) throw ShareDomainError.EmptyContent
        val richPreviewRepository = repository as? RichPreviewShareRepository
        if (richPreviewRepository != null) {
            richPreviewRepository.shareWithCallback(content, preview, onResult, onFinished)
        } else {
            repository.shareWithCallback(content) {
                try {
                    onResult(it)
                } finally {
                    onFinished()
                }
            }
        }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.share.application.usecase.ShareWithCallbackUseCase" }
}
