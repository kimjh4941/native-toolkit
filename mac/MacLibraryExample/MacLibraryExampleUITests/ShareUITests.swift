//
//  ShareUITests.swift
//  MacLibraryExampleUITests
//
//  S1〜S17 of the UI test design (5.4): `ShareSampleView`; S18〜S20 for the 2.0.0 API (stage 1b C3). The picker is closed with Escape; on
//  macOS 26 only, Copy is pressed (S2, S4). No service is opened from the picker; the three buttons
//  that name a service run on the VM only (`realservice`. U-13). Each operation must add exactly
//  one result, compared in full, and no further result may arrive for 2 seconds (U-1, U-3).
//
//  Replaces the 17 tests of `ShareSampleViewUITests` (design 5.6), which found buttons by their
//  text, compared with `CONTAINS`, and passed on macOS 15 without the success path.
//

import XCTest
import Foundation

final class ShareUITests: SampleUITestCase {

    private var sample: SampleApp!

    /// What `.text` and `.url` put on the pasteboard through Copy (S2, S4).
    private static let sharedText = "Shared from MacLibraryExample"
    private static let sharedURL = "https://www.apple.com"

    /// Mail can take a while to start on the VM (stage 0b 4.1).
    private static let mailTimeout: TimeInterval = 30

    override func setUpAfterGate() throws {
        sample = try launchSample()
        try sample.open(.share)
    }

    override func tearDownAfterGate() throws {
        sample = nil
    }

    // MARK: - Picker, closed with Escape

    @MainActor
    func testS1_shareTextPickerEscape() throws {
        try assertCancelled(.shareText)
    }

    @MainActor
    func testS3_shareURLPickerEscape() throws {
        try assertCancelled(.shareURL)
    }

    /// The image in the picker's header is HC5.
    @MainActor
    func testS5_shareImagePickerEscape() throws {
        try assertCancelled(.shareImage) { _ in keepPicture(for: "HC5-one") }
    }

    @MainActor
    func testS6_shareFilePickerEscape() throws {
        try assertCancelled(.shareFile)
    }

    @MainActor
    func testS7_shareMultipleImagesPickerEscape() throws {
        try assertCancelled(.shareMultipleImages) { _ in keepPicture(for: "HC5-two") }
    }

    @MainActor
    func testS8_shareMultipleFilesPickerEscape() throws {
        try assertCancelled(.shareMultipleFiles)
    }

    @MainActor
    func testS9_shareTextAndURLPickerEscape() throws {
        try assertCancelled(.shareTextAndURL)
    }

    /// `Add to Reading List` stays out of the picker for 2 seconds. On the 15.8.3 VM the picker of
    /// ShareURL (the same URL without the exclusion) lists it (stage 0c), so this sees the
    /// exclusion work there.
    @MainActor
    func testS10_shareExcludingServicesHidesReadingList() throws {
        try assertCancelled(.shareExcludingServices) { picker in
            try QuietWatch.check(until: Date().addingTimeInterval(2), every: 0.2) {
                XCTAssertEqual(try picker.serviceCount(named: SystemLabels.addToReadingList), 0,
                               "the excluded service is in the picker")
            }
        }
    }

    // MARK: - Picker, Copy (macOS 26 only)

    @MainActor
    func testS2_shareTextCopy() throws {
        try assertCopy(.shareText, expectedPasteboard: Self.sharedText, marker: "ntk-s2")
    }

    @MainActor
    func testS4_shareURLCopy() throws {
        try assertCopy(.shareURL, expectedPasteboard: Self.sharedURL, marker: "ntk-s4")
    }

    // MARK: - Named service (VM only)

    @MainActor
    func testS11_shareViaMailCompletes() throws {
        let token = try realServiceToken()
        let others = OtherApps(token)
        let mailWasRunning = others.isMailRunning
        let before = try sample.resultSequence(.share)
        try sample.tap(.shareViaMail, token)
        let text = try sample.waitForNextResult(.share, after: before, marker: ShareButton.shareViaMail.resultMarker,
                                                timeout: Self.mailTimeout)
        let expected = SystemLabels.mailServiceName.map {
            ResultLine.expected(success: true, "[shareViaMail] completed=true, service=\($0)")
        }
        XCTAssertTrue(expected.contains(text), "result: \(text)")
        try sample.expectNoFurtherResult(.share, sequence: before + 1)
        // What Mail shows is HC6.
        keepPicture(for: "HC6")
        try others.stopMail(wasRunning: mailWasRunning)
    }

    /// `canPerform=true` on the VM (stage 0c).
    @MainActor
    func testS12_canPerformMail() throws {
        let token = try realServiceToken()
        try assertServiceResult(.canPerformMail, token, success: true, "[canPerformMail] canPerform=true",
                                timeout: Self.mailTimeout)
    }

