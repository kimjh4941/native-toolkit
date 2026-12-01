//
//  DialogEntryTests.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

/// The entry of Dialog.h (C ABI design part 2, 6.2, 11.1; 12.1 "入口の検査", "0 で埋めた構造体と NULL", "写しの表"):
/// what is rejected before anything is registered, what the C values become, the 11.1 table, and the readers of
/// the result. Over a stand-in of the manager: nothing is shown.
@MainActor
final class DialogEntryTests: VMGatedTestCase {
    private var fake: FakeDialogManager!
    private var inputs: CInputs!

    override func setUp() async throws {
        fake = FakeDialogManager()
        inputs = CInputs()
        DialogReceiver.use(fake.operations())
    }

    override func tearDown() async throws {
        fake.cancelAll()
        // Suspends so that the main queue runs what the cancels queued (an `async` tearDown does not drain it with a
        // nested run of the run loop; 9.9 of the working notes).
        await settleMainAsync()
        DialogReceiver.use(.manager)
        inputs.free()
    }

    // MARK: - Rejected at the entry

    /// The error comes back, the release ran before the return, the output is 0, and nothing else happens.
    private func assertRejected(_ expected: ntk_dialog_error, file: StaticString = #filePath, line: UInt = #line,
                                _ call: (UnsafeMutableRawPointer, UnsafeMutablePointer<UInt64>) -> ntk_dialog_error) {
        let probe = ClipboardProbe()
        var id: UInt64 = 77
        XCTAssertEqual(call(probe.userData, &id), expected, file: file, line: line)
        XCTAssertEqual(id, 0, "the output is written at the entry", file: file, line: line)
        XCTAssertEqual(probe.calls, ["release"], file: file, line: line)
        settleMain()
        XCTAssertEqual(probe.calls, ["release"], file: file, line: line)
        XCTAssertTrue(fake.shown.isEmpty, file: file, line: line)
    }

    private func assertAlertRejected(_ request: UnsafePointer<ntk_dialog_alert_request>?, _ expected: ntk_dialog_error = dialogInvalid,
                                     file: StaticString = #filePath, line: UInt = #line) {
        assertRejected(expected, file: file, line: line) { userData, id in
            ntk_dialog_show_alert_async(request, nil, probeDialogResult, userData, probeRelease, id)
        }
    }

    func testANullCallbackOrRequestIsRejected() {
        assertRejected(dialogInvalid) { ntk_dialog_show_alert_async(inputs.alert(), nil, nil, $0, probeRelease, $1) }
        assertRejected(dialogInvalid) { ntk_dialog_show_open_panel_async(inputs.openPanel(), nil, $0, probeRelease, $1) }
        assertRejected(dialogInvalid) { ntk_dialog_show_save_panel_async(inputs.savePanel(), nil, $0, probeRelease, $1) }
        assertAlertRejected(nil)
        assertRejected(dialogInvalid) { ntk_dialog_show_open_panel_async(nil, probeDialogResult, $0, probeRelease, $1) }
        assertRejected(dialogInvalid) { ntk_dialog_show_save_panel_async(nil, probeDialogResult, $0, probeRelease, $1) }
    }

    func testTheStructRulesOfEachRequest() {
        assertAlertRejected(inputs.alert { $0.struct_size = 8 })
        assertAlertRejected(inputs.alert { $0.reserved0 = 1 })
        assertAlertRejected(inputs.alert { $0.reserved1.1 = 1 })
        assertRejected(dialogInvalid) { ntk_dialog_show_open_panel_async(inputs.openPanel { $0.reserved1.2 = 1 }, probeDialogResult, $0, probeRelease, $1) }
        assertRejected(dialogInvalid) { ntk_dialog_show_save_panel_async(inputs.savePanel { $0.struct_size = 16 }, probeDialogResult, $0, probeRelease, $1) }
        // A newer field that is not 0 is NOT_SUPPORTED (StructReader's rule 4).
        let size = MemoryLayout<ntk_dialog_save_panel_request>.size
        let raw = UnsafeMutableRawPointer.allocate(byteCount: size + 8, alignment: 8)
        defer { raw.deallocate() }
        raw.initializeMemory(as: UInt8.self, repeating: 0, count: size + 8)
        raw.storeBytes(of: UInt32(size + 8), as: UInt32.self)
        raw.storeBytes(of: UInt8(1), toByteOffset: size + 3, as: UInt8.self)
        assertRejected(ntk_dialog_error(NTK_DIALOG_ERROR_NOT_SUPPORTED)) {
            ntk_dialog_show_save_panel_async(raw.assumingMemoryBound(to: ntk_dialog_save_panel_request.self), probeDialogResult, $0, probeRelease, $1)
        }
    }

