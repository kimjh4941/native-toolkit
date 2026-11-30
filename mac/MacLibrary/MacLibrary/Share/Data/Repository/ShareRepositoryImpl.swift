//
//  ShareRepositoryImpl.swift
//  MacLibrary
//

import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ShareRepositoryImpl")

/// Concrete implementation of `ShareRepository` backed by `NSSharingServicePicker` / `NSSharingService`.
///
/// - Note: Not `public` because its `presenter` parameter type (`SharePickerPresenting`) is an
///   internal Presentation-layer abstraction (AppKit dependency is intentionally confined there).
///   `MacShareManager` constructs and stores this behind the public `ShareRepository` protocol.
final class ShareRepositoryImpl: ShareRepository {

    private let presenter: SharePickerPresenting
    private let converter: ShareItemConverter

    /// Creates an instance with a custom presenter and converter (for testability).
    /// - Parameters:
    ///   - presenter: The sharing picker presenter to use. Defaults to `SharePickerPresenter()`.
    ///   - converter: The item converter to use. Defaults to `ShareItemConverter()`.
    init(presenter: SharePickerPresenting = SharePickerPresenter(), converter: ShareItemConverter = ShareItemConverter()) {
        logger.debug("[init] presenter: provided, converter: provided")
        self.presenter = presenter
        self.converter = converter
    }

    /// The 1.x behavior: the key or main window, and `noAnchorView` when there is none.
    func presentPicker(content: ShareContent) async throws -> ShareResult {
        logger.debug("[presentPicker] items: \(content.items.count, privacy: .public), excluded: \(content.excludedServiceTitles.count, privacy: .public)")
        let result = await presentPicker(content: content, presenter: .keyOrMainWindow, anchor: .presenter, pickerClosed: {})
        return try result.mapError(ShareError.legacy).get()
    }

    /// Resolves the presenter and the anchor (Swift design 6.3.1, SW-10), converts the items and
    /// presents the picker. `pickerClosed` is called once when a service took the items.
    @MainActor
    func presentPicker(content: ShareContent, presenter selection: PresenterSelection,
                       anchor: ShareAnchor,
                       pickerClosed: @escaping @MainActor @Sendable () -> Void) async -> Result<ShareResult, ShareError> {
        logger.debug("[presentPicker] items: \(content.items.count, privacy: .public), presenter: \(selection.logName, privacy: .public), anchor: \(anchor.logName, privacy: .public)")
        let target: ShareAnchorTarget
        switch ShareAnchorResolver.resolve(selection, anchor) {
        case .success(let resolved): target = resolved
        case .failure(let error):
            logger.error("[presentPicker] not presented: \(error.logName, privacy: .public)")
            return .failure(error)
        }
        do {
            let items = try converter.convert(content.items)
            return .success(try await presenter.presentPicker(items: items,
                                                              excludedServiceTitles: content.excludedServiceTitles,
                                                              target: target, pickerClosed: pickerClosed))
        } catch {
            return .failure(ShareError.from(error))
        }
    }

    /// Checks the presenter as a picker does (Swift design 6.3.1; C ABI design part 2, MP2-20),
    /// converts the items and performs the named service. `serviceStarting` is called right
    /// before the service starts, when the request gives the presentation slot back.
    /// `environment` is the app state the presenter is checked against (`NSApp`; a stand-in in
    /// the tests).
    @MainActor
    func performService(content: ShareContent, serviceName: String, presenter selection: PresenterSelection,
                        environment: any PresenterEnvironment,
                        serviceStarting: @escaping @MainActor @Sendable () -> Void) async -> Result<ShareResult, ShareError> {
        logger.debug("[performService] serviceName: \(serviceName, privacy: .public), items: \(content.items.count, privacy: .public), presenter: \(selection.logName, privacy: .public)")
        // A named service needs no anchor view: only the window check of the picker's
        // `.presenter` anchor (a usable window has a content view).
        let failure: ShareError?
        switch PresenterResolver.resolve(selection, for: .share, environment: environment) {
        case .window: failure = nil
        case .failed(let presenterFailure): failure = ShareError(presenterFailure)
        case .applicationModal: failure = .noPresenter
        }
        if let failure {
            logger.error("[performService] not performed: \(failure.logName, privacy: .public)")
            return .failure(failure)
        }
        do {
            let items = try converter.convert(content.items)
            serviceStarting()
            return .success(try await presenter.performService(items: items,
                                                               serviceName: serviceName,
                                                               recipients: content.recipients,
                                                               subject: content.subject))
        } catch {
            return .failure(ShareError.from(error))
        }
    }

    func performService(content: ShareContent, serviceName: String) async throws -> ShareResult {
        logger.debug("[performService] serviceName: \(serviceName, privacy: .public), items: \(content.items.count, privacy: .public)")
        let items = try converter.convert(content.items)
        return try await presenter.performService(items: items,
                                                  serviceName: serviceName,
                                                  recipients: content.recipients,
                                                  subject: content.subject)
    }

    func canPerformService(content: ShareContent, serviceName: String) async throws -> Bool {
        logger.debug("[canPerformService] serviceName: \(serviceName, privacy: .public), items: \(content.items.count, privacy: .public)")
        let items = try converter.convert(content.items)
        return await presenter.canPerform(items: items, serviceName: serviceName)
    }
}
