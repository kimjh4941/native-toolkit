package com.jonghyunkim.nativetoolkit.share.application.usecase

import com.jonghyunkim.nativetoolkit.share.application.port.ShareRepository
import com.jonghyunkim.nativetoolkit.share.domain.model.DirectShareTarget
import android.util.Log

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
        Log.d(TAG, "[invoke] target: $target, iconBytes.size: ${iconBytes.size}")
        repository.registerDirectShareTarget(target, iconBytes)
    }
    public companion object { private const val TAG = "RegisterDirectShareTargetUseCase" }
}
