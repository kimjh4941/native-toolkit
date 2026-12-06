//
//  ClipboardListenerTests.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

/// The change listeners (C ABI design part 2, 6.1 and its table of the states of a registration, MP2-8, MP2-24;
/// 12.1 "Clipboard の受け手" and "受け手の解除") and the cancel of a detection (5.3; 12.1 "Clipboard の取り消し"),
/// over a stand-in of the manager: no pasteboard is read or watched.
@MainActor
final class ClipboardListenerTests: VMGatedTestCase {
    private var fake: FakeClipboard!
    private var listeners: [UnsafeMutablePointer<OpaquePointer?>] = []

    override func setUp() async throws {
        fake = FakeClipboard()
        ClipboardReceiver.use(fake.operations())
    }

    override func tearDown() async throws {
        ClipboardReceiver.use(.manager)
        listeners.forEach { $0.deallocate() }
        listeners.removeAll()
    }

    private func add(_ probe: ClipboardProbe, interval: Double = 0) -> (ntk_clipboard_error, OpaquePointer?) {
        let out = UnsafeMutablePointer<OpaquePointer?>.allocate(capacity: 1)
        out.initialize(to: nil)
        listeners.append(out)
        let error = ntk_clipboard_add_change_listener_async(nil, interval, probeChange, probeDone, probe.userData, probeRelease, out)
        return (error, out.pointee)
    }

    // MARK: - The rows of the table of 6.1

    /// 入口で拒否: the error, the output NULL, the release before the return, nothing else ever.
    func testARejectedRegistration() {
        let probe = ClipboardProbe()
        let out = UnsafeMutablePointer<OpaquePointer?>.allocate(capacity: 1)
        defer { out.deallocate() }
        out.initialize(to: OpaquePointer(bitPattern: 8))
        XCTAssertEqual(ntk_clipboard_add_change_listener_async(nil, 0, probeChange, nil, probe.userData, probeRelease, out), clipboardInvalid)
        XCTAssertNil(out.pointee)
        XCTAssertEqual(probe.calls, ["release"])
        settleMain()
        XCTAssertEqual(fake.calls, [])
    }

    /// 開始の成功: done NONE once, before the first event; events until the removal; release once after the removal,
    /// not in the successful done.
    func testASuccessfulStartThenEventsThenTheRemoval() {
        let probe = ClipboardProbe()
        let (error, handle) = add(probe)
        XCTAssertEqual(error, clipboardNone)
        XCTAssertNotNil(handle)
        XCTAssertEqual(probe.calls, [], "nothing inside the call")
        runMainUntil { !probe.calls.isEmpty }
        XCTAssertEqual(probe.calls, ["done error=0 system=0"])
        fake.send(changeCount: 4)
        fake.send(changeCount: 5)
        XCTAssertEqual(probe.calls, ["done error=0 system=0", "change kind=1 count=4", "change kind=1 count=5"])

        ntk_clipboard_listener_remove(handle)
        fake.send(changeCount: 6)
        XCTAssertFalse(probe.calls.contains("change kind=1 count=6"), "nothing after the removal, also before the main thread handled it")
        runMainUntil { probe.releases.count == 1 }
        settleMain()
        XCTAssertEqual(probe.calls.last, "release")
        XCTAssertEqual(probe.releases, [true])
        XCTAssertEqual(fake.calls, ["add", "remove"])
        XCTAssertEqual(fake.handlerCount, 0)
    }

    /// 開始の失敗: done with the hub's error once, no event, release once after done; the removal afterwards calls nothing
    /// and only lets the object go.
    func testAFailedStart() {
        fake.addError = ClipboardError.pasteboardUnavailable(name: "x")
        let probe = ClipboardProbe()
        let (error, handle) = add(probe)
        XCTAssertEqual(error, clipboardNone)
        runMainUntil { probe.releases.count == 1 }
        XCTAssertEqual(probe.calls, ["done error=\(NTK_CLIPBOARD_ERROR_UNAVAILABLE) system=0", "release"])
        ntk_clipboard_listener_remove(handle)
        settleMain()
        XCTAssertEqual(probe.calls, ["done error=\(NTK_CLIPBOARD_ERROR_UNAVAILABLE) system=0", "release"])
        XCTAssertEqual(fake.calls, ["add"])
    }

