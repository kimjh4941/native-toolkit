//
//  ClipboardMapping.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary

/// Why a Clipboard function is rejected at its entry (C ABI design part 2, 6.1): the values every feature shares,
/// and the ones this feature's entry also returns (11.3).
enum ClipboardRejection: Error, Equatable {
    case entry(EntryError)
    case emptyContent
    case emptyItems
    case emptyPatterns

    var value: ntk_clipboard_error {
        switch self {
        case .entry(let error): return error.rawValue
        case .emptyContent: return ntk_clipboard_error(NTK_CLIPBOARD_ERROR_EMPTY_CONTENT)
        case .emptyItems: return ntk_clipboard_error(NTK_CLIPBOARD_ERROR_EMPTY_ITEMS)
        case .emptyPatterns: return ntk_clipboard_error(NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS)
        }
    }
}

/// The pure conversions of Clipboard.h: C values to Swift values (part 2, 6.1) and back, on the calling thread and
/// before anything is registered. Everything is a deep copy, so that no pointer of the caller goes to the main
/// thread. Only what the conversion itself needs is checked here; whether the content is good is `MacLibrary`'s,
/// which says so in the completion (AP-19).
///
/// Every struct is read with `reserved:` naming all its 32-bit reserved fields but `reserved0` (StructReader's
/// rule 1); a reserved byte array is checked here.
enum ClipboardMapping {
    /// `throws(EntryError)` of the shared parts, in this feature's error.
    private static func entry<Value>(_ body: () throws(EntryError) -> Value) throws(ClipboardRejection) -> Value {
        do throws(EntryError) {
            return try body()
        } catch {
            throw .entry(error)
        }
    }

    private static func rejected<Value>(_ reason: StaticString) throws(ClipboardRejection) -> Value {
        CApiLog.clipboard.error("[rejected] \(reason, privacy: .public)")
        throw .entry(.invalidParameter)
    }

    // MARK: - Scope

    /// `ntk_clipboard_scope`: NULL and zero-filled are the general pasteboard.
    static func scope(_ pointer: UnsafePointer<ntk_clipboard_scope>?) throws(ClipboardRejection) -> PasteboardScope {
        CApiLog.clipboard.debug("[scope] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        guard let raw = try entry({ () throws(EntryError) in try StructReader.readIfPresent(pointer, firstSize: .known, reserved: [\.reserved1]) }) else {
            return .general
        }
        return try scope(from: raw)
    }

