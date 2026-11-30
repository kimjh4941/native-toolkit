//
//  CApiSupportRuleTests.swift
//  MacLibraryCApiUITests
//
//  The pure rules of the trusted Support, checked by their inputs (as the sample's `SupportRuleTests`):
//  the VM gate of the base and the app (--capi-ui review v1 A-1) and its run's marker (TB-6), the check
//  before a press and the fixture's form (B-1), and the result line. Nothing is launched or pressed.
//

import XCTest
import Foundation

final class CApiSupportRuleTests: CApiUITestCase {

    /// CS1: only NTK_HOST=vm with the hypervisor's fact 1 passes; a missing or other variable, or a fact that is not
    /// 1 or cannot be read, does not.
    func testCS1_theGateTakesOnlyTheVM() {
        XCTAssertTrue(VMGate.allows(environment: ["NTK_HOST": "vm"], hypervisorPresent: 1))
        let refused: [([String: String], Int32?)] = [
            ([:], 1), (["NTK_HOST": ""], 1), (["NTK_HOST": "mac"], 1), (["NTK_HOST": "VM"], 1), (["NTK_HOST": "vm "], 1),
            (["NTK_HOST": "vm"], 0), (["NTK_HOST": "vm"], nil), (["NTK_HOST": "vm"], 2), ([:], nil), (["OTHER": "vm"], 1),
        ]
        for (environment, fact) in refused {
            XCTAssertFalse(VMGate.allows(environment: environment, hypervisorPresent: fact), "\(environment) \(String(describing: fact))")
        }
        XCTAssertTrue(VMGate.allowsThisProcess(), "this test runs only past the gate, in the VM")
    }

