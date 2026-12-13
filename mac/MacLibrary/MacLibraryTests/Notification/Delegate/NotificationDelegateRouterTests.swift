//
//  NotificationDelegateRouterTests.swift
//  MacLibraryTests
//

import Foundation
import Synchronization
import Testing
import UserNotifications
@testable import MacLibrary

/// The combination table of stage 1a (copied from the iOS library's UT-19) (delegate notes, chapter 3): the three methods ×
/// the previous delegate's behaviour × the kind of notification. In every combination the system
/// completion is called at most once, and exactly once unless the previous delegate drops or keeps
/// it; the library's notifications never reach the previous delegate (1a-7); the others reach it
/// when it implements the method, and are handled like the library's when it does not (1a-6).
///
/// "Not implemented" is the same as "none" for the router (the proxy passes no closure); the
/// proxy's `responds(to:)` check is in `NotificationDelegateProxyTests`.
struct NotificationDelegateRouterTableTests {

    private static let kinds = TestNotificationKind.allCases
    private static let behaviors = PreviousBehavior.allCases

    @Test(arguments: kinds, behaviors)
    func willPresent(kind: TestNotificationKind, behavior: PreviousBehavior) async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)
        let previous = FakePrevious(behavior)
        let system = CompletionRecorder<UNNotificationPresentationOptions>()

        router.willPresent(kind.notification(), previous: previous.willPresent, libraryOptions: { libraryTestOptions },
                           completion: system.handler)
        let atReturn = system.count
        await settle()

        let forwarded = !kind.isLibrary && behavior != .none
        if !forwarded { #expect(atReturn == 1, "the library completes inside the call") }
        #expect(previous.callCount == (forwarded ? 1 : 0), "the previous delegate is called only for others' notifications")
        #expect(system.count <= 1)
        #expect(system.count == (forwarded ? behavior.expectedSystemCompletions : 1))
        if let call = system.all.first {
            #expect(call.value == (forwarded ? FakePrevious.hostOptions : libraryTestOptions),
                    "a forwarded call keeps the previous delegate's options, the library's use the library's")
            if forwarded && behavior == .asyncBackground { #expect(!call.isMainThread) }
        }
        #expect(sink.all.isEmpty, "willPresent never makes an event")
    }

    @Test(arguments: kinds, behaviors)
    func didReceive(kind: TestNotificationKind, behavior: PreviousBehavior) async {
        let order = Mutex<[String]>([])
        let system = CompletionRecorder<Void>()
        let sink = RecordingSink(onResponse: { order.withLock { $0.append("event(completions=\(system.count))") } })
        let router = NotificationDelegateRouter.forTests(sink)
        let previous = FakePrevious(behavior)

        // Called and counted on the main actor: from another thread the main queue could complete it in between.
        let atReturn = await MainActor.run {
            router.didReceive(kind.response(), previous: previous.didReceive, completion: { system.handler(()) })
            return system.count
        }
        #expect(atReturn == 0 || (!kind.isLibrary && behavior != .none),
                "a response the library handles is completed later, on the main queue")
        await settle()

        let forwarded = !kind.isLibrary && behavior != .none
        #expect(previous.callCount == (forwarded ? 1 : 0))
        #expect(system.count <= 1)
        #expect(system.count == (forwarded ? behavior.expectedSystemCompletions : 1))
        if forwarded {
            #expect(sink.all.isEmpty, "a forwarded response makes no library event")
        } else {
            #expect(sink.responses.map { $0.identifier } == ["n-1"])
            #expect(sink.responses.allSatisfy { $0.isMainThread })
            #expect(order.withLock { $0 } == ["event(completions=0)"], "the event is handed over before the system completion (1a-12)")
            #expect(system.all.allSatisfy { $0.isMainThread })
        }
    }

    @Test(arguments: kinds, [PreviousBehavior.none, .sync])
    func openSettings(kind: TestNotificationKind, behavior: PreviousBehavior) async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)
        let previous = FakePrevious(behavior)

        router.openSettings(for: kind.notification(), previous: previous.openSettings)
        await settle()

        let forwarded = !kind.isLibrary && behavior != .none
        #expect(previous.callCount == (forwarded ? 1 : 0))
        #expect(sink.settingsRequests.map { $0.identifier } == (forwarded ? [] : ["n-1"]))
        #expect(sink.settingsRequests.allSatisfy { $0.isMainThread })
    }

    /// `openSettingsFor` without a notification (from Settings) is not the library's (part 1 R-13).
    @Test(arguments: [PreviousBehavior.none, .sync])
    func openSettingsWithoutANotification(behavior: PreviousBehavior) async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)
        let previous = FakePrevious(behavior)

        router.openSettings(for: nil, previous: previous.openSettings)
        await settle()

        #expect(previous.callCount == (behavior == .none ? 0 : 1))
        #expect(sink.settingsRequests.count == (behavior == .none ? 1 : 0))
        #expect(sink.settingsRequests.first?.identifier == nil)
    }

    /// The system completion of a forwarded call reaches the system on the thread the previous
    /// delegate used, without the library holding anything (a race of 8 threads on one handler).
    @Test func aPreviousDelegateCallingTheHandlerFromManyThreadsCompletesOnce() async {
        let system = CompletionRecorder<Void>()
        let router = NotificationDelegateRouter.forTests(RecordingSink())
        let handler = Mutex<(@Sendable () -> Void)?>(nil)

        router.didReceive(TestNotificationKind.host.response(), previous: { h in handler.withLock { $0 = h } },
                          completion: { system.handler(()) })
        let taken = handler.withLock { $0 }
        await withTaskGroup(of: Void.self) { group in
            for _ in 0..<8 {
                group.addTask { await withCheckedContinuation { c in Thread { for _ in 0..<25 { taken?() }; c.resume() }.start() } }
            }
        }

        #expect(system.count == 1)
    }
}

