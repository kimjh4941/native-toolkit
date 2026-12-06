//
//  DialogSampleView.swift
//  MacLibraryExample
//
//  Created by Kim Jong Hyun on 2026/05/09.
//

import AppKit
import SwiftUI
import MacLibrary
import os

private let logger = Logger(subsystem: "com.jonghyunkim.mac.nativetoolkit.example", category: "DialogSampleView")

/// Single source of truth for the accessibility identifiers exposed by `DialogSampleView`.
///
/// A button's name is its title without the part in parentheses, starting with a capital
/// letter (the rule of the Clipboard screen's `clipboard.button.<name>`).
enum DialogSampleIdentifiers {

    static let result = "dialog.result"
    /// The three most recent results, newest first, each with its number.
    static let resultHistory = "dialog.resultHistory"
    /// How many times the help button of ShowDialog was pressed (`Help pressed: <n>`). The help
    /// button does not complete the request (2.0.0), so it is not a result.
    static let helpEvents = "dialog.helpEvents"

    static func button(_ name: ButtonName) -> String { "dialog.button.\(name.rawValue)" }

    enum ButtonName: String, CaseIterable {
        case showDialog = "ShowDialog"
        case showFileDialog = "ShowFileDialog"
        case showMultiFileDialog = "ShowMultiFileDialog"
        case showFolderDialog = "ShowFolderDialog"
        case showMultiFolderDialog = "ShowMultiFolderDialog"
        case showSaveFileDialog = "ShowSaveFileDialog"
        /// Two alerts requested at once with the 2.0.0 API: the second opens after the first closed.
        case showQueuedDialogs = "ShowQueuedDialogs"
        /// An alert cancelled through its request box 1 second after it was requested.
        case showDialogThenCancel = "ShowDialogThenCancel"
        /// An alert during which the main queue keeps running: a result arrives while it is open.
        case showDialogWithTick = "ShowDialogWithTick"
        /// An alert cancelled while the app's own alert is above it.
        case showDialogUnderHostAlert = "ShowDialogUnderHostAlert"
    }
}

struct DialogSampleView: View {

    private typealias ID = DialogSampleIdentifiers

    /// How many results `dialog.resultHistory` keeps.
    private static let historyLimit = 3

    @State private var resultText = "Result will be displayed here"
    /// Counts the results the screen has shown, so a test can tell a new one from a repeat.
    @State private var resultSequence = 0
    /// The most recent results as `#<number> <text>`, newest first.
    @State private var resultHistory: [String] = []
    /// Counts the presses of ShowDialog's help button.
    @State private var helpPresses = 0

