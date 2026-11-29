//
//  DialogError.swift
//  MacLibrary
//

import Foundation

/// Errors that can occur while configuring or presenting dialogs.
///
/// Each case has a stable ``errorCode`` (1301 to 1308).
///
/// - Important: All errors are surfaced via the `Result` returned in completion handlers (or
///   thrown by the `async` forms). Use ``localizedDescription`` for a developer-friendly message.
///   Do **not** show these raw messages directly to end users unless you provide localization.
public enum DialogError: Error {
    /// The request is not valid: an empty title, more than one default button, or an icon that
    /// fails validation. The value describes the problem in English.
    case invalidConfiguration(String)
    /// An alert without buttons.
    case noButtons
    /// No window to present from (``PresenterSelection/keyOrMainWindow`` or
    /// ``PresenterSelection/window(_:)`` found none).
    case noPresenter
    /// ``PresenterSelection/foreground``: the app is not in the foreground.
    case notForeground
    /// The request was cancelled through ``MacDialogManager/cancel(_:)``.
    case cancelled
    /// The dialog was closed by the app or the system without one of its buttons (or the panel's
    /// own buttons) being used: `NSApp.abortModal()` or `NSApp.stopModal()` while it was open.
    case cancelledBySystem
    /// The request box is already used by another request.
    case invalidRequest
    /// The dialog returned something the library does not know (for example a modal response that
    /// is not one of its buttons), or the system failed. The detail is the system error, when there
    /// is one.
    case executionFailed(FailureDetail?)

    /// The stable number of the case.
    public var errorCode: Int {
        switch self {
        case .invalidConfiguration: return 1301
        case .noButtons: return 1302
        case .noPresenter: return 1303
        case .notForeground: return 1304
        case .cancelled: return 1305
        case .cancelledBySystem: return 1306
        case .invalidRequest: return 1307
        case .executionFailed: return 1308
        }
    }

    /// Human readable description for debugging.
    public var localizedDescription: String {
        switch self {
        case .invalidConfiguration(let message):
            return "Invalid dialog configuration: \(message)"
        case .noButtons:
            return "No buttons specified for dialog"
        case .noPresenter:
            return "No window to present the dialog from"
        case .notForeground:
            return "The app is not in the foreground"
        case .cancelled:
            return "The dialog was cancelled"
        case .cancelledBySystem:
            return "The dialog was closed without an answer"
        case .invalidRequest:
            return "The request box is already used by another request"
        case .executionFailed(let detail):
            guard let detail else { return "Dialog execution failed" }
            return "Dialog execution failed: \(detail.domain) \(detail.code)"
        }
    }

    /// The case name without its value, for the logs (the value of `invalidConfiguration` is
    /// harmless, but the rule is the same for every error; mac.md).
    var logName: String {
        switch self {
        case .invalidConfiguration: return "invalidConfiguration"
        case .noButtons: return "noButtons"
        case .noPresenter: return "noPresenter"
        case .notForeground: return "notForeground"
        case .cancelled: return "cancelled"
        case .cancelledBySystem: return "cancelledBySystem"
        case .invalidRequest: return "invalidRequest"
        case .executionFailed: return "executionFailed"
        }
    }
}
