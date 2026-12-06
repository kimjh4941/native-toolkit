//
//  NotificationReceiver.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary
import Synchronization
import UserNotifications

/// What the functions of Notification.h do (C ABI design part 2, 5.1, 5.2, 5.4, 6.3): the entry's checks and copies in
/// `NotificationMapping` and the builder's snapshot, the accepted request to the main thread, the manager, the handle
/// and the completion; and the events of the library's one hub, split into the two kinds of C listener. Notification
/// texts, identifiers, replies and userInfo are never logged.
enum NotificationReceiver {
    /// The calls of the manager (OP-22 to OP-37), with the status the pre-check of `show`, `update` and `schedule`
    /// reads (MP2-13). Tests replace them (`use(_:)`), so that what the receiver does is seen without the notification
    /// center (part 2, 12.1).
    struct Operations: Sendable {
        typealias Done<Value> = @MainActor @Sendable (Result<Value, NotificationDomainError>) -> Void

        var authorizationStatus: @MainActor @Sendable (@escaping Done<NotificationAuthorizationStatus>) -> Void
        var requestPermission: @MainActor @Sendable (UInt, @escaping Done<Bool>) -> Void
        var hasPermission: @MainActor @Sendable (@escaping Done<Bool>) -> Void
        var openSettings: @MainActor @Sendable (@escaping Done<Void>) -> Void
        var show: @MainActor @Sendable (NotificationContentValue, NotificationTrigger, @escaping Done<Void>) -> Void
        var update: @MainActor @Sendable (String, NotificationContentValue, NotificationTrigger, @escaping Done<Void>) -> Void
        var schedule: @MainActor @Sendable (NotificationContentValue, NotificationTrigger, @escaping Done<Void>) -> Void
        var cancelScheduled: @MainActor @Sendable (String, @escaping Done<Void>) -> Void
        var cancelAllScheduled: @MainActor @Sendable (@escaping Done<Void>) -> Void
        var getScheduled: @MainActor @Sendable (@escaping Done<[NotificationListEntry]>) -> Void
        var getDelivered: @MainActor @Sendable (@escaping Done<[NotificationListEntry]>) -> Void
        var removeDelivered: @MainActor @Sendable (String, @escaping Done<Void>) -> Void
        var removeAllDelivered: @MainActor @Sendable (@escaping Done<Void>) -> Void
        var registerCategory: @MainActor @Sendable (NotificationCategory, @escaping Done<Void>) -> Void
        var removeCategory: @MainActor @Sendable (String, @escaping Done<Void>) -> Void
        var setBadgeCount: @MainActor @Sendable (Int, @escaping Done<Void>) -> Void

        /// The manager's callback forms (part 2, 8.1). The permission request takes `.applicationModal`, which checks
        /// no foreground (MP2-1). The content is made here, on the main actor, from the copy the entry took.
        static let manager = Operations(
            authorizationStatus: { done in MacNotificationManager.shared.getAuthorizationStatus(completion: done) },
            requestPermission: { raw, done in
                MacNotificationManager.shared.requestPermission(options: UNAuthorizationOptions(rawValue: raw), presenter: .applicationModal,
                                                                completion: done)
            },
            hasPermission: { done in MacNotificationManager.shared.hasPermission(completion: done) },
            openSettings: { done in MacNotificationManager.shared.openNotificationSettings(completion: done) },
            show: { value, trigger, done in MacNotificationManager.shared.show(content: value.makeContent(), trigger: trigger, completion: done) },
            update: { identifier, value, trigger, done in
                MacNotificationManager.shared.update(identifier: identifier, content: value.makeContent(), trigger: trigger, completion: done)
            },
            schedule: { value, trigger, done in
                MacNotificationManager.shared.schedule(content: value.makeContent(), trigger: trigger, completion: done)
            },
            cancelScheduled: { identifier, done in MacNotificationManager.shared.cancelScheduled(identifier: identifier, completion: done) },
            cancelAllScheduled: { done in MacNotificationManager.shared.cancelAllScheduled(completion: done) },
            getScheduled: { done in MacNotificationManager.shared.getScheduled { done($0.map(NotificationMapping.entries(of:))) } },
            getDelivered: { done in MacNotificationManager.shared.getDelivered { done($0.map(NotificationMapping.entries(of:))) } },
            removeDelivered: { identifier, done in MacNotificationManager.shared.removeDelivered(identifier: identifier, completion: done) },
            removeAllDelivered: { done in MacNotificationManager.shared.removeAllDelivered(completion: done) },
            registerCategory: { category, done in MacNotificationManager.shared.registerCategory(category, completion: done) },
            removeCategory: { identifier, done in MacNotificationManager.shared.removeCategory(identifier: identifier, completion: done) },
            setBadgeCount: { count, done in MacNotificationManager.shared.setBadgeCount(count, completion: done) })
    }

