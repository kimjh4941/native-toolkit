package com.jonghyunkim.nativetoolkit.share.application.usecase

import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.share.application.port.ShareRepository
import com.jonghyunkim.nativetoolkit.share.domain.error.ShareDomainError

/**
 * Use case for sharing multiple files via the Sharesheet.
 *
 * @param repository Share repository.
 */
public class ShareMultipleFilesUseCase internal constructor(private val repository: ShareRepository) {
    /**
     * Validates and executes the share multiple files operation.
     *
     * @param filePaths List of absolute paths to files. Must not be empty.
     */
    public operator fun invoke(filePaths: List<String>) {
        NtkLog.d(TAG) { "[invoke] fileCount: ${filePaths.size}" }
        if (filePaths.isEmpty()) throw ShareDomainError.EmptyFileList
        repository.shareFiles(filePaths)
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.share.application.usecase.ShareMultipleFilesUseCase" }
}
