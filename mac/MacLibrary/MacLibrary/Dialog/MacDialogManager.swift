//
//  MacDialogManager.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2025/04/20.
//
import AppKit
import UniformTypeIdentifiers

/// Errors that can occur while configuring or presenting dialogs.
///
/// - Important: All errors are surfaced via the `Result` returned in completion handlers.
/// Use the `localizedDescription` for a developer‑friendly message. Do **not** show
/// these raw messages directly to end users unless you provide localization.
public enum DialogError: Error {
    case noButtons
    case invalidConfiguration(String)
    case executionFailed(String)
    
    /// Human readable description for debugging.
    public var localizedDescription: String {
        switch self {
        case .noButtons:
            return "No buttons specified for dialog"
        case .invalidConfiguration(let message):
            return "Invalid dialog configuration: \(message)"
        case .executionFailed(let message):
            return "Dialog execution failed: \(message)"
        }
    }
}

/// Represents a single alert action button that can optionally be the default action
/// or expose a custom key equivalent.
///
/// - Parameters:
///   - title: Visible text shown on the button.
///   - isDefault: Marks the button as the default action (Return key) when `true`.
///   - keyEquivalent: Optional single-character shortcut. Defaults to Return for default buttons.
public struct DialogButton: Sendable {
    /// Visible title text.
    public let title: String
    /// Indicates that this button should act as the default (Return key binding if no custom key).
    public let isDefault: Bool
    /// Custom key equivalent (single character). If `nil` and `isDefault == true`, Return is used.
    public let keyEquivalent: String?
    
    public init(title: String, isDefault: Bool = false, keyEquivalent: String? = nil) {
        self.title = title
        self.isDefault = isDefault
        self.keyEquivalent = keyEquivalent
    }
    
    var description: String {
        return "DialogButton(title: \(title), isDefault: \(isDefault), keyEquivalent: \(String(describing: keyEquivalent)))"
    }
}

/// Container describing how an `NSAlert` should be rendered, including button ordering,
/// optional suppression checkbox, and an icon/accessory view.
///
/// - Important: The order of `buttons` determines `DialogResult.buttonIndex`.
public struct DialogOptions: Sendable {
    /// The visual style of the alert (`informational`, `warning`, `critical`).
    public var alertStyle: NSAlert.Style
    /// Buttons displayed in the alert (in the provided order).
    public var buttons: [DialogButton]
    /// Whether the help button is shown.
    public var showsHelp: Bool
    /// Whether a suppression checkbox ("Do not show again") is shown.
    public var showsSuppressionButton: Bool
    /// Custom title for the suppression checkbox.
    public var suppressionButtonTitle: String?
    /// Optional icon (overrides the default app icon).
    public var icon: IconConfiguration?
    /// Optional accessory view embedded below the message text.
    public var accessoryView: NSView?
    
    public init(
        alertStyle: NSAlert.Style,
        buttons: [DialogButton],
        showsHelp: Bool = false,
        showsSuppressionButton: Bool = false,
        suppressionButtonTitle: String? = nil,
        icon: IconConfiguration? = nil,
        accessoryView: NSView? = nil
    ) {
        self.alertStyle = alertStyle
        self.buttons = buttons
        self.showsHelp = showsHelp
        self.showsSuppressionButton = showsSuppressionButton
        self.suppressionButtonTitle = suppressionButtonTitle
        self.icon = icon
        self.accessoryView = accessoryView
    }
    
    var description: String {
        return "DialogOptions(alertStyle: \(alertStyle), buttons: \(buttons), showsHelp: \(showsHelp), showsSuppressionButton: \(showsSuppressionButton), suppressionButtonTitle: \(String(describing: suppressionButtonTitle)), icon: \(String(describing: icon)), accessoryView: \(String(describing: accessoryView)))"
    }
}

/// Result returned after a dialog (alert) is dismissed.
///
/// The `buttonIndex` maps directly to `DialogOptions.buttons`. When the help button is
/// tapped, `helpButtonPressed` is flagged while the dialog remains visible until the
/// user selects a regular button.
public struct DialogResult: Sendable {
    /// Index of the pressed button (0-based).
    public let buttonIndex: Int
    /// Title of the pressed button (convenience mirror of `buttons[index].title`).
    public let buttonTitle: String
    /// Whether the suppression checkbox is in the ON state.
    public let suppressionButtonState: Bool
    /// `true` if the help button was pressed.
    public let helpButtonPressed: Bool
    /// Indicates logical success (currently always `true` for a completed alert dismissal).
    public let isSuccess: Bool
    
