---
title: "macOS"
sidebar:
  order: 1
---

<!-- id: supported-platform-macos-arm64-x86-64 -->
## Supported platform: macOS arm64, x86_64

The macOS library ships as two XCFrameworks:

| XCFramework | For | Contents |
|---|---|---|
| `mac-native-toolkit-{{lib.macos}}.xcframework` | Swift callers | The Swift API (`MacLibrary.framework`, module `MacLibrary`) |
| `mac-native-toolkit-capi-{{lib.macos}}.xcframework` | C, C++, Objective-C and other languages | The C ABI (`MacLibraryCApi.framework`, headers `NativeToolkitC/`). It calls the Swift API and depends on the XCFramework above: embed both |

`dist/{{release}}/mac/include/NativeToolkitC/` holds the same headers as the C ABI XCFramework, for tools that generate bindings from headers.

Requirements:

- The app's minimum deployment target is macOS 15.0 or later. The library was tested on macOS 15.8.3 and macOS 26.7.5. Other versions it supports (15.0 to 15.8.2, and 26 versions other than 26.7.5) were not tested. macOS 27 was not tested; support for it is planned for a later release
- Xcode 26.3 or later when the app uses the Swift API (Xcode reads the library's Swift interface). An app that uses only the C ABI can be built with any Xcode 26. The XCFrameworks in `dist/{{release}}/mac/` were built with Xcode 26.6
- The library runs inside an app (an `.app` bundle with `NSApplication` running the main run loop). In a process without an app bundle, such as a command-line tool, the notification operations fail instead of touching the notification center
- Both frameworks are dynamic, universal (arm64 and x86_64) and versioned bundles with symbolic links (see step 1). They carry only the linker's ad-hoc signature and no Team ID. With **Embed & Sign**, Xcode signs them again with your app's certificate
- Unlike the iOS library, the macOS frameworks carry no privacy manifest (`PrivacyInfo.xcprivacy`)

Steps:

1. Copy `mac-native-toolkit-{{lib.macos}}.xcframework` to the `Frameworks` folder (create it if needed) under your Xcode project. For the C ABI, copy `mac-native-toolkit-capi-{{lib.macos}}.xcframework` there too. Copy with Finder, `cp -R` or `ditto`, which keep the symbolic links inside the frameworks; a tool that replaces them with copies of the files breaks the frameworks, and signing then fails with `bundle format is ambiguous (could be app or framework)`. To check a copy, `ls -l Frameworks/mac-native-toolkit-{{lib.macos}}.xcframework/macos-arm64_x86_64/MacLibrary.framework/Versions/Current` shows `Current -> A`.
2. Open the target project in Xcode 26.3 or later (any Xcode 26 for an app that uses only the C ABI) and select your app target in **Project Navigator**.
3. Open the **General** tab and click **+** in **Frameworks, Libraries, and Embedded Content**.
4. Select **Add Other...** → **Add Files...** and add the XCFramework (or both XCFrameworks) from `Frameworks/`.
5. Set the embed option of each XCFramework to **Embed & Sign**. Xcode finds the frameworks and headers of an XCFramework added here by itself: `Framework Search Paths` does not need an entry.
6. Verify that Team is correctly configured in **Signing & Capabilities**, and read [Code signing and Library Validation](#code-signing-and-library-validation) below.
7. Run **Product** → **Clean Build Folder**, then build and run with **Run**.
8. Integration is complete if the app launches without errors.

For Unity, see the `unity-native-plugin` repository.

The library was checked from Swift (the sample app), from C and Objective-C test apps, and from Unity through `unity-native-plugin`. Flutter, Rust, Godot and other environments were not tested.

<!-- id: code-signing-and-library-validation -->
### Code signing and Library Validation

With the Hardened Runtime on, Library Validation lets the app load only frameworks signed by Apple or by the app's own Team. Which signature the app has decides whether the two frameworks load:

| The app | Hardened Runtime | Result |
|---|---|---|
| Signed with your Team's certificate (the frameworks too, by Embed & Sign) | On | Loads. Use this for release |
| Signed ad hoc ("Sign to Run Locally"), which has no Team ID | Off | Loads |
| Signed ad hoc | On, with the entitlement `com.apple.security.cs.disable-library-validation` | Loads |
| Signed ad hoc | On, without that entitlement | **Does not launch**: dyld refuses to load the frameworks because the app and the frameworks have different Team IDs, and the app stops at launch with a crash report |

During development without a Team, turn the Hardened Runtime off or add `com.apple.security.cs.disable-library-validation`. For release, sign the app and both frameworks with the same Team's certificate and keep Library Validation on. What was checked: an app and both frameworks signed with one Team's Apple Development certificate, with the Hardened Runtime on, load and run. Signing with a Developer ID certificate and notarization were not checked.

In a sandboxed app (App Sandbox), the following was checked through the C ABI: installing the notification delegate and adding a listener, creating, writing, reading and removing a named pasteboard, showing and canceling an alert, and an open panel whose chosen path was read later, followed by a Share picker. The rest (showing notifications, the general pasteboard, the save panel, named share services) was not checked in a sandbox. The open and save panels need the user-selected file entitlement; see the macOS section of [Dialog](dialog.md#macdialogmanager).

<!-- id: notification-delegate -->
### Notification delegate

Notification events (clicks, action buttons, text input replies, the system's request to show the app's own notification settings) and notifications shown while the app is active need the library's `UNUserNotificationCenter` delegate. Install it on the main thread before launch ends: in `main`, in a SwiftUI `App.init`, or by `applicationWillFinishLaunching(_:)` of your application delegate:

- Swift API: `MacNotificationManager.shared.installDelegate()`
- C ABI: `ntk_notification_install()`, from your app's native code. A runtime that starts its own code after launch (a game engine's scripts, a Dart isolate) is too late for the response that launched the app: that response then arrives as an ordinary event, not as the launch response

The library keeps the delegate that was set before and forwards to it: a notification the library did not create goes to that delegate when it implements the method. Set your own delegate before installing the library's, and do not set another `UNUserNotificationCenter` delegate afterwards, or the library stops receiving events. See the macOS section of [Notification](notification.md#installing-the-delegate).

<!-- id: c-abi -->
### C ABI

The C ABI is for apps that call the library from C, C++, Objective-C or another language. A Swift app calls the Swift API directly.

- Include the headers from the framework, `#include <MacLibraryCApi/NativeToolkitC/Notification.h>`, or put `dist/{{release}}/mac/include` on the header search path and write `#include <NativeToolkitC/Notification.h>`. Objective-C with modules enabled can write `@import MacLibraryCApi;`
- Every function may be called from any thread, except `ntk_notification_install` (main thread only), and none waits for the main thread. Completions, events and the `release` of an accepted call come asynchronously on the main queue (the completion of a dialog canceled with `ntk_dialog_cancel` is delivered on the main thread through the main run loop, not through the main queue). The main queue may not be a thread your runtime created: in Dart use `NativeCallable.listener`, not `NativeCallable.isolateLocal`. A call rejected at the entry returns its error and calls `release` on the calling thread before it returns
- The app's main thread must run its run loop, as an AppKit app's does. While a dialog or panel of the library is open, the main queue keeps running, so other completions arrive. A modal session that your app starts from inside a `DispatchQueue.main.async` block holds the main queue, and the library's completions wait until it closes (they are not lost)
- Dialogs, open and save panels, and Share need the app in front: the app is active and has a key window (or else a main window) that is visible, not minimized and on the active Space. Otherwise they complete with `NOT_FOREGROUND`. An app with no window (a menu bar app) cannot show them through the C ABI; the Swift API can show dialogs without a window. Share always appears on the content view of that window. The notification permission request and the notification settings screen do not need the app in front
- Reading what another app put on the general pasteboard can make macOS ask the user whether to allow the paste (macOS 15.4 and later). The main thread keeps running while macOS asks. A refused read reads as empty, not as an error; see the macOS section of [Clipboard](clipboard.md#privacy-what-macos-may-ask)
- In a process without an app bundle, every notification function that can reach the notification center (all but the readers, the `_free` functions, the content builder's setters and `ntk_notification_listener_remove`) returns `NOT_SUPPORTED`. `ntk_notification_install` checks the thread first: off the main thread it returns `WRONG_THREAD`, with or without an app bundle
- Strings are NUL-terminated UTF-8. `ntk_last_system_code()` is always 0 on macOS

Known limits:

- A notification identifier that contains U+0000 (only a notification added without the library can have one) and a Share service title that contains U+0000 were not tested and are not supported.
- A clipboard type identifier that contains U+0000 (put on the pasteboard by another app) is reported with U+FFFD in its place, and `ntk_clipboard_read_data_async` cannot read that type.

Each feature page's macOS section has a C ABI part with the functions, the threads and the errors.

<!-- id: crash-reports -->
### Crash reports

In a crash report of your app, the library's lines show addresses instead of functions. The release carries the debug symbols (dSYM) that turn them into functions and lines.

1. Download `native-toolkit-{{release}}-symbols-mac.zip` from [the release](https://github.com/kimjh4941/native-toolkit/releases/tag/{{release}}), of the same release as the XCFramework in your app, and unzip it. The dSYMs hold both arm64 and x86_64; for a report of an Intel Mac, write `-arch x86_64` below.
2. Go to the folder of the dSYMs, `cd native-toolkit-{{release}}-symbols-mac/macos-arm64_x86_64`, and compare the UUIDs: the one of `MacLibrary` under "Binary Images" in the report must be one of those that `dwarfdump --uuid MacLibrary.framework.dSYM` prints.
3. In that folder, ask for the lines with the load address of `MacLibrary` (the first address of its line under "Binary Images") and the addresses of the frames:

   ```bash
   xcrun atos -arch arm64 -o MacLibrary.framework.dSYM/Contents/Resources/DWARF/MacLibrary -l <load address> <address>...
   ```

For a frame of `MacLibraryCApi`, use `MacLibraryCApi.framework.dSYM`. A service that collects crash reports takes the same dSYMs. The folders of the source files in them are replaced by `x`s; the file names and the lines are the real ones, and the source is in the repository at the tag of the release.
