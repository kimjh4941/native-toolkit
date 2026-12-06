//
//  DialogModels.swift
//  MacLibrary
//

import Foundation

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
}

/// Result returned after a dialog (alert) is dismissed.
///
/// The `buttonIndex` maps directly to `DialogOptions.buttons`. The help button does not complete
/// the request: it is reported through `DialogOptions.onHelp` while the alert stays open.
public struct DialogResult: Sendable {
    /// Index of the pressed button (0-based).
    public let buttonIndex: Int
    /// Title of the pressed button (convenience mirror of `buttons[index].title`).
    public let buttonTitle: String
    /// Whether the suppression checkbox is in the ON state.
    public let suppressionButtonState: Bool
    /// Always `false` since 2.0.0: the help button no longer completes the request.
    @available(*, deprecated, message: "Always false. The help button is reported through DialogOptions.onHelp and does not complete the request.")
    public let helpButtonPressed: Bool = false
    /// Indicates logical success (currently always `true` for a completed alert dismissal).
    public let isSuccess: Bool
    
    /// Creates a result.
    ///
    /// - Note: `helpButtonPressed` is ignored since 2.0.0; ``helpButtonPressed`` is always `false`.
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
        // `helpButtonPressed` is ignored: the property is always `false` (2.0.0).
        self.isSuccess = isSuccess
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
}