    /// The same for the functions that do not take NULL (`ntk_clipboard_remove_pasteboard_async`).
    static func requiredScope(_ pointer: UnsafePointer<ntk_clipboard_scope>?) throws(ClipboardRejection) -> PasteboardScope {
        CApiLog.clipboard.debug("[requiredScope] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        return try scope(from: entry { () throws(EntryError) in try StructReader.read(pointer, firstSize: .known, reserved: [\.reserved1]) })
    }

    /// GENERAL takes no name (a name there is INVALID_PARAMETER); NAMED and UNIQUE need one.
    static func scope(from raw: ntk_clipboard_scope) throws(ClipboardRejection) -> PasteboardScope {
        CApiLog.clipboard.debug("[scope] kind: \(raw.kind, privacy: .public)")
        switch Int(raw.kind) {
        case Int(NTK_CLIPBOARD_SCOPE_GENERAL):
            guard raw.name == nil else { return try rejected("the general pasteboard takes no name") }
            return .general
        case Int(NTK_CLIPBOARD_SCOPE_NAMED): return .named(try requiredName(raw.name))
        case Int(NTK_CLIPBOARD_SCOPE_UNIQUE): return .unique(try requiredName(raw.name))
        default: return try rejected("the scope kind is out of range")
        }
    }

    /// `ntk_clipboard_create_request`: NAMED with a name, or UNIQUE without one.
    static func creationRequest(_ pointer: UnsafePointer<ntk_clipboard_create_request>?) throws(ClipboardRejection) -> PasteboardCreationRequest {
        CApiLog.clipboard.debug("[creationRequest] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        let raw = try entry { () throws(EntryError) in try StructReader.read(pointer, firstSize: .known, reserved: [\.reserved1]) }
        switch Int(raw.kind) {
        case Int(NTK_CLIPBOARD_SCOPE_NAMED): return .named(try requiredName(raw.name))
        case Int(NTK_CLIPBOARD_SCOPE_UNIQUE):
            guard raw.name == nil else { return try rejected("a unique pasteboard is named by the system") }
            return .unique
        default: return try rejected("the kind to create is not NAMED or UNIQUE")
        }
    }

    /// A pasteboard's name must be there and not be empty. Whether it is a good name is the library's.
    private static func requiredName(_ name: UnsafePointer<CChar>?) throws(ClipboardRejection) -> String {
        let value = try entry { () throws(EntryError) in try CApiString.required(name) }
        guard !value.isEmpty else { return try rejected("the pasteboard name is empty") }
        return value
    }

    /// The kind and the name of a scope, as the C ABI says it. Nil for a scope this version does not know.
    static func parts(of scope: PasteboardScope) -> (kind: ntk_clipboard_scope_kind, name: String?)? {
        CApiLog.clipboard.debug("[parts] scope: provided")
        switch scope {
        case .general: return (ntk_clipboard_scope_kind(NTK_CLIPBOARD_SCOPE_GENERAL), nil)
        case .named(let name): return (ntk_clipboard_scope_kind(NTK_CLIPBOARD_SCOPE_NAMED), name)
        case .unique(let name): return (ntk_clipboard_scope_kind(NTK_CLIPBOARD_SCOPE_UNIQUE), name)
        @unknown default: return nil
        }
    }

    // MARK: - Content

    /// `ntk_clipboard_write_content`: at least one item (0 is EMPTY_CONTENT), each with at least one representation (0
    /// is EMPTY_ITEMS) and each type once in its item.
    static func content(_ pointer: UnsafePointer<ntk_clipboard_write_content>?) throws(ClipboardRejection) -> ClipboardContent {
        CApiLog.clipboard.debug("[content] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        let raw = try entry { () throws(EntryError) in try StructReader.read(pointer, firstSize: .known, reserved: []) }
        guard raw.item_count != 0 else { throw .emptyContent }
        let items = try entry { () throws(EntryError) in try StructReader.readArray(raw.items, count: raw.item_count, firstSize: .known, reserved: []) }
        var result: [ClipboardItemData] = []
        for item in items {
            guard item.representation_count != 0 else { throw .emptyItems }
            result.append(ClipboardItemData(representations: try representations(item.representations, count: item.representation_count)))
        }
        return ClipboardContent(items: result)
    }

    /// Two of one type would be lost silently in the dictionary (part 2, 6.1).
    private static func representations(_ pointer: UnsafePointer<ntk_clipboard_representation>?, count: Int) throws(ClipboardRejection) -> [String: Data] {
        let elements = try entry { () throws(EntryError) in try StructReader.readArray(pointer, count: count, firstSize: .known, reserved: []) }
        var result: [String: Data] = [:]
        for element in elements {
            let type = try entry { () throws(EntryError) in try CApiString.required(element.type) }
            guard result[type] == nil else { return try rejected("a type appears twice in an item") }
            result[type] = try entry { () throws(EntryError) in try CApiBytes.copied(element.data, count: element.size) }
        }
        return result
    }

    // MARK: - Options and ownership

    /// `ntk_clipboard_write_options`: NULL and zero-filled are `.default` (local only, MP2-7).
    static func options(_ pointer: UnsafePointer<ntk_clipboard_write_options>?) throws(ClipboardRejection) -> ClipboardCopyOptions {
        CApiLog.clipboard.debug("[options] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        guard let raw = try entry({ () throws(EntryError) in try StructReader.readIfPresent(pointer, firstSize: .known, reserved: []) }) else {
            return .default
        }
        let reserved = withUnsafeBytes(of: raw.reserved1) { $0.allSatisfy { $0 == 0 } }
        guard reserved else { return try rejected("a reserved byte of the options") }
        return ClipboardCopyOptions(localOnly: raw.not_local_only == 0)
    }

    /// `ntk_clipboard_ownership` is required; its scope may be NULL (the general pasteboard).
    static func ownership(_ pointer: UnsafePointer<ntk_clipboard_ownership>?) throws(ClipboardRejection) -> PasteboardOwnership {
        CApiLog.clipboard.debug("[ownership] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        let raw = try entry { () throws(EntryError) in try StructReader.read(pointer, firstSize: .known, reserved: []) }
        guard let changeCount = Int(exactly: raw.change_count) else { return try rejected("the change count does not fit") }
        return PasteboardOwnership(scope: try scope(raw.scope), changeCount: changeCount)
    }

    // MARK: - Types

    /// `ntk_clipboard_read_data_async`: the type is required. Whether it is a type is the library's.
    static func type(_ text: UnsafePointer<CChar>?) throws(ClipboardRejection) -> String {
        CApiLog.clipboard.debug("[type] text: \(text == nil ? "nil" : "provided", privacy: .public)")
        return try entry { () throws(EntryError) in try CApiString.required(text) }
    }

    /// `ntk_clipboard_get_snapshot_async`: NULL and 0 do not filter; an array of 0 types is the library's
    /// `emptyTypeFilter`, which the C entry says first as INVALID_PARAMETER (part 2, 6.1).
    static func matchingTypes(_ types: UnsafePointer<UnsafePointer<CChar>?>?, count: Int) throws(ClipboardRejection) -> [String]? {
        CApiLog.clipboard.debug("[matchingTypes] types: \(types == nil ? "nil" : "provided", privacy: .public), count: \(count, privacy: .public)")
        guard types != nil || count != 0 else { return nil }
        guard count != 0 else { return try rejected("an empty type filter") }
        return try entry { () throws(EntryError) in try CApiString.requiredArray(types, count: count) }
    }

    // MARK: - Listener interval

    /// 0 is the default; a negative value, NaN or above 60 seconds is INVALID_PARAMETER (part 2, 6.1).
    static func interval(_ seconds: Double) throws(ClipboardRejection) -> TimeInterval {
        CApiLog.clipboard.debug("[interval] seconds: \(seconds, privacy: .public)")
        guard seconds == 0 else {
            guard seconds.isFinite, seconds > 0, seconds <= 60 else { return try rejected("the interval is out of range") }
            return seconds
        }
        return MacClipboardManager.defaultObservationInterval
    }

    // MARK: - Patterns and metadata

    /// Bit by bit, in the order of the header: the names and bits of iOS (part 2, 6.1; 2026-12-01). They are not
    /// in the order `ClipboardDetectionPattern` declares: EMAIL_ADDRESS comes before PHONE_NUMBER, and
    /// SHIPMENT_TRACKING_NUMBER is last.
    static let patternBits: [(bit: UInt32, pattern: ClipboardDetectionPattern)] = [
        (UInt32(NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL), .probableWebURL),
        (UInt32(NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_SEARCH), .probableWebSearch),
        (UInt32(NTK_CLIPBOARD_PATTERN_NUMBER), .number),
        (UInt32(NTK_CLIPBOARD_PATTERN_LINK), .links),
        (UInt32(NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS), .emailAddresses),
        (UInt32(NTK_CLIPBOARD_PATTERN_PHONE_NUMBER), .phoneNumbers),
        (UInt32(NTK_CLIPBOARD_PATTERN_POSTAL_ADDRESS), .postalAddresses),
        (UInt32(NTK_CLIPBOARD_PATTERN_CALENDAR_EVENT), .calendarEvents),
        (UInt32(NTK_CLIPBOARD_PATTERN_FLIGHT_NUMBER), .flightNumbers),
        (UInt32(NTK_CLIPBOARD_PATTERN_MONEY_AMOUNT), .moneyAmounts),
        (UInt32(NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER), .shipmentTrackingNumbers),
    ]

    /// 0 is EMPTY_PATTERNS and an unknown bit INVALID_PARAMETER, at the entry (part 2, 6.1).
    static func patterns(_ bits: ntk_clipboard_patterns) throws(ClipboardRejection) -> Set<ClipboardDetectionPattern> {
        CApiLog.clipboard.debug("[patterns] bits: \(bits, privacy: .public)")
        guard bits != 0 else { throw .emptyPatterns }
        var left = bits
        var patterns: Set<ClipboardDetectionPattern> = []
        for (bit, pattern) in patternBits where bits & bit != 0 {
            patterns.insert(pattern)
            left &= ~bit
        }
        guard left == 0 else { return try rejected("an unknown bit in the patterns") }
        return patterns
    }

    static func bits(of patterns: Set<ClipboardDetectionPattern>) -> ntk_clipboard_patterns {
        CApiLog.clipboard.debug("[bits] count: \(patterns.count, privacy: .public)")
        return patternBits.reduce(0) { patterns.contains($1.pattern) ? $0 | $1.bit : $0 }
    }

    static func bits(of types: Set<ClipboardMetadataType>) -> ntk_clipboard_metadata_types {
        CApiLog.clipboard.debug("[bits] metadata types: \(types.count, privacy: .public)")
        return types.contains(.contentType) ? ntk_clipboard_metadata_types(NTK_CLIPBOARD_METADATA_CONTENT_TYPE) : 0
    }

    /// The access behavior as the C ABI says it; one this version does not know is UNAVAILABLE.
    static func value(of behavior: ClipboardAccessBehavior) -> ntk_clipboard_access_behavior {
        CApiLog.clipboard.debug("[value] behavior: \(behavior.rawValue, privacy: .public)")
        switch behavior {
        case .default: return ntk_clipboard_access_behavior(NTK_CLIPBOARD_ACCESS_DEFAULT)
        case .ask: return ntk_clipboard_access_behavior(NTK_CLIPBOARD_ACCESS_ASK)
        case .alwaysAllow: return ntk_clipboard_access_behavior(NTK_CLIPBOARD_ACCESS_ALWAYS_ALLOW)
        case .alwaysDeny: return ntk_clipboard_access_behavior(NTK_CLIPBOARD_ACCESS_ALWAYS_DENY)
        case .unavailable: return ntk_clipboard_access_behavior(NTK_CLIPBOARD_ACCESS_UNAVAILABLE)
        @unknown default: return ntk_clipboard_access_behavior(NTK_CLIPBOARD_ACCESS_UNAVAILABLE)
        }
    }

    // MARK: - Errors

    /// The value of every case (part 2, 11.3). A case that is missing here does not compile (the module stops at
    /// warnings), and one that a later `MacLibrary` adds is UNKNOWN.
    static func error(for failure: ClipboardError) -> ntk_clipboard_error {
        let value: ntk_clipboard_error
        switch failure {
        case .emptyContent: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_EMPTY_CONTENT)
        case .emptyRepresentations: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_EMPTY_ITEMS)
        case .emptyDetectionPatterns: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS)
        case .invalidTypeIdentifier: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_INVALID_TYPE)
        case .invalidPasteboardName: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_INVALID_NAME)
        case .contentTooLarge: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE)
        case .pasteboardUnavailable: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_UNAVAILABLE)
        case .cannotReleaseStandardPasteboard: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL)
        case .writeRejected, .appendRejected: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_WRITE_REJECTED)
        case .ownershipLost: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST)
        case .emptyTypeFilter, .invalidConfiguration: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER)
        case .detectionUnavailable: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_NOT_SUPPORTED)
        case .detectionDenied: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED)
        case .detectionFailed: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_DETECTION_FAILED)
        case .pasteLoadFailed: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_LOAD_FAILED)
        case .pasteLoadTimedOut: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_TIMED_OUT)
        case .cancelled: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_CANCELED)
        case .unknown: value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_UNKNOWN)
        @unknown default:
            CApiLog.clipboard.error("[error] a case this version does not know")
            value = ntk_clipboard_error(NTK_CLIPBOARD_ERROR_UNKNOWN)
        }
        CApiLog.clipboard.debug("[error] value: \(value, privacy: .public)")
        return value
    }

    static func error(for error: any Error) -> ntk_clipboard_error {
        guard let failure = error as? ClipboardError else {
            CApiLog.clipboard.error("[error] not a ClipboardError")
            return ntk_clipboard_error(NTK_CLIPBOARD_ERROR_UNKNOWN)
        }
        return self.error(for: failure)
    }
}
