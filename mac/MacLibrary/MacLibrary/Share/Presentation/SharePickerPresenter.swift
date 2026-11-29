//
//  SharePickerPresenter.swift
//  MacLibrary
//

import AppKit
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "SharePickerPresenter")

/// Where a picker is shown: the anchor view and the rectangle in its coordinates.
struct ShareAnchorTarget: Sendable {
    let view: NSView
    let rect: CGRect
}

/// Contract for presenting the sharing service picker / performing a named service.
///
/// The requirements are isolated to the main actor: AppKit's sharing types are main-actor only, and
/// the activation items (`[Any]`) are handed over by the caller as a value it does not use afterwards
/// (region-based isolation checks this at the call site).
protocol SharePickerPresenting: Sendable {
    /// Presents the sharing service picker with the given items, attached to `target`.
    /// - Returns: The interaction result.
    /// - Throws: `ShareError` if a share is in progress or the system reports an error.
    @MainActor
    func presentPicker(items: [Any], excludedServiceTitles: [String], target: ShareAnchorTarget) async throws -> ShareResult

    /// Performs a single named sharing service directly.
    /// - Throws: `ShareError.serviceUnavailable` if the service is unknown or cannot perform.
    @MainActor
    func performService(items: [Any], serviceName: String,
                        recipients: [String], subject: String?) async throws -> ShareResult

    /// Reports whether the named service can share the given items.
    @MainActor
    func canPerform(items: [Any], serviceName: String) async -> Bool
}

