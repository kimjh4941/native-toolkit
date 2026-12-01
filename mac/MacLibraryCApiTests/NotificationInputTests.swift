//
//  NotificationInputTests.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

/// The inputs of the notification operations (C ABI design part 2, 6.3; MP2-21, MP2-11, MP2-13; TB-5): every row of the
/// trigger table of 6.3, the category, the identifiers and the pre-check of the permission, as the pure functions the
/// operations of TB-6 call. Nothing reaches the notification center.
final class NotificationInputTests: VMGatedTestCase {
    private var inputs: CInputs!

    override func setUp() {
        inputs = CInputs()
    }

    override func tearDown() {
        inputs.free()
    }

    private func trigger(kind: Int, seconds: Double = 0, repeats: Bool = false, fields: Int = 0,
                         edit: (inout ntk_notification_trigger) -> Void = { _ in }) -> UnsafePointer<ntk_notification_trigger> {
        var value = ntk_notification_trigger()
        value.struct_size = UInt32(MemoryLayout<ntk_notification_trigger>.size)
        value.kind = ntk_notification_trigger_kind(kind)
        value.seconds = seconds
        value.repeats = repeats ? 1 : 0
        value.calendar_fields = ntk_notification_calendar_fields(fields)
        edit(&value)
        return inputs.one(value)
    }

    /// What a trigger is, in one line, or the error.
    private func read(_ pointer: UnsafePointer<ntk_notification_trigger>?, scheduled: Bool = false) -> String {
        do throws(EntryError) {
            let value = scheduled ? try NotificationMapping.scheduledTrigger(pointer) : try NotificationMapping.trigger(pointer)
            switch value {
            case .immediate:
                return "immediate"
            case .timeInterval(let seconds, let repeats):
                return "interval \(seconds) repeats=\(repeats)"
            case .calendar(let components, let repeats):
                let parts = [("y", components.year), ("M", components.month), ("d", components.day), ("h", components.hour),
                             ("m", components.minute), ("s", components.second), ("w", components.weekday)]
                return "calendar " + parts.compactMap { name, value in value.map { "\(name)\($0)" } }.joined(separator: " ") + " repeats=\(repeats)"
            @unknown default:
                return "unknown"
            }
        } catch {
            return "rejected \(error.rawValue)"
        }
    }

    private let rejected = "rejected \(EntryError.invalidParameter.rawValue)"
    private let interval = Int(NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL)
    private let calendar = Int(NTK_NOTIFICATION_TRIGGER_CALENDAR)

    // MARK: - The trigger table of 6.3 (MP2-21)

    /// Row 1: NaN. Swift's `isValid` is false as well (the system stops the process).
    func testANaNIntervalIsRejected() {
        XCTAssertEqual(read(trigger(kind: interval, seconds: .nan)), rejected)
        XCTAssertFalse(NotificationTrigger.timeInterval(seconds: .nan, repeats: false).isValid)
    }

    /// Row 2: a repeating interval below 60 seconds, 59.9 included. Swift's `isValid` is false as well.
    func testARepeatBelowSixtySecondsIsRejected() {
        for seconds in [1.0, 30, 59.9] {
            XCTAssertEqual(read(trigger(kind: interval, seconds: seconds, repeats: true)), rejected, "\(seconds)")
            XCTAssertFalse(NotificationTrigger.timeInterval(seconds: seconds, repeats: true).isValid)
        }
        XCTAssertEqual(read(trigger(kind: interval, seconds: 60, repeats: true)), "interval 60.0 repeats=true")
    }

    /// Row 3: 0, negative, and below 1 second without repeating (as the library's own check of show and schedule).
    func testZeroNegativeAndBelowOneSecondAreRejected() {
        for seconds in [0.0, -1, -Double.infinity, 0.001, 0.999] {
            XCTAssertEqual(read(trigger(kind: interval, seconds: seconds)), rejected, "\(seconds)")
        }
        XCTAssertEqual(read(trigger(kind: interval, seconds: 1)), "interval 1.0 repeats=false")
        XCTAssertEqual(read(trigger(kind: interval, seconds: 1e300)), "interval 1e+300 repeats=false", "large but finite")
    }

    /// Row 4: infinity. Swift lets it through (it does not stop the process); the C entry alone refuses it.
    func testAnInfiniteIntervalIsRejectedByTheCEntryAlone() {
        XCTAssertEqual(read(trigger(kind: interval, seconds: .infinity)), rejected)
        XCTAssertEqual(read(trigger(kind: interval, seconds: .infinity, repeats: true)), rejected)
        XCTAssertTrue(NotificationTrigger.timeInterval(seconds: .infinity, repeats: false).isValid)
    }