    /// 開始の前の解除: done CANCELED once, the hub is never asked, release after done.
    func testARemovalBeforeTheStart() {
        let probe = ClipboardProbe()
        let (_, handle) = add(probe)
        ntk_clipboard_listener_remove(handle)
        runMainUntil { probe.releases.count == 1 }
        settleMain()
        XCTAssertEqual(probe.calls, ["done error=\(NTK_CLIPBOARD_ERROR_CANCELED) system=0", "release"])
        XCTAssertEqual(fake.calls, [], "not registered with the hub")
    }

    /// done_fn の中の解除: the one done, no event, release once after done returned.
    func testARemovalInsideTheSuccessfulDone() {
        let probe = ClipboardProbe()
        let (_, handle) = add(probe)
        let address = handle.map { Int(bitPattern: $0) } ?? 0
        probe.onCall = { line in
            guard line.hasPrefix("done") else { return }
            ntk_clipboard_listener_remove(OpaquePointer(bitPattern: address))
        }
        runMainUntil { probe.releases.count == 1 }
        fake.send(changeCount: 9)
        settleMain()
        XCTAssertEqual(probe.calls, ["done error=0 system=0", "release"])
        XCTAssertEqual(fake.calls, ["add", "remove"])
    }

    func testARemovalInsideAFailedDone() {
        fake.addError = ClipboardError.invalidPasteboardName("x")
        let probe = ClipboardProbe()
        let (_, handle) = add(probe)
        let address = handle.map { Int(bitPattern: $0) } ?? 0
        probe.onCall = { _ in ntk_clipboard_listener_remove(OpaquePointer(bitPattern: address)) }
        runMainUntil { probe.releases.count == 1 }
        settleMain()
        XCTAssertEqual(probe.calls, ["done error=\(NTK_CLIPBOARD_ERROR_INVALID_NAME) system=0", "release"])
    }

    // MARK: - The release never overlaps a callback (part 1, 5.7; TB-3〜TB-5 review A-1)

