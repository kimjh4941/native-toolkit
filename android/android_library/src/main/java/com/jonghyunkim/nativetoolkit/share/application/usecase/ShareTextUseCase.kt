package com.jonghyunkim.nativetoolkit.share.application.usecase

import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.share.application.port.ShareRepository
import com.jonghyunkim.nativetoolkit.share.application.port.RichPreviewShareRepository
import com.jonghyunkim.nativetoolkit.share.domain.error.ShareDomainError
import com.jonghyunkim.nativetoolkit.share.domain.model.ShareContent
import com.jonghyunkim.nativetoolkit.share.domain.model.logSafeDescription
import com.jonghyunkim.nativetoolkit.share.domain.model.SharePreviewOptions

/**
 * Use case for sharing text or URL content via the Sharesheet.
 *
 * @param repository Share repository.
 */
public class ShareTextUseCase internal constructor(private val repository: ShareRepository) {
    /**
     * Validates and executes the share text operation.
     *
     * @param content Text content to share.
     */
    public operator fun invoke(content: ShareContent) {
        NtkLog.d(TAG) { "[invoke] content: ${content.logSafeDescription()}" }
        if (content.text.isBlank()) throw ShareDomainError.EmptyContent
        if (content.mimeType.isBlank()) throw ShareDomainError.InvalidMimeType(content.mimeType)
        repository.shareText(content)
    }

    /**
     * Validates and executes text sharing with rich-preview options.
     *
     * Repositories that do not implement [RichPreviewShareRepository] still share the body without
     * a rich preview, preserving compatibility with existing repository implementations. Custom
     * chooser actions are shared with [ShareTextWithActionsUseCase].
     *
     * @param content Text content to share.
     * @param preview Rich-preview options.
     */
    public operator fun invoke(content: ShareContent, preview: SharePreviewOptions) {
        NtkLog.d(TAG) { "[invoke] content: ${content.logSafeDescription()}, preview: (${preview.logSafeDescription()})" }
        if (content.text.isBlank()) throw ShareDomainError.EmptyContent
        if (content.mimeType.isBlank()) throw ShareDomainError.InvalidMimeType(content.mimeType)
        val richPreviewRepository = repository as? RichPreviewShareRepository
        if (richPreviewRepository != null) {
            richPreviewRepository.shareText(content, preview)
        } else {
            repository.shareText(content)
        }
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.share.application.usecase.ShareTextUseCase" }
}
