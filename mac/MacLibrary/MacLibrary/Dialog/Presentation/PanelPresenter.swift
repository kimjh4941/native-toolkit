//
//  PanelPresenter.swift
//  MacLibrary
//

import AppKit
import os
import UniformTypeIdentifiers

private let openLogger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "OpenPanelPresenter")
private let saveLogger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "SavePanelPresenter")

/// Builds the `NSOpenPanel` of a request and runs it (moved from `MacDialogManager.executeOpenDialog`).
@MainActor
final class OpenPanelPresenter: DialogModalSession {
    private let panel: NSOpenPanel

    /// - Parameter panel: The panel to set up. Only the tests pass one.
    init(title: String, message: String?, options: OpenDialogOptions, panel: NSOpenPanel = NSOpenPanel()) {
        openLogger.debug("[init] hasMessage: \(message != nil, privacy: .public), files: \(options.canChooseFiles, privacy: .public), directories: \(options.canChooseDirectories, privacy: .public), multiple: \(options.allowsMultipleSelection, privacy: .public), types: \(options.allowedContentTypes?.count ?? 0, privacy: .public), hasDirectory: \(options.directoryURL != nil, privacy: .public)")
        panel.title = title
        if let message {
            panel.message = message
        }
        panel.allowsMultipleSelection = options.allowsMultipleSelection
        panel.showsHiddenFiles = options.showsHiddenFiles
        panel.canCreateDirectories = options.canCreateDirectories
        panel.canSelectHiddenExtension = options.canSelectHiddenExtension
        panel.treatsFilePackagesAsDirectories = options.treatsFilePackagesAsDirectories
        panel.allowsOtherFileTypes = options.allowsOtherFileTypes
        if let nameFieldStringValue = options.nameFieldStringValue {
            panel.nameFieldStringValue = nameFieldStringValue
        }
        panel.prompt = options.prompt
        panel.resolvesAliases = options.resolvesAliases
        panel.isExtensionHidden = options.isExtensionHidden
        if let types = contentTypes(options.allowedContentTypes) {
            panel.allowedContentTypes = types
        }
        // After `allowedContentTypes` and `treatsFilePackagesAsDirectories`: in an app built with the macOS 27 SDK,
        // AppKit changes these two when one of those is set.
        panel.canChooseFiles = options.canChooseFiles
        panel.canChooseDirectories = options.canChooseDirectories
        if let directoryURL = options.directoryURL {
            panel.directoryURL = directoryURL
        }
        self.panel = panel
    }

    var window: AnyObject { panel }

    func run() -> DialogResponseResult {
        openLogger.debug("[run]")
        let response = panel.runModal()
        return DialogResponseMapper.openPanel(response: response.rawValue,
                                              paths: { panel.urls.map(\.path) },
                                              directory: { panel.directoryURL?.path ?? "" })
    }
}

/// Builds the `NSSavePanel` of a request and runs it (moved from `MacDialogManager.executeSaveDialog`).
@MainActor
final class SavePanelPresenter: DialogModalSession {
    private let panel: NSSavePanel

    init(title: String, message: String?, nameFieldStringValue: String?, allowedContentTypes: [String]?,
         directoryURL: URL?) {
        saveLogger.debug("[init] hasMessage: \(message != nil, privacy: .public), hasName: \(nameFieldStringValue != nil, privacy: .public), types: \(allowedContentTypes?.count ?? 0, privacy: .public), hasDirectory: \(directoryURL != nil, privacy: .public)")
        let panel = NSSavePanel()
        panel.title = title
        if let message {
            panel.message = message
        }
        if let nameFieldStringValue {
            panel.nameFieldStringValue = nameFieldStringValue
        }
        panel.canCreateDirectories = true
        panel.isExtensionHidden = false
        if let types = contentTypes(allowedContentTypes) {
            panel.allowedContentTypes = types
        }
        panel.allowsOtherFileTypes = true
        if let directoryURL {
            panel.directoryURL = directoryURL
        }
        self.panel = panel
    }

    var window: AnyObject { panel }

    func run() -> DialogResponseResult {
        saveLogger.debug("[run]")
        let response = panel.runModal()
        return DialogResponseMapper.savePanel(response: response.rawValue, path: { panel.url?.path })
    }
}

/// The `UTType`s of filename extensions, or `nil` when none is given or none is known (then the
/// panel is not filtered, as before 2.0.0).
private func contentTypes(_ extensions: [String]?) -> [UTType]? {
    guard let extensions, !extensions.isEmpty else { return nil }
    let types = extensions.compactMap { UTType(filenameExtension: $0) }
    return types.isEmpty ? nil : types
}