    @MainActor
    func testS17_shareUnknownServiceFails() throws {
        let token = try realServiceToken()
        try assertServiceResult(.shareUnknownService, token, success: false,
                                "[shareUnknownService] errorCode=1406, errorMessage=Sharing service unavailable: invalid.service.")
    }

    // MARK: - Errors (the picker must not appear)

    @MainActor
    func testS13_shareEmptyFails() throws {
        try assertError(.shareEmpty, "[shareEmpty] errorCode=1401, errorMessage=No shareable items were provided.")
    }

    @MainActor
    func testS14_shareInvalidURLFails() throws {
        try assertError(.shareInvalidURL, "[shareInvalidURL] errorCode=1402, errorMessage=Invalid URL: not a valid url.")
    }

    @MainActor
    func testS15_shareMissingFileFails() throws {
        try assertError(.shareMissingFile,
                        "[shareMissingFile] errorCode=1404, errorMessage=File not found at path: /nonexistent/share-missing.txt.")
    }

    @MainActor
    func testS16_shareMissingImageFails() throws {
        try assertError(.shareMissingImage,
                        "[shareMissingImage] errorCode=1403, errorMessage=Failed to load image at path: /nonexistent/share-missing.png.")
    }

    // MARK: - The 2.0.0 API (stage 1b C3; Swift design SW-10, SW-13)

    /// `ShareAnchor.view` with a rectangle (the right half of an anchor view), for two anchor views
    /// far apart: each picker is next to its own rectangle (not to the window, the view's whole
    /// bounds or the other view), the two pickers follow their anchors, and each closes as
    /// cancelled only after Escape.
    @MainActor
    func testS18_shareAnchoredToViewFollowsTheAnchor() throws {
        let left = try shareAnchored(.shareAnchoredToView, anchor: .left, other: .right)
        let right = try shareAnchored(.shareAnchoredToRightView, anchor: .right, other: .left)
        XCTAssertLessThan(left.midX, right.midX, "the pickers did not follow their anchors")
    }

    /// Two picker requests in one action, request 1 anchored to the left anchor view and request 2
    /// to the right one. The shown picker's position tells which request it belongs to (whichever
    /// the library accepted). Every completion is read from `share.requestLog` (each with its
    /// arrival number and its request): while the picker is open, the shown request has not
    /// completed and the other may only have completed with 1408; at most one picker is ever shown;
    /// after Escape there are exactly two completions, the shown request cancelled and the other
    /// 1408, in whatever order they came; then nothing changes and no picker shows for 2 seconds.
    @MainActor
    func testS19_twoSharesAtOnceShowOnePicker() throws {
        let token = try sharePickerToken()
        let picker = SharePicker(sample, token)
        let before = try sample.resultSequence(.share)
        try sample.tap(.shareTwiceAtOnce, token)
        try picker.waitShown()
        let frame = try picker.frame()
        let left = try sample.anchorFrame(.left)
        let right = try sample.anchorFrame(.right)
        let shown = abs(frame.midX - left.midX) < abs(frame.midX - right.midX) ? 1 : 2
        try expectNextTo(frame, shown == 1 ? left : right, point: shown == 1 ? left.midX : right.midX)
        let other = 3 - shown
        try watchOpenPicker(picker, check: {
            let entries = try self.logEntries()
            XCTAssertFalse(entries.contains { $0.request == shown }, "the shown request \(shown) completed while open: \(entries)")
            XCTAssertTrue(entries.allSatisfy { $0.request == other && $0.result == "errorCode=1408" },
                          "only the other request may complete, with 1408: \(entries)")
        })
        try picker.escape()
        let deadline = Date().addingTimeInterval(SampleApp.elementTimeout)
        while try logEntries().count < 2, Date() < deadline {
            Thread.sleep(forTimeInterval: 0.1)
        }
        try picker.waitGone()
        let entries = try logEntries()
        XCTAssertEqual(entries.map { $0.callback }, [1, 2], "completions: \(entries)")
        XCTAssertEqual(entries.filter { $0.request == shown }.map { $0.result }, ["completed=false (cancelled)"],
                       "the shown request \(shown): \(entries)")
        XCTAssertEqual(entries.filter { $0.request == other }.map { $0.result }, ["errorCode=1408"],
                       "the other request \(other): \(entries)")
        try expectQuietWithoutPicker(picker, sequence: before + 2, log: try sample.shareRequestLog())
    }

