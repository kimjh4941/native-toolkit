//
//  DialogReceiverTests.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary
import XCTest
@testable import MacLibraryCApi

/// The requests of Dialog.h over a stand-in of the manager (C ABI design part 2, MP2-19, MP2-5, 5.3; 12.1 "Dialog
/// の取り消し", "完了"): the request starts on the caller's thread and its ID comes after the box is bound; the
/// answer and every way to cancel complete once, on the main thread, and release once after the callback; the help
/// button is an event before the completion.
@MainActor
final class DialogReceiverTests: VMGatedTestCase {
    private var fake: FakeDialogManager!
    private var inputs: CInputs!

    override func setUp() async throws {
        fake = FakeDialogManager()
        inputs = CInputs()
        DialogReceiver.use(fake.operations())
    }

    override func tearDown() async throws {
        fake.cancelAll()
        // Suspends so that the main queue runs what the cancels queued (an `async` tearDown does not drain it with a
        // nested run of the run loop; 9.9 of the working notes).
        await settleMainAsync()
        DialogReceiver.use(.manager)
        inputs.free()
    }

    /// Shows an alert for `probe` and returns its ID.
    @discardableResult
    private func alert(_ probe: ClipboardProbe, help: ntk_dialog_help_fn? = nil, file: StaticString = #filePath, line: UInt = #line) -> UInt64 {
        var id: UInt64 = 0
        XCTAssertEqual(ntk_dialog_show_alert_async(inputs.alert(), help, probeDialogResult, probe.userData, probeRelease, &id), dialogNone,
                       file: file, line: line)
        XCTAssertNotEqual(id, 0, file: file, line: line)
        return id
    }

    private func assertCompletedOnce(_ probe: ClipboardProbe, _ line: String, file: StaticString = #filePath, lineNumber: UInt = #line) {
        runMainUntil({ probe.releases.count == 1 }, file: file, line: lineNumber)
        settleMain()
        XCTAssertEqual(probe.calls, [line, "release"], file: file, line: lineNumber)
        XCTAssertEqual(probe.releases, [true], file: file, line: lineNumber)
    }

    // MARK: - MP2-19 (1)

    /// From another thread: the library is called there, before the function returns, and the ID is published
    /// after the box is bound (the ID was not yet in the output while the library was called).
    func testTheRequestStartsOnTheCallersThreadAndTheIDComesAfter() throws {
        let probe = ClipboardProbe()
        let out = UnsafeMutablePointer<UInt64>.allocate(capacity: 1)
        defer { out.deallocate() }
        out.initialize(to: 99)
        fake.watchedID = out
        let request = Int(bitPattern: inputs.alert())
        let address = Int(bitPattern: out)
        let userData = Int(bitPattern: probe.userData)
        let shownBeforeReturn = onAnotherThread { [fake] () -> Int in
            let error = ntk_dialog_show_alert_async(UnsafePointer(bitPattern: request), nil, probeDialogResult, UnsafeMutableRawPointer(bitPattern: userData), probeRelease,
                                                    UnsafeMutablePointer(bitPattern: address))
            return error == 0 ? fake!.shown.count : -1
        }
        XCTAssertEqual(shownBeforeReturn, 1)
        let shown = try XCTUnwrap(fake.shown.first)
        XCTAssertFalse(shown.onMain)
        XCTAssertEqual(shown.publishedID, 0, "written 0 at the entry, the ID only after the box is bound")
        XCTAssertNotEqual(out.pointee, 0)
        XCTAssertTrue(Registry.requestBox(id: out.pointee) === shown.box)
        XCTAssertEqual(probe.calls, [], "nothing before the library answers")

        fake.finish(.success(.button(index: 0, title: "OK", suppressionChecked: false)))
        assertCompletedOnce(probe, "result id=\(out.pointee) error=0 system=0 kind=0 button=0 title=OK suppression=0 paths=[] directory=nil(0) save=nil(0)")
        XCTAssertNil(Registry.requestBox(id: out.pointee), "out of the table after the release")
    }

    /// Each answer as the result says it, and each failure as its 11.1 value, with no result.
    func testAnswersAndFailures() {
        let answers: [(Result<DialogAnswer, DialogError>, String)] = [
            (.success(.openPanel(paths: ["/x/a"], directory: "/x")), "error=0 system=0 kind=1 button=-1 title=nil(0) suppression=0 paths=[\"/x/a\"] directory=/x save=nil(0)"),
            (.success(.openPanel(paths: [], directory: "")), "error=0 system=0 kind=1 button=-1 title=nil(0) suppression=0 paths=[] directory= save=nil(0)"),
            (.success(.savePanel(path: nil)), "error=0 system=0 kind=2 button=-1 title=nil(0) suppression=0 paths=[] directory= save=nil(0)"),
            (.failure(.notForeground), "error=\(NTK_DIALOG_ERROR_NOT_FOREGROUND) system=0 result=nil"),
            (.failure(.cancelledBySystem), "error=\(NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM) system=0 result=nil"),
            (.failure(.invalidConfiguration("empty")), "error=\(NTK_DIALOG_ERROR_INVALID_PARAMETER) system=0 result=nil"),
            (.failure(.executionFailed(nil)), "error=\(NTK_DIALOG_ERROR_SHOW_FAILED) system=0 result=nil"),
        ]
        for (answer, expected) in answers {
            let probe = ClipboardProbe()
            let id = alert(probe)
            fake.finish(answer)
            assertCompletedOnce(probe, "result id=\(id) \(expected)")
        }
    }

