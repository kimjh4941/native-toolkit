package com.jonghyunkim.nativetoolkit.clipboard.application.usecase

import com.jonghyunkim.nativetoolkit.clipboard.application.port.ClipboardRepository

/**
 * The clipboard operations of the library, one use case each. `AndroidClipboardManager` uses them; the deprecated
 * `ClipboardUseCases` hands out the same ones.
 *
 * @param repository Executes the operations.
 */
internal class ClipboardOperations(repository: ClipboardRepository) {
    val copyPlainText = CopyPlainTextUseCase(repository)
    val copyHtmlText = CopyHtmlTextUseCase(repository)
    val copyUri = CopyUriUseCase(repository)
    val copyMultipleText = CopyMultipleTextUseCase(repository)
    val read = ReadClipboardUseCase(repository)
    val hasClip = HasClipUseCase(repository)
    val getDescription = GetClipDescriptionUseCase(repository)
    val clear = ClearClipboardUseCase(repository)
}