    /// 1.x's `noButtons` and the parts of a button.
    func testTheButtons() {
        assertAlertRejected(inputs.alert(buttons: []))
        assertAlertRejected(inputs.alert { $0.buttons = nil })
        assertAlertRejected(inputs.alert(buttons: [inputs.button(nil)]))
        var reserved = inputs.button("OK")
        reserved.reserved1.6 = 1
        assertAlertRejected(inputs.alert(buttons: [reserved]))
        var shorter = inputs.button("Second")
        shorter.struct_size = 8
        assertAlertRejected(inputs.alert(buttons: [inputs.button("First"), shorter]))
    }

    func testTextThatIsNotStrictUTF8IsRejected() {
        let bad: [UInt8] = [0x41, 0xC3, 0x28, 0]
        let pointer = inputs.bytes(bad).withMemoryRebound(to: CChar.self, capacity: bad.count) { $0 }
        assertAlertRejected(inputs.alert { $0.title = pointer })
        assertAlertRejected(inputs.alert(buttons: [inputs.button("OK", key: nil)]) { $0.message = pointer })
        assertRejected(dialogInvalid) { ntk_dialog_show_save_panel_async(inputs.savePanel { $0.name_field = pointer }, probeDialogResult, $0, probeRelease, $1) }
    }

    func testTheRangesOfTheAlert() {
        assertAlertRejected(inputs.alert { $0.style = 3 })
        // The suppression title would be dropped without its checkbox.
        assertAlertRejected(inputs.alert { $0.suppression_title = self.inputs.text("Again") })
        let icons: [UnsafePointer<ntk_dialog_icon>] = [
            inputs.icon(kind: 0, value: "star"),
            inputs.icon(kind: 6, value: "star"),
            inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") { $0.rendering_mode = 5 },
            inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") { $0.weight = 10 },
            inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") { $0.weight = -1 },
            inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") { $0.weight = .min },
            inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") { $0.scale = 4 },
            inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") { $0.point_size = -1 },
            inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") { $0.point_size = .nan },
            inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") { $0.point_size = .infinity },
            inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") { $0.color_count = 1 },
            inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star") { $0.reserved0 = 1 },
        ]
        for icon in icons {
            assertAlertRejected(inputs.alert { $0.icon = icon })
        }
    }

    func testTheRangesOfThePanels() {
        assertRejected(dialogInvalid) { ntk_dialog_show_open_panel_async(inputs.openPanel { $0.choose = 2 }, probeDialogResult, $0, probeRelease, $1) }
        assertRejected(dialogInvalid) { ntk_dialog_show_open_panel_async(inputs.openPanel { $0.allowed_type_count = 1 }, probeDialogResult, $0, probeRelease, $1) }
        assertRejected(dialogInvalid) { ntk_dialog_show_open_panel_async(inputs.openPanel { $0.directory = self.inputs.text("") }, probeDialogResult, $0, probeRelease, $1) }
        let withNull = inputs.array([Optional(inputs.text("png")), nil])
        assertRejected(dialogInvalid) {
            ntk_dialog_show_save_panel_async(inputs.savePanel { $0.allowed_types = withNull; $0.allowed_type_count = 2 }, probeDialogResult, $0, probeRelease, $1)
        }
    }

    /// Without a release a rejection still returns, and NULL out_request_id is fine.
    func testARejectionWithoutReleaseOrOutput() {
        XCTAssertEqual(ntk_dialog_show_alert_async(nil, nil, probeDialogResult, nil, nil, nil), dialogInvalid)
        XCTAssertEqual(ntk_dialog_show_open_panel_async(inputs.openPanel(), probeDialogResult, nil, nil, nil), dialogNone)
        runMainUntil { fake.shown.count == 1 }
    }

    // MARK: - What the C values become

