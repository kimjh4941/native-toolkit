//
//  NotificationDelegateRouter.swift
//  MacLibrary
//

import Foundation
import os
import Synchronization

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationDelegateRouter")

// MARK: - Values the proxy builds

/// One notification as the router sees it: what tells the library's notifications from the
/// others (part 1, 5.12.2) and what makes the key of a cycle (5.12.5). The proxy builds it from
/// `UNNotification` inside the delegate method, so no `UNNotification` crosses threads.
struct NotificationDelegateNotification: Sendable, Equatable {
    /// `request.identifier`.
    let identifier: String
    /// `date` (two deliveries of one identifier differ here).
    let date: Date
    /// Whether `request.trigger` is a `UNPushNotificationTrigger`.
    let isPush: Bool
    /// Whether `request.content.userInfo` carries ``NotificationMarker/key``.
    let hasMarker: Bool

    /// Part 1, 5.12.2: a push is never the library's (even with the marker); otherwise the marker
    /// decides. A notification without the marker (the host's, or a 1.x one) is not the library's.
    var isLibraryNotification: Bool {
        !isPush && hasMarker
    }
}

/// One `didReceive` response as the router sees it.
struct NotificationDelegateResponse: Sendable, Equatable {
    /// The notification the user responded to.
    let notification: NotificationDelegateNotification
    /// `actionIdentifier`.
    let actionIdentifier: String
    /// The reply of a text input action (`UNTextInputNotificationResponse.userText`); `nil` for
    /// any other response. A secret value: never logged.
    let userText: String?
    /// The string values of `notification.request.content.userInfo`, without the library's marker
    /// (SW-20). The values are the user's content: never logged (only the key count).
    let userInfo: [String: String]
    /// How many userInfo entries were left out because the key or the value is not a string.
    let droppedUserInfoCount: Int
}

/// Where the router hands what the library handles. The library's implementation is
/// `MacNotificationManager`'s event sink; tests pass their own.
protocol NotificationDelegateEventSink: Sendable {
    /// A `didReceive` response the library handles, inside the main-queue block that then calls
    /// the system completion.
    @MainActor func deliver(response: NotificationDelegateResponse, isLaunchResponse: Bool)

    /// An `openSettingsFor` request the library handles (`notificationIdentifier` is `nil` when
    /// the request came without a notification). Main queue.
    @MainActor func deliver(settingsRequestFor notificationIdentifier: String?)
}

// MARK: - Router

/// Decides, for each delegate call, whether the library or the previous delegate handles it,
/// and carries it out: part 1, 5.12.2 (which notifications are the library's), 5.12.3
/// (forwarding), 5.12.4 (each system completion through ``CompletionOnce``), 5.12.5 (cycles) and
/// the launch response (SW-18). The iOS library's router, without its foreground narrowing (on
/// macOS a background action also launches the app; SW-18).
///
/// The router never sees a UserNotifications type (it does not import the framework): the proxy
/// passes small values and, when the previous delegate implements the method, a closure that
/// calls it. The presentation options of `willPresent` are a generic `Options` the router only
/// passes through.
///
/// ## The launch response (SW-18)
/// When the library's delegate is first installed before the app finished launching
/// (`NSRunningApplication.isFinishedLaunching` is false: in `main` or by
/// `applicationWillFinishLaunching`), the launch response is the first response of the process
/// (forwarded ones count), when it arrived before the app first became active, the library
/// handles it, and it is not a cycle. When it was first installed later, no response is ever the
/// launch response; the responses are still delivered.
///
/// ## Threading
/// Every method may be called on any thread (the system documents none). The state is behind
/// one `Mutex`; the previous delegate, the system completion and the sink are never called while
/// it is held. What the library handles from `didReceive` and `openSettingsFor` is queued on the
/// main queue; `willPresent` completes at once.
///
/// `Sendable` without `@unchecked`: the sink is `Sendable` and the state is a `Mutex`.
final class NotificationDelegateRouter: Sendable {
    /// Calls the previous delegate's `willPresent` with `handler` as its completion.
    typealias ForwardWillPresent<Options: Sendable> = (_ handler: @escaping @Sendable (Options) -> Void) -> Void
    /// Calls the previous delegate's `didReceive` with `handler` as its completion.
    typealias ForwardDidReceive = (_ handler: @escaping @Sendable () -> Void) -> Void
    /// Calls the previous delegate's `openSettingsFor`.
    typealias ForwardOpenSettings = () -> Void

    /// The delegate methods, for cycle keys and the log.
    enum Method: String, Sendable, Hashable {
        case willPresent
        case didReceive
        case openSettings
    }

    /// The key of a call while it is being forwarded (part 1, 5.12.5).
    struct CycleKey: Sendable, Hashable {
        let method: Method
        let identifier: String?
        let date: Date?
        let actionIdentifier: String?
    }

