# ``MacLibrary``

Swift APIs for alerts and file panels, local notifications, the share picker and the pasteboard on macOS.

## Overview

`MacLibrary` has four features, each behind one manager:

| Feature | Manager | What it does |
|---|---|---|
| Dialog | ``MacDialogManager`` | Shows `NSAlert` alerts, `NSOpenPanel` open panels for files and folders, and `NSSavePanel` save panels, with cancellation |
| Notification | ``MacNotificationManager`` | Shows, schedules, updates and removes local notifications; requests the permission; registers categories; sets the badge; receives the responses through its own `UNUserNotificationCenterDelegate` |
| Share | ``MacShareManager`` | Presents `NSSharingServicePicker` for text, URLs, images and files, or performs a named sharing service |
| Clipboard | ``MacClipboardManager`` | Copies, appends, reads, inspects and clears `NSPasteboard`, manages named and unique pasteboards, detects patterns, observes changes, and provides a paste button |

Each manager is used through its `shared` instance. The forms added in 2.0.0 report a `Result`
or throw a typed error; the forms that existed in 1.x keep their shape.

The library is built in the Swift 6 language mode and needs macOS 15.0 or later.

## Quick Start

### Dialog

```swift
import MacLibrary

// One request, one result. Callable from any thread; the completion runs on the main thread.
let box = RequestBox()
MacDialogManager.shared.show(
    .alert(title: "Delete the file?", message: nil, style: .warning,
           buttons: [DialogButton(title: "Delete", isDefault: true), DialogButton(title: "Cancel")],
           suppression: nil, icon: nil, onHelp: nil),
    requestBox: box
) { result in
    switch result {
    case .success(.button(let index, _, _)): print("pressed", index)
    case .success: break
    case .failure(let error): print(error.localizedDescription)
    }
}
// Later, if the dialog is no longer wanted: it closes and the result is .cancelled.
MacDialogManager.shared.cancel(box)

// The async form returns the answer, or throws a DialogError.
let answer = try await MacDialogManager.shared.show(
    .openPanel(title: "Choose a file", message: nil, options: OpenDialogOptions())
)
if case .openPanel(let paths, _) = answer { print(paths) }
```

### Notification

```swift
import AppKit
import MacLibrary

// In `main`, or by `applicationWillFinishLaunching(_:)`, on the main thread:
MacNotificationManager.shared.installDelegate()
_ = try MacNotificationManager.shared.events.add { event in
    if case .response(let response) = event {
        print(response.notificationIdentifier, response.actionIdentifier)
    }
}

// Elsewhere, from any thread:
MacNotificationManager.shared.requestPermission(options: [.alert, .sound], presenter: .applicationModal) { result in
    guard case .success(true) = result else { return }
    MacNotificationManager.shared.show(
        content: NotificationContent(id: "greeting", title: "Hello", body: "From MacLibrary"),
        trigger: .timeInterval(seconds: 5, repeats: false)
    ) { result in
        if case .failure(let error) = result { print(error.errorMessage) }
    }
}
```

### Share

```swift
import MacLibrary

do {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.text("Hello"), .url("https://example.com")]),
        presenter: .foreground
    )
    // Closing the picker without choosing a service is not an error.
    print(result.completed ? "shared with \(result.serviceName ?? "")" : "closed")
} catch {
    print(error.localizedDescription)  // a ShareError
}
```

### Clipboard

```swift
import MacLibrary

// On the main actor.
let text = ClipboardItemData(representations: ["public.utf8-plain-text": Data("Hello".utf8)])
let ownership = try await MacClipboardManager.shared.copy(ClipboardContent(items: [text]))

// Types only: the contents are not read.
let snapshot = try await MacClipboardManager.shared.snapshot(matchingTypes: ["public.text"])
if !snapshot.matchingItemIndexes.isEmpty {
    let result = try await MacClipboardManager.shared.read()
    print(result.items.count, ownership.changeCount)
}
```

## Threading

| Manager | Where to call it | Where results arrive |
|---|---|---|
| ``MacDialogManager`` | Any thread | Main thread, asynchronously, exactly once. The completion of a cancellation comes from a block of the main run loop |
| ``MacShareManager`` | Any thread | Main thread, exactly once |
| ``MacNotificationManager`` | Any thread. ``MacNotificationManager/installDelegate()``, ``MacNotificationManager/events`` and ``MacNotificationManager/launchResponse()`` on the main actor | Completions on the main queue, exactly once, asynchronously. Event handlers on the main actor |
| ``MacClipboardManager`` | The main actor (the class is `@MainActor`). ``MacClipboardManager/cancelLoad(_:)`` can be called from any thread | The main actor |