    /// A library alert and a picker in one action: no picker while the alert is open; after `OK`
    /// the alert's result, then the picker, which does not complete until Escape.
    @MainActor
    func testS20_aShareWaitsForTheLibrarysDialog() throws {
        let token = try sharePickerToken()
        let picker = SharePicker(sample, token)
        let alert = sample.alert()
        let before = try sample.resultSequence(.share)
        try sample.tap(.shareAfterDialog, token)
        try alert.waitShown()
        try picker.expectNotShown(for: 2)
        XCTAssertEqual(try sample.resultSequence(.share), before)
        try alert.press(1)
        let dialog = try sample.waitForNextResult(.share, after: before, marker: ShareButton.shareAfterDialog.resultMarker)
        XCTAssertEqual(dialog, ResultLine.expected(success: true, "[shareAfterDialog] dialog: button 0"))
        try alert.waitGone()
        try picker.waitShown()
        try watchOpenPicker(picker, check: {
            XCTAssertEqual(try self.sample.resultSequence(.share), before + 1, "the share completed while its picker was open")
        })
        try picker.escape()
        let share = try sample.waitForNextResult(.share, after: before + 1, marker: ShareButton.shareAfterDialog.resultMarker)
        XCTAssertEqual(share, ResultLine.expected(success: true, "[shareAfterDialog] completed=false (cancelled)"))
        try picker.waitGone()
        try expectQuietWithoutPicker(picker, sequence: before + 2, log: nil)
    }

    // MARK: - Helpers of the 2.0.0 tests

    /// One anchored share (S18): the picker is shown next to the right half of `anchor`, nothing
    /// completes while it is open, and Escape closes it as cancelled. Returns the picker's frame.
    private func shareAnchored(_ button: ShareButton, anchor: ShareAnchorView, other: ShareAnchorView) throws -> CGRect {
        let token = try sharePickerToken()
        let picker = SharePicker(sample, token)
        let before = try sample.resultSequence(.share)
        try sample.tap(button, token)
        try picker.waitShown()
        let frame = try picker.frame()
        let anchorFrame = try sample.anchorFrame(anchor)
        let otherFrame = try sample.anchorFrame(other)
        // The rectangle is the right half of the anchor view.
        let target = CGPoint(x: anchorFrame.minX + anchorFrame.width * 0.75, y: anchorFrame.midY)
        let leftHalf = anchorFrame.minX + anchorFrame.width * 0.25
        XCTAssertLessThan(abs(frame.midX - target.x), abs(frame.midX - leftHalf), "not at the rectangle (\(frame), \(anchorFrame))")
        XCTAssertLessThan(abs(frame.midX - target.x), abs(frame.midX - otherFrame.midX), "nearer the other anchor (\(frame))")
        try expectNextTo(frame, anchorFrame, point: target.x)
        try watchOpenPicker(picker, check: {
            XCTAssertEqual(try self.sample.resultSequence(.share), before, "the share completed while its picker was open")
        })
        try picker.escape()
        let text = try sample.waitForNextResult(.share, after: before, marker: button.resultMarker)
        XCTAssertEqual(text, ResultLine.expected(success: true, "[\(button.label)] completed=false (cancelled)"))
        try picker.waitGone()
        try expectQuietWithoutPicker(picker, sequence: before + 1, log: nil)
        return frame
    }

    /// The picker is attached to `anchor`: it lies below or above it (decided by which side its
    /// middle is on), and the distance from that edge of the anchor is between -6 pt (the arrow may
    /// overlap the edge a little) and 30 pt, so a picker covering the anchor fails. `point` (the
    /// x of the anchor's rectangle) is within the picker's width.
    private func expectNextTo(_ frame: CGRect, _ anchor: CGRect, point: CGFloat) throws {
        let below = frame.midY > anchor.midY
        // Screen coordinates of the test: y grows downwards.
        let distance = below ? frame.minY - anchor.maxY : anchor.minY - frame.maxY
        XCTAssertGreaterThanOrEqual(distance, -6, "the picker covers the anchor (\(frame), \(anchor))")
        XCTAssertLessThanOrEqual(distance, 30, "the picker is not next to the anchor (\(frame), \(anchor))")
        XCTAssertLessThanOrEqual(frame.minX, point, "the anchor is not under the picker (\(frame), \(anchor))")
        XCTAssertGreaterThanOrEqual(frame.maxX, point, "the anchor is not under the picker (\(frame), \(anchor))")
    }

    /// While the picker is open: for 1 second, and once more right before returning (so right
    /// before Escape), exactly one picker is shown and `check` holds.
    private func watchOpenPicker(_ picker: SharePicker, check: () throws -> Void) throws {
        let deadline = Date().addingTimeInterval(1)
        repeat {
            XCTAssertEqual(picker.count, 1, "the number of pickers changed while one was open")
            try check()
            Thread.sleep(forTimeInterval: 0.1)
        } while Date() < deadline
        XCTAssertEqual(picker.count, 1, "the picker closed before Escape")
        try check()
        try sample.session.checkInterruption()
    }

