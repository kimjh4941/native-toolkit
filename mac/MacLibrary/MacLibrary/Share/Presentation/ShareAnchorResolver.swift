//
//  ShareAnchorResolver.swift
//  MacLibrary
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ShareAnchorResolver")

/// The window and view a picker is attached to (Swift design 6.3.1, SW-10, 20.4).
@MainActor
enum ShareAnchorResolver {
    static func resolve(_ selection: PresenterSelection, _ anchor: ShareAnchor,
                        environment: any PresenterEnvironment = AppKitPresenterEnvironment.shared) -> Result<ShareAnchorTarget, ShareError> {
        logger.debug("[resolve] presenter: \(selection.logName, privacy: .public), anchor: \(anchor.logName, privacy: .public)")
        switch anchor {
        case .presenter:
            switch PresenterResolver.resolve(selection, for: .share, environment: environment) {
            case .window(let window):
                guard let view = (window as? NSWindow)?.contentView else { return .failure(.noPresenter) }
                return .success(ShareAnchorTarget(view: view, rect: view.bounds))
            case .failed(let failure):
                return .failure(ShareError(failure))
            case .applicationModal:
                return .failure(.noPresenter)
            }
        case .view(let provider, let rect):
            if case .applicationModal = selection.kind { return .failure(.noPresenter) }
            guard let view = provider() else { return .failure(.noAnchorView) }
            let requiringForeground: Bool
            if case .foreground = selection.kind { requiringForeground = true } else { requiringForeground = false }
            // The view's window is the one checked, also when the selection would choose another.
            switch PresenterResolver.resolve(window: view.window, requiringForeground: requiringForeground,
                                             for: .share, environment: environment) {
            case .window:
                return .success(ShareAnchorTarget(view: view, rect: rect ?? view.bounds))
            case .failed(let failure):
                return .failure(ShareError(failure))
            case .applicationModal:
                return .failure(.noPresenter)
            }
        }
    }
}

extension ShareError {
    init(_ failure: PresenterFailure) {
        switch failure {
        case .notForeground: self = .notForeground
        case .noPresenter: self = .noPresenter
        }
    }

    /// Any error of the share path as a `ShareError` (a system error keeps its domain and code).
    static func from(_ error: any Error) -> ShareError {
        (error as? ShareError) ?? .presentationFailed(FailureDetail(systemError: error))
    }

    /// The error of the 1.x entry points: no window is `noAnchorView`, as before 2.0.0.
    static func legacy(_ error: ShareError) -> ShareError {
        if case .noPresenter = error { return .noAnchorView }
        return error
    }
}
