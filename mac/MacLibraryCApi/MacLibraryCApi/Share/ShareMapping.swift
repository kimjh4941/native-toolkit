//
//  ShareMapping.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary

/// Why a share is rejected at its entry: one of the values every feature shares, or EMPTY_CONTENT (AP-19).
enum ShareRejection: Error, Equatable {
    case entry(EntryError)
    case emptyContent

    var value: ntk_share_error {
        switch self {
        case .entry(let error): return error.rawValue
        case .emptyContent: return ntk_share_error(NTK_SHARE_ERROR_EMPTY_CONTENT)
        }
    }
}

/// What an `ntk_share_result` says (part 2, 6.4; MP2-15).
struct ShareResultValue: Sendable, Equatable {
    let completed: Bool
    let serviceName: String?
}

/// The pure conversions of Share.h (C ABI design part 2, 6.4, 11.4), on the calling thread and before anything is
/// registered. Every struct is read with `reserved:` naming all its 32-bit reserved fields but `reserved0`. The content
/// is never logged: only counts and kinds; the service name neither (it may name the user's own service).
enum ShareMapping {
    private static func rejected<Value>(_ reason: StaticString) throws(ShareRejection) -> Value {
        CApiLog.share.error("[rejected] \(reason, privacy: .public)")
        throw .entry(.invalidParameter)
    }

    /// A rejection of the values every feature shares.
    private static func entry<Value>(_ body: () throws(EntryError) -> Value) throws(ShareRejection) -> Value {
        do throws(EntryError) {
            return try body()
        } catch {
            throw .entry(error)
        }
    }

    /// The items of a request: none is EMPTY_CONTENT, before they are read; an item of a kind out of range or with a
    /// NULL value, a NULL array with a count, and a reserved field not 0 are INVALID_PARAMETER. What the values mean
    /// (an empty text, a URL, whether a file is there) the library decides in the completion (AP-19).
    static func items(_ pointer: UnsafePointer<ntk_share_item>?, count: Int) throws(ShareRejection) -> [ShareItem] {
        CApiLog.share.debug("[items] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public), count: \(count, privacy: .public)")
        guard count != 0 else {
            CApiLog.share.error("[items] EMPTY_CONTENT: no item")
            throw .emptyContent
        }
        let elements = try entry { () throws(EntryError) in try StructReader.readArray(pointer, count: count, firstSize: .known, reserved: [\.reserved1]) }
        var items: [ShareItem] = []
        for element in elements {
            items.append(try item(element))
        }
        return items
    }