    @MainActor private(set) static var operations = Operations.manager

    /// Replaces the calls of the manager (tests).
    @MainActor
    static func use(_ replacement: Operations) {
        CApiLog.notification.debug("[use] operations: provided")
        operations = replacement
    }

    private static let none = ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
    private static let unknown = ntk_notification_error(NTK_NOTIFICATION_ERROR_UNKNOWN)
    private static let systemCode: UInt32 = 0

    /// How a completion of one callback type carries an error, with no value: a handle is NULL and a value 0.
    typealias Failure<Callback> = @MainActor @Sendable (Callback, UnsafeMutableRawPointer?, ntk_notification_error) -> Void

    static let doneFailure: Failure<ntk_notification_done_fn> = { callback, userData, error in callback(userData, error, systemCode) }
    static let boolFailure: Failure<ntk_notification_bool_fn> = { callback, userData, error in callback(userData, error, systemCode, 0) }
    static let statusFailure: Failure<ntk_notification_status_fn> = { callback, userData, error in
        callback(userData, error, systemCode, ntk_notification_authorization_status(NTK_NOTIFICATION_STATUS_NOT_DETERMINED))
    }
    static let listFailure: Failure<ntk_notification_list_fn> = { callback, userData, error in callback(userData, error, systemCode, nil) }
    static let launchFailure: Failure<ntk_notification_launch_fn> = { callback, userData, error in callback(userData, error, systemCode, nil) }

    // MARK: - OP-21

