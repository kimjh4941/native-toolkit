//
//  ShareAnchor.swift
//  MacLibrary
//

import AppKit

/// Where the share picker appears (SW-10).
///
/// The picker is a popover attached to a view. With ``presenter`` it is attached to the whole
/// content view of the window that the share's ``PresenterSelection`` chose. With
/// ``view(_:rect:)`` it is attached to your view (for example the button that started the share):
/// that view's window is then the window the presenter checks, also when it is not the one the
/// presenter would have chosen.
public enum ShareAnchor: Sendable {
    /// The content view of the window chosen by the share's ``PresenterSelection`` (the default).
    case presenter
    /// The view that `provider` returns, called once on the main thread when the picker is about
    /// to be shown, and the rectangle in its coordinates (`nil` for its bounds).
    ///
    /// When the closure returns `nil`, the share fails with ``ShareError/noAnchorView``. Capture
    /// the view weakly.
    case view(@MainActor @Sendable () -> NSView?, rect: CGRect?)

    var logName: String {
        switch self {
        case .presenter: return "presenter"
        case .view(_, let rect): return rect == nil ? "view" : "view(rect)"
        }
    }
}