    func testAnAlertWithEverything() throws {
        let colors = inputs.texts(["#FF0000", "systemBlue"])
        let icon = inputs.icon(kind: Int(NTK_DIALOG_ICON_SYSTEM_SYMBOL), value: "star.fill") {
            $0.rendering_mode = ntk_dialog_icon_rendering(NTK_DIALOG_ICON_RENDERING_PALETTE)
            $0.colors = colors
            $0.color_count = 2
            $0.point_size = 48
            $0.weight = ntk_dialog_icon_weight(NTK_DIALOG_ICON_WEIGHT_BOLD)
            $0.scale = ntk_dialog_icon_scale(NTK_DIALOG_ICON_SCALE_LARGE)
        }
        let request = inputs.alert(title: "Title", buttons: [inputs.button("First", key: "f"), inputs.button("Second", isDefault: true)]) {
            $0.message = self.inputs.text("Message")
            $0.style = ntk_dialog_style(NTK_DIALOG_STYLE_CRITICAL)
            $0.show_suppression = 1
            $0.suppression_title = self.inputs.text("Do not ask")
            $0.icon = icon
        }
        XCTAssertEqual(ntk_dialog_show_alert_async(request, probeDialogHelp, probeDialogResult, nil, nil, nil), dialogNone)
        guard case .alert(let title, let message, let style, let buttons, let suppression, let made, let onHelp)? = fake.shown.first?.request else {
            return XCTFail("not an alert")
        }
        XCTAssertEqual(title, "Title")
        XCTAssertEqual(message, "Message")
        XCTAssertEqual(style, .critical)
        XCTAssertEqual(buttons.map(\.title), ["First", "Second"])
        XCTAssertEqual(buttons.map(\.keyEquivalent), ["f", nil])
        XCTAssertEqual(buttons.map(\.isDefault), [false, true])
        XCTAssertEqual(suppression?.title, "Do not ask")
        XCTAssertNotNil(onHelp, "a help callback shows the help button")
        let iconValue = try XCTUnwrap(made)
        XCTAssertEqual(iconValue.type, .systemSymbol)
        XCTAssertEqual(iconValue.value, "star.fill")
        XCTAssertEqual(iconValue.renderingMode, .palette)
        XCTAssertEqual(iconValue.colors, ["#FF0000", "systemBlue"])
        XCTAssertEqual(iconValue.size, 48)
        XCTAssertEqual(iconValue.weight, .bold)
        XCTAssertEqual(iconValue.scale, .large)
    }

    /// MP2-6: zero-filled is Swift's default; no help callback is no help button.
    func testZeroFilledAndNull() throws {
        let request = inputs.alert(title: nil) { $0.show_suppression = 1; $0.icon = self.inputs.icon(kind: Int(NTK_DIALOG_ICON_APP_ICON)) }
        XCTAssertEqual(ntk_dialog_show_alert_async(request, nil, probeDialogResult, nil, nil, nil), dialogNone)
        guard case .alert(let title, let message, let style, _, let suppression, let icon, let onHelp)? = fake.shown.last?.request else {
            return XCTFail("not an alert")
        }
        XCTAssertEqual(title, "", "NULL is empty: the library says what an empty title is")
        XCTAssertNil(message)
        XCTAssertEqual(style, .informational)
        XCTAssertNotNil(suppression)
        XCTAssertNil(suppression?.title, "the system's title")
        XCTAssertNil(onHelp)
        let defaults = IconConfiguration(type: .appIcon)
        XCTAssertEqual(icon?.type, defaults.type)
        XCTAssertEqual(icon?.value, defaults.value)
        XCTAssertEqual(icon?.renderingMode, defaults.renderingMode)
        XCTAssertEqual(icon?.colors, defaults.colors)
        XCTAssertEqual(icon?.size, defaults.size)
        XCTAssertEqual(icon?.weight, defaults.weight)
        XCTAssertEqual(icon?.scale, defaults.scale)

        XCTAssertEqual(ntk_dialog_show_alert_async(inputs.alert(), nil, probeDialogResult, nil, nil, nil), dialogNone)
        guard case .alert(_, _, _, _, let noSuppression, let noIcon, _)? = fake.shown.last?.request else { return XCTFail("not an alert") }
        XCTAssertNil(noSuppression)
        XCTAssertNil(noIcon)

        // The open panel: one file (MP2-4), the rest the library's defaults.
        XCTAssertEqual(ntk_dialog_show_open_panel_async(inputs.openPanel(), probeDialogResult, nil, nil, nil), dialogNone)
        guard case .openPanel(let panelTitle, let panelMessage, let options)? = fake.shown.last?.request else { return XCTFail("not an open panel") }
        let swift = OpenDialogOptions()
        XCTAssertEqual(panelTitle, "")
        XCTAssertNil(panelMessage)
        XCTAssertEqual(options.canChooseFiles, true)
        XCTAssertEqual(options.canChooseDirectories, false)
        XCTAssertEqual(options.allowsMultipleSelection, false)
        XCTAssertNil(options.allowedContentTypes)
        XCTAssertNil(options.directoryURL)
        XCTAssertEqual(options.prompt, swift.prompt)
        XCTAssertEqual(options.resolvesAliases, swift.resolvesAliases)
        XCTAssertEqual(options.showsHiddenFiles, swift.showsHiddenFiles)
        XCTAssertEqual(options.canCreateDirectories, swift.canCreateDirectories)

        XCTAssertEqual(ntk_dialog_show_save_panel_async(inputs.savePanel(), probeDialogResult, nil, nil, nil), dialogNone)
        guard case .savePanel(let saveTitle, let saveMessage, let name, let types, let directory)? = fake.shown.last?.request else {
            return XCTFail("not a save panel")
        }
        XCTAssertEqual(saveTitle, "")
        XCTAssertNil(saveMessage)
        XCTAssertNil(name)
        XCTAssertNil(types)
        XCTAssertNil(directory)
    }

