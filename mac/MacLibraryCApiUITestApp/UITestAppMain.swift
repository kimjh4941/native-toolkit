//
//  UITestAppMain.swift
//  MacLibraryCApiUITestApp
//

import AppKit
import MacLibraryCApi
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp", category: "UITestAppMain")

/// The app the C ABI's UI tests will operate (C ABI design part 2, 12.2). It calls the library only through
/// the C functions of the `MacLibraryCApi` module: the sample shows the Swift API, this app the C one. It runs only in
/// the qualified VM (`VMGate`): the UI tests launch it with `NTK_HOST=vm` and the folder of the panels (`NTK_PANEL_FOLDER`).
///
/// Its bundle identifier differs from `MacLibraryCApiTestHost`, whose tests expect a permission that was never
/// requested: the UI tests of this app press the permission alert. It runs in the VM only (part 2, 12.5). TB-2
/// gives it its launch: the delegate is installed in `main`, before the app finishes launching (part 1, 1.4),
/// and a window shows the library's version, the result line (`ResultLine`) and the rows of each feature (Dialog
/// from TB-4: `DialogRows`; Notification from TB-6: `NotificationRows`, whose host delegate is set before the install
/// and whose listeners are added right after it; Share from TB-7: `ShareRows`).
@main
final class UITestAppDelegate: NSObject, NSApplicationDelegate {
    private var window: NSWindow?

    static func main() {
        // Only in the qualified VM, before anything else: no notification delegate, window or event loop on this
        // Mac (an ordinary Run or open of the scheme; --capi-ui review v1 A-1).
        guard VMGate.allowsThisProcess() else {
            logger.error("[main] not in the qualified VM (NTK_HOST=vm and kern.hv_vmm_present 1): ending")
            return
        }
        // The host's own delegate first, which the library keeps and forwards to (MM-7), then the install in `main`
        // (a cold-start response is the launch response), then one listener of each kind (part 2, 5.4).
        NotificationRows.setHostDelegate()
        let installed = ntk_notification_install()
        logger.debug("[main] install: \(installed, privacy: .public)")
        NotificationRows.addListeners()
        let app = NSApplication.shared
        let delegate = UITestAppDelegate()
        app.delegate = delegate
        app.setActivationPolicy(.regular)
        withExtendedLifetime(delegate) { app.run() }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        logger.debug("[applicationDidFinishLaunching] notification: \(notification.name.rawValue, privacy: .public)")
        let version = ntk_version()
        let label = NSTextField(labelWithString: "NTK_VERSION \(version >> 16).\((version >> 8) & 0xff).\(version & 0xff)")
        label.setAccessibilityIdentifier("launch.version")
        // One column of rows per feature, side by side, so that every row stays inside a small display.
        let columns = NSStackView(views: [Self.column(DialogRows.rows), Self.column(NotificationRows.rows), Self.column(ShareRows.rows)])
        columns.orientation = .horizontal
        columns.alignment = .top
        // Which copy runs (U-21): the cold start compares it with the copy the runner built.
        let copy = NSTextField(labelWithString: AppLaunchCopy.value)
        copy.setAccessibilityIdentifier("capi.launchCopy")
        let stack = NSStackView(views: [label, copy, ResultLine.shared.field, columns])
        stack.orientation = .vertical
        stack.alignment = .leading
        stack.edgeInsets = NSEdgeInsets(top: 12, left: 12, bottom: 12, right: 12)
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1000, height: 520),
                              styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "MacLibraryCApiUITestApp"
        window.contentView = stack
        // The window keeps its size whatever a line says (TB-6's VM runs: a long result line widened it past the display).
        window.contentMinSize = NSSize(width: 1000, height: 520)
        window.contentMaxSize = NSSize(width: 1000, height: 520)
        window.center()
        window.makeKeyAndOrderFront(nil)
        self.window = window
        NSApp.activate()
    }

    @MainActor
    private static func column(_ rows: [(identifier: String, title: String, action: @MainActor () -> Void)]) -> NSStackView {
        let column = NSStackView()
        column.orientation = .vertical
        column.alignment = .leading
        for row in rows {
            let button = RowButton(title: row.title, action: row.action)
            button.setAccessibilityIdentifier(row.identifier)
            column.addArrangedSubview(button)
        }
        return column
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        logger.debug("[applicationShouldTerminateAfterLastWindowClosed] sender: provided")
        return true
    }
}

/// A button that runs its row's action.
final class RowButton: NSButton {
    private var run: (@MainActor () -> Void)?

    convenience init(title: String, action: @escaping @MainActor () -> Void) {
        self.init(frame: .zero)
        self.title = title
        bezelStyle = .push
        run = action
        target = self
        self.action = #selector(pressed)
    }

    @objc private func pressed() {
        logger.debug("[pressed] row: \(self.accessibilityIdentifier(), privacy: .public)")
        run?()
    }
}
