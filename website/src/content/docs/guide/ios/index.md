---
title: "iOS"
sidebar:
  order: 1
---

<!-- id: supported-platform-ios-device-arm64-simulator-arm64-x86-64 -->
## Supported platform: iOS (Device: arm64 / Simulator: arm64, x86_64)

The iOS library ships as two XCFrameworks:

| XCFramework | For | Contents |
|---|---|---|
| `ios-native-toolkit-{{lib.ios}}.xcframework` | Swift callers | The Swift API (`IosLibrary.framework`, module `IosLibrary`) and its privacy manifest |
| `ios-native-toolkit-capi-{{lib.ios}}.xcframework` | C, C++, Objective-C and other languages | The C ABI (`IosLibraryCApi.framework`, headers `NativeToolkitC/`). It calls the Swift API and depends on the XCFramework above: embed both |

`dist/{{release}}/ios/include/NativeToolkitC/` holds the same headers as the C ABI XCFramework, for tools that generate bindings from headers.

Requirements:

- The app's minimum deployment target is iOS 18.0 or later
- Xcode 26.3 or later when the app uses the Swift API (Xcode reads the library's Swift interface). An app that uses only the C ABI can be built with any Xcode 26
- The library runs inside a UIKit app. App extensions and command-line tools are not supported
- Both frameworks are dynamic and unsigned. With **Embed & Sign**, Xcode signs them with your app's certificate

Steps:

1. Copy `ios-native-toolkit-{{lib.ios}}.xcframework` to the `Frameworks` folder (create it if needed) under your Xcode project. For the C ABI, copy `ios-native-toolkit-capi-{{lib.ios}}.xcframework` there too.
2. Open the target project in Xcode 26.3 or later (any Xcode 26 for an app that uses only the C ABI) and select your app target in **Project Navigator**.
3. Open the **General** tab and click **+** in **Frameworks, Libraries, and Embedded Content**.
4. Select **Add Other...** → **Add Files...** and add the XCFramework (or both XCFrameworks) from `Frameworks/`.
5. Set the embed option of each XCFramework to **Embed & Sign**. Xcode finds the frameworks and headers of an XCFramework added here by itself: `Framework Search Paths` does not need an entry.
6. Verify that Team is correctly configured in **Signing & Capabilities**.
7. Run **Product** → **Clean Build Folder**, then build and run with **Run**.
8. Integration is complete if the app launches without errors.

<!-- id: privacy-manifest -->
### Privacy manifest

`IosLibrary.framework` carries a privacy manifest (`PrivacyInfo.xcprivacy`). It declares the file timestamp API with reason `C617.1` and no collected data or tracking. Xcode merges it into your app's privacy report when you archive.

<!-- id: notification-delegate -->
### Notification delegate

Notification events (taps, actions, text input, the Settings app's link) and notifications shown while the app is in the foreground need the library's `UNUserNotificationCenter` delegate. Install it on the main thread before launch ends, in `application(_:didFinishLaunchingWithOptions:)` (a SwiftUI app can do it in `App.init`):

- Swift API: `IosNotificationManager.installDelegate()`
- C ABI: `ntk_notification_install()`, from your app's native code. A runtime that starts its own code after launch (a game engine's scripts, a Dart isolate) is too late: a tap that launched the app would be lost

The library keeps the delegate that was set before and forwards to it: a notification the library did not create goes to that delegate when it implements the method. Do not set another `UNUserNotificationCenter` delegate afterwards, or the library stops receiving events. See the iOS section of [Notification](notification.md).

<!-- id: c-abi -->
### C ABI

The C ABI is for apps that call the library from C, C++, Objective-C or another language. A Swift app calls the Swift API directly.

- Include the headers from the framework, `#include <IosLibraryCApi/NativeToolkitC/Notification.h>`, or put `dist/{{release}}/ios/include` on the header search path and write `#include <NativeToolkitC/Notification.h>`. Objective-C with modules enabled can write `@import IosLibraryCApi;`
- Every function may be called from any thread, except `ntk_notification_install` (main thread only), and none waits for the main thread. Completions, events and the `release` of an accepted call come asynchronously on the main queue, which may not be a thread your runtime created: in Dart use `NativeCallable.listener`, not `NativeCallable.isolateLocal`. (A call rejected at the entry returns its error and calls `release` on the calling thread before it returns)
- Dialogs, Share, the notification settings screen and a notification permission request that has not been answered yet need a scene in the foreground; called while the app is in the background they complete with `NOT_FOREGROUND`. On an iPad that shows several windows of the app side by side, which window they appear on is not decided; the Swift API takes a presenter for that
- Reading what another app put on the clipboard (`ntk_clipboard_read_async`, `ntk_clipboard_read_data_async`) can make iOS ask the user for permission to paste, and the app's main thread stops until the user answers. To keep the main thread running, use `ntk_clipboard_load_item_async`, which does not stop it and can be canceled with `ntk_clipboard_cancel_load`
- Strings are NUL-terminated UTF-8. `ntk_last_system_code()` is always 0 on iOS

Each feature page's iOS section has a C ABI part with the functions, the threads and the errors.

<!-- id: crash-reports -->
### Crash reports

In a crash report of your app, the library's lines show addresses instead of functions. The release carries the debug symbols (dSYM) that turn them into functions and lines.

1. Download `native-toolkit-{{release}}-symbols-ios.zip` from [the release](https://github.com/kimjh4941/native-toolkit/releases/tag/{{release}}), of the same release as the XCFramework in your app, and unzip it. `ios-arm64` is for devices and `ios-arm64_x86_64-simulator` for the simulator.
2. Go to the folder of the dSYMs, `cd native-toolkit-{{release}}-symbols-ios/ios-arm64`, and compare the UUIDs: the one of `IosLibrary` under "Binary Images" in the report must be one of those that `dwarfdump --uuid IosLibrary.framework.dSYM` prints.
3. In that folder, ask for the lines with the load address of `IosLibrary` (the first address of its line under "Binary Images") and the addresses of the frames:

   ```bash
   xcrun atos -arch arm64 -o IosLibrary.framework.dSYM/Contents/Resources/DWARF/IosLibrary -l <load address> <address>...
   ```

For a frame of `IosLibraryCApi`, use `IosLibraryCApi.framework.dSYM`. A service that collects crash reports takes the same dSYMs. The folders of the source files in them are replaced by `x`s; the file names and the lines are the real ones, and the source is in the repository at the tag of the release.
