//
//  TestHostAppDelegate.swift
//  MacLibraryCApiTestHost
//

import AppKit

/// The host app of `MacLibraryCApiTests`: the tests run inside this app's process, which has an app bundle
/// (C ABI design part 2, 12.1).
///
/// It never requests the notification permission, and neither may the tests: the rows of the design that
/// depend on an undecided permission rely on it. The UI test app, where permissions are granted, has another
/// bundle identifier for the same reason. No window: the tests need the process, not a screen.
@main
final class TestHostAppDelegate: NSObject, NSApplicationDelegate {
    static func main() {
        // Only in the qualified VM (the C ABI's unit tests run there only, --capi): on this Mac an ordinary Test of the
        // scheme starts nothing, so no test installs a delegate in this Mac's notification center or makes a
        // pasteboard; the tests in this host then fail to start.
        guard VMGate.allowsThisProcess() else { return }
        let app = NSApplication.shared
        let delegate = TestHostAppDelegate()
        app.delegate = delegate
        app.setActivationPolicy(.accessory)
        withExtendedLifetime(delegate) { app.run() }
    }
}
