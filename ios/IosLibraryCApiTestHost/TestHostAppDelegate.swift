//
//  TestHostAppDelegate.swift
//  IosLibraryCApiTestHost
//

import UIKit

/// The host app of `IosLibraryCApiTests`: the tests run inside this app's process.
///
/// It never requests the notification permission, and neither may the tests: the rows of the design
/// that expect `PERMISSION_DENIED` depend on it (C ABI design part 2, 12.1). The UI test app of
/// TB-2b, where permissions are granted, has another bundle identifier for the same reason.
///
/// One window scene (generated scene manifest) and no window, as in
/// `IosLibraryTestHost`.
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