    /// `installDelegate()` of the library's manager, on the main thread only: another thread gets
    /// WRONG_THREAD at once and nothing is installed (part 2, 5.5). The manager is not touched off
    /// the main thread.
    static func install() -> ntk_notification_error {
        CApiLog.notification.debug("[install] main: \(Thread.isMainThread ? "yes" : "no", privacy: .public)")
        VersionCheck.run()
        guard Thread.isMainThread else {
            CApiLog.notification.error("[install] WRONG_THREAD: not on the main thread")
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_WRONG_THREAD)
        }
        let result = MainActor.assumeIsolated { MacNotificationManager.shared.installDelegate() }
        return error(for: result)
    }

    /// The error of Notification.h for each result of `installDelegate()` (part 2, 6.3): NONE when
    /// the library's delegate is in place, NOT_SUPPORTED without an app bundle.
    static func error(for result: NotificationInstallResult) -> ntk_notification_error {
        CApiLog.notification.debug("[error] result: \(String(describing: result), privacy: .public)")
        switch result {
        case .installed:
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
        case .alreadyInstalled:
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
        case .reinstalled:
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_NONE)
        case .unavailable:
            CApiLog.notification.error("[install] NOT_SUPPORTED: the process has no app bundle")
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_NOT_SUPPORTED)
        @unknown default:
            CApiLog.notification.error("[install] UNKNOWN: \(String(describing: result), privacy: .public)")
            return ntk_notification_error(NTK_NOTIFICATION_ERROR_UNKNOWN)
        }
    }

    // MARK: - Accepting

    /// The first check of every function of OP-22 to OP-40 (MP1-7, part 2, 6.3): without an app bundle the call is
    /// NOT_SUPPORTED before anything else is looked at, as `ntk_notification_content_create` is.
    static func hasAppBundle(function: String = #function) -> Bool {
        guard NotificationMapping.processHasAppBundle() else {
            CApiLog.notification.error("[hasAppBundle] \(function, privacy: .public): NOT_SUPPORTED: the process has no app bundle")
            return false
        }
        return true
    }

    /// Steps 2 to 7 of acceptance (part 1, 5.7): no app bundle, a NULL callback and what `input` throws are rejected,
    /// with `release` on this thread. What `input` returns holds no pointer of the caller. No notification operation
    /// can be cancelled, so the CANCELED row of the registry never runs for them.
    private static func accept<Input: Sendable, Callback>(
        _ callback: Callback?, _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
        failure: @escaping Failure<Callback>, function: String = #function,
        input: () throws(EntryError) -> Input,
        start: @escaping @MainActor @Sendable (Input, Registration<Callback>) -> Void
    ) -> ntk_notification_error {
        guard hasAppBundle(function: function) else {
            return Entry.reject(.notSupported, userData: userData, release: release, function: function)
        }
        guard let callback else {
            CApiLog.notification.error("[accept] \(function, privacy: .public): the callback is NULL")
            return Entry.reject(.invalidParameter, userData: userData, release: release, function: function)
        }
        do throws(EntryError) {
            let value = try input()
            return Registry.accept(callback: callback, userData: userData, release: release,
                                   canceled: { callback, userData, _ in failure(callback, userData, unknown) },
                                   start: { start(value, $0) })
        } catch {
            return Entry.reject(error, userData: userData, release: release, function: function)
        }
    }

    /// The content's copy, taken on the calling thread: the caller may change or free the builder once the
    /// function returns (part 1, 1.1).
    private static func content(_ handle: OpaquePointer?) throws(EntryError) -> NotificationContentValue {
        guard let value = NotificationContentBuilders.snapshot(handle) else {
            CApiLog.notification.error("[content] rejected: NULL or not a content")
            throw .invalidParameter
        }
        return value
    }

    @MainActor
    static func finishDone(_ registration: Registration<ntk_notification_done_fn>, _ error: ntk_notification_error,
                           function: String = #function) {
        if error != none {
            CApiLog.notification.error("[finishDone] function: \(function, privacy: .public), error: \(error, privacy: .public)")
        }
        registration.complete { callback, userData, _ in callback(userData, error, systemCode) }
    }

    @MainActor
    static func finishDone(_ registration: Registration<ntk_notification_done_fn>, _ result: Result<Void, NotificationDomainError>,
                           function: String = #function) {
        switch result {
        case .success:
            finishDone(registration, none, function: function)
        case .failure(let failure):
            finishDone(registration, NotificationMapping.error(for: failure), function: function)
        }
    }

    /// The pre-check and the add (part 2, 6.3; MP2-13), on the main thread: the status first; without `authorized` or
    /// `provisional` the library is not called and the completion is PERMISSION_DENIED, so `update` leaves the
    /// notification it would replace. A status that changes right after the check is not caught (best effort).
    @MainActor
    static func add(_ registration: Registration<ntk_notification_done_fn>, function: String = #function,
                    _ operation: @escaping @MainActor @Sendable (Operations, @escaping Operations.Done<Void>) -> Void) {
        CApiLog.notification.debug("[add] function: \(function, privacy: .public), id: \(registration.id, privacy: .public)")
        let calls = operations
        calls.authorizationStatus { result in
            switch result {
            case .failure(let failure):
                finishDone(registration, NotificationMapping.error(for: failure), function: function)
            case .success(let status):
                guard NotificationMapping.allowsAdding(status) else {
                    CApiLog.notification.error("[add] function: \(function, privacy: .public), PERMISSION_DENIED: status \(String(describing: status), privacy: .public)")
                    finishDone(registration, ntk_notification_error(NTK_NOTIFICATION_ERROR_PERMISSION_DENIED), function: function)
                    return
                }
                operation(calls) { finishDone(registration, $0, function: function) }
            }
        }
    }

    // MARK: - OP-22 to OP-25

    @MainActor
    static func finishBool(_ registration: Registration<ntk_notification_bool_fn>, _ result: Result<Bool, NotificationDomainError>,
                           function: String = #function) {
        switch result {
        case .success(let value):
            CApiLog.notification.debug("[finishBool] function: \(function, privacy: .public), id: \(registration.id, privacy: .public), value: \(value, privacy: .public)")
            registration.complete { callback, userData, _ in callback(userData, none, systemCode, value ? 1 : 0) }
        case .failure(let failure):
            let error = NotificationMapping.error(for: failure)
            CApiLog.notification.error("[finishBool] function: \(function, privacy: .public), error: \(error, privacy: .public)")
            registration.complete { callback, userData, _ in boolFailure(callback, userData, error) }
        }
    }

    /// A denial is NONE with 0 (SW-26). The options are checked at the entry; `.applicationModal` checks no foreground
    /// (MP2-1, MP1-12).
    static func requestPermission(_ options: UInt32, _ callback: ntk_notification_bool_fn?, _ userData: UnsafeMutableRawPointer?,
                                  _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[requestPermission] options: \(options, privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: boolFailure, input: { () throws(EntryError) in
            try NotificationMapping.permissionOptions(options).rawValue
        }, start: { raw, registration in
            operations.requestPermission(raw) { finishBool(registration, $0) }
        })
    }

    @MainActor
    static func finishStatus(_ registration: Registration<ntk_notification_status_fn>,
                             _ result: Result<NotificationAuthorizationStatus, NotificationDomainError>) {
        switch result {
        case .success(let status):
            let value = NotificationMapping.status(of: status)
            CApiLog.notification.debug("[finishStatus] id: \(registration.id, privacy: .public), status: \(value, privacy: .public)")
            registration.complete { callback, userData, _ in callback(userData, none, systemCode, value) }
        case .failure(let failure):
            let error = NotificationMapping.error(for: failure)
            CApiLog.notification.error("[finishStatus] id: \(registration.id, privacy: .public), error: \(error, privacy: .public)")
            registration.complete { callback, userData, _ in statusFailure(callback, userData, error) }
        }
    }

    static func authorizationStatus(_ callback: ntk_notification_status_fn?, _ userData: UnsafeMutableRawPointer?,
                                    _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[authorizationStatus] callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: statusFailure, input: { () throws(EntryError) in () }, start: { _, registration in
            operations.authorizationStatus { finishStatus(registration, $0) }
        })
    }

    /// `authorized` or `provisional` is 1 (the library's answer).
    static func hasPermission(_ callback: ntk_notification_bool_fn?, _ userData: UnsafeMutableRawPointer?,
                              _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[hasPermission] callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: boolFailure, input: { () throws(EntryError) in () }, start: { _, registration in
            operations.hasPermission { finishBool(registration, $0) }
        })
    }

    static func openSettings(_ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                             _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[openSettings] callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) in () }, start: { _, registration in
            operations.openSettings { finishDone(registration, $0) }
        })
    }

    // MARK: - OP-26, OP-27, OP-28

    static func show(_ content: OpaquePointer?, _ trigger: UnsafePointer<ntk_notification_trigger>?, _ callback: ntk_notification_done_fn?,
                     _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[show] content: \(content == nil ? "nil" : "provided", privacy: .public), trigger: \(trigger == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) in
            (try Self.content(content), try NotificationMapping.trigger(trigger))
        }, start: { input, registration in
            add(registration) { calls, done in calls.show(input.0, input.1, done) }
        })
    }

    /// The notification of `identifier` is replaced, or added: as on iOS, the content's id is not used. The library's
    /// `update` adds the content under its id, so the receiver gives the content `identifier` as its id (part 2, 6.3;
    /// AP-5, 2026-12-01).
    static func update(_ identifier: UnsafePointer<CChar>?, _ content: OpaquePointer?, _ trigger: UnsafePointer<ntk_notification_trigger>?,
                       _ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                       _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[update] identifier: \(identifier == nil ? "nil" : "provided", privacy: .public), content: \(content == nil ? "nil" : "provided", privacy: .public), trigger: \(trigger == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) in
            let identifier = try NotificationMapping.requiredIdentifier(identifier)
            var value = try Self.content(content)
            value.id = identifier
            return (identifier, value, try NotificationMapping.trigger(trigger))
        }, start: { input, registration in
            add(registration) { calls, done in calls.update(input.0, input.1, input.2, done) }
        })
    }

    /// IMMEDIATE, NULL and zero-filled are refused at the entry (part 2, 6.3; AP-19).
    static func schedule(_ content: OpaquePointer?, _ trigger: UnsafePointer<ntk_notification_trigger>?, _ callback: ntk_notification_done_fn?,
                         _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[schedule] content: \(content == nil ? "nil" : "provided", privacy: .public), trigger: \(trigger == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) in
            (try Self.content(content), try NotificationMapping.scheduledTrigger(trigger))
        }, start: { input, registration in
            add(registration) { calls, done in calls.schedule(input.0, input.1, done) }
        })
    }

    // MARK: - OP-29, OP-30, OP-33, OP-34

    /// The identifier of a removal: NULL is rejected, "" removes nothing and completes with NONE (the library's
    /// removal of an identifier nobody has).
    static func removalIdentifier(_ identifier: UnsafePointer<CChar>?) throws(EntryError) -> String {
        try CApiString.required(identifier)
    }

    static func cancelScheduled(_ identifier: UnsafePointer<CChar>?, _ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                                _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[cancelScheduled] identifier: \(identifier == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) in
            try removalIdentifier(identifier)
        }, start: { identifier, registration in
            operations.cancelScheduled(identifier) { finishDone(registration, $0) }
        })
    }

    static func cancelAllScheduled(_ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                                   _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[cancelAllScheduled] callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) in () }, start: { _, registration in
            operations.cancelAllScheduled { finishDone(registration, $0) }
        })
    }

    static func removeDelivered(_ identifier: UnsafePointer<CChar>?, _ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                                _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[removeDelivered] identifier: \(identifier == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) in
            try removalIdentifier(identifier)
        }, start: { identifier, registration in
            operations.removeDelivered(identifier) { finishDone(registration, $0) }
        })
    }

    static func removeAllDelivered(_ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                                   _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[removeAllDelivered] callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) in () }, start: { _, registration in
            operations.removeAllDelivered { finishDone(registration, $0) }
        })
    }

    // MARK: - OP-31, OP-32

    @MainActor
    static func finishList(_ registration: Registration<ntk_notification_list_fn>, _ result: Result<[NotificationListEntry], NotificationDomainError>,
                           function: String = #function) {
        switch result {
        case .success(let entries):
            CApiLog.notification.debug("[finishList] function: \(function, privacy: .public), id: \(registration.id, privacy: .public), count: \(entries.count, privacy: .public)")
            // The handle is made in the delivery, so that one nobody would receive is not made.
            registration.complete { callback, userData, _ in callback(userData, none, systemCode, NotificationHandles.makeList(entries)) }
        case .failure(let failure):
            let error = NotificationMapping.error(for: failure)
            CApiLog.notification.error("[finishList] function: \(function, privacy: .public), error: \(error, privacy: .public)")
            registration.complete { callback, userData, _ in listFailure(callback, userData, error) }
        }
    }

    static func getScheduled(_ callback: ntk_notification_list_fn?, _ userData: UnsafeMutableRawPointer?,
                             _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[getScheduled] callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: listFailure, input: { () throws(EntryError) in () }, start: { _, registration in
            operations.getScheduled { finishList(registration, $0) }
        })
    }

    static func getDelivered(_ callback: ntk_notification_list_fn?, _ userData: UnsafeMutableRawPointer?,
                             _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[getDelivered] callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: listFailure, input: { () throws(EntryError) in () }, start: { _, registration in
            operations.getDelivered { finishList(registration, $0) }
        })
    }

    // MARK: - OP-35, OP-36, OP-37

    /// The completion comes after the library read the categories back (SW-22). An `invalidCategory` of the
    /// completion is STORAGE_FAILED when it was not read back (MP2-16 (4), MP2-23: `isCategoryNotReadBack`), and
    /// INVALID_PARAMETER for the library's check.
    static func registerCategory(_ category: UnsafePointer<ntk_notification_category>?, _ callback: ntk_notification_done_fn?,
                                 _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[registerCategory] category: \(category == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) in
            try NotificationMapping.category(category)
        }, start: { category, registration in
            operations.registerCategory(category) { finishDone(registration, $0) }
        })
    }

    /// The identifier is a category's id (up to 64 characters). "" removes nothing and completes with NONE without
    /// reaching the library, as on iOS (AP-5, 2026-12-01).
    static func removeCategory(_ identifier: UnsafePointer<CChar>?, _ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                               _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[removeCategory] identifier: \(identifier == nil ? "nil" : "provided", privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) -> String? in
            guard try CApiString.required(identifier).isEmpty else { return try NotificationMapping.categoryIdentifier(identifier) }
            return nil
        }, start: { identifier, registration in
            guard let identifier else {
                finishDone(registration, none)
                return
            }
            operations.removeCategory(identifier) { finishDone(registration, $0) }
        })
    }

    /// A negative count is INVALID_PARAMETER at the entry; 0 removes the badge.
    static func setBadgeCount(_ count: Int32, _ callback: ntk_notification_done_fn?, _ userData: UnsafeMutableRawPointer?,
                              _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[setBadgeCount] count: \(count, privacy: .public), callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: doneFailure, input: { () throws(EntryError) in
            guard count >= 0 else {
                CApiLog.notification.error("[setBadgeCount] rejected: the count is negative")
                throw .invalidParameter
            }
            return Int(count)
        }, start: { count, registration in
            operations.setBadgeCount(count) { finishDone(registration, $0) }
        })
    }

    // MARK: - OP-38 to OP-41: the events

    /// What the events need of the library. Tests replace it (`events`), so that the ledgers and the launch response
    /// are seen without the library's delegate (part 2, 12.1, "通知の受け手").
    struct Events: Sendable {
        /// Read on the calling thread of an entry: the delegate was installed in this process, by C or by Swift
        /// (MP2-22). It does not create the manager.
        var isDelegateInstalled: @Sendable () -> Bool
        /// Adds the receiver's one handler to the library's hub.
        var subscribe: @MainActor @Sendable (@escaping @MainActor @Sendable (NotificationEvent) -> Void) throws -> Void
        var launchResponse: @MainActor @Sendable () throws -> NotificationResponseEvent?

        /// The library's hub. The registration is kept for ever: the receiver's one handler is never removed (5.4).
        static let library = Events(
            isDelegateInstalled: { MacNotificationManager.isDelegateInstalled },
            subscribe: { handler in
                subscription = try MacNotificationManager.shared.events.add(handler)
            },
            launchResponse: { try MacNotificationManager.shared.launchResponse() })

        @MainActor private static var subscription: NotificationEventRegistration?
    }

    static let events = Mutex<Events>(.library)

    private static var currentEvents: Events {
        events.withLock { $0 }
    }

    /// The library's hub mixes the two kinds and keeps up to 32 events for its first handler. The receiver adds its one
    /// handler once, inside the first insertion of a C listener of either kind (5.4, AP-21), and sorts what comes into
    /// these two ledgers. Each keeps up to 32 events of its kind while it has no ACTIVE registration and hands them to
    /// the next one, so the order of the C registrations (a settings listener first, all removed and added again) loses
    /// nothing of the other kind.
    static let interactionLedger: EventLedger<NotificationInteractionValue, ntk_notification_interaction_fn> = EventLedger(
        holdLimit: 32,
        deliver: { callback, userData, value in callback(userData, NotificationHandles.makeInteraction(value)) },
        onFirstInsertion: { subscribeOnce() })

    static let settingsRequestLedger: EventLedger<String?, ntk_notification_settings_request_fn> = EventLedger(
        holdLimit: 32,
        deliver: { callback, userData, identifier in callback(userData, NotificationHandles.makeSettingsRequest(identifier)) },
        onFirstInsertion: { subscribeOnce() })

    /// Whether the receiver's handler is in the library's hub (or was tried).
    @MainActor private static var subscribed = false

    /// Once for both ledgers: the first insertion of either kind adds the handler; the other kind's first insertion
    /// finds it there. The hub hands over what it kept inside `add`, to the two ledgers.
    @MainActor
    private static func subscribeOnce() {
        CApiLog.notification.debug("[subscribeOnce] subscribed: \(subscribed, privacy: .public)")
        guard !subscribed else { return }
        subscribed = true
        do {
            try currentEvents.subscribe { receive($0) }
        } catch {
            CApiLog.notification.error("[subscribeOnce] the library refused the handler: \(NotificationMapping.error(for: error), privacy: .public)")
        }
    }

    /// An event from the library's hub, on the main thread, to the ledger of its kind.
    @MainActor
    static func receive(_ event: NotificationEvent) {
        CApiLog.notification.debug("[receive] event: \(eventKind(event), privacy: .public)")
        switch event {
        case .response(let response):
            interactionLedger.receive(NotificationMapping.interaction(of: response))
        case .openSettings(let notificationIdentifier):
            settingsRequestLedger.receive(notificationIdentifier)
        @unknown default:
            CApiLog.notification.error("[receive] an event this version does not know: dropped")
        }
    }

    private static func eventKind(_ event: NotificationEvent) -> String {
        switch event {
        case .response: return "response"
        case .openSettings: return "openSettings"
        @unknown default: return "unknown"
        }
    }

    /// No app bundle first (MP1-7), then the entry's checks, then NOT_INITIALIZED (MP2-22). The output is NULL on
    /// every path but acceptance.
    private static func addListener<Value, Callback>(_ ledger: EventLedger<Value, Callback>, _ callback: Callback?,
                                                     _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?,
                                                     _ outListener: UnsafeMutablePointer<OpaquePointer?>?,
                                                     function: String = #function) -> ntk_notification_error {
        outListener?.pointee = nil
        guard hasAppBundle(function: function) else {
            return Entry.reject(.notSupported, userData: userData, release: release, function: function)
        }
        guard let callback, let outListener else {
            CApiLog.notification.error("[addListener] \(function, privacy: .public): the callback or the output is NULL")
            return Entry.reject(.invalidParameter, userData: userData, release: release, function: function)
        }
        guard currentEvents.isDelegateInstalled() else {
            CApiLog.notification.error("[addListener] \(function, privacy: .public): NOT_INITIALIZED: the delegate was never installed")
            return Entry.reject(.notInitialized, userData: userData, release: release, function: function)
        }
        return ledger.add(callback: callback, userData: userData, release: release, outListener: outListener)
    }

    static func addInteractionListener(_ callback: ntk_notification_interaction_fn?, _ userData: UnsafeMutableRawPointer?,
                                       _ release: ntk_release_fn?, _ outListener: UnsafeMutablePointer<OpaquePointer?>?) -> ntk_notification_error {
        CApiLog.notification.debug("[addInteractionListener] callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public), outListener: \(outListener == nil ? "nil" : "provided", privacy: .public)")
        return addListener(interactionLedger, callback, userData, release, outListener)
    }

    static func addSettingsRequestListener(_ callback: ntk_notification_settings_request_fn?, _ userData: UnsafeMutableRawPointer?,
                                           _ release: ntk_release_fn?, _ outListener: UnsafeMutablePointer<OpaquePointer?>?) -> ntk_notification_error {
        CApiLog.notification.debug("[addSettingsRequestListener] callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public), outListener: \(outListener == nil ? "nil" : "provided", privacy: .public)")
        return addListener(settingsRequestLedger, callback, userData, release, outListener)
    }

    /// From any thread; does not wait. NULL does nothing; the library's hub keeps the receiver's handler (5.4).
    static func removeListener(_ listener: OpaquePointer?) {
        CApiLog.notification.debug("[removeListener] listener: \(listener == nil ? "nil" : "provided", privacy: .public)")
        Registry.removeListener(listener)
    }

    /// The response is read on the main thread, where `launchResponse()` lives (MP2-17). NULL is "none for now".
    @MainActor
    static func finishLaunchResponse(_ registration: Registration<ntk_notification_launch_fn>,
                                     _ result: Result<NotificationResponseEvent?, any Error>) {
        switch result {
        case .success(let event):
            CApiLog.notification.debug("[finishLaunchResponse] id: \(registration.id, privacy: .public), result: \(event == nil ? "none" : "a response", privacy: .public)")
            let value = event.map(NotificationMapping.interaction(of:))
            registration.complete { callback, userData, _ in callback(userData, none, systemCode, value.map(NotificationHandles.makeInteraction)) }
        case .failure(let failure):
            let error = NotificationMapping.error(for: failure)
            CApiLog.notification.error("[finishLaunchResponse] id: \(registration.id, privacy: .public), error: \(error, privacy: .public)")
            registration.complete { callback, userData, _ in launchFailure(callback, userData, error) }
        }
    }

    /// NOT_INITIALIZED is the entry's return value before the delegate was installed (MP2-22, MP2-17).
    static func launchResponse(_ callback: ntk_notification_launch_fn?, _ userData: UnsafeMutableRawPointer?,
                               _ release: ntk_release_fn?) -> ntk_notification_error {
        CApiLog.notification.debug("[launchResponse] callback: \(callback == nil ? "nil" : "provided", privacy: .public), userData: \(String(describing: userData), privacy: .private), release: \(release == nil ? "nil" : "provided", privacy: .public)")
        return accept(callback, userData, release, failure: launchFailure, input: { () throws(EntryError) in
            guard currentEvents.isDelegateInstalled() else {
                CApiLog.notification.error("[launchResponse] NOT_INITIALIZED: the delegate was never installed")
                throw .notInitialized
            }
        }, start: { _, registration in
            finishLaunchResponse(registration, Result { try currentEvents.launchResponse() })
        })
    }
}
