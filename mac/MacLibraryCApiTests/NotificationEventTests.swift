//
//  NotificationEventTests.swift
//  MacLibraryCApiTests
//

import Foundation
import Synchronization
import UserNotifications
import XCTest
@testable import MacLibrary
@testable import MacLibraryCApi

/// OP-38 to OP-41 through C, without the library's delegate (C ABI design part 2, 5.4, MP2-22, MP2-24; 12.1 "通知の受け手"
/// and "受け手の解除"). **Nothing here reaches the notification center or the library's hub**: the receiver's `Events` is
/// replaced in `setUp` by one that fails the test when it is used, and a test that needs it installs a fake. Events are
/// handed to the receiver's `receive`, which its one handler in the library's hub calls. The ledgers are shared by the
/// whole process: each test first takes away what an earlier one left held.
@MainActor
final class NotificationEventTests: VMGatedTestCase {
    /// How many times a fake was asked to add the receiver's handler to the hub, over the whole run: once, for both
    /// kinds (5.4).
    private static let subscriptions = Atomic<Int>(0)

    private static let failing = NotificationReceiver.Events(
        isDelegateInstalled: { false },
        subscribe: { _ in XCTFail("the library's hub was reached without a fake") },
        launchResponse: {
            XCTFail("launchResponse was reached without a fake")
            return nil
        })

    private var outs: [UnsafeMutablePointer<OpaquePointer?>] = []

    override func setUp() async throws {
        NotificationReceiver.events.withLock { $0 = Self.failing }
    }

    /// The failing `Events` stays after each test: a block a test queued that runs later finds it, not the library.
    /// `settleMainAsync` runs what the test queued first.
    override func tearDown() async throws {
        await settleMainAsync()
        NotificationReceiver.events.withLock { $0 = Self.failing }
        outs.forEach { $0.deallocate() }
        outs.removeAll()
    }

    /// The launch responses a fake gives, one per call; the last one stays.
    private final class LaunchResponses: @unchecked Sendable {
        var values: [NotificationResponseEvent?]
        var calls = 0

        init(_ values: [NotificationResponseEvent?]) {
            self.values = values
        }

        func next() -> NotificationResponseEvent? {
            calls += 1
            return values.count > 1 ? values.removeFirst() : values.first ?? nil
        }
    }

    /// Installs a fake whose delegate is installed, and takes away the events an earlier test left held.
    private func installFake(launch: NotificationResponseEvent? = nil, launches: LaunchResponses? = nil, launchFailure: (any Error)? = nil) {
        NotificationReceiver.events.withLock {
            $0 = NotificationReceiver.Events(
                isDelegateInstalled: { true },
                subscribe: { _ in Self.subscriptions.add(1, ordering: .relaxed) },
                launchResponse: {
                    if let launchFailure { throw launchFailure }
                    return launches?.next() ?? launch
                })
        }
        let (interactions, settings) = (ClipboardProbe(), ClipboardProbe())
        let first = add(interactions)
        let second = addSettings(settings)
        settleMain()
        ntk_notification_listener_remove(first)
        ntk_notification_listener_remove(second)
        runMainUntil { interactions.releases.count == 1 && settings.releases.count == 1 }
    }

    private func out() -> UnsafeMutablePointer<OpaquePointer?> {
        let pointer = UnsafeMutablePointer<OpaquePointer?>.allocate(capacity: 1)
        pointer.initialize(to: OpaquePointer(bitPattern: 0x8))
        outs.append(pointer)
        return pointer
    }

    private func add(_ probe: ClipboardProbe, file: StaticString = #filePath, line: UInt = #line) -> OpaquePointer? {
        let pointer = out()
        XCTAssertEqual(ntk_notification_add_interaction_listener(probeNotificationInteraction, probe.userData, probeRelease, pointer),
                       notificationNone, file: file, line: line)
        XCTAssertNotNil(pointer.pointee, file: file, line: line)
        return pointer.pointee
    }

    private func addSettings(_ probe: ClipboardProbe, file: StaticString = #filePath, line: UInt = #line) -> OpaquePointer? {
        let pointer = out()
        XCTAssertEqual(ntk_notification_add_settings_request_listener(probeNotificationSettingsRequest, probe.userData, probeRelease, pointer),
                       notificationNone, file: file, line: line)
        XCTAssertNotNil(pointer.pointee, file: file, line: line)
        return pointer.pointee
    }