    /// Row 5: a calendar trigger without a field. Swift lets it through; the C entry alone refuses it.
    func testACalendarWithoutAFieldIsRejectedByTheCEntryAlone() {
        XCTAssertEqual(read(trigger(kind: calendar, fields: 0)), rejected)
        XCTAssertTrue(NotificationTrigger.calendar(dateComponents: DateComponents(), repeats: false).isValid)
    }

    /// Row 6: an unknown bit and each field out of its range; only the fields whose bit is set are read.
    func testUnknownBitsAndValuesOutOfRangeAreRejected() {
        XCTAssertEqual(read(trigger(kind: calendar, fields: 1 << 7)), rejected)
        XCTAssertEqual(read(trigger(kind: calendar, fields: Int(NTK_NOTIFICATION_CALENDAR_HOUR) | 1 << 31)), rejected)
        let cases: [(Int, WritableKeyPath<ntk_notification_trigger, Int32>, [Int32], [Int32])] = [
            (Int(NTK_NOTIFICATION_CALENDAR_MONTH), \.month, [0, 13, -1], [1, 12]),
            (Int(NTK_NOTIFICATION_CALENDAR_DAY), \.day, [0, 32], [1, 31]),
            (Int(NTK_NOTIFICATION_CALENDAR_HOUR), \.hour, [-1, 24], [0, 23]),
            (Int(NTK_NOTIFICATION_CALENDAR_MINUTE), \.minute, [-1, 60], [0, 59]),
            (Int(NTK_NOTIFICATION_CALENDAR_SECOND), \.second, [-1, 60], [0, 59]),
            (Int(NTK_NOTIFICATION_CALENDAR_WEEKDAY), \.weekday, [0, 8], [1, 7]),
        ]
        for (bit, field, bad, good) in cases {
            for value in bad {
                XCTAssertEqual(read(trigger(kind: calendar, fields: bit) { $0[keyPath: field] = value }), rejected, "\(bit) \(value)")
            }
            for value in good {
                XCTAssertNotEqual(read(trigger(kind: calendar, fields: bit) { $0[keyPath: field] = value }), rejected, "\(bit) \(value)")
            }
        }
        // A field whose bit is not set is not read, whatever it holds.
        XCTAssertEqual(read(trigger(kind: calendar, fields: Int(NTK_NOTIFICATION_CALENDAR_HOUR)) { $0.hour = 9; $0.month = 99; $0.weekday = -5 }),
                       "calendar h9 repeats=false")
        XCTAssertEqual(read(trigger(kind: calendar, repeats: true, fields: 0x7f) {
            $0.year = 2027; $0.month = 1; $0.day = 2; $0.hour = 3; $0.minute = 4; $0.second = 5; $0.weekday = 6
        }), "calendar y2027 M1 d2 h3 m4 s5 w6 repeats=true")
        XCTAssertEqual(read(trigger(kind: calendar, fields: Int(NTK_NOTIFICATION_CALENDAR_YEAR)) { $0.year = -3 }),
                       "calendar y-3 repeats=false", "the year has no range in 6.3")
    }

    /// Row 7: IMMEDIATE and NULL for `schedule_async` are rejected at the entry (AP-19); for `show_async` and
    /// `update_async` both are IMMEDIATE (MP2-6).
    func testImmediateIsTheDefaultAndRefusedForSchedule() {
        let explicit = trigger(kind: Int(NTK_NOTIFICATION_TRIGGER_IMMEDIATE))
        for pointer in [nil, explicit] {
            XCTAssertEqual(read(pointer), "immediate")
            XCTAssertEqual(read(pointer, scheduled: true), rejected)
        }
        XCTAssertEqual(read(trigger(kind: interval, seconds: 120), scheduled: true), "interval 120.0 repeats=false")
    }

    /// The kinds are those of iOS, and IMMEDIATE is 3, a value iOS does not use (2 is its LOCATION; 2026-12-01). So a
    /// zero-filled trigger is TIME_INTERVAL with 0 seconds, INVALID_PARAMETER for show, update and schedule alike; a
    /// NULL trigger stays IMMEDIATE.
    func testAZeroFilledTriggerIsAnIntervalOfNoSeconds() {
        XCTAssertEqual(NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL, 0)
        XCTAssertEqual(NTK_NOTIFICATION_TRIGGER_CALENDAR, 1)
        XCTAssertEqual(NTK_NOTIFICATION_TRIGGER_IMMEDIATE, 3)
        XCTAssertEqual(MemoryLayout<ntk_notification_trigger_kind>.size, 4)
        XCTAssertEqual(ntk_notification_trigger_kind(-1), -1, "a signed type, as on iOS")
        var zero = ntk_notification_trigger()
        zero.struct_size = UInt32(MemoryLayout<ntk_notification_trigger>.size)
        let zeroFilled = inputs.one(zero)
        XCTAssertEqual(read(zeroFilled), rejected)
        XCTAssertEqual(read(zeroFilled, scheduled: true), rejected)
        XCTAssertEqual(read(trigger(kind: 2, seconds: 120)), rejected, "2 is iOS's LOCATION, no kind of macOS")
    }

