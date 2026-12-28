//
//  DialogUITests.swift
//  MacLibraryExampleUITests
//
//  D1〜D17 of the UI test design (5.2): the alert and the five panels of `DialogSampleView`; D18〜D21
//  for the 2.0.0 API (stage 1b C2). The result line is read as `#<n> <text>`; each operation must add exactly one result, compared in
//  full (paths of the fixture as `<fixture>`), and no further result may arrive for 2 seconds (U-1,
//  U-3). The panels move to the runner's fixture before anything is chosen (U-11).
//

import XCTest
import Foundation

final class DialogUITests: SampleUITestCase {

    private var sample: SampleApp!

    private static let ok = "ShowDialog - result: DialogResult(buttonIndex: 0, buttonTitle: \"OK\", suppressionButtonState: false, helpButtonPressed: false, isSuccess: true)"
    private static let cancel = "ShowDialog - result: DialogResult(buttonIndex: 1, buttonTitle: \"Cancel\", suppressionButtonState: false, helpButtonPressed: false, isSuccess: true)"
    private static let delete = "ShowDialog - result: DialogResult(buttonIndex: 2, buttonTitle: \"Delete\", suppressionButtonState: false, helpButtonPressed: false, isSuccess: true)"

    private static func cancelledOpen(_ button: DialogButton) -> String {
        "\(button.rawValue) - result: OpenDialogResult(filePaths: [], fileCount: 0, directoryURL: \"\", isCancelled: true, isSuccess: true)"
    }

    private static let cancelledSave = "ShowSaveFileDialog - result: SaveDialogResult(filePath: \"\", fileCount: 0, directoryURL: \"\", isCancelled: true, isSuccess: true)"

    override func setUpAfterGate() throws {
        sample = try launchSample()
        try sample.open(.dialog)
    }

    override func tearDownAfterGate() throws {
        sample = nil
    }

    // MARK: - Alert

    @MainActor
    func testD1_showDialogOK() throws {
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showDialog)
        let alert = sample.alert()
        try alert.waitShown()
        XCTAssertEqual(try alert.texts(), ["Hello from macOS", "This is a native macOS dialog!"])
        XCTAssertEqual(try alert.buttonTitle(1), "OK")
        XCTAssertEqual(try alert.buttonTitle(2), "Cancel")
        XCTAssertEqual(try alert.buttonTitle(3), "Delete")
        XCTAssertEqual(try alert.helpButtonCount(), 1)
        let checkbox = try alert.suppressionCheckbox()
        XCTAssertEqual(checkbox.title, "Don't show this again")
        XCTAssertEqual(checkbox.value as? Int, 0)
        // How the icon and the checkbox look is HC1.
        keepPicture(for: "HC1")