Dialogs, panels and share pickers of the library wait in one queue and are shown one at a time.
A dialog runs application-modal, and while it is open, work queued on the main queue and on the
main actor keeps running (since 2.0.0), including the completions of other operations.

## Errors

- ``DialogError``: an invalid request (an empty title, no buttons, more than one default button,
  an invalid icon, a reused ``RequestBox``), no window or not in the foreground, cancelled by
  ``MacDialogManager/cancel(_:)`` or by the app ending the modal session, or a failed
  presentation.
- ``ShareError``: invalid content, no window to anchor the picker on, not in the foreground, a
  share already in progress, an unavailable service, or a failed presentation. Closing the picker
  is not an error: ``ShareResult/completed`` is `false`.
- ``NotificationDomainError``: an invalid content, trigger, category or userInfo, a failed
  system request, no app bundle in the process, not in the foreground, or a handler added before
  ``MacNotificationManager/installDelegate()``.
- ``ClipboardError``: each case has a stable ``ClipboardError/errorCode``, which the callback forms
  report as `(isSuccess, ..., errorCode, errorMessage)`. A cancelled detection is
  ``ClipboardError/cancelled``.

An error that reports a failed system API keeps only the `NSError` domain and code
(``FailureDetail``). The system error itself is not kept.

## Presenters and Request Boxes

The operations that show system UI take a ``PresenterSelection``:

- ``PresenterSelection/applicationModal`` (the default of dialogs and panels): no window is looked
  for, so it works also in an app without windows. Sharing does not accept it.
- ``PresenterSelection/keyOrMainWindow`` (the default of sharing): the key window, otherwise the
  main window.
- ``PresenterSelection/foreground``: the same window, and the app must be active and the window
  visible; otherwise the operation fails as not in the foreground.
- ``PresenterSelection/window(_:)``: the window your closure returns, on the main thread.

A ``RequestBox`` identifies one request so that it can be cancelled later, from any thread:

| Operation | Cancel with |
|---|---|
| ``MacDialogManager/show(_:presenter:requestBox:completion:)`` | ``MacDialogManager/cancel(_:)`` |
| ``MacClipboardManager/detectPatterns(_:scope:requestBox:)``, ``MacClipboardManager/detectValues(_:scope:requestBox:)``, ``MacClipboardManager/detectMetadata(scope:requestBox:)`` and their callback forms | ``MacClipboardManager/cancelLoad(_:)`` |

A box belongs to one request, and only its first close counts, so the completion is called once.
A share cannot be cancelled.

## Notification Delegate and Events

The library receives notification responses through its own `UNUserNotificationCenterDelegate`.
Call ``MacNotificationManager/installDelegate()`` on the main thread in `main` or by
`applicationWillFinishLaunching(_:)`: installed later, responses are still delivered, but none is
classified as the response that launched the app. In a process without an app bundle it returns
``NotificationInstallResult/unavailable`` and the operations fail with
``NotificationDomainError/unavailableInProcess``.

- The delegate that was set before is kept and receives the notifications that are not the
  library's. The library marks its own notifications with a reserved userInfo key,
  `com.jonghyunkim.nativetoolkit`; a userInfo that uses the key is rejected, and the key is
  removed from every userInfo the library returns.
- ``MacNotificationManager/events`` delivers responses and settings requests as
  ``NotificationEvent``s. While it has no handler it keeps up to 32 events and hands them to the
  next handler inside ``NotificationEventHub/add(_:)``, so a handler added after launch still
  receives the response that launched the app.
- ``MacNotificationManager/launchResponse()`` returns that response, or `nil`. The same response
  also arrives through ``MacNotificationManager/events`` with
  ``NotificationResponseEvent/isLaunchResponse`` set: handle it in one place.

The deprecated `setup()`, `onActionReceived` and `onTextInputActionReceived` still work, but they
are called in addition to the handlers: use one or the other.

## Clipboard Notes

The documentation of ``MacClipboardManager`` lists what the platform does not guarantee. In short:

