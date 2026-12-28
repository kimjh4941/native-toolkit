//
//  SharePickerPresenterTests.swift
//  MacLibraryTests
//
import AppKit
import Foundation
import Testing
@testable import MacLibrary

/// Verifies the busy-guard that protects the presenter's single `continuation` slot from being
/// overwritten by a concurrent `presentPicker`/`performService` call (regression test for the
/// continuation-overwrite finding from the implementation review).
///
/// Uses `beginInFlightForTesting()`/`resumeInFlightForTesting(_:)` (module-internal test helpers)
/// to simulate an in-flight operation without depending on real AppKit UI (no window/anchor is
/// available in the test process).
struct SharePickerPresenterTests {

    @Test func presentPickerThrowsAlreadyInProgressWhenBusy() async throws {
        let presenter = SharePickerPresenter()
        let inFlight = Task { try? await presenter.beginInFlightForTesting() }
        await waitUntil { presenter.isInFlightForTesting }

        do {
            // The busy-guard throws before the anchor is used (the view is never shown).
            let target = await MainActor.run { ShareAnchorTarget(view: NSView(), rect: .zero) }
            _ = try await presenter.presentPicker(items: ["x"], excludedServiceTitles: [], target: target, pickerClosed: {})
            Issue.record("Expected presentPicker to throw .alreadyInProgress")
        } catch let error as ShareError {
            #expect(error.errorCode == ShareError.alreadyInProgress.errorCode)
        } catch {
            Issue.record("Expected ShareError.alreadyInProgress, got \(error)")
        }

        await presenter.resumeInFlightForTesting(ShareResult(completed: true, serviceName: nil))
        _ = await inFlight.value
    }

    /// Stage 0f: `SharePickerPresenter` is a main actor `NSObject` subclass without an `isolated
    /// deinit`, so Swift 6 puts no main actor check in its `dealloc`, and creating and releasing
    /// one off the main thread does not stop the process (the repository creates it from any
    /// context through the nonisolated `init`).
    @Test func creatingAndReleasingOffMainDoesNotStop() async {
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            Thread {
                _ = SharePickerPresenter()
                continuation.resume()
            }.start()
        }
    }

    @Test func performServiceThrowsAlreadyInProgressWhenBusy() async throws {
        let presenter = SharePickerPresenter()
        let inFlight = Task { try? await presenter.beginInFlightForTesting() }
        await waitUntil { presenter.isInFlightForTesting }

        do {
            _ = try await presenter.performService(items: ["x"],
                                                   serviceName: "com.apple.share.Mail.compose",
                                                   recipients: [],
                                                   subject: nil)
            Issue.record("Expected performService to throw .alreadyInProgress")
        } catch let error as ShareError {
            #expect(error.errorCode == ShareError.alreadyInProgress.errorCode)
        } catch {
            Issue.record("Expected ShareError.alreadyInProgress, got \(error)")
        }

        await presenter.resumeInFlightForTesting(ShareResult(completed: true, serviceName: nil))
        _ = await inFlight.value
    }
}
