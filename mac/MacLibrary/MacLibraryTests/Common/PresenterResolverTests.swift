//
//  PresenterResolverTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
@testable import MacLibrary

/// `PresenterSelection` and `PresenterResolver` (Swift design 6.3.1, SW-1; part 1 MP1-11). A fake
/// environment stands in for `NSApp`: the "windows" are plain objects with fixed facts, so
/// nothing of AppKit is used.
@MainActor
struct PresenterResolverTests {

    @MainActor
    final class FakeEnvironment: PresenterEnvironment {
        var isApplicationActive = true
        var keyWindow: AnyObject?
        var mainWindow: AnyObject?
        var modalWindow: AnyObject?
        var windowFacts: [ObjectIdentifier: PresenterWindowFacts] = [:]
        /// What `providedSelection` returns, and how many times it was asked.
        var provided: AnyObject?
        var providerCalls = 0

        /// A `window(_:)` selection that returns ``provided`` (the main-actor environment is
        /// `Sendable`, so the closure captures it instead of a window).
        var providedSelection: PresenterSelection {
            PresenterSelection(kind: .provided { [self] in
                self.providerCalls += 1
                return self.provided
            })
        }

        func facts(of window: AnyObject) -> PresenterWindowFacts? {
            windowFacts[ObjectIdentifier(window)]
        }

        /// A new "window" with the given facts (an ordinary, visible document window by default).
        func window(isPanel: Bool = false, hasContentView: Bool = true, isVisible: Bool = true,
                    isMiniaturized: Bool = false, isOnActiveSpace: Bool = true) -> NSObject {
            let window = NSObject()
            windowFacts[ObjectIdentifier(window)] = PresenterWindowFacts(
                isPanel: isPanel, hasContentView: hasContentView, isVisible: isVisible,
                isMiniaturized: isMiniaturized, isOnActiveSpace: isOnActiveSpace)
            return window
        }
    }

    private func resolve(_ selection: PresenterSelection, _ use: PresenterUse = .modal,
                         _ environment: FakeEnvironment) -> PresenterResolution {
        PresenterResolver.resolve(selection, for: use, environment: environment)
    }

    private func window(_ resolution: PresenterResolution) -> AnyObject? {
        if case .window(let window) = resolution { return window }
        return nil
    }

    private func failure(_ resolution: PresenterResolution) -> PresenterFailure? {
        if case .failed(let failure) = resolution { return failure }
        return nil
    }

    // MARK: applicationModal

    /// The default of dialogs: no window is looked for, so an app without windows, in the
    /// background, with a modal open, still shows its dialogs (SW-1, SW-7).
    @Test func applicationModalNeverLooksForAWindow() {
        let environment = FakeEnvironment()
        environment.isApplicationActive = false
        environment.modalWindow = environment.window(isPanel: true)

        guard case .applicationModal = resolve(.applicationModal, .modal, environment) else {
            Issue.record("applicationModal resolved to something else for a dialog")
            return
        }
    }

    /// A share picker needs a window: sharing with applicationModal fails before anything is
    /// shown, also when a usable window exists (it is not chosen silently; 6.3.1, 2026-11-30).
    @Test func applicationModalIsNoPresenterForSharing() {
        let environment = FakeEnvironment()
        environment.keyWindow = environment.window()

        #expect(failure(resolve(.applicationModal, .share, environment)) == .noPresenter)
    }

    // MARK: keyOrMainWindow

    @Test func keyOrMainWindowPrefersTheKeyWindow() {
        let environment = FakeEnvironment()
        let key = environment.window()
        environment.keyWindow = key
        environment.mainWindow = environment.window()

        #expect(window(resolve(.keyOrMainWindow, .share, environment)) === key)
    }

    @Test func keyOrMainWindowFallsBackToTheMainWindow() {
        let environment = FakeEnvironment()
        let main = environment.window()
        environment.mainWindow = main

        #expect(window(resolve(.keyOrMainWindow, .share, environment)) === main)
    }

    /// A panel (alerts and panels are `NSPanel`), the modal window and a window without a content
    /// view are skipped (MM-11b: a picker anchored on an alert closes with it).
    @Test func keyOrMainWindowSkipsPanelsAndWindowsWithoutContent() {
        let environment = FakeEnvironment()
        let main = environment.window()
        environment.mainWindow = main

        environment.keyWindow = environment.window(isPanel: true)
        #expect(window(resolve(.keyOrMainWindow, .modal, environment)) === main)

        environment.keyWindow = environment.window(hasContentView: false)
        #expect(window(resolve(.keyOrMainWindow, .modal, environment)) === main)
    }

    @Test func keyOrMainWindowSkipsTheModalWindow() {
        let environment = FakeEnvironment()
        let main = environment.window()
        let modal = environment.window()
        environment.keyWindow = modal
        environment.modalWindow = modal
        environment.mainWindow = main

        // A dialog may open nested on a modal of the host (SW-3); it never uses the modal's window.
        #expect(window(resolve(.keyOrMainWindow, .modal, environment)) === main)
    }

