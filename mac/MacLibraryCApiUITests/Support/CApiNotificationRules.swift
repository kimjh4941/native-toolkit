//
//  CApiNotificationRules.swift
//  MacLibraryCApiUITests
//
//  The pure rules of the Notification tests, ported from the sample's `NotificationRules.swift` (UI test design
//  4.3, 5.0, U-2, U-5, U-14): the banner root of the app (`BannerAnchor`, with this app's name and notifications),
//  the overlay rule of a press inside Notification Center (`NotificationOverlayRule`) and the comparison of
//  Notification Center's groups around a press (`CenterLayoutRule`), unchanged but for the place of the
//  constants (`CApiSystemLabels`). The sample's own tables (its last event, launch copy, lists, seconds window and
//  the U-30 reply state) are left out. Trusted Support file (C ABI design part 2, 12.2; TB-6).
//

import Foundation
import CoreGraphics

// MARK: - Banner root (U-2, U-5)

/// The label of the app's banner root: `<app>, <title>, <app>, <body>` (app name, title, subtitle, body; every
/// notification of the app has its name as the subtitle, as the sample's. `NotificationRows.swift`). Compared whole,
/// so a stacked or another app's notification with the same title never matches.
struct BannerAnchor: Equatable {
    let title: String
    let body: String

    static let appName = "MacLibraryCApiUITestApp"

    var label: String {
        let separator = CApiSystemLabels.notificationLabelSeparator
        return Self.appName + separator + title + separator + Self.appName + separator + body
    }

    /// Every root of the app starts with this.
    static var anyRootPrefix: String { appName + CApiSystemLabels.notificationLabelSeparator }

    func matches(_ label: String) -> Bool { label == self.label }

    // The app's notifications (`NotificationRows.swift`).
    static let immediate = BannerAnchor(title: "C ABI Immediate", body: "Shown now")
    static let actions = BannerAnchor(title: "C ABI Actions", body: "Open or reply")
    /// Scheduled 10 seconds ahead (`showLater`), for the cold start.
    static let later = BannerAnchor(title: "C ABI Later", body: "Shown after 10 seconds")
    /// Posted by the app without the library (`showHost`; MM-7).
    static let host = BannerAnchor(title: "Host Notification", body: "Posted without the library")
}

/// The app's notification identifiers and texts (`NotificationRows.swift`).
enum CApiNotification {
    static let immediateId = "capi-immediate"
    static let actionsId = "capi-actions"
    static let hostId = "capi-host"
    static let laterId = "capi-later"
    static let openAction = "open"
    static let replyAction = "reply"
    /// The titles of the category's actions.
    static let openTitle = "Open"
    static let replyTitle = "Reply"
    /// The system's action identifier of a click on the body.
    static let defaultAction = "com.apple.UNNotificationDefaultActionIdentifier"
}

// MARK: - Launch copy (U-21; TB-7 review v1 A-1)

/// Which copy of the app runs: `copy=<12 hex>`, the first 12 hex digits of the SHA-256 of the app's real path, the
/// runner's `copy_mark` (`TEST_RUNNER_NTK_EXPECTED_COPY`). The app shows it (`capi.launchCopy`); the cold start
/// compares it, before the stop and after the wake, and the woken process's own bundle path, with the runner's.
enum LaunchCopy {
    /// `copy=<12 lowercase hex digits>`.
    static func isWellFormed(_ value: String) -> Bool {
        value.range(of: #"\Acopy=[0-9a-f]{12}\z"#, options: .regularExpression) != nil
    }

    /// The mark of a real path (the runner's `copy_mark` of the same path).
    static func mark(ofRealPath path: String) -> String {
        "copy=" + SHA256Digest.hex(Array(path.utf8)).prefix(12)
    }

    /// Throws unless `shown` is `expected` (both well formed): another copy than the one the runner built is never taken
    /// for it.
    static func check(_ shown: String, expected: String, at name: String) throws {
        guard isWellFormed(expected) else {
            throw CApiUITestError(.launchCopy, "NTK_EXPECTED_COPY is missing or not copy=<12 hex>")
        }
        guard isWellFormed(shown) else {
            throw CApiUITestError(.launchCopy, "the copy mark \(name) is not copy=<12 hex>: \(shown)")
        }
        guard shown == expected else {
            throw CApiUITestError(.launchCopy, "\(name) is another copy of the app (\(shown), not \(expected))")
        }
    }
}

/// SHA-256 (FIPS 180-4), for `LaunchCopy`: the Support's closed imports have no CryptoKit. Pure; checked by its
/// known values in `CApiSupportRuleTests`.
enum SHA256Digest {
    private static let k: [UInt32] = [
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
        0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
        0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
        0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
        0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
        0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
        0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
        0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
    ]