    public init(
        buttonIndex: Int,
        buttonTitle: String,
        suppressionButtonState: Bool,
        helpButtonPressed: Bool,
        isSuccess: Bool
    ) {
        self.buttonIndex = buttonIndex
        self.buttonTitle = buttonTitle
        self.suppressionButtonState = suppressionButtonState
        self.helpButtonPressed = helpButtonPressed
        self.isSuccess = isSuccess
    }
    
    var description: String {
        return "DialogResult(buttonIndex: \(buttonIndex), buttonTitle: \(buttonTitle), suppressionButtonState: \(suppressionButtonState), helpButtonPressed: \(helpButtonPressed), isSuccess: \(isSuccess))"
    }
}

/// Configuration options for an open panel (file / folder picker).
///
/// Combine flags to allow files, directories, single or multiple selection.
/// `allowedContentTypes` should contain filename extensions (no leading dot).
public struct OpenDialogOptions: Sendable {
    /// Allow picking regular files.
    public var canChooseFiles: Bool
    /// Allow picking directories.
    public var canChooseDirectories: Bool
    /// Allow selecting more than one item.
    public var allowsMultipleSelection: Bool
    /// Show hidden files (dotfiles) in the panel.
    public var showsHiddenFiles: Bool
    /// Allow user to create new directories from the panel.
    public var canCreateDirectories: Bool
    /// Allow selection of hidden extensions.
    public var canSelectHiddenExtension: Bool
    /// Treat package bundles (e.g. .app) as directories.
    public var treatsFilePackagesAsDirectories: Bool
    /// Allow other file types outside the allowed list.
    public var allowsOtherFileTypes: Bool
    /// Initial directory.
    public var directoryURL: URL?
    /// Pre-filled value in the name field (when relevant).
    public var nameFieldStringValue: String?
    /// The confirmation button label (e.g. "Choose").
    public var prompt: String
    /// Whether aliases are resolved automatically.
    public var resolvesAliases: Bool
    /// Whether to hide the file extension in the name field.
    public var isExtensionHidden: Bool
    /// List of filename extensions (no leading dot) used to build UTTypes for filtering.
    public var allowedContentTypes: [String]?
    
    public init(
        canChooseFiles: Bool = true,
        canChooseDirectories: Bool = false,
        allowsMultipleSelection: Bool = false,
        showsHiddenFiles: Bool = false,
        canCreateDirectories: Bool = false,
        canSelectHiddenExtension: Bool = false,
        treatsFilePackagesAsDirectories: Bool = false,
        allowsOtherFileTypes: Bool = false,
        directoryURL: URL? = nil,
        nameFieldStringValue: String? = nil,
        prompt: String = "Choose",
        resolvesAliases: Bool = true,
        isExtensionHidden: Bool = false,
        allowedContentTypes: [String]? = nil
    ) {
        self.canChooseFiles = canChooseFiles
        self.canChooseDirectories = canChooseDirectories
        self.allowsMultipleSelection = allowsMultipleSelection
        self.showsHiddenFiles = showsHiddenFiles
        self.canCreateDirectories = canCreateDirectories
        self.canSelectHiddenExtension = canSelectHiddenExtension
        self.treatsFilePackagesAsDirectories = treatsFilePackagesAsDirectories
        self.allowsOtherFileTypes = allowsOtherFileTypes
        self.directoryURL = directoryURL
        self.nameFieldStringValue = nameFieldStringValue
        self.prompt = prompt
        self.resolvesAliases = resolvesAliases
        self.isExtensionHidden = isExtensionHidden
        self.allowedContentTypes = allowedContentTypes
    }
    
