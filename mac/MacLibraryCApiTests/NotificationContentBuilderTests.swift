//
//  NotificationContentBuilderTests.swift
//  MacLibraryCApiTests
//

import Foundation
@testable import MacLibrary
import XCTest
@testable import MacLibraryCApi

/// The content builder of Notification.h (C ABI design part 2, 6.3; MP2-11; TB-5): `_create`, the setters, the
/// userInfo with its reserved key, the badge, NULL and a handle of another type, and the copy an operation takes. The
/// host has an app bundle, so `_create` works here (its NOT_SUPPORTED is the hostless target's).
final class NotificationContentBuilderTests: VMGatedTestCase {
    private let none = ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
    private let invalid = ntk_notification_error(NTK_NOTIFICATION_ERROR_INVALID_PARAMETER)

    private func make(_ id: String = "n1", _ title: String = "Title") throws -> OpaquePointer {
        var content: OpaquePointer?
        XCTAssertEqual(ntk_notification_content_create(id, title, &content), none)
        return try XCTUnwrap(content)
    }

    func testCreateAndTheSetters() throws {
        let content = try make()
        defer { ntk_notification_content_free(content) }
        XCTAssertEqual(NotificationContentBuilders.snapshot(content), NotificationContentValue(id: "n1", title: "Title"))
        XCTAssertEqual(ntk_notification_content_set_body(content, "Body"), none)
        XCTAssertEqual(ntk_notification_content_set_subtitle(content, "Sub"), none)
        XCTAssertEqual(ntk_notification_content_set_category(content, "reply"), none)
        XCTAssertEqual(ntk_notification_content_add_user_info(content, "k", "1"), none)
        XCTAssertEqual(ntk_notification_content_add_user_info(content, "k", "2"), none, "the same key is replaced")
        XCTAssertEqual(ntk_notification_content_add_user_info(content, "other", ""), none)
        XCTAssertEqual(ntk_notification_content_set_badge(content, 0), none)
        let value = try XCTUnwrap(NotificationContentBuilders.snapshot(content))
        XCTAssertEqual(value, NotificationContentValue(id: "n1", title: "Title", body: "Body", subtitle: "Sub", categoryIdentifier: "reply",
                                                      userInfo: ["k": "2", "other": ""], badge: 0))
        let made = value.makeContent()
        XCTAssertEqual(made.id, "n1")
        XCTAssertEqual(made.body, "Body")
        XCTAssertEqual(made.userInfo, ["k": "2", "other": ""])
        XCTAssertEqual(made.badge, 0)

        // NULL removes a text.
        XCTAssertEqual(ntk_notification_content_set_body(content, nil), none)
        XCTAssertEqual(ntk_notification_content_set_subtitle(content, nil), none)
        XCTAssertEqual(ntk_notification_content_set_category(content, nil), none)
        let cleared = try XCTUnwrap(NotificationContentBuilders.snapshot(content))
        XCTAssertNil(cleared.body)
        XCTAssertNil(cleared.subtitle)
        XCTAssertNil(cleared.categoryIdentifier)
    }

    /// The copy is the value at the time of the call: what the caller does to the builder later does not reach it.
    func testTheSnapshotIsACopy() throws {
        let content = try make()
        let taken = try XCTUnwrap(NotificationContentBuilders.snapshot(content))
        XCTAssertEqual(ntk_notification_content_set_body(content, "later"), none)
        ntk_notification_content_free(content)
        XCTAssertNil(taken.body)
        XCTAssertNil(NotificationContentValue(id: "x", title: "y").makeContent().userInfo, "no entry is no userInfo")
        XCTAssertNil(NotificationContentValue(id: "x", title: "y").makeContent().badge, "no call keeps the badge")
    }

    /// The empty title is a limit of macOS, kept on purpose (part 2, 16 章); iOS takes it.
    func testWhatCreateRefuses() {
        var content: OpaquePointer? = OpaquePointer(bitPattern: 8)
        for (id, title) in [(nil, "t"), ("", "t"), ("i", nil), ("i", "")] as [(String?, String?)] {
            content = OpaquePointer(bitPattern: 8)
            let error = id.withOptionalCString { idPointer in title.withOptionalCString { ntk_notification_content_create(idPointer, $0, &content) } }
            XCTAssertEqual(error, invalid, "\(String(describing: id)) \(String(describing: title))")
            XCTAssertNil(content, "the output is NULL on every failure")
        }
        XCTAssertEqual(ntk_notification_content_create("i", "t", nil), invalid)
        let bad: [UInt8] = [0x41, 0xC3, 0x28, 0]
        bad.withUnsafeBufferPointer { buffer in
            buffer.baseAddress!.withMemoryRebound(to: CChar.self, capacity: bad.count) { text in
                XCTAssertEqual(ntk_notification_content_create(text, "t", &content), invalid)
            }
        }
    }