    private static func rotate(_ value: UInt32, _ count: UInt32) -> UInt32 {
        (value >> count) | (value << (32 - count))
    }

    /// The digest of `bytes` as 64 lowercase hex digits.
    static func hex(_ bytes: [UInt8]) -> String {
        var h: [UInt32] = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]
        var message = bytes
        let length = UInt64(bytes.count) * 8
        message.append(0x80)
        while message.count % 64 != 56 { message.append(0) }
        for shift in stride(from: 56, through: 0, by: -8) { message.append(UInt8(truncatingIfNeeded: length >> UInt64(shift))) }
        for chunk in stride(from: 0, to: message.count, by: 64) {
            var w = [UInt32](repeating: 0, count: 64)
            for i in 0..<16 {
                let b = chunk + i * 4
                w[i] = UInt32(message[b]) << 24 | UInt32(message[b + 1]) << 16 | UInt32(message[b + 2]) << 8 | UInt32(message[b + 3])
            }
            for i in 16..<64 {
                let s0 = rotate(w[i - 15], 7) ^ rotate(w[i - 15], 18) ^ (w[i - 15] >> 3)
                let s1 = rotate(w[i - 2], 17) ^ rotate(w[i - 2], 19) ^ (w[i - 2] >> 10)
                w[i] = w[i - 16] &+ s0 &+ w[i - 7] &+ s1
            }
            var (a, b, c, d, e, f, g, hh) = (h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7])
            for i in 0..<64 {
                let s1 = rotate(e, 6) ^ rotate(e, 11) ^ rotate(e, 25)
                let choice = (e & f) ^ (~e & g)
                let t1 = hh &+ s1 &+ choice &+ k[i] &+ w[i]
                let s0 = rotate(a, 2) ^ rotate(a, 13) ^ rotate(a, 22)
                let majority = (a & b) ^ (a & c) ^ (b & c)
                let t2 = s0 &+ majority
                hh = g; g = f; f = e; e = d &+ t1; d = c; c = b; b = a; a = t1 &+ t2
            }
            h[0] = h[0] &+ a; h[1] = h[1] &+ b; h[2] = h[2] &+ c; h[3] = h[3] &+ d
            h[4] = h[4] &+ e; h[5] = h[5] &+ f; h[6] = h[6] &+ g; h[7] = h[7] &+ hh
        }
        return h.map { word in
            let text = String(word, radix: 16)
            return String(repeating: "0", count: 8 - text.count) + text
        }.joined()
    }
}

// MARK: - Overlay before pressing Notification Center (design 5.0)

/// What a press inside Notification Center hits.
enum NotificationPressKind: Equatable {
    /// The body or `Options` of a banner root (also the permission prompt's root), with the root's
    /// frame now.
    case banner(rootFrame: CGRect)
    /// An item of the menu that the root's `Options` opened.
    case menuItem
}

enum NotificationOverlayRule {

    /// Windows that take no click here: transparent ones, the cursor level and above, and the
    /// full-display windows of the fixed owners other than Notification Center (Notification Center's
    /// full-display window is where the banners are drawn on 15.8.3).
    static func isPassive(_ window: ScreenWindow, displays: [CGRect]) -> Bool {
        if window.alpha <= 0 { return true }
        if window.layer >= OverlayRule.cursorLayer { return true }
        if let owner = window.owner, owner != CApiSystemLabels.notificationCenterBundleIdentifier,
           CApiSystemLabels.passiveFullDisplayOwners.contains(owner), displays.contains(window.bounds) {
            return true
        }
        return false
    }

