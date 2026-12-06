//
//  ClipboardSystemCoordinator.swift
//  MacLibrary
//

import AppKit
import Foundation
import os

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "ClipboardSystemCoordinator")

/// The single owner of every system object the clipboard feature registers.
///
/// `NSPasteboardItemDataProvider` is held weakly by the pasteboard item, and the protocol
/// never reports that a provider is finished with, so something has to hold the strong
/// reference and decide when to let go. common.md requires that owner to be exactly one
/// manager layer class, and this is it: lazy data providers and paste loaders both live here.
/// The repository resolves handles through a read-only view and holds nothing (H-5).
@MainActor
final class ClipboardSystemCoordinator {


    private var lazyProviders: [PasteboardPromiseHandle: LazyProviderRegistration] = [:]
    private var pasteLoaders: [ClipboardPasteHandle: ClipboardPasteLoader] = [:]

    init() {
        logger.debug("[init]")
    }

    // MARK: - Paste loaders

    /// Takes ownership of a paste loader for as long as its view exists.
    func registerPasteLoader(_ loader: ClipboardPasteLoader) -> ClipboardPasteHandle {
        logger.debug("[registerPasteLoader]")
        let handle = ClipboardPasteHandle()
        pasteLoaders[handle] = loader
        return handle
    }

    /// Cancels a paste in progress and drops the loader. Idempotent.
    ///
    /// Called from `PasteCancellation`'s `isolated deinit` when the container view goes away:
    /// in place when the view is released on the main thread, a little later (enqueued on the
    /// main actor) when it is released elsewhere. It must tolerate being called for a handle
    /// that is already gone (R2-M10). The loader delivers nothing in between, because the
    /// view's `PasteLifetimeGate` is closed first (but for the moment of its last check before
    /// `onPaste`; see `ClipboardPasteContainerView`).
    func cancelPaste(_ handle: ClipboardPasteHandle) {
        logger.debug("[cancelPaste] handle: \(handle.id, privacy: .public)")
        guard let loader = pasteLoaders[handle] else { return }
        loader.cancel()
        pasteLoaders[handle] = nil
    }

    var registeredPasteLoaderCount: Int { pasteLoaders.count }
}

// MARK: - Registrations

/// A registered lazy data provider and the types it can supply.
@MainActor
final class LazyProviderRegistration {
    let types: [String]
    let provider: LazyDataProvider

    init(types: [String], provider: LazyDataProvider) {
        self.types = types
        self.provider = provider
    }
}

// MARK: - ClipboardPromiseRegistry

extension ClipboardSystemCoordinator: ClipboardPromiseRegistry {

    // MARK: Lazy data providers

    func registerLazyProvider(types: [String],
                              provide: @escaping @Sendable (String) -> Data?) -> PasteboardPromiseHandle {
        logger.debug("[registerLazyProvider] types: \(ClipboardLog.types(types), privacy: .public)")
        let handle = PasteboardPromiseHandle()
        let provider = LazyDataProvider(provide: provide, onFinished: { [weak self] in
            // The callback is nonisolated, so releasing hops back to the main actor.
            Task { @MainActor [weak self] in self?.releaseLazyProvider(handle) }
        })
        lazyProviders[handle] = LazyProviderRegistration(types: types, provider: provider)
        return handle
    }

    func releaseLazyProvider(_ handle: PasteboardPromiseHandle) {
        logger.debug("[releaseLazyProvider] handle: \(handle.id, privacy: .public)")
        lazyProviders[handle] = nil
    }
}

// MARK: - PromiseObjectLookup

extension ClipboardSystemCoordinator: PromiseObjectLookup {

    func lazyProvider(for handle: PasteboardPromiseHandle) -> (any NSPasteboardItemDataProvider)? {
        logger.debug("[lazyProvider] handle: \(handle.id, privacy: .public)")
        return lazyProviders[handle]?.provider
    }
}

// MARK: - Test and diagnostics access

extension ClipboardSystemCoordinator {
    var registeredLazyProviderCount: Int { lazyProviders.count }
    var lazyProviderHandlesForTests: [PasteboardPromiseHandle] { Array(lazyProviders.keys) }
    func lazyProviderTypes(for handle: PasteboardPromiseHandle) -> [String]? {
        lazyProviders[handle]?.types
    }
}
