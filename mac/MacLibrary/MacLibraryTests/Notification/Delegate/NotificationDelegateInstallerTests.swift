//
//  NotificationDelegateInstallerTests.swift
//  MacLibraryTests
//

import Foundation
import Synchronization
import Testing
import UserNotifications
@testable import MacLibrary

/// Installing the library's delegate on a stand-in center (Swift design 8.3.1; part 1, 5.12.6;
/// SW-17, SW-18), the proxy's view of the previous delegate, and the userInfo it hands on (SW-20).
/// No notification center of the system is used.
@MainActor
struct NotificationDelegateInstallerTests {

    private func makeInstaller(_ sink: any NotificationDelegateEventSink = IgnoringSink()) -> (NotificationDelegateInstaller, NotificationCenter) {
        let notifications = NotificationCenter()
        return (NotificationDelegateInstaller(sink: sink, notificationCenter: notifications), notifications)
    }

    private func stopObserving(_ center: FakeNotificationCenter, _ installer: NotificationDelegateInstaller) {
        center.removeObserver(installer.proxy, forKeyPath: NotificationDelegateProxy.delegateKeyPath)
    }

    private static let selectors = [
        NotificationDelegateProxy.willPresentSelector,
        NotificationDelegateProxy.didReceiveSelector,
        NotificationDelegateProxy.openSettingsSelector,
    ]

    @Test func theFirstInstallSetsTheProxyKeepsThePreviousDelegateAndSetsTheFlag() {
        let (installer, _) = makeInstaller()
        let center = FakeNotificationCenter()
        let host = FullHostDelegate()
        center.delegate = host
        defer { stopObserving(center, installer) }
        #expect(!installer.isInstalled)

        #expect(installer.install(on: center, launchFinished: false) == .installed)

        #expect(center.delegate === installer.proxy)
        #expect(installer.proxy.previousDelegate === host)
        #expect(installer.isInstalled)
        #expect(installer.proxy.replacementCount == 0)
        for selector in Self.selectors {
            #expect(installer.proxy.previousDelegate(responding: selector) === host)
        }
    }

    /// C ABI design part 2, MP2-22: the installer keeps its flag in the state it was given (the
    /// library's own installer uses `NotificationInstallState.process`, which
    /// `MacNotificationManager.isDelegateInstalled` reads); a state starts out not installed and
    /// stays installed.
    @Test func theInstalledFlagIsKeptInTheGivenState() {
        let state = NotificationInstallState()
        let installer = NotificationDelegateInstaller(sink: IgnoringSink(), notificationCenter: NotificationCenter(), state: state)
        let other = NotificationInstallState()
        let center = FakeNotificationCenter()
        defer { stopObserving(center, installer) }
        #expect(!state.isInstalled)

        #expect(installer.install(on: center, launchFinished: false) == .installed)
        #expect(state.isInstalled)
        #expect(installer.isInstalled)
        #expect(!other.isInstalled, "another state is not touched")
        #expect(installer.install(on: center, launchFinished: false) == .alreadyInstalled)
        #expect(state.isInstalled)
    }

    @Test func installingAgainChangesNothing() {
        let (installer, _) = makeInstaller()
        let center = FakeNotificationCenter()
        defer { stopObserving(center, installer) }

        #expect(installer.install(on: center, launchFinished: false) == .installed)
        #expect(installer.install(on: center, launchFinished: true) == .alreadyInstalled)
        #expect(center.delegate === installer.proxy)
        // The classification was decided at the first install (launch not finished).
        #expect(!installer.proxy.router.isLaunchResponseSettled)
    }

    /// Another object replaced the proxy: the replacement is counted (log only), and installing
    /// again puts the proxy in front of it.
    @Test func afterAReplacementItIsReinstalledInFrontOfTheNewDelegate() {
        let (installer, _) = makeInstaller()
        let center = FakeNotificationCenter()
        defer { stopObserving(center, installer) }
        _ = installer.install(on: center, launchFinished: false)

        let other = FullHostDelegate()
        center.delegate = other
        #expect(installer.proxy.replacementCount == 1)

        #expect(installer.install(on: center, launchFinished: true) == .reinstalled)
        #expect(center.delegate === installer.proxy)
        #expect(installer.proxy.previousDelegate === other)
        #expect(!installer.proxy.router.isLaunchResponseSettled, "a reinstall does not change the classification")
    }

    /// SW-18 (2): the first install after the launch finished classifies nothing.
    @Test func aFirstInstallAfterTheLaunchClassifiesNothing() {
        let (installer, _) = makeInstaller()
        let center = FakeNotificationCenter()
        defer { stopObserving(center, installer) }

        _ = installer.install(on: center, launchFinished: true)
        #expect(installer.proxy.router.isLaunchResponseSettled)
    }