    private func response(_ identifier: String = "n1", action: String = UNNotificationDefaultActionIdentifier, text: String? = nil,
                          userInfo: [String: String] = [:], launch: Bool = false) -> NotificationEvent {
        .response(responseEvent(identifier, action: action, text: text, userInfo: userInfo, launch: launch))
    }

    private func responseEvent(_ identifier: String = "n1", action: String = UNNotificationDefaultActionIdentifier, text: String? = nil,
                               userInfo: [String: String] = [:], launch: Bool = false) -> NotificationResponseEvent {
        NotificationResponseEvent(notificationIdentifier: identifier, actionIdentifier: action, userText: text, userInfo: userInfo,
                                  isLaunchResponse: launch)
    }

    private func bodyClick(_ identifier: String = "n1") -> String {
        "interaction id=\(identifier) action=\(UNNotificationDefaultActionIdentifier) text=nil json={} launch=0"
    }

    // MARK: - Rejected at the entry

    private struct Add: Sendable {
        let name: String
        let call: @Sendable (_ withCallback: Bool, _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                   _ out: UnsafeMutablePointer<OpaquePointer?>?) -> ntk_notification_error
    }

    private let adds = [
        Add(name: "interaction") { ntk_notification_add_interaction_listener($0 ? probeNotificationInteraction : nil, $1, $2, $3) },
        Add(name: "settings") { ntk_notification_add_settings_request_listener($0 ? probeNotificationSettingsRequest : nil, $1, $2, $3) },
    ]

    /// The entry's checks come before NOT_INITIALIZED (MP2-22); the output is NULL on every rejection, and the release
    /// comes on the calling thread before the call returns.
    func testTheAddsRejectAtTheEntry() {
        for add in adds {
            for (name, withCallback, withOut, expected) in [("NULL callback", false, true, notificationInvalid),
                                                            ("NULL output", true, false, notificationInvalid),
                                                            ("not installed", true, true, notificationNotInitialized)] {
                let probe = ClipboardProbe()
                let pointer = out()
                XCTAssertEqual(add.call(withCallback, probe.userData, probeRelease, withOut ? pointer : nil), expected, "\(add.name) \(name)")
                if withOut {
                    XCTAssertNil(pointer.pointee, "\(add.name) \(name)")
                }
                XCTAssertEqual(probe.calls, ["release"], "\(add.name) \(name)")
                settleMain()
                XCTAssertEqual(probe.calls, ["release"], "\(add.name) \(name)")
            }
        }
    }

    func testARejectionOffTheMainThreadReleasesOnThatThread() {
        for add in adds {
            let probe = ClipboardProbe()
            let userData = UInt(bitPattern: probe.userData)
            let pointer = UInt(bitPattern: out())
            let error = onAnotherThread {
                add.call(true, UnsafeMutableRawPointer(bitPattern: userData), probeRelease, UnsafeMutablePointer(bitPattern: pointer))
            }
            XCTAssertEqual(error, notificationNotInitialized, add.name)
            XCTAssertEqual(probe.releases, [false], add.name)
        }
    }

    func testTheLaunchResponseRejectsAtTheEntry() {
        let first = ClipboardProbe()
        XCTAssertEqual(ntk_notification_get_launch_response_async(nil, first.userData, probeRelease), notificationInvalid)
        let second = ClipboardProbe()
        XCTAssertEqual(ntk_notification_get_launch_response_async(probeNotificationLaunch, second.userData, probeRelease), notificationNotInitialized)
        settleMain()
        XCTAssertEqual(first.calls, ["release"])
        XCTAssertEqual(second.calls, ["release"])
        XCTAssertEqual(ntk_last_system_code(), 0)
    }

    /// MP2-24: NULL does nothing (reuse after removal and a removal of another kind are outside the contract).
    func testRemovingNullDoesNothing() {
        ntk_notification_listener_remove(nil)
        settleMain()
    }

    // MARK: - Delivered (5.4)

