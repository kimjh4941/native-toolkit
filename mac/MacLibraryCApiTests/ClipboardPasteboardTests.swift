//
//  ClipboardPasteboardTests.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

/// The operations of Clipboard.h through `MacLibrary` on named and unique pasteboards the tests create and remove
/// (C ABI design part 2, 6.1; 12.1 "所有権（MP2-7）"). The general pasteboard is never read or written here: its
/// confirmation and refusal are the VM's UI tests (12.2). Only the removal of the general pasteboard is called, which
/// the library refuses before it resolves anything.
@MainActor
final class ClipboardPasteboardTests: VMGatedTestCase {
    private var inputs: CInputs!
    private var created: [String] = []

    override func setUp() async throws {
        inputs = CInputs()
        ClipboardReceiver.use(.manager)
    }

    /// Removes the named pasteboards the test created. The wait suspends (`awaitMain`): in this `async` tearDown a nested
    /// run of the run loop does not drain the main queue, so the receiver's start block never ran and the wait always
    /// timed out (the VM runs of `--capi`, `ClipboardPasteboardTests.swift:29`; not the library's: its removal completes
    /// at once). The return value is checked: a rejection has no completion and its release has already come, so only
    /// an accepted removal is waited for.
    override func tearDown() async throws {
        for name in created {
            let probe = ClipboardProbe()
            let error = ntk_clipboard_remove_pasteboard_async(inputs.scope(NTK_CLIPBOARD_SCOPE_NAMED, name), probeDone, probe.userData, probeRelease)
            XCTAssertEqual(error, clipboardNone, "the removal of a pasteboard the test created was rejected")
            if error == clipboardNone {
                await awaitMain { probe.releases.count == 1 }
                XCTAssertEqual(probe.calls, ["done error=0 system=0", "release"])
            } else {
                XCTAssertEqual(probe.calls, ["release"], "a rejection releases at once and completes nothing")
            }
        }
        created.removeAll()
        inputs.free()
    }

    /// Calls `start` with a fresh probe and waits for its completion and release.
    private func completed(_ start: (ClipboardProbe) -> ntk_clipboard_error, file: StaticString = #filePath, line: UInt = #line) -> (ClipboardProbe, String) {
        let probe = ClipboardProbe()
        XCTAssertEqual(start(probe), clipboardNone, file: file, line: line)
        runMainUntil({ probe.releases.count == 1 }, file: file, line: line)
        XCTAssertEqual(probe.calls.count, 2, "\(probe.calls)", file: file, line: line)
        XCTAssertEqual(probe.calls.last, "release", file: file, line: line)
        return (probe, probe.calls.first ?? "")
    }

    private func named() -> (String, UnsafePointer<ntk_clipboard_scope>) {
        let name = "com.jonghyunkim.nativetoolkit.capitests.\(UUID().uuidString)"
        var request = ntk_clipboard_create_request()
        request.struct_size = UInt32(MemoryLayout<ntk_clipboard_create_request>.size)
        request.kind = ntk_clipboard_scope_kind(NTK_CLIPBOARD_SCOPE_NAMED)
        request.name = inputs.text(name)
        let pointer = inputs.one(request)
        let (_, line) = completed { ntk_clipboard_create_pasteboard_async(pointer, probeScope, $0.userData, probeRelease) }
        XCTAssertEqual(line, "scope error=0 system=0 kind=\(NTK_CLIPBOARD_SCOPE_NAMED) name=\(name)")
        created.append(name)
        return (name, inputs.scope(NTK_CLIPBOARD_SCOPE_NAMED, name))
    }

    private func changeCount(of line: String) -> Int64? {
        line.split(separator: "=").last.flatMap { Int64($0) }
    }

    // MARK: - MP2-7

    /// `copy`'s change count lets `append` through; another write between them is OWNERSHIP_LOST.
    func testAppendWithTheCopysChangeCountAndAfterAnotherWrite() throws {
        let (_, scope) = named()
        let text = inputs.content([[("public.utf8-plain-text", "first")]])
        let (_, copied) = completed { ntk_clipboard_copy_async(text, nil, scope, probeChangeCount, $0.userData, probeRelease) }
        let count = try XCTUnwrap(changeCount(of: copied), copied)
        XCTAssertTrue(copied.hasPrefix("changeCount error=0 system=0 count="), copied)

        var ownership = ntk_clipboard_ownership()
        ownership.struct_size = UInt32(MemoryLayout<ntk_clipboard_ownership>.size)
        ownership.scope = scope
        ownership.change_count = count
        let owned = inputs.one(ownership)
        let more = inputs.content([[("public.html", "<p>second</p>")]])
        let (_, appended) = completed { ntk_clipboard_append_async(more, owned, probeChangeCount, $0.userData, probeRelease) }
        XCTAssertTrue(appended.hasPrefix("changeCount error=0 system=0 count="), appended)
        let afterAppend = try XCTUnwrap(changeCount(of: appended))

        // Another write between: the ownership of the first copy is gone.
        let other = inputs.content([[("public.utf8-plain-text", "other")]])
        _ = completed { ntk_clipboard_copy_async(other, nil, scope, probeChangeCount, $0.userData, probeRelease) }
        ownership.change_count = afterAppend
        let stale = inputs.one(ownership)
        let (_, lost) = completed { ntk_clipboard_append_async(more, stale, probeChangeCount, $0.userData, probeRelease) }
        XCTAssertEqual(lost, "changeCount error=\(NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST) system=0 count=-1")
    }

