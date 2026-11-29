//
//  MacDialogManager.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2025/04/20.
//
import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "MacDialogManager")

/// Central manager providing convenience APIs to present alerts, open panels and save panels.
///
/// - Thread Safety: Every method can be called from any thread.
/// - Presentation: A request is accepted on the main queue, in the order the requests reach it,
///   and waits in one queue with the other dialogs, panels and share pickers of this library: one
///   is shown at a time, and the next one starts after the previous one closed. A dialog starts
///   from a block of the main run loop and runs `runModal()` (application-modal). **While it is
///   open, other work queued on the main queue and on the main actor keeps running**, including
///   the completions of other operations (since 2.0.0; before, it waited until the dialog
///   closed). A completion may therefore start another dialog: it waits in the queue. While a
///   modal session of the app itself is open, a dialog of this library opens on top of it.
/// - Completion: Called on the main thread, always asynchronously, exactly once: the answer, a
///   failure found before presentation (empty title, no buttons, more than one default button,
///   an invalid icon), a cancellation, or the app ending the modal session.
/// - Help button: Pressing it calls the request's help handler (`onHelp`), not the completion; the
///   alert stays open. The handler runs on the main thread inside the alert's modal session, and
///   the alert waits for it: return quickly. A dialog requested from the handler waits in the
///   queue until this alert closes.
/// - Cancellation: the completion of ``cancel(_:)`` comes from a block of the main run loop, not
///   the main queue, so it is not ordered with completions the main queue delivers, and it can run
///   inside a modal session of the app.
/// - Closing: Close a dialog with ``cancel(_:)``, `NSApp.abortModal()` or `NSApp.stopModal()`.
///   Closing its window (`close()`) does not end `runModal()`: the dialog stays modal and no
///   completion comes.
public final class MacDialogManager: NSObject, Sendable {

    /// Shared singleton instance.
    public static let shared = MacDialogManager()

    private let useCase = ShowDialogUseCase()

    private override init() {
        logger.debug("[init]")
        super.init()
    }

    // MARK: - Requests

    /// Shows a dialog: an alert, an open panel or a save panel.
    ///
    /// The request waits in the library's presentation queue (see ``MacDialogManager``), then is
    /// shown application-modal. `presenter` decides what is checked first:
    /// ``PresenterSelection/applicationModal`` (the default) checks nothing, also in an app
    /// without windows; ``PresenterSelection/foreground`` fails with ``DialogError/notForeground``
    /// when the app is not in the foreground; the other values fail with ``DialogError/noPresenter``
    /// when they find no window. The dialog is application-modal in every case.
    ///
    /// - Parameters:
    ///   - request: What to show.
    ///   - presenter: What to check before showing it.
    ///   - requestBox: The box to cancel the request with (``cancel(_:)``). A box belongs to one
    ///     request: a box that is already used fails with ``DialogError/invalidRequest``.
    ///   - completion: Called once on the main thread with the answer or the error.
    public func show(_ request: DialogRequest, presenter: PresenterSelection = .applicationModal,
                     requestBox: RequestBox = RequestBox(),
                     completion: @escaping @MainActor @Sendable (Result<DialogAnswer, DialogError>) -> Void) {
        logger.debug("[show] kind: \(request.logName, privacy: .public), presenter: \(presenter.logName, privacy: .public)")
        present(request, presenter: presenter, box: requestBox, accessoryView: nil, completion: completion)
    }

    /// Shows a dialog and returns its answer. See ``show(_:presenter:requestBox:completion:)``.
    ///
    /// - Parameters:
    ///   - request: What to show.
    ///   - presenter: What to check before showing it.
    ///   - requestBox: The box to cancel the request with (``cancel(_:)``).
    /// - Returns: The answer.
    /// - Throws: ``DialogError``.
    public func show(_ request: DialogRequest, presenter: PresenterSelection = .applicationModal,
                     requestBox: RequestBox = RequestBox()) async throws(DialogError) -> DialogAnswer {
        logger.debug("[show async] kind: \(request.logName, privacy: .public), presenter: \(presenter.logName, privacy: .public)")
        let result = await withCheckedContinuation { (continuation: CheckedContinuation<Result<DialogAnswer, DialogError>, Never>) in
            present(request, presenter: presenter, box: requestBox, accessoryView: nil) { continuation.resume(returning: $0) }
        }
        return try result.get()
    }