    /// `windows` front to back. Banner: the frontmost window at the point belongs to Notification
    /// Center and is the only Notification Center window that holds the whole root (another window
    /// of the same owner in front of the point, or two windows that both hold the root, stop the
    /// press). Menu item: the frontmost window at the point belongs to Notification Center.
    static func verdict(point: CGPoint, kind: NotificationPressKind, windows: [ScreenWindow],
                        displays: [CGRect]) -> OverlayVerdict {
        let active = windows.filter { !isPassive($0, displays: displays) }
        guard let hit = active.first(where: { $0.bounds.contains(point) }) else { return .noWindow }
        guard hit.owner == CApiSystemLabels.notificationCenterBundleIdentifier else { return .blocked }
        switch kind {
        case .menuItem:
            return .clear
        case .banner(let rootFrame):
            guard rootFrame.width > 0, rootFrame.height > 0, rootFrame.contains(point) else { return .blocked }
            let holders = active.filter {
                $0.owner == CApiSystemLabels.notificationCenterBundleIdentifier && $0.bounds.contains(rootFrame)
            }
            return holders.count == 1 && holders[0] == hit ? .clear : .blocked
        }
    }
}

// MARK: - Notification Center's groups around a press (2026-11-28; runner review v7: Codex B-1; CenterLayoutRule review v1)

/// One group Notification Center shows: its identifier (empty when it has none), its frame, and the identifier of
/// the nearest group above it in the snapshot that has one (`parent`; nil at the top). No label: the comparison never uses one (the root
/// itself is found by its whole label, `BannerAnchor`).
struct CenterGroup: Equatable {
    let identifier: String
    let frame: CGRect
    let parent: String?

    init(identifier: String, frame: CGRect, parent: String? = nil) {
        self.identifier = identifier
        self.frame = frame
        self.parent = parent
    }
}

/// What the reads of Notification Center's groups around one click can tell.
enum CenterPressVerdict: Equatable {
    /// Nothing the reads can see came, or grew where it may have come into another notification.
    case clear
    /// Right before the click the groups differ from the check's: nothing is pressed.
    case changed
    /// After the click a named group is there more times than before: a notification arrived.
    case arrived
    /// After the click the reads cannot tell a new group from an old one (a group without an identifier that
    /// is not where one was, or another notification's group that grew without a checked reason): not taken as
    /// safe.
    case cannotTell
}

/// One read of Notification Center after a click (settle review v1): its groups, when it was taken (seconds after the
/// click, monotonic), and the identifier of the expected banner when this same snapshot holds exactly one group with
/// the banner's whole label.
struct CenterRead: Equatable {
    let groups: [CenterGroup]
    let at: TimeInterval
    let expectedBanner: String?

    init(_ groups: [CenterGroup], at: TimeInterval = 0, expectedBanner: String? = nil) {
        self.groups = groups
        self.at = at
        self.expectedBanner = expectedBanner
    }
}

/// What was pressed and on which macOS (vm26 review v1 A-2): the exceptions seen on 26 apply only on 26 and only to the
/// press they were seen with. 15 keeps the strict comparison of each read, with two steps before the reads settle let
/// through for a press of the body only (`highlightLayerStep`, `containerHeightStep`); the settled read is compared as
/// before (closing review v1, the 15 body-press review C-1).
struct CenterPressContext: Equatable {
    enum Press: Hashable {
        case body, options, menuItem, promptOptions, promptAnswer
    }
    let press: Press
    let osMajor: Int
}

/// The comparison of `pressInCenter`, cut out so that the sample's `SupportRuleTests` gives it made-up reads. This is detection
/// in the VM, not a guard (UI tests never run on this Mac; D-21 revised 2026-11-28).
///
/// Not seen, by design of the reads (the limit the sample's `SupportRuleTests` lists): a notification that took the click and
/// went away before the read after it; a new notification that comes with the identifier, the frame and the size
/// of one that went away; a notification that merged into the last banner of the list exactly when the list
/// collapsed onto it (the same reads as the collapse); anything in the time between the last read and the event
/// XCTest synthesizes.
enum CenterLayoutRule {