    var description: String {
        return "OpenDialogOptions(canChooseFiles: \(canChooseFiles), canChooseDirectories: \(canChooseDirectories), allowsMultipleSelection: \(allowsMultipleSelection), showsHiddenFiles: \(showsHiddenFiles), canCreateDirectories: \(canCreateDirectories), canSelectHiddenExtension: \(canSelectHiddenExtension), treatsFilePackagesAsDirectories: \(treatsFilePackagesAsDirectories), allowsOtherFileTypes: \(allowsOtherFileTypes), directoryURL: \(String(describing: directoryURL)), nameFieldStringValue: \(String(describing: nameFieldStringValue)), prompt: \(prompt), resolvesAliases: \(resolvesAliases), isExtensionHidden: \(isExtensionHidden), allowedContentTypes: \(String(describing: allowedContentTypes)))"
    }
}

/// Result from an open dialog (files and/or folders).
///
/// - Note: When the user cancels the panel, `filePaths` is empty and `isCancelled == true`.
public struct OpenDialogResult: Sendable {
    /// Absolute paths of selected items.
    public let filePaths: [String]
    /// Number of selected items.
    public let fileCount: Int
    /// Final directory presented by the panel (may differ from initial directory if user navigated).
    public let directoryURL: String
    /// Indicates user cancelled the panel.
    public let isCancelled: Bool
    /// Indicates logical success (panel closed normally).
    public let isSuccess: Bool
    
    public init(
        filePaths: [String],
        fileCount: Int,
        directoryURL: String,
        isCancelled: Bool,
        isSuccess: Bool
    ) {
        self.filePaths = filePaths
        self.fileCount = fileCount
        self.directoryURL = directoryURL
        self.isCancelled = isCancelled
        self.isSuccess = isSuccess
    }
    
    var description: String {
        return "OpenDialogResult(filePaths: \(filePaths), fileCount: \(fileCount), directoryURL: \(directoryURL), isCancelled: \(isCancelled), isSuccess: \(isSuccess))"
    }
}

/// Result returned from a save panel.
///
/// A save dialog always returns at most one path. `fileCount` is provided for API
/// symmetry with `OpenDialogResult`.
public struct SaveDialogResult: Sendable {
    /// Absolute path chosen by the user (empty if cancelled).
    public let filePath: String
    /// File count (1 for success, 0 if cancelled).
    public let fileCount: Int
    /// Directory containing the saved item (empty if cancelled).
    public let directoryURL: String
    /// `true` if the user cancelled the panel.
    public let isCancelled: Bool
    /// Logical success (panel concluded; does not imply file creation was performed on disk).
    public let isSuccess: Bool
    
    public init(
        filePath: String,
        fileCount: Int,
        directoryURL: String,
        isCancelled: Bool,
        isSuccess: Bool
    ) {
        self.filePath = filePath
        self.fileCount = fileCount
        self.directoryURL = directoryURL
        self.isCancelled = isCancelled
        self.isSuccess = isSuccess
    }
    
    var description: String {
        return "SaveDialogResult(filePath: \(filePath), fileCount: \(fileCount), directoryURL: \(directoryURL), isCancelled: \(isCancelled), isSuccess: \(isSuccess))"
    }
}

/// Central manager providing convenience APIs to present alerts, open panels and save panels.
///
/// - Thread Safety: The `show*` methods can be called from any thread. All UI presentation is
///   marshalled onto the main thread with `DispatchQueue.main.async`, where the alert or panel runs
///   `runModal()` (application-modal). While it is open, other work queued on the main queue and on
///   the main actor waits until it closes (measured in stage 1a-6 of the macOS C ABI topic,
///   `artifact/topics/macos-c-abi/results/2026-11-22-macos-c-abi-stage0a-working-notes.md`,
///   chapter 2).
/// - Completion: Called on the main thread, always asynchronously. The final result (the button
///   that closed the alert, the panel's selection or cancellation, or an error) is delivered once.
///   A configuration error found before presentation (empty title, no buttons, more than one
///   default button, an invalid icon) is also delivered on the main queue, never on the calling
///   thread. The completion type is `@MainActor @Sendable`: the closure may be created on any
///   thread and runs on the main actor.
/// - Important: With `showsHelp`, each press of the help button is currently delivered to the same
///   completion (with `helpButtonPressed == true`) before the final result, so that completion can
///   be called more than once. Separating the help button into an event is planned for 2.0.0.
/// - Usage: Call the relevant `show*` method with a completion closure to receive a typed `Result`.
public final class MacDialogManager: NSObject, Sendable {
    /// Internal tag for logging.
    private let TAG = "MacDialogManager"
    