    /// Cancels the request of `requestBox`.
    ///
    /// The completion is called at once with ``DialogError/cancelled``, also before the request
    /// started; after that, the request's help handler is not called. The completion and the end
    /// of the UI go to the main thread through a block of the main run loop (not the main queue),
    /// so they arrive also while the app runs its own modal session from inside a block of the
    /// main queue (for example an `NSAlert` opened in `DispatchQueue.main.async`). The UI
    /// closes on its own: a waiting request never shows; an open dialog closes at once, or, while a
    /// modal session of the app is above it, as soon as that session closes. Nothing happens when
    /// the request has already completed.
    ///
    /// - Parameter requestBox: The box passed to ``show(_:presenter:requestBox:completion:)``.
    nonisolated public func cancel(_ requestBox: RequestBox) {
        logger.debug("[cancel] isClosed: \(requestBox.isClosed, privacy: .public)")
        guard requestBox.close(.canceled) else { return }
        // A block of the main run loop, like the completion (stage 1b C6b, D21).
        MainRunLoop.perform { ModalPresentationQueue.shared.cancel(requestBox) }
    }

    /// The one path of every request: ties the box, checks the request, and queues it on main.
    ///
    /// `showsHelp` is the help button of `DialogOptions.showsHelp` (shown also without a handler,
    /// as before 2.0.0); `nil` shows it when the request has `onHelp`.
    private func present(_ request: DialogRequest, presenter: PresenterSelection, box: RequestBox,
                         accessoryView: NSView?, showsHelp: Bool? = nil,
                         completion: @escaping @MainActor @Sendable (Result<DialogAnswer, DialogError>) -> Void) {
        logger.debug("[present] kind: \(request.logName, privacy: .public), presenter: \(presenter.logName, privacy: .public), accessoryView: \(accessoryView != nil, privacy: .public), showsHelp: \(String(describing: showsHelp), privacy: .public)")
        guard box.attach(cancellationOnMainRunLoop: true, { completion(DialogItemResult.of($0)) }) else {
            DispatchQueue.main.async {
                MainActor.assumeIsolated { completion(.failure(.invalidRequest)) }
            }
            return
        }
        if let error = useCase.validate(request) {
            box.close(.completed(DialogItemResult.failure(error)))
            return
        }
        DispatchQueue.main.async {
            MainActor.assumeIsolated {
                guard !box.isClosed else { return }
                let item = DialogPresentationItem(box: box, presenter: presenter,
                                                  makeSession: { Self.session(for: request, box: box, accessoryView: accessoryView, showsHelp: showsHelp) })
                _ = ModalPresentationQueue.shared.enqueue(item)
            }
        }
    }

    @MainActor
    private static func session(for request: DialogRequest, box: RequestBox, accessoryView: NSView?,
                                showsHelp: Bool?) -> any DialogModalSession {
        logger.debug("[session] kind: \(request.logName, privacy: .public)")
        switch request {
        case .alert(let title, let message, let style, let buttons, let suppression, let icon, let onHelp):
            return AlertPresenter(AlertContent(title: title, message: message, style: style, buttons: buttons,
                                               suppression: suppression, icon: icon, showsHelp: showsHelp ?? (onHelp != nil),
                                               onHelp: onHelp, accessoryView: accessoryView), box: box)
        case .openPanel(let title, let message, let options):
            return OpenPanelPresenter(title: title, message: message, options: options)
        case .savePanel(let title, let message, let nameFieldStringValue, let allowedContentTypes, let directoryURL):
            return SavePanelPresenter(title: title, message: message, nameFieldStringValue: nameFieldStringValue,
                                      allowedContentTypes: allowedContentTypes, directoryURL: directoryURL)
        }
    }

    // MARK: - The 1.x entry points (SW-7: on the same queue, always applicationModal)

