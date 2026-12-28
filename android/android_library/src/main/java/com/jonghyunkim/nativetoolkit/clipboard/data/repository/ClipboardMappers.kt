package com.jonghyunkim.nativetoolkit.clipboard.data.repository

import android.annotation.SuppressLint
import android.content.ClipData
import android.content.ClipDescription
import android.content.ContentResolver
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipDescriptionInfo
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipItemData
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipReadResult
import android.os.PersistableBundle
import androidx.core.net.toUri

/**
 * Converts [content] into a platform [ClipData], applying the sensitive-content flag when set.
 *
 * @param resolver Used to resolve MIME types for URI content.
 */
internal fun ClipContent.toClipData(resolver: ContentResolver): ClipData {
    val clipData = when (this) {
        is ClipContent.PlainText -> ClipData.newPlainText(label, text)
        is ClipContent.HtmlText -> ClipData.newHtmlText(label, plainText, htmlText)
        is ClipContent.UriContent -> ClipData.newUri(resolver, label, uri.toUri())
        is ClipContent.MultipleText -> {
            val data = ClipData.newPlainText(label, texts.first())
            texts.drop(1).forEach { data.addItem(ClipData.Item(it)) }
            data
        }
    }
    if (isSensitive) clipData.applySensitiveFlag()
    return clipData
}

// The key is a text the compiler copies into the code, so it is there below API 33 too.
@SuppressLint("InlinedApi")
private fun ClipData.applySensitiveFlag() {
    val extras = description.extras ?: PersistableBundle()
    extras.putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true)
    description.extras = extras
}

/**
 * Converts a platform [ClipData] into a domain [ClipReadResult].
 */
internal fun ClipData.toReadResult(): ClipReadResult {
    val items = (0 until itemCount).map { index ->
        val item = getItemAt(index)
        ClipItemData(
            text = item.text?.toString(),
            htmlText = item.htmlText,
            uri = item.uri?.toString(),
            coercedText = item.text?.toString() ?: item.uri?.toString()
        )
    }
    val mimeTypes = (0 until description.mimeTypeCount).map { description.getMimeType(it) }
    return ClipReadResult(
        label = description.label?.toString(),
        mimeTypes = mimeTypes,
        items = items
    )
}

/**
 * Converts a platform [ClipDescription] into a domain [ClipDescriptionInfo].
 */
internal fun ClipDescription.toDescriptionInfo(): ClipDescriptionInfo {
    val mimeTypes = (0 until mimeTypeCount).map { getMimeType(it) }
    return ClipDescriptionInfo(
        label = label?.toString(),
        mimeTypes = mimeTypes,
        isStyledText = isStyledText,
        classificationStatus = runCatching { classificationStatus }.getOrNull()
    )
}
