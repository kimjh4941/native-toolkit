//
//  ClipboardChangeHubTests.swift
//  MacLibraryTests
//

import Foundation
import Testing
@testable import MacLibrary

/// The receivers of pasteboard changes (SW-16, Swift design 8.6). The monitors read a change
/// count from a closure (no pasteboard), and the tests hand events to the hub directly.
@Suite("Clipboard change hub")
@MainActor
struct ClipboardChangeHubTests {

    @MainActor
    final class Received {
        private(set) var all: [String] = []
        func add(_ name: String, _ event: ClipboardChangeEvent) { all.append("\(name):\(event.changeCount)") }
    }

    @MainActor
    final class Held {
        var observation: ClipboardObservation?
    }

    /// A hub whose monitors read `count`, or fail for a named scope called "missing".
    private func makeHub(count: Int = 1) -> ClipboardChangeHub {
        ClipboardChangeHub(makeMonitor: {
            ClipboardChangeMonitor(readChangeCount: { scope in
                if case .named("missing") = scope { throw ClipboardError.pasteboardUnavailable(name: "missing") }
                return count
            }, tracker: ClipboardChangeTracker())
        })
    }

    @Test("a scope is polled at the shortest interval of its registrations, and stops with the last")
    func intervalsFollowTheRegistrations() throws {
        let hub = makeHub()
        let slow = try hub.add(scope: .general, interval: 2) { _ in }
        #expect(hub.interval(for: .general) == 2)
        let fast = try hub.add(scope: .general, interval: 0.5) { _ in }
        #expect(hub.interval(for: .general) == 0.5)

        hub.remove(fast)
        #expect(hub.interval(for: .general) == 2)
        hub.remove(slow)
        #expect(hub.interval(for: .general) == nil)
        #expect(hub.registrationCount == 0)
        // Removing again does nothing.
        hub.remove(slow)
    }

    @Test("every registration of a scope receives its changes, in order; a removed one stops")
    func everyRegistrationReceives() throws {
        let hub = makeHub()
        let received = Received()
        let first = try hub.add(scope: .general) { received.add("first", $0) }
        _ = try hub.add(scope: .general) { received.add("second", $0) }
        _ = try hub.add(scope: .unique("other")) { received.add("other", $0) }

        hub.deliver(ClipboardChangeEvent(scope: .general, changeCount: 7), scope: .general)
        #expect(received.all == ["first:7", "second:7"])

        hub.remove(first)
        hub.deliver(ClipboardChangeEvent(scope: .general, changeCount: 8), scope: .general)
        #expect(received.all == ["first:7", "second:7", "second:8"])
    }

    @Test("a registration removed by an earlier handler of the same change is not called")
    func removalDuringDelivery() throws {
        let hub = makeHub()
        let received = Received()
        let second = Held()
        _ = try hub.add(scope: .general) { event in
            received.add("first", event)
            if let observation = second.observation { hub.remove(observation) }
        }
        second.observation = try hub.add(scope: .general) { received.add("second", $0) }

        hub.deliver(ClipboardChangeEvent(scope: .general, changeCount: 3), scope: .general)
        #expect(received.all == ["first:3"])
    }

    @Test("an invalid interval or an unreadable scope registers nothing and keeps the others")
    func failuresRegisterNothing() throws {
        let hub = makeHub()
        let kept = try hub.add(scope: .general, interval: 1) { _ in }

        #expect(throws: ClipboardError.self) { try hub.add(scope: .general, interval: 0) { _ in } }
        #expect(throws: ClipboardError.self) { try hub.add(scope: .general, interval: 61) { _ in } }
        #expect(throws: ClipboardError.self) { try hub.add(scope: .named("missing")) { _ in } }
        #expect(hub.registrationCount == 1)
        #expect(hub.interval(for: .general) == 1)
        hub.remove(kept)
    }

    @Test("startObserving holds one registration of the hub, and stopObserving removes only it")
    func startObservingIsOneSlot() throws {
        let repository = MockClipboardRepository()
        let typeValidator = MockClipboardTypeIdentifierValidating()
        let useCases = ClipboardUseCases(repository: repository, registry: MockClipboardPromiseRegistry(),
                                         typeValidator: typeValidator)
        let manager = MacClipboardManager(coordinator: ClipboardSystemCoordinator(), useCases: useCases,
                                          typeValidator: typeValidator)
        let other = try manager.changes.add(scope: .general) { _ in }

        try manager.startObserving(scope: .general) { _ in }
        try manager.startObserving(scope: .general, interval: 1) { _ in }
        #expect(manager.changes.registrationCount == 2)

        manager.stopObserving()
        manager.stopObserving()
        #expect(manager.changes.registrationCount == 1)
        manager.changes.remove(other)
        #expect(manager.changes.registrationCount == 0)
    }
}
