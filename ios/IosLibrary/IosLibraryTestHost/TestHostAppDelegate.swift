//
//  TestHostAppDelegate.swift
//  IosLibraryTestHost
//

import UIKit

/// The host app of `IosLibraryTests`: the unit tests that need UIKit (presenting a real dialog)
/// run inside this app's process.
///
/// The app has one window scene (generated scene manifest) and no window, so
/// that the library finds no view controller unless a test creates a key window itself. The tests
/// that do so remove the window before they end; the other tests see the same "nothing to present
/// from" state as before the host existed.
@main
final class TestHostAppDelegate: UIResponder, UIApplicationDelegate {

    /// Names a scene delegate: an app built with the iOS 27 SDK does not launch without one, even with a scene manifest.
    func application(_ application: UIApplication, configurationForConnecting connectingSceneSession: UISceneSession,
                     options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let configuration = UISceneConfiguration(name: nil, sessionRole: connectingSceneSession.role)
        configuration.delegateClass = TestHostSceneDelegate.self
        return configuration
    }
}

/// Makes no window: the tests that need one make their own.
final class TestHostSceneDelegate: UIResponder, UIWindowSceneDelegate {}
