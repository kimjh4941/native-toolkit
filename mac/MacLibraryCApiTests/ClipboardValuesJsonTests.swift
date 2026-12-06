//
//  ClipboardValuesJsonTests.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

/// The JSON of `ntk_clipboard_detect_values_async` against the 1.x bridge, field by field (C ABI design part 2, 6.1,
/// MP2-9; TB-3〜TB-5 review B-2). The golden below is the 1.x bridge's output for `everyField` (its encoder copied in
/// `LegacyClipboardValuesJson`), checked here against that encoder as well, so that it is not only what the C ABI chose.
/// The C ABI's two own differences (a number that is not finite, U+0000) are a case of their own. Over a stand-in of
/// the manager: no pasteboard is read.
@MainActor
final class ClipboardValuesJsonTests: VMGatedTestCase {
    private var fake: FakeClipboard!

    override func setUp() async throws {
        fake = FakeClipboard()
        ClipboardReceiver.use(fake.operations())
    }

    override func tearDown() async throws {
        ClipboardReceiver.use(.manager)
    }

    /// 2026-01-01T09:00:00Z and 10:00:00Z.
    private static let start = Date(timeIntervalSince1970: 1_767_258_000)
    private static let end = Date(timeIntervalSince1970: 1_767_261_600)

    /// Every one of the 11 patterns with a value, each optional both present and absent, every sub-field, and the dates
    /// with their time zones.
    private static let everyField = ClipboardDetectedValues(
        patterns: Set(ClipboardDetectionPattern.allCases),
        probableWebURL: "https://example.com/a",
        probableWebSearch: "swift json",
        number: 42,
        links: [ClipboardDetectedLink(matchedString: "example.com", url: "http://example.com/")],
        phoneNumbers: [ClipboardDetectedPhoneNumber(matchedString: "+1 555 0100", phoneNumber: "+15550100", label: "work"),
                       ClipboardDetectedPhoneNumber(matchedString: "555 0101", phoneNumber: "5550101", label: nil)],
        emailAddresses: [ClipboardDetectedEmailAddress(matchedString: "a@example.com", emailAddress: "a@example.com", label: "home"),
                         ClipboardDetectedEmailAddress(matchedString: "b@example.com", emailAddress: "b@example.com", label: nil)],
        postalAddresses: [ClipboardDetectedPostalAddress(matchedString: "1 Main St, Springfield", street: "1 Main St", city: "Springfield",
                                                         state: "IL", postalCode: "62701", country: "US"),
                          ClipboardDetectedPostalAddress(matchedString: "Somewhere", street: nil, city: nil, state: nil, postalCode: nil,
                                                         country: nil)],
        calendarEvents: [ClipboardDetectedCalendarEvent(matchedString: "Jan 1 2026 9:00-10:00", isAllDay: false, startDate: start,
                                                        startTimeZoneIdentifier: "Asia/Tokyo", endDate: end, endTimeZoneIdentifier: "UTC"),
                         ClipboardDetectedCalendarEvent(matchedString: "tomorrow", isAllDay: true, startDate: nil, startTimeZoneIdentifier: nil,
                                                        endDate: nil, endTimeZoneIdentifier: nil)],
        shipmentTrackingNumbers: [ClipboardDetectedShipmentTracking(matchedString: "1Z999AA10123456784", carrier: "UPS",
                                                                    trackingNumber: "1Z999AA10123456784")],
        flightNumbers: [ClipboardDetectedFlightNumber(matchedString: "NH 1", airline: "NH", flightNumber: "1")],
        moneyAmounts: [ClipboardDetectedMoneyAmount(matchedString: "$12.50", currencyCode: "USD", amount: 12.5)])

    /// The 1.x bridge's JSON of `everyField`: the keys sorted at every level, `null` for an absent optional, the slashes
    /// escaped, the dates in UTC to the second.
    private static let golden =
        #"{"calendarEvents":[{"endDate":"2026-01-01T10:00:00Z","endTimeZoneIdentifier":"UTC","isAllDay":false,"# +
        #""matchedString":"Jan 1 2026 9:00-10:00","startDate":"2026-01-01T09:00:00Z","startTimeZoneIdentifier":"Asia\/Tokyo"},"# +
        #"{"endDate":null,"endTimeZoneIdentifier":null,"isAllDay":true,"matchedString":"tomorrow","startDate":null,"# +
        #""startTimeZoneIdentifier":null}],"# +
        #""emailAddresses":[{"emailAddress":"a@example.com","label":"home","matchedString":"a@example.com"},"# +
        #"{"emailAddress":"b@example.com","label":null,"matchedString":"b@example.com"}],"# +
        #""flightNumbers":[{"airline":"NH","flightNumber":"1","matchedString":"NH 1"}],"# +
        #""links":[{"matchedString":"example.com","url":"http:\/\/example.com\/"}],"# +
        #""moneyAmounts":[{"amount":12.5,"currencyCode":"USD","matchedString":"$12.50"}],"# +
        #""number":42,"# +
        #""patterns":["calendarEvents","emailAddresses","flightNumbers","links","moneyAmounts","number","phoneNumbers","# +
        #""postalAddresses","probableWebSearch","probableWebURL","shipmentTrackingNumbers"],"# +
        #""phoneNumbers":[{"label":"work","matchedString":"+1 555 0100","phoneNumber":"+15550100"},"# +
        #"{"label":null,"matchedString":"555 0101","phoneNumber":"5550101"}],"# +
        #""postalAddresses":[{"city":"Springfield","country":"US","matchedString":"1 Main St, Springfield","postalCode":"62701","# +
        #""state":"IL","street":"1 Main St"},"# +
        #"{"city":null,"country":null,"matchedString":"Somewhere","postalCode":null,"state":null,"street":null}],"# +
        #""probableWebSearch":"swift json","probableWebURL":"https:\/\/example.com\/a","# +
        #""shipmentTrackingNumbers":[{"carrier":"UPS","matchedString":"1Z999AA10123456784","trackingNumber":"1Z999AA10123456784"}]}"#