    /// The identifiers of the list that holds the banners, as checked in the VM (15.8.3, 2026-11-28; 26 in U-30).
    /// Only such a group, holding banners before the click, may grow without being a notification.
    static let listIdentifiers: Set<String> = ["AXNotificationListItems"]


    /// Right before the click against the read when the check started: the same groups, each with the same
    /// identifier, exactly the same frame and the same parent (as a multiset: their order does not matter).
    /// Anything else is `changed`.
    static func beforeClick(atCheck: [CenterGroup], beforeClick: [CenterGroup]) -> CenterPressVerdict {
        sameGroups(atCheck, beforeClick) ? .clear : .changed
    }

    /// Right after the click against the read right before it. A right press may close the pressed banner, open
    /// a menu (not a group), make the pressed root grow with parts of its own (Reply), make the list grow, and
    /// make the list collapse onto its last banner, and leave the closing root without its identifier (26); it never
    /// brings a group. `pressedRoot` is the identifier of
    /// the root whose part was pressed. Every exception is taken from the snapshot's parents, never from frames
    /// that happen to contain each other (CenterLayoutRule review v1 A-1, A-2).
    static func afterClick(beforeClick: [CenterGroup], afterClick: [CenterGroup], pressedRoot: String,
                           context: CenterPressContext) -> CenterPressVerdict {
        let before = Dictionary(grouping: beforeClick.filter { !$0.identifier.isEmpty }, by: \.identifier)
        let after = Dictionary(grouping: afterClick.filter { !$0.identifier.isEmpty }, by: \.identifier)
        for (identifier, groups) in after where groups.count > (before[identifier]?.count ?? 0) {
            return .arrived
        }
        let on26 = context.osMajor >= 26
        // The pressed root's own parts: below it in the snapshot.
        func partOfRoot(_ group: CenterGroup) -> Bool {
            !pressedRoot.isEmpty && group.identifier != pressedRoot && group.parent == pressedRoot
        }
        // The list: a checked list identifier, once and holding banners before the click.
        func isList(_ identifier: String) -> Bool {
            listIdentifiers.contains(identifier) && before[identifier]?.count == 1 &&
                beforeClick.contains { $0.parent == identifier && !$0.identifier.isEmpty }
        }
        // Frames are compared exactly; the reads are taken once they settle (afterClickSettling), so frames half way
        // through an animation (26: 171.9993 for 172) are not compared.
        func same(_ a: CGRect, _ b: CGRect) -> Bool {
            a == b
        }
        // 15.8.3 (2026-11-28, N23 `Open` in the VM, 3 of 3): when the pressed banner goes and one banner is left,
        // the list goes and that banner takes the list's frame. Taken only when all of it holds: the list was there
        // and is gone, the pressed root was in the list and is gone, the list held exactly the root and this banner,
        // and the banner now has exactly the list's frame. On 26, for a press of a banner's body only (N21, N22,
        // NC1), the banner may be drawn wider to the left by its highlight (`highlightedCollapse`).
        func collapsedOnto(_ identifier: String, _ groups: [CenterGroup]) -> Bool {
            guard groups.count == 1, before[identifier]?.count == 1, let banner = before[identifier]?.first,
                  let list = banner.parent, isList(list), after[list] == nil,
                  let listFrame = before[list]?.first?.frame,
                  before[pressedRoot]?.count == 1, before[pressedRoot]?.first?.parent == list, after[pressedRoot] == nil else {
                return false
            }
            let held = Set(beforeClick.filter { $0.parent == list && !$0.identifier.isEmpty }.map(\.identifier))
            guard held == [pressedRoot, identifier] else { return false }
            return same(groups[0].frame, listFrame) ||
                (on26 && context.press == .body && highlightedCollapse(listFrame, groups[0].frame))
        }
        // 26.6.2 (2026-11-28, NP1 `Allow` in the 26 VM): the banner under the pointer is drawn 6 points wider to the
        // left and 4 higher to the top. Answering the permission prompt moved the pointer's banner from the prompt
        // (the pressed root) to the banner right below it: the root lost exactly that on its left and top edges and
        // that banner gained exactly that, their right and bottom edges unchanged. Only that transition is taken:
        // on 26, for an answer to the prompt, once.
        var highlightTaken = false
        // 26.6.2 (2026-11-28, NP3 settled reads): when the prompt closed, the list laid itself out again and the banner
        // that came under the pointer was drawn with the highlight: exactly 6 wider and 4 higher, its right edge where
        // it was. Taken on 26, for an answer to the prompt, when the root is gone, once (with the move above).
        func highlightedAfterTheRootWent(_ identifier: String, _ groups: [CenterGroup]) -> Bool {
            guard on26, context.press == .promptAnswer, !highlightTaken, groups.count == 1,
                  before[identifier]?.count == 1, let old = before[identifier]?.first, let list = old.parent, isList(list),
                  groups[0].parent == list, before[pressedRoot]?.count == 1, after[pressedRoot] == nil,
                  before[pressedRoot]?.first?.parent == list,
                  groups[0].frame.width == old.frame.width + Self.highlightLeft,
                  groups[0].frame.height == old.frame.height + Self.highlightTop,
                  groups[0].frame.maxX == old.frame.maxX else {
                return false
            }
            highlightTaken = true
            return true
        }
        func highlightMovedFromRoot(_ identifier: String, _ groups: [CenterGroup]) -> Bool {
            if highlightedAfterTheRootWent(identifier, groups) {
                return true
            }
            guard on26, context.press == .promptAnswer, !highlightTaken, groups.count == 1,
                  before[identifier]?.count == 1, let old = before[identifier]?.first, let list = old.parent, isList(list),
                  groups[0].parent == list, before[pressedRoot]?.count == 1, after[pressedRoot]?.count == 1,
                  let rootOld = before[pressedRoot]?.first, let rootNew = after[pressedRoot]?.first,
                  rootOld.parent == list, rootNew.parent == list, old.frame.minY > rootOld.frame.minY else {
                return false
            }
            guard same(rootNew.frame, Self.unhighlighted(rootOld.frame)), same(groups[0].frame, Self.highlighted(old.frame)) else {
                return false
            }
            highlightTaken = true
            return true
        }
        for (identifier, groups) in after where identifier != pressedRoot && !isList(identifier) {
            let own = groups.filter { !partOfRoot($0) }
            // 26 (settle review v1 A-3): a growth of the width or of the height, each on its own; 15 as before (the area).
            let grown: Bool
            if on26, own.count == 1, before[identifier]?.count == 1, let old = before[identifier]?.first {
                grown = own[0].frame.width > old.frame.width || own[0].frame.height > old.frame.height
            } else {
                grown = own.map { area($0.frame) }.reduce(0, +) > (before[identifier] ?? []).map { area($0.frame) }.reduce(0, +)
            }
            if grown && !collapsedOnto(identifier, own) && !highlightMovedFromRoot(identifier, own) {
                return .cannotTell
            }
        }
        // 26.6.2: the pressed root, closing, is read once more without its identifier, under the same parent, at its
        // frame or at its frame with the highlight (NP2 `Don’t Allow`, 2026-11-28; N21 and N22 body, N23 `Open`, with
        // the sample's banner alone, 2026-11-29). Taken on 26, for those presses, for one such group only, and only when
        // the root is gone. 15.8.3: the same for a press of the body, at the highlighted frame only (N22, 2026-11-30).
        var rest = afterClick.filter { $0.identifier.isEmpty && !partOfRoot($0) }
        if after[pressedRoot] == nil, let index = rest.firstIndex(where: { Self.closingRoot($0, beforeClick, pressedRoot, context) }) {
            rest.remove(at: index)
        }
        var unnamedBefore = beforeClick.filter { $0.identifier.isEmpty }.map(\.frame)
        for group in rest {
            guard let index = unnamedBefore.firstIndex(of: group.frame) else {
                return .cannotTell
            }
            unnamedBefore.remove(at: index)
        }
        return .clear
    }

