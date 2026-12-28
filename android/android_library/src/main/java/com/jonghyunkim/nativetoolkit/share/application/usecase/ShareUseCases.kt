package com.jonghyunkim.nativetoolkit.share.application.usecase

/**
 * The share operations of 1.x, one use case each.
 *
 * Deprecated since 3.0.0: use `AndroidShareManager`, which has the same operations. It still works, and a later
 * major version removes it.
 */
@Deprecated("Use AndroidShareManager.getInstance(context)")
public class ShareUseCases internal constructor(operations: ShareOperations) {
    public val shareText: ShareTextUseCase = operations.shareText
    public val shareImage: ShareImageUseCase = operations.shareImage
    public val shareImages: ShareMultipleImagesUseCase = operations.shareImages
    public val shareFile: ShareFileUseCase = operations.shareFile
    public val shareFiles: ShareMultipleFilesUseCase = operations.shareFiles
    public val registerDirectShareTarget: RegisterDirectShareTargetUseCase = operations.registerDirectShareTarget
    public val removeDirectShareTargets: RemoveDirectShareTargetsUseCase = operations.removeDirectShareTargets
    public val shareWithCallback: ShareWithCallbackUseCase = operations.shareWithCallback
    public val cancelPendingCallback: CancelPendingShareCallbackUseCase = operations.cancelPendingCallback
}
