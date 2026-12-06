//
//  ClipboardEntryTests.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

/// The entries of Clipboard.h (C ABI design part 2, 12.1 "入口の検査" and "写しの表"): what is rejected returns its
/// error, calls `release` on the calling thread before it returns and never calls the callback; NULL, empty and
/// unspecified values of 6.1; and the table of 11.3. Nothing here reaches a pasteboard: what is accepted goes to a
/// stand-in.
@MainActor
final class ClipboardEntryTests: VMGatedTestCase {
    private var inputs: CInputs!
    private var fake: FakeClipboard!

    override func setUp() async throws {
        inputs = CInputs()
        fake = FakeClipboard()
        ClipboardReceiver.use(fake.operations())
    }

    override func tearDown() async throws {
        ClipboardReceiver.use(.manager)
        inputs.free()
    }

    /// The error and that only `release` ran, on this thread, before the function returned.
    private func assertRejected(_ expected: Int, file: StaticString = #filePath, line: UInt = #line,
                                _ call: (ClipboardProbe) -> ntk_clipboard_error) {
        let probe = ClipboardProbe()
        XCTAssertEqual(call(probe), ntk_clipboard_error(expected), file: file, line: line)
        XCTAssertEqual(probe.calls, ["release"], "release before it returned, and no callback", file: file, line: line)
        XCTAssertEqual(probe.releases, [true], file: file, line: line)
        settleMain()
        XCTAssertEqual(probe.calls, ["release"], "nothing later either", file: file, line: line)
    }

    private var namedScope: UnsafePointer<ntk_clipboard_scope> { inputs.scope(NTK_CLIPBOARD_SCOPE_NAMED, "com.example.test") }

    // MARK: - NULL and the callbacks