    var body: some View {
        ScrollView {
            VStack(spacing: 20) {
                Text("MacDialogManager Example")
                    .font(.title)
                    .fontWeight(.bold)
                    .padding(.top, 8)

                Text(resultText)
                    .padding()
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(Color.gray.opacity(0.2))
                    .cornerRadius(8)
                    .accessibilityIdentifier(ID.result)
                    // The number travels with the text, so a test reads both from one value.
                    .accessibilityValue("#\(resultSequence) \(resultText)")

                Text(historyText)
                    .font(.caption)
                    .foregroundColor(.secondary)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .accessibilityIdentifier(ID.resultHistory)
                    .accessibilityValue(historyText)

                Text("Help pressed: \(helpPresses)")
                    .font(.caption)
                    .foregroundColor(.secondary)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .accessibilityIdentifier(ID.helpEvents)
                    .accessibilityValue("Help pressed: \(helpPresses)")

                Button(action: {
                    logger.debug("[ShowDialog] called")
                    let buttons = [
                        DialogButton(title: "OK", isDefault: true),
                        DialogButton(title: "Cancel", keyEquivalent: "\u{1b}"),
                        DialogButton(title: "Delete", keyEquivalent: "d")
                    ]

                    var options = DialogOptions(
                        alertStyle: .informational,
                        buttons: buttons,
                        showsHelp: true,
                        showsSuppressionButton: true,
                        suppressionButtonTitle: "Don't show this again",
                        icon: IconConfiguration(
                            type: .systemSymbol,
                            value: "info.square.fill",
                            renderingMode: .palette,
                            colors: ["white", "systemblue", "systemblue"],
                            size: 64,
                            weight: .regular,
                            scale: .medium
                        ),
                        accessoryView: nil
                    )
                    options.onHelp = {
                        logger.debug("[ShowDialog] help pressed")
                        helpPresses += 1
                    }

                    MacDialogManager.shared.showDialog(
                        title: "Hello from macOS",
                        message: "This is a native macOS dialog!",
                        options: options
                    ) { result in
                        switch result {
                        case .success(let dialogResult):
                            logger.debug("[ShowDialog] success: \(String(describing: dialogResult), privacy: .private)")
                            updateResult(isSuccess: true, result: "ShowDialog - result: \(dialogResult)")
                        case .failure(let error):
                            logger.error("[ShowDialog] error: \(String(describing: error), privacy: .public)")
                            updateResult(isSuccess: false, result: "ShowDialog - error: \(error.localizedDescription)")
                        }
                    }
                }) {
                    Text("ShowDialog")
                        .buttonStyle()
                }
                .accessibilityIdentifier(ID.button(.showDialog))

                Button(action: {
                    logger.debug("[ShowFileDialog] called")
                    MacDialogManager.shared.showFileDialog(
                        title: "Select a file",
                        message: "Please select a file to open.",
                        allowedContentTypes: ["txt", "png"],
                        directoryURL: nil
                    ) { result in
                        switch result {
                        case .success(let openResult):
                            logger.debug("[ShowFileDialog] success: \(String(describing: openResult), privacy: .private)")
                            updateResult(isSuccess: true, result: "ShowFileDialog - result: \(openResult)")
                        case .failure(let error):
                            logger.error("[ShowFileDialog] error: \(String(describing: error), privacy: .public)")
                            updateResult(isSuccess: false, result: "ShowFileDialog - error: \(error.localizedDescription)")
                        }
                    }
                }) {
                    Text("ShowFileDialog")
                        .buttonStyle()
                }
                .accessibilityIdentifier(ID.button(.showFileDialog))

                Button(action: {
                    logger.debug("[ShowMultiFileDialog] called")
                    MacDialogManager.shared.showMultiFileDialog(
                        title: "Select files",
                        message: "Please select files to open.",
                        allowedContentTypes: ["txt", "png"],
                        directoryURL: nil
                    ) { result in
                        switch result {
                        case .success(let openResult):
                            logger.debug("[ShowMultiFileDialog] success: \(String(describing: openResult), privacy: .private)")
                            updateResult(isSuccess: true, result: "ShowMultiFileDialog - result: \(openResult)")
                        case .failure(let error):
                            logger.error("[ShowMultiFileDialog] error: \(String(describing: error), privacy: .public)")
                            updateResult(isSuccess: false, result: "ShowMultiFileDialog - error: \(error.localizedDescription)")
                        }
                    }
                }) {
                    Text("ShowMultiFileDialog")
                        .buttonStyle()
                }
                .accessibilityIdentifier(ID.button(.showMultiFileDialog))

                Button(action: {
                    logger.debug("[ShowFolderDialog] called")
                    MacDialogManager.shared.showFolderDialog(
                        title: "Select a folder",
                        message: "Please select a folder to open.",
                        directoryURL: nil
                    ) { result in
                        switch result {
                        case .success(let openResult):
                            logger.debug("[ShowFolderDialog] success: \(String(describing: openResult), privacy: .private)")
                            updateResult(isSuccess: true, result: "ShowFolderDialog - result: \(openResult)")
                        case .failure(let error):
                            logger.error("[ShowFolderDialog] error: \(String(describing: error), privacy: .public)")
                            updateResult(isSuccess: false, result: "ShowFolderDialog - error: \(error.localizedDescription)")
                        }
                    }
                }) {
                    Text("ShowFolderDialog")
                        .buttonStyle()
                }
                .accessibilityIdentifier(ID.button(.showFolderDialog))

                Button(action: {
                    logger.debug("[ShowMultiFolderDialog] called")
                    MacDialogManager.shared.showMultiFolderDialog(
                        title: "Select folders",
                        message: "Please select folders to open.",
                        directoryURL: nil
                    ) { result in
                        switch result {
                        case .success(let openResult):
                            logger.debug("[ShowMultiFolderDialog] success: \(String(describing: openResult), privacy: .private)")
                            updateResult(isSuccess: true, result: "ShowMultiFolderDialog - result: \(openResult)")
                        case .failure(let error):
                            logger.error("[ShowMultiFolderDialog] error: \(String(describing: error), privacy: .public)")
                            updateResult(isSuccess: false, result: "ShowMultiFolderDialog - error: \(error.localizedDescription)")
                        }
                    }
                }) {
                    Text("ShowMultiFolderDialog")
                        .buttonStyle()
                }
                .accessibilityIdentifier(ID.button(.showMultiFolderDialog))

                Button(action: {
                    logger.debug("[ShowSaveFileDialog] called")
                    MacDialogManager.shared.showSaveFileDialog(
                        title: "Save File",
                        message: "Choose a destination",
                        nameFieldStringValue: "default",
                        allowedContentTypes: ["txt"],
                        directoryURL: nil
                    ) { result in
                        switch result {
                        case .success(let saveResult):
                            logger.debug("[ShowSaveFileDialog] success: \(String(describing: saveResult), privacy: .private)")
                            updateResult(isSuccess: true, result: "ShowSaveFileDialog - result: \(saveResult)")
                        case .failure(let error):
                            logger.error("[ShowSaveFileDialog] error: \(String(describing: error), privacy: .public)")
                            updateResult(isSuccess: false, result: "ShowSaveFileDialog - error: \(error.localizedDescription)")
                        }
                    }
                }) {
                    Text("ShowSaveFileDialog")
                        .buttonStyle(backgroundColor: .green)
                }
                .accessibilityIdentifier(ID.button(.showSaveFileDialog))

                Button(action: showQueuedDialogs) {
                    Text("ShowQueuedDialogs")
                        .buttonStyle(backgroundColor: .purple)
                }
                .accessibilityIdentifier(ID.button(.showQueuedDialogs))

                Button(action: showDialogThenCancel) {
                    Text("ShowDialogThenCancel")
                        .buttonStyle(backgroundColor: .purple)
                }
                .accessibilityIdentifier(ID.button(.showDialogThenCancel))

                Button(action: showDialogWithTick) {
                    Text("ShowDialogWithTick")
                        .buttonStyle(backgroundColor: .purple)
                }
                .accessibilityIdentifier(ID.button(.showDialogWithTick))

                Button(action: showDialogUnderHostAlert) {
                    Text("ShowDialogUnderHostAlert")
                        .buttonStyle(backgroundColor: .purple)
                }
                .accessibilityIdentifier(ID.button(.showDialogUnderHostAlert))
            }
            .padding()
        }
        .navigationTitle("Dialog Example")
    }

