//
//  ShareTests.swift
//  MacLibraryCApiTests
//

import Foundation
import Synchronization
import XCTest
@testable import MacLibrary
@testable import MacLibraryCApi

/// A share's completion in one line, read through C; the result is freed here.
let probeShareResult: ntk_share_result_fn = { userData, error, systemCode, result in
    let name: String
    if let result {
        name = notificationText { ntk_share_result_service_name(result, $0) }
    } else {
        name = "-"
    }
    let line = "share error=\(error) system=\(systemCode) result=\(result == nil ? "nil" : "handle") completed=\(ntk_share_result_completed(result)) name=\(name)"
    ntk_share_result_free(result)
    ClipboardProbe.from(userData)?.record(line)
}

/// A repository whose picker and service wait until the test finishes them, so that a share stays in progress and no
/// sharing UI is ever shown (part 2, 12.1 "Share の同時の 2 つ目").
final class HeldShareRepository: ShareRepository, @unchecked Sendable {
    private let lock = NSLock()
    private var waiting: [CheckedContinuation<ShareResult, any Error>] = []
    private var lines: [String] = []

    var calls: [String] { lock.withLock { lines } }
    var waitingCount: Int { lock.withLock { waiting.count } }

    private func hold(_ line: String) async throws -> ShareResult {
        try await withCheckedThrowingContinuation { continuation in
            lock.withLock {
                lines.append(line)
                waiting.append(continuation)
            }
        }
    }

    func presentPicker(content: ShareContent) async throws -> ShareResult {
        try await hold("picker items=\(content.items.count) excluded=\(content.excludedServiceTitles.joined(separator: ","))")
    }

    func performService(content: ShareContent, serviceName: String) async throws -> ShareResult {
        try await hold("service \(serviceName) items=\(content.items.count) recipients=\(content.recipients.joined(separator: ",")) subject=\(content.subject ?? "nil")")
    }

    func canPerformService(content: ShareContent, serviceName: String) async throws -> Bool {
        true
    }

    /// Ends every share that waits with `result`.
    func finish(_ result: Result<ShareResult, any Error>) {
        let all = lock.withLock { () -> [CheckedContinuation<ShareResult, any Error>] in
            defer { waiting.removeAll() }
            return waiting
        }
        all.forEach { $0.resume(with: result) }
    }
}

/// Share.h (OP-42, OP-43) through C (C ABI design part 2, 6.4, 11.4; 12.1 "入口の検査", "Share の同時の 2 つ目",
/// "system_code"). The receiver's calls go to a `MacShareManager` over `HeldShareRepository`, the library's own queue
/// and rules without any window or sharing UI.
@MainActor
final class ShareTests: VMGatedTestCase {
    private var inputs: CInputs!
    private var repository: HeldShareRepository!

    override func setUp() async throws {
        inputs = CInputs()
        repository = HeldShareRepository()
        ShareReceiver.use(.manager(MacShareManager(repository: repository)))
    }

    override func tearDown() async throws {
        repository.finish(.failure(ShareError.alreadyInProgress))
        await settleMainAsync()
        // A manager over a repository that shows nothing stays after the tests, so that a late block never shows UI.
        ShareReceiver.use(.manager(MacShareManager(repository: HeldShareRepository())))
        inputs.free()
    }

    private func items(_ values: [(Int, String?)], edit: (inout ntk_share_item) -> Void = { _ in }) -> UnsafePointer<ntk_share_item> {
        inputs.array(values.map { kind, value in
            var item = ntk_share_item()
            item.struct_size = UInt32(MemoryLayout<ntk_share_item>.size)
            item.kind = ntk_share_item_kind(kind)
            item.value = value.map(inputs.text)
            edit(&item)
            return item
        })
    }