    /// Presents an `NSAlert` using the provided options.
    ///
    /// The alert waits in the library's presentation queue and is application-modal (no window is
    /// needed). The help button (``DialogOptions/showsHelp``) calls ``DialogOptions/onHelp`` and
    /// does not complete the request.
    ///
    /// - Parameters:
    ///   - title: Main alert title.
    ///   - message: Informative text displayed under the title.
    ///   - options: Configuration controlling style, buttons, checkbox, and icon.
    ///   - completion: Completion handler returning a `DialogResult` or `DialogError`, once.
    public func showDialog(
        title: String,
        message: String? = nil,
        options: DialogOptions,
        completion: (@MainActor @Sendable (Result<DialogResult, DialogError>) -> Void)? = nil
    ) {
        logger.debug("[showDialog] hasMessage: \(message != nil, privacy: .public), buttons: \(options.buttons.count, privacy: .public), showsHelp: \(options.showsHelp, privacy: .public), completion: \(completion != nil, privacy: .public)")
        let request = options.request(title: title, message: message)
        let showsHelp = options.showsHelp
        present(request, presenter: .applicationModal, box: RequestBox(), accessoryView: options.accessoryView,
                showsHelp: showsHelp) { result in
            completion?(result.map { answer in
                if case .button(let index, let buttonTitle, let suppressionChecked) = answer {
                    return DialogResult(buttonIndex: index, buttonTitle: buttonTitle, suppressionButtonState: suppressionChecked,
                                        helpButtonPressed: false, isSuccess: true)
                }
                // An alert only answers with a button.
                return DialogResult(buttonIndex: -1, buttonTitle: "", suppressionButtonState: false,
                                    helpButtonPressed: false, isSuccess: false)
            })
        }
    }

    /// Presents an open panel (`NSOpenPanel`) with the supplied configuration.
    ///
    /// The panel waits in the library's presentation queue and is application-modal.
    ///
    /// - Parameters:
    ///   - title: Window title shown in the sheet/dialog.
    ///   - message: Helper text displayed beneath the title.
    ///   - options: `OpenDialogOptions` controlling selection behavior and filtering.
    ///   - completion: Returns `OpenDialogResult` or `DialogError` via `Result`, once.
    public func showOpenDialog(
        title: String,
        message: String? = nil,
        options: OpenDialogOptions = OpenDialogOptions(),
        completion: (@MainActor @Sendable (Result<OpenDialogResult, DialogError>) -> Void)? = nil
    ) {
        logger.debug("[showOpenDialog] hasMessage: \(message != nil, privacy: .public), files: \(options.canChooseFiles, privacy: .public), directories: \(options.canChooseDirectories, privacy: .public), multiple: \(options.allowsMultipleSelection, privacy: .public), completion: \(completion != nil, privacy: .public)")
        present(.openPanel(title: title, message: message, options: options), presenter: .applicationModal,
                box: RequestBox(), accessoryView: nil) { result in
            completion?(result.map { answer in
                guard case .openPanel(let paths, let directory) = answer else {
                    return OpenDialogResult(filePaths: [], fileCount: 0, directoryURL: "", isCancelled: true, isSuccess: false)
                }
                return OpenDialogResult(filePaths: paths, fileCount: paths.count, directoryURL: directory,
                                        isCancelled: paths.isEmpty, isSuccess: true)
            })
        }
    }

    /// Convenience wrapper for a single file selection panel.
    ///
    /// - Parameters mirror `showOpenDialog` but force single file selection.
    public func showFileDialog(
        title: String,
        message: String? = nil,
        allowedContentTypes: [String]? = nil,
        directoryURL: URL? = nil,
        completion: (@MainActor @Sendable (Result<OpenDialogResult, DialogError>) -> Void)? = nil
    ) {
        logger.debug("[showFileDialog] hasMessage: \(message != nil, privacy: .public), types: \(allowedContentTypes?.count ?? 0, privacy: .public), hasDirectory: \(directoryURL != nil, privacy: .public), completion: \(completion != nil, privacy: .public)")
        let options = OpenDialogOptions(
            canChooseFiles: true,
            canChooseDirectories: false,
            allowsMultipleSelection: false,
            directoryURL: directoryURL,
            allowedContentTypes: allowedContentTypes
        )
        showOpenDialog(title: title, message: message, options: options, completion: completion)
    }