    func testTheStructRulesOfTheTrigger() {
        XCTAssertEqual(read(trigger(kind: 4)), rejected, "an unknown kind")
        XCTAssertEqual(read(trigger(kind: -1)), rejected, "an unknown kind")
        XCTAssertEqual(read(trigger(kind: interval, seconds: 5) { $0.reserved1.2 = 1 }), rejected)
        XCTAssertEqual(read(trigger(kind: interval, seconds: 5) { $0.reserved0 = 1 }), rejected)
        XCTAssertEqual(read(trigger(kind: interval, seconds: 5) { $0.struct_size = 8 }), rejected)
    }

    // MARK: - Category

    private func action(_ id: String?, _ title: String?, placeholder: String? = nil, textInput: Bool = false,
                        foreground: Bool = false) -> ntk_notification_action {
        var action = ntk_notification_action()
        action.struct_size = UInt32(MemoryLayout<ntk_notification_action>.size)
        action.id = id.map(inputs.text)
        action.title = title.map(inputs.text)
        action.text_input_placeholder = placeholder.map(inputs.text)
        action.is_text_input = textInput ? 1 : 0
        action.is_foreground = foreground ? 1 : 0
        return action
    }

    private func category(_ id: String?, _ actions: [ntk_notification_action]) -> UnsafePointer<ntk_notification_category> {
        var category = ntk_notification_category()
        category.struct_size = UInt32(MemoryLayout<ntk_notification_category>.size)
        category.id = id.map(inputs.text)
        category.actions = actions.isEmpty ? nil : inputs.array(actions)
        category.action_count = actions.count
        return inputs.one(category)
    }

    func testACategoryWithItsActions() throws {
        let value = try NotificationMapping.category(category("reply", [
            action("open", "Open", foreground: true),
            action("answer", "Answer", placeholder: "Say something", textInput: true),
            action("plain", ""),
        ]))
        XCTAssertEqual(value.id, "reply")
        XCTAssertEqual(value.actions.map(\.id), ["open", "answer", "plain"])
        XCTAssertEqual(value.actions.map(\.title), ["Open", "Answer", ""])
        XCTAssertEqual(value.actions.map(\.isForeground), [true, false, false])
        XCTAssertEqual(value.actions.map(\.isTextInput), [false, true, false])
        XCTAssertEqual(value.actions.map(\.textInputPlaceholder), [nil, "Say something", nil])
        XCTAssertEqual(try NotificationMapping.category(category("none", [])).actions.count, 0, "no action is allowed")
        XCTAssertEqual(try NotificationMapping.category(category(String(repeating: "é", count: 64), [])).id.count, 64)
    }

    func testWhatACategoryRefuses() {
        var reserved = action("a", "A")
        reserved.reserved1.5 = 1
        let refused: [UnsafePointer<ntk_notification_category>?] = [
            nil,
            category(nil, []),
            category("", []),
            category(String(repeating: "a", count: 65), []),
            category("c", [action(nil, "A")]),
            category("c", [action("", "A")]),
            category("c", [action("a", nil)]),
            category("c", [action("a", "A", placeholder: "dropped")]),
            category("c", [reserved]),
        ]
        for pointer in refused {
            XCTAssertThrowsError(try NotificationMapping.category(pointer))
        }
        var withCount = ntk_notification_category()
        withCount.struct_size = UInt32(MemoryLayout<ntk_notification_category>.size)
        withCount.id = inputs.text("c")
        withCount.action_count = 1
        XCTAssertThrowsError(try NotificationMapping.category(inputs.one(withCount)), "NULL actions with a count")
        XCTAssertThrowsError(try NotificationMapping.categoryIdentifier(nil))
        XCTAssertEqual(try NotificationMapping.categoryIdentifier(inputs.text("x")), "x")
        XCTAssertThrowsError(try NotificationMapping.requiredIdentifier(inputs.text("")))
    }

    // MARK: - MP2-13 (the pre-check TB-6 makes before add)

    func testOnlyAuthorizedAndProvisionalMayAdd() {
        XCTAssertTrue(NotificationMapping.allowsAdding(.authorized))
        XCTAssertTrue(NotificationMapping.allowsAdding(.provisional))
        XCTAssertFalse(NotificationMapping.allowsAdding(.notDetermined))
        XCTAssertFalse(NotificationMapping.allowsAdding(.denied))
        XCTAssertFalse(NotificationMapping.allowsAdding(.unsupported))
    }
}