    /// A setter that refuses leaves the builder as it was.
    func testWhatTheSettersRefuse() throws {
        let content = try make()
        defer { ntk_notification_content_free(content) }
        XCTAssertEqual(ntk_notification_content_add_user_info(content, NotificationContentBuilders.reservedUserInfoKey, "1"), invalid)
        XCTAssertEqual(ntk_notification_content_add_user_info(content, "", "1"), invalid)
        XCTAssertEqual(ntk_notification_content_add_user_info(content, nil, "1"), invalid)
        XCTAssertEqual(ntk_notification_content_add_user_info(content, "k", nil), invalid)
        XCTAssertEqual(ntk_notification_content_set_badge(content, -2), invalid)
        XCTAssertEqual(ntk_notification_content_set_badge(content, Int32.min), invalid)
        // A limit of macOS, kept on purpose (part 2, 16 章: the input limits that differ from iOS).
        XCTAssertEqual(ntk_notification_content_set_category(content, String(repeating: "c", count: 65)), invalid)
        XCTAssertEqual(NotificationContentBuilders.snapshot(content), NotificationContentValue(id: "n1", title: "Title"))
    }

    /// "" takes the category off, as NULL does and as on iOS (AP-5, 2026-12-01).
    func testTheEmptyCategoryTakesItOff() throws {
        let content = try make()
        defer { ntk_notification_content_free(content) }
        XCTAssertEqual(ntk_notification_content_set_category(content, "reply"), none)
        XCTAssertEqual(NotificationContentBuilders.snapshot(content)?.categoryIdentifier, "reply")
        XCTAssertEqual(ntk_notification_content_set_category(content, ""), none)
        XCTAssertNil(NotificationContentBuilders.snapshot(content)?.categoryIdentifier)
        XCTAssertNil(NotificationContentBuilders.snapshot(content)?.makeContent().categoryIdentifier)
        XCTAssertEqual(ntk_notification_content_set_category(content, String(repeating: "c", count: 64)), none)
    }

    /// -1 is "not set", as on iOS (AP-5, 2026-12-01): it takes back a badge set before, and the content changes no badge.
    func testMinusOneIsABadgeNotSet() throws {
        let content = try make()
        defer { ntk_notification_content_free(content) }
        XCTAssertEqual(ntk_notification_content_set_badge(content, 3), none)
        XCTAssertEqual(NotificationContentBuilders.snapshot(content)?.badge, 3)
        XCTAssertEqual(ntk_notification_content_set_badge(content, -1), none)
        XCTAssertEqual(NotificationContentBuilders.snapshot(content), NotificationContentValue(id: "n1", title: "Title"))
        XCTAssertNil(NotificationContentBuilders.snapshot(content)?.makeContent().badge)
    }

    /// The reserved key is the library's own marker (MP2-11; `NotificationMarker` is internal to `MacLibrary`).
    func testTheReservedKeyIsTheLibrarysMarker() {
        XCTAssertEqual(NotificationContentBuilders.reservedUserInfoKey, NotificationMarker.key)
    }

    func testNullAndAnotherHandle() {
        let other = Handle.makeString("x")
        defer { Handle.free(other) }
        for handle in [nil, other] {
            XCTAssertEqual(ntk_notification_content_set_body(handle, "b"), invalid)
            XCTAssertEqual(ntk_notification_content_set_subtitle(handle, nil), invalid)
            XCTAssertEqual(ntk_notification_content_set_category(handle, nil), invalid)
            XCTAssertEqual(ntk_notification_content_add_user_info(handle, "k", "v"), invalid)
            XCTAssertEqual(ntk_notification_content_set_badge(handle, 1), invalid)
            XCTAssertNil(NotificationContentBuilders.snapshot(handle))
        }
        ntk_notification_content_free(nil)
    }
}

private extension Optional where Wrapped == String {
    func withOptionalCString<Result>(_ body: (UnsafePointer<CChar>?) -> Result) -> Result {
        switch self {
        case .some(let text): return text.withCString(body)
        case .none: return body(nil)
        }
    }
}
