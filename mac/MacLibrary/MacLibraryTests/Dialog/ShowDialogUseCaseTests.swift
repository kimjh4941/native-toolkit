//
//  ShowDialogUseCaseTests.swift
//  MacLibraryTests
//

import AppKit
import Foundation
import Testing
@testable import MacLibrary

/// The checks before presentation (Swift design 8.1.1), the conversion of the 1.x `DialogOptions`
/// (8.1.2, SW-8) and the help delegate's lifetime (6.2). No alert or panel is created.
struct ShowDialogUseCaseTests {

    private let useCase = ShowDialogUseCase()
    private let ok = DialogButton(title: "OK", isDefault: true)

    private func alert(title: String = "Title", buttons: [DialogButton], icon: IconConfiguration? = nil) -> DialogRequest {
        .alert(title: title, message: nil, style: .informational, buttons: buttons, suppression: nil, icon: icon, onHelp: nil)
    }

    private func name(_ error: DialogError?) -> String? { error?.logName }

    @Test func aValidAlertPasses() {
        #expect(useCase.validate(alert(buttons: [ok, DialogButton(title: "Cancel")])) == nil)
    }

    @Test func theAlertChecks() {
        #expect(name(useCase.validate(alert(title: "", buttons: [ok]))) == "invalidConfiguration")
        #expect(name(useCase.validate(alert(buttons: []))) == "noButtons")
        #expect(name(useCase.validate(alert(buttons: [ok, DialogButton(title: "B", isDefault: true)]))) == "invalidConfiguration")
        #expect(name(useCase.validate(alert(buttons: [ok], icon: IconConfiguration(type: .systemSymbol)))) == "invalidConfiguration")
    }

    /// The save panel checks its title too (since 2.0.0; 8.1.4).
    @Test func bothPanelsNeedATitle() {
        #expect(name(useCase.validate(.openPanel(title: "", message: nil, options: OpenDialogOptions()))) == "invalidConfiguration")
        #expect(name(useCase.validate(.savePanel(title: "", message: nil, nameFieldStringValue: nil,
                                                 allowedContentTypes: nil, directoryURL: nil))) == "invalidConfiguration")
        #expect(useCase.validate(.openPanel(title: "Open", message: nil, options: OpenDialogOptions())) == nil)
        #expect(useCase.validate(.savePanel(title: "Save", message: nil, nameFieldStringValue: nil,
                                            allowedContentTypes: nil, directoryURL: nil)) == nil)
    }

    @Test func theErrorCodesAreStable() {
        let errors: [DialogError] = [.invalidConfiguration("x"), .noButtons, .noPresenter, .notForeground, .cancelled,
                                     .cancelledBySystem, .invalidRequest, .executionFailed(nil)]
        #expect(errors.map(\.errorCode) == Array(1301...1308))
        // The description of a system failure holds its domain and code only.
        #expect(DialogError.executionFailed(FailureDetail(domain: "D", code: 7)).localizedDescription == "Dialog execution failed: D 7")
    }

    @Test func theOptionsBecomeAnAlertRequest() {
        var options = DialogOptions(alertStyle: .critical, buttons: [ok], showsHelp: true, showsSuppressionButton: true,
                                    suppressionButtonTitle: "Never")
        #expect(options.onHelp == nil)
        options.onHelp = {}
        guard case .alert(let title, let message, let style, let buttons, let suppression, let icon, let onHelp)
                = options.request(title: "T", message: "M") else {
            Issue.record("not an alert")
            return
        }
        #expect(title == "T")
        #expect(message == "M")
        #expect(style == .critical)
        #expect(buttons.map(\.title) == ["OK"])
        #expect(suppression?.title == "Never")
        #expect(icon == nil)
        #expect(onHelp != nil)

        let plain = DialogOptions(alertStyle: .warning, buttons: [ok]).request(title: "T", message: nil)
        guard case .alert(_, _, .warning, _, nil, _, nil) = plain else {
            Issue.record("expected a warning alert without suppression and help handler")
            return
        }
    }

    @Test func theStylesMapBothWays() {
        for style in [DialogStyle.informational, .warning, .critical] {
            #expect(DialogStyle(style.alertStyle) == style)
        }
    }

    /// The deprecated property is always false (SW-8), whatever the initializer was given.
    @available(*, deprecated)
    @Test func helpButtonPressedIsAlwaysFalse() {
        let result = DialogResult(buttonIndex: 0, buttonTitle: "OK", suppressionButtonState: false,
                                  helpButtonPressed: true, isSuccess: true)
        #expect(result.helpButtonPressed == false)
    }

    /// The help delegate is not main-actor isolated: created and freed on a background thread, it
    /// does not stop the process (Swift design 6.2; no `isolated deinit`).
    @Test func theHelpDelegateCanBeFreedOffTheMainThread() async {
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            Thread.detachNewThread {
                autoreleasepool {
                    var delegate: AlertHelpDelegate? = AlertHelpDelegate(box: RequestBox(), onHelp: {})
                    #expect(delegate != nil)
                    delegate = nil
                }
                continuation.resume()
            }
        }
    }
}