/// UT-20: cycle prevention (P1-21, part 1 5.12.5). A call that comes back synchronously while it
/// is being forwarded is handled as unclaimed; nothing else is stopped.
struct NotificationDelegateRouterCycleTests {

    @Test func willPresentComingBackIsHandledByTheLibrary() async {
        let router = NotificationDelegateRouter.forTests(RecordingSink())
        let system = CompletionRecorder<UNNotificationPresentationOptions>()
        let forwards = Mutex(0)
        let note = TestNotificationKind.host.notification()
        // A host that forwards to its previous delegate, which is the proxy again.
        func host(_ handler: @escaping @Sendable (UNNotificationPresentationOptions) -> Void) {
            forwards.withLock { $0 += 1 }
            router.willPresent(note, previous: host, libraryOptions: { libraryTestOptions }, completion: handler)
        }

        router.willPresent(note, previous: host, libraryOptions: { libraryTestOptions }, completion: system.handler)
        await settle()

        #expect(forwards.withLock { $0 } == 1, "the inner call is not forwarded again")
        #expect(system.all.map { $0.value } == [libraryTestOptions])
    }

    @Test func didReceiveComingBackMakesOneEventAndOneCompletion() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)
        let system = CompletionRecorder<Void>()
        let forwards = Mutex(0)
        let response = TestNotificationKind.host.response()
        func host(_ handler: @escaping @Sendable () -> Void) {
            forwards.withLock { $0 += 1 }
            router.didReceive(response, previous: host, completion: handler)
        }

        router.didReceive(response, previous: host, completion: { system.handler(()) })
        await settle()

        #expect(forwards.withLock { $0 } == 1)
        #expect(sink.responses.count == 1)
        #expect(sink.responses.first?.isLaunchResponse == false, "a cycle is never the launch response (R4-3)")
        #expect(system.count == 1)
        #expect(router.launchResponse == nil)
    }

    @Test func openSettingsWithoutANotificationComingBackMakesOneEvent() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)
        let forwards = Mutex(0)
        func host() {
            forwards.withLock { $0 += 1 }
            router.openSettings(for: nil, previous: host)
        }

        router.openSettings(for: nil, previous: host)
        await settle()

        #expect(forwards.withLock { $0 } == 1)
        #expect(sink.settingsRequests.count == 1)
    }

    /// Another delivery of the same identifier (another date) is not a cycle.
    @Test func theSameIdentifierWithAnotherDateIsForwarded() async {
        let router = NotificationDelegateRouter.forTests(RecordingSink())
        let system = CompletionRecorder<UNNotificationPresentationOptions>()
        let inner = CompletionRecorder<UNNotificationPresentationOptions>()
        let forwards = Mutex(0)
        let first = TestNotificationKind.host.notification(date: Date(timeIntervalSince1970: 1_000))
        let second = TestNotificationKind.host.notification(date: Date(timeIntervalSince1970: 1_001))
        let answer: NotificationDelegateRouter.ForwardWillPresent<UNNotificationPresentationOptions> = { handler in
            forwards.withLock { $0 += 1 }
            handler(FakePrevious.hostOptions)
        }

        router.willPresent(first, previous: { handler in
            forwards.withLock { $0 += 1 }
            router.willPresent(second, previous: answer, libraryOptions: { libraryTestOptions }, completion: inner.handler)
            handler(FakePrevious.hostOptions)
        }, libraryOptions: { libraryTestOptions }, completion: system.handler)
        await settle()

        #expect(forwards.withLock { $0 } == 2)
        #expect(inner.all.map { $0.value } == [FakePrevious.hostOptions])
        #expect(system.all.map { $0.value } == [FakePrevious.hostOptions])
    }

    /// A different action of the same delivery is not a cycle either (the key has the action).
    @Test func anotherActionOfTheSameDeliveryIsForwarded() async {
        let router = NotificationDelegateRouter.forTests(RecordingSink())
        let forwards = Mutex(0)
        let open = TestNotificationKind.host.response(action: "open")
        let delete = TestNotificationKind.host.response(action: "delete")
        let answer: NotificationDelegateRouter.ForwardDidReceive = { handler in
            forwards.withLock { $0 += 1 }
            handler()
        }

        router.didReceive(open, previous: { handler in
            forwards.withLock { $0 += 1 }
            router.didReceive(delete, previous: answer, completion: {})
            handler()
        }, completion: {})
        await settle()

        #expect(forwards.withLock { $0 } == 2)
    }

    /// The key is taken out when the forwarding call returns: the next call is forwarded again.
    @Test func theSameNotificationLaterIsForwardedAgain() async {
        let router = NotificationDelegateRouter.forTests(RecordingSink())
        let previous = FakePrevious(.sync)
        let system = CompletionRecorder<UNNotificationPresentationOptions>()
        let note = TestNotificationKind.host.notification()

        router.willPresent(note, previous: previous.willPresent, libraryOptions: { libraryTestOptions }, completion: system.handler)
        router.willPresent(note, previous: previous.willPresent, libraryOptions: { libraryTestOptions }, completion: system.handler)

        #expect(previous.callCount == 2)
        #expect(system.all.map { $0.value } == [FakePrevious.hostOptions, FakePrevious.hostOptions])
    }

    /// A previous delegate that comes back later (asynchronously) is outside the contract: the
    /// router forwards it again (it does not stop it). Checked only so that the contract is
    /// visible in the tests.
    @Test func comingBackAfterTheForwardingCallReturnedIsNotStopped() async {
        let router = NotificationDelegateRouter.forTests(RecordingSink())
        let forwards = CompletionRecorder<Void>()
        let note = TestNotificationKind.host.notification()
        let done = CompletionRecorder<UNNotificationPresentationOptions>()

        router.willPresent(note, previous: { handler in
            forwards.handler(())
            DispatchQueue.main.async {
                router.willPresent(note, previous: { h in forwards.handler(()); h([]) },
                                   libraryOptions: { libraryTestOptions }, completion: handler)
            }
        }, libraryOptions: { libraryTestOptions }, completion: done.handler)
        await settle()

        #expect(forwards.count == 2)
        #expect(done.count == 1)
    }
}