    /// `ntk_share_request` (the picker): the items and the titles of the services not to offer (NULL and 0: none).
    static func content(_ pointer: UnsafePointer<ntk_share_request>?) throws(ShareRejection) -> ShareContent {
        CApiLog.share.debug("[content] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        let raw = try entry { () throws(EntryError) in try StructReader.read(pointer, firstSize: .known, reserved: []) }
        let items = try items(raw.items, count: raw.item_count)
        let excluded = try entry { () throws(EntryError) in
            try CApiString.requiredArray(raw.excluded_service_titles, count: raw.excluded_service_title_count)
        }
        CApiLog.share.debug("[content] items: \(items.count, privacy: .public), excluded: \(excluded.count, privacy: .public)")
        return ShareContent(items: items, excludedServiceTitles: excluded)
    }

    /// `ntk_share_service_request` (a named service): the items, the recipients (NULL and 0: none) and the subject (NULL:
    /// none).
    static func serviceContent(_ pointer: UnsafePointer<ntk_share_service_request>?) throws(ShareRejection) -> ShareContent {
        CApiLog.share.debug("[serviceContent] pointer: \(pointer == nil ? "nil" : "provided", privacy: .public)")
        let raw = try entry { () throws(EntryError) in try StructReader.read(pointer, firstSize: .known, reserved: []) }
        let items = try items(raw.items, count: raw.item_count)
        return try entry { () throws(EntryError) in
            let recipients = try CApiString.requiredArray(raw.recipients, count: raw.recipient_count)
            let subject = try CApiString.optional(raw.subject)
            CApiLog.share.debug("[serviceContent] items: \(items.count, privacy: .public), recipients: \(recipients.count, privacy: .public), subject: \(subject == nil ? "nil" : "provided", privacy: .public)")
            return ShareContent(items: items, recipients: recipients, subject: subject)
        }
    }

    /// The service's name (an `NSSharingService.Name` value): NULL and "" are INVALID_PARAMETER; an unknown name is the
    /// library's NO_SHARE_TARGET in the completion.
    static func serviceName(_ text: UnsafePointer<CChar>?) throws(ShareRejection) -> String {
        CApiLog.share.debug("[serviceName] text: \(text == nil ? "nil" : "provided", privacy: .public)")
        let value = try entry { () throws(EntryError) in try CApiString.required(text) }
        guard !value.isEmpty else { return try rejected("the service name is empty") }
        return value
    }

    /// The kind first: one out of range is rejected without reading the value.
    static func item(_ raw: ntk_share_item) throws(ShareRejection) -> ShareItem {
        CApiLog.share.debug("[item] kind: \(raw.kind, privacy: .public)")
        let make: (String) -> ShareItem
        switch Int(raw.kind) {
        case Int(NTK_SHARE_ITEM_TEXT): make = { .text($0) }
        case Int(NTK_SHARE_ITEM_URL): make = { .url($0) }
        case Int(NTK_SHARE_ITEM_IMAGE_FILE): make = { .imageFile(path: $0) }
        case Int(NTK_SHARE_ITEM_FILE): make = { .file(path: $0) }
        default: return try rejected("the item kind is out of range")
        }
        return make(try entry { () throws(EntryError) in try CApiString.required(raw.value) })
    }

    static func result(of result: ShareResult) -> ShareResultValue {
        CApiLog.share.debug("[result] completed: \(result.completed, privacy: .public), serviceName: \(result.serviceName == nil ? "nil" : "provided", privacy: .public)")
        return ShareResultValue(completed: result.completed, serviceName: result.serviceName)
    }

    /// 11.4, by the case (`errorCode`). The payloads hold the shared URL, path or service name, so only the value is
    /// logged. A code this version does not know is UNKNOWN.
    static func error(for failure: ShareError) -> ntk_share_error {
        let value: Int
        switch failure.errorCode {
        case 1401: value = NTK_SHARE_ERROR_EMPTY_CONTENT         // noValidItems
        case 1402: value = NTK_SHARE_ERROR_INVALID_URI           // invalidURL
        case 1403: value = NTK_SHARE_ERROR_IMAGE_LOAD_FAILED     // imageLoadFailed
        case 1404: value = NTK_SHARE_ERROR_FILE_NOT_FOUND        // fileNotFound
        case 1405: value = NTK_SHARE_ERROR_SHOW_FAILED           // noAnchorView
        case 1406: value = NTK_SHARE_ERROR_NO_SHARE_TARGET       // serviceUnavailable
        case 1407: value = NTK_SHARE_ERROR_ACTIVITY_FAILED       // presentationFailed
        case 1408: value = NTK_SHARE_ERROR_SHOW_FAILED           // alreadyInProgress
        case 1409: value = NTK_SHARE_ERROR_INVALID_PARAMETER     // invalidItem
        case 1410: value = NTK_SHARE_ERROR_NOT_FOREGROUND        // notForeground
        case 1411: value = NTK_SHARE_ERROR_SHOW_FAILED           // noPresenter
        default:
            CApiLog.share.error("[error] an errorCode this version does not know: \(failure.errorCode, privacy: .public)")
            value = NTK_SHARE_ERROR_UNKNOWN
        }
        CApiLog.share.debug("[error] errorCode: \(failure.errorCode, privacy: .public), error: \(value, privacy: .public)")
        return ntk_share_error(value)
    }
}