    /// The golden is the 1.x bridge's output, and the C ABI gives the same text.
    func testEveryFieldIsTheBridgesJson() throws {
        let legacy = try XCTUnwrap(LegacyClipboardValuesJson.encodeDetectedValues(Self.everyField))
        XCTAssertEqual(legacy, Self.golden, "the golden is what the 1.x bridge gives")
        let text = try XCTUnwrap(ClipboardValuesJson.text(of: Self.everyField))
        XCTAssertEqual(text, legacy)
    }

    /// Field by field: each of the 12 keys and each sub-field of an element compared on its own, so that a difference
    /// names its field.
    func testEachFieldIsTheBridgesField() throws {
        let legacy = try object(XCTUnwrap(LegacyClipboardValuesJson.encodeDetectedValues(Self.everyField)))
        let text = try object(XCTUnwrap(ClipboardValuesJson.text(of: Self.everyField)))
        XCTAssertEqual(Set(text.keys), Set(legacy.keys))
        XCTAssertEqual(text.count, 12, "every key, always")
        for (key, theirs) in legacy.sorted(by: { $0.key < $1.key }) {
            let mine = text[key]
            if let theirs = theirs as? [[String: Any]], let mine = mine as? [[String: Any]] {
                XCTAssertEqual(mine.count, theirs.count, key)
                XCTAssertFalse(theirs.isEmpty, "\(key): the fixture has a value")
                for (index, (element, expected)) in zip(mine, theirs).enumerated() {
                    XCTAssertEqual(Set(element.keys), Set(expected.keys), "\(key)[\(index)]")
                    for (field, value) in expected.sorted(by: { $0.key < $1.key }) {
                        XCTAssertEqual(element[field].map { String(describing: $0) }, String(describing: value), "\(key)[\(index)].\(field)")
                    }
                }
            } else {
                XCTAssertFalse(theirs is NSNull, "\(key): the fixture has a value")
                XCTAssertEqual(mine.map { String(describing: $0) }, String(describing: theirs), key)
            }
        }
    }

    /// The C ABI's own differences, against the bridge: a number that is not finite is `null` where the bridge gave no
    /// JSON at all, and U+0000 in a text is U+FFFD where the bridge escaped it. Nothing else differs.
    func testTheCABIsOwnDifferencesFromTheBridge() throws {
        let notFinite = ClipboardDetectedValues(
            patterns: [.number, .moneyAmounts], number: .nan,
            moneyAmounts: [ClipboardDetectedMoneyAmount(matchedString: "x", currencyCode: "USD", amount: .infinity)])
        XCTAssertNil(LegacyClipboardValuesJson.encodeDetectedValues(notFinite), "the bridge's encoder refuses a number that is not finite")
        let text = try object(XCTUnwrap(ClipboardValuesJson.text(of: notFinite)))
        XCTAssertTrue(text["number"] is NSNull)
        let money = try XCTUnwrap((text["moneyAmounts"] as? [[String: Any]])?.first)
        XCTAssertTrue(money["amount"] is NSNull)

        let withNul = ClipboardDetectedValues(
            patterns: [.links, .phoneNumbers], probableWebSearch: "a\u{0}b",
            links: [ClipboardDetectedLink(matchedString: "c\u{0}d", url: "http://e.x/")],
            phoneNumbers: [ClipboardDetectedPhoneNumber(matchedString: "1", phoneNumber: "1", label: "l\u{0}")])
        let legacy = try XCTUnwrap(LegacyClipboardValuesJson.encodeDetectedValues(withNul))
        XCTAssertTrue(legacy.contains(#"\u0000"#), legacy)
        let mine = try XCTUnwrap(ClipboardValuesJson.text(of: withNul))
        XCTAssertFalse(mine.contains(#"\u0000"#), mine)
        XCTAssertEqual(mine, legacy.replacingOccurrences(of: #"\u0000"#, with: "\u{FFFD}"))
    }

    /// Through the completion of `detect_values_async`: the same JSON as an `ntk_string`, then one release.
    func testTheAsyncCompletionGivesTheSameJson() {
        fake.detectedValues = Self.everyField
        let probe = ClipboardProbe()
        var id: UInt64 = 0
        let all = ntk_clipboard_patterns((1 << 11) - 1)
        XCTAssertEqual(ntk_clipboard_detect_values_async(all, nil, probeValues, probe.userData, probeRelease, &id), clipboardNone)
        XCTAssertNotEqual(id, 0)
        runMainUntil { fake.pendingDetections == 1 }
        XCTAssertEqual(fake.calls, ["detectValues 11"])
        fake.finishDetections()
        runMainUntil { probe.releases.count == 1 }
        settleMain()
        XCTAssertEqual(probe.calls, ["values id=\(id) error=0 system=0 json=\(Self.golden)", "release"])
        XCTAssertEqual(probe.releases, [true])
    }

    private func object(_ text: String) throws -> [String: Any] {
        try XCTUnwrap(JSONSerialization.jsonObject(with: Data(text.utf8)) as? [String: Any])
    }
}
