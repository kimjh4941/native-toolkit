//
//  MacDialogManagerTests.swift
//  MacLibraryTests
//
import Foundation
import Testing
@testable import MacLibrary

/// Completion contract of the paths that fail before anything is presented (stage 0e: the
/// completion is `@MainActor @Sendable` and arrives on the main queue, once, asynchronously).
///
/// Only configuration errors are used (including an icon that fails validation), so no alert or
/// panel is created and nothing appears on screen. The presenting paths are covered by the sample's UI tests.
struct MacDialogManagerTests {

    private let okButton = DialogButton(title: "OK", isDefault: true)

    @Test func showDialogEmptyTitleCompletesOnMainOnceFromBackground() async throws {
        let options = DialogOptions(alertStyle: .informational, buttons: [okButton])
        let flags = try await MainThreadCallRecorder.run { recorder in
            MacDialogManager.shared.showDialog(title: "", options: options) { result in
                if case .failure(.invalidConfiguration) = result {} else { Issue.record("Expected invalidConfiguration, got \(result)") }
                recorder.record()
            }
        }
        #expect(flags == [true])
    }

    @Test func showDialogNoButtonsCompletesOnMainOnceFromBackground() async throws {
        let options = DialogOptions(alertStyle: .informational, buttons: [])
        let flags = try await MainThreadCallRecorder.run { recorder in
            MacDialogManager.shared.showDialog(title: "Title", options: options) { result in
                if case .failure(.noButtons) = result {} else { Issue.record("Expected noButtons, got \(result)") }
                recorder.record()
            }
        }
        #expect(flags == [true])
    }

    @Test func showDialogTwoDefaultButtonsCompletesOnMainOnceFromBackground() async throws {
        let options = DialogOptions(alertStyle: .warning, buttons: [okButton, DialogButton(title: "Also", isDefault: true)])
        let flags = try await MainThreadCallRecorder.run { recorder in
            MacDialogManager.shared.showDialog(title: "Title", options: options) { result in
                if case .failure(.invalidConfiguration) = result {} else { Issue.record("Expected invalidConfiguration, got \(result)") }
                recorder.record()
            }
        }
        #expect(flags == [true])
    }

    @Test func showOpenDialogEmptyTitleCompletesOnMainOnceFromBackground() async throws {
        let flags = try await MainThreadCallRecorder.run { recorder in
            MacDialogManager.shared.showOpenDialog(title: "") { result in
                if case .failure(.invalidConfiguration) = result {} else { Issue.record("Expected invalidConfiguration, got \(result)") }
                recorder.record()
            }
        }
        #expect(flags == [true])
    }

    /// An icon configuration that fails validation (a system symbol without a value) is reported
    /// before anything is presented.
    @Test func showDialogInvalidIconCompletesOnMainOnceFromBackground() async throws {
        let options = DialogOptions(alertStyle: .informational, buttons: [okButton],
                                    icon: IconConfiguration(type: .systemSymbol))
        let flags = try await MainThreadCallRecorder.run { recorder in
            MacDialogManager.shared.showDialog(title: "Title", options: options) { result in
                if case .failure(.invalidConfiguration) = result {} else { Issue.record("Expected invalidConfiguration, got \(result)") }
                recorder.record()
            }
        }
        #expect(flags == [true])
    }

    @MainActor
    @Test func showDialogInvalidIconIsAsynchronousOnMain() async throws {
        let options = DialogOptions(alertStyle: .informational, buttons: [okButton],
                                    icon: IconConfiguration(type: .systemSymbol))
        let returned = Captured<Bool>()
        let deliveredAfterReturn = Captured<Bool>()
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            MacDialogManager.shared.showDialog(title: "Title", options: options) { result in
                if case .failure(.invalidConfiguration) = result {} else { Issue.record("Expected invalidConfiguration, got \(result)") }
                deliveredAfterReturn.value = returned.value ?? false
                continuation.resume()
            }
            returned.value = true
        }
        #expect(deliveredAfterReturn.value == true)
    }

    /// Called on the main actor, the early failure is not delivered before `showDialog` returns
    /// (before 0e it was delivered synchronously on the calling thread).
    @MainActor
    @Test func showDialogEarlyFailureIsAsynchronousOnMain() async throws {
        let options = DialogOptions(alertStyle: .informational, buttons: [])
        let returned = Captured<Bool>()
        let deliveredAfterReturn = Captured<Bool>()
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            MacDialogManager.shared.showDialog(title: "Title", options: options) { _ in
                deliveredAfterReturn.value = returned.value ?? false
                continuation.resume()
            }
            returned.value = true
        }
        #expect(deliveredAfterReturn.value == true)
    }
}