    /// CS4: the run's marker (TB-6, for an app that Notification Center launches without the runner's environment)
    /// passes only with the hypervisor's fact 1 and only in its one form; the file is read only when it is a regular
    /// file of this user, not a link.
    func testCS4_theMarkerOfTheRunTakesOnlyTheVM() throws {
        let marker = "ntk-vm-gate 20261130T120000Z-0a1b2c\n"
        XCTAssertTrue(VMGate.allows(environment: [:], hypervisorPresent: 1, marker: marker))
        XCTAssertTrue(VMGate.allows(environment: [:], hypervisorPresent: 1, marker: String(marker.dropLast())))
        for fact in [0, 2, nil] as [Int32?] {
            XCTAssertFalse(VMGate.allows(environment: [:], hypervisorPresent: fact, marker: marker), "\(String(describing: fact))")
            XCTAssertFalse(VMGate.allows(environment: ["NTK_HOST": "vm"], hypervisorPresent: fact, marker: marker))
        }
        let refused = [nil, "", "ntk-vm-gate", "ntk-vm-gate ", "ntk-vm-gate 20261130T120000Z-0A1B2C", "ntk-vm-gate 20261130T120000Z-0a1b2c\n\n",
                       " ntk-vm-gate 20261130T120000Z-0a1b2c", "ntk-vm-gate 20261130T120000Z-0a1b2c extra", "NTK_HOST=vm",
                       // TB-7 review v1 B-1: only one LF ends it; CR and CRLF are refused.
                       "ntk-vm-gate 20261130T120000Z-0a1b2c\r\n", "ntk-vm-gate 20261130T120000Z-0a1b2c\r",
                       "ntk-vm-gate 20261130T120000Z-0a1b2c\n\r", "ntk-vm-gate 20261130T120000Z-0a1b2c\nntk-vm-gate 20261130T120000Z-0a1b2c",
                       "\nntk-vm-gate 20261130T120000Z-0a1b2c"]
        for text in refused {
            XCTAssertFalse(VMGate.allows(environment: [:], hypervisorPresent: 1, marker: text), "\(String(describing: text))")
        }
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent("ntk-cs4-\(UUID().uuidString)")
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: folder) }
        let file = folder.appendingPathComponent("marker")
        let link = folder.appendingPathComponent("link")
        try Data(marker.utf8).write(to: file)
        try FileManager.default.createSymbolicLink(at: link, withDestinationURL: file)
        XCTAssertEqual(VMGate.readMarker(at: file.path), marker)
        XCTAssertNil(VMGate.readMarker(at: link.path), "a link is not the marker")
        XCTAssertNil(VMGate.readMarker(at: folder.path), "a folder is not the marker")
        XCTAssertNil(VMGate.readMarker(at: folder.appendingPathComponent("none").path))
        try Data(repeating: 0x41, count: VMGate.markerLimit).write(to: file)
        XCTAssertEqual(VMGate.readMarker(at: file.path)?.utf8.count, VMGate.markerLimit, "the limit itself is read")
        try Data(repeating: 0x41, count: VMGate.markerLimit + 1).write(to: file)
        XCTAssertNil(VMGate.readMarker(at: file.path), "a large file is not the marker")
        try Data([0xff, 0xfe]).write(to: file)
        XCTAssertNil(VMGate.readMarker(at: file.path), "not UTF-8")
    }

    /// CS5: the copy mark (TB-7 review v1 A-1): SHA-256 by its known values, the mark of a real path as the runner's
    /// `copy_mark` makes it, and another copy always refused.
    func testCS5_anotherCopyIsAlwaysRefused() throws {
        XCTAssertEqual(SHA256Digest.hex([]), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
        XCTAssertEqual(SHA256Digest.hex(Array("abc".utf8)), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        XCTAssertEqual(SHA256Digest.hex([UInt8](repeating: 0x61, count: 1000)),
                       "41edece42d63e8d9bf515a9ba6932e1c20cbc9f5a5d134645adb5db1b9737ea3")
        // The same values as the runner's copy_mark (its self-test holds the same two).
        let ours = LaunchCopy.mark(ofRealPath: "/Applications/NTK-none/MacLibraryCApiUITestApp.app")
        let other = LaunchCopy.mark(ofRealPath: "/Applications/NTK-other/MacLibraryCApiUITestApp.app")
        XCTAssertEqual(ours, "copy=9fcfb3b47816")
        XCTAssertEqual(other, "copy=69448e050c92")
        XCTAssertNoThrow(try LaunchCopy.check(ours, expected: ours, at: "CS5"))
        for (shown, expected) in [(other, ours), (ours, other), ("", ours), (ours, ""), ("copy=9FCFB3B47816", ours), (ours + "\n", ours)] {
            XCTAssertThrowsError(try LaunchCopy.check(shown, expected: expected, at: "CS5"), "\(shown) for \(expected)")
        }
    }

    /// CS6: the closing root of 15 in the copied `CenterLayoutRule` (the sample's rule, TB-0's VM runs: N22 on 15): after
    /// a press of the body, the root gone and its highlight layer left for one read passes; another press, the root's own
    /// frame, a frame 1 pt off, two layers, another parent, or something else besides does not.
    func testCS6_theClosingRootOf15() {
        func g(_ identifier: String, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, in parent: String? = nil) -> CenterGroup {
            CenterGroup(identifier: identifier, frame: CGRect(x: x, y: y, width: w, height: h), parent: parent)
        }
        let screen = g("", 0, 0, 1024, 768), big = g("", 272, 0, 752, 691), root = g("R", 664, 40, 344, 73)
        let layer = g("", 658, 36, 350, 77)
        let before = [screen, big, root]
        func settle(_ step: [CenterGroup], press: CenterPressContext.Press = .body, os: Int = 15) -> CenterPressVerdict {
            CenterLayoutRule.afterClickSettling(beforeClick: before, reads: [CenterRead(step, at: 0), CenterRead([screen, big], at: 0.3),
                                                                            CenterRead([screen, big], at: 0.6)],
                                                deadline: 3, pressedRoot: "R", context: CenterPressContext(press: press, osMajor: os))
        }
        XCTAssertEqual(settle([screen, big, layer]), .clear)
        XCTAssertEqual(settle([screen, big, layer], press: .options), .cannotTell)
        XCTAssertEqual(settle([screen, big, layer], press: .menuItem), .cannotTell)
        XCTAssertEqual(settle([screen, big, g("", 664, 40, 344, 73)]), .cannotTell)
        XCTAssertEqual(settle([screen, big, g("", 658, 36, 350, 78)]), .cannotTell)
        XCTAssertEqual(settle([screen, big, layer, layer]), .cannotTell)
        XCTAssertEqual(settle([screen, big, g("", 658, 36, 350, 77, in: "P")]), .cannotTell)
        XCTAssertEqual(settle([screen, big, layer, g("", 600, 400, 100, 50)]), .cannotTell)
        XCTAssertEqual(settle([screen, big, layer], os: 26), .clear, "26 keeps its own closing root")
    }

    /// CS2: the check before a press: another owner's window, Notification Center over the element and no window are
    /// not clear; the app's own window and passive windows are.
    func testCS2_theCheckBeforeAPress() {
        let display = CGRect(x: 0, y: 0, width: 1000, height: 800)
        let app = ScreenWindow(pid: 10, owner: "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp", layer: 0, alpha: 1,
                               bounds: CGRect(x: 100, y: 100, width: 400, height: 400))
        let other = ScreenWindow(pid: 20, owner: "other.app", layer: 0, alpha: 1, bounds: CGRect(x: 150, y: 150, width: 100, height: 100))
        let center = ScreenWindow(pid: 30, owner: "com.apple.notificationcenterui", layer: 23, alpha: 1,
                                  bounds: CGRect(x: 120, y: 120, width: 50, height: 50))
        let fullCenter = ScreenWindow(pid: 30, owner: "com.apple.notificationcenterui", layer: 23, alpha: 1, bounds: display)
        let point = CGPoint(x: 200, y: 200)
        let element = CGRect(x: 190, y: 190, width: 20, height: 20)
        func verdict(_ windows: [ScreenWindow], areas: [CGRect] = []) -> OverlayVerdict {
            OverlayRule.verdict(point: point, elementFrame: element, windows: windows, displays: [display], allowedPIDs: [10],
                                notificationAreas: areas)
        }
        XCTAssertEqual(verdict([app]), .clear)
        XCTAssertEqual(verdict([fullCenter, app]), .clear, "the full-display Notification Center window takes no click")
        XCTAssertEqual(verdict([other, app]), .blocked)
        XCTAssertEqual(verdict([center, app]), .clear, "a Notification Center window off the element")
        XCTAssertEqual(verdict([ScreenWindow(pid: 30, owner: "com.apple.notificationcenterui", layer: 23, alpha: 1, bounds: element), app]),
                       .notificationCenter)
        XCTAssertEqual(verdict([app], areas: [element]), .notificationCenter, "a banner over the point")
        XCTAssertEqual(verdict([]), .noWindow)
        XCTAssertEqual(verdict([ScreenWindow(pid: 20, owner: "other.app", layer: 0, alpha: 0, bounds: display), app]), .clear,
                       "a transparent window takes no click")
    }

    /// CS3: the fixture's form and the result line's form.
    func testCS3_theFixtureAndTheResultLine() throws {
        XCTAssertEqual(try PanelFixture.parse("/private/tmp/ntk-uitest-20261130T000000Z-abcdef/").path, "/private/tmp/ntk-uitest-20261130T000000Z-abcdef")
        for bad in ["", "/tmp/ntk-uitest-x", "/private/tmp/ntk-uitest-", "/private/tmp/ntk-uitest-a/b", "/private/tmp/other"] {
            XCTAssertThrowsError(try PanelFixture.parse(bad), bad)
        }
        XCTAssertEqual(CApiResult.parse("#12 alertButtons error=0"), CApiResult(number: 12, text: "alertButtons error=0"))
        for bad in ["12 x", "#x y", "#", "# 1", "#1"] {
            XCTAssertNil(CApiResult.parse(bad), bad)
        }
    }
}
