//
//  ModalPresentationQueue.swift
//  MacLibrary
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ModalPresentationQueue")
private let environmentLogger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "AppKitModalPresentationEnvironment")

/// The two kinds of items of the queue (SW-13): a dialog or panel holds the slot until its
/// `runModal()` returns; a share picker holds it until its picker closes or the share completes,
/// whichever comes first (the queue then refuses a second share until the share completed).
enum ModalPresentationKind: Sendable {
    case modal
    case share

    var logName: String {
        switch self {
        case .modal: return "modal"
        case .share: return "share"
        }
    }
}

/// One request in ``ModalPresentationQueue``: a dialog, a panel or a share (C2 and C3 add them).
///
/// The item owns its presentation and its result: it closes its ``RequestBox`` with the result,
/// and the box delivers the completion on the main queue (never inside `runModal()`'s return).
/// The queue only decides when an item starts and how a cancelled item's UI ends.
@MainActor
protocol ModalPresentationItem: AnyObject {
    var requestBox: RequestBox { get }
    var kind: ModalPresentationKind { get }

    /// Starts the presentation. The queue calls it once, from a block of the main run loop
    /// (never inside ``ModalPresentationQueue/enqueue(_:)``), and only while the box is open.
    ///
    /// `finished` is called when the item gives the slot back: a `.modal` item right after its
    /// `runModal()` returned (so normally before `start` returns), a `.share` item when its picker
    /// closed or the share completed, whichever comes first. Calls after the first are ignored.
    func start(finished: @escaping @MainActor () -> Void)

    /// The window of the item's modal session while it runs (the alert's or the panel's window);
    /// `nil` for a share.
    var modalSessionWindow: AnyObject? { get }

    /// Ends the UI of a started item whose box was closed by a cancellation. A `.modal` item
    /// aborts its modal session (the queue calls this only while that session is the innermost
    /// one); a `.share` item closes its picker.
    func endPresentation()
}

/// What the queue needs from the main run loop and AppKit. ``AppKitModalPresentationEnvironment``
/// is the real one; the tests run the blocks and the observers by hand.
@MainActor
protocol ModalPresentationEnvironment: AnyObject {
    /// The window of the innermost open modal session (`NSApp.modalWindow`).
    var modalWindow: AnyObject? { get }
    /// Runs `body` from a block of the main run loop in the common modes and wakes the run loop
    /// (D-8 A': `runModal()` is entered outside a GCD block, also while the run loop sleeps).
    func performOnMainRunLoop(_ body: @escaping @MainActor () -> Void)
    /// Calls `handler` every time the main run loop is about to sleep, in the modal panel mode
    /// and the common modes, until it returns `true` or the observation is invalidated.
    func observeBeforeWaiting(_ handler: @escaping @MainActor () -> Bool) -> any ModalPresentationObservation
}

/// An observation made by ``ModalPresentationEnvironment/observeBeforeWaiting(_:)``.
@MainActor
protocol ModalPresentationObservation: AnyObject {
    func invalidate()
}

/// The one place of the presentation order of dialogs, panels and share pickers (SW-3, SW-4,
/// SW-13; Swift design 6.3.3).
///
/// - Items are kept in the order ``enqueue(_:)`` was called (the managers call it on the main
///   queue, in the order the requests reached it). One item is presented at a time.
/// - The head starts from a block of the main run loop in the common modes
///   (`CFRunLoopPerformBlock` and `CFRunLoopWakeUp`), never inside `enqueue` or inside the return of
///   the previous item's `runModal()`. While a modal of the host is open, a dialog opens nested on
///   top of it (the queue does not wait for the host).
/// - A second share, while a share was accepted and has not completed (it waits, its picker is
///   shown, or its service runs after the picker gave the slot back), is refused when it is
///   enqueued (``EnqueueResult/shareAlreadyInProgress``; stage 1b review v2, Codex A-1).
/// - An item whose box is closed before it starts is dropped without starting.
/// - ``cancel(_:)`` ends the UI of a cancelled item (SW-4): a waiting item is removed; a shown
///   modal item whose window is the innermost modal one is aborted; one with a modal of the host
///   above it is aborted when it is the innermost one again, checked each time the run loop is
///   about to sleep (no timer). The completion is not the queue's: the caller has closed the box
///   (`canceled`), which delivers it at once.
@MainActor
final class ModalPresentationQueue {
    /// The result of ``enqueue(_:)``.
    enum EnqueueResult: Equatable {
        case accepted
        /// The item is a share and another share was accepted and has not completed; it was not
        /// queued.
        case shareAlreadyInProgress
    }

    static let shared = ModalPresentationQueue(environment: AppKitModalPresentationEnvironment())

    private let environment: any ModalPresentationEnvironment
    private var waiting: [any ModalPresentationItem] = []
    private var current: (any ModalPresentationItem)?
    private var isStartScheduled = false
    private var frontWatch: (any ModalPresentationObservation)?
    /// The box of the last share accepted: open until that share completed, also after its item
    /// gave the slot back while its service runs (stage 1b review v2, Codex A-1).
    private var acceptedShareBox: RequestBox?

    init(environment: any ModalPresentationEnvironment) {
        logger.debug("[init] environment: provided")
        self.environment = environment
    }

    /// The number of items that wait (the shown one aside).
    var waitingCount: Int { waiting.count }

    /// Whether an item holds the presentation slot.
    var isPresenting: Bool { current != nil }