    /// The presses after which 26 was seen reading the closing root without its identifier.
    static let closingRootPresses: Set<CenterPressContext.Press> = [.promptAnswer, .body, .menuItem]

    /// Whether `group` (no identifier) is the pressed root closing: one root before, the same parent. 26: for the presses
    /// of `closingRootPresses`, at the root's frame or at it with the highlight. 15.8.3 (TB-0's VM runs, 2026-11-30: N22,
    /// 6 of 7 runs): for a press of the body only, at the root's frame with the highlight only (the root's highlight
    /// layer left for one read after the root went).
    static func closingRoot(_ group: CenterGroup, _ beforeClick: [CenterGroup], _ pressedRoot: String,
                            _ context: CenterPressContext) -> Bool {
        let roots = beforeClick.filter { $0.identifier == pressedRoot && !pressedRoot.isEmpty }
        guard group.identifier.isEmpty, roots.count == 1, let root = roots.first, group.parent == root.parent else {
            return false
        }
        if context.osMajor >= 26 {
            guard closingRootPresses.contains(context.press) else { return false }
            return group.frame == root.frame || group.frame == highlighted(root.frame)
        }
        return context.press == .body && group.frame == highlighted(root.frame)
    }

    /// The highlight of 26.6.2: 6 points to the left, 4 to the top (2026-11-28 in the 26 VM).
    static let highlightLeft: CGFloat = 6
    static let highlightTop: CGFloat = 4