    /// Shared singleton instance.
    public static let shared = MacDialogManager()
        
    /// The completion of the alert that is open with a help button. Only touched on the main actor
    /// (set where the alert is presented, read by `alertShowHelp(_:)`).
    @MainActor
    private var helpButtonHandler: (@MainActor @Sendable (Result<DialogResult, DialogError>) -> Void)?
    
    private override init() {
        Log.d(TAG, "init")
        super.init()
    }

    /// Presents an `NSAlert` using the provided options.
    ///
    /// - Parameters:
    ///   - title: Main alert title.
    ///   - message: Informative text displayed under the title.
    ///   - options: Configuration controlling style, buttons, checkbox, and icon.
    ///   - completion: Completion handler returning a `DialogResult` or `DialogError`.
    public func showDialog(
        title: String,
        message: String? = nil,
        options: DialogOptions,
        completion: (@MainActor @Sendable (Result<DialogResult, DialogError>) -> Void)? = nil
    ) {
        Log.d(TAG, "showDialog called with title: \(title), message: \(String(describing: message)), options: \(options), completion: \(String(describing: completion))")
        guard !title.isEmpty else {
            Log.e(TAG, "Empty title provided")
            DispatchQueue.main.async {
                completion?(.failure(.invalidConfiguration("Title cannot be null or empty.")))
            }
            return
        }
        
        if let error = validateDialogOptions(options: options) {
            DispatchQueue.main.async {
                completion?(.failure(error))
            }
            return
        }
        
        DispatchQueue.main.async { [weak self] in
            guard let self = self else {
                completion?(.failure(.executionFailed("MacDialogManager instance deallocated")))
                return
            }
            
            do {
                helpButtonHandler = completion
                let result = try self.executeDialog(title: title, message: message, options: options)
                completion?(.success(result))
            } catch let error as DialogError {
                Log.e(self.TAG, "Dialog execution failed: \(error.localizedDescription)")
                completion?(.failure(error))
            } catch {
                Log.e(self.TAG, "Unexpected error: \(error)")
                completion?(.failure(.executionFailed(error.localizedDescription)))
            }
        }
    }
    
