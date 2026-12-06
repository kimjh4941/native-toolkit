//
//  ShareStageTests.swift
//  MacLibraryTests
//

import AppKit
import Testing
@testable import MacLibrary

/// The stages of a share (SW-12 as decided again in stage 1b C6b after MM-6; Swift design 6.3.4,
/// 8.2), and the anchor's resolution (SW-10, 6.3.1, 20.4). Real `NSSharingService` and
/// `NSSharingServicePicker` objects (made with a handler or items, never performed or shown) and
/// plain `NSView`s are created, but nothing is shown, so the suite runs in the VM.
@MainActor
struct ShareStageTests {

    private func service(_ title: String = "Stand-in") -> NSSharingService {
        NSSharingService(title: title, image: NSImage(), alternateImage: nil) {}
    }

    private func waitUntil(_ condition: @MainActor () -> Bool) async {
        let deadline = Date().addingTimeInterval(5)
        while !condition(), Date() < deadline {
            await drainMainQueue()
            try? await Task.sleep(nanoseconds: 10_000_000)
        }
    }

    /// MM-6: the system reports through another object than the one that performs. The result is
    /// the current request's, by its stage.
    @Test func theResultOfAnotherServiceObjectEndsThePerformingRequest() async throws {
        let presenter = SharePickerPresenter()
        let task = Task { @MainActor in try await presenter.performForTesting(service: service("Mail")) }
        await waitUntil { presenter.stageForTesting == .performing }

        presenter.sharingService(service("Mail"), didShareItems: [])
        let result = try await task.value
        #expect(result.completed)
        #expect(result.serviceName == "Mail")
        #expect(presenter.stageForTesting == nil)
    }

    /// MM-6: the object that performs is released before the result. Its release ends nothing; the
    /// result that comes later does.
    @Test func theReleaseOfTheServiceObjectDoesNotEndTheRequest() async throws {
        let presenter = SharePickerPresenter()
        let picker = NSSharingServicePicker(items: ["x"])
        let task = Task { @MainActor in try await presenter.chooseForTesting(picker: picker) }
        await waitUntil { presenter.stageForTesting == .choosing }
        autoreleasepool {
            // The object delegateFor gets is released at once (nothing keeps it).
            _ = presenter.sharingServicePicker(picker, delegateFor: service())
        }
        #expect(presenter.stageForTesting == .performing)
        await drainMainQueue(times: 3)
        try? await Task.sleep(nanoseconds: 100_000_000)
        #expect(presenter.stageForTesting == .performing, "the release of the service ended the request")

        presenter.sharingService(service(), didShareItems: [])
        #expect(try await task.value.completed)
    }

    @MainActor
    final class Count {
        private(set) var value = 0
        func add() { value += 1 }
    }

    /// Stage 1b review v1, Claude A-1: the presenter reports once that the picker closed when a
    /// service takes the items, and not when the picker closes without a choice.
    @Test func thePickerClosedIsReportedOnceWhenAServiceTakesTheItems() async throws {
        let presenter = SharePickerPresenter()
        let closed = Count()
        let picker = NSSharingServicePicker(items: ["x"])
        let task = Task { @MainActor in try await presenter.chooseForTesting(picker: picker, pickerClosed: { closed.add() }) }
        await waitUntil { presenter.stageForTesting == .choosing }
        #expect(closed.value == 0)
        _ = presenter.sharingServicePicker(picker, delegateFor: service())
        _ = presenter.sharingServicePicker(picker, delegateFor: service())
        #expect(closed.value == 1)
        presenter.sharingService(service(), didShareItems: [])
        _ = try await task.value
        #expect(closed.value == 1)

        let without = Count()
        let other = NSSharingServicePicker(items: ["y"])
        let second = Task { @MainActor in try await presenter.chooseForTesting(picker: other, pickerClosed: { without.add() }) }
        await waitUntil { presenter.stageForTesting == .choosing }
        presenter.sharingServicePicker(other, didChoose: nil)
        #expect(try await second.value.completed == false)
        #expect(without.value == 0)
    }

    /// A service's result while the picker is still shown (no service took the items) is dropped;
    /// closing the picker then ends the request without a choice.
    @Test func aResultWhileChoosingIsDropped() async throws {
        let presenter = SharePickerPresenter()
        let picker = NSSharingServicePicker(items: ["x"])
        let task = Task { @MainActor in try await presenter.chooseForTesting(picker: picker) }
        await waitUntil { presenter.stageForTesting == .choosing }

        presenter.sharingService(service(), didShareItems: [])
        presenter.sharingService(service(), didFailToShareItems: [], error: NSError(domain: "late", code: 1))
        await drainMainQueue(times: 3)
        #expect(presenter.stageForTesting == .choosing)

        presenter.sharingServicePicker(picker, didChoose: nil)
        let result = try await task.value
        #expect(result.completed == false)
        #expect(result.serviceName == nil)
    }

