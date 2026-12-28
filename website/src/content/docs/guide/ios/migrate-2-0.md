---
title: "Migrating the iOS library to 2.0.0"
sidebar:
  order: 2
---

2.0.0 is not source compatible with 1.x. The module name stays `IosLibrary`, so `import IosLibrary` does not change. Code written against 1.x has to change where it uses the following:

| 1.x | 2.0.0 |
|---|---|
| Framework bundle id `ios.library.IosLibrary` | `com.jonghyunkim.nativetoolkit.IosLibrary` |
| Completion handlers without isolation | The completions of Dialog, Share and Notification, and the button callbacks and `textFields` of dialogs, are `@MainActor @Sendable` and come on the main thread. `NotificationActionHandler` and `NotificationTextInputActionHandler` are `@Sendable`. The Clipboard completions do not change. The library is built in the Swift 6 language mode |
| `ShareRepository` and `NotificationRepository` of your own | Both protocols require `Sendable`. `ShareRepository.present(content:)` becomes `present(content:presenter:)`, and `NotificationRepository.openNotificationSettings()` becomes `async -> Bool`: an implementation of the 1.x signatures no longer compiles. `NotificationRepository` adds `enqueueCategoryChange(_:completion:)`, with a default implementation |
| `NotificationRepositoryImpl(center:)` | `NotificationRepositoryImpl()` (the only value it took was `.current()`) |
| `IosDialogManager.getRootViewController()` callable from any context | It is `@MainActor`: a synchronous nonisolated context cannot call it |
| `content` of `show`, `update` and `schedule` of notifications | The parameter is `sending`. In the Swift 6 language mode (or with complete concurrency checking), content that is still used after the call does not compile; build a new `NotificationContent` per call |
| `NotificationError` and `ShareError` cases that carry any `Error` | Cases with a `FailureDetail`, some cases removed and some added. An exhaustive `switch` over them no longer compiles. Dialogs report `DialogError` |
| `IosNotificationManager.setup()` | `IosNotificationManager.installDelegate()` before launch ends (see Notification delegate above). `setup()` is deprecated |
| `onActionReceived`, `onTextInputActionReceived` | `IosNotificationManager.shared.responses.addListener`, with several listeners and events kept until one registers. `launchResponse()` returns the notification that launched the app. The two properties are deprecated |
| `IosNotificationManager` conforms to `UNUserNotificationCenterDelegate` | It does not; the library's delegate is internal |
| `userNotificationCenter(_:openSettingsFor:)` (the Settings app's link to your app's notification settings) opened the Settings app | The library does not open anything; the request reaches `IosNotificationManager.shared.settingsRequests` as an event, and your app shows its own settings screen |
| Calls without a completion from an `async` context | `async` versions with the same names now exist, so such calls need `await` (and `try`) |
| Any `userInfo` value | Values must be property-list types (`NSNull` and `NSURL` are rejected). The key `com.jonghyunkim.nativetoolkit` is reserved: the library adds it to its notifications and removes it from the `userInfo` it returns |
| Registering a category with an identifier already registered could keep both | The new category replaces the old one |
| `Log` | Deprecated. The library logs through `os.Logger` and keeps secret values private |
| `NotificationPermissionHelper`, `NotificationCategoryOptions.allowAnnouncement` | Deprecated. In place of `NotificationPermissionHelper`, use `IosNotificationManager.requestPermission(options:presenter:)`. `allowAnnouncement` has no effect (iOS ignores it since iOS 15) |
| `errorMessage` of notification operations, of a dialog or a share sheet that fails to show, and of a failed share activity | A fixed English text, for example `"Notification permission was denied."`. Branch on the error case or the error code, not on the text |
| Swift API only | A C ABI in a second XCFramework (see C ABI above) |

Notifications scheduled or shown by 1.x, and the categories it registered, stay after the update: they are listed and can be canceled or removed by identifier, and their taps and actions reach the library's listener when no previous delegate handles them.

New in 2.0.0: a presenter argument for dialogs, Share, the notification permission request and the notification settings screen; a request box to cancel a dialog or an asynchronous clipboard load; `IosDialogManager.show(_:)` with a `DialogRequest`. The per-operation changes are in each feature page's iOS section.

<!-- id: deprecated-in-2-1-0 -->
## Deprecated in 2.1.0

2.1.0 is source compatible with 2.0. It deprecates the 1.x callback forms below: they still work, the compiler warns where they are used, and a later major version removes them.

| Deprecated | Use instead |
|---|---|
| `IosDialogManager`: `showAlert`, `showConfirmDialog`, `showDestructiveDialog`, `showTextInputDialog`, `showLoginDialog` | The `async` form of `show(_:presenter:requestBox:completion:)`, or its callback form, with `DialogRequest` `.alert`, `.confirm`, `.destructive`, `.textInput`, `.login` in the same order |
| `IosClipboardManager`: every method with `completion` that reports `(isSuccess, ...)` | The `async` form, or the callback form with `onResult`, which reports a `Result` with a `ClipboardError`. For `loadItem`, the callback form takes a `RequestBox`, and `cancelLoad(_:)` replaces `ClipboardLoadToken` |
| `IosNotificationManager`: `show`, `update`, `schedule` and `setBadgeCount` with `completion` | The `async` form |
| `IosNotificationManager.requestPermission(options:completion:)` | `requestPermission(options:presenter:completion:)`, or the `async` form |
| `IosShareManager.share(content:completion:)` | `share(content:presenter:completion:)`, or the `async` form |

Two of the replacements report differently:

- **Dialogs.** `completion` of the deprecated methods came when the dialog was presented, and a button closure came later. `show` reports once, when the request ends: the pressed button in `DialogAnswer`, or a `DialogError` when the dialog could not be shown or was closed without a press.
- **Notification permission.** The deprecated form reports a denial as `isSuccess == false`, as it does a failure. The replacements report a denial as `false`, and a failure as a `NotificationError`.

`showActionSheet` and `showDialog` of `IosDialogManager` are not deprecated: only they can choose where the iPad popover points, or take your own `UIAlertAction`s.

<!-- id: fixed-in-2-1-0 -->
## Fixed in 2.1.0

- A dialog requested with a `show...` method or with `.firstActiveScene` while another dialog or a share sheet was still appearing was reported as failed (`completion(false, "Failed to present the dialog")`, or `DialogError.presentationFailed`), although it was then shown, and its answer was lost. It is now reported when it is shown, and it answers.
