//
//  AlertHelpDelegateTests.swift
//  MacLibraryTests
//

import AppKit
import Testing
@testable import MacLibrary

/// The help button of one request (SW-4, SW-8, 8.1.3): each press calls `onHelp` while the
/// request is open, and never after it completed. An `NSAlert` object is created to pass to the
/// delegate, but it is never shown.
@MainActor
struct AlertHelpDelegateTests {

    @MainActor
    final class Presses {
        private(set) var count = 0
        func add() { count += 1 }
    }

    @Test func eachPressCallsOnHelpWhileTheRequestIsOpen() {
        let box = RequestBox()
        let presses = Presses()
        let delegate = AlertHelpDelegate(box: box, onHelp: { presses.add() })
        let alert = NSAlert()

        #expect(delegate.alertShowHelp(alert))
        #expect(delegate.alertShowHelp(alert))
        #expect(presses.count == 2)
        #expect(!box.isClosed)
    }

    @Test func noPressIsReportedAfterTheRequestCompleted() {
        let box = RequestBox()
        let presses = Presses()
        let delegate = AlertHelpDelegate(box: box, onHelp: { presses.add() })
        box.close(.canceled)

        #expect(delegate.alertShowHelp(NSAlert()))
        #expect(presses.count == 0)
    }

    /// `DialogOptions.showsHelp` without a handler: the press is handled (no help book) and
    /// nothing is called.
    @Test func aHelpButtonWithoutAHandlerIsStillHandled() {
        let delegate = AlertHelpDelegate(box: RequestBox(), onHelp: nil)
        #expect(delegate.alertShowHelp(NSAlert()))
    }
}