    func testANullCallbackIsRejected() {
        let content = inputs.content([[("public.utf8-plain-text", "a")]])
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_copy_async(content, nil, nil, nil, $0.userData, probeRelease) }
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_read_async(nil, nil, $0.userData, probeRelease) }
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_clear_async(nil, nil, $0.userData, probeRelease) }
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) {
            ntk_clipboard_detect_metadata_async(nil, nil, $0.userData, probeRelease, nil)
        }
    }

    func testRequiredStructsAreRequired() {
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_copy_async(nil, nil, nil, probeChangeCount, $0.userData, probeRelease) }
        let content = inputs.content([[("public.utf8-plain-text", "a")]])
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_append_async(content, nil, probeChangeCount, $0.userData, probeRelease) }
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_read_data_async(nil, nil, probeBytes, $0.userData, probeRelease) }
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_create_pasteboard_async(nil, probeScope, $0.userData, probeRelease) }
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_remove_pasteboard_async(nil, probeDone, $0.userData, probeRelease) }
    }

    func testARejectionWithoutReleaseReturnsTheError() {
        XCTAssertEqual(ntk_clipboard_copy_async(nil, nil, nil, probeChangeCount, nil, nil), clipboardInvalid)
    }

    // MARK: - Content (6.1)

    func testEmptyContentAndEmptyItemsAreTheirOwnErrors() {
        var content = ntk_clipboard_write_content()
        content.struct_size = UInt32(MemoryLayout<ntk_clipboard_write_content>.size)
        let empty = inputs.one(content)
        assertRejected(NTK_CLIPBOARD_ERROR_EMPTY_CONTENT) { ntk_clipboard_copy_async(empty, nil, nil, probeChangeCount, $0.userData, probeRelease) }

        var item = ntk_clipboard_item()
        item.struct_size = UInt32(MemoryLayout<ntk_clipboard_item>.size)
        content.items = inputs.array([item])
        content.item_count = 1
        let emptyItem = inputs.one(content)
        assertRejected(NTK_CLIPBOARD_ERROR_EMPTY_ITEMS) { ntk_clipboard_copy_async(emptyItem, nil, nil, probeChangeCount, $0.userData, probeRelease) }
    }

    func testATypeTwiceInAnItemIsRejected() {
        let content = inputs.content([[("public.utf8-plain-text", "a"), ("public.utf8-plain-text", "b")]])
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_copy_async(content, nil, nil, probeChangeCount, $0.userData, probeRelease) }
    }

    func testNullDataOfSizeZeroIsEmptyDataAndOfAnotherSizeIsRejected() {
        var representation = ntk_clipboard_representation()
        representation.struct_size = UInt32(MemoryLayout<ntk_clipboard_representation>.size)
        representation.type = inputs.text("public.data")
        representation.size = 3
        var item = ntk_clipboard_item()
        item.struct_size = UInt32(MemoryLayout<ntk_clipboard_item>.size)
        item.representations = inputs.array([representation])
        item.representation_count = 1
        var content = ntk_clipboard_write_content()
        content.struct_size = UInt32(MemoryLayout<ntk_clipboard_write_content>.size)
        content.items = inputs.array([item])
        content.item_count = 1
        let pointer = inputs.one(content)
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_copy_async(pointer, nil, nil, probeChangeCount, $0.userData, probeRelease) }
    }

    func testAStructSizeBelowTheStructOrAReservedFieldIsRejected() {
        var content = ntk_clipboard_write_content()
        content.struct_size = 8
        let small = inputs.one(content)
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_copy_async(small, nil, nil, probeChangeCount, $0.userData, probeRelease) }

        var scope = ntk_clipboard_scope()
        scope.struct_size = UInt32(MemoryLayout<ntk_clipboard_scope>.size)
        scope.reserved1 = 1
        let reserved = inputs.one(scope)
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_read_async(reserved, probeRead, $0.userData, probeRelease) }

        var options = ntk_clipboard_write_options()
        options.struct_size = UInt32(MemoryLayout<ntk_clipboard_write_options>.size)
        options.reserved1.3 = 1
        let badOptions = inputs.one(options)
        let text = inputs.content([[("public.utf8-plain-text", "a")]])
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_copy_async(text, badOptions, nil, probeChangeCount, $0.userData, probeRelease) }
    }

    func testNotStrictUTF8IsRejected() {
        let bad: [CChar] = [CChar(bitPattern: 0xC3), 0x28, 0]
        bad.withUnsafeBufferPointer { type in
            assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_read_data_async(type.baseAddress, nil, probeBytes, $0.userData, probeRelease) }
        }
    }

    // MARK: - Scopes (6.1)

    func testTheGeneralScopeTakesNoNameAndTheOthersNeedOne() {
        let general = inputs.scope(NTK_CLIPBOARD_SCOPE_GENERAL, "x")
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_read_async(general, probeRead, $0.userData, probeRelease) }
        for kind in [NTK_CLIPBOARD_SCOPE_NAMED, NTK_CLIPBOARD_SCOPE_UNIQUE] {
            let unnamed = inputs.scope(kind, nil)
            assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_read_async(unnamed, probeRead, $0.userData, probeRelease) }
            let empty = inputs.scope(kind, "")
            assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_read_async(empty, probeRead, $0.userData, probeRelease) }
        }
        let unknown = inputs.scope(7, "x")
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_read_async(unknown, probeRead, $0.userData, probeRelease) }
    }

    func testNullAndZeroFilledScopesAreTheGeneralPasteboard() throws {
        XCTAssertEqual(try ClipboardMapping.scope(nil), .general)
        var scope = ntk_clipboard_scope()
        scope.struct_size = UInt32(MemoryLayout<ntk_clipboard_scope>.size)
        XCTAssertEqual(try ClipboardMapping.scope(inputs.one(scope)), .general)
        XCTAssertEqual(try ClipboardMapping.scope(namedScope), .named("com.example.test"))
    }

    func testTheCreateRequest() throws {
        var request = ntk_clipboard_create_request()
        request.struct_size = UInt32(MemoryLayout<ntk_clipboard_create_request>.size)
        request.kind = ntk_clipboard_scope_kind(NTK_CLIPBOARD_SCOPE_UNIQUE)
        XCTAssertEqual(try ClipboardMapping.creationRequest(inputs.one(request)), .unique)
        request.name = inputs.text("x")
        let uniqueWithName = inputs.one(request)
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_create_pasteboard_async(uniqueWithName, probeScope, $0.userData, probeRelease) }
        request.kind = ntk_clipboard_scope_kind(NTK_CLIPBOARD_SCOPE_NAMED)
        XCTAssertEqual(try ClipboardMapping.creationRequest(inputs.one(request)), .named("x"))
        request.kind = ntk_clipboard_scope_kind(NTK_CLIPBOARD_SCOPE_GENERAL)
        let general = inputs.one(request)
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_create_pasteboard_async(general, probeScope, $0.userData, probeRelease) }
    }

    // MARK: - Options, ownership, filters, patterns, interval (6.1)

    func testNullAndZeroFilledOptionsAreLocalOnly() throws {
        XCTAssertEqual(try ClipboardMapping.options(nil), .default)
        XCTAssertTrue(try ClipboardMapping.options(nil).localOnly)
        var options = ntk_clipboard_write_options()
        options.struct_size = UInt32(MemoryLayout<ntk_clipboard_write_options>.size)
        XCTAssertEqual(try ClipboardMapping.options(inputs.one(options)), .default)
        options.not_local_only = 1
        XCTAssertFalse(try ClipboardMapping.options(inputs.one(options)).localOnly)
    }

    func testTheOwnershipScopeMayBeNull() throws {
        var ownership = ntk_clipboard_ownership()
        ownership.struct_size = UInt32(MemoryLayout<ntk_clipboard_ownership>.size)
        ownership.change_count = 7
        XCTAssertEqual(try ClipboardMapping.ownership(inputs.one(ownership)), PasteboardOwnership(scope: .general, changeCount: 7))
        ownership.scope = namedScope
        XCTAssertEqual(try ClipboardMapping.ownership(inputs.one(ownership)), PasteboardOwnership(scope: .named("com.example.test"), changeCount: 7))
    }

    func testTheSnapshotFilter() throws {
        XCTAssertNil(try ClipboardMapping.matchingTypes(nil, count: 0))
        let types = inputs.array([Optional(inputs.text("public.png"))])
        XCTAssertEqual(try ClipboardMapping.matchingTypes(types, count: 1), ["public.png"])
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_get_snapshot_async(types, 0, nil, probeSnapshot, $0.userData, probeRelease) }
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_get_snapshot_async(nil, 1, nil, probeSnapshot, $0.userData, probeRelease) }
    }

    func testPatterns() throws {
        assertRejected(NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS) { ntk_clipboard_detect_patterns_async(0, nil, probePatterns, $0.userData, probeRelease, nil) }
        assertRejected(NTK_CLIPBOARD_ERROR_INVALID_PARAMETER) { ntk_clipboard_detect_values_async(1 << 11, nil, probeValues, $0.userData, probeRelease, nil) }
        let every = ClipboardMapping.patternBits.reduce(UInt32(0)) { $0 | $1.bit }
        XCTAssertEqual(try ClipboardMapping.patterns(every), Set(ClipboardDetectionPattern.allCases))
        XCTAssertEqual(ClipboardMapping.patternBits.map(\.pattern),
                       [.probableWebURL, .probableWebSearch, .number, .links, .emailAddresses, .phoneNumbers, .postalAddresses,
                        .calendarEvents, .flightNumbers, .moneyAmounts, .shipmentTrackingNumbers],
                       "the names and bits of iOS (2026-12-01)")
        XCTAssertEqual(ClipboardMapping.patternBits.map(\.bit), (0..<11).map { UInt32(1) << $0 })
        XCTAssertEqual(Set(ClipboardMapping.patternBits.map(\.pattern)), Set(ClipboardDetectionPattern.allCases))
        XCTAssertEqual(NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS, 1 << 4)
        XCTAssertEqual(NTK_CLIPBOARD_PATTERN_PHONE_NUMBER, 1 << 5)
        XCTAssertEqual(NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER, 1 << 10)
        for (bit, pattern) in ClipboardMapping.patternBits {
            XCTAssertEqual(ClipboardMapping.bits(of: [pattern]), bit)
        }
    }

    func testTheListenerInterval() throws {
        XCTAssertEqual(try ClipboardMapping.interval(0), MacClipboardManager.defaultObservationInterval)
        XCTAssertEqual(try ClipboardMapping.interval(60), 60)
        for bad in [-1, .nan, 60.5, .infinity] {
            let probe = ClipboardProbe()
            let out = UnsafeMutablePointer<OpaquePointer?>.allocate(capacity: 1)
            defer { out.deallocate() }
            out.initialize(to: OpaquePointer(bitPattern: 1))
            XCTAssertEqual(ntk_clipboard_add_change_listener_async(nil, bad, probeChange, probeDone, probe.userData, probeRelease, out), clipboardInvalid, "\(bad)")
            XCTAssertNil(out.pointee, "the output is NULL on a rejection")
            XCTAssertEqual(probe.calls, ["release"])
        }
    }

    // MARK: - The table of 11.3

    /// Every case of `ClipboardError` against its row of part 2, 11.3 (Swift case -> C name).
    func testEveryCaseHasTheValueOf11_3() {
        let rows: [(ClipboardError, Int)] = [
            (.emptyContent, NTK_CLIPBOARD_ERROR_EMPTY_CONTENT),
            (.emptyRepresentations(itemIndex: 0), NTK_CLIPBOARD_ERROR_EMPTY_ITEMS),
            (.emptyDetectionPatterns, NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS),
            (.invalidTypeIdentifier("x"), NTK_CLIPBOARD_ERROR_INVALID_TYPE),
            (.invalidPasteboardName("x"), NTK_CLIPBOARD_ERROR_INVALID_NAME),
            (.contentTooLarge(bytes: 2, limit: 1), NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE),
            (.pasteboardUnavailable(name: "x"), NTK_CLIPBOARD_ERROR_UNAVAILABLE),
            (.cannotReleaseStandardPasteboard(name: "x"), NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL),
            (.writeRejected, NTK_CLIPBOARD_ERROR_WRITE_REJECTED),
            (.appendRejected, NTK_CLIPBOARD_ERROR_WRITE_REJECTED),
            (.ownershipLost(expected: 1, actual: 2), NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST),
            (.emptyTypeFilter, NTK_CLIPBOARD_ERROR_INVALID_PARAMETER),
            (.detectionUnavailable(minimumOS: "15.4"), NTK_CLIPBOARD_ERROR_NOT_SUPPORTED),
            (.detectionDenied, NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED),
            (.detectionFailed("x"), NTK_CLIPBOARD_ERROR_DETECTION_FAILED),
            (.pasteLoadFailed("x"), NTK_CLIPBOARD_ERROR_LOAD_FAILED),
            (.pasteLoadTimedOut(seconds: 1), NTK_CLIPBOARD_ERROR_TIMED_OUT),
            (.invalidConfiguration("x"), NTK_CLIPBOARD_ERROR_INVALID_PARAMETER),
            (.cancelled, NTK_CLIPBOARD_ERROR_CANCELED),
            (.unknown("x"), NTK_CLIPBOARD_ERROR_UNKNOWN),
        ]
        for (error, value) in rows {
            XCTAssertEqual(ClipboardMapping.error(for: error), ntk_clipboard_error(value), "\(error.errorCode)")
        }
        XCTAssertEqual(Set(rows.map(\.0.errorCode)), Set(ClipboardMapping.errorValues.keys), "every row of 11.3, and no other")
        XCTAssertEqual(ClipboardMapping.error(forCode: 1600), ntk_clipboard_error(NTK_CLIPBOARD_ERROR_UNKNOWN))
        XCTAssertEqual(ClipboardMapping.error(for: CocoaError(.fileNoSuchFile)), ntk_clipboard_error(NTK_CLIPBOARD_ERROR_UNKNOWN))
    }

    func testTheAccessBehaviors() {
        XCTAssertEqual(ClipboardAccessBehavior.allCases.map(ClipboardMapping.value),
                       [NTK_CLIPBOARD_ACCESS_DEFAULT, NTK_CLIPBOARD_ACCESS_ASK, NTK_CLIPBOARD_ACCESS_ALWAYS_ALLOW,
                        NTK_CLIPBOARD_ACCESS_ALWAYS_DENY, NTK_CLIPBOARD_ACCESS_UNAVAILABLE].map { ntk_clipboard_access_behavior($0) })
    }

    /// The readers: NULL and a handle of another type read as nothing; where 0 is a value, the value is -1 (part 2,
    /// 6.1; iOS's rule since 2026-12-01).
    func testTheReadersOfNullAndAnotherHandle() {
        let other = Handle.makeString("x")
        defer { Handle.free(other) }
        for handle in [nil, other] {
            var size = 7
            XCTAssertEqual(ntk_clipboard_read_result_change_count(handle), -1)
            XCTAssertEqual(ntk_clipboard_read_result_item_count(handle), 0)
            XCTAssertEqual(ntk_clipboard_read_result_item_type_count(handle, 0), 0)
            XCTAssertNil(ntk_clipboard_read_result_item_type_at(handle, 0, 0, &size))
            XCTAssertEqual(size, 0)
            XCTAssertEqual(ntk_clipboard_snapshot_change_count(handle), -1)
            XCTAssertEqual(ntk_clipboard_snapshot_item_count(handle), 0)
            XCTAssertEqual(ntk_clipboard_snapshot_matching_count(handle), 0)
            XCTAssertEqual(ntk_clipboard_snapshot_matching_at(handle, 0), -1)
            XCTAssertEqual(ntk_clipboard_change_scope_kind(handle), -1, "0 would read as GENERAL")
            XCTAssertNil(ntk_clipboard_change_scope_name(handle, nil))
            XCTAssertEqual(ntk_clipboard_change_count(handle), -1)
        }
        ntk_clipboard_read_result_free(nil)
        ntk_clipboard_snapshot_free(nil)
        ntk_clipboard_change_free(nil)
    }

    /// Every type a read result lists finds its data by the name it was given out as, also a name with U+0000 (given
    /// out as U+FFFD, part 1, 5.9) or with an unpaired surrogate. Two names that become the same are both listed, as on
    /// iOS, and the name finds the data of the type whose own name it is (as `ntk_clipboard_read_data_async` would read
    /// it), whichever comes first (report from unity-native-plugin, 2026-12-02).
    func testEveryListedTypeFindsItsData() {
        let unpaired = NSString(characters: [0x61, 0xD800], length: 2) as String
        let items = [
            ClipboardItemData(representations: ["a\u{0}b": Data([1]), unpaired: Data([3]), "public.utf8-plain-text": Data([4])]),
            ClipboardItemData(representations: ["a\u{0}b": Data([1]), "a\u{FFFD}b": Data([2])]),
            // Neither name is the one given out: the first in the sorted order wins.
            ClipboardItemData(representations: ["a\u{FFFD}\u{0}": Data([6]), "a\u{0}\u{FFFD}": Data([5])]),
        ]
        let handle = ClipboardHandles.makeReadResult(ClipboardReadResult(items: items, changeCount: 1))
        defer { ntk_clipboard_read_result_free(handle) }
        XCTAssertEqual(listed(handle, 0), [["a\u{FFFD}", "3"], ["a\u{FFFD}b", "1"], ["public.utf8-plain-text", "4"]])
        XCTAssertEqual(listed(handle, 1), [["a\u{FFFD}b", "2"], ["a\u{FFFD}b", "2"]])
        XCTAssertEqual(listed(handle, 2), [["a\u{FFFD}\u{FFFD}", "5"], ["a\u{FFFD}\u{FFFD}", "5"]])
    }

    /// Each listed type of `item` with the first byte of its data, read back by the listed name.
    private func listed(_ handle: OpaquePointer, _ item: Int) -> [[String]] {
        (0..<ntk_clipboard_read_result_item_type_count(handle, item)).map { index -> [String] in
            var nameSize = 0
            guard let name = ntk_clipboard_read_result_item_type_at(handle, item, index, &nameSize) else { return ["type \(index) missing"] }
            XCTAssertEqual(strlen(name), nameSize, "no U+0000 cuts the name short")
            var size = 7
            guard let bytes = ntk_clipboard_read_result_data(handle, item, name, &size), size == 1 else {
                return [String(cString: name), "no data"]
            }
            return [String(cString: name), String(bytes[0])]
        }.sorted { $0[0] < $1[0] }
    }
}
