//
//  DialogRequest.swift
//  MacLibrary
//

import Foundation

/// The visual style of an alert.
public enum DialogStyle: Sendable {
    /// An informational alert (the default style).
    case informational
    /// A warning.
    case warning
    /// A critical alert (shown with a caution badge).
    case critical
}

/// The suppression checkbox of an alert ("Do not show this message again").
public struct DialogSuppression: Sendable {
    /// The checkbox title, or `nil` for the system's default title.
    public let title: String?

    /// Creates a suppression checkbox.
    /// - Parameter title: The checkbox title, or `nil` for the system's default title.
    public init(title: String?) {
        self.title = title
    }
}

/// One dialog to show with ``MacDialogManager/show(_:presenter:requestBox:completion:)``.
///
/// The values are plain data (no AppKit object), so a request can be built on any thread.
public enum DialogRequest: Sendable {
    /// An alert (`NSAlert`).
    ///
    /// - Parameters:
    ///   - title: The message text. Must not be empty.
    ///   - message: The informative text under the title.
    ///   - style: The alert's style.
    ///   - buttons: The buttons, in order (the answer's `index` counts from 0 in this order). At
    ///     least one, and at most one default button.
    ///   - suppression: Shows the suppression checkbox when not `nil`.
    ///   - icon: Replaces the app icon.
    ///   - onHelp: Shows the help button when not `nil`, and is called on the main thread each
    ///     time it is pressed. The alert stays open, and the completion is not called for it. It
    ///     is never called after the request completed (also after a cancellation).
    case alert(title: String, message: String?, style: DialogStyle, buttons: [DialogButton],
               suppression: DialogSuppression?, icon: IconConfiguration?,
               onHelp: (@MainActor @Sendable () -> Void)?)
    /// An open panel (`NSOpenPanel`) for files and/or folders.
    ///
    /// - Parameters:
    ///   - title: The panel title. Must not be empty.
    ///   - message: The text shown in the panel.
    ///   - options: What can be chosen, and how.
    case openPanel(title: String, message: String?, options: OpenDialogOptions)
    /// A save panel (`NSSavePanel`).
    ///
    /// - Parameters:
    ///   - title: The panel title. Must not be empty.
    ///   - message: The text shown in the panel.
    ///   - nameFieldStringValue: The initial file name.
    ///   - allowedContentTypes: Filename extensions (no leading dot) to filter with.
    ///   - directoryURL: The initial directory.
    case savePanel(title: String, message: String?, nameFieldStringValue: String?,
                   allowedContentTypes: [String]?, directoryURL: URL?)

    /// The kind of the request, for the logs.
    var logName: String {
        switch self {
        case .alert: return "alert"
        case .openPanel: return "openPanel"
        case .savePanel: return "savePanel"
        }
    }
}

/// The answer to a ``DialogRequest``.
public enum DialogAnswer: Sendable, Equatable {
    /// The alert was closed with one of its buttons.
    ///
    /// - Parameters:
    ///   - index: The position of the button in the request's `buttons`, from 0.
    ///   - title: The button's title.
    ///   - suppressionChecked: Whether the suppression checkbox was checked (`false` when it was
    ///     not shown).
    case button(index: Int, title: String, suppressionChecked: Bool)
    /// The open panel was closed. `paths` is empty when the user closed it without choosing
    /// (this is an answer, not a failure); `directory` is then empty too.
    case openPanel(paths: [String], directory: String)
    /// The save panel was closed. `path` is `nil` when the user closed it without choosing.
    case savePanel(path: String?)

    /// The kind of the answer, without its values (titles and paths are not logged).
    var logName: String {
        switch self {
        case .button: return "button"
        case .openPanel(let paths, _): return paths.isEmpty ? "openPanel(cancelled)" : "openPanel(\(paths.count))"
        case .savePanel(let path): return path == nil ? "savePanel(cancelled)" : "savePanel(chosen)"
        }
    }
}