    /// The callbacks of an earlier request's picker do not touch the current request; a result
    /// with no request in progress is dropped.
    @Test func callbacksOfAnEarlierPickerAreDropped() async throws {
        let presenter = SharePickerPresenter()
        presenter.sharingService(service(), didShareItems: [])
        let earlier = NSSharingServicePicker(items: ["x"])
        let first = Task { @MainActor in try await presenter.chooseForTesting(picker: earlier) }
        await waitUntil { presenter.stageForTesting == .choosing }
        presenter.sharingServicePicker(earlier, didChoose: nil)
        _ = try await first.value

        let current = NSSharingServicePicker(items: ["y"])
        let second = Task { @MainActor in try await presenter.chooseForTesting(picker: current) }
        await waitUntil { presenter.stageForTesting == .choosing }
        presenter.sharingServicePicker(earlier, didChoose: nil)
        _ = presenter.sharingServicePicker(earlier, delegateFor: service())
        await drainMainQueue(times: 3)
        #expect(presenter.stageForTesting == .choosing)

        _ = presenter.sharingServicePicker(current, delegateFor: service())
        presenter.sharingService(service(), didShareItems: [])
        #expect(try await second.value.completed)
    }

    /// A user cancellation of the service is not an error; another failure keeps only its domain
    /// and code.
    @Test func failuresOfTheService() async throws {
        let presenter = SharePickerPresenter()
        let first = Task { @MainActor in try await presenter.performForTesting(service: service()) }
        await waitUntil { presenter.stageForTesting == .performing }
        presenter.sharingService(service(), didFailToShareItems: [],
                                 error: NSError(domain: NSCocoaErrorDomain, code: NSUserCancelledError))
        #expect(try await first.value.completed == false)

        let second = Task { @MainActor in try await presenter.performForTesting(service: service()) }
        await waitUntil { presenter.stageForTesting == .performing }
        presenter.sharingService(service(), didFailToShareItems: [],
                                 error: NSError(domain: "D", code: 7, userInfo: [NSLocalizedDescriptionKey: "secret"]))
        do {
            _ = try await second.value
            Issue.record("expected presentationFailed")
        } catch ShareError.presentationFailed(let detail) {
            #expect(detail == FailureDetail(domain: "D", code: 7))
        }
    }

    /// One result per request: a second report after the result is dropped.
    @Test func aSecondReportAfterTheResultIsDropped() async throws {
        let presenter = SharePickerPresenter()
        let task = Task { @MainActor in try await presenter.performForTesting(service: service()) }
        await waitUntil { presenter.stageForTesting == .performing }
        presenter.sharingService(service(), didShareItems: [])
        presenter.sharingService(service(), didFailToShareItems: [], error: NSError(domain: "late", code: 1))
        #expect(try await task.value.completed)
        await drainMainQueue(times: 3)
        #expect(presenter.stageForTesting == nil)
    }

    // MARK: the anchor (SW-10)

    @Test func theAnchorsFailures() {
        let environment = PresenterResolverTests.FakeEnvironment()
        environment.keyWindow = environment.window()

        func name(_ selection: PresenterSelection, _ anchor: ShareAnchor) -> String {
            switch ShareAnchorResolver.resolve(selection, anchor, environment: environment) {
            case .success: return "success"
            case .failure(let error): return error.logName
            }
        }
        // applicationModal is not accepted for sharing (20.4), with either anchor.
        #expect(name(.applicationModal, .presenter) == "noPresenter")
        #expect(name(.applicationModal, .view({ NSView() }, rect: nil)) == "noPresenter")
        // The fake key window is not an NSWindow, so it has no content view to anchor on.
        #expect(name(.keyOrMainWindow, .presenter) == "noPresenter")
        // A view that the closure does not give, or that is in no window.
        #expect(name(.keyOrMainWindow, .view({ nil }, rect: nil)) == "noAnchorView")
        #expect(name(.keyOrMainWindow, .view({ NSView() }, rect: nil)) == "noPresenter")
        environment.isApplicationActive = false
        #expect(name(.foreground, .presenter) == "notForeground")
        #expect(name(.foreground, .view({ NSView() }, rect: nil)) == "notForeground")
    }

    /// Stage 0f / Swift design 6.2: created and released off the main thread without stopping.
    @Test func thePresenterCanBeReleasedOffTheMainThread() async {
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            Thread.detachNewThread {
                _ = SharePickerPresenter()
                continuation.resume()
            }
        }
    }
}
