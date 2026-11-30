//
//  UITestAppMain.swift
//  MacLibraryCApiUITestApp
//

import AppKit
import MacLibraryCApi
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp", category: "UITestAppMain")

/// The app the C ABI's UI tests will operate (C ABI design part 2, 12.2). It calls the library only through
/// the C functions of the `MacLibraryCApi` module: the sample shows the Swift API, this app the C one.
///
/// Its bundle identifier differs from `MacLibraryCApiTestHost`, whose tests expect a permission that was never
/// requested: the UI tests of this app press the permission alert. It runs in the VM only (part 2, 12.5). TB-2
/// gives it its launch: the delegate is installed in `main`, before the app finishes launching (part 1, 1.4),
/// and a window shows the library's version. The rows of each feature and the UI tests come with TB-3 to TB-7.
@main
final class UITestAppDelegate: NSObject, NSApplicationDelegate {
    private var window: NSWindow?

    static func main() {
        let installed = ntk_notification_install()
        logger.debug("[main] install: \(installed, privacy: .public)")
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
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 480, height: 240),
                              styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "MacLibraryCApiUITestApp"
        window.contentView = label
        window.center()
        window.makeKeyAndOrderFront(nil)
        self.window = window
        NSApp.activate()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        logger.debug("[applicationShouldTerminateAfterLastWindowClosed] sender: provided")
        return true
    }
}
