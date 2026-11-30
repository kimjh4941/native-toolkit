//
//  NotificationMapping.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary
import UserNotifications

/// The pure conversions of Notification.h (C ABI design part 2, 6.3; MP2-21, MP2-13): the trigger, the category and
/// the identifiers, on the calling thread and before anything is registered, and the pre-check of the permission that
/// `show_async`, `update_async` and `schedule_async` make before `add` (TB-6). Every struct is read with `reserved:`
/// naming its 32-bit reserved fields but `reserved0`; a reserved byte array is checked here. A flag is true when it is
/// not 0. Identifiers, titles and texts may be the user's: only whether they are there is logged.
enum NotificationMapping {
    private static func rejected<Value>(_ reason: StaticString) throws(EntryError) -> Value {
        CApiLog.notification.error("[rejected] \(reason, privacy: .public)")
        throw .invalidParameter
    }

    private static func zero<Bytes>(_ bytes: Bytes) -> Bool {
        withUnsafeBytes(of: bytes) { $0.allSatisfy { $0 == 0 } }
    }

    // MARK: - The process (MP1-7)

    /// Whether this process may reach the notification center: the judgement of `MacLibrary`'s `NotificationProcess`
    /// (internal there), an identifier and an `.app` folder. The functions that can reach the center return
    /// NOT_SUPPORTED without it (part 2, 6.3).
    static func processHasAppBundle(_ bundle: Bundle = .main) -> Bool {
        let result = bundle.bundleIdentifier != nil && bundle.bundleURL.pathExtension == "app"
        CApiLog.notification.debug("[processHasAppBundle] result: \(result ? "app" : "notApp", privacy: .public)")
        return result
    }

    // MARK: - Trigger (the table of 6.3, MP2-21)

