//
//  ReleaseWatch.swift
//  MacLibrary
//

import Foundation
import os
import Synchronization

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ReleaseWatch")

/// Closes a request box when the object it watches is freed (Swift design 6.3.4; the iOS
/// library's `ReleaseWatch`, without UIKit).
///
/// ``attach(to:)`` ties the watch to the watched object (C3: the sharing service that performs
/// the share, SW-12) as an associated object, so the object is its only owner. When the object
/// is freed without the box being closed, `deinit` closes the box:
/// ``RequestBoxOutcome/dismissedBySystem`` when ``markPresented()`` was called,
/// ``RequestBoxOutcome/presentationFailed`` when it never was. A box that is already closed stays
/// as it is, so a normal result is never replaced. No timer is involved.
///
/// `onRelease`, when given, runs in `deinit` after the box is closed, on whatever thread frees the
/// object. It must only hand an ID to the main queue: it is immutable and `Sendable`, so the watch
/// stays checked `Sendable`.
///
/// This relies on the library holding the watched object weakly, and on the box's close handler
/// and the object's handlers not capturing the object strongly (otherwise the object, the watch and
/// the box keep one another alive).
///
/// `Sendable` without `@unchecked`: the box is `Sendable` and the flag is an `Atomic`. `deinit`
/// runs on whatever thread frees the object and touches neither the object nor main-actor state.
final class ReleaseWatch: Sendable {
    private let box: RequestBox
    private let presented = Atomic<Bool>(false)
    private let onRelease: (@Sendable () -> Void)?

    init(box: RequestBox, onRelease: (@Sendable () -> Void)? = nil) {
        logger.debug("[init] onRelease: \(onRelease != nil ? "provided" : "nil", privacy: .public)")
        self.box = box
        self.onRelease = onRelease
    }

    deinit {
        let wasPresented = presented.load(ordering: .acquiring)
        logger.debug("[deinit] wasPresented: \(wasPresented, privacy: .public)")
        box.close(wasPresented ? .dismissedBySystem : .presentationFailed)
        onRelease?()
    }

    /// Makes `object` the owner of this watch. Call it once per request. Any thread (it only sets
    /// an associated object; a sharing service's delegate callback reaches it outside the main
    /// actor's static isolation).
    func attach(to object: AnyObject) {
        logger.debug("[attach]")
        objc_setAssociatedObject(object, ReleaseWatchKey.address, self, .OBJC_ASSOCIATION_RETAIN_NONATOMIC)
    }

    /// Notes that the watched UI or service took over the request, so that a later release means
    /// it went away rather than that it never started.
    func markPresented() {
        logger.debug("[markPresented]")
        presented.store(true, ordering: .releasing)
    }
}

/// The associated-object key of ``ReleaseWatch``: the address of one immutable object that lives
/// as long as the process. Only the address is used. (The iOS library keeps a raw pointer in a
/// `nonisolated(unsafe)` static; an object of a `Sendable` class needs no unsafe opt-out.)
private final class ReleaseWatchKey: Sendable {
    static let instance = ReleaseWatchKey()

    static var address: UnsafeRawPointer {
        UnsafeRawPointer(Unmanaged.passUnretained(instance).toOpaque())
    }
}