    // MARK: - The 2.0.0 API (`show(_:presenter:requestBox:completion:)`)

    private static func alert(_ title: String) -> DialogRequest {
        .alert(title: title, message: "Shown with the 2.0.0 API.", style: .informational,
               buttons: [DialogButton(title: "OK", isDefault: true)], suppression: nil, icon: nil, onHelp: nil)
    }

    /// The text of a 2.0.0 result: `button 0` or the error's case.
    private static func describe(_ result: Result<DialogAnswer, DialogError>) -> (Bool, String) {
        switch result {
        case .success(.button(let index, _, _)): return (true, "button \(index)")
        case .success(let answer): return (true, "\(answer)")
        case .failure(let error): return (false, "error: \(error.errorCode)")
        }
    }

    /// Two requests in one action: the second waits in the library's queue until the first closed.
    private func showQueuedDialogs() {
        logger.debug("[ShowQueuedDialogs] called")
        for (number, name) in [(1, "first"), (2, "second")] {
            MacDialogManager.shared.show(Self.alert("Queued dialog \(number)")) { result in
                let (isSuccess, text) = Self.describe(result)
                logger.debug("[ShowQueuedDialogs] \(name, privacy: .public): \(text, privacy: .public)")
                updateResult(isSuccess: isSuccess, result: "ShowQueuedDialogs - \(name): \(text)")
            }
        }
    }