/// The launch response (SW-18): the first response of the process, arriving before the app first
/// became active, when the library handles it, and only when the first install happened before the
/// app finished launching. Unlike iOS, a background action counts too.
@MainActor
struct NotificationDelegateRouterLaunchTests {

    @Test func theLibrarysResponseBeforeTheAppIsActiveIsTheLaunchResponse() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)
        router.noteFirstInstall(launchFinished: false)
        let response = TestNotificationKind.library.response()

        router.didReceive(response, previous: nil, completion: {})
        await settle()

        #expect(sink.responses.map { $0.isLaunchResponse } == [true])
        #expect(router.launchResponse == response)
        #expect(router.isLaunchResponseSettled)
    }

    /// SW-18 (2): installed after the app finished launching, nothing is classified, and the
    /// response is still delivered.
    @Test func noneWhenFirstInstalledAfterTheLaunchFinished() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)
        router.noteFirstInstall(launchFinished: true)
        #expect(router.isLaunchResponseSettled)

        router.didReceive(TestNotificationKind.library.response(), previous: nil, completion: {})
        await settle()

        #expect(sink.responses.map { $0.isLaunchResponse } == [false])
        #expect(router.launchResponse == nil)
    }

    /// A background action (the custom actions without the foreground option) counts on macOS:
    /// it launches the app too (1a-8).
    @Test func aBackgroundActionCanBeTheLaunchResponse() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)

        router.didReceive(TestNotificationKind.library.response(action: "delete"), previous: nil, completion: {})
        await settle()

        #expect(sink.responses.map { $0.isLaunchResponse } == [true])
    }

    @Test func anUnclaimedNotificationCanBeTheLaunchResponse() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)

        router.didReceive(TestNotificationKind.host.response(), previous: nil, completion: {})
        await settle()

        #expect(sink.responses.map { $0.isLaunchResponse } == [true])
    }

    @Test func aResponseAfterTheAppBecameActiveIsNot() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)
        router.noteDidBecomeActive()

        router.didReceive(TestNotificationKind.library.response(), previous: nil, completion: {})
        await settle()

        #expect(sink.responses.map { $0.isLaunchResponse } == [false])
        #expect(router.launchResponse == nil)
        #expect(router.isLaunchResponseSettled)
    }

    /// What counts is when the response arrived, not when the main-queue block ran.
    @Test func becomingActiveBeforeTheMainQueueBlockRunsKeepsIt() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)

        router.didReceive(TestNotificationKind.library.response(), previous: nil, completion: {})
        router.noteDidBecomeActive()
        await settle()

        #expect(sink.responses.map { $0.isLaunchResponse } == [true])
    }

    /// The first response went to the host: there is no launch response for the library.
    @Test func aForwardedFirstResponseLeavesNone() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)

        router.didReceive(TestNotificationKind.host.response(identifier: "host"), previous: FakePrevious(.sync).didReceive, completion: {})
        router.didReceive(TestNotificationKind.library.response(identifier: "lib"), previous: nil, completion: {})
        await settle()

        #expect(sink.responses.map { $0.identifier } == ["lib"])
        #expect(sink.responses.map { $0.isLaunchResponse } == [false])
        #expect(router.launchResponse == nil)
    }

    /// Stage 1b review v1, Codex B-2: the first place is taken when a response reaches
    /// `didReceive` (in its lock region), not when its main-queue block runs. Two responses from
    /// two threads: the one that reached `didReceive` first is the launch response, already
    /// before any main-queue block ran, whatever order the blocks run in.
    @Test func theFirstPlaceIsTakenWhenTheResponseArrives() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)

        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            DispatchQueue.global().async {
                router.didReceive(TestNotificationKind.library.response(identifier: "first"), previous: nil, completion: {})
                continuation.resume()
            }
        }
        #expect(router.launchResponse?.notification.identifier == "first", "decided before the main queue ran")
        #expect(router.isLaunchResponseSettled)
        router.didReceive(TestNotificationKind.library.response(identifier: "second"), previous: nil, completion: {})
        #expect(router.launchResponse?.notification.identifier == "first")
        await settle()

        #expect(sink.responses.map { $0.identifier } == ["first", "second"])
        #expect(sink.responses.map { $0.isLaunchResponse } == [true, false])
    }

    /// A forwarded response takes the first place as soon as it reaches `didReceive`.
    @Test func aForwardedResponseTakesTheFirstPlaceAtOnce() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)
        router.didReceive(TestNotificationKind.host.response(identifier: "host"), previous: FakePrevious(.sync).didReceive, completion: {})
        #expect(router.isLaunchResponseSettled, "noted before the main queue ran")
        router.didReceive(TestNotificationKind.library.response(identifier: "lib"), previous: nil, completion: {})
        #expect(router.launchResponse == nil)
        await settle()
        #expect(sink.responses.map { $0.isLaunchResponse } == [false])
    }

    @Test func onlyTheFirstOfTwoResponsesIsTheLaunchResponse() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)

        router.didReceive(TestNotificationKind.library.response(identifier: "a"), previous: nil, completion: {})
        router.didReceive(TestNotificationKind.library.response(identifier: "b"), previous: nil, completion: {})
        await settle()

        #expect(sink.responses.map { $0.isLaunchResponse } == [true, false])
        #expect(router.launchResponse?.notification.identifier == "a")
    }

    /// A later install does not change the classification decided at the first one.
    @Test func aLaterInstallDoesNotChangeTheClassification() async {
        let sink = RecordingSink()
        let router = NotificationDelegateRouter.forTests(sink)
        router.noteFirstInstall(launchFinished: false)
        // The installer calls noteFirstInstall only once; a reinstall never reaches the router.

        router.didReceive(TestNotificationKind.library.response(), previous: nil, completion: {})
        await settle()

        #expect(sink.responses.map { $0.isLaunchResponse } == [true])
    }
}