    private func request(_ values: [(Int, String?)] = [(Int(NTK_SHARE_ITEM_TEXT), "hello")], excluded: [String]? = nil,
                         edit: (inout ntk_share_request) -> Void = { _ in }) -> UnsafePointer<ntk_share_request> {
        var request = ntk_share_request()
        request.struct_size = UInt32(MemoryLayout<ntk_share_request>.size)
        request.items = items(values)
        request.item_count = values.count
        if let excluded {
            request.excluded_service_titles = inputs.array(excluded.map { Optional(inputs.text($0)) })
            request.excluded_service_title_count = excluded.count
        }
        edit(&request)
        return inputs.one(request)
    }

    private func serviceRequest(_ values: [(Int, String?)] = [(Int(NTK_SHARE_ITEM_TEXT), "hello")], recipients: [String] = [],
                                subject: String? = nil,
                                edit: (inout ntk_share_service_request) -> Void = { _ in }) -> UnsafePointer<ntk_share_service_request> {
        var request = ntk_share_service_request()
        request.struct_size = UInt32(MemoryLayout<ntk_share_service_request>.size)
        request.items = items(values)
        request.item_count = values.count
        if !recipients.isEmpty {
            request.recipients = inputs.array(recipients.map { Optional(inputs.text($0)) })
            request.recipient_count = recipients.count
        }
        request.subject = subject.map(inputs.text)
        edit(&request)
        return inputs.one(request)
    }

    private func rejected(_ expected: Int, _ name: String, file: StaticString = #filePath, line: UInt = #line,
                          _ call: (ClipboardProbe) -> ntk_share_error) {
        let probe = ClipboardProbe()
        XCTAssertEqual(call(probe), ntk_share_error(expected), name, file: file, line: line)
        XCTAssertEqual(probe.calls, ["release"], name, file: file, line: line)
        settleMain()
        XCTAssertEqual(probe.calls, ["release"], "\(name): something came after the rejection", file: file, line: line)
    }

    /// Accepted, nothing inside the call; the probe to wait on.
    private func accepted(file: StaticString = #filePath, line: UInt = #line, _ call: (ClipboardProbe) -> ntk_share_error) -> ClipboardProbe {
        let probe = ClipboardProbe()
        XCTAssertEqual(call(probe), ntk_share_error(NTK_SHARE_ERROR_NONE), "rejected at the entry", file: file, line: line)
        XCTAssertEqual(probe.calls, [], "something ran inside the call", file: file, line: line)
        return probe
    }

    private func completion(of probe: ClipboardProbe, file: StaticString = #filePath, line: UInt = #line) -> String {
        runMainUntil({ probe.releases.count == 1 }, file: file, line: line)
        settleMain()
        XCTAssertEqual(probe.releases, [true], file: file, line: line)
        XCTAssertEqual(probe.calls.count, 2, "\(probe.calls)", file: file, line: line)
        return probe.calls.first ?? "none"
    }

    // MARK: - 入口の検査

