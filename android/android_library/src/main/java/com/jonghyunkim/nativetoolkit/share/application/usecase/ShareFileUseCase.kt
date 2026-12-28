package com.jonghyunkim.nativetoolkit.share.application.usecase

import com.jonghyunkim.nativetoolkit.share.application.port.ShareRepository
import com.jonghyunkim.nativetoolkit.share.domain.error.ShareDomainError
import android.util.Log
import java.io.File

/**
 * Use case for sharing a single file via the Sharesheet.
 *
 * @param repository Share repository.
 */
public class ShareFileUseCase internal constructor(private val repository: ShareRepository) {
    /**
     * Validates and executes the share file operation.
     *
     * @param filePath Absolute path to the file. The file must exist.
     */
    public operator fun invoke(filePath: String) {
        Log.d(TAG, "[invoke] filePath: $filePath")
        if (!File(filePath).exists()) throw ShareDomainError.FileNotFound(filePath)
        repository.shareFile(filePath)
    }
    public companion object { private const val TAG = "ShareFileUseCase" }
}
