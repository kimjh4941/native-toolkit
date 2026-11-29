//
//  DialogOptions.swift
//  MacLibrary
//

import AppKit

/// Container describing how an `NSAlert` should be rendered, including button ordering,
/// optional suppression checkbox, and an icon/accessory view.
///
/// Used by ``MacDialogManager/showDialog(title:message:options:completion:)``. It holds AppKit
/// values (`NSAlert.Style`, `accessoryView`), so it stays with the presentation layer; the library
/// turns it into a ``DialogRequest/alert(title:message:style:buttons:suppression:icon:onHelp:)``.
///
/// - Important: The order of `buttons` determines `DialogResult.buttonIndex`.
public struct DialogOptions: Sendable {
    /// The visual style of the alert (`informational`, `warning`, `critical`).
    public var alertStyle: NSAlert.Style
    /// Buttons displayed in the alert (in the provided order).
    public var buttons: [DialogButton]
    /// Whether the help button is shown.
    public var showsHelp: Bool
    /// Whether a suppression checkbox ("Do not show again") is shown.
    public var showsSuppressionButton: Bool
    /// Custom title for the suppression checkbox.
    public var suppressionButtonTitle: String?
    /// Optional icon (overrides the default app icon).
    public var icon: IconConfiguration?
    /// Optional accessory view embedded below the message text.
    public var accessoryView: NSView?
    /// Called on the main thread each time the help button is pressed (with ``showsHelp``).
    ///
    /// The alert stays open and the completion is not called for the help button: the completion
    /// is called once, when a button closes the alert. Before 2.0.0 the help button called the
    /// completion with `helpButtonPressed == true`.
    public var onHelp: (@MainActor @Sendable () -> Void)?

    /// Creates the options of an alert.
    /// - Parameters:
    ///   - alertStyle: The visual style.
    ///   - buttons: The buttons, in order.
    ///   - showsHelp: Whether the help button is shown (set ``onHelp`` to learn of a press).
    ///   - showsSuppressionButton: Whether the suppression checkbox is shown.
    ///   - suppressionButtonTitle: The checkbox title, or `nil` for the system's.
    ///   - icon: Replaces the app icon.
    ///   - accessoryView: A view embedded below the message text.
    public init(
        alertStyle: NSAlert.Style,
        buttons: [DialogButton],
        showsHelp: Bool = false,
        showsSuppressionButton: Bool = false,
        suppressionButtonTitle: String? = nil,
        icon: IconConfiguration? = nil,
        accessoryView: NSView? = nil
    ) {
        self.alertStyle = alertStyle
        self.buttons = buttons
        self.showsHelp = showsHelp
        self.showsSuppressionButton = showsSuppressionButton
        self.suppressionButtonTitle = suppressionButtonTitle
        self.icon = icon
        self.accessoryView = accessoryView
    }

    /// The request of these options. The help button stays shown with ``showsHelp`` even without
    /// ``onHelp`` (as before 2.0.0); ``accessoryView`` is attached separately.
    func request(title: String, message: String?) -> DialogRequest {
        .alert(title: title, message: message, style: DialogStyle(alertStyle), buttons: buttons,
               suppression: showsSuppressionButton ? DialogSuppression(title: suppressionButtonTitle) : nil,
               icon: icon, onHelp: onHelp)
    }
}

extension DialogStyle {
    init(_ style: NSAlert.Style) {
        switch style {
        case .warning: self = .warning
        case .critical: self = .critical
        case .informational: self = .informational
        @unknown default: self = .informational
        }
    }

    var alertStyle: NSAlert.Style {
        switch self {
        case .informational: return .informational
        case .warning: return .warning
        case .critical: return .critical
        }
    }
}
