package com.jonghyunkim.nativetoolkit.share.application.usecase

import com.jonghyunkim.nativetoolkit.share.application.port.ShareRepository
import com.jonghyunkim.nativetoolkit.share.domain.error.ShareDomainError
import android.util.Log

/**
 * Use case for sharing multiple images via the Sharesheet.
 *
 * @param repository Share repository.
 */
public class ShareMultipleImagesUseCase internal constructor(private val repository: ShareRepository) {
    /**
     * Validates and executes the share multiple images operation.
     *
     * @param filePaths List of absolute paths to image files. Must not be empty.
     */
    public operator fun invoke(filePaths: List<String>) {
        Log.d(TAG, "[invoke] filePaths: $filePaths")
        if (filePaths.isEmpty()) throw ShareDomainError.EmptyFileList
        repository.shareImages(filePaths)
    }
    public companion object { private const val TAG = "ShareMultipleImagesUseCase" }
}
