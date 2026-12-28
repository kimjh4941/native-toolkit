package com.jonghyunkim.nativetoolkit.clipboard.application.usecase

/**
 * The clipboard operations of 1.x, one use case each.
 *
 * Deprecated since 3.0.0: use `AndroidClipboardManager`, which has the same operations. It still works, and a later
 * major version removes it.
 */
@Deprecated("Use AndroidClipboardManager.getInstance(context)")
public class ClipboardUseCases internal constructor(operations: ClipboardOperations) {
    public val copyPlainText: CopyPlainTextUseCase = operations.copyPlainText
    public val copyHtmlText: CopyHtmlTextUseCase = operations.copyHtmlText
    public val copyUri: CopyUriUseCase = operations.copyUri
    public val copyMultipleText: CopyMultipleTextUseCase = operations.copyMultipleText
    public val read: ReadClipboardUseCase = operations.read
    public val hasClip: HasClipUseCase = operations.hasClip
    public val getDescription: GetClipDescriptionUseCase = operations.getDescription
    public val clear: ClearClipboardUseCase = operations.clear
}
