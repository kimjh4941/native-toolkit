package com.jonghyunkim.nativetoolkit.share.domain.error

/**
 * Domain errors for share operations.
 */
public sealed class ShareDomainError : Exception() {
    /** Share text is blank. */
    public data object EmptyContent : ShareDomainError()
    /** No app is available to handle the share intent. */
    public data object NoShareTarget : ShareDomainError()
    /** The specified file does not exist at the given path. */
    public data class FileNotFound(val path: String) : ShareDomainError()
    /** The file cannot be shared because the path is outside the FileProvider scope. */
    public data class IllegalFileAccess(val path: String) : ShareDomainError()
    /** The MIME type is blank or invalid. */
    public data class InvalidMimeType(val mimeType: String) : ShareDomainError()
    /** Direct Share target registration failed. */
    public data class DirectShareRegistrationFailed(val reason: String) : ShareDomainError()
    /** Shortcut ID list for removal is empty. */
    public data object EmptyIdList : ShareDomainError()
    /** File path list for multi-file share is empty. */
    public data object EmptyFileList : ShareDomainError()
    /** Base64 icon decoding failed for the given target ID. */
    public data class InvalidBase64Icon(val id: String) : ShareDomainError()
    /** A chooser action has an empty or duplicate ID, or an icon that is not a readable image. */
    public data class InvalidChooserAction(val id: String) : ShareDomainError()
}