    /// `NSApplication.didBecomeActiveNotification` reaches the router through the installer's
    /// notification center.
    @Test func becomingActiveIsObserved() {
        let (installer, notifications) = makeInstaller()
        let center = FakeNotificationCenter()
        defer { stopObserving(center, installer) }
        _ = installer.install(on: center, launchFinished: false)
        #expect(!installer.proxy.router.isLaunchResponseSettled)

        notifications.post(name: NSNotification.Name("NSApplicationDidBecomeActiveNotification"), object: nil)
        #expect(installer.proxy.router.isLaunchResponseSettled)
    }

    /// A previous delegate that implements nothing is not used (the router gets no closure).
    @Test func aPreviousDelegateThatImplementsNothingIsNotUsed() {
        let (installer, _) = makeInstaller()
        let center = FakeNotificationCenter()
        let host = BareHostDelegate()
        center.delegate = host
        defer { stopObserving(center, installer) }
        _ = installer.install(on: center, launchFinished: false)

        #expect(installer.proxy.previousDelegate === host)
        for selector in Self.selectors {
            #expect(installer.proxy.previousDelegate(responding: selector) == nil)
        }
    }

    @Test func theRouterSeesThePushAndTheMarker() {
        #expect(TestNotificationKind.library.notification().isLibraryNotification)
        #expect(!TestNotificationKind.pushWithMarker.notification().isLibraryNotification)
        #expect(!TestNotificationKind.host.notification().isLibraryNotification)
        #expect(NotificationMarker.isPresent(in: [NotificationMarker.key: "anything"]))
        #expect(!NotificationMarker.isPresent(in: ["com.jonghyunkim.nativetoolkit.other": "1"]))
    }

    /// SW-20: the marker is removed, string values are kept, and the rest is left out and counted.
    @Test func theUserInfoKeepsTheStringsWithoutTheMarker() {
        let (values, dropped) = NotificationDelegateProxy.userInfoStrings(of: [
            NotificationMarker.key: NotificationMarker.value, "k": "v", "n": 3, 7: "seven",
        ])
        #expect(values == ["k": "v"])
        #expect(dropped == 2)
        #expect(NotificationDelegateProxy.userInfoStrings(of: [NotificationMarker.key: "1"]).values.isEmpty)
    }

    @Test func theMarkerIsAttachedToEveryRequest() {
        #expect(NotificationMarker.attaching(to: nil) == [NotificationMarker.key: "1"])
        #expect(NotificationMarker.attaching(to: ["k": "v"]) == ["k": "v", NotificationMarker.key: "1"])
    }
}

/// What the library's sink does with a response and a settings request: the hub and the
/// deprecated receivers (SW-19, SW-20).
@MainActor
struct LibraryNotificationEventSinkTests {

    private func makeSink(installed: Bool = true) -> LibraryNotificationEventSink {
        let sink = LibraryNotificationEventSink()
        sink.bind(isDelegateInstalled: { installed })
        return sink
    }

    @MainActor
    final class Received {
        private(set) var all: [String] = []
        func add(_ text: String) { all.append(text) }
    }

    @Test func aResponseReachesTheHubAndTheDeprecatedReceiver() throws {
        let sink = makeSink()
        let received = Received()
        _ = try sink.hub.add { event in
            if case .response(let response) = event {
                received.add("event \(response.notificationIdentifier) \(response.actionIdentifier) \(response.userInfo) \(response.isLaunchResponse)")
            }
        }
        sink.handlers.withLock { $0.onAction = { id, action, json in received.add("legacy \(id) \(action) \(json)") } }

        sink.deliver(response: TestNotificationKind.library.response(), isLaunchResponse: true)

        #expect(received.all == ["event n-1 \(UNNotificationDefaultActionIdentifier) [\"k\": \"v\"] true",
                                 "legacy n-1 \(UNNotificationDefaultActionIdentifier) {\"k\":\"v\"}"])
    }

    @Test func aReplyReachesTheTextReceiver() {
        let sink = makeSink()
        let received = Received()
        sink.handlers.withLock { $0.onTextInputAction = { _, _, text, json in received.add("\(text) \(json)") } }

        sink.deliver(response: TestNotificationKind.legacy.response(action: "reply", userText: "hello"), isLaunchResponse: false)

        #expect(received.all == ["hello {\"k\":\"v\"}"])
    }

    @Test func aSettingsRequestIsAnEvent() throws {
        let sink = makeSink()
        let received = Received()
        _ = try sink.hub.add { event in
            if case .openSettings(let identifier) = event { received.add("settings \(identifier ?? "nil")") }
        }

        sink.deliver(settingsRequestFor: nil)
        sink.deliver(settingsRequestFor: "n-2")

        #expect(received.all == ["settings nil", "settings n-2"])
    }
}