    func testTheEntryRejectsItsInputs() {
        let text = Int(NTK_SHARE_ITEM_TEXT)
        let invalid = Int(NTK_SHARE_ERROR_INVALID_PARAMETER)
        let empty = Int(NTK_SHARE_ERROR_EMPTY_CONTENT)
        let good = request()
        let goodService = serviceRequest()
        let rows: [(String, Int, (ClipboardProbe) -> ntk_share_error)] = [
            ("NULL callback", invalid, { ntk_share_content_async(good, nil, $0.userData, probeRelease) }),
            ("NULL request", invalid, { ntk_share_content_async(nil, probeShareResult, $0.userData, probeRelease) }),
            ("no item", empty, { ntk_share_content_async(self.request([]), probeShareResult, $0.userData, probeRelease) }),
            ("kind out of range", invalid, { ntk_share_content_async(self.request([(4, "x")]), probeShareResult, $0.userData, probeRelease) }),
            ("NULL value", invalid, { ntk_share_content_async(self.request([(text, nil)]), probeShareResult, $0.userData, probeRelease) }),
            ("reserved1", invalid, {
                var request = ntk_share_request()
                request.struct_size = UInt32(MemoryLayout<ntk_share_request>.size)
                request.items = self.items([(text, "x")]) { $0.reserved1 = 1 }
                request.item_count = 1
                return ntk_share_content_async(self.inputs.one(request), probeShareResult, $0.userData, probeRelease)
            }),
            ("NULL items with a count", invalid, {
                ntk_share_content_async(self.request { $0.items = nil }, probeShareResult, $0.userData, probeRelease)
            }),
            ("NULL excluded with a count", invalid, {
                ntk_share_content_async(self.request { $0.excluded_service_title_count = 1 }, probeShareResult, $0.userData, probeRelease)
            }),
            ("service NULL callback", invalid, { ntk_share_with_service_async("s", goodService, nil, $0.userData, probeRelease) }),
            ("service NULL name", invalid, { ntk_share_with_service_async(nil, goodService, probeShareResult, $0.userData, probeRelease) }),
            ("service empty name", invalid, { ntk_share_with_service_async("", goodService, probeShareResult, $0.userData, probeRelease) }),
            ("service NULL request", invalid, { ntk_share_with_service_async("s", nil, probeShareResult, $0.userData, probeRelease) }),
            ("service no item", empty, {
                ntk_share_with_service_async("s", self.serviceRequest([]), probeShareResult, $0.userData, probeRelease)
            }),
            ("service NULL recipients with a count", invalid, {
                ntk_share_with_service_async("s", self.serviceRequest { $0.recipient_count = 1 }, probeShareResult, $0.userData, probeRelease)
            }),
        ]
        for (name, expected, call) in rows {
            rejected(expected, name, call)
        }
        XCTAssertEqual(repository.calls, [])
    }

    /// The values the library gets: the four kinds, the excluded titles, the recipients and the subject.
    func testTheValuesReachTheLibrary() {
        let kinds = [(Int(NTK_SHARE_ITEM_TEXT), Optional("t")), (Int(NTK_SHARE_ITEM_URL), "https://e.x"),
                     (Int(NTK_SHARE_ITEM_IMAGE_FILE), "/tmp/i.png"), (Int(NTK_SHARE_ITEM_FILE), "/tmp/f.txt")]
        let picker = accepted { ntk_share_content_async(self.request(kinds, excluded: ["Mail", "Notes"]), probeShareResult, $0.userData, probeRelease) }
        runMainUntil { self.repository.waitingCount == 1 }
        XCTAssertEqual(repository.calls, ["picker items=4 excluded=Mail,Notes"])
        let described = (try? ShareMapping.content(request(kinds)))?.items.map { item -> String in
            switch item {
            case .text(let value): return "text \(value)"
            case .url(let value): return "url \(value)"
            case .imageFile(let path): return "image \(path)"
            case .file(let path): return "file \(path)"
            @unknown default: return "unknown"
            }
        }
        XCTAssertEqual(described, ["text t", "url https://e.x", "image /tmp/i.png", "file /tmp/f.txt"])
        repository.finish(.success(ShareResult(completed: true, serviceName: "Copy")))
        XCTAssertEqual(completion(of: picker), "share error=0 system=0 result=handle completed=1 name=Copy")

        let service = accepted {
            ntk_share_with_service_async("com.example.service", self.serviceRequest(recipients: ["a@e.x", "b@e.x"], subject: "S"),
                                         probeShareResult, $0.userData, probeRelease)
        }
        runMainUntil { self.repository.waitingCount == 1 }
        XCTAssertEqual(repository.calls.last, "service com.example.service items=1 recipients=a@e.x,b@e.x subject=S")
        repository.finish(.success(ShareResult(completed: false, serviceName: nil)))
        XCTAssertEqual(completion(of: service), "share error=0 system=0 result=handle completed=0 name=nil")
    }

