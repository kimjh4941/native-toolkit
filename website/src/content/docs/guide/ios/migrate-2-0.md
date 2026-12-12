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
