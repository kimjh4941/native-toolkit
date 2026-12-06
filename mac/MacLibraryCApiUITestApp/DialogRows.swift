//
//  DialogRows.swift
//  MacLibraryCApiUITestApp
//

import AppKit
import MacLibraryCApi
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp", category: "DialogRows")

/// What a request's `user_data` is: the name its result line starts with. Retained for the request and released
/// in `release` (the C contract: free `user_data` there).
final class RowContext {
    let name: String

    init(_ name: String) {
        self.name = name
    }

    func retained() -> UnsafeMutableRawPointer {
        Unmanaged.passRetained(self).toOpaque()
    }

    static func from(_ userData: UnsafeMutableRawPointer?) -> RowContext? {
        userData.map { Unmanaged<RowContext>.fromOpaque($0).takeUnretainedValue() }
    }
}

/// The callbacks of Dialog.h. A closure with no capture is a C function. They come on the main thread.
private let releaseContext: ntk_release_fn = { userData in
    guard let userData else { return }
    Unmanaged<RowContext>.fromOpaque(userData).release()
}

private let dialogResult: ntk_dialog_result_fn = { userData, _, error, _, result in
    let name = RowContext.from(userData)?.name ?? "?"
    let line = "\(name) error=\(error) \(DialogRows.describe(result))"
    ntk_dialog_result_free(result)
    MainActor.assumeIsolated { ResultLine.shared.add(line) }
}

private let dialogHelp: ntk_dialog_help_fn = { userData, _ in
    let name = RowContext.from(userData)?.name ?? "?"
    MainActor.assumeIsolated { ResultLine.shared.add("\(name) help") }
}

/// The Dialog rows of the C ABI's UI tests (C ABI design part 2, 12.2 "Dialog"). Each button calls only the C
/// functions of `MacLibraryCApi`; its callbacks write the result line. Button identifiers are `dialog.<row>`.
@MainActor
enum DialogRows {
    /// The rows, in the order of the window.
    static let rows: [(identifier: String, title: String, action: @MainActor () -> Void)] = [
        ("dialog.alertButtons", "Alert with three buttons", alertButtons),
        ("dialog.alertHelp", "Alert with help", alertHelp),
        ("dialog.alertIconRed", "Alert with a red 60 pt symbol", { alertIcon("alertIconRed", color: "#FF0000", size: 60) }),
        ("dialog.alertIconBlue", "Alert with a blue 60 pt symbol", { alertIcon("alertIconBlue", color: "#0000FF", size: 60) }),
        ("dialog.alertIconSmall", "Alert with a red 12 pt symbol", { alertIcon("alertIconSmall", color: "#FF0000", size: 12) }),
        ("dialog.cancelShown", "Alert cancelled while shown", cancelShown),
        ("dialog.cancelQueued", "Second alert cancelled in the queue", cancelQueued),
        ("dialog.cancelUnderHost", "Alert cancelled under the host's modal", cancelUnderHost),
        ("dialog.openPanel", "Open panel (the fixture)", openPanel),
        ("dialog.savePanel", "Save panel (the fixture)", savePanel),
    ]

    /// What a result says, in one line (the paths are this app's own temporary files).
    nonisolated static func describe(_ result: OpaquePointer?) -> String {
        guard result != nil else { return "result=nil" }
        func text(_ value: UnsafePointer<CChar>?) -> String { value.map { String(cString: $0) } ?? "nil" }
        let paths = (0..<ntk_dialog_result_path_count(result)).map { text(ntk_dialog_result_path_at(result, $0, nil)) }
        return "kind=\(ntk_dialog_result_answer_kind(result)) button=\(ntk_dialog_result_button_index(result))"
            + " title=\(text(ntk_dialog_result_button_title(result, nil))) suppression=\(ntk_dialog_result_suppression_checked(result))"
            + " paths=\(paths.joined(separator: "|")) directory=\(text(ntk_dialog_result_directory(result, nil)))"
            + " save=\(text(ntk_dialog_result_save_path(result, nil)))"
    }

    /// The folder of the panels: the runner's fixture, which the UI tests check and pass on (`NTK_PANEL_FOLDER`;
    /// --capi-ui review v1 B-1). The runner compares the fixture before and after the run, so a panel that wrote
    /// into it would show. Nil without it: the panel rows then report and show nothing.
    static var panelFolder: String? {
        ProcessInfo.processInfo.environment["NTK_PANEL_FOLDER"].flatMap { $0.isEmpty ? nil : $0 }
    }

    /// Shows an alert; the strings live until the call returns (the library copies them).
    @discardableResult
    static func showAlert(_ name: String, title: String, buttons: [(String, String?, Bool)], suppression: String? = nil,
                          help: Bool = false, icon: UnsafePointer<ntk_dialog_icon>? = nil) -> UInt64 {
        var keep: [UnsafeMutablePointer<CChar>] = []
        func c(_ text: String) -> UnsafePointer<CChar> {
            let copy = strdup(text)!
            keep.append(copy)
            return UnsafePointer(copy)
        }
        defer { keep.forEach { free($0) } }
        var made = buttons.map { title, key, isDefault -> ntk_dialog_alert_button in
            var button = ntk_dialog_alert_button()
            button.struct_size = UInt32(MemoryLayout<ntk_dialog_alert_button>.size)
            button.title = c(title)
            button.key_equivalent = key.map(c)
            button.is_default = isDefault ? 1 : 0
            return button
        }
        var request = ntk_dialog_alert_request()
        request.struct_size = UInt32(MemoryLayout<ntk_dialog_alert_request>.size)
        request.title = c(title)
        request.message = c("From the C ABI")
        request.button_count = made.count
        request.icon = icon
        if let suppression {
            request.show_suppression = 1
            request.suppression_title = c(suppression)
        }
        var id: UInt64 = 0
        let error = made.withUnsafeMutableBufferPointer { buffer -> ntk_dialog_error in
            request.buttons = UnsafePointer(buffer.baseAddress)
            return ntk_dialog_show_alert_async(&request, help ? dialogHelp : nil, dialogResult, RowContext(name).retained(), releaseContext, &id)
        }
        logger.debug("[showAlert] accepted: \(error == 0, privacy: .public)")
        if error != 0 {
            ResultLine.shared.add("\(name) rejected=\(error)")
        }
        return id
    }