/// The event hub (SW-19; the iOS library's hub tests, for one kind of event).
@MainActor
struct NotificationEventHubTests {

    @MainActor
    final class Received {
        private(set) var all: [String] = []
        func add(_ text: String) { all.append(text) }
    }

    private func event(_ identifier: String) -> NotificationEvent {
        .openSettings(notificationIdentifier: identifier)
    }

    private func name(_ event: NotificationEvent) -> String {
        if case .openSettings(let identifier) = event { return identifier ?? "nil" }
        return "response"
    }

    @Test func addingBeforeTheDelegateIsInstalledThrows() {
        let hub = NotificationEventHub(isDelegateInstalled: { false })
        #expect(throws: NotificationDomainError.self) { _ = try hub.add { _ in } }
        #expect(hub.handlerCount == 0)
    }

    @Test func eventsWithoutAHandlerAreKeptAndHandedToTheFirstHandlerInsideAdd() throws {
        let hub = NotificationEventHub(isDelegateInstalled: { true })
        hub.deliver(event("a"))
        hub.deliver(event("b"))
        #expect(hub.keptCount == 2)
        let received = Received()

        _ = try hub.add { received.add(self.name($0)) }
        #expect(received.all == ["a", "b"], "handed over inside add, in order")
        #expect(hub.keptCount == 0)

        let second = Received()
        _ = try hub.add { second.add(self.name($0)) }
        #expect(second.all.isEmpty, "kept events go to the first handler only")
    }

    @Test func everyHandlerReceivesInOrderAndARemovedOneStops() throws {
        let hub = NotificationEventHub(isDelegateInstalled: { true })
        let received = Received()
        let first = try hub.add { received.add("first \(self.name($0))") }
        _ = try hub.add { received.add("second \(self.name($0))") }

        hub.deliver(event("a"))
        hub.remove(first)
        hub.remove(first)
        hub.deliver(event("b"))

        #expect(received.all == ["first a", "second a", "second b"])
    }

    @Test func atMost32EventsAreKept() throws {
        let hub = NotificationEventHub(capacity: 32, isDelegateInstalled: { true })
        for index in 0..<40 { hub.deliver(event("\(index)")) }
        #expect(hub.keptCount == 32)
        let received = Received()
        _ = try hub.add { received.add(self.name($0)) }
        #expect(received.all.first == "8")
        #expect(received.all.last == "39")
    }
}

/// The library's own installer and `MacNotificationManager.isDelegateInstalled` (C ABI design
/// part 2, MP2-22; TB-0 Codex v1 B-3). The state they share, `NotificationInstallState.process`,
/// only ever becomes true, so the test runs in a process of its own (an exit test) and leaves the
/// other tests' process untouched. The delegate is installed on a `FakeNotificationCenter`; no
/// notification center of the system is used, and the manager's shared instance is not made.
struct NotificationInstallProcessStateTests {

    @Test func theLibraryInstallerSetsTheStateThePublicQueryReads() async {
        await #expect(processExitsWith: .success) {
            func readInTheBackground() async -> Bool {
                await withCheckedContinuation { continuation in
                    DispatchQueue.global().async { continuation.resume(returning: MacNotificationManager.isDelegateInstalled) }
                }
            }
            // Before any install: false, read off main, and reading makes no shared.
            guard await !readInTheBackground() else { exit(1) }
            guard MacNotificationManager.libraryInstances.load(ordering: .relaxed) == 0 else { exit(2) }
            let installed = await MainActor.run { () -> Int32 in
                let installer = MacNotificationManager.libraryInstaller(sink: IgnoringSink())
                let center = FakeNotificationCenter()
                defer { center.removeObserver(installer.proxy, forKeyPath: NotificationDelegateProxy.delegateKeyPath) }
                guard installer.install(on: center, launchFinished: false) == .installed else { return 3 }
                guard MacNotificationManager.isDelegateInstalled else { return 4 }
                // Another object takes the delegate's place: the query stays true (monotonic).
                let host = FullHostDelegate()
                center.delegate = host
                guard MacNotificationManager.isDelegateInstalled else { return 5 }
                withExtendedLifetime(host) {}
                return 0
            }
            guard installed == 0 else { exit(installed) }
            guard await readInTheBackground() else { exit(6) }
            guard MacNotificationManager.libraryInstances.load(ordering: .relaxed) == 0 else { exit(7) }
        }
    }
}
