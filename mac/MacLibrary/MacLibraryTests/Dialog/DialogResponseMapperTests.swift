//
//  DialogResponseMapperTests.swift
//  MacLibraryTests
//

import AppKit
import Testing
@testable import MacLibrary

/// The table of `runModal()`'s return values (Swift design 8.1.5; SW-5, SW-9; MM-4). Only the
/// `ModalResponse` constants are used: nothing is created or shown.
struct DialogResponseMapperTests {

    private let titles = ["OK", "Cancel", "Delete", "Fourth", "Fifth"]
    private let first = NSApplication.ModalResponse.alertFirstButtonReturn.rawValue
    private let abort = NSApplication.ModalResponse.abort.rawValue
    private let stop = NSApplication.ModalResponse.stop.rawValue
    private let cancel = NSApplication.ModalResponse.cancel.rawValue
    private let ok = NSApplication.ModalResponse.OK.rawValue

    /// MM-4 (15 and 26): abort is -1001 and stop is -1000.
    @Test func theConstantsAreTheMeasuredValues() {
        #expect(abort == -1001)
        #expect(stop == -1000)
        #expect(first == 1000)
    }

    /// Every button counts, also the fourth and later ones (SW-9: no clamping to 0).
    @Test func eachButtonOfTheAlertIsItsIndex() {
        for index in titles.indices {
            #expect(DialogResponseMapper.alert(response: first + index, buttonTitles: titles, suppressionChecked: index == 3)
                    == .answer(.button(index: index, title: titles[index], suppressionChecked: index == 3)))
        }
    }

    /// A value past the last button, below the first one, or the code of `stopModal(withCode:)`
    /// is not turned into a button (before 2.0.0 it became the first button).
    @Test func anUnknownAlertResponseFails() {
        for response in [first + titles.count, first - 1, ok, 4242] {
            #expect(DialogResponseMapper.alert(response: response, buttonTitles: titles, suppressionChecked: false) == .executionFailed)
        }
        #expect(DialogResponseMapper.alert(response: first + 1, buttonTitles: ["Only"], suppressionChecked: false) == .executionFailed)
    }

    /// The app's `abortModal` / `stopModal` (and `.cancel`) close the alert without an answer.
    @Test func abortStopAndCancelOfAnAlertAreCancelledBySystem() {
        for response in [abort, stop, cancel] {
            #expect(DialogResponseMapper.alert(response: response, buttonTitles: titles, suppressionChecked: false) == .cancelledBySystem)
        }
    }

    @Test func theOpenPanel() {
        #expect(DialogResponseMapper.openPanel(response: ok, paths: { ["/a", "/b"] }, directory: { "/" })
                == .answer(.openPanel(paths: ["/a", "/b"], directory: "/")))
        // Cancel is the user's answer (nothing chosen), not a failure; the panel is not read.
        #expect(DialogResponseMapper.openPanel(response: cancel, paths: { Issue.record("read"); return [] },
                                               directory: { Issue.record("read"); return "" })
                == .answer(.openPanel(paths: [], directory: "")))
        for response in [abort, stop] {
            #expect(DialogResponseMapper.openPanel(response: response, paths: { [] }, directory: { "" }) == .cancelledBySystem)
        }
        for response in [first, 4242] {
            #expect(DialogResponseMapper.openPanel(response: response, paths: { [] }, directory: { "" }) == .executionFailed)
        }
    }

    @Test func theSavePanel() {
        #expect(DialogResponseMapper.savePanel(response: ok, path: { "/a.txt" }) == .answer(.savePanel(path: "/a.txt")))
        // OK without a URL is a failure, not a cancellation.
        #expect(DialogResponseMapper.savePanel(response: ok, path: { nil }) == .executionFailed)
        #expect(DialogResponseMapper.savePanel(response: cancel, path: { Issue.record("read"); return nil })
                == .answer(.savePanel(path: nil)))
        for response in [abort, stop] {
            #expect(DialogResponseMapper.savePanel(response: response, path: { nil }) == .cancelledBySystem)
        }
        #expect(DialogResponseMapper.savePanel(response: 4242, path: { nil }) == .executionFailed)
    }

    /// The log names carry no title and no path.
    @Test func theLogNamesHoldNoUserValues() {
        let answers: [DialogAnswer] = [.button(index: 0, title: "secret-title", suppressionChecked: true),
                                       .openPanel(paths: ["/secret/path"], directory: "/secret"),
                                       .savePanel(path: "/secret/save")]
        #expect(!answers.contains { $0.logName.contains("secret") })
        #expect(answers.map(\.logName) == ["button", "openPanel(1)", "savePanel(chosen)"])
    }
}