/// Presents `NSSharingServicePicker` / `NSSharingService` and bridges delegate callbacks to `async/await`.
///
/// ## Delegate Ownership
/// This is the single class that implements `NSSharingServicePickerDelegate` and
/// `NSSharingServiceDelegate` (per common.md's single-owner rule for system delegates).
///
/// ## Requests and stages (SW-12)
/// Each share is one request with its own number and stage: `choosing` (the picker is shown),
/// `performing` (a service took the items: the picker's `delegateFor`, or a named service from the
/// start) and then finished. The request ends exactly once, through its own `RequestBox`: the
/// user closing the picker (`didChoose(nil)`), the service's result, or the release of the service
/// that performs it before any result (a ``ReleaseWatch`` on the service, which the presenter
/// holds weakly; then `ShareError.cancelledBySystem`). The picker going away after a choice does
/// not end the request. Callbacks of a picker or a service that does not belong to the current
/// request are dropped. No timer is involved.
///
/// ## Continuation Safety
/// A single `continuation` slot is shared by both `presentPicker` and `performService`, so each
/// begins with a busy-guard (`continuation == nil`) that throws `ShareError.alreadyInProgress`
/// instead of overwriting an in-flight operation's continuation.
///
/// ## Actor Isolation
/// The class is `@MainActor`, so its state is only touched on the main actor, and the class is
/// `Sendable`. `NSSharingServiceDelegate`'s methods are main-actor requirements in the SDK and are
/// satisfied directly. `NSSharingServicePickerDelegate`'s methods are not annotated in the SDK, so
/// they are `nonisolated` here and enter the main actor with `MainActor.assumeIsolated`, which
/// checks at run time that AppKit called them on the main thread. The initializer is
/// `nonisolated` so that the repository can create the presenter from any context. There is no
/// `isolated deinit` (Swift design 6.2).
@MainActor
final class SharePickerPresenter: NSObject, SharePickerPresenting,
                                  NSSharingServicePickerDelegate, NSSharingServiceDelegate {

    enum Stage: String {
        case choosing
        case performing
    }

    /// The request in progress.
    private struct Request {
        let id: Int
        var stage: Stage
        let box: RequestBox
        /// Kept while the picker is shown (the request ends at the result, not at its release).
        var picker: NSSharingServicePicker?
        /// The picker and the service of the request, by identity only: the service is not held,
        /// so that its release can be seen.
        var pickerID: ObjectIdentifier?
        var serviceID: ObjectIdentifier?
    }

    private var continuation: CheckedContinuation<ShareResult, Error>?
    private var excludedServiceTitles: [String] = []
    private var request: Request?
    private var nextRequestID = 1

    nonisolated override init() {
        super.init()
        logger.debug("[init]")
    }

    // MARK: - SharePickerPresenting

    func presentPicker(items: [Any], excludedServiceTitles: [String], target: ShareAnchorTarget) async throws -> ShareResult {
        logger.debug("[presentPicker] items: \(items.count, privacy: .public), excluded: \(excludedServiceTitles.count, privacy: .public)")
        guard continuation == nil else {
            logger.error("[presentPicker] a share operation is already in progress")
            throw ShareError.alreadyInProgress
        }
        self.excludedServiceTitles = excludedServiceTitles
        return try await withCheckedThrowingContinuation { continuation in
            self.continuation = continuation
            let picker = NSSharingServicePicker(items: items)
            picker.delegate = self
            begin(stage: .choosing, picker: picker, service: nil)
            picker.show(relativeTo: target.rect, of: target.view, preferredEdge: .minY)
        }
    }

    func performService(items: [Any], serviceName: String,
                        recipients: [String], subject: String?) async throws -> ShareResult {
        logger.debug("[performService] serviceName: \(serviceName, privacy: .public), items: \(items.count, privacy: .public), recipients: \(recipients.count, privacy: .public), hasSubject: \(subject != nil, privacy: .public)")
        guard continuation == nil else {
            logger.error("[performService] a share operation is already in progress")
            throw ShareError.alreadyInProgress
        }
        guard let service = NSSharingService(named: NSSharingService.Name(serviceName)) else {
            logger.error("[performService] unknown service")
            throw ShareError.serviceUnavailable(name: serviceName)
        }
        service.delegate = self
        if !recipients.isEmpty { service.recipients = recipients }
        if let subject { service.subject = subject }
        guard service.canPerform(withItems: items) else {
            logger.error("[performService] the service cannot perform the items")
            throw ShareError.serviceUnavailable(name: serviceName)
        }
        return try await withCheckedThrowingContinuation { continuation in
            self.continuation = continuation
            // A named service performs from the start (SW-12).
            begin(stage: .performing, picker: nil, service: service)
            service.perform(withItems: items)
        }
    }

    func canPerform(items: [Any], serviceName: String) async -> Bool {
        logger.debug("[canPerform] serviceName: \(serviceName, privacy: .public), items: \(items.count, privacy: .public)")
        guard let service = NSSharingService(named: NSSharingService.Name(serviceName)) else {
            return false
        }
        return service.canPerform(withItems: items)
    }

    // MARK: - Requests

    /// Starts the request of the current continuation.
    private func begin(stage: Stage, picker: NSSharingServicePicker?, service: NSSharingService?) {
        let id = nextRequestID
        nextRequestID += 1
        logger.debug("[begin] request: \(id, privacy: .public), stage: \(stage.rawValue, privacy: .public)")
        let box = RequestBox()
        _ = box.attach { [weak self] outcome in self?.finish(id, outcome) }
        request = Request(id: id, stage: stage, box: box, picker: picker,
                          pickerID: picker.map(ObjectIdentifier.init), serviceID: nil)
        if let service, let box = performing(ObjectIdentifier(service)) {
            Self.watch(service, box: box)
        }
    }

    /// The current request is performed by the service `serviceID`. Returns the box its release
    /// watch closes.
    private func performing(_ serviceID: ObjectIdentifier) -> RequestBox? {
        guard var current = request else { return nil }
        logger.debug("[performing] request: \(current.id, privacy: .public)")
        current.stage = .performing
        current.serviceID = serviceID
        request = current
        return current.box
    }

    /// The release of `service` before a result ends the request (SW-12). Any thread.
    nonisolated private static func watch(_ service: NSSharingService, box: RequestBox) {
        logger.debug("[watch]")
        let watch = ReleaseWatch(box: box)
        watch.markPresented()
        watch.attach(to: service)
    }

    /// The request's box closed (on the main queue): resume its continuation once.
    private func finish(_ id: Int, _ outcome: RequestBoxOutcome) {
        logger.debug("[finish] request: \(id, privacy: .public), outcome: \(outcome.logName, privacy: .public), current: \(self.request?.id ?? 0, privacy: .public)")
        guard request?.id == id else { return }
        request = nil
        switch outcome {
        case .completed(let value as Result<ShareResult, ShareError>):
            resume(value.mapError { $0 as Error })
        default:
            // The service went away without a result (the release watch), or nothing else closed it.
            resume(.failure(ShareError.cancelledBySystem))
        }
    }

    /// Ends the current request with `result` when `belongs` is true for it.
    private func complete(_ result: Result<ShareResult, ShareError>, if belongs: (Request) -> Bool) {
        guard let current = request, belongs(current) else {
            logger.info("[complete] a callback of an earlier request was dropped")
            return
        }
        current.box.close(.completed(result))
    }

    // MARK: - Resume helper

    private func resume(_ result: Result<ShareResult, Error>) {
        guard let continuation else { return }
        self.continuation = nil
        continuation.resume(with: result)
    }

    // MARK: - Testing support (module-internal only; not part of the public API)

    /// Starts a synthetic in-flight operation, without any AppKit dependency, so tests can
    /// verify the busy-guard in `presentPicker`/`performService` deterministically.
    func beginInFlightForTesting() async throws -> ShareResult {
        try await withCheckedThrowingContinuation { continuation in
            self.continuation = continuation
        }
    }

    /// Resolves whatever operation is currently in-flight (used to clean up after a test).
    func resumeInFlightForTesting(_ result: ShareResult) {
        resume(.success(result))
    }

    /// Starts a request performed by the service `makeService` returns (a stand-in that is never
    /// performed), as a named service does, and returns its result. The presenter does not keep the
    /// service: when the caller does not either, it is released at once.
    func performForTesting(service makeService: () -> NSSharingService) async throws -> ShareResult {
        try await withCheckedThrowingContinuation { continuation in
            self.continuation = continuation
            autoreleasepool {
                begin(stage: .performing, picker: nil, service: makeService())
            }
        }
    }

    /// The stage of the request in progress, for the tests.
    var stageForTesting: Stage? { request?.stage }

    // MARK: - NSSharingServicePickerDelegate

    nonisolated func sharingServicePicker(_ picker: NSSharingServicePicker,
                                          sharingServicesForItems items: [Any],
                                          proposedSharingServices proposed: [NSSharingService]) -> [NSSharingService] {
        logger.debug("[sharingServicesForItems] proposed: \(proposed.count, privacy: .public)")
        let excludedServiceTitles = MainActor.assumeIsolated { self.excludedServiceTitles }
        guard !excludedServiceTitles.isEmpty else { return proposed }
        // best-effort: NSSharingService exposes no raw name, only a (possibly localized) title.
        return proposed.filter { !excludedServiceTitles.contains($0.title) }
    }

    nonisolated func sharingServicePicker(_ picker: NSSharingServicePicker, didChoose service: NSSharingService?) {
        logger.debug("[didChoose] chosen: \(service != nil, privacy: .public)")
        guard service == nil else {
            // The result comes from the service (delegateFor made this its delegate).
            return
        }
        let pickerID = ObjectIdentifier(picker)
        MainActor.assumeIsolated {
            // Closed without a choice: not an error.
            complete(.success(ShareResult(completed: false, serviceName: nil))) { $0.pickerID == pickerID && $0.stage == .choosing }
        }
    }

    nonisolated func sharingServicePicker(_ picker: NSSharingServicePicker,
                                          delegateFor service: NSSharingService) -> NSSharingServiceDelegate? {
        logger.debug("[delegateFor]")
        let pickerID = ObjectIdentifier(picker)
        let serviceID = ObjectIdentifier(service)
        let box: RequestBox? = MainActor.assumeIsolated {
            guard let current = request, current.pickerID == pickerID, current.stage == .choosing else {
                logger.info("[delegateFor] the picker of an earlier request")
                return nil
            }
            return performing(serviceID)
        }
        if let box { Self.watch(service, box: box) }
        return self
    }

    // MARK: - NSSharingServiceDelegate

    func sharingService(_ service: NSSharingService, didShareItems items: [Any]) {
        logger.debug("[didShareItems] service: \(service.title, privacy: .public)")
        let serviceID = ObjectIdentifier(service)
        complete(.success(ShareResult(completed: true, serviceName: service.title))) { $0.serviceID == serviceID }
    }

    func sharingService(_ service: NSSharingService, didFailToShareItems items: [Any], error: Error) {
        let detail = FailureDetail(systemError: error)
        logger.error("[didFailToShareItems] service: \(service.title, privacy: .public), error: \(detail.domain, privacy: .public) \(detail.code, privacy: .public)")
        let serviceID = ObjectIdentifier(service)
        if detail.domain == NSCocoaErrorDomain && detail.code == NSUserCancelledError {
            // The user cancelled the service: not an error.
            complete(.success(ShareResult(completed: false, serviceName: service.title))) { $0.serviceID == serviceID }
        } else {
            complete(.failure(.presentationFailed(detail))) { $0.serviceID == serviceID }
        }
    }
}
