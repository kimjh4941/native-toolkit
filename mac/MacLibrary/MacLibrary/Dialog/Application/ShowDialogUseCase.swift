//
//  ShowDialogUseCase.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ShowDialogUseCase")

/// The checks of a dialog request before anything is presented (Swift design 8.1.1): the title,
/// the buttons, the default button and the icon. Pure: no AppKit, any thread.
struct ShowDialogUseCase: Sendable {

    /// The error to complete with, or `nil` when the request may be presented.
    func validate(_ request: DialogRequest) -> DialogError? {
        logger.debug("[validate] kind: \(request.logName, privacy: .public)")
        let error = check(request)
        if let error {
            logger.error("[validate] kind: \(request.logName, privacy: .public), error: \(error.logName, privacy: .public)")
        }
        return error
    }

    private func check(_ request: DialogRequest) -> DialogError? {
        switch request {
        case .alert(let title, _, _, let buttons, _, let icon, _):
            guard !title.isEmpty else { return .invalidConfiguration("Title cannot be null or empty.") }
            guard !buttons.isEmpty else { return .noButtons }
            guard buttons.filter(\.isDefault).count <= 1 else {
                return .invalidConfiguration("Multiple default buttons provided for the dialog.")
            }
            if let icon, case .failure(let error) = icon.validateIconConfiguration() {
                return error
            }
            return nil
        case .openPanel(let title, _, _), .savePanel(let title, _, _, _, _):
            guard !title.isEmpty else { return .invalidConfiguration("title cannot be empty") }
            return nil
        }
    }
}
