//
//  AlertPresenter.swift
//  MacLibrary
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "AlertPresenter")
private let delegateLogger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "AlertHelpDelegate")

/// One dialog's modal session: builds the alert or panel, runs `runModal()`, and turns its return
/// into a ``DialogResponseResult`` (8.1.5).
@MainActor
protocol DialogModalSession: AnyObject {
    /// The alert's or the panel's window (the modal window while ``run()`` runs).
    var window: AnyObject { get }
    /// Runs the modal session and returns when it ends.
    func run() -> DialogResponseResult
}

/// What an alert shows: the request's values plus what only the presentation layer has (the help
/// button of `DialogOptions.showsHelp` without a handler, and the accessory view).
struct AlertContent {
    let title: String
    let message: String?
    let style: DialogStyle
    let buttons: [DialogButton]
    let suppression: DialogSuppression?
    let icon: IconConfiguration?
    let showsHelp: Bool
    let onHelp: (@MainActor @Sendable () -> Void)?
    let accessoryView: NSView?
}

/// Builds the `NSAlert` of a request and runs it (moved from `MacDialogManager.executeDialog`).
@MainActor
final class AlertPresenter: DialogModalSession {
    private let alert: NSAlert
    private let buttonTitles: [String]
    /// `NSAlert.delegate` is weak: the presenter keeps the request's delegate for the session.
    private let helpDelegate: AlertHelpDelegate?

    init(_ content: AlertContent, box: RequestBox) {
        logger.debug("[init] style: \(String(describing: content.style), privacy: .public), buttons: \(content.buttons.count, privacy: .public), hasMessage: \(content.message != nil, privacy: .public), suppression: \(content.suppression != nil, privacy: .public), icon: \(content.icon != nil, privacy: .public), showsHelp: \(content.showsHelp, privacy: .public), onHelp: \(content.onHelp != nil, privacy: .public), accessoryView: \(content.accessoryView != nil, privacy: .public)")
        let alert = NSAlert()
        alert.messageText = content.title
        if let message = content.message {
            alert.informativeText = message
        }
        alert.alertStyle = content.style.alertStyle
        alert.showsHelp = content.showsHelp
        if content.showsHelp {
            let delegate = AlertHelpDelegate(box: box, onHelp: content.onHelp)
            alert.delegate = delegate
            helpDelegate = delegate
        } else {
            helpDelegate = nil
        }
        if let suppression = content.suppression {
            alert.showsSuppressionButton = true
            if let title = suppression.title {
                alert.suppressionButton?.title = title
            }
        }
        if let icon = content.icon {
            switch icon.createImage() {
            case .success(let image): alert.icon = image
            case .failure(let error):
                logger.error("[init] icon not created, the app icon stays: \(error.logName, privacy: .public)")
            }
        }
        if let accessoryView = content.accessoryView {
            alert.accessoryView = accessoryView
        }
        for button in content.buttons {
            let alertButton = alert.addButton(withTitle: button.title)
            if button.isDefault {
                alertButton.keyEquivalent = "\r"
            } else if let keyEquivalent = button.keyEquivalent {
                alertButton.keyEquivalent = keyEquivalent
            }
        }
        self.alert = alert
        self.buttonTitles = content.buttons.map(\.title)
    }

    var window: AnyObject { alert.window }

    func run() -> DialogResponseResult {
        logger.debug("[run]")
        let response = alert.runModal()
        let suppressionChecked = alert.showsSuppressionButton && alert.suppressionButton?.state == .on
        return DialogResponseMapper.alert(response: response.rawValue, buttonTitles: buttonTitles,
                                          suppressionChecked: suppressionChecked)
    }
}

/// The delegate of one alert with a help button (8.1.3: per request, not the manager). Each press
/// calls `onHelp` on the main thread, while the request is open; never after it completed (SW-4).
///
/// Not main-actor isolated and without `isolated deinit` (Swift design 6.2): it can be created and
/// freed on any thread. Only the protocol's method runs on the main actor.
final class AlertHelpDelegate: NSObject, Sendable {
    private let box: RequestBox
    private let onHelp: (@MainActor @Sendable () -> Void)?

    init(box: RequestBox, onHelp: (@MainActor @Sendable () -> Void)?) {
        delegateLogger.debug("[init] onHelp: \(onHelp != nil ? "provided" : "nil", privacy: .public)")
        self.box = box
        self.onHelp = onHelp
        super.init()
    }
}

extension AlertHelpDelegate: NSAlertDelegate {
    /// `alertShowHelp(_:)` is a main-actor requirement in the SDK, so AppKit calls it on the main
    /// thread. Returns `true`: the press is handled (AppKit does not open the help book).
    func alertShowHelp(_ alert: NSAlert) -> Bool {
        delegateLogger.debug("[alertShowHelp] isClosed: \(self.box.isClosed, privacy: .public), onHelp: \(self.onHelp != nil, privacy: .public)")
        guard !box.isClosed else { return true }
        onHelp?()
        return true
    }
}