    /// Everything that changes, behind one lock.
    struct State: Sendable {
        /// The calls being forwarded right now.
        var forwarding: Set<CycleKey> = []
        /// Whether responses can be classified as the launch response at all (SW-18): `false` once
        /// the first install happened after the app finished launching.
        var classifies = true
        /// Whether the app has become active in this process.
        var hasBeenActive = false
        /// Whether the first response of the process has been noted (handled or forwarded).
        var hasSeenResponse = false
        /// The launch response, once decided.
        var launchResponse: NotificationDelegateResponse?

        /// Notes `response` in the order the responses reached `didReceive` (in its lock region).
        ///
        /// - Returns: Whether `response` is the launch response.
        mutating func noteResponse(_ response: NotificationDelegateResponse, mayBeLaunchResponse: Bool) -> Bool {
            let seen = hasSeenResponse
            let classifying = classifies
            logger.debug("[State.noteResponse] mayBeLaunchResponse: \(mayBeLaunchResponse, privacy: .public), hasSeenResponse: \(seen, privacy: .public), classifies: \(classifying, privacy: .public)")
            guard !hasSeenResponse else { return false }
            hasSeenResponse = true
            guard classifies, mayBeLaunchResponse else { return false }
            launchResponse = response
            return true
        }
    }

    private enum Start {
        case forward
        case cycle
    }

    private let sink: any NotificationDelegateEventSink
    private let state = Mutex(State())

    init(sink: any NotificationDelegateEventSink) {
        logger.debug("[init] sink: \(String(describing: type(of: sink)), privacy: .public)")
        self.sink = sink
    }

    // MARK: Launch response (SW-18)

    /// The launch response, or `nil` when there is none (yet).
    var launchResponse: NotificationDelegateResponse? {
        let response = state.withLock { $0.launchResponse }
        logger.debug("[launchResponse] present: \(response != nil, privacy: .public)")
        return response
    }

    /// Whether the launch response can no longer change.
    var isLaunchResponseSettled: Bool {
        let settled = state.withLock { !$0.classifies || $0.hasBeenActive || $0.hasSeenResponse }
        logger.debug("[isLaunchResponseSettled] settled: \(settled, privacy: .public)")
        return settled
    }

    /// Records the first install of the proxy, and whether the app had finished launching then
    /// (`NSRunningApplication.current.isFinishedLaunching`): when it had, no response is ever the
    /// launch response (SW-18 (2)). A later install changes nothing.
    func noteFirstInstall(launchFinished: Bool) {
        logger.debug("[noteFirstInstall] launchFinished: \(launchFinished, privacy: .public)")
        if launchFinished {
            state.withLock { $0.classifies = false }
            logger.info("[noteFirstInstall] installed after the app finished launching: responses are delivered but none is classified as the launch response")
        }
    }

    /// Records `NSApplication.didBecomeActiveNotification`.
    func noteDidBecomeActive() {
        logger.debug("[noteDidBecomeActive]")
        state.withLock { $0.hasBeenActive = true }
    }

    // MARK: Delegate calls

    /// `userNotificationCenter(_:willPresent:withCompletionHandler:)`.
    func willPresent<Options: Sendable>(
        _ notification: NotificationDelegateNotification,
        previous: ForwardWillPresent<Options>?,
        libraryOptions: () -> Options,
        completion: @escaping @Sendable (Options) -> Void
    ) {
        logger.debug("[willPresent] \(notification.logSummary, privacy: .public), previous: \(previous == nil ? "nil" : "provided", privacy: .public)")
        let once = CompletionOnce(method: Method.willPresent.rawValue, completion)
        if !notification.isLibraryNotification, let previous {
            let key = CycleKey(method: .willPresent, identifier: notification.identifier, date: notification.date, actionIdentifier: nil)
            switch start(key) {
            case .forward:
                defer { end(key) }
                logger.debug("[willPresent] forwarded to the previous delegate")
                previous { options in once.call(options) }
                return
            case .cycle:
                logger.info("[willPresent] came back while being forwarded; handled as unclaimed")
            }
        }
        logger.debug("[willPresent] handled by the library")
        once.call(libraryOptions())
    }

