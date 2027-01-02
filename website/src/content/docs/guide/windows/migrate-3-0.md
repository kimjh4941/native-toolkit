---
title: "Migrating the Windows library to 3.0.0"
sidebar:
  order: 3
---

3.0.0 changes the numbers of the errors, so that `NTK_<FEATURE>_ERROR_<NAME>` has the same number on Windows, Android, iOS and macOS. The names do not change. It also moves to Windows App SDK 2, which every app has to follow (see [Windows App SDK 2](#windows-app-sdk-2)). Rebuild your app with the headers and the library of 3.0.0 together: do not put the new DLL next to an app built with the 2.x headers, and do not mix the headers and the static library of two versions. `ntk_version()` reports major version 3.

<!-- id: error-numbers -->
## Error numbers

Code that compares names, such as `NTK_CLIPBOARD_ERROR_BUSY` or `Clipboard::ErrorCode::Busy`, only has to be rebuilt. Change code that holds the numbers themselves:

- A binding in another language that copies them, for example a C# `enum` for P/Invoke
- Numbers your app saved to a file, or sends to a log or a server
- A comparison with a literal, for example `error == 2`

**An old number can now mean something else.** In the Dialog feature, 2 was "canceled" and is now "not initialized".

The C ABI and the C++ enumerations use the same numbers. `NONE` stays 0 in every feature, and the numbers that are not in these tables did not change.

<!-- id: dialog-error-numbers -->
### Dialog

| C ABI (`NTK_DIALOG_ERROR_`) | C++ (`Dialog::ErrorCode`) | 2.x | 3.0.0 |
|---|---|---|---|
| `NOT_INITIALIZED` | `NotInitialized` | — | 2 |
| `NOT_SUPPORTED` | `NotSupported` | — | 3 |
| `UNKNOWN` | `Unknown` | 5 | 4 |
| `OUT_OF_MEMORY` | `OutOfMemory` | — | 5 |
| `CANCELED` | `Canceled` | 2 | 6 |
| `BUFFER_TOO_SMALL` | `BufferTooSmall` | 3 | 11 |
| `SYSTEM_ERROR` | `SystemError` | 4 | 12 |

<!-- id: notification-error-numbers -->
### Notification

| C ABI (`NTK_NOTIFICATION_ERROR_`) | C++ (`Notification::ErrorCode`) | 2.x | 3.0.0 |
|---|---|---|---|
| `INVALID_PARAMETER` | `InvalidParameter` | 7 | 1 |
| `NOT_INITIALIZED` | `NotInitialized` | 1 | 2 |
| `NOT_SUPPORTED` | `NotSupported` | 8 | 3 |
| `UNKNOWN` | `Unknown` | — | 4 |
| `OUT_OF_MEMORY` | `OutOfMemory` | — | 5 |
| `DISABLED` | `Disabled` | 2 | 21 |
| `INVALID_PAYLOAD` | `InvalidPayload` | 3 | 22 |
| `PROGRESS_NOT_FOUND` | `ProgressNotFound` | 4 | 23 |
| `HRESULT_FAILURE` | `HResultFailure` | 5 | 24 |
| `BADGE_FAILED` | `BadgeFailed` | 6 | 25 |

<!-- id: clipboard-error-numbers -->
### Clipboard

| C ABI (`NTK_CLIPBOARD_ERROR_`) | C++ (`Clipboard::ErrorCode`) | 2.x | 3.0.0 |
|---|---|---|---|
| `NOT_SUPPORTED` | `NotSupported` | 16 | 3 |
| `UNKNOWN` | `Unknown` | 19 | 4 |
| `OUT_OF_MEMORY` | `OutOfMemory` | 8 | 5 |
| `CANCELED` | `Canceled` | 15 | 27 |
| `BUSY` | `Busy` | 3 | 32 |
| `EMPTY` | `Empty` | 4 | 33 |
| `FORMAT_UNAVAILABLE` | `FormatUnavailable` | 5 | 34 |
| `INVALID_DATA` | `InvalidData` | 6 | 35 |
| `BUFFER_TOO_SMALL` | `BufferTooSmall` | 7 | 36 |
| `ACCESS_DENIED` | `AccessDenied` | 9 | 37 |
| `HISTORY_DISABLED` | `HistoryDisabled` | 10 | 38 |
| `ITEM_DELETED` | `ItemDeleted` | 11 | 39 |
| `MONITOR_REGISTER_FAILED` | `MonitorRegisterFailed` | 12 | 40 |
| `PARTIAL_STATE` | `PartialState` | 13 | 41 |
| `WRONG_THREAD` | `WrongThread` | 14 | 42 |
| `NOT_FOREGROUND` | `NotForeground` | 17 | 43 |
| `WRONG_APARTMENT` | `WrongApartment` | 18 | 44 |

<!-- id: windows-app-sdk-2 -->
## Windows App SDK 2

The library now uses Windows App SDK 2.7.2. It used 1.7, which Microsoft stopped supporting on March 18, 2026. Every app has to do this:

1. Remove `Microsoft.WindowsAppSDK` 1.7 from your project. The two packages of the library now depend on `Microsoft.WindowsAppSDK.Foundation` and `Microsoft.WindowsAppSDK.Runtime`, which NuGet restores. If your app uses other parts of the Windows App SDK, such as WinUI 3, add `Microsoft.WindowsAppSDK` 2.7.2 yourself.
2. If your app uses notifications, make sure that the PCs that run it have the Windows App Runtime 2.7.2 or a later 2.x. Microsoft has the installer on [Latest Windows App SDK downloads](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/downloads).

An app without package identity also has to do this:

1. Replace the `Microsoft.WindowsAppRuntime.Bootstrap.dll` next to your executable with the one of 2.7.2. With the DLL of 1.7, loading the runtime 2 fails: the error is `HResultFailure` (`NTK_NOTIFICATION_ERROR_HRESULT_FAILURE`) and the system code is `0x80670016`.
2. Pass `0x00020000` as the version of the runtime:

```cpp
// 2.x
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00010007 });
// 3.0.0
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00020000 });
```

```c
/* 2.x */
ntk_notification_error error = ntk_notification_runtime_initialize(0x00010007u, &runtime);
/* 3.0.0 */
ntk_notification_error error = ntk_notification_runtime_initialize(0x00020000u, &runtime);
```

**Passing the old version is not an error on a PC that has the runtime 1.7.** The app then runs on 1.7, which no longer gets security fixes. It fails only where 1.7 is not installed, so search your code for `0x00010007`.

<!-- id: deprecated-in-3-0-0 -->
## Deprecated

`BUFFER_TOO_SMALL` (Dialog and Clipboard) and `INVALID_PAYLOAD` (Notification) are deprecated, in C and in C++. The library never returns them, so remove the comparison. A later major version removes the names.

<!-- id: changed-behavior -->
## Changed behavior

| | 2.x | 3.0.0 |
|---|---|---|
| A Dialog function of the C ABI runs out of memory | `NTK_DIALOG_ERROR_UNKNOWN` | `NTK_DIALOG_ERROR_OUT_OF_MEMORY` |
| A Notification function of the C ABI runs out of memory | `NTK_NOTIFICATION_ERROR_HRESULT_FAILURE` | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` |
| `systemCode` and `ntk_last_system_code()` of a Clipboard or Notification failure for which the library has no value from Windows | The number of the error itself | 0. Read the error, not the system code |
| `ntk_last_system_code()` after a Clipboard function of the C ABI runs out of memory | 8 | `NTK_SYSTEM_CODE_E_OUTOFMEMORY` (`0x8007000E`) |
| Debug lines of the library | Always written to the debugger output | Written only when the environment variable `NATIVE_TOOLKIT_LOG` is `debug` (see [Debug log](index.md#debug-log)). Errors are written as before |
| The message of an alert and the texts of a notification in the debug lines | Written | Never written |
| A global function named `DLog` or `DFLog` in an app that uses the static library | Can clash with the one of the library | Does not clash |
