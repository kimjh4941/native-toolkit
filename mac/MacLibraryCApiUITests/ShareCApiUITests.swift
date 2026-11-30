//
//  ShareCApiUITests.swift
//  MacLibraryCApiUITests
//
//  The share rows of the C ABI's UI tests (C ABI design part 2, 12.2 "Share"): the picker opened through Share.h,
//  closed (completed 0) or Copy chosen (completed 1 and the service's name; macOS 26 only, the sample's U-13); a
//  second share while the first one's picker waits completes at once with SHOW_FAILED (19); a named service asked for
//  while the app is hidden is NOT_FOREGROUND (6). No real service is opened. VM only (12.5).
//

import XCTest
import Foundation

final class ShareCApiUITests: CApiUITestCase {

    private var app: CApiApp!

    override func setUpAfterGate() throws {
        app = try launchApp()
    }

    override func tearDownAfterGate() throws {
        app = nil
    }

    /// CH1: Copy completes the share with the service's name (macOS 26: 15 has no Copy).
    @MainActor
    func testCH1_pickerCopyCompletes() throws {
        let token = try sharePickerToken()
        let clipboard = try clipboardToken()
        let picker = app.sharePicker(token)
        let before = try app.currentResult().number
        try app.press(.pickerText, token)
        try picker.waitShown()
        try picker.copy(clipboard)
        try picker.waitGone()
        let text = try app.nextResult(after: before)
        XCTAssertTrue(["pickerText error=0 completed=1 name=Copy", "pickerText error=0 completed=1 name=コピー"].contains(text), text)
        try app.assertQuiet(after: before + 1)
    }

    /// CH2: Share の同時の 2 つ目. The second share completes at once with SHOW_FAILED while the first one's picker is
    /// shown; closing the picker completes the first with 0 and no service.
    @MainActor
    func testCH2_aSecondShareWhileThePickerIsShownIsShowFailed() throws {
        let token = try sharePickerToken()
        let picker = app.sharePicker(token)
        let before = try app.currentResult().number
        try app.press(.pickerTwice, token)
        XCTAssertEqual(try app.nextResult(after: before), "pickerTwice.second error=19 completed=0 name=nil")
        try picker.waitShown()
        XCTAssertEqual(picker.count, 1, "one picker only")
        try picker.escape()
        try picker.waitGone()
        XCTAssertEqual(try app.nextResult(after: before + 1), "pickerTwice.first error=0 completed=0 name=nil")
        try app.assertQuiet(after: before + 2)
    }

    /// CH3: the picker closed with Escape is NONE with completed 0 and no service.
    @MainActor
    func testCH3_pickerClosedIsNotCompleted() throws {
        let token = try sharePickerToken()
        let picker = app.sharePicker(token)
        let before = try app.currentResult().number
        try app.press(.pickerText, token)
        try picker.waitShown()
        try picker.escape()
        try picker.waitGone()
        XCTAssertEqual(try app.nextResult(after: before), "pickerText error=0 completed=0 name=nil")
        try app.assertQuiet(after: before + 1)
    }

    /// CH4: a named service asked for while the app is hidden is NOT_FOREGROUND, before any service is looked for.
    @MainActor
    func testCH4_aNamedServiceInTheBackgroundIsNotForeground() throws {
        let token = try sharePickerToken()
        let before = try app.currentResult().number
        try app.press(.serviceHidden, token)
        XCTAssertEqual(try app.nextResult(after: before), "serviceHidden error=6 completed=0 name=nil")
        try app.activate()
        try app.assertQuiet(after: before + 1)
        XCTAssertEqual(app.sharePicker(token).count, 0, "nothing was shown")
    }
}
