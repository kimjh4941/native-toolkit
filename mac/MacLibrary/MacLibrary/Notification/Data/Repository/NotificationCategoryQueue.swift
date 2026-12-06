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
/// tests. Both fail with ``NotificationDomainError/unavailableInProcess`` where the center may not
/// be touched.
protocol NotificationCategoryCenter: Sendable {
    func categories() async throws(NotificationDomainError) -> Set<UNNotificationCategory>
    func setCategories(_ categories: Set<UNNotificationCategory>) throws(NotificationDomainError)
}

/// The notification center returned by a provider, read only when an operation runs and only in a
/// process with an app bundle (SW-25; stage 1b C7: the check is made here too, right before the
/// center is taken, so that no path reaches the center without it).
struct ProvidedNotificationCategoryCenter: NotificationCategoryCenter {
    let hasAppBundle: @Sendable () -> Bool
    let provider: @Sendable () -> UNUserNotificationCenter

    init(hasAppBundle: @escaping @Sendable () -> Bool = { NotificationProcess.hasAppBundle() },
         provider: @escaping @Sendable () -> UNUserNotificationCenter) {
        centerLogger.debug("[init] hasAppBundle: provided, provider: provided")
        self.hasAppBundle = hasAppBundle
        self.provider = provider
    }

    func categories() async throws(NotificationDomainError) -> Set<UNNotificationCategory> {
        centerLogger.debug("[categories]")
        return try await center().notificationCategories()
    }

    func setCategories(_ categories: Set<UNNotificationCategory>) throws(NotificationDomainError) {
        centerLogger.debug("[setCategories] count: \(categories.count, privacy: .public)")
        try center().setNotificationCategories(categories)
    }

    private func center() throws(NotificationDomainError) -> UNUserNotificationCenter {
        guard hasAppBundle() else {
            centerLogger.error("[center] the process has no app bundle; the center is not touched")
            throw .unavailableInProcess
        }
        return provider()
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
        let completion: @Sendable (Result<Void, NotificationDomainError>) -> Void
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

    /// Queues `change`; `completion` runs once it was written and read back, or with the center's
    /// failure (on a task, not the main thread).
    func enqueue(_ change: NotificationCategoryChange,
                 completion: @escaping @Sendable (Result<Void, NotificationDomainError>) -> Void) {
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
            let result = await apply(request.change)
            request.completion(result)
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

    private func apply(_ change: NotificationCategoryChange) async -> Result<Void, NotificationDomainError> {
        logger.debug("[apply] change: \(change.logName, privacy: .public)")
        do throws(NotificationDomainError) {
            try await write(change)
            return .success(())
        } catch {
            logger.error("[apply] failed: \(error.logName, privacy: .public)")
            return .failure(error)
        }
    }

    private func write(_ change: NotificationCategoryChange) async throws(NotificationDomainError) {
        logger.debug("[write] change: \(change.logName, privacy: .public)")
        var categories = try await center.categories()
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
        try center.setCategories(categories)
        // Read back until the change shows, a few times (the center may answer with the set it
        // had a moment before). A change that never shows is not reported as applied (stage 1b
        // review v1, Codex B-1).
        for attempt in 1...Self.readBackAttempts {
            let readBack = try await center.categories()
            if Self.isReadBack(written, identifier: identifier, in: readBack) {
                logger.debug("[write] applied: \(change.logName, privacy: .public), attempt: \(attempt, privacy: .public)")
                return
            }
            logger.info("[write] not read back yet: \(change.logName, privacy: .public), attempt: \(attempt, privacy: .public)")
            if attempt < Self.readBackAttempts {
                try? await Task.sleep(nanoseconds: Self.readBackPause)
            }
        }
        logger.error("[write] the change was not read back: \(change.logName, privacy: .public)")
        throw .invalidCategory(reason: NotificationDomainError.notReadBackReason)
    }

    /// The reason of the failure when the change was written but never read back: the category may
    /// still be applied. It tells this failure from a check that failed before anything was
    /// written (stage 1b review v2, Claude B-2). The value is the Domain's
    /// (`NotificationDomainError.notReadBackReason`), which ``NotificationDomainError/isCategoryNotReadBack`` reads.
    static let notReadBackReason = NotificationDomainError.notReadBackReason

    /// How many times a change is read back, and the pause between two reads.
    static let readBackAttempts = 3
    static let readBackPause: UInt64 = 50_000_000

    /// Whether `readBack` shows the change applied. A registration (`written`): a category with
    /// `identifier` that equals `written` in every value the library sets (``signature(of:)``),
    /// so a replacement that keeps the identifier and the action identifiers but changes a title,
    /// an option or the kind of an action is told apart. A removal: no category with `identifier`.
    static func isReadBack(_ written: UNNotificationCategory?, identifier: String, in readBack: Set<UNNotificationCategory>) -> Bool {
        logger.debug("[isReadBack] written: \(written != nil, privacy: .public), readBack: \(readBack.count, privacy: .public)")
        guard let written else {
            return !readBack.contains { $0.identifier == identifier }
        }
        let expected = signature(of: written)
        return readBack.contains { $0.identifier == identifier && signature(of: $0) == expected }
    }

    /// Every value of a category the library sets, each in its own field (no joined strings, so
    /// a separator inside a value cannot make two categories equal; stage 1b review v2, Codex B-1).
    struct CategorySignature: Equatable {
        struct Action: Equatable {
            let identifier: String
            let title: String
            let options: UInt
            /// The button title and the placeholder of a text input action; `nil` for a plain one.
            let textInput: TextInput?
        }

        struct TextInput: Equatable {
            let buttonTitle: String
            let placeholder: String
        }

        let identifier: String
        let options: UInt
        let intentIdentifiers: [String]
        let actions: [Action]
    }

    /// The values of `category` the library sets, for comparison.
    static func signature(of category: UNNotificationCategory) -> CategorySignature {
        let actions = category.actions.map { action -> CategorySignature.Action in
            let text = (action as? UNTextInputNotificationAction).map {
                CategorySignature.TextInput(buttonTitle: $0.textInputButtonTitle, placeholder: $0.textInputPlaceholder)
            }
            return CategorySignature.Action(identifier: action.identifier, title: action.title,
                                            options: action.options.rawValue, textInput: text)
        }
        return CategorySignature(identifier: category.identifier, options: category.options.rawValue,
                                 intentIdentifiers: category.intentIdentifiers, actions: actions)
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