    // MARK: - Reads

    func testReadReadDataSnapshotAndClear() throws {
        let (_, scope) = named()
        let content = inputs.content([[("public.utf8-plain-text", "hello"), ("public.html", "<b>hello</b>")],
                                      [("public.utf8-plain-text", "second")]])
        let (_, copied) = completed { ntk_clipboard_copy_async(content, nil, scope, probeChangeCount, $0.userData, probeRelease) }
        let count = try XCTUnwrap(changeCount(of: copied))

        let (readProbe, read) = completed { ntk_clipboard_read_async(scope, probeRead, $0.userData, probeRelease) }
        XCTAssertEqual(read, "read error=0 system=0 result=handle")
        var handles: [OpaquePointer] = []
        readProbe.free { handles.append($0) }
        let result = try XCTUnwrap(handles.first)
        defer { ntk_clipboard_read_result_free(result) }
        XCTAssertEqual(ntk_clipboard_read_result_change_count(result), count)
        XCTAssertEqual(ntk_clipboard_read_result_item_count(result), 2)
        var size = 0
        let types = (0..<ntk_clipboard_read_result_item_type_count(result, 0)).map { String(cString: ntk_clipboard_read_result_item_type_at(result, 0, $0, &size)) }
        XCTAssertTrue(types.contains("public.utf8-plain-text") && types.contains("public.html"), "\(types)")
        let data = try XCTUnwrap(ntk_clipboard_read_result_data(result, 0, "public.utf8-plain-text", &size))
        XCTAssertEqual(String(decoding: UnsafeBufferPointer(start: data, count: size), as: UTF8.self), "hello")
        XCTAssertNil(ntk_clipboard_read_result_data(result, 0, "public.png", &size))
        XCTAssertEqual(size, 0)
        XCTAssertNil(ntk_clipboard_read_result_item_type_at(result, 5, 0, &size), "an index out of range")
        XCTAssertEqual(ntk_clipboard_read_result_item_type_count(result, 5), 0)

        let filter = inputs.array([Optional(inputs.text("public.html"))])
        let (snapshotProbe, snapshot) = completed { ntk_clipboard_get_snapshot_async(filter, 1, scope, probeSnapshot, $0.userData, probeRelease) }
        XCTAssertEqual(snapshot, "snapshot error=0 system=0 snapshot=handle")
        var snapshots: [OpaquePointer] = []
        snapshotProbe.free { snapshots.append($0) }
        let handle = try XCTUnwrap(snapshots.first)
        defer { ntk_clipboard_snapshot_free(handle) }
        XCTAssertEqual(ntk_clipboard_snapshot_change_count(handle), count)
        XCTAssertEqual(ntk_clipboard_snapshot_item_count(handle), 2)
        XCTAssertEqual(ntk_clipboard_snapshot_matching_count(handle), 1)
        XCTAssertEqual(ntk_clipboard_snapshot_matching_at(handle, 0), 0)
        XCTAssertEqual(ntk_clipboard_snapshot_matching_at(handle, 1), -1)
        XCTAssertGreaterThan(ntk_clipboard_snapshot_item_type_count(handle, 1), 0)

        // read_data reads the pasteboard's data for the type, which the system makes of every item that has it (the
        // TB-4 VM run read "hello\nsecond" from the two items above): one item here, so that the bytes are its own.
        let single = inputs.content([[("public.utf8-plain-text", "hello")]])
        _ = completed { ntk_clipboard_copy_async(single, nil, scope, probeChangeCount, $0.userData, probeRelease) }
        let type = inputs.text("public.utf8-plain-text")
        let (_, bytes) = completed { ntk_clipboard_read_data_async(type, scope, probeBytes, $0.userData, probeRelease) }
        XCTAssertEqual(bytes, "bytes error=0 system=0 data=hello")
        let missing = inputs.text("com.example.none")
        let (_, none) = completed { ntk_clipboard_read_data_async(missing, scope, probeBytes, $0.userData, probeRelease) }
        XCTAssertEqual(none, "bytes error=0 system=0 data=nil", "no item of the type is NONE with NULL, as in 1.x")

        let (_, cleared) = completed { ntk_clipboard_clear_async(scope, probeChangeCount, $0.userData, probeRelease) }
        XCTAssertGreaterThan(try XCTUnwrap(changeCount(of: cleared)), count)
        let (emptyProbe, emptyRead) = completed { ntk_clipboard_read_async(scope, probeRead, $0.userData, probeRelease) }
        XCTAssertEqual(emptyRead, "read error=0 system=0 result=handle", "no item is still a handle")
        emptyProbe.free { handle in
            XCTAssertEqual(ntk_clipboard_read_result_item_count(handle), 0)
            ntk_clipboard_read_result_free(handle)
        }
    }

