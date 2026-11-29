//
//  PresenterResolver.swift
//  MacLibrary
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "PresenterResolver")
private let environmentLogger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "AppKitPresenterEnvironment")

/// What the window is for: a dialog or panel (application-modal), or a share picker (a popover on
/// the window). Only sharing refuses to start while a modal window is open (Swift design 6.3.1).
enum PresenterUse: Sendable {
    case modal
    case share

    var logName: String {
        switch self {
        case .modal: return "modal"
        case .share: return "share"
        }
    }
}

/// Why no window was found.
enum PresenterFailure: Sendable, Equatable {
    /// ``PresenterSelection/foreground``: the app is not active, or its window is not visible,
    /// minimized or on another Space (part 1 MP1-11).
    case notForeground
    /// No usable window, or (sharing) a modal window of the app is open.
    case noPresenter

    var logName: String {
        switch self {
        case .notForeground: return "notForeground"
        case .noPresenter: return "noPresenter"
        }
    }

    /// The request-box outcome of the failure.
    var outcome: RequestBoxOutcome {
        switch self {
        case .notForeground: return .notForeground
        case .noPresenter: return .noPresenter
        }
    }
}

/// The result of resolving a ``PresenterSelection``.
enum PresenterResolution {
    /// ``PresenterSelection/applicationModal``: no window is looked for.
    case applicationModal
    /// The window to present from (an `NSWindow` in the app; any object in the tests).
    case window(AnyObject)
    case failed(PresenterFailure)

    var logName: String {
        switch self {
        case .applicationModal: return "applicationModal"
        case .window: return "window"
        case .failed(let failure): return "failed(\(failure.logName))"
        }
    }
}

/// What the resolver needs to know about one window.
struct PresenterWindowFacts: Sendable, Equatable {
    var isPanel: Bool
    var hasContentView: Bool
    var isVisible: Bool
    var isMiniaturized: Bool
    var isOnActiveSpace: Bool
}

/// The app state the resolver reads. ``AppKitPresenterEnvironment`` reads `NSApp`; the tests
/// give fixed values.
@MainActor
protocol PresenterEnvironment: AnyObject {
    var isApplicationActive: Bool { get }
    var keyWindow: AnyObject? { get }
    var mainWindow: AnyObject? { get }
    /// The window of the innermost open modal session (`NSApp.modalWindow`), of the app or of this library.
    var modalWindow: AnyObject? { get }
    /// The facts of `window`, or `nil` when it is not a window.
    func facts(of window: AnyObject) -> PresenterWindowFacts?
}

/// Resolves a ``PresenterSelection`` to a window on the main thread: the one place of the table
/// in Swift design 6.3.1 (and of "the foreground" of part 1 MP1-11).
///
/// | Value | Window | When none is found |
/// |---|---|---|
/// | `applicationModal` | Not looked for | Never fails for a dialog; `noPresenter` for sharing |
/// | `keyOrMainWindow` | The key window, otherwise the main window, when usable | `noPresenter` |
/// | `foreground` | The same window, with the app active and the window visible, not minimized, on the active Space | `notForeground` |
/// | `window(_:)` | The closure's window, when usable (called once) | `noPresenter` |
///
/// A window is usable when it has a content view and is neither a panel (alerts and panels are
/// `NSPanel`) nor the modal window (MM-11b: a picker anchored on an alert closes with the
/// alert). For sharing, an open modal window of the app makes every value except
/// `applicationModal` fail as `noPresenter` (the library's own dialogs never overlap a share,
/// because they wait in ``ModalPresentationQueue``; SW-13).
@MainActor
enum PresenterResolver {
    static func resolve(_ selection: PresenterSelection, for use: PresenterUse,
                        environment: any PresenterEnvironment = AppKitPresenterEnvironment.shared) -> PresenterResolution {
        logger.debug("[resolve] selection: \(selection.logName, privacy: .public), use: \(use.logName, privacy: .public)")
        let resolution = resolveWithoutLog(selection, for: use, environment: environment)
        logger.debug("[resolve] resolution: \(resolution.logName, privacy: .public)")
        return resolution
    }

