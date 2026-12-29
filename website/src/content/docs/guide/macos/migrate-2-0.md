---
title: "Migrating the macOS library to 2.0.0"
sidebar:
  order: 2
---

2.0.0 is not source compatible with 1.x. The module name stays `MacLibrary`, so `import MacLibrary` does not change. Code written against 1.x has to change where it uses the following:

| 1.x | 2.0.0 |
|---|---|
| `UnityMacPlugin`, the Unity bridge | Removed. The C ABI (`mac-native-toolkit-capi-{{lib.macos}}.xcframework`) replaces it for every language. A project that cannot move yet can stay on the 1.14.0 release, whose macOS files still hold the 1.x bridge |
| Framework bundle id `mac.library.MacLibrary.MacLibrary` | `com.jonghyunkim.nativetoolkit.MacLibrary` (the C ABI: `com.jonghyunkim.nativetoolkit.MacLibraryCApi`). The 1.x and 2.0.0 `MacLibrary.framework` cannot be in the same app |
| Log subsystem `com.unity.native.toolkit`, category `NativeToolkit` | Subsystem `com.jonghyunkim.nativetoolkit.MacLibrary` (the C ABI: `com.jonghyunkim.nativetoolkit.MacLibraryCApi`); the category is the name of the library type that logs. The library logs through `os.Logger` and keeps secret values private |
| Completion handlers without isolation | The completions of Dialog, Share and Notification are `@MainActor @Sendable` and come on the main thread. The Clipboard callbacks are `@Sendable`. The value types are `Sendable`, and the library is built in the Swift 6 language mode |
| `ShareRepository` and `NotificationRepository` of your own | Both protocols require `Sendable` |
| `NotificationRepository`, `NotificationRepositoryImpl` and the notification use cases called or implemented directly | Their completions are `@Sendable` and are not promised on the main thread. A `NotificationRepository` of your own must not call `NotificationCategoryUseCases` from its `setCategories`: the use case calls `setCategories` while holding a lock that is not reentrant, so the call never returns |
| `MacDialogManager` conformed to `NSAlertDelegate` | It does not (the library uses an internal delegate per request), and it is `final`. Do not set the manager as an alert's delegate |
| A dialog blocked the main queue until it closed | The main queue and the main actor keep running while a dialog is open. The dialogs, panels and share pickers of the library wait in one queue. A failure found before a dialog is shown comes through the completion, after the call returned |
| The help button of a dialog completed the request | It calls `DialogOptions.onHelp` and the alert stays open. `DialogResult.helpButtonPressed` is deprecated and always `false` |
| A dialog closed by `NSApp.abortModal()` or `NSApp.stopModal()` could look like a press of the first button, and a fourth or later button was reported as the first | `DialogError.cancelledBySystem`; a return value the library does not know is `.executionFailed`. A fourth or later button is reported with its own index (`.button(index: 3)` for the fourth). `showSaveFileDialog` refuses an empty title, as the other panels do |
| `DialogError`, `ShareError` and `NotificationDomainError` cases that carry any `Error` | Some cases removed and some added; a system failure carries a `FailureDetail` (read it where you read `underlying`). An exhaustive `switch` over them no longer compiles. The library is built with library evolution, so a `switch` over its enums needs an `@unknown default` branch even when it lists every case |
| The `errorMessage` of a failed share held the system's localized description | It is English text of the library, with the system error's domain and code. Branch on the error case or the error code, not on the text |
| `MacNotificationManager.shared.setup()` made the manager the `UNUserNotificationCenterDelegate` | `installDelegate()` before launch ends (see [Notification delegate](index.md#notification-delegate) above). `setup()` is deprecated, and `MacNotificationManager` does not conform to `UNUserNotificationCenterDelegate` |
| `setActionReceivedHandler(_:)`, `setTextInputActionReceivedHandler(_:)` (`onActionReceived`, `onTextInputActionReceived`) | Handlers of `MacNotificationManager.shared.events`. `launchResponse()` returns the response that launched the app. The old receivers are deprecated and their closures are `@MainActor @Sendable`; they are still called, so an app that uses both them and `events` receives each notification response twice |
| `requestPermission` reported a denial as a failure | Unchanged. The new `requestPermission(options:presenter:completion:)` and its `async` form report a denial as `false` |
| `registerCategory(_:)` replaced the categories of the notification center with those the library had registered | The library reads the categories from the system and changes only the one given: the app's own categories stay. The completion comes after the change has been read back; `NotificationDomainError.isCategoryNotReadBack` tells when it was not |
| Any `userInfo` key | The key `com.jonghyunkim.nativetoolkit` is reserved (`invalidUserInfo`): the library adds it to its notifications and removes it from the `userInfo` it returns. Values that are not strings (put there by code outside the library) are left out of the `userInfo` of events |
| A time interval of 0 or less, NaN, or a repeating interval under 60 seconds stopped the process with a system exception | It fails with `invalidTrigger`. `NotificationTrigger.isValid` checks those cases before the call; it does not catch an interval under 1 second, which `show` and `schedule` also refuse with `invalidTrigger` (`update` does not) |
| `cancelScheduled`, `cancelAllScheduled`, `removeDelivered`, `removeAllDelivered` without a completion | They keep that form. A second form with a completion is called after the system's removal call has returned: it tells the order of the calls, not that the system has applied the removal |
| `NotificationRepositoryImpl(center:)` | `NotificationRepositoryImpl()`. The use case types, `NotificationRepositoryImpl`, `NotificationPermissionHelper` and `IconConfiguration.from(json:)` are deprecated |
| `BridgeError`, `Log`, `ClipboardLog` | Removed from the public API: `BridgeError` and `Log` are gone, and `ClipboardLog` is internal |
| A notification operation in a process without an app bundle could stop the process | It fails with `unavailableInProcess`, and touching `MacNotificationManager.shared` alone does not touch the notification center |
| Share | A second share requested before the first one ended, even in the same main-queue turn, completes once with `alreadyInProgress`; the order of the two completions is not guaranteed. A share started while a modal session of the app is open completes without showing the picker: with `noPresenter` from the 2.0.0 forms (`share(content:presenter:anchor:)`, `shareViaService(content:serviceName:presenter:)`), with `noAnchorView` from the 1.x forms. The library waits for the service's result with no timeout. `shareViaService(content:serviceName:presenter:)` and its completion form replace `shareViaService(content:serviceName:)` and `share(content:serviceName:completion:)`, which are deprecated: those run the service at once, without the queue, and fail with `alreadyInProgress` while another share is being shown or performed |
| Releasing the view returned by `makePasteButton` off the main thread stopped the process | It no longer does. Release the view on the main thread: after that, `onPaste` is not called. Released on another thread, one `onPaste` being delivered at that moment can still arrive |
| Calls without a completion from an `async` context | `async` versions with the same names now exist, so such calls need `await` (and `try`) |

Notifications scheduled or shown by 1.x, and the categories it registered, stay after the update: they are listed and can be canceled or removed by identifier, and their responses reach the library's events when the previous delegate does not handle them.

For the scheduled and shown notifications, this holds only when the updated app meets the code signing requirement that macOS saved when 1.x added them. The requirement of an app signed ad hoc names that exact build (its cdhash): when such a 1.x app was replaced by another build signed ad hoc, the updated app listed none of the notifications 1.x had scheduled or shown. The notification permission and the categories stayed, because macOS keeps them by bundle identifier. This is the behavior of macOS, not of the library (seen on macOS 15.8.3 and 26.6.2). An update signed with Developer ID under the same Team was not tested.

The 2.0.0 frameworks carry only an ad-hoc signature and are signed by Embed & Sign: an app signed ad hoc with the Hardened Runtime and Library Validation on cannot load them; see [Code signing and Library Validation](index.md#code-signing-and-library-validation).

New in 2.0.0: a presenter argument (`PresenterSelection`) for dialogs, Share and the notification permission request, `MacDialogManager.show(_:presenter:requestBox:completion:)` with a `DialogRequest`, a request box to cancel a dialog or a clipboard detection, a share anchor, several clipboard change receivers, `MacNotificationManager.isDelegateInstalled`, and a C ABI in a second XCFramework (see [C ABI](index.md#c-abi) above). The per-operation changes are in each feature page's macOS section.

<!-- id: what-to-do-when-you-update -->
## What to do when you update

- **Keep the app's bundle identifier.** Categories and the notification permission belong to the app's bundle identifier; the scheduled and shown notifications also need the code signing requirement above. 2.0.0 changes only the bundle identifier of `MacLibrary.framework`, which does not touch what macOS kept for the app. Change code that looks the framework up by its bundle identifier (`Bundle(identifier:)`).
- **Replace the app in place.** Delete the old `.app` and put the new one where it was. When a copy of the old app stays somewhere else, LaunchServices decides which copy a notification click starts, and it can start the old one.
- **Keep secret values out of your own logs.** `Log` and `ClipboardLog` are no longer public. Where your code logged through them, log through your own `os.Logger`. `ClipboardLog` logged the shape and length of a clipboard value instead of the value, so mark secret values `privacy: .private` yourself.

<!-- id: deprecated-in-2-1-0 -->
## Deprecated in 2.1.0

2.1.0 is source compatible with 2.0. It deprecates the 1.x callback forms below: they still work, the compiler warns where they are used, and a later major version removes them.

| Deprecated | Use instead |
|---|---|
| `MacClipboardManager`: every method with `completion`, which reports `(isSuccess, ...)` | The `async` form, or the callback form with `onResult`, which reports a `Result` with a `ClipboardError`. `onResult` cannot be `nil`: pass `{ _ in }` to ignore the result. For the detections, the callback form takes a `RequestBox`; pass a new `RequestBox()` when you do not cancel |
| `MacShareManager.share(content:completion:)` | `share(content:presenter:anchor:completion:)`, or its `async` form |

<!-- id: fixed-in-2-1-0 -->
## Fixed in 2.1.0

- `MacClipboardManager.readData` (and `ntk_clipboard_read_data_async`) returns the bytes of the first item that has the type, as documented. Before, when the pasteboard held several items with a text type, it returned all of them joined with newlines. Use `read` when you need every item.
- A color of an `IconConfiguration` that starts with `#` and is not six hex digits, such as `"#GG0000"`, is ignored like an unknown name. Before, some of them became another color, mostly black.
- An open panel keeps the `canChooseFiles` and `canChooseDirectories` of the request (the `choose` of the C ABI) in an app built with the macOS 27 SDK. In such an app AppKit changes the two when the allowed types are set, so before, a folder panel with `allowedContentTypes` could let the user choose files.