    @Test func keyOrMainWindowWithoutAUsableWindowIsNoPresenter() {
        let environment = FakeEnvironment()
        #expect(failure(resolve(.keyOrMainWindow, .share, environment)) == .noPresenter)

        environment.keyWindow = environment.window(isPanel: true)
        environment.mainWindow = environment.window(hasContentView: false)
        #expect(failure(resolve(.keyOrMainWindow, .share, environment)) == .noPresenter)
    }

    /// keyOrMainWindow does not require the foreground (the share manager's behavior before
    /// `PresenterSelection` existed).
    @Test func keyOrMainWindowDoesNotNeedTheForeground() {
        let environment = FakeEnvironment()
        environment.isApplicationActive = false
        let key = environment.window(isVisible: false, isMiniaturized: true, isOnActiveSpace: false)
        environment.keyWindow = key

        #expect(window(resolve(.keyOrMainWindow, .share, environment)) === key)
    }

    // MARK: foreground

    @Test func foregroundUsesTheVisibleKeyWindowOfTheActiveApp() {
        let environment = FakeEnvironment()
        let key = environment.window()
        environment.keyWindow = key

        #expect(window(resolve(.foreground, .modal, environment)) === key)
        #expect(window(resolve(.foreground, .share, environment)) === key)
    }

    @Test func foregroundOfAnInactiveAppIsNotForeground() {
        let environment = FakeEnvironment()
        environment.isApplicationActive = false
        environment.keyWindow = environment.window()

        #expect(failure(resolve(.foreground, .modal, environment)) == .notForeground)
        // Inactive is reported first, also while a modal window is open.
        environment.modalWindow = environment.window(isPanel: true)
        #expect(failure(resolve(.foreground, .share, environment)) == .notForeground)
    }

    /// Hidden, minimized, or only on another Space: not in the foreground (MP1-11, MM-1).
    @Test func foregroundNeedsAVisibleWindowOnTheActiveSpace() {
        let environment = FakeEnvironment()
        for facts in [(false, false, true), (true, true, true), (true, false, false)] {
            environment.keyWindow = environment.window(isVisible: facts.0, isMiniaturized: facts.1, isOnActiveSpace: facts.2)
            #expect(failure(resolve(.foreground, .modal, environment)) == .notForeground)
        }
    }

    @Test func foregroundWithoutAUsableWindowIsNotForeground() {
        let environment = FakeEnvironment()
        #expect(failure(resolve(.foreground, .modal, environment)) == .notForeground)

        environment.keyWindow = environment.window(isPanel: true)
        #expect(failure(resolve(.foreground, .modal, environment)) == .notForeground)
    }

    // MARK: window(_:)

    @Test func providedWindowIsUsedAsItIs() {
        let environment = FakeEnvironment()
        let provided = environment.window(isVisible: false)
        environment.provided = provided
        environment.keyWindow = environment.window()

        #expect(window(resolve(environment.providedSelection, .share, environment)) === provided)
        #expect(environment.providerCalls == 1)
    }

    @Test func providedNilPanelModalOrNonWindowIsNoPresenter() {
        let environment = FakeEnvironment()
        let modal = environment.window()
        let candidates: [AnyObject?] = [nil, environment.window(isPanel: true), environment.window(hasContentView: false),
                                        NSObject() /* not a window */]
        for candidate in candidates {
            environment.provided = candidate
            #expect(failure(resolve(environment.providedSelection, .modal, environment)) == .noPresenter)
        }

        environment.provided = modal
        environment.modalWindow = modal
        #expect(failure(resolve(environment.providedSelection, .modal, environment)) == .noPresenter)
    }

    // MARK: sharing while a modal of the host is open (6.3.1, MM-11b)

    @Test func sharingWhileAModalWindowIsOpenIsNoPresenter() {
        let environment = FakeEnvironment()
        let main = environment.window()
        environment.provided = environment.window()
        environment.mainWindow = main
        environment.modalWindow = environment.window(isPanel: true)

        #expect(failure(resolve(.keyOrMainWindow, .share, environment)) == .noPresenter)
        #expect(failure(resolve(.foreground, .share, environment)) == .noPresenter)
        #expect(failure(resolve(environment.providedSelection, .share, environment)) == .noPresenter)

        // A dialog is not refused for the same state: it opens nested on the host's modal (SW-3).
        #expect(window(resolve(.keyOrMainWindow, .modal, environment)) === main)
    }

    // MARK: outcomes and names

    @Test func failuresMapToTheirRequestBoxOutcomes() {
        #expect(PresenterFailure.notForeground.outcome.logName == "notForeground")
        #expect(PresenterFailure.noPresenter.outcome.logName == "noPresenter")
    }

    @Test func theSelectionsLogTheirNamesOnly() {
        let selections: [PresenterSelection] = [.applicationModal, .keyOrMainWindow, .foreground,
                                                PresenterSelection(kind: .provided { nil })]
        #expect(selections.map(\.logName) == ["applicationModal", "keyOrMainWindow", "foreground", "window"])
    }
}