    /// Adds `item` at the end of the queue and, when nothing is shown, schedules the head to
    /// start from the main run loop.
    func enqueue(_ item: any ModalPresentationItem) -> EnqueueResult {
        logger.debug("[enqueue] kind: \(item.kind.logName, privacy: .public), waiting: \(self.waiting.count, privacy: .public), presenting: \(self.current != nil, privacy: .public)")
        if item.kind == .share {
            if let accepted = acceptedShareBox, !accepted.isClosed {
                logger.info("[enqueue] a share was accepted and has not completed")
                return .shareAlreadyInProgress
            }
            acceptedShareBox = item.requestBox
        }
        waiting.append(item)
        scheduleStart()
        return .accepted
    }

    /// Ends the UI of the request of `box`, which the caller has already closed (SW-4 (a)-(c)).
    /// Nothing happens when no item of the queue has the box.
    func cancel(_ box: RequestBox) {
        logger.debug("[cancel] isClosed: \(box.isClosed, privacy: .public)")
        if let index = waiting.firstIndex(where: { $0.requestBox === box }) {
            // (a) Not started: drop it.
            waiting.remove(at: index)
            logger.debug("[cancel] removed a waiting item")
            return
        }
        guard let item = current, item.requestBox === box else {
            logger.debug("[cancel] no item of the queue has the box")
            return
        }
        switch item.kind {
        case .share:
            item.endPresentation()
        case .modal:
            endModal(item)
        }
    }

    /// (b) The item's window is the innermost modal one: abort now. (c) A modal of the host is
    /// above it: abort when it is the innermost one again.
    private func endModal(_ item: any ModalPresentationItem) {
        logger.debug("[endModal] kind: \(item.kind.logName, privacy: .public)")
        if isInnermost(item) {
            item.endPresentation()
            return
        }
        guard frontWatch == nil else { return }
        logger.info("[endModal] a modal is above the cancelled one; closing it when it is front again")
        frontWatch = environment.observeBeforeWaiting { [weak self, weak item] in
            guard let self, let item, self.current === item else { return true }
            // Checked again right before closing.
            guard self.isInnermost(item) else { return false }
            self.frontWatch = nil
            item.endPresentation()
            return true
        }
    }

    private func isInnermost(_ item: any ModalPresentationItem) -> Bool {
        guard let window = item.modalSessionWindow else { return false }
        return environment.modalWindow === window
    }

    private func scheduleStart() {
        guard current == nil, !isStartScheduled, !waiting.isEmpty else { return }
        isStartScheduled = true
        environment.performOnMainRunLoop { [weak self] in
            guard let self else { return }
            self.isStartScheduled = false
            self.startHead()
        }
    }

    private func startHead() {
        logger.debug("[startHead] waiting: \(self.waiting.count, privacy: .public), presenting: \(self.current != nil, privacy: .public)")
        guard current == nil else { return }
        while !waiting.isEmpty {
            let item = waiting.removeFirst()
            if item.requestBox.isClosed {
                logger.debug("[startHead] dropped an item whose box is closed")
                continue
            }
            current = item
            item.start { [weak self, weak item] in
                guard let self, let item else { return }
                self.finish(item)
            }
            return
        }
    }

    private func finish(_ item: any ModalPresentationItem) {
        logger.debug("[finish] kind: \(item.kind.logName, privacy: .public)")
        guard current === item else {
            logger.debug("[finish] not the shown item; ignored")
            return
        }
        current = nil
        frontWatch?.invalidate()
        frontWatch = nil
        scheduleStart()
    }
}

/// ``ModalPresentationEnvironment`` over the main run loop and `NSApp`.
@MainActor
final class AppKitModalPresentationEnvironment: ModalPresentationEnvironment {
    var modalWindow: AnyObject? { NSApp?.modalWindow }

    func performOnMainRunLoop(_ body: @escaping @MainActor () -> Void) {
        environmentLogger.debug("[performOnMainRunLoop] body: provided")
        MainRunLoop.perform(body)
    }

    func observeBeforeWaiting(_ handler: @escaping @MainActor () -> Bool) -> any ModalPresentationObservation {
        environmentLogger.debug("[observeBeforeWaiting] handler: provided")
        return RunLoopBeforeWaitingObservation(handler)
    }
}

/// A `CFRunLoopObserver` (`beforeWaiting`, repeating) on the main run loop in the modal panel mode
/// (`runModal()` of alerts and panels) and the common modes.
@MainActor
private final class RunLoopBeforeWaitingObservation: ModalPresentationObservation {
    private var observer: CFRunLoopObserver?

    init(_ handler: @escaping @MainActor () -> Bool) {
        environmentLogger.debug("[RunLoopBeforeWaitingObservation.init] handler: provided")
        let observer = CFRunLoopObserverCreateWithHandler(nil, CFRunLoopActivity.beforeWaiting.rawValue, true, 0) { observer, _ in
            // Added to the main run loop only, so it runs on the main thread.
            let done = MainActor.assumeIsolated { handler() }
            if done, let observer { CFRunLoopObserverInvalidate(observer) }
        }
        let mainRunLoop = CFRunLoopGetMain()
        CFRunLoopAddObserver(mainRunLoop, observer, CFRunLoopMode.commonModes)
        CFRunLoopAddObserver(mainRunLoop, observer, CFRunLoopMode(RunLoop.Mode.modalPanel.rawValue as CFString))
        self.observer = observer
    }

    func invalidate() {
        environmentLogger.debug("[RunLoopBeforeWaitingObservation.invalidate]")
        if let observer { CFRunLoopObserverInvalidate(observer) }
        observer = nil
    }
}
