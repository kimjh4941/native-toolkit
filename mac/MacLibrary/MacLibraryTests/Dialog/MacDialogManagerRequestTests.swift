//
//  MacDialogManagerRequestTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
@testable import MacLibrary

/// The new request entry points of `MacDialogManager` on the paths that end before anything is
/// queued (Swift design 8.1, SW-2, SW-4, SW-6): a box that is already used, a request that fails
/// its checks, and a cancellation before the request. No alert or panel is created.
struct MacDialogManagerRequestTests {

    private let ok = DialogButton(title: "OK", isDefault: true)

    private func alert(title: String = "Title", buttons: [DialogButton]) -> DialogRequest {
        .alert(title: title, message: nil, style: .informational, buttons: buttons, suppression: nil, icon: nil, onHelp: nil)
    }

    @MainActor
    final class Results {
        private(set) var all: [String] = []
        func add(_ result: Result<DialogAnswer, DialogError>) {
            switch result {
            case .success(let answer): all.append("success(\(answer.logName))")
            case .failure(let error): all.append(error.logName)
            }
        }
    }

    /// A box already used by another request fails the second request at once; the first one is
    /// not affected (its box stays open).
    @MainActor
    @Test func aBoxThatIsAlreadyUsedIsAnInvalidRequest() async {
        let box = RequestBox()
        #expect(box.attach { _ in })
        let results = Results()

        MacDialogManager.shared.show(alert(buttons: []), requestBox: box) { results.add($0) }
        await drainMainQueue(times: 2)

        #expect(results.all == ["invalidRequest"])
        #expect(!box.isClosed)
    }

    @MainActor
    @Test func aFailedCheckCompletesOnceAsynchronously() async {
        let results = Results()
        MacDialogManager.shared.show(alert(buttons: [])) { results.add($0) }
        #expect(results.all.isEmpty)
        await drainMainQueue(times: 2)

        #expect(results.all == ["noButtons"])
    }

    @Test func theAsyncFormThrowsTheError() async {
        do {
            _ = try await MacDialogManager.shared.show(.savePanel(title: "", message: nil, nameFieldStringValue: nil,
                                                                  allowedContentTypes: nil, directoryURL: nil))
            Issue.record("expected a failure")
        } catch {
            #expect(error.logName == "invalidConfiguration")
        }
    }

    /// Cancelled before the request: the completion is `cancelled`, once, and the request is never
    /// queued (the box is closed when the main queue reaches it). A second cancel does nothing.
    @MainActor
    @Test func aCancellationBeforeTheRequestCompletesItOnce() async {
        let box = RequestBox()
        MacDialogManager.shared.cancel(box)
        MacDialogManager.shared.cancel(box)
        let results = Results()

        MacDialogManager.shared.show(alert(buttons: [ok]), requestBox: box) { results.add($0) }
        // The cancellation is delivered from a block of the main run loop (C6b, D21).
        let deadline = Date().addingTimeInterval(5)
        while results.all.isEmpty, Date() < deadline {
            await drainMainQueue()
        }
        await drainMainQueue(times: 3)

        #expect(results.all == ["cancelled"])
        #expect(!ModalPresentationQueue.shared.isPresenting)
        #expect(ModalPresentationQueue.shared.waitingCount == 0)
    }

    /// From a background thread, the 1.x save panel with an empty title fails on the main thread,
    /// once (since 2.0.0 it checks its title like the open panel).
    @Test func theSavePanelOfOneXChecksItsTitle() async throws {
        let flags = try await MainThreadCallRecorder.run { recorder in
            MacDialogManager.shared.showSaveFileDialog(title: "") { result in
                if case .failure(.invalidConfiguration) = result {} else { Issue.record("Expected invalidConfiguration, got \(result)") }
                recorder.record()
            }
        }
        #expect(flags == [true])
    }
}
