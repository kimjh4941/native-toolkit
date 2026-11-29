//
//  ShareError.swift
//  MacLibrary
//

import Foundation

/// Errors that can occur during a share operation.
///
/// Use `errorCode` and `errorMessage` to convert to the public bridge return format
/// `(isSuccess: Bool, completed: Bool, serviceName: String?, errorMessage: String?)`.
public enum ShareError: Error {
    /// No shareable items were provided (empty or all invalid).
    case noValidItems
    /// A shared URL string could not be parsed.
    /// - Parameter value: The invalid URL string.
    case invalidURL(String)
    /// The image at the given path could not be loaded.
    /// - Parameter path: The file path that failed to load.
    case imageLoadFailed(path: String)
    /// The file at the given path does not exist.
    /// - Parameter path: The missing file path.
    case fileNotFound(path: String)
    /// No key window / view was available to anchor the sharing picker (the 1.x entry points), or
    /// the view of ``ShareAnchor/view(_:rect:)`` was `nil`.
    case noAnchorView
    /// The requested named service is unknown or cannot share the items.
    /// - Parameter name: The requested service name.
    case serviceUnavailable(name: String)
    /// Another share operation (picker or direct service) is already in progress on the
    /// same presenter instance.
    case alreadyInProgress
    /// The share failed with a system error.
    /// - Parameter detail: The domain and code of the system error.
    case presentationFailed(FailureDetail)
    /// An item that cannot be shared (reported by the C interface for an item it cannot read;
    /// 2.0.0).
    case invalidItem
    /// ``PresenterSelection/foreground``: the app is not in the foreground (2.0.0).
    case notForeground
    /// No window to anchor the picker on: none found, a modal window of the app is open, or
    /// ``PresenterSelection/applicationModal`` was given (2.0.0, the new entry points).
    case noPresenter
    /// The sharing service went away without reporting a result (2.0.0).
    case cancelledBySystem

    /// Numeric error code used in the C Bridge return contract (diagnostics / future use).
    public var errorCode: Int {
        switch self {
        case .noValidItems:         return 1401
        case .invalidURL:           return 1402
        case .imageLoadFailed:      return 1403
        case .fileNotFound:         return 1404
        case .noAnchorView:         return 1405
        case .serviceUnavailable:   return 1406
        case .presentationFailed:   return 1407
        case .alreadyInProgress:    return 1408
        case .invalidItem:          return 1409
        case .notForeground:        return 1410
        case .noPresenter:          return 1411
        case .cancelledBySystem:    return 1412
        }
    }

    /// Human-readable error message used in the C Bridge return contract.
    public var errorMessage: String {
        switch self {
        case .noValidItems:
            return "No shareable items were provided."
        case .invalidURL(let value):
            return "Invalid URL: \(value)."
        case .imageLoadFailed(let path):
            return "Failed to load image at path: \(path)."
        case .fileNotFound(let path):
            return "File not found at path: \(path)."
        case .noAnchorView:
            return "No key window available to anchor the sharing picker."
        case .serviceUnavailable(let name):
            return "Sharing service unavailable: \(name)."
        case .alreadyInProgress:
            return "A share operation is already in progress."
        case .presentationFailed(let detail):
            return "Failed to share: \(detail.domain) \(detail.code)."
        case .invalidItem:
            return "An item cannot be shared."
        case .notForeground:
            return "The app is not in the foreground."
        case .noPresenter:
            return "No window to anchor the sharing picker."
        case .cancelledBySystem:
            return "The sharing service ended without a result."
        }
    }

    /// The case name without its value, for the logs (URLs, paths and service names are not logged).
    var logName: String {
        switch self {
        case .noValidItems: return "noValidItems"
        case .invalidURL: return "invalidURL"
        case .imageLoadFailed: return "imageLoadFailed"
        case .fileNotFound: return "fileNotFound"
        case .noAnchorView: return "noAnchorView"
        case .serviceUnavailable: return "serviceUnavailable"
        case .alreadyInProgress: return "alreadyInProgress"
        case .presentationFailed: return "presentationFailed"
        case .invalidItem: return "invalidItem"
        case .notForeground: return "notForeground"
        case .noPresenter: return "noPresenter"
        case .cancelledBySystem: return "cancelledBySystem"
        }
    }
}

extension ShareError: LocalizedError {
    public var errorDescription: String? { errorMessage }
}
