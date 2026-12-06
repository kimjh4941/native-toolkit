//
//  PresenterSelection.swift
//  MacLibrary
//

/// How an operation that shows system UI chooses the window to present from.
///
/// Pass one to the operations that present a dialog, a panel or a share picker.
///
/// | Value | Used by | Window | When none is found |
/// |---|---|---|---|
/// | ``applicationModal`` | The default of dialogs and panels | None: the dialog is application-modal and is shown without looking for a window, also in an app without windows (a menu bar app, or with every window closed) | Never fails for a dialog or a panel. Sharing fails as no presenter (a picker needs a window to anchor on) |
/// | ``keyOrMainWindow`` | The default of sharing | The key window, otherwise the main window | Fails as no presenter |
/// | ``foreground`` | The C interface | The same window as ``keyOrMainWindow``, and the app must be active and that window visible, not minimized and on the active Space | Fails as not in the foreground |
/// | ``window(_:)`` | Your code | The window the closure returns, called once on the main thread | Fails as no presenter |
///
/// The window of a modal session (an alert or a panel that is open, of this library or of the
/// app) and panels are never chosen. When a modal window of the app is open as sharing starts,
/// sharing fails as no presenter instead of showing a picker that the modal session would close.
///
/// The type is a struct with static members, so that a value reads like an enum case at the call
/// site (`presenter: .foreground`) and later values can be added without breaking a `switch`.
/// Values cannot be compared, because one of them holds a closure.
///
/// ## Threading
/// `PresenterSelection` is `Sendable`, so it can be passed to the operations from any thread.
/// The closure of ``window(_:)`` always runs on the main thread.
public struct PresenterSelection: Sendable {
    /// The internal form. `provided` keeps the closure as `AnyObject` so that this Domain file
    /// does not import AppKit; `PresenterSelection+AppKit.swift` builds it from a window.
    enum Kind: Sendable {
        case applicationModal
        case keyOrMainWindow
        case foreground
        case provided(@MainActor @Sendable () -> AnyObject?)
    }

    let kind: Kind

    init(kind: Kind) {
        self.kind = kind
    }

    /// No window: an application-modal dialog, shown as the dialogs of this library were shown
    /// before ``PresenterSelection`` existed.
    ///
    /// This is the default of every dialog and panel operation. Nothing is checked, so it also
    /// works in an app that has no window.
    ///
    /// Sharing does not accept it: a share picker is a popover that needs a window to anchor on,
    /// so a share given this value fails as no presenter before anything is shown, rather than
    /// choosing another window silently.
    public static let applicationModal = PresenterSelection(kind: .applicationModal)

    /// The key window, or the main window when there is no usable key window.
    ///
    /// A window counts when it has a content view and is neither a panel nor the window of an
    /// open modal session. This is the default of sharing, and the way the share manager chose
    /// a window before ``PresenterSelection`` existed.
    public static let keyOrMainWindow = PresenterSelection(kind: .keyOrMainWindow)

    /// The window of ``keyOrMainWindow``, required to be in the foreground.
    ///
    /// The app must be active, and the window must be visible, not minimized and on the active
    /// Space; otherwise the operation fails as not in the foreground. A dialog given this value
    /// is still application-modal, but is not shown while the app is in the background.
    public static let foreground = PresenterSelection(kind: .foreground)

    /// The name of the value, for the logs.
    var logName: String {
        switch kind {
        case .applicationModal: return "applicationModal"
        case .keyOrMainWindow: return "keyOrMainWindow"
        case .foreground: return "foreground"
        case .provided: return "window"
        }
    }
}