    func testAnInteractionReachesEveryListenerWithAHandleOfItsOwn() {
        installFake()
        let (one, two) = (ClipboardProbe(), ClipboardProbe())
        let first = add(one)
        let second = add(two)
        XCTAssertEqual(one.calls, [], "nothing inside the call")
        settleMain()
        NotificationReceiver.receive(response())
        XCTAssertEqual(one.calls, [bodyClick()])
        XCTAssertEqual(two.calls, [bodyClick()])
        ntk_notification_listener_remove(first)
        NotificationReceiver.receive(response("n2"))
        XCTAssertEqual(one.calls, [bodyClick()], "nothing after the removal, also before the main thread handled it")
        runMainUntil { one.releases.count == 1 }
        XCTAssertEqual(two.calls, [bodyClick(), bodyClick("n2")])
        ntk_notification_listener_remove(second)
        runMainUntil { two.releases.count == 1 }
        XCTAssertEqual(one.releases, [true])
    }

    /// With no listener of the kind, up to 32 wait (the oldest go), and the next listener gets them inside its
    /// insertion, in order.
    func testWhatComesWithNoListenerWaitsForTheNext() {
        installFake()
        for index in 0..<33 {
            NotificationReceiver.receive(response("n\(index)"))
        }
        let probe = ClipboardProbe()
        let listener = add(probe)
        XCTAssertEqual(probe.calls, [], "nothing inside the call")
        settleMain()
        XCTAssertEqual(probe.calls, (1..<33).map { bodyClick("n\($0)") })
        ntk_notification_listener_remove(listener)
        runMainUntil { probe.releases.count == 1 }
    }

    /// 5.4: a settings listener added first takes only the settings requests; the responses that came meanwhile wait
    /// for the first interaction listener, which gets them.
    func testASettingsListenerFirstLeavesTheResponsesForTheInteractionListener() {
        installFake()
        let settings = ClipboardProbe()
        let settingsListener = addSettings(settings)
        settleMain()
        NotificationReceiver.receive(response("early"))
        NotificationReceiver.receive(.openSettings(notificationIdentifier: "s1"))
        NotificationReceiver.receive(.openSettings(notificationIdentifier: nil))
        XCTAssertEqual(settings.calls, ["settings id=s1", "settings id=nil"])
        let interactions = ClipboardProbe()
        let interactionListener = add(interactions)
        settleMain()
        XCTAssertEqual(interactions.calls, [bodyClick("early")])
        XCTAssertEqual(settings.calls, ["settings id=s1", "settings id=nil"])
        ntk_notification_listener_remove(settingsListener)
        ntk_notification_listener_remove(interactionListener)
        runMainUntil { settings.releases.count == 1 && interactions.releases.count == 1 }
    }

    /// 5.4: every listener removed and added again; what came in between reaches the new ones, each of its kind.
    func testAllRemovedAndAddedAgain() {
        installFake()
        let (oldInteractions, oldSettings) = (ClipboardProbe(), ClipboardProbe())
        let firstInteraction = add(oldInteractions)
        let firstSettings = addSettings(oldSettings)
        settleMain()
        ntk_notification_listener_remove(firstInteraction)
        ntk_notification_listener_remove(firstSettings)
        runMainUntil { oldInteractions.releases.count == 1 && oldSettings.releases.count == 1 }
        NotificationReceiver.receive(response("between"))
        NotificationReceiver.receive(.openSettings(notificationIdentifier: "between"))
        let (newInteractions, newSettings) = (ClipboardProbe(), ClipboardProbe())
        let secondSettings = addSettings(newSettings)
        let secondInteraction = add(newInteractions)
        settleMain()
        XCTAssertEqual(newInteractions.calls, [bodyClick("between")])
        XCTAssertEqual(newSettings.calls, ["settings id=between"])
        XCTAssertEqual(oldInteractions.calls, ["release"])
        XCTAssertEqual(oldSettings.calls, ["release"])
        ntk_notification_listener_remove(secondSettings)
        ntk_notification_listener_remove(secondInteraction)
        runMainUntil { newInteractions.releases.count == 1 && newSettings.releases.count == 1 }
    }

