//
//  ClipboardChangeMonitor.swift
//  MacLibrary
//

import AppKit
import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ClipboardChangeMonitor")

/// Polls a pasteboard's change count and reports when it moves.
///
/// macOS has no clipboard change notification, only a counter, so noticing a change means
/// looking. Polling is suspended while the app is inactive: another app owning the foreground
/// is exactly when the clipboard is most likely to change, and waking up to observe that would
/// burn power for an event the app cannot act on yet. On reactivation a single comparison
/// catches up whatever happened in between (RK-11).
@MainActor
final class ClipboardChangeMonitor {


    private let readChangeCount: @MainActor (PasteboardScope) throws -> Int
    private let tracker: ClipboardChangeTracker

    /// Distinguishes ticks belonging to the current subscription from ones scheduled by a
    /// previous `start`. A restart bumps this, so a tick already in flight is discarded
    /// instead of being delivered to the new subscriber (M-5).
    private var generation: UInt64 = 0

    private var pollTask: Task<Void, Never>?
    /// Notification tokens, held where a nonisolated `deinit` can still reach them.
    ///
    /// `deinit` on a main actor isolated class is nonisolated, so it cannot touch a
    /// non-`Sendable` stored array. Leaving the tokens unremoved meant every monitor that was
    /// dropped without `stop()` left two observers behind for the life of the process
    /// (R11-M7).
    private let activeObservers = ObserverTokens()
    private var scope: PasteboardScope?
    private var interval: TimeInterval = 0
    private var onEvent: (@MainActor (ClipboardChangeEvent) -> Void)?

    init(readChangeCount: @escaping @MainActor (PasteboardScope) throws -> Int,
         tracker: ClipboardChangeTracker) {
        logger.debug("[init]")
        self.readChangeCount = readChangeCount
        self.tracker = tracker
    }

    deinit {
        // Both are reachable from a nonisolated deinit: Task is Sendable, and the token box
        // guards its own state.
        pollTask?.cancel()
        activeObservers.removeAll()
    }

    /// Whether polling is currently scheduled. Diagnostics and tests.
    var isObserving: Bool { pollTask != nil }
    /// Current subscription generation. Tests use it to drive a tick directly.
    var generationForTests: UInt64 { generation }

    /// Starts, or restarts, observation.
    ///
    /// Restart is the only mode: there is deliberately no "already observing" error. A caller
    /// that starts twice wants the second configuration, and failing instead would leave them
    /// observing the first one without noticing (M-5).
    ///
    /// - Throws: ``ClipboardError/invalidConfiguration(_:)`` for an interval outside
    ///   `0 < interval <= 60`, or whatever resolving `scope` reports.
    func start(scope: PasteboardScope,
               interval: TimeInterval,
               onEvent: @escaping @MainActor (ClipboardChangeEvent) -> Void) throws {
        logger.debug("[start] scope: \(ClipboardLog.scope(scope), privacy: .public), interval: \(interval, privacy: .public)")
        guard interval > 0, interval <= 60 else {
            throw ClipboardError.invalidConfiguration(
                "Observation interval must be greater than 0 and at most 60 seconds.")
        }
        // Resolve before touching any existing observation. A caller that mistypes a scope
        // must not lose the monitoring they already had (M-5, IT-09).
        let initialCount = try readChangeCount(scope)

        stop()
        generation &+= 1
        self.scope = scope
        self.interval = interval
        self.onEvent = onEvent
        tracker.hasChanged(scope: scope, changeCount: initialCount)

        observeApplicationActivation()
        schedulePolling()
    }

    /// Changes the interval of the running observation and keeps its last seen change count, so a
    /// change not delivered yet is delivered by the next tick. `start` would read the count now
    /// and take it as seen, losing that change for the receivers already registered (stage 1b
    /// review v1, Codex A-4). A tick already scheduled is dropped; polling stays suspended while
    /// the app is inactive. Nothing happens when not observing.
    ///
    /// - Throws: ``ClipboardError/invalidConfiguration(_:)`` for an interval outside
    ///   `0 < interval <= 60`.
    func reschedule(interval: TimeInterval) throws {
        logger.debug("[reschedule] interval: \(interval, privacy: .public), observing: \(self.scope != nil, privacy: .public)")
        guard interval > 0, interval <= 60 else {
            throw ClipboardError.invalidConfiguration(
                "Observation interval must be greater than 0 and at most 60 seconds.")
        }
        guard scope != nil else { return }
        let wasPolling = pollTask != nil
        pollTask?.cancel()
        pollTask = nil
        generation &+= 1
        self.interval = interval
        if wasPolling { schedulePolling() }
    }