    /// Convenience wrapper for a multi file selection panel.
    ///
    /// - Parameters mirror `showOpenDialog` but allow multiple files.
    public func showMultiFileDialog(
        title: String,
        message: String? = nil,
        allowedContentTypes: [String]? = nil,
        directoryURL: URL? = nil,
        completion: (@MainActor @Sendable (Result<OpenDialogResult, DialogError>) -> Void)? = nil
    ) {
        logger.debug("[showMultiFileDialog] hasMessage: \(message != nil, privacy: .public), types: \(allowedContentTypes?.count ?? 0, privacy: .public), hasDirectory: \(directoryURL != nil, privacy: .public), completion: \(completion != nil, privacy: .public)")
        let options = OpenDialogOptions(
            canChooseFiles: true,
            canChooseDirectories: false,
            allowsMultipleSelection: true,
            directoryURL: directoryURL,
            allowedContentTypes: allowedContentTypes
        )
        showOpenDialog(title: title, message: message, options: options, completion: completion)
    }

    /// Convenience wrapper for a single folder selection panel.
    ///
    /// - Parameters mirror `showOpenDialog` but allow only one directory.
    public func showFolderDialog(
        title: String = "Select Folder",
        message: String? = nil,
        directoryURL: URL? = nil,
        completion: (@MainActor @Sendable (Result<OpenDialogResult, DialogError>) -> Void)? = nil
    ) {
        logger.debug("[showFolderDialog] hasMessage: \(message != nil, privacy: .public), hasDirectory: \(directoryURL != nil, privacy: .public), completion: \(completion != nil, privacy: .public)")
        let options = OpenDialogOptions(
            canChooseFiles: false,
            canChooseDirectories: true,
            allowsMultipleSelection: false,
            directoryURL: directoryURL
        )
        showOpenDialog(title: title, message: message, options: options, completion: completion)
    }

    /// Convenience wrapper for a multi folder selection panel.
    ///
    /// - Parameters mirror `showOpenDialog` but allow multiple directories.
    public func showMultiFolderDialog(
        title: String = "Select Folders",
        message: String? = nil,
        directoryURL: URL? = nil,
        completion: (@MainActor @Sendable (Result<OpenDialogResult, DialogError>) -> Void)? = nil
    ) {
        logger.debug("[showMultiFolderDialog] hasMessage: \(message != nil, privacy: .public), hasDirectory: \(directoryURL != nil, privacy: .public), completion: \(completion != nil, privacy: .public)")
        let options = OpenDialogOptions(
            canChooseFiles: false,
            canChooseDirectories: true,
            allowsMultipleSelection: true,
            directoryURL: directoryURL
        )
        showOpenDialog(title: title, message: message, options: options, completion: completion)
    }

    /// Presents a save panel (`NSSavePanel`).
    ///
    /// The panel waits in the library's presentation queue and is application-modal. An empty
    /// `title` fails with ``DialogError/invalidConfiguration(_:)`` before anything is shown (since
    /// 2.0.0, as the other panels).
    ///
    /// - Parameters:
    ///   - title: Window title of the save panel.
    ///   - message: Descriptive message shown inside the panel.
    ///   - nameFieldStringValue: Default file name (user may change).
    ///   - allowedContentTypes: Filename extensions used to build UTType filters.
    ///   - directoryURL: Initial directory (optional).
    ///   - completion: Returns `SaveDialogResult` or `DialogError`, once.
    public func showSaveFileDialog(
        title: String = "Save File",
        message: String? = nil,
        nameFieldStringValue: String? = nil,
        allowedContentTypes: [String]? = nil,
        directoryURL: URL? = nil,
        completion: (@MainActor @Sendable (Result<SaveDialogResult, DialogError>) -> Void)? = nil
    ) {
        logger.debug("[showSaveFileDialog] hasMessage: \(message != nil, privacy: .public), hasName: \(nameFieldStringValue != nil, privacy: .public), types: \(allowedContentTypes?.count ?? 0, privacy: .public), hasDirectory: \(directoryURL != nil, privacy: .public), completion: \(completion != nil, privacy: .public)")
        let request = DialogRequest.savePanel(title: title, message: message, nameFieldStringValue: nameFieldStringValue,
                                              allowedContentTypes: allowedContentTypes, directoryURL: directoryURL)
        present(request, presenter: .applicationModal, box: RequestBox(), accessoryView: nil) { result in
            completion?(result.map { answer in
                guard case .savePanel(let path?) = answer else {
                    return SaveDialogResult(filePath: "", fileCount: 0, directoryURL: "", isCancelled: true, isSuccess: true)
                }
                return SaveDialogResult(filePath: path, fileCount: 1,
                                        directoryURL: (path as NSString).deletingLastPathComponent,
                                        isCancelled: false, isSuccess: true)
            })
        }
    }
}