    static func highlighted(_ frame: CGRect) -> CGRect {
        CGRect(x: frame.minX - highlightLeft, y: frame.minY - highlightTop,
               width: frame.width + highlightLeft, height: frame.height + highlightTop)
    }

    static func unhighlighted(_ frame: CGRect) -> CGRect {
        CGRect(x: frame.minX + highlightLeft, y: frame.minY + highlightTop,
               width: frame.width - highlightLeft, height: frame.height - highlightTop)
    }


    /// 26.6.2 (2026-11-28, N22 in the 26 VM): the banner the list collapsed onto is under the pointer and drawn wider
    /// to the left by its highlight: the list's frame, 6 points wider to the left (the same top, height and right edge).
    private static func highlightedCollapse(_ frame: CGRect, _ drawn: CGRect) -> Bool {
        drawn == CGRect(x: frame.minX - highlightLeft, y: frame.minY, width: frame.width + highlightLeft, height: frame.height)
    }

    private static func area(_ frame: CGRect) -> CGFloat {
        frame.width * frame.height
    }

    /// The reads after the click (settle review v1). Each read carries the time it was taken, counted from the click
    /// on a monotonic clock, and the identifier of the sample's expected banner when that same snapshot holds exactly
    /// one group with the banner's whole label (`expectedBanner`).
    ///
    /// - The expected banner (NP3) is set aside only when it is the one identifier that came in any read and some read
    ///   confirmed it in its own snapshot; any other identifier that came in any read is `arrived`.
    /// - A first read that is `clear` and is the only read is taken as it is.
    /// - Otherwise the reads must settle before `deadline`: the first two reads in a row that are the same groups
    ///   (identifier, frame and parent), the second taken before the deadline, are compared.
    /// - The one read that ends the reads at once must also be taken before `deadline` (closing review v1 B-1).
    /// - Every read before that pair must be clear, or, on 15, one of the two steps of a press of the body, or, on 26, a
    ///   step of an animation towards the settled read:
    ///   every named group inside the box of its frames before and settled (a list anywhere, a group without an
    ///   identifier only when unchanged from before or as the closing prompt). A read that was not is kept: the result
    ///   is `cannotTell` even when the reads settle clear.
    static func afterClickSettling(beforeClick: [CenterGroup], reads: [CenterRead], deadline: TimeInterval,
                                   pressedRoot: String, context: CenterPressContext) -> CenterPressVerdict {
        guard !reads.isEmpty else {
            return .cannotTell
        }
        let arrived = arrivedIdentifiers(beforeClick: beforeClick, reads: reads.map(\.groups))
        let confirmed = Set(reads.compactMap(\.expectedBanner))
        var groupsRead = reads.map(\.groups)
        if !arrived.isEmpty {
            guard arrived.count == 1, confirmed == arrived, let banner = arrived.first else {
                return .arrived
            }
            groupsRead = without(banner, groupsRead)
        }
        let verdicts = groupsRead.map { afterClick(beforeClick: beforeClick, afterClick: $0, pressedRoot: pressedRoot, context: context) }
        if verdicts.contains(.arrived) {
            return .arrived
        }
        if groupsRead.count == 1 {
            return verdicts[0] == .clear && reads[0].at <= deadline ? .clear : .cannotTell
        }
        guard let settled = groupsRead.indices.dropFirst().first(where: {
            sameGroups(groupsRead[$0 - 1], groupsRead[$0]) && reads[$0].at <= deadline
        }) else {
            return .cannotTell
        }
        for index in 0..<(settled - 1) where verdicts[index] != .clear {
            let allowed = context.osMajor >= 26
                ? stepTowards(groupsRead[settled], groupsRead[index], beforeClick: beforeClick, pressedRoot: pressedRoot, context: context)
                : highlightLayerStep(groupsRead[index], beforeClick: beforeClick, pressedRoot: pressedRoot, context: context) ||
                    containerHeightStep(groupsRead[index], beforeClick: beforeClick, pressedRoot: pressedRoot, context: context)
            guard allowed else {
                return .cannotTell
            }
        }
        return verdicts[settled]
    }