    private static func resolveWithoutLog(_ selection: PresenterSelection, for use: PresenterUse,
                                          environment: any PresenterEnvironment) -> PresenterResolution {
        if case .applicationModal = selection.kind {
            // A share picker needs a window to anchor on; another window is never chosen silently
            // (decided 2026-11-30, Swift design 6.3.1).
            return use == .share ? .failed(.noPresenter) : .applicationModal
        }
        if case .foreground = selection.kind, !environment.isApplicationActive {
            return .failed(.notForeground)
        }
        if use == .share, environment.modalWindow != nil {
            return .failed(.noPresenter)
        }
        switch selection.kind {
        case .applicationModal:
            return .applicationModal
        case .keyOrMainWindow:
            guard let window = keyOrMainWindow(environment) else { return .failed(.noPresenter) }
            return .window(window.object)
        case .foreground:
            guard let window = keyOrMainWindow(environment) else { return .failed(.notForeground) }
            let facts = window.facts
            guard facts.isVisible, !facts.isMiniaturized, facts.isOnActiveSpace else { return .failed(.notForeground) }
            return .window(window.object)
        case .provided(let provider):
            guard let object = provider(), let facts = environment.facts(of: object),
                  isUsable(object, facts, environment) else { return .failed(.noPresenter) }
            return .window(object)
        }
    }

    /// Checks a window given by the caller instead of chosen by a selection (the window of a share's
    /// anchor view; Swift design 6.3.1): the same conditions as ``PresenterSelection/window(_:)``,
    /// and those of ``PresenterSelection/foreground`` when `requiringForeground`.
    static func resolve(window: AnyObject?, requiringForeground: Bool, for use: PresenterUse,
                        environment: any PresenterEnvironment = AppKitPresenterEnvironment.shared) -> PresenterResolution {
        logger.debug("[resolve window] provided: \(window != nil, privacy: .public), requiringForeground: \(requiringForeground, privacy: .public), use: \(use.logName, privacy: .public)")
        if requiringForeground, !environment.isApplicationActive { return .failed(.notForeground) }
        if use == .share, environment.modalWindow != nil { return .failed(.noPresenter) }
        guard let window, let facts = environment.facts(of: window), isUsable(window, facts, environment) else {
            return .failed(.noPresenter)
        }
        if requiringForeground, !(facts.isVisible && !facts.isMiniaturized && facts.isOnActiveSpace) {
            return .failed(.notForeground)
        }
        return .window(window)
    }

    private static func keyOrMainWindow(_ environment: any PresenterEnvironment) -> (object: AnyObject, facts: PresenterWindowFacts)? {
        for candidate in [environment.keyWindow, environment.mainWindow] {
            guard let object = candidate, let facts = environment.facts(of: object) else { continue }
            if isUsable(object, facts, environment) { return (object, facts) }
        }
        return nil
    }

    private static func isUsable(_ object: AnyObject, _ facts: PresenterWindowFacts, _ environment: any PresenterEnvironment) -> Bool {
        facts.hasContentView && !facts.isPanel && object !== environment.modalWindow
    }
}

/// ``PresenterEnvironment`` over `NSApp`.
@MainActor
final class AppKitPresenterEnvironment: PresenterEnvironment {
    static let shared = AppKitPresenterEnvironment()

    // `NSApp` is `nil` until `NSApplication.shared` is first used (for example in a process
    // without an app); then there is no window and the app is not active.
    var isApplicationActive: Bool { NSApp?.isActive ?? false }
    var keyWindow: AnyObject? { NSApp?.keyWindow }
    var mainWindow: AnyObject? { NSApp?.mainWindow }
    var modalWindow: AnyObject? { NSApp?.modalWindow }

    func facts(of window: AnyObject) -> PresenterWindowFacts? {
        environmentLogger.debug("[facts] window: provided")
        guard let window = window as? NSWindow else { return nil }
        return PresenterWindowFacts(isPanel: window is NSPanel, hasContentView: window.contentView != nil,
                                    isVisible: window.isVisible, isMiniaturized: window.isMiniaturized,
                                    isOnActiveSpace: window.isOnActiveSpace)
    }
}