    /// Stops observation. Idempotent.
    func stop() {
        logger.debug("[stop] observing: \(self.pollTask != nil, privacy: .public)")
        pollTask?.cancel()
        pollTask = nil
        activeObservers.removeAll()
        // Bumping here too means a tick already scheduled cannot deliver after stop.
        generation &+= 1
        scope = nil
        onEvent = nil
    }

    private func schedulePolling() {
        logger.debug("[schedulePolling] interval: \(self.interval, privacy: .public)")
        let current = generation
        let interval = self.interval
        pollTask = Task { [weak self] in
            while !Task.isCancelled {
                try? await Task.sleep(for: .seconds(interval))
                guard !Task.isCancelled, let self else { return }
                self.tick(generation: current)
            }
        }
    }

    /// One comparison. Internal so a test can drive it without waiting for the interval.
    func tick(generation: UInt64) {
        logger.debug("[tick] generation: \(generation, privacy: .public)")
        guard generation == self.generation else {
            // Scheduled by a previous subscription. Delivering it would hand the new
            // subscriber an event about a pasteboard they never asked for (M-5, IT-11).
            logger.debug("[tick] discarding stale generation")
            return
        }
        guard let scope, let onEvent else { return }
        let count: Int
        do {
            count = try readChangeCount(scope)
        } catch {
            // The pasteboard disappeared. Stop rather than report an error on every tick.
            logger.error("[tick] scope unreadable, stopping: \(ClipboardLog.scope(scope), privacy: .public)")
            stop()
            return
        }
        guard tracker.hasChanged(scope: scope, changeCount: count) else { return }
        onEvent(ClipboardChangeEvent(scope: scope, changeCount: count))
    }

    private func observeApplicationActivation() {
        logger.debug("[observeApplicationActivation]")
        let center = NotificationCenter.default
        activeObservers.add(center.addObserver(
            forName: NSApplication.didResignActiveNotification, object: nil, queue: .main
        ) { [weak self] _ in
            MainActor.assumeIsolated { self?.suspendPolling() }
        })
        activeObservers.add(center.addObserver(
            forName: NSApplication.didBecomeActiveNotification, object: nil, queue: .main
        ) { [weak self] _ in
            MainActor.assumeIsolated { self?.resumePolling() }
        })
    }

    private func suspendPolling() {
        logger.debug("[suspendPolling]")
        pollTask?.cancel()
        pollTask = nil
    }

    private func resumePolling() {
        logger.debug("[resumePolling] scope: \(self.scope.map(ClipboardLog.scope) ?? "nil", privacy: .public)")
        guard scope != nil, pollTask == nil else { return }
        // Catch up on whatever happened while the app was inactive before resuming the timer.
        tick(generation: generation)
        schedulePolling()
    }
}

/// Holds `NotificationCenter` tokens so a nonisolated `deinit` can remove them.
///
/// The tokens are opaque and `removeObserver` is safe from any thread, so the only thing
/// needed is a `Sendable` place to keep them.
private final class ObserverTokens: @unchecked Sendable {
    private let lock = NSLock()
    private var tokens: [any NSObjectProtocol] = []

    func add(_ token: any NSObjectProtocol) {
        lock.withLock { tokens.append(token) }
    }

    /// Removes every token and forgets them. Idempotent.
    func removeAll() {
        let taken: [any NSObjectProtocol] = lock.withLock {
            defer { tokens = [] }
            return tokens
        }
        for token in taken {
            NotificationCenter.default.removeObserver(token)
        }
    }

    var count: Int { lock.withLock { tokens.count } }
}
