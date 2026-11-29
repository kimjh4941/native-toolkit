//
//  NotificationCategoryQueue.swift
//  MacLibrary
//

import Foundation
import os
import Synchronization
import UserNotifications

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationCategoryQueue")
private let centerLogger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ProvidedNotificationCategoryCenter")

/// Where the queue reads and writes the categories: the notification center, or a stand-in in
/// tests.
protocol NotificationCategoryCenter: Sendable {
    func categories() async -> Set<UNNotificationCategory>
    func setCategories(_ categories: Set<UNNotificationCategory>)
}

/// The notification center returned by a provider, read only when an operation runs (SW-25).
struct ProvidedNotificationCategoryCenter: NotificationCategoryCenter {
    let provider: @Sendable () -> UNUserNotificationCenter

    func categories() async -> Set<UNNotificationCategory> {
        centerLogger.debug("[categories]")
        return await provider().notificationCategories()
    }

    func setCategories(_ categories: Set<UNNotificationCategory>) {
        centerLogger.debug("[setCategories] count: \(categories.count, privacy: .public)")
        provider().setNotificationCategories(categories)
    }
}

/// One change of the categories.
enum NotificationCategoryChange: Sendable {
    case register(NotificationCategory)
    case remove(identifier: String)

    var logName: String {
        switch self {
        case .register(let category): return "register(actions: \(category.actions.count))"
        case .remove: return "remove"
        }
    }
}

/// Changes the categories one at a time, in the order the changes were queued (SW-22; the iOS
/// library's queue): each change reads the current categories of the center, changes only its own
/// category, writes the set back, and reads it again before its completion. So the categories of
/// the host and of an earlier run stay, and two changes made at once do not undo each other (an
/// actor's re-entrance wrote back an old set on iOS).
///
/// `Sendable` without `@unchecked`: the pending changes are behind a `Mutex`.
final class NotificationCategoryQueue: Sendable {

    private struct Request: Sendable {
        let change: NotificationCategoryChange
        let completion: @Sendable () -> Void
    }

    private struct State {
        var pending: [Request] = []
        var isDraining = false
    }

    private let state = Mutex(State())
    private let center: any NotificationCategoryCenter

    init(center: any NotificationCategoryCenter) {
        logger.debug("[init] center: \(String(describing: type(of: center)), privacy: .public)")
        self.center = center
    }

    /// Queues `change`; `completion` runs once it was written and read back (on a task, not the
    /// main thread).
    func enqueue(_ change: NotificationCategoryChange, completion: @escaping @Sendable () -> Void) {
        logger.debug("[enqueue] change: \(change.logName, privacy: .public)")
        let request = Request(change: change, completion: completion)
        let startsDrain = state.withLock { state -> Bool in
            state.pending.append(request)
            guard !state.isDraining else { return false }
            state.isDraining = true
            return true
        }
        guard startsDrain else { return }
        Task { await self.drain() }
    }

    private func drain() async {
        logger.debug("[drain]")
        while let request = takeNext() {
            await apply(request.change)
            request.completion()
        }
    }

    private func takeNext() -> Request? {
        state.withLock { state -> Request? in
            guard !state.pending.isEmpty else {
                state.isDraining = false
                return nil
            }
            return state.pending.removeFirst()
        }
    }

    private func apply(_ change: NotificationCategoryChange) async {
        logger.debug("[apply] change: \(change.logName, privacy: .public)")
        var categories = await center.categories()
        let identifier: String
        let written: UNNotificationCategory?
        switch change {
        case .register(let category):
            identifier = category.id
            let unCategory = Self.makeUNCategory(from: category)
            written = unCategory
            // Replaces a registered category with the same identifier (a set compares the whole
            // category, not the identifier).
            categories = categories.filter { $0.identifier != identifier }
            categories.insert(unCategory)
        case .remove(let removed):
            identifier = removed
            written = nil
            categories = categories.filter { $0.identifier != identifier }
        }
        center.setCategories(categories)
        let readBack = await center.categories()
        if Self.isReadBack(written, identifier: identifier, in: readBack) {
            logger.debug("[apply] applied: \(change.logName, privacy: .public)")
        } else {
            // The completion still follows the write-back.
            logger.error("[apply] the change is not read back yet: \(change.logName, privacy: .public)")
        }
    }

    static func isReadBack(_ written: UNNotificationCategory?, identifier: String, in readBack: Set<UNNotificationCategory>) -> Bool {
        logger.debug("[isReadBack] written: \(written != nil, privacy: .public), readBack: \(readBack.count, privacy: .public)")
        guard let written else {
            return !readBack.contains { $0.identifier == identifier }
        }
        let actionIdentifiers = written.actions.map(\.identifier)
        return readBack.contains { read in
            read.identifier == identifier && read.actions.map(\.identifier) == actionIdentifiers
        }
    }

    /// The system category of a domain category (moved from the repository).
    static func makeUNCategory(from category: NotificationCategory) -> UNNotificationCategory {
        logger.debug("[makeUNCategory] actions: \(category.actions.count, privacy: .public)")
        let actions: [UNNotificationAction] = category.actions.map { action in
            if action.isTextInput {
                return UNTextInputNotificationAction(
                    identifier: action.id,
                    title: action.title,
                    options: action.isForeground ? [.foreground] : [],
                    textInputButtonTitle: action.title,
                    textInputPlaceholder: action.textInputPlaceholder ?? ""
                )
            } else {
                return UNNotificationAction(
                    identifier: action.id,
                    title: action.title,
                    options: action.isForeground ? [.foreground] : []
                )
            }
        }
        return UNNotificationCategory(identifier: category.id, actions: actions, intentIdentifiers: [], options: [])
    }
}

