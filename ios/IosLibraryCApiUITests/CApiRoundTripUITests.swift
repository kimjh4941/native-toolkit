//
//  CApiRoundTripUITests.swift
//  IosLibraryCApiUITests
//

import XCTest

/// The path of the C ABI's UI tests with the functions that belong to no feature: test -> app -> C function ->
/// result line -> test, in the foreground and with the call made in the background (TB-2b). The tests of a
/// feature are in a class with its name, so that `test_ios.sh --capi-ui --feature` can leave the others out.
final class CApiRoundTripUITests: CApiUITestCase {

    func testTheLaunchInstallsTheDelegateThroughC() throws {
        let app = try launchApp(section: .notification)
        XCTAssertEqual(try app.waitForLine(ofRow: "launch.install"), "[launch.install@none] \(NotificationError.none)")
    }

    func testTheVersionComesFromC() throws {
        let app = try launchApp(section: .common)
        assertIsAVersionLine(try app.run("common.version"), state: "foregroundActive")
    }

    func testTheLastSystemCodeComesFromC() throws {
        let app = try launchApp(section: .common)
        XCTAssertEqual(try app.run("common.lastSystemCode"), "[common.lastSystemCode@foregroundActive] 0")
    }

    func testInstallingOnTheMainThreadReturnsNone() throws {
        let app = try launchApp(section: .notification)
        XCTAssertEqual(try app.run("notification.install"), "[notification.install@foregroundActive] \(NotificationError.none)")
    }

    func testInstallingOffTheMainThreadReturnsWrongThread() throws {
        let app = try launchApp(section: .notification)
        XCTAssertEqual(try app.run("notification.installOffMain"),
                       "[notification.installOffMain@foregroundActive] \(NotificationError.wrongThread)")
    }

    /// What keeps a tap short when the rows of all features are there (working notes 5.10).
    func testOnlyTheNamedSectionIsDrawn() throws {
        let app = try launchApp(section: .common)
        XCTAssertTrue(app.isDrawn("common.version"))
        XCTAssertFalse(app.isDrawn("notification.install"))
    }

    /// The way a foreground row of part 2, 12.1 reaches C: the state in the line says that the call
    /// was really made in the background.
    func testACallCanBeMadeInTheBackground() throws {
        let app = try launchApp(section: .common)
        assertIsAVersionLine(try app.runInTheBackground("common.version"), state: "background")
    }

    /// A 2.x version as `0x%06X`: CommonEntryTests checks that ntk_version() is the header's, so the line
    /// does not name the release (the patch rises with it).
    private func assertIsAVersionLine(_ line: String, state: String, file: StaticString = #filePath, line number: UInt = #line) {
        let pattern = "^\\[common\\.version@\(state)\\] 0x02[0-9A-F]{4}$"
        XCTAssertNotNil(line.range(of: pattern, options: .regularExpression), line, file: file, line: number)
    }
}