    /// Presents an open panel (`NSOpenPanel`) with the supplied configuration.
    ///
    /// - Parameters:
    ///   - title: Window title shown in the sheet/dialog.
    ///   - message: Helper text displayed beneath the title.
    ///   - options: `OpenDialogOptions` controlling selection behavior and filtering.
    ///   - completion: Returns `OpenDialogResult` or `DialogError` via `Result`.
    public func showOpenDialog(
        title: String,
        message: String? = nil,
        options: OpenDialogOptions = OpenDialogOptions(),
        completion: (@MainActor @Sendable (Result<OpenDialogResult, DialogError>) -> Void)? = nil
    ) {
        Log.d(TAG, "showOpenDialog called with title: \(title), message: \(String(describing: message)), options: \(options), completion: \(String(describing: completion))")
        
        guard !title.isEmpty else {
            Log.e(TAG, "Empty title provided")
            DispatchQueue.main.async {
                completion?(.failure(.invalidConfiguration("title cannot be empty")))
            }
            return
        }

        DispatchQueue.main.async { [weak self] in
            guard let self = self else {
                completion?(.failure(.executionFailed("MacDialogManager instance deallocated")))
                return
            }

            do {
                let result = try self.executeOpenDialog(title: title, message: message, options: options)
                completion?(.success(result))
            } catch let error as DialogError {
                Log.e(self.TAG, "Open dialog execution failed: \(error.localizedDescription)")
                completion?(.failure(error))
            } catch {
                Log.e(self.TAG, "Unexpected error: \(error)")
                completion?(.failure(.executionFailed(error.localizedDescription)))
            }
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
        Log.d(TAG, "showFileDialog called with title: \(title), message: \(String(describing: message)), allowedContentTypes: \(String(describing: allowedContentTypes)), directoryURL: \(String(describing: directoryURL)), completion: \(String(describing: completion))")
        
        let options = OpenDialogOptions(
            canChooseFiles: true,
            canChooseDirectories: false,
            allowsMultipleSelection: false,
            directoryURL: directoryURL,
            allowedContentTypes: allowedContentTypes
        )
        
        showOpenDialog(
            title: title,
            message: message,
            options: options,
            completion: completion
        )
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
        Log.d(TAG, "showMultiFileDialog called with title: \(title), message: \(String(describing: message)), allowedContentTypes: \(String(describing: allowedContentTypes)), directoryURL: \(String(describing: directoryURL)), completion: \(String(describing: completion))")
        
        let options = OpenDialogOptions(
            canChooseFiles: true,
            canChooseDirectories: false,
            allowsMultipleSelection: true,
            directoryURL: directoryURL,
            allowedContentTypes: allowedContentTypes
        )
        
        showOpenDialog(
            title: title,
            message: message,
            options: options,
            completion: completion
        )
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
        Log.d(TAG, "showFolderDialog called with title: \(title), message: \(String(describing: message)), directoryURL: \(String(describing: directoryURL)), completion: \(String(describing: completion))")
        
        let options = OpenDialogOptions(
            canChooseFiles: false,
            canChooseDirectories: true,
            allowsMultipleSelection: false,
            directoryURL: directoryURL
        )
        
        showOpenDialog(
            title: title,
            message: message,
            options: options,
            completion: completion
        )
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
        Log.d(TAG, "showMultiFolderDialog called with title: \(title), message: \(String(describing: message)), directoryURL: \(String(describing: directoryURL)), completion: \(String(describing: completion))")
        
        let options = OpenDialogOptions(
            canChooseFiles: false,
            canChooseDirectories: true,
            allowsMultipleSelection: true,
            directoryURL: directoryURL
        )
        
        showOpenDialog(
            title: title,
            message: message,
            options: options,
            completion: completion
        )
    }
    
    /// Presents a save panel (`NSSavePanel`).
    ///
    /// - Parameters:
    ///   - title: Window title of the save panel.
    ///   - message: Descriptive message shown inside the panel.
    ///   - nameFieldStringValue: Default file name (user may change).
    ///   - allowedContentTypes: Filename extensions used to build UTType filters.
    ///   - directoryURL: Initial directory (optional).
    ///   - completion: Returns `SaveDialogResult` or `DialogError`.
    public func showSaveFileDialog(
        title: String = "Save File",
        message: String? = nil,
        nameFieldStringValue: String? = nil,
        allowedContentTypes: [String]? = nil,
        directoryURL: URL? = nil,
        completion: (@MainActor @Sendable (Result<SaveDialogResult, DialogError>) -> Void)? = nil
    ) {
        Log.d(TAG, "showSaveFileDialog called with title: \(title), message: \(String(describing: message)), nameFieldStringValue: \(String(describing: nameFieldStringValue)), allowedContentTypes: \(String(describing: allowedContentTypes)), directoryURL: \(String(describing: directoryURL)), completion: \(String(describing: completion))")
        
        DispatchQueue.main.async { [weak self] in
            guard let self = self else {
                completion?(.failure(.executionFailed("MacDialogManager instance deallocated")))
                return
            }
            
            do {
                let result = try self.executeSaveDialog(
                    title: title,
                    message: message,
                    nameFieldStringValue: nameFieldStringValue,
                    allowedContentTypes: allowedContentTypes,
                    directoryURL: directoryURL
                )
                completion?(.success(result))
            } catch let error as DialogError {
                Log.e(self.TAG, "Save dialog execution failed: \(error.localizedDescription)")
                completion?(.failure(error))
            } catch {
                Log.e(self.TAG, "Unexpected error: \(error)")
                completion?(.failure(.executionFailed(error.localizedDescription)))
            }
        }
    }
    
    @MainActor
    private func executeSaveDialog(
        title: String,
        message: String? = nil,
        nameFieldStringValue: String? = nil,
        allowedContentTypes: [String]? = nil,
        directoryURL: URL? = nil
    ) throws -> SaveDialogResult {
        Log.d(TAG, "[executeSaveDialog] title: \(title), message: \(String(describing: message)), nameFieldStringValue: \(String(describing: nameFieldStringValue)), allowedContentTypes: \(String(describing: allowedContentTypes)), directoryURL: \(String(describing: directoryURL))")
        let savePanel = NSSavePanel()
        
        savePanel.title = title
        Log.d(TAG, "[executeSaveDialog] Configured save panel with title: \(String(describing: savePanel.title))")
        if let message = message {
            savePanel.message = message
            Log.d(TAG, "[executeSaveDialog] Configured save panel with message: \(String(describing: savePanel.message))")
        }
        if let nameFieldStringValue = nameFieldStringValue {
            savePanel.nameFieldStringValue = nameFieldStringValue
            Log.d(TAG, "[executeSaveDialog] Configured save panel with nameFieldStringValue: \(String(describing: savePanel.nameFieldStringValue))")
        }
        savePanel.canCreateDirectories = true
        Log.d(TAG, "[executeSaveDialog] Configured save panel canCreateDirectories: \(String(describing: savePanel.canCreateDirectories))")
        savePanel.isExtensionHidden = false
        Log.d(TAG, "[executeSaveDialog] Configured save panel isExtensionHidden: \(String(describing: savePanel.isExtensionHidden))")
        
        if let allowedContentTypes = allowedContentTypes, !allowedContentTypes.isEmpty {
            let utTypes = allowedContentTypes.compactMap { UTType(filenameExtension: $0) }
            if !utTypes.isEmpty {
                savePanel.allowedContentTypes = utTypes
                Log.d(TAG, "[executeSaveDialog] Configured save panel allowedContentTypes: \(String(describing: savePanel.allowedContentTypes))")
            }
        }
        savePanel.allowsOtherFileTypes = true;
        Log.d(TAG, "[executeSaveDialog] Configured save panel allowsOtherFileTypes: \(String(describing: savePanel.allowsOtherFileTypes))")
        
        if let directoryURL = directoryURL {
            savePanel.directoryURL = directoryURL
            Log.d(TAG, "[executeSaveDialog] Configured save panel directoryURL: \(String(describing: savePanel.directoryURL))")
        }
        
        let response = savePanel.runModal()
        
        if response == .OK {
            guard let url = savePanel.url else {
                throw DialogError.executionFailed("Save panel returned OK but no URL")
            }
            
            let result = SaveDialogResult(
                filePath: url.path,
                fileCount: 1,
                directoryURL: url.deletingLastPathComponent().path,
                isCancelled: false,
                isSuccess: true
            )
            
            Log.d(TAG, "Save dialog completed: \(url.path)")
            return result
        } else {
            let result = SaveDialogResult(
                filePath: "",
                fileCount: 0,
                directoryURL: "",
                isCancelled: true,
                isSuccess: true
            )
            
            Log.d(TAG, "Save dialog cancelled")
            return result
        }
    }
    
    @MainActor
    private func executeDialog(
        title: String,
        message: String? = nil,
        options: DialogOptions
    ) throws -> DialogResult {
        Log.d(TAG, "[executeDialog] title: \(title), message: \(String(describing: message)), options: \(options)")
        let alert = NSAlert()
        
        alert.messageText = title
        Log.d(TAG, "[executeDialog] Configured alert with title: \(String(describing: alert.messageText))")
        if let message = message {
            alert.informativeText = message
            Log.d(TAG, "[executeDialog] Configured alert with message: \(String(describing: alert.informativeText))")
        }
        alert.alertStyle = options.alertStyle
        Log.d(TAG, "[executeDialog] Configured alert with style: \(String(describing: alert.alertStyle))")
        alert.showsHelp = options.showsHelp
        Log.d(TAG, "[executeDialog] Configured alert showsHelp: \(String(describing: alert.showsHelp))")
        alert.showsSuppressionButton = options.showsSuppressionButton
        Log.d(TAG, "[executeDialog] Configured alert showsSuppressionButton: \(String(describing: alert.showsSuppressionButton))")
        
        if options.showsHelp {
            alert.delegate = self
            Log.d(TAG, "[executeDialog] Set alert delegate for help button handling")
        } else {
            alert.delegate = nil
            Log.d(TAG, "[executeDialog] No help button; alert delegate set to nil")
        }
        
        if let suppressionTitle = options.suppressionButtonTitle {
            alert.suppressionButton?.title = suppressionTitle
            Log.d(TAG, "[executeDialog] Configured alert suppression button title: \(String(describing: alert.suppressionButton?.title))")
        }
        
        if let icon = options.icon {
            alert.icon = {
                switch icon.createImage() {
                case .success(let image):
                    return image
                case .failure(_):
                    return nil
                }
            }()
            Log.d(TAG, "[executeDialog] Configured alert icon: \(String(describing: alert.icon))")
        }
        
        if let accessoryView = options.accessoryView {
            alert.accessoryView = accessoryView
            Log.d(TAG, "[executeDialog] Configured alert accessory view: \(String(describing: alert.accessoryView))")
        }
        
        for button in options.buttons {
            Log.d(TAG, "Adding button: \(button.title), isDefault: \(button.isDefault), keyEquivalent: \(button.keyEquivalent ?? "nil")")
            let alertButton = alert.addButton(withTitle: button.title)
            
            if button.isDefault {
                alertButton.keyEquivalent = "\r"
            } else if let keyEquivalent = button.keyEquivalent {
                alertButton.keyEquivalent = keyEquivalent
            }
            Log.d(TAG, "Button added with keyEquivalent: \(alertButton.keyEquivalent)")
        }
        
        let response = alert.runModal()
        let buttonIndex = getButtonIndex(from: response)
        
        guard buttonIndex >= 0 && buttonIndex < options.buttons.count else {
            throw DialogError.executionFailed("Invalid button response: \(response.rawValue)")
        }
        
        let buttonTitle = options.buttons[buttonIndex].title
        let suppressionButtonState = alert.suppressionButton?.state == .on
        
        let result = DialogResult(
            buttonIndex: buttonIndex,
            buttonTitle: buttonTitle,
            suppressionButtonState: suppressionButtonState,
            helpButtonPressed: false,
            isSuccess: true
        )
        Log.d(TAG, "Dialog completed: \(result)")
        return result
    }
    
    private func getButtonIndex(from response: NSApplication.ModalResponse) -> Int {
        switch response {
        case .alertFirstButtonReturn:
            return 0
        case .alertSecondButtonReturn:
            return 1
        case .alertThirdButtonReturn:
            return 2
        default:
            let baseValue = NSApplication.ModalResponse.alertFirstButtonReturn.rawValue
            let index = Int(response.rawValue) - Int(baseValue)
            return max(0, index)
        }
    }
    
    @MainActor
    private func executeOpenDialog(
        title: String,
        message: String? = nil,
        options: OpenDialogOptions
    ) throws -> OpenDialogResult {
        Log.d(TAG, "[executeOpenDialog] title: \(title), message: \(String(describing: message)), options: \(options)")
        let openPanel = NSOpenPanel()

        openPanel.title = title
        Log.d(TAG, "[executeOpenDialog] Configured open panel with title: \(String(describing: openPanel.title))")
        if let message = message {
            openPanel.message = message
            Log.d(TAG, "[executeOpenDialog] Configured open panel with message: \(String(describing: openPanel.message))")
        }
        openPanel.canChooseFiles = options.canChooseFiles
        Log.d(TAG, "[executeOpenDialog] Configured open panel canChooseFiles: \(openPanel.canChooseFiles)")
        openPanel.canChooseDirectories = options.canChooseDirectories
        Log.d(TAG, "[executeOpenDialog] Configured open panel canChooseDirectories: \(openPanel.canChooseDirectories)")
        openPanel.allowsMultipleSelection = options.allowsMultipleSelection
        Log.d(TAG, "[executeOpenDialog] Configured open panel allowsMultipleSelection: \(openPanel.allowsMultipleSelection)")
        openPanel.showsHiddenFiles = options.showsHiddenFiles
        Log.d(TAG, "[executeOpenDialog] Configured open panel showsHiddenFiles: \(openPanel.showsHiddenFiles)")
        openPanel.canCreateDirectories = options.canCreateDirectories
        Log.d(TAG, "[executeOpenDialog] Configured open panel canCreateDirectories: \(openPanel.canCreateDirectories)")
        openPanel.canSelectHiddenExtension = options.canSelectHiddenExtension
        Log.d(TAG, "[executeOpenDialog] Configured open panel canSelectHiddenExtension: \(openPanel.canSelectHiddenExtension)")
        openPanel.treatsFilePackagesAsDirectories = options.treatsFilePackagesAsDirectories
        Log.d(TAG, "[executeOpenDialog] Configured open panel treatsFilePackagesAsDirectories: \(openPanel.treatsFilePackagesAsDirectories)")
        openPanel.allowsOtherFileTypes = options.allowsOtherFileTypes
        Log.d(TAG, "[executeOpenDialog] Configured open panel allowsOtherFileTypes: \(openPanel.allowsOtherFileTypes)")
        if let nameFieldStringValue = options.nameFieldStringValue {
            openPanel.nameFieldStringValue = nameFieldStringValue
            Log.d(TAG, "[executeOpenDialog] Configured open panel nameFieldStringValue: \(openPanel.nameFieldStringValue)")
        }
        openPanel.prompt = options.prompt
        Log.d(TAG, "[executeOpenDialog] Configured open panel prompt: \(String(describing: openPanel.prompt))")
        openPanel.resolvesAliases = options.resolvesAliases
        Log.d(TAG, "[executeOpenDialog] Configured open panel resolvesAliases: \(openPanel.resolvesAliases)")
        openPanel.isExtensionHidden = options.isExtensionHidden
        Log.d(TAG, "[executeOpenDialog] Configured open panel isExtensionHidden: \(openPanel.isExtensionHidden)")
        
        if let allowedContentTypes = options.allowedContentTypes, !allowedContentTypes.isEmpty {
            let utTypes = allowedContentTypes.compactMap { UTType(filenameExtension: $0) }
            if !utTypes.isEmpty {
                openPanel.allowedContentTypes = utTypes
                Log.d(TAG, "[executeOpenDialog] Configured open panel allowedContentTypes: \(String(describing: openPanel.allowedContentTypes))")
            }
        }
        
        if let directoryURL = options.directoryURL {
            openPanel.directoryURL = directoryURL
            Log.d(TAG, "[executeOpenDialog] Configured open panel directoryURL: \(String(describing: openPanel.directoryURL))")
        }

        let response = openPanel.runModal()

        if response == .OK {
            let urls = openPanel.urls
            let filePaths = urls.map { $0.path }

            let result = OpenDialogResult(
                filePaths: filePaths,
                fileCount: filePaths.count,
                directoryURL: openPanel.directoryURL?.path ?? "",
                isCancelled: false,
                isSuccess: true
            )

            Log.d(TAG, "Open dialog completed: \(filePaths.count) files selected")
            return result
        } else {
            let result = OpenDialogResult(
                filePaths: [],
                fileCount: 0,
                directoryURL: "",
                isCancelled: true,
                isSuccess: true
            )

            Log.d(TAG, "Open dialog cancelled")
            return result
        }
    }

    /// Validates `DialogOptions` before showing a dialog. Returns the error to complete with, or `nil`.
    private func validateDialogOptions(options: DialogOptions) -> DialogError? {
        Log.d(TAG, "[validateDialogOptions] options: \(options)")
        guard !options.buttons.isEmpty else {
            Log.e(TAG, "No buttons provided for the dialog.")
            return .noButtons
        }
        
        // Ensure only one default button is specified
        let defaultButtonCount = options.buttons.filter { $0.isDefault }.count
        guard defaultButtonCount <= 1 else {
            Log.e(TAG, "Multiple default buttons provided for the dialog.")
            return .invalidConfiguration("Multiple default buttons provided for the dialog.")
        }
        
        // Validate icon configuration (if provided)
        if let iconConfig = options.icon {
            switch iconConfig.validateIconConfiguration() {
            case .success:
                break
            case .failure(let error):
                Log.e(TAG, error.localizedDescription)
                return error
            }
        }
        return nil
    }
}

extension MacDialogManager: NSAlertDelegate {
    // `alertShowHelp(_:)` is a main-actor requirement in the SDK (`NS_SWIFT_UI_ACTOR`), and the
    // witness is inferred main actor from it (the module interface declares it `@MainActor
    // @preconcurrency`, before and after stage 0e), so AppKit calls it on the main thread.
    // `assumeIsolated` stays as a run-time check of that: off the main thread it stops the process
    // instead of touching `helpButtonHandler` from another thread.
    public func alertShowHelp(_ alert: NSAlert) -> Bool {
        Log.d(TAG, "Help button pressed")
        MainActor.assumeIsolated {
            helpButtonHandler?(
                .success(
                    DialogResult(
                        buttonIndex: -1,
                        buttonTitle: "",
                        suppressionButtonState: alert.suppressionButton?.state == .on,
                        helpButtonPressed: true,
                        isSuccess: true
                    )
                )
            )
        }
        return true
    }
}
