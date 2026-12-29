//
//  OpenPanelPresenterTests.swift
//  MacLibraryTests
//

import AppKit
import Testing
import UniformTypeIdentifiers
@testable import MacLibrary

/// The open panel keeps the caller's choice of files and directories, whatever the types are.
/// The panels are set up but never shown.
@MainActor
struct OpenPanelPresenterTests {

    /// Changes `canChooseFiles` and `canChooseDirectories` as AppKit does in an app built with the macOS 27 SDK
    /// (`NSOpenPanel.h` of that SDK), so that a wrong order is found on every macOS.
    private final class MacOS27Panel: NSOpenPanel {
        override var allowedContentTypes: [UTType] {
            didSet { followTypes() }
        }

        override var treatsFilePackagesAsDirectories: Bool {
            didSet { followTypes() }
        }

        private func followTypes() {
            guard !allowedContentTypes.isEmpty else { return }
            let packages = allowedContentTypes.contains { $0.conforms(to: .package) }
            canChooseFiles = allowedContentTypes.contains { !$0.conforms(to: .directory) }
                || (packages && !treatsFilePackagesAsDirectories)
            canChooseDirectories = allowedContentTypes.contains { $0.conforms(to: .directory) }
                || (packages && treatsFilePackagesAsDirectories)
        }
    }

    private func options(files: Bool, directories: Bool, packagesAsDirectories: Bool, types: [String]?) -> OpenDialogOptions {
        OpenDialogOptions(canChooseFiles: files, canChooseDirectories: directories,
                          treatsFilePackagesAsDirectories: packagesAsDirectories, allowedContentTypes: types)
    }

    /// The stand-in must change the two values, or the test below proves nothing.
    @Test func theStandInFollowsTheTypes() {
        let panel = MacOS27Panel()
        panel.canChooseFiles = false
        panel.canChooseDirectories = true
        panel.allowedContentTypes = [.png]
        #expect(panel.canChooseFiles)
        #expect(!panel.canChooseDirectories)
    }

    @Test(arguments: [(true, false), (false, true), (true, true)], [nil, ["png"], ["app"], ["png", "app"]] as [[String]?])
    func theChoiceIsKept(choice: (files: Bool, directories: Bool), types: [String]?) {
        for packagesAsDirectories in [false, true] {
            let options = options(files: choice.files, directories: choice.directories,
                                  packagesAsDirectories: packagesAsDirectories, types: types)
            for panel in [NSOpenPanel(), MacOS27Panel()] {
                _ = OpenPanelPresenter(title: "Open", message: nil, options: options, panel: panel)
                #expect(panel.canChooseFiles == choice.files)
                #expect(panel.canChooseDirectories == choice.directories)
                #expect(panel.treatsFilePackagesAsDirectories == packagesAsDirectories)
                #expect(panel.allowedContentTypes.count == types?.count ?? 0)
            }
        }
    }
}
