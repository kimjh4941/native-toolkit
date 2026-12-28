package com.jonghyunkim.nativetoolkit.share

import android.content.Context
import com.jonghyunkim.nativetoolkit.common.event.EventHub
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.share.application.usecase.CancelShareSelectionUseCase
import com.jonghyunkim.nativetoolkit.share.application.usecase.ShareForSelectionUseCase
import com.jonghyunkim.nativetoolkit.share.application.usecase.ShareTextWithActionsUseCase
import com.jonghyunkim.nativetoolkit.share.application.usecase.ShareOperations
import com.jonghyunkim.nativetoolkit.share.data.repository.ShareRepositoryImpl
import com.jonghyunkim.nativetoolkit.share.domain.model.DirectShareTarget
import com.jonghyunkim.nativetoolkit.share.domain.model.ShareChooserAction
import com.jonghyunkim.nativetoolkit.share.domain.model.ShareContent
import com.jonghyunkim.nativetoolkit.share.domain.model.SharePreviewOptions
import com.jonghyunkim.nativetoolkit.share.domain.model.ShareSelection
import com.jonghyunkim.nativetoolkit.share.domain.model.logSafeDescription
import com.jonghyunkim.nativetoolkit.share.presentation.ShareEvents

/**
 * The entry point for sharing (Kotlin API design 6.3, 8.9).
 *
 * The existing operations take the same arguments and give the same results and exceptions as
 * the use cases of 1.x; custom chooser actions are typed, through [shareTextWithActions]. This class only
 * delegates; it keeps no Activity.
 *
 * @param operations The share operations.
 * @param shareForSelectionUseCase Opens the Sharesheet and reports the pick as an event.
 * @param cancelShareSelectionUseCase Stops waiting for a pick.
 * @param shareTextWithActionsUseCase Shares text with typed chooser actions.
 */