    /// 15.8.3 (2026-11-29, N21 and N22 in the 15 VM once other apps' notifications were removed): right after a click on
    /// the body of the sample's banner, one read shows the root as it was and, over it, a group without an identifier
    /// at the root's frame with the highlight, under the same parent; the next reads settle without both. Only that
    /// step is let through on 15, for a press of the body, once; the step must be clear without that one group.
    private static func highlightLayerStep(_ step: [CenterGroup], beforeClick: [CenterGroup], pressedRoot: String,
                                           context: CenterPressContext) -> Bool {
        let roots = beforeClick.filter { $0.identifier == pressedRoot && !pressedRoot.isEmpty }
        guard context.press == .body, roots.count == 1, let root = roots.first, step.contains(root),
              let index = step.firstIndex(where: { $0.identifier.isEmpty && $0.parent == root.parent && $0.frame == highlighted(root.frame) }) else {
            return false
        }
        var rest = step
        rest.remove(at: index)
        return afterClick(beforeClick: beforeClick, afterClick: rest, pressedRoot: pressedRoot, context: context) == .clear
    }

    /// 15.8.3 (2026-11-29, NC1 in the 15 VM once other apps' notifications were removed): after the root went, one read
    /// showed the large group without an identifier (the center's container) 2 points taller than before, its origin
    /// and width unchanged, before the center closed. Only that step is let through on 15, for a press of the body:
    /// the root gone, no group with an identifier, every other group unchanged from before, and exactly one group of
    /// before read at most `containerHeightSlack` taller or shorter, nothing else moved.
    private static func containerHeightStep(_ step: [CenterGroup], beforeClick: [CenterGroup], pressedRoot: String,
                                            context: CenterPressContext) -> Bool {
        guard context.press == .body, !pressedRoot.isEmpty, beforeClick.filter({ $0.identifier == pressedRoot }).count == 1,
              step.allSatisfy({ $0.identifier.isEmpty }) else {
            return false
        }
        var unnamedBefore = beforeClick.filter { $0.identifier.isEmpty }
        var resized: [CenterGroup] = []
        for group in step {
            if let index = unnamedBefore.firstIndex(of: group) {
                unnamedBefore.remove(at: index)
            } else {
                resized.append(group)
            }
        }
        // Exactly one group of before is left over, and it is the one read taller or shorter: no other group went
        // (the 15 body-press review B-1).
        guard resized.count == 1, let group = resized.first, unnamedBefore.count == 1, let old = unnamedBefore.first else {
            return false
        }
        return old.parent == group.parent && old.frame.origin == group.frame.origin && old.frame.width == group.frame.width &&
            old.frame.height != group.frame.height && abs(old.frame.height - group.frame.height) <= containerHeightSlack
    }

