//
//  NotificationEventHub.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationEventHub")

/// One handler added to ``NotificationEventHub``. Pass it to ``NotificationEventHub/remove(_:)``.
public struct NotificationEventRegistration: Sendable, Hashable {
    let id: UInt64
}

/// The handlers of the notification events, and the events kept while there are none (SW-19;
/// the iOS library's hub, with one kind of event).
///
/// | When | What the hub does |
/// |---|---|
/// | An event arrives and there are handlers | Calls every handler once, oldest first. A handler removed by an earlier one in the same delivery is not called |
/// | An event arrives and there is no handler | Keeps it: up to 32 events, in the order they arrived, for the life of the process (never written to disk), duplicates included. Beyond 32 the oldest is dropped (logged) |
/// | ``add(_:)`` while events are kept | Hands every kept event to the new handler inside the call, in order, before it returns. If that handler removes itself on the way, the rest go on to the oldest remaining handler; with none left, they are kept again, in front of any newer ones |
/// | ``remove(_:)`` | Takes the handler out at once; a second call does nothing |
///
/// So the events that arrived while nobody listened (a cold start, for example) go to the first
/// handler that is added, once. The deprecated receivers of ``MacNotificationManager`` are not
/// handlers: they neither take the kept events nor stop the hub from keeping (using both, an event
/// arrives twice).
///
/// ## Threading
/// Main actor only: add and remove handlers on the main actor; handlers are called on the main
/// actor (inside ``add(_:)`` for kept events, otherwise in a later main-queue block).
@MainActor
public final class NotificationEventHub {

    /// How many events the hub keeps while there is no handler.
    nonisolated static var defaultCapacity: Int { 32 }

    private struct Handler {
        let registration: NotificationEventRegistration
        let call: @MainActor @Sendable (NotificationEvent) -> Void
    }

    private let capacity: Int
    private let isDelegateInstalled: @Sendable () -> Bool
    private var handlers: [Handler] = []
    private var kept: [NotificationEvent] = []
    private var hasLoggedADrop = false
    private var nextID: UInt64 = 1

    /// - Parameters:
    ///   - capacity: How many events to keep while there is no handler.
    ///   - isDelegateInstalled: Whether the library's delegate has been installed in this process.
    nonisolated init(capacity: Int = NotificationEventHub.defaultCapacity, isDelegateInstalled: @escaping @Sendable () -> Bool) {
        logger.debug("[init] capacity: \(capacity, privacy: .public), isDelegateInstalled: provided")
        self.capacity = capacity
        self.isDelegateInstalled = isDelegateInstalled
    }

    /// Adds a handler and returns its registration.
    ///
    /// The handler receives every event that arrives from now on, on the main actor. When events
    /// were kept because there was no handler, this new one receives them inside this call,
    /// before it returns (see the type's table).
    ///
    /// - Parameter handler: Called with each event.
    /// - Returns: The registration, for ``remove(_:)``. The hub keeps the handler until it is
    ///   removed.
    /// - Throws: ``NotificationDomainError/delegateNotInstalled`` when
    ///   ``MacNotificationManager/installDelegate()`` has not installed the library's delegate in
    ///   this process (no event can arrive then). Nothing is added.
    public func add(_ handler: @escaping @MainActor @Sendable (NotificationEvent) -> Void) throws(NotificationDomainError) -> NotificationEventRegistration {
        logger.debug("[add] handlers: \(self.handlers.count, privacy: .public), kept: \(self.kept.count, privacy: .public)")
        guard isDelegateInstalled() else {
            logger.error("[add] the library's delegate is not installed; call MacNotificationManager.installDelegate() first")
            throw .delegateNotInstalled
        }
        let registration = NotificationEventRegistration(id: nextID)
        nextID &+= 1
        handlers.append(Handler(registration: registration, call: handler))
        guard !kept.isEmpty else { return registration }
        // Take the kept events out first, so that a handler added inside a handler does not
        // receive them a second time.
        let pending = kept
        kept = []
        logger.debug("[add] handing \(pending.count, privacy: .public) kept events to the new handler")
        handOver(pending, startingWith: registration)
        return registration
    }

    /// Removes a handler at once: it receives no more events, also none of the current delivery
    /// that it has not received yet. Nothing happens for a registration already removed.
    public func remove(_ registration: NotificationEventRegistration) {
        logger.debug("[remove] registration: \(registration.id, privacy: .public)")
        handlers.removeAll { $0.registration == registration }
    }

    /// Delivers `event` to every handler, or keeps it when there is none (main queue; the
    /// library's delegate calls it).
    func deliver(_ event: NotificationEvent) {
        logger.debug("[deliver] event: \(event.logName, privacy: .public), handlers: \(self.handlers.count, privacy: .public)")
        let current = handlers
        guard !current.isEmpty else {
            keep([event])
            return
        }
        for handler in current where isRegistered(handler.registration) {
            handler.call(event)
        }
    }

    /// The number of kept events (tests, log).
    var keptCount: Int { kept.count }

    /// The number of handlers (tests, log).
    var handlerCount: Int { handlers.count }

    // MARK: Helpers

    private func isRegistered(_ registration: NotificationEventRegistration) -> Bool {
        handlers.contains { $0.registration == registration }
    }

    /// Hands `events` to `first`, and when it removes itself on the way, the rest to the oldest
    /// remaining handler; with none left, the rest are kept again in front of newer ones.
    private func handOver(_ events: [NotificationEvent], startingWith first: NotificationEventRegistration) {
        logger.debug("[handOver] events: \(events.count, privacy: .public), first: \(first.id, privacy: .public)")
        var target = first
        var index = events.startIndex
        while index < events.endIndex {
            if !isRegistered(target) {
                guard let next = handlers.first else {
                    keep(Array(events[index...]), inFront: true)
                    return
                }
                target = next.registration
            }
            let event = events[index]
            index += 1
            handlers.first { $0.registration == target }?.call(event)
        }
    }

    /// Keeps `events`, dropping the oldest beyond the capacity. The first drop is logged with
    /// `.info`, later ones with `.debug`.
    private func keep(_ events: [NotificationEvent], inFront: Bool = false) {
        logger.debug("[keep] events: \(events.count, privacy: .public), inFront: \(inFront, privacy: .public), kept: \(self.kept.count, privacy: .public)")
        kept = inFront ? events + kept : kept + events
        let excess = kept.count - capacity
        guard excess > 0 else { return }
        kept.removeFirst(excess)
        if hasLoggedADrop {
            logger.debug("[keep] no handler: dropped the \(excess, privacy: .public) oldest kept events")
        } else {
            hasLoggedADrop = true
            logger.info("[keep] no handler: dropped the \(excess, privacy: .public) oldest kept events (at most \(self.capacity, privacy: .public) are kept; later drops are logged at the debug level)")
        }
    }
}

extension NotificationEvent {
    /// The case name, without the identifiers or the content.
    var logName: String {
        switch self {
        case .response: return "response"
        case .openSettings: return "openSettings"
        }
    }
}