    /// AP-21: inside the callback of a held event, the only listener removes itself and adds another; the rest reaches
    /// the new one.
    func testReplacingTheListenerInsideAHeldEventsCallback() {
        installFake()
        for index in 0..<3 {
            NotificationReceiver.receive(response("n\(index)"))
        }
        let (first, next) = (ClipboardProbe(), ClipboardProbe())
        let firstOut = out()
        let nextOut = out()
        let addresses = (UInt(bitPattern: firstOut), UInt(bitPattern: nextOut), UInt(bitPattern: next.userData))
        first.onCall = { _ in
            MainActor.assumeIsolated {
                guard let firstOut = UnsafeMutablePointer<OpaquePointer?>(bitPattern: addresses.0), firstOut.pointee != nil else { return }
                ntk_notification_listener_remove(firstOut.pointee)
                firstOut.pointee = nil
                _ = ntk_notification_add_interaction_listener(probeNotificationInteraction, UnsafeMutableRawPointer(bitPattern: addresses.2),
                                                              probeRelease, UnsafeMutablePointer(bitPattern: addresses.1))
            }
        }
        XCTAssertEqual(ntk_notification_add_interaction_listener(probeNotificationInteraction, first.userData, probeRelease, firstOut),
                       notificationNone)
        runMainUntil { next.calls.count == 2 }
        XCTAssertEqual(first.calls.filter { $0 != "release" }, [bodyClick("n0")])
        XCTAssertEqual(next.calls, [bodyClick("n1"), bodyClick("n2")])
        ntk_notification_listener_remove(nextOut.pointee)
        runMainUntil { next.releases.count == 1 && first.releases.count == 1 }
    }

    /// AP-21: a listener removed by another inside the same delivery gets nothing more; one added there gets the next.
    func testRemovingAndAddingWhileDelivering() {
        installFake()
        let (first, second, third) = (ClipboardProbe(), ClipboardProbe(), ClipboardProbe())
        let firstListener = add(first)
        let secondListener = add(second)
        settleMain()
        let thirdOut = out()
        thirdOut.pointee = nil
        let addresses = (UInt(bitPattern: secondListener), UInt(bitPattern: thirdOut), UInt(bitPattern: third.userData))
        first.onCall = { line in
            guard line == bodyClickLine("d1") else { return }
            MainActor.assumeIsolated {
                ntk_notification_listener_remove(OpaquePointer(bitPattern: addresses.0))
                _ = ntk_notification_add_interaction_listener(probeNotificationInteraction, UnsafeMutableRawPointer(bitPattern: addresses.2),
                                                              probeRelease, UnsafeMutablePointer(bitPattern: addresses.1))
            }
        }
        NotificationReceiver.receive(response("d1"))
        settleMain()
        NotificationReceiver.receive(response("d2"))
        XCTAssertEqual(first.calls, [bodyClick("d1"), bodyClick("d2")])
        XCTAssertEqual(second.calls.filter { $0 != "release" }, [], "removed before its turn in the delivery")
        XCTAssertEqual(third.calls, [bodyClick("d2")])
        ntk_notification_listener_remove(firstListener)
        ntk_notification_listener_remove(thirdOut.pointee)
        runMainUntil { first.releases.count == 1 && second.releases.count == 1 && third.releases.count == 1 }
    }

    /// 5.4: the receiver's handler is added to the hub once for both kinds over the whole process, and never removed.
    func testTheHubIsSubscribedOnce() {
        installFake()
        let (one, two) = (ClipboardProbe(), ClipboardProbe())
        let first = add(one)
        let second = addSettings(two)
        settleMain()
        ntk_notification_listener_remove(first)
        ntk_notification_listener_remove(second)
        runMainUntil { one.releases.count == 1 && two.releases.count == 1 }
        XCTAssertEqual(Self.subscriptions.load(ordering: .relaxed), 1)
    }

    // MARK: - The values (part 2, 6.3)

    func testAnInteractionThroughC() {
        installFake()
        let probe = ClipboardProbe()
        let listener = add(probe)
        settleMain()
        NotificationReceiver.receive(response("n9", action: "reply", text: "", userInfo: ["b": "2", "a": "x/y", "é": "ü"], launch: true))
        NotificationReceiver.receive(response("n10", action: "open"))
        XCTAssertEqual(probe.calls, ["interaction id=n9 action=reply text= json={\"a\":\"x/y\",\"b\":\"2\",\"é\":\"ü\"} launch=1",
                                     "interaction id=n10 action=open text=nil json={} launch=0"],
                       "an empty reply is not NULL; the keys are sorted")
        ntk_notification_listener_remove(listener)
        runMainUntil { probe.releases.count == 1 }
    }