- No operation guarantees that the user is not told about a pasteboard access. ``MacClipboardManager/snapshot(matchingTypes:scope:)``
  and ``MacClipboardManager/detectPatterns(_:scope:)`` avoid reading the contents, which is an
  optimisation, not a privacy contract.
- A read can report more types than were written: the pasteboard derives convertible types.
- ``MacClipboardManager/append(_:ownership:)`` needs the ownership ``MacClipboardManager/copy(_:options:scope:)``
  returned, and fails with ``ClipboardError/ownershipLost(expected:actual:)`` once another app
  wrote to the pasteboard.
- Named and unique pasteboards live in the pasteboard server and outlive the process. Release a
  unique one with ``MacClipboardManager/removePasteboard(_:)``, and never place confidential data
  on a named one.
- The paste button of ``MacClipboardManager/makePasteButton(acceptedTypes:timeout:onPaste:)`` does
  not enable or disable itself from the pasteboard's contents.
- ``MacClipboardManager/changes`` takes any number of change handlers, each with its scope and
  interval; ``MacClipboardManager/startObserving(scope:interval:onEvent:)`` manages one of them.
  Polling is suspended while the app is inactive.

## C ABI

The separate framework `MacLibraryCApi`, shipped as `mac-native-toolkit-capi-2.0.0.xcframework`,
exposes the four features as a C ABI: `ntk_*` functions declared in the `NativeToolkitC` headers,
for C, C++, Objective-C and other languages that can call C functions. It calls this library, so
ship it together with `mac-native-toolkit-2.0.0.xcframework`. Swift apps use this library directly.

## Versioning

`MacLibrary` follows semantic versioning. 2.0.0 is a major release with breaking changes from 1.x,
among them: completions and handlers typed `@MainActor @Sendable`; errors that carry a
``FailureDetail`` instead of a system error; the notification delegate installed with
``MacNotificationManager/installDelegate()`` (the manager no longer replaces the delegate); the
reserved userInfo key; dialogs that no longer hold up the main queue while open; and the 1.x
logging helper `Log`, which was removed (the library logs with `os.Logger` under the subsystem
`com.jonghyunkim.nativetoolkit.MacLibrary`).

## Topics

### Dialog

- ``MacDialogManager``
- ``DialogRequest``
- ``DialogAnswer``
- ``DialogButton``
- ``DialogStyle``
- ``DialogSuppression``
- ``IconConfiguration``
- ``DialogError``

### Dialog (1.x Forms)

- ``DialogOptions``
- ``DialogResult``
- ``OpenDialogOptions``
- ``OpenDialogResult``
- ``SaveDialogResult``

### Notification

- ``MacNotificationManager``
- ``NotificationContent``
- ``NotificationTrigger``
- ``NotificationCategory``
- ``NotificationAction``
- ``NotificationAuthorizationStatus``
- ``ScheduledNotification``
- ``ActiveNotification``
- ``NotificationDomainError``

### Notification Delegate and Events

- ``NotificationInstallResult``
- ``NotificationEventHub``
- ``NotificationEventRegistration``
- ``NotificationEvent``
- ``NotificationResponseEvent``

### Share

- ``MacShareManager``
- ``ShareContent``
- ``ShareItem``
- ``ShareAnchor``
- ``ShareResult``
- ``ShareError``

### Clipboard

- ``MacClipboardManager``
- ``ClipboardContent``
- ``ClipboardItemData``
- ``ClipboardCopyOptions``
- ``PasteboardScope``
- ``PasteboardCreationRequest``
- ``PasteboardOwnership``
- ``ClipboardReadResult``
- ``ClipboardSnapshot``
- ``ClipboardDetectionPattern``
- ``ClipboardDetectedValues``
- ``ClipboardDetectedMetadata``
- ``ClipboardMetadataType``
- ``ClipboardAccessBehavior``
- ``ClipboardChangeEvent``
- ``ClipboardChangeHub``
- ``ClipboardObservation``
- ``ClipboardPasteResult``
- ``ClipboardPasteItem``
- ``ClipboardPasteFailure``
- ``ClipboardLimits``
- ``ClipboardError``
- ``ClipboardCallbackResult``
- ``ClipboardVoidCallback``

### Presentation and Cancellation

- ``PresenterSelection``
- ``RequestBox``
- ``FailureDetail``

### Deprecated

- ``NotificationPermissionHelper``