    /// The alert's help button cancels the request from a background queue: the completion is
    /// `cancelled` (1305) and the alert closes. The cancellation starts only when someone presses
    /// help, so a test sees the alert first (no fixed delay; stage 1b C6b, D19).
    private func showDialogThenCancel() {
        logger.debug("[ShowDialogThenCancel] called")
        let box = RequestBox()
        let request = DialogRequest.alert(title: "This dialog closes itself",
                                          message: "Press help to cancel it.", style: .informational,
                                          buttons: [DialogButton(title: "OK", isDefault: true)], suppression: nil, icon: nil,
                                          onHelp: {
                                              logger.debug("[ShowDialogThenCancel] help pressed: cancelling")
                                              DispatchQueue.global().async {
                                                  MacDialogManager.shared.cancel(box)
                                              }
                                          })
        MacDialogManager.shared.show(request, requestBox: box) { result in
            let (isSuccess, text) = Self.describe(result)
            logger.debug("[ShowDialogThenCancel] \(text, privacy: .public)")
            updateResult(isSuccess: isSuccess, result: "ShowDialogThenCancel - \(text)")
        }
    }

    /// Work queued on the main queue looks, every 0.1 seconds, for this alert being the modal
    /// window, and reports a success only when it sees it there (it ran inside `runModal()`). A
    /// check that runs after the dialog completed, or never sees it, reports a failure. With a
    /// dialog that blocked the main queue, nothing is reported until the dialog closed.
    private func showDialogWithTick() {
        logger.debug("[ShowDialogWithTick] called")
        let title = "The main queue runs while this is open"
        let state = SampleDialogState()
        MacDialogManager.shared.show(Self.alert(title)) { result in
            state.completed = true
            let (isSuccess, text) = Self.describe(result)
            logger.debug("[ShowDialogWithTick] \(text, privacy: .public)")
            updateResult(isSuccess: isSuccess, result: "ShowDialogWithTick - \(text)")
        }
        poll(until: Date().addingTimeInterval(10)) {
            if state.completed {
                updateResult(isSuccess: false, result: "ShowDialogWithTick - tick: not during the dialog")
                return true
            }
            guard Self.modalAlertShows(title) else { return false }
            logger.debug("[ShowDialogWithTick] tick during the dialog")
            updateResult(isSuccess: true, result: "ShowDialogWithTick - tick: during the dialog")
            return true
        } timedOut: {
            updateResult(isSuccess: false, result: "ShowDialogWithTick - tick: the dialog never showed")
        }
    }

    /// The app's own modal alert above the library's (SW-4 (c)): once the library's alert is the
    /// modal window, the sample runs its own `NSAlert` on top, cancels the library's request 0.5
    /// seconds later from a background queue, and closes its own alert 5 seconds after opening it
    /// (from a timer that checks the modal window is its alert and that the library's alert is
    /// still shown, and notes that it started the close). "ours closed early" is a failure for a
    /// library alert that was gone by then. The cancellation's result tells whether the app's alert was still the modal window
    /// then; "host closed" follows only when the app's alert ended through that timer ("host closed
    /// unexpectedly" otherwise), and "ours closed" when the library's alert went away.
    private func showDialogUnderHostAlert() {
        logger.debug("[ShowDialogUnderHostAlert] called")
        let title = "This dialog is cancelled under the app's alert"
        let box = RequestBox()
        let state = SampleDialogState()
        MacDialogManager.shared.show(Self.alert(title), requestBox: box) { result in
            let (isSuccess, text) = Self.describe(result)
            let hostOpen = state.hostWindow != nil && NSApp.modalWindow === state.hostWindow
            logger.debug("[ShowDialogUnderHostAlert] \(text, privacy: .public), hostOpen: \(hostOpen, privacy: .public)")
            updateResult(isSuccess: isSuccess, result: "ShowDialogUnderHostAlert - \(text), host open: \(hostOpen)")
        }
        poll(until: Date().addingTimeInterval(10)) {
            guard Self.modalAlertShows(title) else { return false }
            // The library's alert, kept to check that it is still shown when the app closes its own.
            state.oursWindow = NSApp.modalWindow
            runHostAlert(state: state, cancelling: box, oursTitle: title)
            return true
        } timedOut: {
            updateResult(isSuccess: false, result: "ShowDialogUnderHostAlert - the dialog never showed")
        }
    }

