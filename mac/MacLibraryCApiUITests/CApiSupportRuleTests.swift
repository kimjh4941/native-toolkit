//
//  CApiSupportRuleTests.swift
//  MacLibraryCApiUITests
//
//  The pure rules of the trusted Support, checked by their inputs (as the sample's `SupportRuleTests`):
//  the VM gate of the base and the app (--capi-ui review v1 A-1), the check before a press and the
//  fixture's form (B-1), and the result line. Nothing is launched or pressed.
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
