//
//  ShareRows.swift
//  MacLibraryCApiUITestApp
//

import AppKit
import MacLibraryCApi
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibraryCApiUITestApp", category: "ShareRows")

/// The completion of a share: one result line `<name> error=<e> completed=<c> name=<service or nil>`. `user_data` is a
/// `RowContext` (`DialogRows.swift`), released in `release`.
private let shareResult: ntk_share_result_fn = { userData, error, _, result in
    let name = RowContext.from(userData)?.name ?? "?"
    let service = ntk_share_result_service_name(result, nil).map { String(cString: $0) } ?? "nil"
    let line = "\(name) error=\(error) completed=\(ntk_share_result_completed(result)) name=\(service)"
    ntk_share_result_free(result)
    MainActor.assumeIsolated { ResultLine.shared.add(line) }
}

private let releaseRow: ntk_release_fn = { userData in
    guard let userData else { return }
    Unmanaged<RowContext>.fromOpaque(userData).release()
}

/// The Share rows of the C ABI's UI tests (C ABI design part 2, 12.2 "Share"). Each button calls only the C functions
/// of `MacLibraryCApi`; its completion writes the result line. Button identifiers are `share.<row>`. No real service is
/// opened: the picker is closed or `Copy` is chosen by the tests, and the named service is one that does not exist.
@MainActor
enum ShareRows {
    /// The rows, in the order of the window.
    static let rows: [(identifier: String, title: String, action: @MainActor () -> Void)] = [
        ("share.pickerText", "Share a text with the picker", { picker("pickerText") }),
        ("share.pickerTwice", "Share twice at once", pickerTwice),
        ("share.serviceHidden", "Share with a service while hidden", serviceHidden),
    ]

    /// A service name that no service has: shared in the foreground it would be NO_SHARE_TARGET, so nothing opens.
    static let noService = "com.jonghyunkim.nativetoolkit.noService"
    static let sharedText = "C ABI share"

    /// One text item; the strings live until the call returns (the library copies them).
    private static func withText<Result>(_ body: (UnsafePointer<ntk_share_item>) -> Result) -> Result {
        let value = strdup(sharedText)!
        defer { free(value) }
        var item = ntk_share_item()
        item.struct_size = UInt32(MemoryLayout<ntk_share_item>.size)
        item.kind = ntk_share_item_kind(NTK_SHARE_ITEM_TEXT)
        item.value = UnsafePointer(value)
        return body(&item)
    }

    static func picker(_ name: String) {
        let error = withText { item -> Int32 in
            var request = ntk_share_request()
            request.struct_size = UInt32(MemoryLayout<ntk_share_request>.size)
            request.items = item
            request.item_count = 1
            return ntk_share_content_async(&request, shareResult, RowContext(name).retained(), releaseRow)
        }
        logger.debug("[picker] accepted: \(error == 0, privacy: .public)")
        if error != 0 { ResultLine.shared.add("\(name) rejected=\(error)") }
    }

    /// Share の同時の 2 つ目: the second share, made while the first one's picker waits, completes at once with
    /// SHOW_FAILED; the first completes when the picker closes.
    static func pickerTwice() {
        picker("pickerTwice.first")
        picker("pickerTwice.second")
    }

    /// The app hides itself, and one second later shares with a named service: not in the foreground, it completes with
    /// NOT_FOREGROUND before any service is looked for.
    static func serviceHidden() {
        NSApp.hide(nil)
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) {
            MainActor.assumeIsolated {
                let error = withText { item -> Int32 in
                    var request = ntk_share_service_request()
                    request.struct_size = UInt32(MemoryLayout<ntk_share_service_request>.size)
                    request.items = item
                    request.item_count = 1
                    return ntk_share_with_service_async(noService, &request, shareResult, RowContext("serviceHidden").retained(), releaseRow)
                }
                logger.debug("[serviceHidden] accepted: \(error == 0, privacy: .public)")
                if error != 0 { ResultLine.shared.add("serviceHidden rejected=\(error)") }
            }
        }
    }
}
