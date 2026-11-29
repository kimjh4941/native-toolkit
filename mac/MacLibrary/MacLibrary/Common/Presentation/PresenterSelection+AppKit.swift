//
//  PresenterSelection+AppKit.swift
//  MacLibrary
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "PresenterSelection")

extension PresenterSelection {
    /// The window that `provider` returns.
    ///
    /// The operation calls `provider` once, on the main thread, when it is about to present, so
    /// the closure can return the window that is current at that moment. When it returns `nil`,
    /// a window without a content view, a panel or the window of an open modal session, the
    /// operation fails as no presenter.
    ///
    /// ```swift
    /// // In a window controller: present from its window while it is alive.
    /// let presenter: PresenterSelection = .window { [weak self] in self?.window }
    /// ```
    ///
    /// - Parameter provider: Returns the window to present from. Capture the window weakly: the
    ///   operation keeps the closure until it has presented.
    /// - Returns: A selection that uses the returned window.
    public static func window(_ provider: @escaping @MainActor @Sendable () -> NSWindow?) -> PresenterSelection {
        logger.debug("[window] provider: provided")
        return PresenterSelection(kind: .provided { provider() })
    }
}