    static let containerHeightSlack: CGFloat = 2

    /// 26: whether `step` lies between the reads before the click and `settled` (an animation half way).
    private static func stepTowards(_ settled: [CenterGroup], _ step: [CenterGroup], beforeClick: [CenterGroup],
                                    pressedRoot: String, context: CenterPressContext) -> Bool {
        // The closing root, as in `afterClick`: only when the root is gone from the step, and one such group only
        // (closing review v1 A-1).
        let rootInStep = !pressedRoot.isEmpty && step.contains { $0.identifier == pressedRoot }
        var closingTaken = false
        for group in step {
            if group.identifier.isEmpty {
                if beforeClick.contains(group) {
                    continue
                }
                guard !rootInStep, !closingTaken, closingRoot(group, beforeClick, pressedRoot, context) else { return false }
                closingTaken = true
                continue
            }
            if listIdentifiers.contains(group.identifier) {
                continue
            }
            let frames = (beforeClick + settled).filter { $0.identifier == group.identifier }.map(\.frame)
            guard let first = frames.first else { return false }
            let box = frames.dropFirst().reduce(first) { $0.union($1) }
            let list = beforeClick.first { listIdentifiers.contains($0.identifier) && $0.identifier == group.parent }?.frame
            guard box.contains(group.frame) || (list?.contains(group.frame) ?? false) else { return false }
        }
        return true
    }

    /// Whether the reads so far are enough for `afterClickSettling`: the first and only read is clear, a read has a
    /// new notification other than the expected banner (with an expected banner the reads go on until they settle,
    /// NP3), or the last two are the same.
    static func readsAreDone(beforeClick: [CenterGroup], reads: [CenterRead], pressedRoot: String,
                             context: CenterPressContext, expectingBanner: Bool = false) -> Bool {
        guard let last = reads.last else {
            return false
        }
        let verdict = afterClick(beforeClick: beforeClick, afterClick: last.groups, pressedRoot: pressedRoot, context: context)
        if (verdict == .arrived && !expectingBanner) || (reads.count == 1 && verdict == .clear) {
            return true
        }
        return reads.count >= 2 && sameGroups(reads[reads.count - 2].groups, last.groups)
    }

    /// The identifiers that are there more times after the click than before (the notifications that came).
    static func arrivedIdentifiers(beforeClick: [CenterGroup], reads: [[CenterGroup]]) -> Set<String> {
        let before = Dictionary(grouping: beforeClick.filter { !$0.identifier.isEmpty }, by: \.identifier)
        var arrived: Set<String> = []
        for read in reads {
            for (identifier, groups) in Dictionary(grouping: read.filter { !$0.identifier.isEmpty }, by: \.identifier)
            where groups.count > (before[identifier]?.count ?? 0) {
                arrived.insert(identifier)
            }
        }
        return arrived
    }

    /// The reads without the groups of `identifier` (the sample's own banner that the press was expected to bring).
    static func without(_ identifier: String, _ reads: [[CenterGroup]]) -> [[CenterGroup]] {
        reads.map { $0.filter { $0.identifier != identifier } }
    }

    static let settleInterval: TimeInterval = 0.3
    static let settleTimeout: TimeInterval = 3

    private static func sameGroups(_ a: [CenterGroup], _ b: [CenterGroup]) -> Bool {
        guard a.count == b.count else {
            return false
        }
        var rest = b
        for group in a {
            guard let index = rest.firstIndex(of: group) else {
                return false
            }
            rest.remove(at: index)
        }
        return true
    }
}
