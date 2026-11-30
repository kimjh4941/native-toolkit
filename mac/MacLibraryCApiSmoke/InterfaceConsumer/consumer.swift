// The interface check of the macOS distributable (C ABI design part 2, 12.5; decisions D-16): a Swift consumer
// that touches the public API of MacLibrary, compiled and linked by Xcode 26.3 (the lowest a user may have)
// against the MacLibrary.framework of the distributable, which Xcode 26.6 built with library evolution.
// It is never run: it only has to build (scripts/run_mac_capi_smoke.sh interface). It started as the 1b C7
// probe (artifact/topics/macos-c-abi/results/probes/1b-c7-load-on-26.3/consumer.swift).
import AppKit
import MacLibrary
import UserNotifications

@MainActor
func touchTheOneBApi(button: NSView) async {
    // Common
    let box = RequestBox()
    _ = box.isClosed
    let selections: [PresenterSelection] = [.applicationModal, .keyOrMainWindow, .foreground, .window({ nil })]
    _ = selections
    _ = FailureDetail(domain: "D", code: 1)

    // Dialog
    let request = DialogRequest.alert(title: "T", message: nil, style: .informational,
                                      buttons: [DialogButton(title: "OK", isDefault: true)],
                                      suppression: DialogSuppression(title: nil), icon: nil, onHelp: { })
    MacDialogManager.shared.show(request, presenter: .foreground, requestBox: box) { result in
        if case .failure(let error) = result { _ = error.errorCode }
    }
    MacDialogManager.shared.cancel(box)
    do {
        let answer = try await MacDialogManager.shared.show(.savePanel(title: "T", message: nil, nameFieldStringValue: nil,
                                                                       allowedContentTypes: nil, directoryURL: nil))
        if case .savePanel(let path) = answer { _ = path }
    } catch {
        let typed: DialogError = error
        _ = typed.errorCode
    }

    // Share
    MacShareManager.shared.share(content: ShareContent(items: [.text("x")]), presenter: .keyOrMainWindow,
                                 anchor: .view({ [weak button] in button }, rect: nil)) { result in
        if case .failure(let error) = result { _ = error.errorCode }
    }

    // Clipboard
    let observation = try? MacClipboardManager.shared.changes.add { event in _ = event }
    if let observation { MacClipboardManager.shared.changes.remove(observation) }
    let loadBox = RequestBox()
    _ = try? await MacClipboardManager.shared.detectMetadata(requestBox: loadBox)
    MacClipboardManager.shared.cancelLoad(loadBox)

    // Notification
    let notifications = MacNotificationManager.shared
    let installed: NotificationInstallResult = notifications.installDelegate()
    _ = installed
    let registration = try? notifications.events.add { event in
        switch event {
        case .response(let response): _ = response.isLaunchResponse
        case .openSettings(let identifier): _ = identifier
        @unknown default: break
        }
    }
    if let registration { notifications.events.remove(registration) }
    _ = try? notifications.launchResponse()
    _ = try? await notifications.requestPermission(options: [.alert, .sound], presenter: .foreground)
    _ = try? await notifications.hasPermission()
    try? await notifications.show(content: NotificationContent(id: "a", title: "T"))
    try? await notifications.registerCategory(NotificationCategory(id: "c", actions: []))
    try? await notifications.setBadgeCount(0)
    _ = try? await notifications.getScheduled()
    let error = NotificationDomainError.unavailableInProcess
    _ = error.errorCode
}
