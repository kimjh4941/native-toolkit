//
//  ClipboardPasteContainerView.swift
//  MacLibrary
//

import AppKit
import Foundation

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
@MainActor
final class ClipboardPasteContainerView: NSView {

    private let TAG = "ClipboardPasteContainerView"

    /// Cancels the loader when the view goes away. Only released, never read.
    private let cancellation: PasteCancellation

    init(handle: ClipboardPasteHandle,
         content: NSView,
         onCancel: @escaping @MainActor (ClipboardPasteHandle) -> Void) {
        Log.d("ClipboardPasteContainerView", "[init] handle: \(handle.id)")
        self.cancellation = PasteCancellation(handle: handle, onCancel: onCancel)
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
/// Held only by `ClipboardPasteContainerView`. Released on the main thread (the usual case, as
/// AppKit releases views there), the `isolated deinit` runs before the release returns, as the
/// view's `deinit` did before. Released on another thread, it is enqueued on the main actor
/// instead of stopping the process.
/// Internal (not private) so that the tests can release one off the main thread without an `NSView`.
@MainActor
final class PasteCancellation {

    private let handle: ClipboardPasteHandle
    /// Cancels the loader. Held as a closure so the view does not need the coordinator type.
    private let onCancel: @MainActor (ClipboardPasteHandle) -> Void

    init(handle: ClipboardPasteHandle, onCancel: @escaping @MainActor (ClipboardPasteHandle) -> Void) {
        Log.d("PasteCancellation", "[init] handle: \(handle.id)")
        self.handle = handle
        self.onCancel = onCancel
    }

    isolated deinit {
        Log.d("PasteCancellation", "[deinit] handle: \(handle.id)")
        onCancel(handle)
    }
}