    /// For 2 seconds: the result number stays `sequence`, `share.requestLog` stays `log` (when
    /// given), and no picker is shown.
    private func expectQuietWithoutPicker(_ picker: SharePicker, sequence: Int, log: String?) throws {
        try QuietWatch.check(until: Date().addingTimeInterval(2), every: 0.1) {
            XCTAssertEqual(try sample.resultSequence(.share), sequence, "a further result arrived")
            XCTAssertEqual(picker.count, 0, "a share picker appeared")
            if let log {
                XCTAssertEqual(try sample.shareRequestLog(), log, "a further completion arrived")
            }
        }
        try sample.session.checkInterruption()
    }

    /// `share.requestLog` as (callback number, request, result).
    private func logEntries() throws -> [(callback: Int, request: Int, result: String)] {
        let log = try sample.shareRequestLog()
        guard log != "-" else { return [] }
        return try log.components(separatedBy: " / ").map { entry in
            let parts = entry.split(separator: " ", maxSplits: 2).map(String.init)
            guard parts.count == 3, parts[0].hasPrefix("c"), parts[1].hasPrefix("r"),
                  let callback = Int(parts[0].dropFirst()), let request = Int(parts[1].dropFirst()) else {
                throw SampleUITestError(.resultShape, "the request log does not parse: \(log)")
            }
            return (callback, request, parts[2])
        }
    }

    // MARK: - Helpers

    /// Opens the picker, checks it lists at least one service (names are not read), runs `whileOpen`,
    /// closes it with Escape and expects `completed=false (cancelled)` once.
    private func assertCancelled(_ button: ShareButton, whileOpen: (SharePicker) throws -> Void = { _ in }) throws {
        let token = try sharePickerToken()
        let picker = SharePicker(sample, token)
        let before = try sample.resultSequence(.share)
        try sample.tap(button, token)
        try picker.waitShown()
        XCTAssertGreaterThan(try picker.serviceCount(), 0, "the picker lists no service")
        try whileOpen(picker)
        try picker.escape()
        let text = try sample.waitForNextResult(.share, after: before, marker: button.resultMarker)
        XCTAssertEqual(text, ResultLine.expected(success: true, "[\(button.label)] completed=false (cancelled)"))
        try picker.waitGone()
        try sample.expectNoFurtherResult(.share, sequence: before + 1)
    }

    /// The error result once, and no picker and no further result for 2 seconds.
    private func assertError(_ button: ShareButton, _ body: String) throws {
        let token = try sharePickerToken()
        let picker = SharePicker(sample, token)
        let before = try sample.resultSequence(.share)
        try sample.tap(button, token)
        let text = try sample.waitForNextResult(.share, after: before, marker: button.resultMarker)
        XCTAssertEqual(text, ResultLine.expected(success: false, body))
        try picker.expectNotShown(for: 2)
        try sample.expectNoFurtherResult(.share, sequence: before + 1)
        XCTAssertEqual(picker.count, 0, "a share picker appeared")
    }

    /// A button that names a service (no picker): the result once, and no further result.
    private func assertServiceResult(_ button: ShareButton, _ token: RealServiceToken, success: Bool, _ body: String,
                                     timeout: TimeInterval = SampleApp.elementTimeout) throws {
        let before = try sample.resultSequence(.share)
        try sample.tap(button, token)
        let text = try sample.waitForNextResult(.share, after: before, marker: button.resultMarker, timeout: timeout)
        XCTAssertEqual(text, ResultLine.expected(success: success, body))
        try sample.expectNoFurtherResult(.share, sequence: before + 1)
    }

    /// The runner writes its own text first (the user's content is never read. U-10), the sample
    /// shares through Copy, and the pasteboard then holds what the sample shared.
    private func assertCopy(_ button: ShareButton, expectedPasteboard: String, marker: String) throws {
        let token = try sharePickerToken()
        let clipboard = try clipboardToken()
        let pasteboard = RunnerPasteboard(clipboard)
        let picker = SharePicker(sample, token)
        let written = try pasteboard.write("\(marker)-\(Int(Date().timeIntervalSince1970))")
        let before = try sample.resultSequence(.share)
        try sample.tap(button, token)
        try picker.waitShown()
        try pasteboard.requireUnchanged(since: written)
        try picker.copy(clipboard)
        let text = try sample.waitForNextResult(.share, after: before, marker: button.resultMarker)
        let expected = SystemLabels.copy.map {
            ResultLine.expected(success: true, "[\(button.label)] completed=true, service=\($0)")
        }
        XCTAssertTrue(expected.contains(text), "result: \(text)")
        try sample.expectNoFurtherResult(.share, sequence: before + 1)
        XCTAssertEqual(try pasteboard.readAfterWrite(since: written), expectedPasteboard)
    }
}
