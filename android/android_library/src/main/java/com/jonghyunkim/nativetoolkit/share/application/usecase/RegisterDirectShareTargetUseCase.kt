package com.jonghyunkim.nativetoolkit.share.application.usecase

import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.share.application.port.ShareRepository
import com.jonghyunkim.nativetoolkit.share.domain.model.DirectShareTarget

/**
 * Use case for registering a Direct Share shortcut target.
 *
 * @param repository Share repository.
 */
public class RegisterDirectShareTargetUseCase internal constructor(private val repository: ShareRepository) {
    /**
     * Registers a Direct Share target with the given icon bytes.
     *
     * @param target Target metadata including id, label, and category.
     * @param iconBytes Raw bytes of the icon image (PNG or JPEG).
     */
    public operator fun invoke(target: DirectShareTarget, iconBytes: ByteArray) {
        NtkLog.d(TAG) { "[invoke] targetId: ${target.id}, iconBytes.size: ${iconBytes.size}" }
        repository.registerDirectShareTarget(target, iconBytes)
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.share.application.usecase.RegisterDirectShareTargetUseCase" }
}
