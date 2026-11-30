//
//  LateCallbackCheckTests.swift
//  MacLibraryCApiTests
//

import Foundation
import XCTest
@testable import MacLibraryCApi

/// The check of part 1, 5.7 itself (--capi-ui review v2 B-3): a callback or a second release after a release, and a
/// release during a callback (TB-3〜TB-5 review A-1), is found
/// by `TestProcess.check`, at once and when it comes late, for the probes and the Registry tests' `Recorder`; a
/// callback before the release is not. Each test takes what it made, so that the check after it passes.
@MainActor
final class LateCallbackCheckTests: VMGatedTestCase {

    private func assertFound(_ count: Int, file: StaticString = #filePath, line: UInt = #line) {
        let error = TestProcess.check()
        XCTAssertEqual((error as? LateCallbackError)?.count, count, file: file, line: line)
        XCTAssertNil(TestProcess.check(), "taken once", file: file, line: line)
    }

    func testCallbacksBeforeTheReleaseAreNotCounted() {
        let probe = ClipboardProbe()
        probe.record("completion")
        probe.recordRelease()
        XCTAssertNil(TestProcess.check())
        let recorder = Recorder()
        recorder.recordCompletion(id: 1, error: 0, systemCode: 0)
        recorder.recordEvent(3)
        recorder.recordRelease()
        XCTAssertNil(TestProcess.check())
    }

    func testAProbeCallbackAndASecondReleaseAfterTheRelease() {
        let probe = ClipboardProbe()
        probe.recordRelease()
        probe.record("completion")
        XCTAssertEqual(probe.calls, ["release", "AFTER-RELEASE completion"])
        assertFound(1)
        probe.recordRelease()
        assertFound(1)
    }

    func testARecorderCallbackEventAndSecondReleaseAfterTheRelease() {
        let recorder = Recorder()
        recorder.recordRelease()
        recorder.recordCompletion(id: 1, error: 0, systemCode: 0)
        recorder.recordEvent(2)
        recorder.recordRelease()
        assertFound(3)
    }

    /// A release while a callback of the probe still runs (inside its `onCall`) is found; one after the callback
    /// returned is not (TB-3〜TB-5 review A-1).
    func testAReleaseDuringAProbeCallbackIsFound() {
        let probe = ClipboardProbe()
        probe.onCall = { _ in probe.recordRelease() }
        probe.record("event")
        XCTAssertEqual(probe.calls, ["event", "DURING-CALLBACK release"])
        assertFound(1)

        let returned = ClipboardProbe()
        returned.onCall = { _ in }
        returned.record("event")
        returned.recordRelease()
        XCTAssertEqual(returned.calls, ["event", "release"])
        XCTAssertNil(TestProcess.check())
    }

    /// Late: the callback comes from the main queue after the test let go of everything but the check.
    func testALateCallbackAfterTheReleaseIsFoundWhenItComes() {
        let probe = ClipboardProbe()
        let recorder = Recorder()
        probe.recordRelease()
        recorder.recordRelease()
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
            probe.record("late completion")
            recorder.recordEvent(9)
        }
        XCTAssertNil(TestProcess.check(), "nothing yet")
        runMainUntil { TestProcess.hasUnchecked && probe.calls.count == 2 }
        settleMain()
        assertFound(2)
    }
}
