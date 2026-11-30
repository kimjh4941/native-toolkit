//
//  NotificationDomainError.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//

/// Domain errors that can occur during notification operations.
///
/// Use `errorCode` and `errorMessage` to convert to the public bridge return format
/// `(isSuccess: Bool, errorCode: Int, errorMessage: String?)`.
///
/// A failed system API is reported with its ``FailureDetail`` (the `NSError` domain and code),
/// never with the system error itself (since 2.0.0).
///
/// - Note: Success is represented as `errorCode == 0` and `errorMessage == nil`.
public enum NotificationDomainError: Error {
    /// The current OS version does not meet the minimum requirement.
    case unsupportedOS(minimum: String)
    /// The user has denied notification permission.
    case permissionDenied
    /// Requesting notification permission failed.
    case permissionRequestFailed(underlying: FailureDetail)
    /// The library's notification delegate has not been installed in this process
    /// (``MacNotificationManager/installDelegate()``): no event can arrive.
    case delegateNotInstalled
    /// The process has no app bundle (a command line tool): notifications are unavailable, and the
    /// notification center was not touched (since 2.0.0).
    case unavailableInProcess
    /// ``PresenterSelection/foreground`` was given and the app is not in the foreground (since 2.0.0).
    case notForeground
    /// The notification content is invalid.
    case invalidContent(reason: String)
    /// The trigger configuration is invalid.
    case invalidTrigger(reason: String)
    /// The category configuration is invalid.
    case invalidCategory(reason: String)
    /// The userInfo uses the key the library reserves for its own notifications
    /// (`com.jonghyunkim.nativetoolkit`; since 2.0.0).
    case invalidUserInfo
    /// Adding a notification request failed.
    case addFailed(underlying: FailureDetail)
    /// Setting the badge count failed.
    case setBadgeFailed(underlying: FailureDetail)
    /// Opening notification settings failed.
    case openSettingsFailed(underlying: FailureDetail)

    /// Numeric error code used in the C Bridge return contract.
    public var errorCode: Int {
        switch self {
        case .unsupportedOS:           return 1001
        case .permissionDenied:        return 1002
        case .permissionRequestFailed: return 1003
        case .delegateNotInstalled:    return 1006
        case .unavailableInProcess:    return 1007
        case .notForeground:           return 1008
        case .invalidContent:          return 1101
        case .invalidTrigger:          return 1102
        case .invalidCategory:         return 1103
        case .invalidUserInfo:         return 1105
        case .addFailed:               return 1201
        case .setBadgeFailed:          return 1204
        case .openSettingsFailed:      return 1205
        }
    }

    /// Whether this is the ``invalidCategory(reason:)`` of a category change that was written but not seen when the
    /// categories were read back (it may still be applied), as opposed to a check that failed before anything was
    /// written (since 2.0.0; the C interface reports the two apart: C ABI design part 2, MP2-16 (4), MP2-23).
    public var isCategoryNotReadBack: Bool {
        guard case .invalidCategory(let reason) = self else { return false }
        return reason == Self.notReadBackReason
    }

    /// The reason of ``invalidCategory(reason:)`` when a category change was written but reading the categories back
    /// did not show it (it may still be applied). Domain's own value: the category queue (Data) throws it, and
    /// ``isCategoryNotReadBack`` reads it (stage 1b review v2, Claude B-2; MP2-23).
    static let notReadBackReason = "notReadBack: the change was written, but reading the categories back did not show it; it may still be applied"

    /// Human-readable error message used in the C Bridge return contract.
    public var errorMessage: String {
        switch self {
        case .unsupportedOS(let minimum):
            return "Unsupported OS. Requires \(minimum) or later."
        case .permissionDenied:
            return "Notification permission denied."
        case .permissionRequestFailed:
            return "Failed to request notification permission."
        case .delegateNotInstalled:
            return "The library's notification delegate is not installed; call installDelegate() first."
        case .unavailableInProcess:
            return "Notifications are unavailable in a process without an app bundle."
        case .notForeground:
            return "The app is not in the foreground."
        case .invalidContent(let reason):
            return "Invalid notification content: \(reason)"
        case .invalidTrigger(let reason):
            return "Invalid notification trigger: \(reason)"
        case .invalidCategory(let reason):
            return "Invalid notification category: \(reason)"
        case .invalidUserInfo:
            return "The userInfo uses the key reserved by the library (com.jonghyunkim.nativetoolkit)."
        case .addFailed:
            return "Failed to add notification request."
        case .setBadgeFailed:
            return "Failed to set badge count."
        case .openSettingsFailed:
            return "Failed to open notification settings."
        }
    }

    /// The case name without its value, for the logs.
    var logName: String {
        switch self {
        case .unsupportedOS: return "unsupportedOS"
        case .permissionDenied: return "permissionDenied"
        case .permissionRequestFailed: return "permissionRequestFailed"
        case .delegateNotInstalled: return "delegateNotInstalled"
        case .unavailableInProcess: return "unavailableInProcess"
        case .notForeground: return "notForeground"
        case .invalidContent: return "invalidContent"
        case .invalidTrigger: return "invalidTrigger"
        case .invalidCategory: return "invalidCategory"
        case .invalidUserInfo: return "invalidUserInfo"
        case .addFailed: return "addFailed"
        case .setBadgeFailed: return "setBadgeFailed"
        case .openSettingsFailed: return "openSettingsFailed"
        }
    }
}