    // MARK: - OP-20 (MP2-19 (2))

    /// ID を受け取ってすぐの取り消し: the library is asked, and its CANCELED is the one completion.
    func testACancelRightAfterTheID() {
        let probe = ClipboardProbe()
        let id = alert(probe)
        XCTAssertEqual(ntk_dialog_cancel(id), dialogNone)
        XCTAssertEqual(fake.cancels, 1)
        XCTAssertEqual(probe.calls, [], "the completion waits for the library")
        assertCompletedOnce(probe, "result id=\(id) error=\(dialogCanceled) system=0 result=nil")
        // The stand-in keeps its promise as the library does: its cancel took the request, so this answer is dropped
        // there and never reaches the receiver. A late answer that does reach it is the next test.
        fake.finish(.success(.button(index: 0, title: "OK", suppressionChecked: false)))
        settleMain()
        XCTAssertEqual(probe.calls.count, 2, "the stand-in dropped its later answer")
    }

    /// 取り消しの後の遅い結果 (TB-3〜TB-5 review C-1): after the cancel completed and released, the library's
    /// completion is called again, with an answer and then with its own cancel, and both reach the receiver. Neither
    /// calls the C callback or the release again, and no result handle is made for them (the handle is made only as the
    /// argument of the C callback, which is not called; `Registration.complete` in RELEASED touches nothing).
    func testALateAnswerAfterTheCancelReachesTheReceiverAndChangesNothing() {
        let probe = ClipboardProbe()
        let id = alert(probe)
        XCTAssertEqual(ntk_dialog_cancel(id), dialogNone)
        assertCompletedOnce(probe, "result id=\(id) error=\(dialogCanceled) system=0 result=nil")
        XCTAssertNil(Registry.requestBox(id: id), "released and out of the table")

        fake.deliverLate(.success(.openPanel(paths: ["/x/a"], directory: "/x")))
        fake.deliverLate(.failure(.cancelled))
        runMainUntil { fake.lateDeliveries == 2 }
        settleMain()
        XCTAssertEqual(probe.calls, ["result id=\(id) error=\(dialogCanceled) system=0 result=nil", "release"])
        XCTAssertEqual(probe.releases, [true])
    }

    /// The same after an answer: the library's completion called a second time is dropped by the receiver.
    func testALateAnswerAfterTheAnswerReachesTheReceiverAndChangesNothing() {
        let probe = ClipboardProbe()
        let id = alert(probe)
        fake.finish(.success(.button(index: 0, title: "OK", suppressionChecked: false)))
        let answered = "result id=\(id) error=0 system=0 kind=0 button=0 title=OK suppression=0 paths=[] directory=nil(0) save=nil(0)"
        assertCompletedOnce(probe, answered)

        fake.deliverLate(.success(.button(index: 1, title: "Again", suppressionChecked: true)))
        runMainUntil { fake.lateDeliveries == 1 }
        settleMain()
        XCTAssertEqual(probe.calls, [answered, "release"])
        XCTAssertEqual(probe.releases, [true])
    }

    /// 始まる前・ホストのモーダルの間: while a block of the main queue holds the main thread (as a host's modal opened
    /// from `DispatchQueue.main.async` does), the cancel's completion comes from a block of the main run loop, inside
    /// that block.
    func testACancelArrivesWhileTheMainQueueIsHeld() {
        let probe = ClipboardProbe()
        let id = alert(probe)
        var arrivedInside = false
        var heldBlockRan = false
        DispatchQueue.main.async {
            MainActor.assumeIsolated {
                heldBlockRan = true
                _ = ntk_dialog_cancel(id)
                let deadline = Date(timeIntervalSinceNow: 10)
                while probe.releases.isEmpty, Date() < deadline {
                    RunLoop.main.run(mode: .default, before: Date(timeIntervalSinceNow: 0.002))
                }
                arrivedInside = !probe.releases.isEmpty
            }
        }
        runMainUntil { heldBlockRan && !probe.releases.isEmpty }
        XCTAssertTrue(arrivedInside)
        assertCompletedOnce(probe, "result id=\(id) error=\(dialogCanceled) system=0 result=nil")
    }

