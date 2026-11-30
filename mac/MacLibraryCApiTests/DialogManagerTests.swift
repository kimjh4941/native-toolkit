//
//  DialogManagerTests.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

/// The requests of Dialog.h through the real `MacDialogManager`, on the paths that show nothing (C ABI design part
/// 2, 12.1 "Dialog の取り消し", "入口と完了の分け方"): the host app has no window, so `.foreground` fails, and a cancel
/// before the start or a request the library refuses ends before anything is presented. The rows that need a
/// dialog on screen (in the queue, shown, under a host's modal) are the VM's UI tests (12.2).
///
/// Should a dialog open after all, a cancel from another thread closes it after 5 s, so that the test fails instead
/// of waiting for a click.
@MainActor
final class DialogManagerTests: VMGatedTestCase {
    private var inputs: CInputs!

    override func setUp() async throws {
        inputs = CInputs()
        DialogReceiver.use(.manager)
    }

    override func tearDown() async throws {
        inputs.free()
        ProbeKeeper.assertClean()
    }

    private func closeAfterFiveSeconds(_ id: UInt64) {
        DispatchQueue.global().asyncAfter(deadline: .now() + 5) { _ = ntk_dialog_cancel(id) }
    }

    private func assertCompletedOnce(_ probe: ClipboardProbe, _ line: String, file: StaticString = #filePath, lineNumber: UInt = #line) {
        runMainUntil({ probe.releases.count == 1 }, file: file, line: lineNumber)
        settleMain()
        XCTAssertEqual(probe.calls, [line, "release"], file: file, line: lineNumber)
        XCTAssertEqual(probe.releases, [true], file: file, line: lineNumber)
    }

    /// MP1-11: the C ABI passes `.foreground`, and an app without a window is not in the foreground.
    func testAnAppWithoutAWindowIsNotForeground() {
        let probe = ClipboardProbe()
        var id: UInt64 = 0
        XCTAssertEqual(ntk_dialog_show_alert_async(inputs.alert(), nil, probeDialogResult, probe.userData, probeRelease, &id), dialogNone)
        closeAfterFiveSeconds(id)
        assertCompletedOnce(probe, "result id=\(id) error=\(NTK_DIALOG_ERROR_NOT_FOREGROUND) system=0 result=nil")
    }

    /// What the library refuses (an empty title, two default buttons) completes with INVALID_PARAMETER: the entry
    /// takes it, since only `MacLibrary` says what a good request is (AP-19).
    func testWhatTheLibraryRefusesCompletesWithInvalidParameter() {
        let requests = [
            inputs.alert(title: ""),
            inputs.alert(buttons: [inputs.button("A", isDefault: true), inputs.button("B", isDefault: true)]),
            inputs.alert { $0.icon = self.inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") },
        ]
        for request in requests {
            let probe = ClipboardProbe()
            var id: UInt64 = 0
            XCTAssertEqual(ntk_dialog_show_alert_async(request, nil, probeDialogResult, probe.userData, probeRelease, &id), dialogNone)
            closeAfterFiveSeconds(id)
            assertCompletedOnce(probe, "result id=\(id) error=\(dialogInvalid) system=0 result=nil")
        }
        let probe = ClipboardProbe()
        var id: UInt64 = 0
        XCTAssertEqual(ntk_dialog_show_save_panel_async(inputs.savePanel(), probeDialogResult, probe.userData, probeRelease, &id), dialogNone)
        closeAfterFiveSeconds(id)
        assertCompletedOnce(probe, "result id=\(id) error=\(dialogInvalid) system=0 result=nil")
    }

    /// ID を受け取ってすぐの取り消し with the real library: CANCELED once, and the request never starts.
    func testACancelRightAfterTheID() {
        let probe = ClipboardProbe()
        var id: UInt64 = 0
        XCTAssertEqual(ntk_dialog_show_open_panel_async(inputs.openPanel { $0.title = self.inputs.text("Open") },
                                                        probeDialogResult, probe.userData, probeRelease, &id), dialogNone)
        XCTAssertEqual(ntk_dialog_cancel(id), dialogNone)
        assertCompletedOnce(probe, "result id=\(id) error=\(dialogCanceled) system=0 result=nil")
        XCTAssertEqual(ntk_dialog_cancel(id), dialogNone, "after the completion: NONE, nothing")
    }

    /// 始まる前（main キューの block を止め、ホストのモーダルを模して main の run loop だけを回す）: requested and cancelled
    /// inside a block of the main queue, which keeps the library's start queued behind it; CANCELED arrives inside the
    /// block from the main run loop, and the start that runs later shows nothing.
    func testACancelBeforeTheStartWhileTheMainQueueIsHeld() {
        let probe = ClipboardProbe()
        var id: UInt64 = 0
        var arrivedInside = false
        var blockEnded = false
        let request = inputs.alert(title: "Held") { $0.message = self.inputs.text("never shown") }
        DispatchQueue.main.async {
            MainActor.assumeIsolated {
                XCTAssertEqual(ntk_dialog_show_alert_async(request, nil, probeDialogResult, probe.userData, probeRelease, &id), dialogNone)
                XCTAssertEqual(ntk_dialog_cancel(id), dialogNone)
                let deadline = Date(timeIntervalSinceNow: 10)
                while probe.releases.isEmpty, Date() < deadline {
                    RunLoop.main.run(mode: .default, before: Date(timeIntervalSinceNow: 0.002))
                }
                arrivedInside = !probe.releases.isEmpty
                blockEnded = true
            }
        }
        runMainUntil { blockEnded }
        XCTAssertTrue(arrivedInside, "the completion came while the main queue was held")
        // The held start runs now: the box is closed, so nothing is shown and nothing more is called.
        settleMain()
        XCTAssertEqual(probe.calls, ["result id=\(id) error=\(dialogCanceled) system=0 result=nil", "release"])
        XCTAssertTrue(NSApp.windows.allSatisfy { !($0.isVisible && $0.isModalPanel) }, "no dialog is on screen")
    }
}
