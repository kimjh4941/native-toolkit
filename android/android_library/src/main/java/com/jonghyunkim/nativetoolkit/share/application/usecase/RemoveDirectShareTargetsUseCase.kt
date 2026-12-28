package com.jonghyunkim.nativetoolkit.share.application.usecase

import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.share.application.port.ShareRepository
import com.jonghyunkim.nativetoolkit.share.domain.error.ShareDomainError

/**
 * Use case for removing Direct Share shortcut targets by ID.
 *
 * @param repository Share repository.
 */
public class RemoveDirectShareTargetsUseCase internal constructor(private val repository: ShareRepository) {
    /**
     * Removes Direct Share targets for the given shortcut IDs.
     *
     * @param ids List of shortcut IDs to remove. Must not be empty.
     */
    public operator fun invoke(ids: List<String>) {
        NtkLog.d(TAG) { "[invoke] ids: $ids" }
        if (ids.isEmpty()) throw ShareDomainError.EmptyIdList
        repository.removeDirectShareTargets(ids)
    }
    public companion object { private const val TAG = "com.jonghyunkim.nativetoolkit.share.application.usecase.RemoveDirectShareTargetsUseCase" }
}
