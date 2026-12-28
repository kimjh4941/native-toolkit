package com.jonghyunkim.nativetoolkit.clipboard.application.usecase

import com.jonghyunkim.nativetoolkit.clipboard.application.port.ClipboardRepository
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipDescriptionInfo
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog

/**
 * Use case for reading clipboard metadata without touching the clip body.
 *
 * @param repository Clipboard repository.
 */
public class GetClipDescriptionUseCase internal constructor(private val repository: ClipboardRepository) {
    /**
     * Reads clipboard metadata.
     *
     * @return Metadata, or null if the clipboard is empty.
     */
    public operator fun invoke(): ClipDescriptionInfo? {
        NtkLog.d(TAG) { "[invoke]" }
        return repository.getDescription()
    }

    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.clipboard.application.usecase.GetClipDescriptionUseCase" }
}