    func testThePanelsWithEverything() {
        let types = inputs.texts(["png", "txt"])
        XCTAssertEqual(ntk_dialog_show_open_panel_async(inputs.openPanel {
            $0.title = self.inputs.text("Open")
            $0.message = self.inputs.text("Pick")
            $0.choose = ntk_dialog_choose(NTK_DIALOG_CHOOSE_DIRECTORIES)
            $0.allows_multiple = 1
            $0.allowed_types = types
            $0.allowed_type_count = 2
            $0.directory = self.inputs.text("/tmp")
        }, probeDialogResult, nil, nil, nil), dialogNone)
        guard case .openPanel(let title, let message, let options)? = fake.shown.last?.request else { return XCTFail("not an open panel") }
        XCTAssertEqual(title, "Open")
        XCTAssertEqual(message, "Pick")
        XCTAssertEqual(options.canChooseFiles, false)
        XCTAssertEqual(options.canChooseDirectories, true)
        XCTAssertEqual(options.allowsMultipleSelection, true)
        XCTAssertEqual(options.allowedContentTypes, ["png", "txt"])
        XCTAssertEqual(options.directoryURL?.path, "/tmp")

        // A count of 0 does not filter, whatever the pointer.
        XCTAssertEqual(ntk_dialog_show_save_panel_async(inputs.savePanel {
            $0.title = self.inputs.text("Save")
            $0.name_field = self.inputs.text("a.txt")
            $0.allowed_types = types
            $0.allowed_type_count = 0
            $0.directory = self.inputs.text("/tmp")
        }, probeDialogResult, nil, nil, nil), dialogNone)
        guard case .savePanel(let saveTitle, _, let name, let saveTypes, let directory)? = fake.shown.last?.request else {
            return XCTFail("not a save panel")
        }
        XCTAssertEqual(saveTitle, "Save")
        XCTAssertEqual(name, "a.txt")
        XCTAssertNil(saveTypes)
        XCTAssertEqual(directory?.path, "/tmp")
    }

    // MARK: - 11.1

    func testTheErrorTable() {
        let cases: [(DialogError, Int32)] = [
            (DialogError.invalidConfiguration("x"), Int32(NTK_DIALOG_ERROR_INVALID_PARAMETER)),
            (DialogError.noButtons, Int32(NTK_DIALOG_ERROR_INVALID_PARAMETER)),
            (DialogError.noPresenter, Int32(NTK_DIALOG_ERROR_SHOW_FAILED)),
            (DialogError.notForeground, Int32(NTK_DIALOG_ERROR_NOT_FOREGROUND)),
            (DialogError.cancelled, Int32(NTK_DIALOG_ERROR_CANCELED)),
            (DialogError.cancelledBySystem, Int32(NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM)),
            (DialogError.invalidRequest, Int32(NTK_DIALOG_ERROR_INVALID_PARAMETER)),
            (DialogError.executionFailed(nil), Int32(NTK_DIALOG_ERROR_SHOW_FAILED)),
        ]
        for (error, value) in cases {
            XCTAssertEqual(DialogMapping.error(for: error), value, "\(error.errorCode)")
        }
        XCTAssertEqual(DialogMapping.errorValues.count, cases.count, "every row of 11.1, nothing else")
        XCTAssertEqual(DialogMapping.error(forCode: 1399), ntk_dialog_error(NTK_DIALOG_ERROR_UNKNOWN))
    }

