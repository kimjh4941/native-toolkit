//
//  NotificationMapping.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary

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
}