    /// `userNotificationCenter(_:didReceive:withCompletionHandler:)`.
    ///
    /// Whether the response is the first one of the process, whether it came before the app was
    /// active, and so whether it is the launch response, are decided here, in one lock region,
    /// in the order the responses reach this method (stage 1b review v1, Codex B-2: deciding on
    /// the main queue let a later response that was queued first take the first place). When the
    /// library handles the response, the decision is then queued on the main queue, where the
    /// sink receives it and the system completion is called once. A forwarded response is noted
    /// before the forwarding call. The order of the decisions is the order of the lock regions;
    /// the sink receives the responses in the order their main-queue blocks run, which can differ
    /// for two responses arriving at once on two threads (each keeps its own flag; stage 1b
    /// review v2, Claude C-2).
    func didReceive(
        _ response: NotificationDelegateResponse,
        previous: ForwardDidReceive?,
        completion: @escaping @Sendable () -> Void
    ) {
        logger.debug("[didReceive] \(response.logSummary, privacy: .public), previous: \(previous == nil ? "nil" : "provided", privacy: .public)")
        let once = CompletionOnce<Void>(method: Method.didReceive.rawValue) { _ in completion() }
        if !response.notification.isLibraryNotification, let previous {
            let key = CycleKey(method: .didReceive, identifier: response.notification.identifier,
                               date: response.notification.date, actionIdentifier: response.actionIdentifier)
            switch start(key) {
            case .forward:
                defer { end(key) }
                logger.debug("[didReceive] forwarded to the previous delegate")
                // Noted before the forwarding call, so that it is noted before anything that
                // comes back during that call. A forwarded response is never the launch response
                // (the host handles it), but it uses up the first place.
                noteForwarded(response)
                previous { once.call(()) }
                return
            case .cycle:
                logger.info("[didReceive] came back while being forwarded; handled as unclaimed")
                let isLaunchResponse = state.withLock { $0.noteResponse(response, mayBeLaunchResponse: false) }
                handle(response, isLaunchResponse: isLaunchResponse, once)
                return
            }
        }
        let isLaunchResponse = state.withLock { state -> Bool in
            let arrivedBeforeActive = !state.hasBeenActive
            return state.noteResponse(response, mayBeLaunchResponse: arrivedBeforeActive)
        }
        handle(response, isLaunchResponse: isLaunchResponse, once)
    }

    /// `userNotificationCenter(_:openSettingsFor:)`.
    func openSettings(for notification: NotificationDelegateNotification?, previous: ForwardOpenSettings?) {
        logger.debug("[openSettings] \(notification?.logSummary ?? "notification: nil", privacy: .public), previous: \(previous == nil ? "nil" : "provided", privacy: .public)")
        // `nil` is not the library's notification.
        if notification?.isLibraryNotification != true, let previous {
            let key = CycleKey(method: .openSettings, identifier: notification?.identifier, date: notification?.date, actionIdentifier: nil)
            switch start(key) {
            case .forward:
                defer { end(key) }
                logger.debug("[openSettings] forwarded to the previous delegate")
                previous()
                return
            case .cycle:
                logger.info("[openSettings] came back while being forwarded; handled as unclaimed")
            }
        }
        let identifier = notification?.identifier
        let sink = self.sink
        DispatchQueue.main.async {
            MainActor.assumeIsolated { sink.deliver(settingsRequestFor: identifier) }
        }
    }

    // MARK: Helpers

    private func start(_ key: CycleKey) -> Start {
        logger.debug("[start] method: \(key.method.rawValue, privacy: .public)")
        return state.withLock { state -> Start in
            state.forwarding.insert(key).inserted ? .forward : .cycle
        }
    }

    private func end(_ key: CycleKey) {
        logger.debug("[end] method: \(key.method.rawValue, privacy: .public)")
        _ = state.withLock { $0.forwarding.remove(key) }
    }

    /// Delivers a handled response, already classified, on the main queue.
    private func handle(_ response: NotificationDelegateResponse, isLaunchResponse: Bool, _ once: CompletionOnce<Void>) {
        logger.debug("[handle] isLaunchResponse: \(isLaunchResponse, privacy: .public)")
        if isLaunchResponse {
            logger.info("[handle] the response is the launch response")
        }
        let sink = self.sink
        DispatchQueue.main.async {
            MainActor.assumeIsolated {
                sink.deliver(response: response, isLaunchResponse: isLaunchResponse)
            }
            once.call(())
        }
    }

    private func noteForwarded(_ response: NotificationDelegateResponse) {
        logger.debug("[noteForwarded]")
        _ = state.withLock { $0.noteResponse(response, mayBeLaunchResponse: false) }
    }
}

// MARK: - Log forms

extension NotificationDelegateNotification {
    /// Flags only (the identifier is the user's value; never the content).
    var logSummary: String {
        "identifierLength: \(identifier.utf8.count), date: \(date.timeIntervalSince1970), isPush: \(isPush), hasMarker: \(hasMarker)"
    }
}

extension NotificationDelegateResponse {
    /// Flags and lengths only: the reply and the userInfo values are secret (SW-24).
    var logSummary: String {
        "\(notification.logSummary), actionIdentifierLength: \(actionIdentifier.utf8.count), "
            + "userTextLength: \(userText?.utf8.count ?? -1), userInfoKeys: \(userInfo.count), droppedUserInfo: \(droppedUserInfoCount)"
    }
}