    // MARK: - The readers of the result

    func testTheReadersOfEachKind() {
        let button = DialogHandles.makeResult(DialogMapping.result(of: .button(index: 2, title: "Third", suppressionChecked: true))!)
        defer { ntk_dialog_result_free(button) }
        XCTAssertEqual(describeDialogResult(button), "kind=0 button=2 title=Third suppression=1 paths=[] directory=nil(0) save=nil(0)")

        let open = DialogHandles.makeResult(DialogMapping.result(of: .openPanel(paths: ["/a/b", "/a/c"], directory: "/a"))!)
        defer { ntk_dialog_result_free(open) }
        XCTAssertEqual(describeDialogResult(open), "kind=2 button=-1 title=nil(0) suppression=0 paths=[\"/a/b\", \"/a/c\"] directory=/a save=nil(0)")
        var size = 9
        XCTAssertNil(ntk_dialog_result_path_at(open, 2, &size))
        XCTAssertEqual(size, 0)
        XCTAssertNil(ntk_dialog_result_path_at(open, -1, &size), "SIZE_MAX")

        let closed = DialogHandles.makeResult(DialogMapping.result(of: .openPanel(paths: [], directory: ""))!)
        defer { ntk_dialog_result_free(closed) }
        XCTAssertEqual(describeDialogResult(closed), "kind=2 button=-1 title=nil(0) suppression=0 paths=[] directory= save=nil(0)")

        let saved = DialogHandles.makeResult(DialogMapping.result(of: .savePanel(path: "/a/b.txt"))!)
        defer { ntk_dialog_result_free(saved) }
        XCTAssertEqual(describeDialogResult(saved), "kind=3 button=-1 title=nil(0) suppression=0 paths=[] directory=/a save=/a/b.txt")

        let notSaved = DialogHandles.makeResult(DialogMapping.result(of: .savePanel(path: nil))!)
        defer { ntk_dialog_result_free(notSaved) }
        XCTAssertEqual(describeDialogResult(notSaved), "kind=3 button=-1 title=nil(0) suppression=0 paths=[] directory= save=nil(0)")
    }

    /// NULL and a handle of another type read as nothing, and the free of NULL does nothing.
    func testNullAndAnotherHandle() {
        XCTAssertEqual(ntk_dialog_result_answer_kind(nil), -1, "0 would read as BUTTON (iOS's rule; 2026-12-01)")
        // 1 is Android's DISMISSED in the same enumeration: the panels take 2 and 3 (2026-12-01).
        XCTAssertEqual([NTK_DIALOG_ANSWER_BUTTON, NTK_DIALOG_ANSWER_OPEN_PANEL, NTK_DIALOG_ANSWER_SAVE_PANEL], [0, 2, 3])
        XCTAssertEqual(ntk_dialog_result_button_index(nil), -1)
        XCTAssertEqual(ntk_dialog_result_suppression_checked(nil), 0)
        XCTAssertEqual(ntk_dialog_result_path_count(nil), 0)
        var size = 5
        XCTAssertNil(ntk_dialog_result_button_title(nil, &size))
        XCTAssertEqual(size, 0)
        XCTAssertNil(ntk_dialog_result_path_at(nil, 0, nil))
        XCTAssertNil(ntk_dialog_result_directory(nil, nil))
        XCTAssertNil(ntk_dialog_result_save_path(nil, nil))
        ntk_dialog_result_free(nil)

        let other = Handle.makeString("x")
        defer { Handle.free(other) }
        XCTAssertEqual(ntk_dialog_result_answer_kind(other), -1)
        XCTAssertEqual(ntk_dialog_result_button_index(other), -1)
        XCTAssertEqual(ntk_dialog_result_suppression_checked(other), 0)
        XCTAssertEqual(ntk_dialog_result_path_count(other), 0)
        XCTAssertNil(ntk_dialog_result_save_path(other, nil))
    }
}