    /// イベントの中の解除と run loop の再入: an event comes from a block of the main run loop, not of the main queue (as
    /// the library's catch-up when the app becomes active), and its callback removes the listener and runs the run loop
    /// until the removal queued on the main queue has run inside it. The hub's handler goes there; the release does
    /// not: none while the callback runs, one after it returned. The probe also counts a release during its callback.
    func testARemovalInsideAnEventWhoseCallbackRunsTheRunLoop() {
        let probe = ClipboardProbe()
        let (_, handle) = add(probe)
        runMainUntil { !probe.calls.isEmpty }
        XCTAssertEqual(probe.calls, ["done error=0 system=0"])
        let address = handle.map { Int(bitPattern: $0) } ?? 0
        let fake = self.fake!
        let inside = LockedBox<(removalRan: Bool, releases: Int)>()
        probe.onCall = { line in
            guard line.hasPrefix("change") else { return }
            MainActor.assumeIsolated {
                ntk_clipboard_listener_remove(OpaquePointer(bitPattern: address))
                let deadline = Date(timeIntervalSinceNow: 10)
                while !fake.calls.contains("remove"), Date() < deadline {
                    RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.002))
                }
                inside.value = (removalRan: fake.calls.contains("remove"), releases: probe.releases.count)
            }
        }
        fake.sendFromRunLoopBlock(changeCount: 7)
        runMainUntil { probe.releases.count == 1 }
        settleMain()
        XCTAssertEqual(inside.value?.removalRan, true, "the removal ran inside the callback (the case of A-1 was made)")
        XCTAssertEqual(inside.value?.releases, 0, "no release while the callback ran")
        XCTAssertEqual(probe.calls, ["done error=0 system=0", "change kind=1 count=7", "release"])
        XCTAssertEqual(probe.releases, [true])
        XCTAssertEqual(fake.calls, ["add", "remove"])
        XCTAssertEqual(fake.handlerCount, 0)
    }

    /// The same inside a callback that the run loop entered again: an event whose callback runs the run loop, in which a
    /// second event comes and removes the listener. The release waits for the outermost callback, not the inner one.
    func testARemovalInsideANestedEventWaitsForTheOutermostCallback() {
        let probe = ClipboardProbe()
        let (_, handle) = add(probe)
        runMainUntil { !probe.calls.isEmpty }
        let address = handle.map { Int(bitPattern: $0) } ?? 0
        let fake = self.fake!
        let inside = LockedBox<(removalRan: Bool, releases: Int)>()
        probe.onCall = { line in
            MainActor.assumeIsolated {
                switch line {
                case "change kind=1 count=1":
                    fake.sendFromRunLoopBlock(changeCount: 2)
                    let deadline = Date(timeIntervalSinceNow: 10)
                    while !fake.calls.contains("remove"), Date() < deadline {
                        RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.002))
                    }
                    inside.value = (removalRan: fake.calls.contains("remove"), releases: probe.releases.count)
                case "change kind=1 count=2":
                    ntk_clipboard_listener_remove(OpaquePointer(bitPattern: address))
                    // Returns without running the run loop: the removal runs in the outer callback's run.
                default:
                    break
                }
            }
        }
        fake.sendFromRunLoopBlock(changeCount: 1)
        runMainUntil { probe.releases.count == 1 }
        settleMain()
        XCTAssertEqual(inside.value?.removalRan, true, "the removal ran inside the outer callback")
        XCTAssertEqual(inside.value?.releases, 0, "no release while the outer callback ran")
        XCTAssertEqual(probe.calls, ["done error=0 system=0", "change kind=1 count=1", "change kind=1 count=2", "release"])
        XCTAssertEqual(probe.releases, [true])
        XCTAssertEqual(fake.calls, ["add", "remove"])
    }

    /// 登録の後の変化が両方の受け手に届く: one hub registration per C listener.
    func testTwoListenersBothGetEachChange() {
        let first = ClipboardProbe()
        let second = ClipboardProbe()
        let (_, a) = add(first)
        let (_, b) = add(second, interval: 2)
        runMainUntil { !first.calls.isEmpty && !second.calls.isEmpty }
        XCTAssertEqual(fake.handlerCount, 2)
        fake.send(changeCount: 11)
        XCTAssertEqual(first.calls.last, "change kind=1 count=11")
        XCTAssertEqual(second.calls.last, "change kind=1 count=11")
        ntk_clipboard_listener_remove(a)
        ntk_clipboard_listener_remove(b)
        runMainUntil { first.releases.count == 1 && second.releases.count == 1 }
    }

    /// The removal from another thread does not wait for the main thread, and NULL does nothing (MP2-24).
    func testRemovalsFromAnotherThreadAndNull() {
        ntk_clipboard_listener_remove(nil)
        let probe = ClipboardProbe()
        let (_, handle) = add(probe)
        runMainUntil { !probe.calls.isEmpty }
        let address = handle.map { Int(bitPattern: $0) } ?? 0
        XCTAssertEqual(onAnotherThread { () -> Bool in
            ntk_clipboard_listener_remove(OpaquePointer(bitPattern: address))
            return true
        }, true, "returned while the main thread waited")
        runMainUntil { probe.releases.count == 1 }
        XCTAssertEqual(probe.releases, [true])
    }

    // MARK: - OP-14 (5.3)

    /// The cancel reaches the library's box, and the completion is CANCELED once, then the release.
    func testACancelOfAStartedDetection() {
        let probe = ClipboardProbe()
        let id = UnsafeMutablePointer<UInt64>.allocate(capacity: 1)
        defer { id.deallocate() }
        XCTAssertEqual(ntk_clipboard_detect_patterns_async(UInt32(NTK_CLIPBOARD_PATTERN_NUMBER), nil, probePatterns, probe.userData, probeRelease, id), clipboardNone)
        XCTAssertNotEqual(id.pointee, 0)
        runMainUntil { fake.pendingDetections == 1 }
        XCTAssertEqual(ntk_clipboard_cancel_detection(id.pointee), clipboardNone)
        XCTAssertEqual(fake.cancelLoads, 1)
        runMainUntil { probe.releases.count == 1 }
        // The library's own completion of the cancelled detection comes later and changes nothing.
        fake.finishDetections(succeeded: false, code: 1524)
        settleMain()
        XCTAssertEqual(probe.calls, ["patterns id=\(id.pointee) error=\(NTK_CLIPBOARD_ERROR_CANCELED) system=0 bits=0", "release"])
    }

    /// 受付の直後の取り消しで検出を呼ばない.
    func testACancelRightAfterAcceptanceNeverStartsTheDetection() {
        let probe = ClipboardProbe()
        let id = UnsafeMutablePointer<UInt64>.allocate(capacity: 1)
        defer { id.deallocate() }
        XCTAssertEqual(ntk_clipboard_detect_metadata_async(nil, probeMetadata, probe.userData, probeRelease, id), clipboardNone)
        XCTAssertEqual(ntk_clipboard_cancel_detection(id.pointee), clipboardNone)
        runMainUntil { probe.releases.count == 1 }
        settleMain()
        XCTAssertEqual(fake.calls, [], "the detection never started")
        XCTAssertEqual(probe.calls, ["metadata id=\(id.pointee) error=\(NTK_CLIPBOARD_ERROR_CANCELED) system=0 types=0 type=nil", "release"])
    }

    /// 知らない ID と完了の後の ID は NONE で何もしない.
    func testAnUnknownOrFinishedIDIsNoneAndDoesNothing() {
        XCTAssertEqual(ntk_clipboard_cancel_detection(0), clipboardNone)
        XCTAssertEqual(ntk_clipboard_cancel_detection(UInt64.max), clipboardNone)
        let probe = ClipboardProbe()
        let id = UnsafeMutablePointer<UInt64>.allocate(capacity: 1)
        defer { id.deallocate() }
        XCTAssertEqual(ntk_clipboard_detect_metadata_async(nil, probeMetadata, probe.userData, probeRelease, id), clipboardNone)
        runMainUntil { fake.pendingDetections == 1 }
        fake.finishDetections()
        runMainUntil { probe.releases.count == 1 }
        XCTAssertEqual(ntk_clipboard_cancel_detection(id.pointee), clipboardNone)
        settleMain()
        XCTAssertEqual(fake.cancelLoads, 0)
        XCTAssertEqual(probe.calls, ["metadata id=\(id.pointee) error=0 system=0 types=\(NTK_CLIPBOARD_METADATA_CONTENT_TYPE) type=public.utf8-plain-text", "release"])
    }

    /// A completion and its release come once, on the main thread, and after the function returned when it was
    /// called there (part 1, 5.7).
    func testACompletionComesOnceOnMainAfterTheReturn() {
        let probe = ClipboardProbe()
        XCTAssertEqual(ntk_clipboard_detect_patterns_async(UInt32(NTK_CLIPBOARD_PATTERN_NUMBER), nil, probePatterns, probe.userData, probeRelease, nil), clipboardNone)
        XCTAssertEqual(probe.calls, [])
        runMainUntil { fake.pendingDetections == 1 }
        fake.finishDetections()
        runMainUntil { probe.releases.count == 1 }
        XCTAssertEqual(probe.calls.count, 2)
        XCTAssertTrue(probe.calls[0].hasPrefix("patterns id=") && probe.calls[0].hasSuffix("error=0 system=0 bits=\(NTK_CLIPBOARD_PATTERN_NUMBER)"), probe.calls[0])
        XCTAssertEqual(probe.releases, [true])
    }
}
