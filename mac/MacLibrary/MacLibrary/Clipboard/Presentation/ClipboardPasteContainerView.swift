//
//  ClipboardPasteContainerView.swift
//  MacLibrary
//

import AppKit
import Foundation
import Synchronization
import os

private let clipboardPasteContainerViewLogger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ClipboardPasteContainerView")
private let pasteCancellationLogger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "PasteCancellation")
private let pasteLifetimeGateLogger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "PasteLifetimeGate")
private let pasteViewLifetimeLogger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "PasteViewLifetime")

/// Hosts a paste button and cancels its loader when it goes away.
///
/// The view is what the caller holds, so its lifetime is the only reliable signal that a paste
/// in progress is no longer wanted. Without this, a loader would keep running and could call
/// back into a view hierarchy that no longer exists (R2-M10).
///
/// The cancellation runs in `PasteCancellation`'s `isolated deinit`, not in the view's own
/// `deinit` (stage 0f). The view's `deinit` is nonisolated and used `MainActor.assumeIsolated`,
/// which stops the process when the last reference goes away off the main thread; `NSView` is
/// `Sendable` as a main actor class, so a Swift 6 caller may release it anywhere. An `isolated
/// deinit` on the `NSView` subclass itself is not used either: in Swift 6 the Objective-C
/// `dealloc` entry of an `NSObject` subclass with an `isolated deinit` checks for the main actor
/// and stops there too (the iOS stage 0f finding). The holder is a plain Swift class, so its
/// `isolated deinit` runs in place on the main thread and is enqueued on the main actor otherwise.
///
/// An enqueued cancellation runs later, so on its own it would leave a window in which a
/// provider result already queued on the main actor reaches `onPaste` after the view is gone
/// (0f review v1, Codex A-1). The view therefore also closes a `PasteLifetimeGate`
/// synchronously, on whatever thread its last reference goes away, through
/// `PasteViewLifetime`'s nonisolated `deinit`; the loader checks the gate before it builds a
/// result and again right before it calls `onPaste`, and delivers nothing once it is closed.
/// Nothing waits for the main thread, and `onPaste` is not called under a lock, so a release
/// off the main thread at the exact moment of that last check can still let one result through
/// (0f review v2; releasing the view on the main thread, as AppKit expects, has no such window).
@MainActor
final class ClipboardPasteContainerView: NSView {


    /// Closes the gate and cancels the loader when the view goes away. Only released, never read.
    private let lifetime: PasteViewLifetime

    /// - Parameter gate: The gate the view's loader checks before it delivers. Closed
    ///   synchronously when the view goes away.
    init(handle: ClipboardPasteHandle,
         content: NSView,
         gate: PasteLifetimeGate = PasteLifetimeGate(),
         onCancel: @escaping @MainActor (ClipboardPasteHandle) -> Void) {
        clipboardPasteContainerViewLogger.debug("[init] handle: \(handle.id, privacy: .public)")
        self.lifetime = PasteViewLifetime(
            gate: gate, cancellation: PasteCancellation(handle: handle, onCancel: onCancel))
        super.init(frame: .zero)
        content.translatesAutoresizingMaskIntoConstraints = false
        addSubview(content)
        NSLayoutConstraint.activate([
            content.leadingAnchor.constraint(equalTo: leadingAnchor),
            content.trailingAnchor.constraint(equalTo: trailingAnchor),
            content.topAnchor.constraint(equalTo: topAnchor),
            content.bottomAnchor.constraint(equalTo: bottomAnchor),
        ])
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("ClipboardPasteContainerView is created in code only")
    }

}

/// Cancels one paste button's loader on the main actor when the last reference goes away.
///
/// Held only by `PasteViewLifetime`. Released on the main thread (the usual case, as AppKit
/// releases views there), the `isolated deinit` runs before the release returns, as the view's
/// `deinit` did before. Released on another thread, it is enqueued on the main actor instead of
/// stopping the process, and runs a little later; a provider result that reaches the main actor
/// in between is dropped by the closed `PasteLifetimeGate`, so `onPaste` is not called (unless
/// the release happens at the exact moment of the loader's last check; see the view).
/// Internal (not private) so that the tests can release one off the main thread without an `NSView`.
@MainActor
final class PasteCancellation {

    private let handle: ClipboardPasteHandle
    /// Cancels the loader. Held as a closure so the view does not need the coordinator type.
    private let onCancel: @MainActor (ClipboardPasteHandle) -> Void

    init(handle: ClipboardPasteHandle, onCancel: @escaping @MainActor (ClipboardPasteHandle) -> Void) {
        pasteCancellationLogger.debug("[init] handle: \(handle.id, privacy: .public)")
        self.handle = handle
        self.onCancel = onCancel
    }

    isolated deinit {
        pasteCancellationLogger.debug("[deinit] handle: \(self.handle.id, privacy: .public)")
        onCancel(handle)
    }
}

/// Whether the view that owns a paste loader still exists.
///
/// Closed once, synchronously, on the thread where the view's last reference goes away, and
/// read by the loader on the main actor before it delivers. `Sendable` through an atomic flag,
/// so closing it never waits for the main thread.
final class PasteLifetimeGate: Sendable {

    private let closed = Atomic<Bool>(false)

    init() {
        pasteLifetimeGateLogger.debug("[init]")
    }

    /// `true` until the owning view goes away.
    var isOpen: Bool {
        !closed.load(ordering: .acquiring)
    }

    /// Closes the gate. Idempotent.
    func close() {
        pasteLifetimeGateLogger.debug("[close]")
        closed.store(true, ordering: .releasing)
    }
}

/// The end of a paste button view's life: closes the gate at once, then lets the main actor
/// cancellation go.
///
/// Its `deinit` is nonisolated on purpose: it runs on the releasing thread before the stored
/// `cancellation` is released, so the gate is closed before the cancellation is even enqueued.
final class PasteViewLifetime: Sendable {

    private let gate: PasteLifetimeGate
    private let cancellation: PasteCancellation

    init(gate: PasteLifetimeGate, cancellation: PasteCancellation) {
        pasteViewLifetimeLogger.debug("[init]")
        self.gate = gate
        self.cancellation = cancellation
    }

    deinit {
        gate.close()
    }
}
