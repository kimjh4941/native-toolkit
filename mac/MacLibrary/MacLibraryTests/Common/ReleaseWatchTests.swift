//
//  ReleaseWatchTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
@testable import MacLibrary

/// The release watch (Swift design 6.3.4; the iOS UT-05). Plain objects stand in for the watched
/// sharing service, so nothing of AppKit is used.
@MainActor
struct ReleaseWatchTests {

    /// Attaches a watch for `box` to a new object, lets `prepare` act on the watch, then frees the
    /// object. Nothing else holds the object or the watch.
    private func attachAndFree(box: RequestBox, _ prepare: (ReleaseWatch) -> Void = { _ in }) {
        autoreleasepool {
            var owner: NSObject? = NSObject()
            let watch = ReleaseWatch(box: box)
            watch.attach(to: owner!)
            prepare(watch)
            owner = nil
        }
    }

    @Test func freedBeforeThePresentationCompletedIsAPresentationFailure() {
        let box = RequestBox()
        attachAndFree(box: box)

        #expect(box.outcome?.testName == "presentationFailed")
    }

    @Test func freedAfterThePresentationCompletedIsDismissedBySystem() {
        let box = RequestBox()
        attachAndFree(box: box) { $0.markPresented() }

        #expect(box.outcome?.testName == "dismissedBySystem")
    }

    @Test func theWatchDoesNotCloseWhileTheObjectIsAlive() {
        let box = RequestBox()
        let owner = NSObject()
        let watch = ReleaseWatch(box: box)
        watch.attach(to: owner)

        #expect(!box.isClosed)
        withExtendedLifetime(owner) {}
    }

    @Test func aNormalResultIsNeverReplaced() async {
        let box = RequestBox()
        let recorder = OutcomeRecorder()
        #expect(box.attach { recorder.record($0) })

        attachAndFree(box: box) { _ in
            // The user answered before the watched object went away.
            box.close(.completed("answer"))
        }
        await drainMainQueue()

        #expect(box.outcome?.testName == "completed(answer)")
        #expect(recorder.names == ["completed(answer)"])
    }

    @Test func aCancellationIsNeverReplaced() {
        let box = RequestBox()
        attachAndFree(box: box) { watch in
            watch.markPresented()
            box.close(.canceled)
        }

        #expect(box.outcome?.testName == "canceled")
    }

    /// The last owner of the watched object goes away on a background thread: the box closes
    /// there (the watch's `deinit` touches no main-actor state, so nothing traps) and the
    /// completion still arrives on main, exactly once.
    @Test func freedOnABackgroundThreadDeliversOnMainOnce() async {
        let box = RequestBox()
        let recorder = OutcomeRecorder()
        #expect(box.attach { recorder.record($0) })

        // Hand the only strong reference to a background thread as a plain address.
        let address: UInt = autoreleasepool {
            let owner = NSObject()
            let watch = ReleaseWatch(box: box)
            watch.attach(to: owner)
            watch.markPresented()
            return UInt(bitPattern: Unmanaged.passRetained(owner).toOpaque())
        }
        #expect(!box.isClosed)
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            Thread.detachNewThread {
                Unmanaged<NSObject>.fromOpaque(UnsafeRawPointer(bitPattern: address)!).release()
                continuation.resume()
            }
        }
        #expect(box.outcome?.testName == "dismissedBySystem")
        await drainMainQueue(times: 2)

        #expect(recorder.names == ["dismissedBySystem"])
        #expect(recorder.all.allSatisfy { $0.isMainThread })
    }
}