    static func alertButtons() {
        showAlert("alertButtons", title: "Three buttons", buttons: [("First", nil, false), ("Second", nil, true), ("Third", "t", false)],
                  suppression: "Do not ask again")
    }

    static func alertHelp() {
        showAlert("alertHelp", title: "With help", buttons: [("OK", nil, true)], help: true)
    }

    static func alertIcon(_ name: String, color: String, size: Double) {
        let colorText = strdup(color)!
        let symbol = strdup("circle.fill")!
        defer {
            free(colorText)
            free(symbol)
        }
        var colors: [UnsafePointer<CChar>?] = [UnsafePointer(colorText)]
        colors.withUnsafeMutableBufferPointer { buffer in
            var icon = ntk_dialog_icon()
            icon.struct_size = UInt32(MemoryLayout<ntk_dialog_icon>.size)
            icon.kind = ntk_dialog_icon_kind(NTK_DIALOG_ICON_SYSTEM_SYMBOL)
            icon.value = UnsafePointer(symbol)
            icon.rendering_mode = ntk_dialog_icon_rendering(NTK_DIALOG_ICON_RENDERING_PALETTE)
            icon.colors = UnsafePointer(buffer.baseAddress)
            icon.color_count = 1
            icon.point_size = size
            showAlert(name, title: "Icon", buttons: [("OK", nil, true)], icon: &icon)
        }
    }

    /// 表示中の取り消し: cancelled from another thread 1.5 s after it was requested.
    static func cancelShown() {
        let id = showAlert("cancelShown", title: "Cancelled while shown", buttons: [("OK", nil, true)])
        DispatchQueue.global().asyncAfter(deadline: .now() + 1.5) { _ = ntk_dialog_cancel(id) }
    }

    /// 列の中の取り消し: the second alert waits behind the first and is cancelled there; it never shows.
    static func cancelQueued() {
        showAlert("cancelQueued.first", title: "First of two", buttons: [("OK", nil, true)])
        let second = showAlert("cancelQueued.second", title: "Second of two", buttons: [("OK", nil, true)])
        _ = ntk_dialog_cancel(second)
    }

    /// ホストのモーダルの上の取り消し（D21 の C 版）: from a block of the main queue, an alert is requested, a cancel is
    /// set for 1.5 s later, and the host opens its own modal alert. The library's start waits behind the block, and
    /// the cancel's completion comes while the host's modal is open.
    static func cancelUnderHost() {
        DispatchQueue.main.async {
            MainActor.assumeIsolated {
                let id = showAlert("cancelUnderHost", title: "Library alert", buttons: [("OK", nil, true)])
                DispatchQueue.global().asyncAfter(deadline: .now() + 1.5) { _ = ntk_dialog_cancel(id) }
                let host = NSAlert()
                host.messageText = "Host modal"
                host.addButton(withTitle: "Close host")
                host.runModal()
                ResultLine.shared.add("cancelUnderHost.host closed")
            }
        }
    }

    static func openPanel() {
        guard let panelFolder else {
            ResultLine.shared.add("openPanel noFolder")
            return
        }
        let title = strdup("Choose a file")!
        let folder = strdup(panelFolder)!
        defer {
            free(title)
            free(folder)
        }
        var request = ntk_dialog_open_panel_request()
        request.struct_size = UInt32(MemoryLayout<ntk_dialog_open_panel_request>.size)
        request.title = UnsafePointer(title)
        request.directory = UnsafePointer(folder)
        let error = ntk_dialog_show_open_panel_async(&request, dialogResult, RowContext("openPanel").retained(), releaseContext, nil)
        if error != 0 { ResultLine.shared.add("openPanel rejected=\(error)") }
    }

    static func savePanel() {
        guard let panelFolder else {
            ResultLine.shared.add("savePanel noFolder")
            return
        }
        let title = strdup("Save a file")!
        let folder = strdup(panelFolder)!
        let name = strdup("ntk-capi-saved.txt")!
        defer {
            free(title)
            free(folder)
            free(name)
        }
        var request = ntk_dialog_save_panel_request()
        request.struct_size = UInt32(MemoryLayout<ntk_dialog_save_panel_request>.size)
        request.title = UnsafePointer(title)
        request.directory = UnsafePointer(folder)
        request.name_field = UnsafePointer(name)
        let error = ntk_dialog_show_save_panel_async(&request, dialogResult, RowContext("savePanel").retained(), releaseContext, nil)
        if error != 0 { ResultLine.shared.add("savePanel rejected=\(error)") }
    }
}