    /// 完了のコールバックの中からの取り消し: nothing more, one release after the callback.
    func testACancelInsideTheCompletion() {
        let probe = ClipboardProbe()
        let id = alert(probe)
        probe.onCall = { _ in _ = ntk_dialog_cancel(id) }
        fake.finish(.failure(.cancelledBySystem))
        assertCompletedOnce(probe, "result id=\(id) error=\(NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM) system=0 result=nil")
    }

    /// 完了と並ぶ別のスレッドからの取り消し, many times with the two sides shifted: one completion, NONE or CANCELED,
    /// and one release.
    func testACancelFromAnotherThreadBesideTheAnswer() {
        for round in 0..<40 {
            let probe = ClipboardProbe()
            let id = alert(probe)
            let race = RaceStart()
            Thread.detachNewThread {
                race.waitForGo()
                _ = ntk_dialog_cancel(id)
            }
            race.go(afterSpinning: round * 50)
            fake.finish(.success(.savePanel(path: "/x/y")))
            runMainUntil { probe.releases.count == 1 }
            settleMain()
            XCTAssertEqual(probe.calls.count, 2, "round \(round): \(probe.calls)")
            XCTAssertEqual(probe.calls.last, "release")
            let first = probe.calls.first ?? ""
            XCTAssertTrue(first.contains("error=0 ") || first.contains("error=\(dialogCanceled) "), first)
        }
    }

    /// main キューの完了とのどちらの順でも: the answer queued first, then the cancel; and the cancel first, then the
    /// answer. Each completes once, and `user_data` is touched by one completion and one release only.
    func testEitherOrderWithTheMainQueueCompletion() {
        let answerFirst = ClipboardProbe()
        let first = alert(answerFirst)
        fake.finish(.success(.button(index: 0, title: "OK", suppressionChecked: false)))
        _ = ntk_dialog_cancel(first)
        runMainUntil { answerFirst.releases.count == 1 }
        settleMain()
        XCTAssertEqual(answerFirst.calls.count, 2, "\(answerFirst.calls)")

        let cancelFirst = ClipboardProbe()
        let second = alert(cancelFirst)
        _ = ntk_dialog_cancel(second)
        fake.finish(.success(.button(index: 0, title: "OK", suppressionChecked: false)))
        assertCompletedOnce(cancelFirst, "result id=\(second) error=\(dialogCanceled) system=0 result=nil")
    }

    /// 知らない ID と完了の後の ID は NONE で何もしない.
    func testAnUnknownOrFinishedIDIsNone() {
        XCTAssertEqual(ntk_dialog_cancel(0), dialogNone)
        XCTAssertEqual(ntk_dialog_cancel(.max), dialogNone)
        XCTAssertEqual(fake.cancels, 0)
        let probe = ClipboardProbe()
        let id = alert(probe)
        fake.finish(.success(.button(index: 0, title: "OK", suppressionChecked: false)))
        runMainUntil { probe.releases.count == 1 }
        XCTAssertEqual(ntk_dialog_cancel(id), dialogNone)
        XCTAssertEqual(fake.cancels, 0, "a completed request is out of the table")
    }

    // MARK: - MP2-5

    /// The help button: an event with the request's ID, as often as pressed, before the completion; never after.
    func testTheHelpEvent() {
        let probe = ClipboardProbe()
        let id = alert(probe, help: probeDialogHelp)
        XCTAssertTrue(fake.pressHelp())
        XCTAssertTrue(fake.pressHelp())
        XCTAssertEqual(probe.calls, ["help id=\(id)", "help id=\(id)"])
        fake.finish(.success(.button(index: 0, title: "OK", suppressionChecked: false)))
        runMainUntil { probe.releases.count == 1 }
        XCTAssertTrue(fake.pressHelp())
        XCTAssertEqual(probe.calls.filter { $0.hasPrefix("help") }.count, 2, "nothing after the completion")
        XCTAssertEqual(probe.calls.last, "release")
    }

    /// A cancel inside the help event: its completion comes later, once, and the release after it.
    func testACancelInsideTheHelpEvent() {
        let probe = ClipboardProbe()
        let id = alert(probe, help: probeDialogHelp)
        probe.onCall = { line in if line.hasPrefix("help") { _ = ntk_dialog_cancel(id) } }
        XCTAssertTrue(fake.pressHelp())
        XCTAssertEqual(probe.calls, ["help id=\(id)"])
        runMainUntil { probe.releases.count == 1 }
        XCTAssertEqual(probe.calls, ["help id=\(id)", "result id=\(id) error=\(dialogCanceled) system=0 result=nil", "release"])
    }

    /// No help callback is no help handler: no help button.
    func testNoHelpCallbackIsNoHelpButton() {
        let probe = ClipboardProbe()
        alert(probe)
        XCTAssertFalse(fake.pressHelp())
    }
}