public class AndroidShareManager internal constructor(
    private val operations: ShareOperations,
    private val shareForSelectionUseCase: ShareForSelectionUseCase,
    private val cancelShareSelectionUseCase: CancelShareSelectionUseCase,
    private val shareTextWithActionsUseCase: ShareTextWithActionsUseCase
) {

    /** Taps on the actions of [shareTextWithActions], as the action ID. Main thread. */
    public val chooserActions: EventHub<String> get() = ShareEvents.chooserActions

    /** Apps picked in Sharesheets opened by [shareForSelection]. Main thread. */
    public val selections: EventHub<ShareSelection> get() = ShareEvents.selections

    /**
     * Shares text or a URL.
     *
     * @param content The content.
     * @param preview Rich-preview options.
     */
    public fun shareText(content: ShareContent, preview: SharePreviewOptions = SharePreviewOptions()) {
        NtkLog.d(TAG) { "[shareText] content: ${content.logSafeDescription()}, preview: (${preview.logSafeDescription()})" }
        // The deprecated JSON form with no actions is the existing share (Kotlin API design 8.13, IT-27).
        @Suppress("DEPRECATION")
        operations.shareText(content, preview)
    }

    /**
     * Shares one image.
     *
     * @param filePath The image file.
     * @param mimeType Its MIME type.
     */
    public fun shareImage(filePath: String, mimeType: String) {
        NtkLog.d(TAG) { "[shareImage] filePathLength: ${filePath.length}, mimeType: $mimeType" }
        operations.shareImage(filePath, mimeType)
    }

    /**
     * Shares several images.
     *
     * @param filePaths The image files.
     */
    public fun shareImages(filePaths: List<String>) {
        NtkLog.d(TAG) { "[shareImages] fileCount: ${filePaths.size}" }
        operations.shareImages(filePaths)
    }

    /**
     * Shares one file.
     *
     * @param filePath The file.
     */
    public fun shareFile(filePath: String) {
        NtkLog.d(TAG) { "[shareFile] filePathLength: ${filePath.length}" }
        operations.shareFile(filePath)
    }

    /**
     * Shares several files.
     *
     * @param filePaths The files.
     */
    public fun shareFiles(filePaths: List<String>) {
        NtkLog.d(TAG) { "[shareFiles] fileCount: ${filePaths.size}" }
        operations.shareFiles(filePaths)
    }

    /**
     * Registers a Direct Share target.
     *
     * @param target The target.
     * @param iconBytes Its icon image.
     */
    public fun registerDirectShareTarget(target: DirectShareTarget, iconBytes: ByteArray) {
        NtkLog.d(TAG) { "[registerDirectShareTarget] targetId: ${target.id}, iconBytes.size: ${iconBytes.size}" }
        operations.registerDirectShareTarget(target, iconBytes)
    }

    /**
     * Removes Direct Share targets.
     *
     * @param ids The target IDs.
     */
    public fun removeDirectShareTargets(ids: List<String>) {
        NtkLog.d(TAG) { "[removeDirectShareTargets] ids: $ids" }
        operations.removeDirectShareTargets(ids)
    }

    /**
     * Shares text and reports the picked app to [onResult]; [onFinished] runs once after any
     * result, including Copy and Edit. Opening another Sharesheet replaces this wait.
     *
     * @param content The content.
     * @param preview Rich-preview options.
     * @param onResult Receives the picked package, or `null` when Android did not report it.
     * @param onFinished Runs after the result is handled.
     */
    public fun shareWithCallback(
        content: ShareContent,
        preview: SharePreviewOptions = SharePreviewOptions(),
        onResult: (String?) -> Unit,
        onFinished: () -> Unit = {}
    ) {
        NtkLog.d(TAG) { "[shareWithCallback] content: ${content.logSafeDescription()}, preview: (${preview.logSafeDescription()}), onResult: $onResult, onFinished: $onFinished" }
        operations.shareWithCallback(content, preview, onResult, onFinished)
    }

    /** Stops waiting for the result of [shareWithCallback]. */
    public fun cancelPendingCallback() {
        NtkLog.d(TAG) { "[cancelPendingCallback]" }
        operations.cancelPendingCallback()
    }

    /**
     * Shares text with typed chooser actions (shown on API 34 and later). Taps arrive through
     * [chooserActions]; the actions of earlier shares stop working.
     *
     * @param content The content.
     * @param actions The actions; IDs must be non-empty and unique.
     * @param preview Rich-preview options.
     */
    public fun shareTextWithActions(
        content: ShareContent,
        actions: List<ShareChooserAction>,
        preview: SharePreviewOptions = SharePreviewOptions()
    ) {
        NtkLog.d(TAG) { "[shareTextWithActions] content: ${content.logSafeDescription()}, actionCount: ${actions.size}, preview: (${preview.logSafeDescription()})" }
        shareTextWithActionsUseCase(content, actions, preview)
    }

    /**
     * Opens the Sharesheet and returns a token; the picked app arrives through [selections] with
     * that token. Closing the Sharesheet or a non-selection result sends nothing.
     *
     * @param content The content.
     * @param preview Rich-preview options.
     * @return The token.
     */
    public fun shareForSelection(content: ShareContent, preview: SharePreviewOptions = SharePreviewOptions()): Long {
        NtkLog.d(TAG) { "[shareForSelection] content: ${content.logSafeDescription()}, preview: (${preview.logSafeDescription()})" }
        return shareForSelectionUseCase(content, preview)
    }

    /**
     * Stops waiting for the pick of [token]. Does nothing when another Sharesheet was opened since.
     *
     * @param token A value returned by [shareForSelection].
     */
    public fun cancelShareSelection(token: Long) {
        NtkLog.d(TAG) { "[cancelShareSelection] token: $token" }
        cancelShareSelectionUseCase(token)
    }

    public companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.share.AndroidShareManager"

        @Volatile
        private var instance: AndroidShareManager? = null

        /**
         * Returns the process-wide instance.
         *
         * @param context Any Context; only its Application Context is kept.
         */
        @JvmStatic
        public fun getInstance(context: Context): AndroidShareManager {
            NtkLog.d(TAG) { "[getInstance] context: $context" }
            return instance ?: synchronized(this) {
                instance ?: create(context.applicationContext).also { instance = it }
            }
        }

        private fun create(appContext: Context): AndroidShareManager {
            NtkLog.d(TAG) { "[create] appContext: $appContext" }
            val repository = ShareRepositoryImpl(appContext)
            return AndroidShareManager(
                operations = ShareOperations(repository),
                shareForSelectionUseCase = ShareForSelectionUseCase(repository),
                cancelShareSelectionUseCase = CancelShareSelectionUseCase(repository),
                shareTextWithActionsUseCase = ShareTextWithActionsUseCase(repository)
            )
        }
    }
}