    // MARK: - Share の同時の 2 つ目

    /// While the first share waits for its result, a second one, of the picker or of a named service, completes at once
    /// with SHOW_FAILED (the library's `alreadyInProgress`), and the first completes as usual afterwards.
    func testASecondShareWhileTheFirstWaitsIsShowFailed() {
        let first = accepted { ntk_share_content_async(self.request(), probeShareResult, $0.userData, probeRelease) }
        runMainUntil { self.repository.waitingCount == 1 }
        let showFailed = "share error=\(NTK_SHARE_ERROR_SHOW_FAILED) system=0 result=nil completed=0 name=-"
        let picker = accepted { ntk_share_content_async(self.request(), probeShareResult, $0.userData, probeRelease) }
        XCTAssertEqual(completion(of: picker), showFailed)
        let service = accepted { ntk_share_with_service_async("s", self.serviceRequest(), probeShareResult, $0.userData, probeRelease) }
        XCTAssertEqual(completion(of: service), showFailed)
        XCTAssertEqual(repository.calls.count, 1, "the second ones never reached the repository")
        XCTAssertEqual(first.calls, [], "the first still waits")
        repository.finish(.success(ShareResult(completed: true, serviceName: "Mail")))
        XCTAssertEqual(completion(of: first), "share error=0 system=0 result=handle completed=1 name=Mail")
        // And then a new one is accepted again.
        let next = accepted { ntk_share_content_async(self.request(), probeShareResult, $0.userData, probeRelease) }
        runMainUntil { self.repository.waitingCount == 1 }
        repository.finish(.success(ShareResult(completed: false, serviceName: nil)))
        XCTAssertEqual(completion(of: next), "share error=0 system=0 result=handle completed=0 name=nil")
    }

    /// The library's failure is its error (AP-19), and `system_code` stays 0 (D-13).
    func testAFailureOfTheLibrary() {
        let probe = accepted { ntk_share_content_async(self.request(), probeShareResult, $0.userData, probeRelease) }
        runMainUntil { self.repository.waitingCount == 1 }
        repository.finish(.failure(ShareError.fileNotFound(path: "/none")))
        XCTAssertEqual(completion(of: probe), "share error=\(NTK_SHARE_ERROR_FILE_NOT_FOUND) system=0 result=nil completed=0 name=-")
        XCTAssertEqual(ntk_last_system_code(), 0)
    }

    // MARK: - 11.4 and the readers

    func testTheTableOfErrors() {
        let detail = FailureDetail(domain: "d", code: 1)
        let rows: [(ShareError, Int)] = [
            (.noValidItems, 7), (.invalidURL("x"), 17), (.imageLoadFailed(path: "x"), 18), (.fileNotFound(path: "x"), 9),
            (.noAnchorView, 19), (.serviceUnavailable(name: "x"), 8), (.presentationFailed(detail), 21), (.alreadyInProgress, 19),
            (.invalidItem, 1), (.notForeground, 6), (.noPresenter, 19),
        ]
        for (failure, expected) in rows {
            XCTAssertEqual(ShareMapping.error(for: failure), ntk_share_error(expected), "\(failure.errorCode)")
        }
    }

    func testTheReadersOfNothing() {
        let other = Handle.makeString("another type")
        defer { ntk_string_free(other) }
        for handle in [nil, other] {
            XCTAssertEqual(ntk_share_result_completed(handle), 0)
            XCTAssertEqual(notificationText { ntk_share_result_service_name(handle, $0) }, "nil")
        }
        ntk_share_result_free(nil)
        let result = ShareHandles.makeResult(ShareResultValue(completed: true, serviceName: "Ünï"))
        defer { ntk_share_result_free(result) }
        XCTAssertEqual(ntk_share_result_completed(result), 1)
        XCTAssertEqual(notificationText { ntk_share_result_service_name(result, $0) }, "Ünï")
    }
}
