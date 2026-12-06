//
//  RequestBox.swift
//  MacLibrary
//

import Foundation
import os
import Synchronization

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "RequestBox")

/// One request of an operation that completes once: a box that is closed exactly once.
///
/// Create a box before you start a request when you need to cancel that request later, and pass
/// it to the operation; its manager cancels the request through the box. An operation that is
/// not given a box creates its own.
///
/// The request ends when the box closes, and only the first close counts: the user's answer, a
/// cancellation, a failure to present, or the system ending the presented UI. Whatever closes it
/// later is ignored, so the operation's completion is invoked once.
///
/// A box belongs to one request. Passing a box that another request already uses makes the
/// second request fail at once as an invalid request; the first request is not affected.
///
/// ## Threading
/// `RequestBox` is `Sendable`. ``init()`` and ``isClosed`` can be used on any thread, and
/// closing never waits for the main thread.
public final class RequestBox: Sendable {
    /// Everything that changes, behind one lock.
    private struct State {
        var outcome: RequestBoxOutcome?
        var isAttached = false
        var onClose: (@Sendable (RequestBoxOutcome) -> Void)?
    }

    private enum Attachment {
        case alreadyAttached
        case closed(RequestBoxOutcome)
        case open
    }

    private let state = Mutex(State())

    /// Creates an open box that no request uses yet.
    public init() {
        logger.debug("[init]")
    }

    /// Whether the request has ended (or was cancelled before it started).
    ///
    /// A closed box stays closed. The completion of the request may still be on its way to the
    /// main thread when this becomes `true`.
    public var isClosed: Bool {
        state.withLock { $0.outcome != nil }
    }

    /// How the box was closed, or `nil` while it is open.
    var outcome: RequestBoxOutcome? {
        state.withLock { $0.outcome }
    }

    /// Whether a request already uses the box (``attach(_:)`` succeeded once). A box that was only
    /// closed (cancelled before its request started) is not attached.
    var isAttached: Bool {
        state.withLock { $0.isAttached }
    }

    /// Ties the box to one request: `onClose` runs once, on the main thread, after the box
    /// closes. It is never called inside this call, also when the box is already closed (then it
    /// is queued at once with the outcome the box was closed with).
    ///
    /// - Parameters:
    ///   - cancellationOnMainRunLoop: `true` queues a ``RequestBoxOutcome/canceled`` outcome on a
    ///     block of the main run loop (``MainRunLoop``) instead of the main queue, so that the
    ///     completion of a cancellation reaches the app also while the app runs its own modal
    ///     session from inside a block of the main queue (Dialog; stage 1b C6b, D21). Every other
    ///     outcome goes through the main queue.
    ///   - onClose: Runs once on the main thread.
    /// - Returns: `false` when the box was already attached to a request; `onClose` is then
    ///   dropped and never called, and the caller fails its request as invalid.
    func attach(cancellationOnMainRunLoop: Bool = false,
                _ onClose: @escaping @MainActor @Sendable (RequestBoxOutcome) -> Void) -> Bool {
        logger.debug("[attach] cancellation: \(cancellationOnMainRunLoop ? "mainRunLoop" : "mainQueue", privacy: .public), onClose: provided")
        // Nonisolated on purpose: whoever closes the box (any thread) calls this, and it only
        // queues on the main queue (FIFO) or the main run loop, where the main-actor part runs.
        let deliver: @Sendable (RequestBoxOutcome) -> Void = { outcome in
            if cancellationOnMainRunLoop, case .canceled = outcome {
                MainRunLoop.perform { onClose(outcome) }
                return
            }
            DispatchQueue.main.async {
                MainActor.assumeIsolated { onClose(outcome) }
            }
        }
        // One lock region decides everything: whether the box was free, and whether it is
        // already closed (then this call delivers) or not (then the closing call delivers).
        let attachment = state.withLock { state -> Attachment in
            guard !state.isAttached else { return .alreadyAttached }
            state.isAttached = true
            if let outcome = state.outcome { return .closed(outcome) }
            state.onClose = deliver
            return .open
        }
        switch attachment {
        case .alreadyAttached:
            logger.error("[attach] the box is already used by another request")
            return false
        case .closed(let outcome):
            logger.debug("[attach] already closed, queueing outcome: \(outcome.logName, privacy: .public)")
            // Outside the lock: the closure only queues on the main thread.
            deliver(outcome)
            return true
        case .open:
            return true
        }
    }

    /// Closes the box with `outcome` when it is still open. Any thread; never waits.
    ///
    /// - Returns: `true` when this call closed the box, `false` when it was already closed (the
    ///   outcome is then dropped).
    @discardableResult
    func close(_ outcome: RequestBoxOutcome) -> Bool {
        logger.debug("[close] outcome: \(outcome.logName, privacy: .public)")
        let (closed, onClose) = state.withLock { state -> (Bool, (@Sendable (RequestBoxOutcome) -> Void)?) in
            guard state.outcome == nil else { return (false, nil) }
            state.outcome = outcome
            let onClose = state.onClose
            state.onClose = nil
            return (true, onClose)
        }
        if !closed {
            logger.debug("[close] already closed, dropped outcome: \(outcome.logName, privacy: .public)")
        }
        // Outside the lock: the closure only queues on the main thread.
        onClose?(outcome)
        return closed
    }
}

/// How a ``RequestBox`` was closed.
///
/// Each feature maps these to its own error (Swift design 10 and part 1 5.13.1); the C ABI maps
/// them to the feature's error numbers.
enum RequestBoxOutcome: Sendable {
    /// The operation's own result (for example the button the user pressed).
    case completed(any Sendable)
    /// Cancelled through the manager.
    case canceled
    /// The app is not in the foreground (``PresenterSelection/foreground``, part 1 MP1-11).
    case notForeground
    /// No window to present from (``PresenterSelection/keyOrMainWindow``,
    /// ``PresenterSelection/window(_:)``, or a modal window of the host was open; Swift design 6.3.1).
    case noPresenter
    /// The presentation did not happen.
    case presentationFailed
    /// The presented UI ended without the library or the user closing it (the host's
    /// `abortModal` / `stopModal`).
    case dismissedBySystem

    /// The case name, without the operation's result (which can hold user values).
    var logName: String {
        switch self {
        case .completed: return "completed"
        case .canceled: return "canceled"
        case .notForeground: return "notForeground"
        case .noPresenter: return "noPresenter"
        case .presentationFailed: return "presentationFailed"
        case .dismissedBySystem: return "dismissedBySystem"
        }
    }
}
