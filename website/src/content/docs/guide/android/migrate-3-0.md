---
title: "Migrating the Android library to 3.0.0"
sidebar:
  order: 3
---

3.0.0 hides classes that were never meant for apps, and deprecates what remains of the 1.x API. An app that uses only the managers (`AndroidDialogManager`, `AndroidNotificationManager`, `AndroidShareManager`, `AndroidClipboardManager`) and the types of their parameters and results does not have to change for this, but notifications now report a missing permission (see [Changed behavior](#changed-behavior)). The functions of the C ABI do not change; `ntk_version()` reports major version 3.

<!-- id: no-longer-public -->
## No longer public

These were internal parts of the library that Kotlin code could see. They are `internal` now:

| Was public | Use instead |
|---|---|
| The repositories and ports: `ClipboardRepository`, `ShareRepository`, `NotificationCommandRepository`, their `...RepositoryImpl` classes, and the other types of the `application.port` packages | The managers |
| The constructors of the use cases that take a repository, for example `ShowNotificationUseCase(repository)` and `NotificationUseCases(repository)` | The manager's method of the same name, for example `AndroidNotificationManager.show`. A repository of your own can no longer be passed in |
| `ShowDialogUseCase`, `CancelDialogUseCase` | `AndroidDialogManager.show` / `cancel` |
| `ShareForSelectionUseCase`, `CancelShareSelectionUseCase`, `ShareTextWithActionsUseCase` | `AndroidShareManager.shareForSelection` / `cancelShareSelection` / `shareTextWithActions` |
| `RequestNotificationPermissionUseCase`, `CancelNotificationPermissionRequestUseCase`, `CanScheduleExactAlarmsUseCase`, `OpenNotificationSettingsUseCase` | `AndroidNotificationManager.requestPermission` / `cancelPermissionRequest` / `canScheduleExactAlarms` / `openSettings` |
| `BuildNotificationUseCase`, `StartForegroundNotificationUseCase`, `UpdateForegroundNotificationUseCase`, `StopForegroundNotificationUseCase` | For a progress notification, `AndroidNotificationManager.startProgress` / `updateProgress` / `completeProgress` / `stopProgress`. For a foreground service of your own, build its notification with AndroidX `NotificationCompat` |
| `ProgressForegroundService`, `ProgressForegroundServiceIntents` | The progress methods of `AndroidNotificationManager`. The service keeps its name in the manifest |

`MainPoster`, `ForegroundActivityTracker`, `RequestIds` and `LogRedaction` are shared by the modules of the library. Kotlin code that uses them no longer compiles.

<!-- id: deprecated-in-3-0-0 -->
## Deprecated

These still work, the compiler warns where they are used, and a later major version removes them:

| Deprecated | Use instead |
|---|---|
| `ClipboardUseCases(context)` | `AndroidClipboardManager.getInstance(context)`, with the same operation names |
| `ShareUseCases(context)` | `AndroidShareManager.getInstance(context)`, with the same operation names |
| `NotificationUseCases(context)` | `AndroidNotificationManager.getInstance(context)`, with the same operation names |
| `ClipboardChangeMonitor` | `AndroidClipboardManager.startObserving` / `stopObserving` and `changes` |
| `AndroidDialogFragment` and its listeners | `AndroidDialogManager.getInstance(context).show(request)` with a `DialogRequest`. No Activity or `FragmentManager` is passed in, and one result says how the request ended |
| `ProgressForegroundNotifications` | `AndroidNotificationManager.startProgress` / `updateProgress` / `completeProgress` / `stopProgress` |
| `NotificationPermissionHelper`: `hasPermission`, `areNotificationsEnabled`, `canScheduleExactAlarms`, `requestPermission` | The methods of the same name of `AndroidNotificationManager`. The result of `requestPermission` is a `PermissionRequestResult`, and no Activity is needed |
| `NotificationPermissionHelper`: `openNotificationSettings`, `openAppDetailsSettings`, `openExactAlarmSettings` | `AndroidNotificationManager.openSettings` with `NotificationSettingsTarget.NOTIFICATIONS`, `APP_DETAILS` or `EXACT_ALARM` |

`shouldShowPermissionRationale` and `canRequestPermission` of `NotificationPermissionHelper` are not deprecated.

<!-- id: changed-behavior -->
## Changed behavior

When the notification permission is missing or the app's notifications are off, `AndroidNotificationManager` now says so. Before, these calls succeeded and nothing appeared:

| | Before 3.0.0 | 3.0.0 |
|---|---|---|
| `show`, `update` | Succeed | Fail with `NotificationDomainError.PermissionDenied` |
| `schedule` with a time that has already passed | Succeeds | Fails with `NotificationDomainError.PermissionDenied`. An earlier schedule with the same ID and tag stays |
| `manager.shown` when a scheduled notification fires | Reported | Not reported |

Handle the failure where you call `getOrThrow()`, or check `hasPermission()` and `areNotificationsEnabled()` first. A schedule for a future time still succeeds without the permission, which is checked when the notification fires. The C ABI already returned `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` for `show`, `update` and a past time; its shown event changes in the same way.

`schedule` with a time that has already passed now also cancels an earlier schedule with the same ID and tag. Before, the earlier notification could still appear later.

The library no longer writes its debug lines to logcat by default. See [Debug log](index.md#debug-log) for how to turn them on; warnings and errors are logged as before.

The AAR no longer contains the layout `fragment_native_dialog` and the string `hello_blank_fragment`, which the library never used.
