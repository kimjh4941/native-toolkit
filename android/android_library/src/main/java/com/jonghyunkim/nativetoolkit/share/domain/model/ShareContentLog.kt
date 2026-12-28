package com.jonghyunkim.nativetoolkit.share.domain.model

/**
 * Describes [ShareContent] for logs without the shared text or subject.
 *
 * `ShareContent.toString()` is public behavior and stays unchanged, so log sites call this instead.
 */
internal fun ShareContent.logSafeDescription(): String =
    "textLength: ${text.length}, hasTitle: ${title != null}, hasSubject: ${subject != null}, mimeType: $mimeType"

/** Describes [SharePreviewOptions] for logs without the title or the name of the thumbnail. */
internal fun SharePreviewOptions.logSafeDescription(): String =
    "hasTitle: ${title != null}, hasThumbnail: ${thumbnailPath != null}"
