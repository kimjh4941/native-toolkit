//
//  CApiOverlay.swift
//  MacLibraryCApiUITests
//
//  The check before every press (UI test design 5.0), ported from the sample's `SampleApp.swift`
//  (`ScreenWindow`, `OverlayVerdict`, `OverlayRule`, `OverlayCheck`) with the same rule and the same
//  system owners; only the error type and the place of the constants differ (`SystemLabels` is the
//  sample's). The fixture folder of the panels is the sample's `PanelFixture` (Panels.swift) in the
//  same way. Trusted Support file (--capi-ui review v1 B-1). TB-6 added the sample's labels of Notification
//  Center and `frontmostPID`, for `CApiNotificationCenter.swift`.
//

import AppKit
import XCTest
import Foundation

/// The system owners and names the check reads (the sample's `SystemLabels`, the same values).
enum CApiSystemLabels {
    static let notificationCenterBundleIdentifier = "com.apple.notificationcenterui"
    /// The view service that may own the open and save panels.
    static let openAndSavePanelServiceBundleIdentifier = "com.apple.appkit.xpc.openAndSavePanelService"
    /// The full-display windows in front of every app that take no click (the sample's 15.8.3 VM, stage 0c).
    static let passiveFullDisplayOwners: Set<String> = [
        "com.apple.dt.AutomationModeUI",
        notificationCenterBundleIdentifier,
        "com.apple.dock"
    ]
    /// The container of the banners in Notification Center's tree.
    static let notificationListIdentifier = "AXNotificationListItems"
    /// The panels' location pop-up, whose value is the folder shown now.
    static let wherePopup = "where popup"
    /// The panels' column view (the sample's `SystemLabels.columnView`).
    static let columnView = "ColumnView"
    static let openPanel = "open-panel"
    static let savePanel = "save-panel"
    static let okButton = "OKButton"
    static let cancelButton = "CancelButton"
    static let help = ["Help", "ヘルプ"]
    static let alertSuppressionCheckbox = "supression-checkbox"
    static func alertButtonIdentifier(_ number: Int) -> String { "action-button-\(number)" }

    // Notification Center (the sample's `SystemLabels`, the same values; TB-6).

    /// Separator of the parts of a banner's label (`<app>, <title>, <subtitle>, <body>`).
    static let notificationLabelSeparator = ", "
    /// The menu button a root shows on hover; it carries the text as its title (the label is empty).
    static let notificationOptions = ["Options", "オプション"]
    /// The start of the permission prompt's label (`“<app>” Notifications, ...`). en only, as the sample's.
    static func permissionPromptPrefixes(appName: String) -> [String] {
        ["\u{201C}\(appName)\u{201D} Notifications"]
    }
    /// The items of the permission prompt's menu. `’` is U+2019.
    static let permissionAllow = ["Allow", "許可"]
    static let permissionDontAllow = ["Don\u{2019}t Allow", "許可しない"]

    /// Copy of the share picker (macOS 26 only; the sample's `SystemLabels.copy`, TB-7).
    static let copy = ["Copy", "コピー"]
    /// The titles of the system's share services that a failure may name (the rest of a picker's labels are given by
    /// their length only: a suggested person or device is the user's).
    static let serviceTitles: Set<String> = [
        "Copy", "コピー", "Mail", "メール", "Messages", "メッセージ", "AirDrop", "Notes", "メモ", "Reminders", "リマインダー",
        "Freeform", "Add to Reading List", "リーディングリストに追加", "Photos", "写真", "Preview", "プレビュー",
        "Journal", "ジャーナル", "Edit Extensions…", "機能拡張を編集…", "More…", "その他…",
    ]
    /// The fixed identifiers a failure may name: the system's share services by AppKit's own names, and the copy
    /// service's (the rest of a picker's identifiers are given by their length only).
    static let serviceIdentifiers: Set<String> = Set([
        NSSharingService.Name.composeEmail, .composeMessage, .sendViaAirDrop, .addToSafariReadingList, .useAsDesktopPicture,
        .cloudSharing,
    ].map(\.rawValue) + ["com.apple.share.CopyToPasteboard", "com.apple.share.System.add-to-safari-reading-list"])
}

/// One on-screen window as the check reads it: owner, layer, alpha and bounds only.
struct ScreenWindow: Equatable {
    let pid: Int32
    let owner: String?
    let layer: Int
    let alpha: Double
    let bounds: CGRect
}

enum OverlayVerdict: Equatable {
    /// The frontmost window that takes the click at the point belongs to an allowed owner, and no Notification
    /// Center window in front of it overlaps the element.
    case clear
    /// A window of another owner takes the click.
    case blocked
    /// A Notification Center window covers the point or overlaps the element.
    case notificationCenter
    /// No window takes the click at the point.
    case noWindow
}

/// The pure rule of the check before a press (the sample's `OverlayRule`, unchanged).
enum OverlayRule {

    /// `CGWindowLevelForKey(.cursorWindow)`: the cursor and anything above it take no click.
    static let cursorLayer = 2_147_483_630

    static func isPassive(_ window: ScreenWindow, displays: [CGRect]) -> Bool {
        if window.alpha <= 0 { return true }
        if window.layer >= cursorLayer { return true }
        if let owner = window.owner, CApiSystemLabels.passiveFullDisplayOwners.contains(owner),
           displays.contains(window.bounds) {
            return true
        }
        return false
    }

