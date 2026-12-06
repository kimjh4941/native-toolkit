//
//  DialogResponseMapper.swift
//  MacLibrary
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "DialogResponseMapper")

/// What `runModal()` returned, turned into the request's result (Swift design 8.1.5, SW-5, SW-9).
///
/// Used only while the request box is open: a closed box means the library cancelled the request,
/// and its completion was delivered at the cancellation, whatever `runModal()` returns.
enum DialogResponseResult: Equatable {
    case answer(DialogAnswer)
    /// The app or the system ended the modal session (`abortModal`, `stopModal`).
    case cancelledBySystem
    /// A value the library does not know (also the code of `stopModal(withCode:)`).
    case executionFailed

    var logName: String {
        switch self {
        case .answer(let answer): return "answer(\(answer.logName))"
        case .cancelledBySystem: return "cancelledBySystem"
        case .executionFailed: return "executionFailed"
        }
    }
}

/// The table of 8.1.5. Pure (only the `ModalResponse` constants of AppKit), so the tests check
/// every row without showing anything.
enum DialogResponseMapper {
    private static let firstButton = NSApplication.ModalResponse.alertFirstButtonReturn.rawValue
    private static let abort = NSApplication.ModalResponse.abort.rawValue
    private static let stop = NSApplication.ModalResponse.stop.rawValue
    private static let cancel = NSApplication.ModalResponse.cancel.rawValue
    private static let ok = NSApplication.ModalResponse.OK.rawValue

    /// An alert: `alertFirstButtonReturn + n` for its `n`-th button (counted, not clamped).
    static func alert(response: Int, buttonTitles: [String], suppressionChecked: Bool) -> DialogResponseResult {
        logger.debug("[alert] response: \(response, privacy: .public), buttons: \(buttonTitles.count, privacy: .public), suppressionChecked: \(suppressionChecked, privacy: .public)")
        let index = response - firstButton
        if index >= 0, index < buttonTitles.count {
            return .answer(.button(index: index, title: buttonTitles[index], suppressionChecked: suppressionChecked))
        }
        if response == abort || response == stop || response == cancel {
            return .cancelledBySystem
        }
        return .executionFailed
    }

    /// An open panel. `paths` and `directory` are read from the panel only for `.OK`.
    static func openPanel(response: Int, paths: () -> [String], directory: () -> String) -> DialogResponseResult {
        logger.debug("[openPanel] response: \(response, privacy: .public)")
        switch response {
        case ok: return .answer(.openPanel(paths: paths(), directory: directory()))
        case cancel: return .answer(.openPanel(paths: [], directory: ""))
        case abort, stop: return .cancelledBySystem
        default: return .executionFailed
        }
    }

    /// A save panel. `path` is read from the panel only for `.OK`; `.OK` without a URL fails.
    static func savePanel(response: Int, path: () -> String?) -> DialogResponseResult {
        logger.debug("[savePanel] response: \(response, privacy: .public)")
        switch response {
        case ok:
            guard let path = path() else { return .executionFailed }
            return .answer(.savePanel(path: path))
        case cancel: return .answer(.savePanel(path: nil))
        case abort, stop: return .cancelledBySystem
        default: return .executionFailed
        }
    }
}
