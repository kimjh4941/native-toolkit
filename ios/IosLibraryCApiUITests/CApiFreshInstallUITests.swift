//
//  CApiFreshInstallUITests.swift
//  IosLibraryCApiUITests
//

import XCTest

/// The deletion that every new-install test depends on. The runner deletes the app before each test of this class
/// and of CApiNotificationFreshInstallUITests and runs them one per xcodebuild (`CAPI_UI_CLASSES` in
/// `scripts/ios/ios_ui_runner.py`). It runs with every feature: it is what tells that the runner deleted the app.
final class CApiFreshInstallUITests: CApiUITestCase {

    /// The second launch says that the first one's `true` means something: the marker survives a
    /// launch, so only the deletion can have removed it.
    func testTheRunnerDeletedTheApp() throws {
        let app = try launchApp(section: .common)
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.freshInstall"), "[launch.freshInstall@none] true", "the app was not deleted before this test")
        try app.terminate()
        try app.launch()
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.freshInstall"), "[launch.freshInstall@none] false")
    }
}
