//
//  ClipboardChangeHub.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ClipboardChangeHub")

/// One registration of ``ClipboardChangeHub``. Pass it to ``ClipboardChangeHub/remove(_:)``.
public struct ClipboardObservation: Sendable, Hashable {
    let id: UInt64
}

/// The receivers of pasteboard changes (SW-16): any number of registrations, each with its scope
/// and interval.
///
/// Each scope is polled by one monitor, at the shortest interval of its registrations; the
/// monitor stops when the scope's last registration is removed. Every registration of a scope
/// receives each change of that scope, in the order the registrations were added.
///
/// ``MacClipboardManager/startObserving(scope:interval:onEvent:)`` and
/// ``MacClipboardManager/stopObserving()`` manage one registration of this hub (each start
/// replaces it, stop removes it) and leave the others alone. Using both, the same change reaches
/// both receivers.
///
/// - Important: Polling is suspended while the app is inactive and catches up on reactivation
///   (as ``MacClipboardManager/startObserving(scope:interval:onEvent:)``).
@MainActor
public final class ClipboardChangeHub {

    private struct Registration {
        let observation: ClipboardObservation
        let scope: PasteboardScope
        let interval: TimeInterval
        let handler: @MainActor @Sendable (ClipboardChangeEvent) -> Void
    }

    private struct ScopeMonitor {
        let monitor: ClipboardChangeMonitor
        var interval: TimeInterval
    }

    private let makeMonitor: @MainActor () -> ClipboardChangeMonitor
    private var registrations: [Registration] = []
    private var monitors: [PasteboardScope: ScopeMonitor] = [:]
    private var nextID: UInt64 = 1

    init(makeMonitor: @escaping @MainActor () -> ClipboardChangeMonitor) {
        logger.debug("[init]")
        self.makeMonitor = makeMonitor
    }

    /// Starts delivering the changes of `scope` to `handler`.
    ///
    /// - Parameters:
    ///   - scope: The pasteboard to observe.
    ///   - interval: The longest time between two looks, in seconds (`0 < interval <= 60`).
    ///     The scope is polled at the shortest interval of its registrations.
    ///   - handler: Called on the main thread for each change of `scope`.
    /// - Returns: The registration, for ``remove(_:)``.
    /// - Throws: ``ClipboardError/invalidConfiguration(_:)`` for an interval out of range, or
    ///   what resolving `scope` reports. Nothing is registered then, and the other registrations
    ///   keep running.
    public func add(scope: PasteboardScope = .general,
                    interval: TimeInterval = MacClipboardManager.defaultObservationInterval,
                    handler: @escaping @MainActor @Sendable (ClipboardChangeEvent) -> Void) throws -> ClipboardObservation {
        logger.debug("[add] scope: \(ClipboardLog.scope(scope), privacy: .public), interval: \(interval, privacy: .public), registrations: \(self.registrations.count, privacy: .public)")
        guard interval > 0, interval <= 60 else {
            throw ClipboardError.invalidConfiguration(
                "Observation interval must be greater than 0 and at most 60 seconds.")
        }
        if var current = monitors[scope] {
            if interval < current.interval {
                // Keeps the count the scope's receivers have seen (stage 1b review v1, Codex A-4).
                try current.monitor.reschedule(interval: interval)
                current.interval = interval
                monitors[scope] = current
            }
        } else {
            let monitor = makeMonitor()
            try start(monitor, scope: scope, interval: interval)
            monitors[scope] = ScopeMonitor(monitor: monitor, interval: interval)
        }
        let observation = ClipboardObservation(id: nextID)
        nextID &+= 1
        registrations.append(Registration(observation: observation, scope: scope, interval: interval, handler: handler))
        return observation
    }

    /// Stops delivering to the registration. Its scope's monitor stops with the scope's last
    /// registration, or slows down to the shortest interval left. Nothing happens for a
    /// registration that was already removed.
    public func remove(_ observation: ClipboardObservation) {
        logger.debug("[remove] observation: \(observation.id, privacy: .public)")
        guard let index = registrations.firstIndex(where: { $0.observation == observation }) else { return }
        let scope = registrations.remove(at: index).scope
        let left = registrations.filter { $0.scope == scope }
        guard let current = monitors[scope] else { return }
        guard let shortest = left.map(\.interval).min() else {
            current.monitor.stop()
            monitors[scope] = nil
            return
        }
        if shortest != current.interval {
            do {
                // Keeps the count the scope's receivers have seen (stage 1b review v1, Codex A-4).
                try current.monitor.reschedule(interval: shortest)
                monitors[scope] = ScopeMonitor(monitor: current.monitor, interval: shortest)
            } catch {
                // Not reached: every registered interval was checked when it was added.
                logger.error("[remove] the interval was refused, its monitor stopped: \(ClipboardLog.scope(scope), privacy: .public)")
                current.monitor.stop()
                monitors[scope] = nil
            }
        }
    }

    /// The number of registrations (diagnostics and tests).
    var registrationCount: Int { registrations.count }

    /// The interval a scope is polled at, or `nil` when it is not observed (tests).
    func interval(for scope: PasteboardScope) -> TimeInterval? { monitors[scope]?.interval }

    private func start(_ monitor: ClipboardChangeMonitor, scope: PasteboardScope, interval: TimeInterval) throws {
        logger.debug("[start] scope: \(ClipboardLog.scope(scope), privacy: .public), interval: \(interval, privacy: .public)")
        try monitor.start(scope: scope, interval: interval) { [weak self] event in
            self?.deliver(event, scope: scope)
        }
    }

    /// Hands a change to every registration of its scope (a handler may add or remove
    /// registrations: the list is read before the first call).
    func deliver(_ event: ClipboardChangeEvent, scope: PasteboardScope) {
        logger.debug("[deliver] scope: \(ClipboardLog.scope(scope), privacy: .public), changeCount: \(event.changeCount, privacy: .public)")
        let receivers = registrations.filter { $0.scope == scope }
        for receiver in receivers where registrations.contains(where: { $0.observation == receiver.observation }) {
            receiver.handler(event)
        }
    }
}