    func testAUniquePasteboardAndTheRemovals() throws {
        var request = ntk_clipboard_create_request()
        request.struct_size = UInt32(MemoryLayout<ntk_clipboard_create_request>.size)
        request.kind = ntk_clipboard_scope_kind(NTK_CLIPBOARD_SCOPE_UNIQUE)
        let pointer = inputs.one(request)
        let (_, line) = completed { ntk_clipboard_create_pasteboard_async(pointer, probeScope, $0.userData, probeRelease) }
        XCTAssertTrue(line.hasPrefix("scope error=0 system=0 kind=\(NTK_CLIPBOARD_SCOPE_UNIQUE) name="), line)
        let name = String(line.split(separator: "=").last ?? "")
        let unique = inputs.scope(NTK_CLIPBOARD_SCOPE_UNIQUE, name)
        let (_, removed) = completed { ntk_clipboard_remove_pasteboard_async(unique, probeDone, $0.userData, probeRelease) }
        XCTAssertEqual(removed, "done error=0 system=0")

        var general = ntk_clipboard_scope()
        general.struct_size = UInt32(MemoryLayout<ntk_clipboard_scope>.size)
        let generalPointer = inputs.one(general)
        let (_, refused) = completed { ntk_clipboard_remove_pasteboard_async(generalPointer, probeDone, $0.userData, probeRelease) }
        XCTAssertEqual(refused, "done error=\(NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL) system=0")
    }

    /// The JSON of `detect_values` has the 1.x bridge's form: every key, sorted, `null` and `[]` for nothing found.
    func testTheValuesJsonOfNothingFound() throws {
        let values = ClipboardDetectedValues(patterns: [])
        let text = try XCTUnwrap(ClipboardValuesJson.text(of: values))
        XCTAssertEqual(text, #"{"calendarEvents":[],"emailAddresses":[],"flightNumbers":[],"links":[],"moneyAmounts":[],"number":null,"# +
                       #""patterns":[],"phoneNumbers":[],"postalAddresses":[],"probableWebSearch":null,"probableWebURL":null,"# +
                       #""shipmentTrackingNumbers":[]}"#)
    }

    /// A number that is not finite is `null`, U+0000 is U+FFFD, a date is ISO 8601 in UTC to the second, and the
    /// slashes are escaped as the bridge's `JSONEncoder` escapes them.
    func testTheValuesJsonOfValues() throws {
        let values = ClipboardDetectedValues(
            patterns: [.number, .links, .calendarEvents], number: .infinity,
            links: [ClipboardDetectedLink(matchedString: "a\u{0}b", url: "https://e.x/p")],
            calendarEvents: [ClipboardDetectedCalendarEvent(matchedString: "m", isAllDay: false, startDate: Date(timeIntervalSince1970: 0.5),
                                                            startTimeZoneIdentifier: nil, endDate: nil, endTimeZoneIdentifier: nil)],
            moneyAmounts: [ClipboardDetectedMoneyAmount(matchedString: "$1", currencyCode: "USD", amount: 1.5)])
        let text = try XCTUnwrap(ClipboardValuesJson.text(of: values))
        XCTAssertTrue(text.contains(#""url":"https:\/\/e.x\/p""#), text)
        let object = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(text.utf8)) as? [String: Any])
        XCTAssertTrue(object["number"] is NSNull)
        XCTAssertEqual(object["patterns"] as? [String], ["calendarEvents", "links", "number"])
        let link = try XCTUnwrap((object["links"] as? [[String: Any]])?.first)
        XCTAssertEqual(link["matchedString"] as? String, "a\u{FFFD}b")
        let event = try XCTUnwrap((object["calendarEvents"] as? [[String: Any]])?.first)
        XCTAssertEqual(event["startDate"] as? String, "1970-01-01T00:00:00Z")
        XCTAssertTrue(event["endDate"] is NSNull)
        XCTAssertEqual(Set(event.keys), ["matchedString", "isAllDay", "startDate", "startTimeZoneIdentifier", "endDate", "endTimeZoneIdentifier"])
        let money = try XCTUnwrap((object["moneyAmounts"] as? [[String: Any]])?.first)
        XCTAssertEqual(money["amount"] as? Double, 1.5)
        XCTAssertEqual(money["currencyCode"] as? String, "USD")
        XCTAssertEqual(object.count, 12, "every key, always")
    }
}