    /// `windows` are front to back. `notificationAreas` are the frames of Notification Center's banner list.
    static func verdict(point: CGPoint, elementFrame: CGRect, windows: [ScreenWindow],
                        displays: [CGRect], allowedPIDs: Set<Int32>,
                        notificationAreas: [CGRect] = []) -> OverlayVerdict {
        let active = windows.filter { !isPassive($0, displays: displays) }
        guard let hitIndex = active.firstIndex(where: { $0.bounds.contains(point) }) else {
            return .noWindow
        }
        let hit = active[hitIndex]
        guard allowedPIDs.contains(hit.pid) else {
            return hit.owner == CApiSystemLabels.notificationCenterBundleIdentifier ? .notificationCenter : .blocked
        }
        let notificationInFront = active[..<hitIndex].contains {
            $0.owner == CApiSystemLabels.notificationCenterBundleIdentifier && $0.bounds.intersects(elementFrame)
        }
        if notificationInFront || notificationAreas.contains(where: { $0.contains(point) }) {
            return .notificationCenter
        }
        return .clear
    }
}

/// Reads the on-screen windows for `OverlayRule` (the sample's `OverlayCheck`). Read-only.
enum OverlayCheck {

    static func readWindows() throws -> [ScreenWindow] {
        guard let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID)
                as? [[String: Any]] else {
            throw CApiUITestError(.overlay, "the window list could not be read")
        }
        var owners: [Int32: String?] = [:]
        return try list.map { entry in
            guard let pid = (entry[kCGWindowOwnerPID as String] as? NSNumber)?.int32Value,
                  let layer = (entry[kCGWindowLayer as String] as? NSNumber)?.intValue,
                  let boundsDictionary = entry[kCGWindowBounds as String] as? NSDictionary,
                  let bounds = CGRect(dictionaryRepresentation: boundsDictionary as CFDictionary) else {
                throw CApiUITestError(.overlay, "a window lacks its owner, layer or bounds")
            }
            let alpha = (entry[kCGWindowAlpha as String] as? NSNumber)?.doubleValue ?? 1
            let owner: String?
            if let known = owners[pid] {
                owner = known
            } else {
                owner = NSRunningApplication(processIdentifier: pid)?.bundleIdentifier
                owners[pid] = owner
            }
            return ScreenWindow(pid: pid, owner: owner, layer: layer, alpha: alpha, bounds: bounds)
        }
    }

    static func displays() -> [CGRect] {
        var count: UInt32 = 0
        guard CGGetActiveDisplayList(0, nil, &count) == .success, count > 0 else { return [] }
        var ids = [CGDirectDisplayID](repeating: 0, count: Int(count))
        guard CGGetActiveDisplayList(count, &ids, &count) == .success else { return [] }
        return ids.prefix(Int(count)).map { CGDisplayBounds($0) }
    }

    /// Frames of Notification Center's banner list, from one snapshot; empty when Notification Center does not run.
    static func notificationAreas() throws -> [CGRect] {
        guard !pids(of: CApiSystemLabels.notificationCenterBundleIdentifier).isEmpty else { return [] }
        let center = XCUIApplication(bundleIdentifier: CApiSystemLabels.notificationCenterBundleIdentifier)
        let root: XCUIElementSnapshot
        do {
            root = try center.snapshot()
        } catch {
            throw CApiUITestError(.overlay, "Notification Center's tree could not be read")
        }
        var frames: [CGRect] = []
        func visit(_ node: XCUIElementSnapshot) {
            if node.identifier == CApiSystemLabels.notificationListIdentifier, node.frame.width > 0, node.frame.height > 0 {
                frames.append(node.frame)
            }
            for child in node.children {
                visit(child)
            }
        }
        visit(root)
        return frames
    }

    static func pids(of bundleIdentifier: String) -> Set<Int32> {
        Set(NSRunningApplication.runningApplications(withBundleIdentifier: bundleIdentifier).map(\.processIdentifier))
    }

    /// The process of the frontmost app (the sample's, for the keys into Notification Center).
    static func frontmostPID() -> Int32? {
        NSWorkspace.shared.frontmostApplication?.processIdentifier
    }
}

/// The runner's fixture folder (`TEST_RUNNER_NTK_FIXTURE_DIR`, received as `NTK_FIXTURE_DIR`): the sample's
/// `PanelFixture`, the same rule (U-11).
struct PanelFixture {
    /// The path without a trailing slash, as the panels report it.
    let path: String

    static let items: Set<String> = ["a.txt", "b.txt", "note.md", "other.pdf", "pic.png", "dirA", "dirB", "default.txt"]
    private static let prefix = "/private/tmp/ntk-uitest-"

    static func fromEnvironment() throws -> PanelFixture {
        try parse(ProcessInfo.processInfo.environment["NTK_FIXTURE_DIR"] ?? "")
    }

    static func parse(_ raw: String) throws -> PanelFixture {
        let trimmed = raw.hasSuffix("/") ? String(raw.dropLast()) : raw
        let runID = trimmed.dropFirst(prefix.count)
        guard trimmed.hasPrefix(prefix), !runID.isEmpty, !runID.contains("/") else {
            throw CApiUITestError(.fixture, "NTK_FIXTURE_DIR is not /private/tmp/ntk-uitest-<id>")
        }
        return PanelFixture(path: trimmed)
    }

    /// The folder's name, which the panel's location pop-up shows.
    var name: String { (path as NSString).lastPathComponent }
}
