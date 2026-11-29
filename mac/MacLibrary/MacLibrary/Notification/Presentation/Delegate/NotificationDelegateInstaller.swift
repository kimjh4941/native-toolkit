//
//  NotificationDelegateInstaller.swift
//  MacLibrary
//

import AppKit
import os
import Synchronization
import UserNotifications

private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "NotificationDelegateInstaller")

/// What the installer sets the delegate on: `UNUserNotificationCenter`, or a stand-in in tests
/// (an `NSObject` whose `delegate` is key-value observable).
protocol NotificationDelegateCenter: NSObject {
    var delegate: (any UNUserNotificationCenterDelegate)? { get set }
}

extension UNUserNotificationCenter: NotificationDelegateCenter {}

/// Installs the library's delegate proxy (Swift design 8.3.1; part 1, 1.4 and 5.12.6) and keeps
/// the flag of whether it was ever installed in this process.
///
/// ## Threading
/// ``install(on:launchFinished:)`` runs on the main actor. ``isInstalled`` can be read on any
/// thread.
///
/// `Sendable` without `@unchecked`: the proxy is `Sendable` and the flag is an `Atomic`. There is
/// no `deinit` work: the library's installer is never freed; a test installer stops the observing
/// itself.
final class NotificationDelegateInstaller: Sendable {
    let proxy: NotificationDelegateProxy
    private let installed = Atomic<Bool>(false)
    private let notificationCenter: NotificationCenter

    /// - Parameters:
    ///   - sink: Receives what the library handles.
    ///   - notificationCenter: Where `NSApplication.didBecomeActiveNotification` is observed.
    init(sink: any NotificationDelegateEventSink, notificationCenter: NotificationCenter = .default) {
        logger.debug("[init] sink: \(String(describing: type(of: sink)), privacy: .public), notificationCenter: \(notificationCenter === NotificationCenter.default ? "default" : "custom", privacy: .public)")
        self.proxy = NotificationDelegateProxy(router: NotificationDelegateRouter(sink: sink))
        self.notificationCenter = notificationCenter
    }

    /// Whether the app has finished launching (`NSRunningApplication.current.isFinishedLaunching`:
    /// false in `main` and by `applicationWillFinishLaunching`, true from
    /// `applicationDidFinishLaunching`; MM-12). Needs no `NSApp`.
    @MainActor
    static func isFinishedLaunching() -> Bool {
        let finished = NSRunningApplication.current.isFinishedLaunching
        logger.debug("[isFinishedLaunching] finished: \(finished, privacy: .public)")
        return finished
    }

    /// Whether the proxy has been installed in this process (it stays `true`).
    var isInstalled: Bool {
        installed.load(ordering: .acquiring)
    }

    /// Sets the proxy as `center.delegate` before it returns (part 1, 5.12.6).
    ///
    /// - When the proxy is already the delegate, nothing changes (``NotificationInstallResult/alreadyInstalled``).
    /// - Otherwise the current delegate becomes the previous delegate, replacing the one kept
    ///   before (also after another object replaced the proxy: then it is installed again,
    ///   ``NotificationInstallResult/reinstalled``). Only one previous delegate is kept.
    /// - The first time, `NSApplication.didBecomeActiveNotification` and the center's `delegate`
    ///   start being observed, and whether the app had finished launching decides whether
    ///   responses are classified as the launch response (SW-18).
    ///
    /// Everything a delegate call reads is ready before the proxy is published as the delegate.
    ///
    /// - Parameters:
    ///   - center: Returns the center (`UNUserNotificationCenter.current()`); read twice, once for
    ///     the previous delegate, which moves into the proxy, and once to set the delegate.
    ///   - launchFinished: ``isFinishedLaunching()``.
    @MainActor
    func install(on center: @Sendable () -> any NotificationDelegateCenter, launchFinished: Bool) -> NotificationInstallResult {
        let current = center().delegate
        logger.debug("[install] launchFinished: \(launchFinished, privacy: .public), current: \(NotificationDelegateProxy.typeName(current), privacy: .public)")
        if current === proxy {
            logger.debug("[install] already installed")
            return .alreadyInstalled
        }
        let wasInstalled = installed.load(ordering: .acquiring)
        if wasInstalled {
            logger.info("[install] the delegate was replaced by \(NotificationDelegateProxy.typeName(current), privacy: .public); installing the proxy again in front of it")
        }
        let previousName = NotificationDelegateProxy.typeName(current)
        // 1. The previous delegate: the reference moves into the proxy and is not used after.
        proxy.setPreviousDelegate(current)
        let target = center()
        if !wasInstalled {
            // 2. The first install: whether responses can be the launch response, `didBecomeActive`,
            // and the center's `delegate` (key-value observing; log only).
            proxy.router.noteFirstInstall(launchFinished: launchFinished)
            notificationCenter.addObserver(
                proxy,
                selector: #selector(NotificationDelegateProxy.applicationDidBecomeActive(_:)),
                name: NSApplication.didBecomeActiveNotification,
                object: nil
            )
            target.addObserver(proxy, forKeyPath: NotificationDelegateProxy.delegateKeyPath, options: [.new], context: nil)
        }
        // 3. Publish the proxy, then the flag.
        target.delegate = proxy
        if !wasInstalled {
            installed.store(true, ordering: .releasing)
        }
        logger.debug("[install] installed, previous: \(previousName, privacy: .public)")
        return wasInstalled ? .reinstalled : .installed
    }
}
