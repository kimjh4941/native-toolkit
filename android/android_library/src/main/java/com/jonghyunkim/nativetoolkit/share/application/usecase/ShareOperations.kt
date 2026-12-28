package com.jonghyunkim.nativetoolkit.share.application.usecase

import com.jonghyunkim.nativetoolkit.share.application.port.ShareRepository

/**
 * The share operations of the library, one use case each. `AndroidShareManager` uses them; the deprecated
 * `ShareUseCases` hands out the same ones.
 *
 * @param repository Executes the operations.
 */
internal class ShareOperations(repository: ShareRepository) {
    val shareText = ShareTextUseCase(repository)
    val shareImage = ShareImageUseCase(repository)
    val shareImages = ShareMultipleImagesUseCase(repository)
    val shareFile = ShareFileUseCase(repository)
    val shareFiles = ShareMultipleFilesUseCase(repository)
    val registerDirectShareTarget = RegisterDirectShareTargetUseCase(repository)
    val removeDirectShareTargets = RemoveDirectShareTargetsUseCase(repository)
    val shareWithCallback = ShareWithCallbackUseCase(repository)
    val cancelPendingCallback = CancelPendingShareCallbackUseCase(repository)
}
