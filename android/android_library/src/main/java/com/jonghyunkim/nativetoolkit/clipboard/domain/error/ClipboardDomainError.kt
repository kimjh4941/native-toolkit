package com.jonghyunkim.nativetoolkit.clipboard.domain.error

/**
 * Domain errors for clipboard operations.
 */
public sealed class ClipboardDomainError : Exception() {
    /** Copy content is blank (HTML body or required text is empty). */
    public data object EmptyContent : ClipboardDomainError()
    /** The item list for a multiple-text copy is empty. */
    public data object EmptyItemList : ClipboardDomainError()
    /** The URI is blank or cannot be parsed. */
    public data class InvalidUri(val uri: String) : ClipboardDomainError()
    /** ClipboardManager could not be obtained from the system. */
    public data object ClipboardUnavailable : ClipboardDomainError()
    /**
     * Read was explicitly denied by the system (SecurityException).
     *
     * A plain null result (empty clipboard, or an implicit null caused by background read
     * restrictions) is not mapped to this error; it is treated as the normal empty case.
     */
    public data object ReadNotAllowed : ClipboardDomainError()
}