    func testTheReadersOfNothing() {
        let other = Handle.makeString("another type")
        defer { ntk_string_free(other) }
        for handle in [nil, other] {
            XCTAssertEqual(notificationText { ntk_notification_interaction_notification_id(handle, $0) }, "nil")
            XCTAssertEqual(notificationText { ntk_notification_interaction_action_id(handle, $0) }, "nil")
            XCTAssertEqual(notificationText { ntk_notification_interaction_user_text(handle, $0) }, "nil")
            XCTAssertEqual(notificationText { ntk_notification_interaction_user_info_json(handle, $0) }, "nil")
            XCTAssertEqual(ntk_notification_interaction_is_launch(handle), 0)
            XCTAssertEqual(notificationText { ntk_notification_settings_request_notification_id(handle, $0) }, "nil")
        }
        ntk_notification_interaction_free(nil)
        ntk_notification_settings_request_free(nil)
    }

    /// A handle of one event type read as the other reads as nothing.
    func testTheEventHandlesAreNotTakenForEachOther() {
        let interaction = NotificationHandles.makeInteraction(NotificationMapping.interaction(of: responseEvent()))
        let request = NotificationHandles.makeSettingsRequest("n1")
        defer {
            ntk_notification_interaction_free(interaction)
            ntk_notification_settings_request_free(request)
        }
        XCTAssertEqual(notificationText { ntk_notification_settings_request_notification_id(request, $0) }, "n1")
        XCTAssertEqual(notificationText { ntk_notification_settings_request_notification_id(interaction, $0) }, "nil")
        XCTAssertEqual(notificationText { ntk_notification_interaction_notification_id(request, $0) }, "nil")
        XCTAssertEqual(describeInteraction(interaction), "id=n1 action=\(UNNotificationDefaultActionIdentifier) text=nil json={} launch=0")
    }

    // MARK: - The launch response (MP2-17)

    private func launchCompletion(file: StaticString = #filePath, line: UInt = #line) -> String {
        let probe = ClipboardProbe()
        XCTAssertEqual(ntk_notification_get_launch_response_async(probeNotificationLaunch, probe.userData, probeRelease), notificationNone,
                       file: file, line: line)
        XCTAssertEqual(probe.calls, [], "nothing inside the call", file: file, line: line)
        runMainUntil({ probe.releases.count == 1 }, file: file, line: line)
        XCTAssertEqual(probe.calls.count, 2, file: file, line: line)
        return probe.calls.first ?? "none"
    }

    func testNoLaunchResponseIsNull() {
        installFake()
        XCTAssertEqual(launchCompletion(), "launch error=0 system=0 nil")
    }

    func testALaunchResponse() {
        installFake(launch: responseEvent("cold", launch: true))
        XCTAssertEqual(launchCompletion(), "launch error=0 system=0 id=cold action=\(UNNotificationDefaultActionIdentifier) text=nil json={} launch=1")
    }

    func testALaunchResponseFailure() {
        installFake(launchFailure: NotificationDomainError.delegateNotInstalled)
        XCTAssertEqual(launchCompletion(), "launch error=\(NTK_NOTIFICATION_ERROR_NOT_INITIALIZED) system=0 nil")
    }

    /// "None for now" can become a response before the app is first active; once there, it stays.
    func testTheLaunchResponseCanAppearLaterAndThenStays() {
        let responses = LaunchResponses([nil, responseEvent("late", launch: true)])
        installFake(launches: responses)
        XCTAssertEqual(launchCompletion(), "launch error=0 system=0 nil")
        XCTAssertTrue(launchCompletion().contains("id=late"))
        XCTAssertTrue(launchCompletion().contains("id=late"))
        XCTAssertEqual(responses.calls, 3)
    }
}

/// `bodyClick` outside the test object, for the callbacks' hooks.
func bodyClickLine(_ identifier: String) -> String {
    "interaction id=\(identifier) action=\(UNNotificationDefaultActionIdentifier) text=nil json={} launch=0"
}