        try alert.press(1)
        try expectResult(after: before, .showDialog, Self.ok)
        try alert.waitGone()
    }

    @MainActor
    func testD2_showDialogCancel() throws {
        try runAlert(pressing: 2, expecting: Self.cancel)
    }

    @MainActor
    func testD3_showDialogDelete() throws {
        try runAlert(pressing: 3, expecting: Self.delete)
    }

    @MainActor
    func testD4_showDialogSuppressionChecked() throws {
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showDialog)
        let alert = sample.alert()
        try alert.waitShown()
        try alert.toggleSuppression()
        try sample.waitUntil("the suppression checkbox turning on", timeout: SampleApp.systemUITimeout, step: .alert) {
            (try alert.suppressionCheckbox().value as? Int) == 1
        }
        try alert.press(1)
        try expectResult(after: before, .showDialog,
                         "ShowDialog - result: DialogResult(buttonIndex: 0, buttonTitle: \"OK\", suppressionButtonState: true, helpButtonPressed: false, isSuccess: true)")
        try alert.waitGone()
    }

    /// DH1 (stage 1b C2, SW-8; replaces the 1.x expectation of U-28): the help button does not
    /// complete the request. It is reported through `DialogOptions.onHelp` (`dialog.helpEvents`)
    /// while the alert stays open, and `OK` then completes once.
    @MainActor
    func testD5_showDialogHelpThenOK() throws {
        let before = try sample.resultSequence(.dialog)
        XCTAssertEqual(before, 0)
        XCTAssertEqual(try sample.dialogHelpEvents(), "Help pressed: 0")
        try sample.tap(.showDialog)
        let alert = sample.alert()
        try alert.waitShown()
        try alert.pressHelp()
        try waitForHelpEvents("Help pressed: 1")
        XCTAssertEqual(alert.count, 1, "the help button closed the alert")
        try sample.expectNoFurtherResult(.dialog, sequence: before)
        try alert.press(1)
        try expectResult(after: before, .showDialog, Self.ok)
        XCTAssertEqual(try sample.dialogHelpEvents(), "Help pressed: 1")
        try alert.waitGone()
    }

    /// Return presses the default `OK`, Escape `Cancel` (`\u{1b}`), and `d` `Delete`.
    @MainActor
    func testD6_showDialogKeys() throws {
        let alert = sample.alert()
        let cases: [(key: String, expected: String)] = [
            (XCUIKeyboardKey.return.rawValue, Self.ok),
            (XCUIKeyboardKey.escape.rawValue, Self.cancel),
            ("d", Self.delete)
        ]
        for (key, expected) in cases {
            let before = try sample.resultSequence(.dialog)
            try sample.tap(.showDialog)
            try alert.waitShown()
            try alert.typeKey(key)
            try expectResult(after: before, .showDialog, expected)
            try alert.waitGone()
        }
    }

    // MARK: - Open panels

    @MainActor
    func testD7_showFileDialogCancel() throws {
        let panels = try Panels(sample, try panelsToken())
        try cancelPanel(.showFileDialog, panels)
    }

    @MainActor
    func testD8_showFileDialogChoosesAFile() throws {
        let token = try panelsToken()
        let panels = try Panels(sample, token)
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showFileDialog, token)
        try panels.waitShown(.open)
        try panels.goToFixture(.open)
        try panels.choose("a.txt")
        // The panel allows `txt` and `png`. `other.pdf` alone is gray: `note.md` can be chosen too,
        // since Markdown is a kind of plain text. Only a picture shows it: HC7.
        keepPicture(for: "HC7")
        try panels.confirm(.open)
        try expectResult(after: before, .showFileDialog,
                         "ShowFileDialog - result: OpenDialogResult(filePaths: [\"<fixture>/a.txt\"], fileCount: 1, directoryURL: \"<fixture>\", isCancelled: false, isSuccess: true)",
                         panels.fixture)
        try panels.waitGone(.open)
    }

    /// Which files the panel lets choose is not readable (a gray row reads enabled too. 9.0 3), so it
    /// is HC7. Here only the move to the fixture is checked, then the panel is cancelled.
    @MainActor
    func testD9_showFileDialogMovesToTheFixture() throws {
        let token = try panelsToken()
        let panels = try Panels(sample, token)
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showFileDialog, token)
        try panels.waitShown(.open)
        try panels.goToFixture(.open)
        XCTAssertTrue(try panels.isAtFixture(.open))
        try panels.cancel(.open)
        try expectResult(after: before, .showFileDialog, Self.cancelledOpen(.showFileDialog))
        try panels.waitGone(.open)
    }

    @MainActor
    func testD10_showMultiFileDialogChoosesTwoFiles() throws {
        let token = try panelsToken()
        let panels = try Panels(sample, token)
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showMultiFileDialog, token)
        try panels.waitShown(.open)
        try panels.goToFixture(.open)
        try panels.choose("a.txt")
        try panels.choose("pic.png", adding: true)
        try panels.confirm(.open)
        try expectResult(after: before, .showMultiFileDialog, oneOf: orders(["a.txt", "pic.png"]).map {
            "ShowMultiFileDialog - result: OpenDialogResult(filePaths: [\($0)], fileCount: 2, directoryURL: \"<fixture>\", isCancelled: false, isSuccess: true)"
        }, panels.fixture)
        try panels.waitGone(.open)
    }

    @MainActor
    func testD11_showFolderDialogChoosesAFolder() throws {
        let token = try panelsToken()
        let panels = try Panels(sample, token)
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showFolderDialog, token)
        try panels.waitShown(.open)
        try panels.goToFixture(.open)
        try panels.choose("dirA")
        try panels.confirm(.open)
        try expectResult(after: before, .showFolderDialog,
                         "ShowFolderDialog - result: OpenDialogResult(filePaths: [\"<fixture>/dirA\"], fileCount: 1, directoryURL: \"<fixture>/dirA\", isCancelled: false, isSuccess: true)",
                         panels.fixture)
        try panels.waitGone(.open)
    }

    @MainActor
    func testD12_showMultiFolderDialogChoosesTwoFolders() throws {
        let token = try panelsToken()
        let panels = try Panels(sample, token)
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showMultiFolderDialog, token)
        try panels.waitShown(.open)
        try panels.goToFixture(.open)
        try panels.choose("dirA")
        try panels.choose("dirB", adding: true)
        try panels.confirm(.open)
        try expectResult(after: before, .showMultiFolderDialog, oneOf: orders(["dirA", "dirB"]).map {
            "ShowMultiFolderDialog - result: OpenDialogResult(filePaths: [\($0)], fileCount: 2, directoryURL: \"<fixture>\", isCancelled: false, isSuccess: true)"
        }, panels.fixture)
        try panels.waitGone(.open)
    }

    // MARK: - Save panel

    /// The panel only returns the path (the library writes nothing); the runner checks that the
    /// fixture did not change.
    @MainActor
    func testD13_showSaveFileDialogReplacesDefault() throws {
        let token = try panelsToken()
        let panels = try Panels(sample, token)
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showSaveFileDialog, token)
        try panels.waitShown(.save)
        try panels.goToFixture(.save)
        try panels.confirm(.save)
        try panels.confirmReplace()
        try expectResult(after: before, .showSaveFileDialog,
                         "ShowSaveFileDialog - result: SaveDialogResult(filePath: \"<fixture>/default.txt\", fileCount: 1, directoryURL: \"<fixture>\", isCancelled: false, isSuccess: true)",
                         panels.fixture)
        try panels.waitGone(.save)
    }

    @MainActor
    func testD14_showSaveFileDialogCancel() throws {
        let token = try panelsToken()
        let panels = try Panels(sample, token)
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showSaveFileDialog, token)
        try panels.waitShown(.save)
        try panels.cancel(.save)
        try expectResult(after: before, .showSaveFileDialog, Self.cancelledSave)
        try panels.waitGone(.save)
    }

    /// A new name: no replace confirmation. On 15 the panel adds the extension. On 26 it does not: the name field
    /// shows the extension (`default.txt`), the name typed over it is `new-file`, and the panel saves `new-file`
    /// (26.6.2 in the VM, 2026-11-28). The expectation follows the OS; 15's is unchanged.
    static var newFileName: String { SampleUITestCase.osMajorVersion >= 26 ? "new-file" : "new-file.txt" }

    @MainActor
    func testD15_showSaveFileDialogNewName() throws {
        let token = try panelsToken()
        let panels = try Panels(sample, token)
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showSaveFileDialog, token)
        try panels.waitShown(.save)
        try panels.goToFixture(.save)
        try panels.setSaveName("new-file")
        try panels.confirm(.save)
        let text = try sample.waitForNextResult(.dialog, after: before, marker: DialogButton.showSaveFileDialog.resultMarker)
        XCTAssertEqual(panels.fixture.normalized(text), ResultLine.expected(success: true,
            "ShowSaveFileDialog - result: SaveDialogResult(filePath: \"<fixture>/\(Self.newFileName)\", fileCount: 1, directoryURL: \"<fixture>\", isCancelled: false, isSuccess: true)"))
        // The replace confirmation stays away while no further result arrives (2 seconds).
        try sample.expectNoFurtherResult(.dialog, sequence: before + 1)
        XCTAssertEqual(panels.replaceButtonCount, 0, "a replace confirmation appeared for a new name")
        try panels.waitGone(.save)
    }

    // MARK: - Once per operation

    @MainActor
    func testD16_eachAlertButtonCompletesOnce() throws {
        let alert = sample.alert()
        for (number, expected) in [(1, Self.ok), (2, Self.cancel), (3, Self.delete)] {
            let before = try sample.resultSequence(.dialog)
            try sample.tap(.showDialog)
            try alert.waitShown()
            try alert.press(number)
            try expectResult(after: before, .showDialog, expected)
            try alert.waitGone()
        }
    }

    @MainActor
    func testD17_eachPanelCancelCompletesOnce() throws {
        let panels = try Panels(sample, try panelsToken())
        for button in DialogButton.panelButtons {
            try cancelPanel(button, panels)
        }
    }

    // MARK: - The 2.0.0 API (stage 1b C2; Swift design 13.2, SW-3, SW-4)

    /// Two alerts requested in one action: the second opens only after the first closed, and
    /// each completes once, in order.
    @MainActor
    func testD18_queuedDialogsOpenOneAfterTheOther() throws {
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showQueuedDialogs)
        let alert = sample.alert()
        try alert.waitShown()
        XCTAssertEqual(alert.count, 1, "the second alert opened before the first closed")
        try alert.press(1)
        try sample.waitForNextResult(.dialog, after: before, marker: DialogButton.showQueuedDialogs.resultMarker)
        XCTAssertEqual(try sample.dialogResultHistory().components(separatedBy: " / ").first,
                       "#\(before + 1) \(ResultLine.expected(success: true, "ShowQueuedDialogs - first: button 0"))")
        try alert.waitShown()
        XCTAssertEqual(alert.count, 1)
        try alert.press(1)
        try expectResult(after: before + 1, .showQueuedDialogs, "ShowQueuedDialogs - second: button 0")
        try alert.waitGone()
    }

    /// Cancelled through its request box after the test saw the alert (the sample cancels when the
    /// alert's help button is pressed; stage 1b C6b): the completion is `cancelled` (1305), once,
    /// and the alert closes on its own. Watched right after the cancellation and again after
    /// the alert closed, so a second completion from the alert's own end is seen too.
    @MainActor
    func testD19_aCancelledDialogCompletesAndCloses() throws {
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showDialogThenCancel)
        let alert = sample.alert()
        try alert.waitShown()
        // The alert is seen before anything cancels it: the sample cancels when help is pressed.
        XCTAssertEqual(try sample.resultSequence(.dialog), before, "a completion arrived before the cancellation")
        try alert.pressHelp()
        try expectResult(after: before, .showDialogThenCancel, "ShowDialogThenCancel - error: 1305", success: false)
        try alert.waitGone()
        XCTAssertEqual(try sample.resultSequence(.dialog), before + 1, "a completion arrived when the alert closed")
        try sample.expectNoFurtherResult(.dialog, sequence: before + 1)
    }

    /// While the alert is open, work queued on the main queue runs (A'). The sample reports the
    /// tick as a success only when it saw this alert as the modal window at that moment; a tick
    /// before the alert showed, or after it completed, is a failure. Then `OK` completes once.
    @MainActor
    func testD20_theMainQueueRunsWhileADialogIsOpen() throws {
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showDialogWithTick)
        let alert = sample.alert()
        try alert.waitShown()
        let tick = try sample.waitForNextResult(.dialog, after: before, marker: DialogButton.showDialogWithTick.resultMarker)
        XCTAssertEqual(tick, ResultLine.expected(success: true, "ShowDialogWithTick - tick: during the dialog"))
        XCTAssertEqual(alert.count, 1, "the alert closed before the main queue ran")
        try alert.press(1)
        try expectResult(after: before + 1, .showDialogWithTick, "ShowDialogWithTick - button 0")
        try alert.waitGone()
    }

    /// SW-4 (c): the app's own alert opens above the library's, and the library's request is
    /// cancelled. The completion comes once, while the app's alert is still the modal window;
    /// both alerts stay (the cancellation does not close the app's alert) until the app's own
    /// timer closes it 5 seconds after opening it (the sample reports "host closed" only for that
    /// close); then the library's alert closes too. The three results are read from the numbered
    /// history once the last one arrived, so a short-lived one is not missed.
    @MainActor
    func testD21_aDialogCancelledUnderTheAppsAlertClosesAfterIt() throws {
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showDialogUnderHostAlert)
        let alert = sample.alert()
        try waitForAlertCount(2)
        try expectResult(after: before, .showDialogUnderHostAlert,
                         "ShowDialogUnderHostAlert - error: 1305, host open: true", success: false)
        // expectResult waited 2 quiet seconds: the app's alert is still open, over the library's.
        XCTAssertEqual(alert.count, 2, "an alert closed under the cancellation")
        try waitForResultSequence(before + 3)
        let expected = [
            (before + 3, true, "ShowDialogUnderHostAlert - ours closed"),
            (before + 2, true, "ShowDialogUnderHostAlert - host closed"),
            (before + 1, false, "ShowDialogUnderHostAlert - error: 1305, host open: true"),
        ].map { "#\($0.0) \(ResultLine.expected(success: $0.1, $0.2))" }.joined(separator: " / ")
        XCTAssertEqual(try sample.dialogResultHistory(), expected)
        try alert.waitGone()
        XCTAssertEqual(try sample.resultSequence(.dialog), before + 3)
        try sample.expectNoFurtherResult(.dialog, sequence: before + 3)
    }

    // MARK: - Helpers

    /// Waits up to 15 seconds for the result number to reach `sequence` (it may not pass it).
    private func waitForResultSequence(_ sequence: Int) throws {
        let deadline = Date().addingTimeInterval(15)
        var now = try sample.resultSequence(.dialog)
        while now < sequence, Date() < deadline {
            Thread.sleep(forTimeInterval: 0.1)
            now = try sample.resultSequence(.dialog)
        }
        XCTAssertEqual(now, sequence, "result number")
        try sample.session.checkInterruption()
    }

    /// Waits up to 10 seconds for `count` alerts of the sample to be shown.
    private func waitForAlertCount(_ count: Int) throws {
        let alert = sample.alert()
        let deadline = Date().addingTimeInterval(10)
        while alert.count != count, Date() < deadline {
            Thread.sleep(forTimeInterval: 0.1)
        }
        XCTAssertEqual(alert.count, count, "alerts shown")
        try sample.session.checkInterruption()
    }

    /// Waits up to 5 seconds for `dialog.helpEvents` to read `expected`.
    private func waitForHelpEvents(_ expected: String) throws {
        let deadline = Date().addingTimeInterval(5)
        var value = try sample.dialogHelpEvents()
        while value != expected, Date() < deadline {
            Thread.sleep(forTimeInterval: 0.1)
            value = try sample.dialogHelpEvents()
        }
        XCTAssertEqual(value, expected)
    }

    private func runAlert(pressing number: Int, expecting expected: String) throws {
        let before = try sample.resultSequence(.dialog)
        try sample.tap(.showDialog)
        let alert = sample.alert()
        try alert.waitShown()
        try alert.press(number)
        try expectResult(after: before, .showDialog, expected)
        try alert.waitGone()
    }

    private func cancelPanel(_ button: DialogButton, _ panels: Panels) throws {
        let kind: Panels.Kind = button == .showSaveFileDialog ? .save : .open
        let before = try sample.resultSequence(.dialog)
        try sample.tap(button, try panelsToken())
        try panels.waitShown(kind)
        try panels.cancel(kind)
        try expectResult(after: before, button,
                         kind == .save ? Self.cancelledSave : Self.cancelledOpen(button))
        try panels.waitGone(kind)
    }

    /// The next result after `before` is `body` in full, and nothing further arrives for 2 seconds.
    private func expectResult(after before: Int, _ button: DialogButton, _ body: String,
                              _ fixture: PanelFixture? = nil, success: Bool = true) throws {
        try expectResult(after: before, button, oneOf: [body], fixture, success: success)
    }

    private func expectResult(after before: Int, _ button: DialogButton, oneOf bodies: [String],
                              _ fixture: PanelFixture? = nil, success: Bool = true) throws {
        let text = try sample.waitForNextResult(.dialog, after: before, marker: button.resultMarker)
        let shown = fixture?.normalized(text) ?? text
        let expected = bodies.map { ResultLine.expected(success: success, $0) }
        XCTAssertTrue(expected.contains(shown), "result: \(shown)\nexpected one of: \(expected)")
        try sample.expectNoFurtherResult(.dialog, sequence: before + 1)
    }

    /// The quoted paths of two fixture items in both orders (`"<fixture>/a", "<fixture>/b"`).
    private func orders(_ items: [String]) -> [String] {
        let quoted = items.map { "\"<fixture>/\($0)\"" }
        return [quoted.joined(separator: ", "), quoted.reversed().joined(separator: ", ")]
    }
}