    private func runHostAlert(state: SampleDialogState, cancelling box: RequestBox, oursTitle: String) {
        logger.debug("[runHostAlert]")
        let host = NSAlert()
        host.messageText = "The app's own alert"
        host.addButton(withTitle: "Close")
        state.hostWindow = host.window
        DispatchQueue.global().asyncAfter(deadline: .now() + 0.5) {
            MacDialogManager.shared.cancel(box)
        }
        let hostWindow = host.window
        let closer = Timer(timeInterval: 5, repeats: false) { _ in
            MainActor.assumeIsolated {
                // Close only the app's own alert, and note that this close was the intended one.
                guard NSApp.modalWindow === hostWindow else {
                    logger.error("[runHostAlert] the timer found another modal window")
                    return
                }
                // The library's alert must still be shown under the app's: the cancellation must
                // not have closed it before the app's alert closed.
                let oursShown = state.oursWindow.map { ours in
                    ours.isVisible && (ours.contentView.map { Self.contains(oursTitle, in: $0) } ?? false)
                } ?? false
                state.oursClosedEarly = !oursShown
                state.hostCloseStarted = true
                NSApp.stopModal()
            }
        }
        RunLoop.main.add(closer, forMode: .modalPanel)
        _ = host.runModal()
        closer.invalidate()
        state.hostWindow = nil
        guard state.hostCloseStarted else {
            // Something else ended the app's alert (for example the cancellation of the library's).
            updateResult(isSuccess: false, result: "ShowDialogUnderHostAlert - host closed unexpectedly")
            return
        }
        guard !state.oursClosedEarly else {
            // The library's alert went away while the app's alert was above it.
            updateResult(isSuccess: false, result: "ShowDialogUnderHostAlert - ours closed early")
            return
        }
        updateResult(isSuccess: true, result: "ShowDialogUnderHostAlert - host closed")
        poll(until: Date().addingTimeInterval(5)) {
            guard !Self.modalAlertShows(oursTitle) else { return false }
            updateResult(isSuccess: true, result: "ShowDialogUnderHostAlert - ours closed")
            return true
        } timedOut: {
            updateResult(isSuccess: false, result: "ShowDialogUnderHostAlert - ours still open")
        }
    }

    /// Runs `check` on the main queue every 0.1 seconds until it returns `true`, or calls
    /// `timedOut` after `deadline`.
    private func poll(until deadline: Date, _ check: @escaping @MainActor () -> Bool,
                      timedOut: @escaping @MainActor () -> Void) {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) {
            if check() { return }
            if Date() > deadline {
                timedOut()
                return
            }
            poll(until: deadline, check, timedOut: timedOut)
        }
    }

    /// Whether the modal window is an alert that shows `title`.
    private static func modalAlertShows(_ title: String) -> Bool {
        guard let view = NSApp.modalWindow?.contentView else { return false }
        return contains(title, in: view)
    }

    private static func contains(_ text: String, in view: NSView) -> Bool {
        if let field = view as? NSTextField, field.stringValue == text { return true }
        return view.subviews.contains { contains(text, in: $0) }
    }

    /// The value of `dialog.resultHistory`: `#5 <text> / #4 <text> / #3 <text>`, or `-` before
    /// the first result.
    private var historyText: String {
        resultHistory.isEmpty ? "-" : resultHistory.joined(separator: " / ")
    }

    /// Shows a result. The text, its number and the history change together, synchronously, as
    /// the text did before the number was added (the order of the updates is kept on purpose).
    private func updateResult(isSuccess: Bool, result: String?) {
        if isSuccess {
            resultText = "✅ \nResult: \(result ?? "nil")"
        } else {
            resultText = "❌ \nResult: \(result ?? "nil")"
        }
        resultSequence += 1
        resultHistory.insert("#\(resultSequence) \(resultText)", at: 0)
        if resultHistory.count > Self.historyLimit {
            resultHistory.removeLast(resultHistory.count - Self.historyLimit)
        }
    }
}

/// What the 2.0.0 samples share between their completion and their main-queue checks.
@MainActor
final class SampleDialogState {
    var completed = false
    var hostWindow: NSWindow?
    /// Set by the app's own timer right before it closes the app's alert.
    var hostCloseStarted = false
    /// The library's alert window, kept when it was first seen as the modal window.
    var oursWindow: NSWindow?
    /// Set by that timer when the library's alert was no longer shown at that moment.
    var oursClosedEarly = false
}

#Preview {
    DialogSampleView()
}