    /// NULL and zero-filled are IMMEDIATE (`show_async`, `update_async`).
    static func trigger(_ pointer: UnsafePointer<ntk_notification_trigger>?) throws(EntryError) -> NotificationTrigger {
        CApiLog.notification.debug("[trigger] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        guard let raw = try StructReader.readIfPresent(pointer, reserved: []) else { return .immediate }
        return try trigger(from: raw)
    }

    /// The trigger of `schedule_async`: IMMEDIATE, NULL and zero-filled among it, is INVALID_PARAMETER at the entry
    /// (AP-19), where Swift's `schedule` completes with `invalidTrigger`.
    static func scheduledTrigger(_ pointer: UnsafePointer<ntk_notification_trigger>?) throws(EntryError) -> NotificationTrigger {
        CApiLog.notification.debug("[scheduledTrigger] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        let value = try trigger(pointer)
        guard case .immediate = value else { return value }
        return try rejected("the trigger of schedule is IMMEDIATE")
    }

    /// `kind` decides which fields are read; the others are not. Every row of 6.3: what would stop the process in
    /// the system (NaN, a repeat below 60 s) and what the C entry alone refuses (infinity, a calendar without a field,
    /// an unknown bit, a value out of range).
    static func trigger(from raw: ntk_notification_trigger) throws(EntryError) -> NotificationTrigger {
        CApiLog.notification.debug("[trigger] kind: \(raw.kind, privacy: .public), repeats: \(raw.repeats != 0, privacy: .public)")
        guard zero(raw.reserved1) else { return try rejected("a reserved byte of the trigger") }
        let repeats = raw.repeats != 0
        switch Int(raw.kind) {
        case Int(NTK_NOTIFICATION_TRIGGER_IMMEDIATE):
            return .immediate
        case Int(NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL):
            let seconds = raw.seconds
            guard !seconds.isNaN else { return try rejected("the interval is NaN") }
            guard seconds.isFinite else { return try rejected("the interval is infinite") }
            guard seconds > 0 else { return try rejected("the interval is not above 0") }
            if repeats {
                guard seconds >= 60 else { return try rejected("a repeating interval is below 60 seconds") }
            } else {
                guard seconds >= 1 else { return try rejected("an interval is below 1 second") }
            }
            let trigger = NotificationTrigger.timeInterval(seconds: seconds, repeats: repeats)
            // What is left passes Swift's check too; a newer rule there would be caught here.
            guard trigger.isValid else { return try rejected("the library refuses the interval") }
            return trigger
        case Int(NTK_NOTIFICATION_TRIGGER_CALENDAR):
            return .calendar(dateComponents: try dateComponents(raw), repeats: repeats)
        default:
            return try rejected("the trigger kind is out of range")
        }
    }

    /// The calendar fields of the header, with the range of each (`nil`: any value).
    private static let calendarFields: [(bit: UInt32, range: ClosedRange<Int32>?)] = [
        (UInt32(NTK_NOTIFICATION_CALENDAR_YEAR), nil),
        (UInt32(NTK_NOTIFICATION_CALENDAR_MONTH), 1...12),
        (UInt32(NTK_NOTIFICATION_CALENDAR_DAY), 1...31),
        (UInt32(NTK_NOTIFICATION_CALENDAR_HOUR), 0...23),
        (UInt32(NTK_NOTIFICATION_CALENDAR_MINUTE), 0...59),
        (UInt32(NTK_NOTIFICATION_CALENDAR_SECOND), 0...59),
        (UInt32(NTK_NOTIFICATION_CALENDAR_WEEKDAY), 1...7),
    ]

    /// The fields whose bit is set, and only those: 0 o'clock and "not set" differ.
    private static func dateComponents(_ raw: ntk_notification_trigger) throws(EntryError) -> DateComponents {
        let fields = raw.calendar_fields
        CApiLog.notification.debug("[dateComponents] fields: \(fields, privacy: .public)")
        guard fields != 0 else { return try rejected("a calendar trigger without a field") }
        let known = calendarFields.reduce(UInt32(0)) { $0 | $1.bit }
        guard fields & ~known == 0 else { return try rejected("an unknown calendar bit") }
        let values = [raw.year, raw.month, raw.day, raw.hour, raw.minute, raw.second, raw.weekday]
        var set: [Int?] = []
        for (index, field) in calendarFields.enumerated() {
            guard fields & field.bit != 0 else {
                set.append(nil)
                continue
            }
            if let range = field.range, !range.contains(values[index]) {
                return try rejected("a calendar value out of range")
            }
            set.append(Int(values[index]))
        }
        return DateComponents(year: set[0], month: set[1], day: set[2], hour: set[3], minute: set[4], second: set[5], weekday: set[6])
    }

    // MARK: - Category (OP-35, OP-36)

    /// `ntk_notification_category`: an id of 1 to 64 characters (as `registerCategory` checks it), and its actions
    /// (NULL when there is none). An action's id and title are required and its id not empty; a placeholder without
    /// text input is INVALID_PARAMETER, since it would be dropped.
    static func category(_ pointer: UnsafePointer<ntk_notification_category>?) throws(EntryError) -> NotificationCategory {
        CApiLog.notification.debug("[category] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        let raw = try StructReader.read(pointer, reserved: [])
        let identifier = try categoryIdentifier(raw.id)
        var actions: [NotificationAction] = []
        for element in try StructReader.readArray(raw.actions, count: raw.action_count, reserved: []) {
            guard zero(element.reserved1) else { return try rejected("a reserved byte of an action") }
            let isTextInput = element.is_text_input != 0
            let placeholder = try CApiString.optional(element.text_input_placeholder)
            guard isTextInput || placeholder == nil else { return try rejected("a placeholder without text input") }
            actions.append(NotificationAction(id: try requiredIdentifier(element.id), title: try CApiString.required(element.title),
                                              isForeground: element.is_foreground != 0, isTextInput: isTextInput,
                                              textInputPlaceholder: placeholder))
        }
        CApiLog.notification.debug("[category] actions: \(actions.count, privacy: .public)")
        return NotificationCategory(id: identifier, actions: actions)
    }

    /// A category's id: 1 to 64 characters (`remove_category_async` takes it too).
    static func categoryIdentifier(_ text: UnsafePointer<CChar>?) throws(EntryError) -> String {
        CApiLog.notification.debug("[categoryIdentifier] text: \(text == nil ? "nil" : "provided", privacy: .public)")
        let value = try requiredIdentifier(text)
        guard value.count <= 64 else { return try rejected("a category id above 64 characters") }
        return value
    }

    /// NULL and "" are rejected: an empty identifier leaves nothing (the identifier of `update_async`, the
    /// notification and action ids).
    static func requiredIdentifier(_ text: UnsafePointer<CChar>?) throws(EntryError) -> String {
        CApiLog.notification.debug("[requiredIdentifier] text: \(text == nil ? "nil" : "provided", privacy: .public)")
        let value = try CApiString.required(text)
        guard !value.isEmpty else { return try rejected("an identifier is empty") }
        return value
    }

    // MARK: - The pre-check of MP2-13 (used by TB-6)

    /// Whether `add` may be called for `show_async`, `update_async` and `schedule_async`: only `authorized` and
    /// `provisional` (TM-1 G2-1: without them `add` succeeds silently). `notDetermined`, `denied`, `unsupported` and a
    /// status this version does not know complete with PERMISSION_DENIED instead (part 2, MP2-13, 6.3). Swift's own
    /// `show`, `update` and `schedule` do not check (K-9).
    static func allowsAdding(_ status: NotificationAuthorizationStatus) -> Bool {
        CApiLog.notification.debug("[allowsAdding] status: \(String(describing: status), privacy: .public)")
        switch status {
        case .authorized, .provisional:
            return true
        case .notDetermined, .denied, .unsupported:
            return false
        @unknown default:
            CApiLog.notification.error("[allowsAdding] a status this version does not know")
            return false
        }
    }

    // MARK: - Permission (OP-22 to OP-24)

    /// The bits of `ntk_notification_permission_options` and the system's option of each.
    private static let permissionBits: [(bit: UInt32, option: UNAuthorizationOptions)] = [
        (UInt32(NTK_NOTIFICATION_PERMISSION_ALERT), .alert),
        (UInt32(NTK_NOTIFICATION_PERMISSION_SOUND), .sound),
        (UInt32(NTK_NOTIFICATION_PERMISSION_BADGE), .badge),
        (UInt32(NTK_NOTIFICATION_PERMISSION_PROVISIONAL), .provisional),
        (UInt32(NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS), .providesAppNotificationSettings),
    ]

    /// 0 is the library's default, alert, sound and badge; an unknown bit is INVALID_PARAMETER (part 2, 6.3). The
    /// header's bits are its own, not the system's raw values, so each is mapped.
    static func permissionOptions(_ bits: UInt32) throws(EntryError) -> UNAuthorizationOptions {
        CApiLog.notification.debug("[permissionOptions] bits: \(bits, privacy: .public)")
        let known = permissionBits.reduce(UInt32(0)) { $0 | $1.bit }
        guard bits & ~known == 0 else { return try rejected("an unknown permission bit") }
        guard bits != 0 else { return [.alert, .sound, .badge] }
        return permissionBits.reduce(into: UNAuthorizationOptions()) { options, entry in
            if bits & entry.bit != 0 { options.insert(entry.option) }
        }
    }

    /// The value of `ntk_notification_status_fn`. A status this version does not know is UNSUPPORTED, the header's
    /// value for "not applicable".
    static func status(of status: NotificationAuthorizationStatus) -> ntk_notification_authorization_status {
        CApiLog.notification.debug("[status] status: \(String(describing: status), privacy: .public)")
        switch status {
        case .notDetermined: return ntk_notification_authorization_status(NTK_NOTIFICATION_STATUS_NOT_DETERMINED)
        case .denied: return ntk_notification_authorization_status(NTK_NOTIFICATION_STATUS_DENIED)
        case .authorized: return ntk_notification_authorization_status(NTK_NOTIFICATION_STATUS_AUTHORIZED)
        case .provisional: return ntk_notification_authorization_status(NTK_NOTIFICATION_STATUS_PROVISIONAL)
        case .unsupported: return ntk_notification_authorization_status(NTK_NOTIFICATION_STATUS_UNSUPPORTED)
        @unknown default:
            CApiLog.notification.error("[status] a status this version does not know")
            return ntk_notification_authorization_status(NTK_NOTIFICATION_STATUS_UNSUPPORTED)
        }
    }

    // MARK: - Errors (11.2)

    /// 11.2. A failure that is not a `NotificationDomainError` is UNKNOWN. Only the value is logged: the payloads hold
    /// reasons and the system's detail.
    static func error(for failure: any Error, categoryChange: Bool = false) -> ntk_notification_error {
        guard let failure = failure as? NotificationDomainError else {
            CApiLog.notification.error("[error] not a NotificationDomainError: UNKNOWN")
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_UNKNOWN)
        }
        return error(for: failure, categoryChange: categoryChange)
    }

    /// The table of 11.2, by the case (`errorCode`), never by the reason's text.
    ///
    /// `invalidCategory` is two rows (MP2-16 (4)): INVALID_PARAMETER for the check, STORAGE_FAILED for "not read
    /// back". `categoryChange` is true for the completion of `register_category_async` and `remove_category_async`:
    /// their entries refuse every category and identifier the library's check refuses (an id of 1 to 64 characters,
    /// the same count as the library's), so an `invalidCategory` there is the read-back that did not show the change.
    /// MP2-23's `isCategoryNotReadBack` (TB-0b) is not in `MacLibrary` yet; this is the receiver's stand-in until it is.
    static func error(for failure: NotificationDomainError, categoryChange: Bool = false) -> ntk_notification_error {
        let value: Int
        switch failure.errorCode {
        case 1001: value = NTK_NOTIFICATION_ERROR_NOT_SUPPORTED            // unsupportedOS
        case 1002: value = NTK_NOTIFICATION_ERROR_PERMISSION_DENIED        // permissionDenied (not from the C paths)
        case 1003: value = NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED     // permissionRequestFailed
        case 1006: value = NTK_NOTIFICATION_ERROR_NOT_INITIALIZED          // delegateNotInstalled
        case 1007: value = NTK_NOTIFICATION_ERROR_NOT_SUPPORTED            // unavailableInProcess
        case 1008: value = NTK_NOTIFICATION_ERROR_NOT_FOREGROUND           // notForeground (not from the C paths: MP2-1)
        case 1101: value = NTK_NOTIFICATION_ERROR_INVALID_PARAMETER        // invalidContent
        case 1102: value = NTK_NOTIFICATION_ERROR_INVALID_PARAMETER        // invalidTrigger
        case 1103:                                                         // invalidCategory
            value = categoryChange ? NTK_NOTIFICATION_ERROR_STORAGE_FAILED : NTK_NOTIFICATION_ERROR_INVALID_PARAMETER
        case 1105: value = NTK_NOTIFICATION_ERROR_INVALID_PARAMETER        // invalidUserInfo
        case 1201: value = NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED       // addFailed
        case 1204: value = NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED   // setBadgeFailed
        case 1205: value = NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED      // openSettingsFailed
        default:
            CApiLog.notification.error("[error] an errorCode this version does not know: \(failure.errorCode, privacy: .public)")
            value = NTK_NOTIFICATION_ERROR_UNKNOWN
        }
        CApiLog.notification.debug("[error] errorCode: \(failure.errorCode, privacy: .public), categoryChange: \(categoryChange, privacy: .public), error: \(value, privacy: .public)")
        return ntk_notification_error(value)
    }

    // MARK: - Lists (OP-31, OP-32)

    /// Unix milliseconds, rounded down; -1 (the header's "no date") for a date that `Int64` cannot hold or that is
    /// negative.
    static func millis(of date: Date) -> Int64 {
        let value = (date.timeIntervalSince1970 * 1000).rounded(.down)
        guard let millis = Int64(exactly: value), millis >= 0 else { return -1 }
        return millis
    }

    static func entries(of notifications: [ScheduledNotification]) -> [NotificationListEntry] {
        CApiLog.notification.debug("[entries] scheduled count: \(notifications.count, privacy: .public)")
        return notifications.map { NotificationListEntry(identifier: $0.identifier, title: $0.title, body: $0.body, dateMillis: -1) }
    }

    static func entries(of notifications: [ActiveNotification]) -> [NotificationListEntry] {
        CApiLog.notification.debug("[entries] delivered count: \(notifications.count, privacy: .public)")
        return notifications.map {
            NotificationListEntry(identifier: $0.identifier, title: $0.title, body: $0.body, dateMillis: millis(of: $0.date))
        }
    }

    // MARK: - Events (OP-38 to OP-40)

    /// The userInfo of `_user_info_json`: one JSON object of the string values, keys sorted, slashes not escaped. The
    /// library has already taken out its own key and every value that is not a string (SW-20).
    static func userInfoJson(_ userInfo: [String: String]) -> String {
        CApiLog.notification.debug("[userInfoJson] keys: \(userInfo.count, privacy: .public)")
        guard let data = try? JSONSerialization.data(withJSONObject: userInfo, options: [.sortedKeys, .withoutEscapingSlashes]) else {
            CApiLog.notification.error("[userInfoJson] the userInfo could not be written as JSON: {}")
            return "{}"
        }
        return String(decoding: data, as: UTF8.self)
    }

    static func interaction(of event: NotificationResponseEvent) -> NotificationInteractionValue {
        CApiLog.notification.debug("[interaction] userText: \(event.userText == nil ? "nil" : "provided", privacy: .public), userInfo keys: \(event.userInfo.count, privacy: .public), isLaunch: \(event.isLaunchResponse, privacy: .public)")
        return NotificationInteractionValue(notificationIdentifier: event.notificationIdentifier, actionIdentifier: event.actionIdentifier,
                                            userText: event.userText, userInfoJson: userInfoJson(event.userInfo),
                                            isLaunch: event.isLaunchResponse)
    }
}
