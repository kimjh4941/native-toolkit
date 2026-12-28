package com.jonghyunkim.nativetoolkit.share.application.usecase

import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.share.application.port.RichPreviewShareRepository
import com.jonghyunkim.nativetoolkit.share.application.port.ShareRepository

/**
 * Use case for cancelling the pending share-callback BroadcastReceiver.
 *
 * @param repository Share repository.
 */
public class CancelPendingShareCallbackUseCase internal constructor(private val repository: ShareRepository) {
    /**
     * Cancels any registered share-callback receiver, preventing further notifications.
     */
    public operator fun invoke() {
        NtkLog.d(TAG) { "[invoke]" }
        (repository as? RichPreviewShareRepository)?.cancelPendingCallback()
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.share.application.usecase.CancelPendingShareCallbackUseCase" }
}
