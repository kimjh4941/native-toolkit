//
//  ShareServiceWatchTests.swift
//  MacLibraryTests
//

import AppKit
import Testing
@testable import MacLibrary

/// The stages of a share and the release watch on the service that performs it (SW-12; Swift
/// design 6.3.4, 8.2), and the anchor's resolution (SW-10, 6.3.1, 20.4). Real `NSSharingService`
/// objects (made with a handler, never performed) and plain `NSView`s are created, but nothing is
/// shown, so the suite runs in the VM.
@MainActor
struct ShareServiceWatchTests {

    private func service() -> NSSharingService {
        NSSharingService(title: "Stand-in", image: NSImage(), alternateImage: nil) {}
    }

    private func waitUntil(_ condition: @MainActor () -> Bool) async {
        let deadline = Date().addingTimeInterval(5)
        while !condition(), Date() < deadline {
            await drainMainQueue()
            try? await Task.sleep(nanoseconds: 10_000_000)
        }
    }

    /// The service goes away without a result: the share ends once with cancelledBySystem.
    @Test func aServiceReleasedWithoutAResultIsCancelledBySystem() async {
        let presenter = SharePickerPresenter()
        // Nothing but the system would keep the service: it is released right after it started.
        let task = Task { @MainActor in
            try await presenter.performForTesting(service: { NSSharingService(title: "Stand-in", image: NSImage(),
                                                                              alternateImage: nil) {} })
        }
        do {
            _ = try await task.value
            Issue.record("expected cancelledBySystem")
        } catch let error as ShareError {
            #expect(error.logName == "cancelledBySystem")
        } catch {
            Issue.record("unexpected \(error)")
        }
        #expect(presenter.stageForTesting == nil)
    }

    /// The service's result ends the share; its later release changes nothing.
    @Test func theResultIsKeptWhenTheServiceIsReleasedLater() async throws {
        let presenter = SharePickerPresenter()
        let performing = service()
        let task = Task { @MainActor in try await presenter.performForTesting(service: { performing }) }
        await waitUntil { presenter.stageForTesting == .performing }

        presenter.sharingService(performing, didShareItems: [])
        let result = try await task.value
        #expect(result.completed)
        #expect(result.serviceName == "Stand-in")
    }

    /// A user cancellation of the service is not an error; another failure keeps only its domain
    /// and code.
    @Test func failuresOfTheService() async throws {
        let presenter = SharePickerPresenter()
        let cancelled = service()
        let first = Task { @MainActor in try await presenter.performForTesting(service: { cancelled }) }
        await waitUntil { presenter.stageForTesting == .performing }
        presenter.sharingService(cancelled, didFailToShareItems: [],
                                 error: NSError(domain: NSCocoaErrorDomain, code: NSUserCancelledError))
        #expect(try await first.value.completed == false)

        let failing = service()
        let second = Task { @MainActor in try await presenter.performForTesting(service: { failing }) }
        await waitUntil { presenter.stageForTesting == .performing }
        presenter.sharingService(failing, didFailToShareItems: [],
                                 error: NSError(domain: "D", code: 7, userInfo: [NSLocalizedDescriptionKey: "secret"]))
        do {
            _ = try await second.value
            Issue.record("expected presentationFailed")
        } catch ShareError.presentationFailed(let detail) {
            #expect(detail == FailureDetail(domain: "D", code: 7))
        }
    }

    /// A late callback of an earlier request's service does not end the current request.
    @Test func aCallbackOfAnEarlierServiceIsDropped() async throws {
        let presenter = SharePickerPresenter()
        let earlier = service()
        let first = Task { @MainActor in try await presenter.performForTesting(service: { earlier }) }
        await waitUntil { presenter.stageForTesting == .performing }
        presenter.sharingService(earlier, didShareItems: [])
        _ = try await first.value

        let current = service()
        let second = Task { @MainActor in try await presenter.performForTesting(service: { current }) }
        await waitUntil { presenter.stageForTesting == .performing }
        presenter.sharingService(earlier, didFailToShareItems: [], error: NSError(domain: "late", code: 1))
        await drainMainQueue(times: 3)
        #expect(presenter.stageForTesting == .performing)

        presenter.sharingService(current, didShareItems: [])
        #expect(try await second.value.completed)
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
