---
title: "native-toolkit Manual"
---

<!-- id: purpose-of-this-manual -->
## Purpose of this manual

- Summarize setup steps and practical operation notes that are hard to cover with generated docs alone (Dokka / DocC / Doxygen)

<!-- id: generated-documentation-api-references -->
## Generated documentation (API references)

- On this site, open them from **API reference** in the sidebar. They are the ones of the version you are reading.
- Android: Dokka for the Kotlin API, Doxygen for the C ABI
- iOS and macOS: DocC for the Swift API, Doxygen for the C ABI
- Windows: Doxygen, one for the C++ API and one for the C ABI

<!-- id: download -->
## Download

1. Open [the release {{release}} on GitHub](https://github.com/kimjh4941/native-toolkit/releases/tag/{{release}}) and download `SHA256SUMS` and the zip of your OS: `native-toolkit-{{release}}-android.zip`, `-ios.zip`, `-mac.zip` or `-windows.zip`.
2. Check the zip in the folder you downloaded both to. It must say `OK`:

   ```bash
   # macOS
   shasum -a 256 --ignore-missing -c SHA256SUMS
   # Linux
   sha256sum --ignore-missing -c SHA256SUMS
   ```

   On Windows, compare the output of `Get-FileHash native-toolkit-{{release}}-windows.zip` in PowerShell with the line in `SHA256SUMS`.
3. Unzip it. The folder in it, for example `native-toolkit-{{release}}-android`, is what this manual calls `dist/{{release}}/android/`.

The repository has the same files in `dist/{{release}}/`. The releases up to 1.15.0 have no zips: take theirs from `dist/` at the tag of the release.

<!-- id: artifact-locations-distversion -->
## Artifact locations (`dist/<version>/`)

- Android (Kotlin API): `dist/{{release}}/android/android-native-toolkit-{{lib.android}}.aar`
- Android (C ABI): `dist/{{release}}/android/android-native-toolkit-capi-{{lib.android}}.aar`, headers in `dist/{{release}}/android/include/NativeToolkitC/`
- Android (Maven repository with both AARs, POMs and Gradle Module Metadata): `dist/{{release}}/android/m2/`
- iOS (Swift API): `dist/{{release}}/ios/ios-native-toolkit-{{lib.ios}}.xcframework`
- iOS (C ABI): `dist/{{release}}/ios/ios-native-toolkit-capi-{{lib.ios}}.xcframework`, headers also in `dist/{{release}}/ios/include/NativeToolkitC/`
- Windows (C++ API): `dist/{{release}}/windows/windows-native-toolkit-{{lib.windows}}.nupkg`
- Windows (C ABI): `dist/{{release}}/windows/windows-native-toolkit-capi-{{lib.windows}}.nupkg`
- macOS (Swift API): `dist/{{release}}/mac/mac-native-toolkit-{{lib.macos}}.xcframework`
- macOS (C ABI): `dist/{{release}}/mac/mac-native-toolkit-capi-{{lib.macos}}.xcframework`, headers also in `dist/{{release}}/mac/include/NativeToolkitC/`

<!-- id: native-toolkit -->
## Native Toolkit

- native-toolkit is a toolkit for using native platform features in a unified way.
- The package includes native plugins and samples for Android / iOS / Windows / macOS, and native platform features are available through singleton APIs.

<!-- id: version -->
## Version

<!-- id: 1150 -->
### 1.15.0

- The macOS library is 2.0.0: Swift 6 concurrency annotations, new error cases, dialogs that no longer stop the main queue, a notification delegate installed at launch, notification events, request cancellation and a C ABI. `UnityMacPlugin` is removed. See [Migrating the macOS library to 2.0.0](guide/macos/migrate-2-0.md).

<!-- id: 1140 -->
### 1.14.0

- The iOS library is 2.0.0: Swift 6 concurrency annotations, new error cases, a notification delegate installed at launch, notification events, request cancellation and a C ABI. See [Migrating the iOS library to 2.0.0](guide/ios/migrate-2-0.md).

<!-- id: 1130 -->
### 1.13.0

- The Android library is 2.0.0: new package names, per-feature managers and a C ABI. See [Migrating the Android library to 2.0.0](guide/android/migrate-2-0.md).

<!-- id: supported-os-versions -->
## Supported OS versions

- Android 12+
- iOS 18+
- Windows 11+
- macOS 15+

What the version numbers promise, when a minimum version goes up and which releases get fixes: [Versions and support](spec/versions.md).

<!-- id: feature-list -->
## Feature list

<!-- id: android -->
### Android

- [Dialog features](guide/android/dialog.md)
  - Basic dialog
  - Confirmation dialog
  - Single-choice dialog
  - Multi-choice dialog
  - Text input dialog
  - Login dialog
  - Waiting for the result with a coroutine
  - Canceling a dialog
- [Notification features](guide/android/notification.md)
  - Notification permission (check, request, cancel a request, open the settings)
  - Show / update / cancel notifications
  - Manage notification channels
  - Interaction events (taps, actions, dismissals)
  - Progress notifications
  - Foreground service notifications
  - Schedule notifications
- [Share features](guide/android/share.md)
  - Text / URL share
  - Image share
  - File share
  - Rich preview
  - Custom Chooser Actions (Android 14+)
  - Direct Share Target
  - Share with callback
  - Selection event (which app was chosen)
  - Receive incoming shares
- [Clipboard features](guide/android/clipboard.md)
  - Copy (plain text, HTML, URI, multiple text)
  - Sensitive content copy (preview suppression, Android 13+)
  - Read / has clip / metadata inspection
  - Clear
  - Clipboard change observation

The Android features above are also available from C, C++ and other languages (C#, Rust, Dart and so on) through the C ABI (`ntk_*` functions in `libntk.so`), except receiving incoming shares, which is the app's own Activity work. Each feature page lists the C functions; see also [C ABI](guide/android/index.md#c-abi) under Library integration.

<!-- id: ios -->
### iOS

- [Dialog features](guide/ios/dialog.md)
  - Basic dialog
  - Confirmation dialog
  - Destructive dialog
  - Action sheet
  - Text input dialog
  - Login dialog
  - One request, one result (`DialogRequest`, async)
  - Choosing the view controller (presenter)
  - Canceling a dialog
- [Notification features](guide/ios/notification.md)
  - Delegate installed at launch, forwarding to the previous delegate
  - Permission (check, request, authorization status, open the settings)
  - Show / update / cancel / remove notifications
  - Scheduled notifications (time interval, calendar, location)
  - Notifications with attachment
  - Badge
  - Categories and actions
  - Notification events (taps, actions, text input, the Settings app's link) and the launch notification
- [Share features](guide/ios/share.md)
  - Text / URL share
  - Rich preview
  - Image / file share (single and multiple)
  - Combined content (subject, exclude activity types)
  - Presenter and result (how the sheet was closed)
- [Clipboard features](guide/ios/clipboard.md)
  - Copy (plain text, HTML, URL, image file / data, color, custom data, multiple text, multiple representations)
  - Copy options (localOnly, expiration date)
  - Append
  - Read / data read / metadata snapshot
  - Named and unique pasteboard lifecycle
  - Asynchronous item loading (text / URL / image / file), and canceling one load
  - Pattern detection (11 patterns)
  - Clipboard change observation
  - System paste button (UIPasteControl)

The iOS features above are also available from C, C++, Objective-C and other languages through the C ABI (`ntk_*` functions in `ios-native-toolkit-capi-{{lib.ios}}.xcframework`), except the system paste button, canceling all clipboard loads at once, custom clipboard timeouts and limits, choosing the view controller (the C ABI uses the foreground one), the foreground presentation options of notifications, the provisional notification authorization, calendar triggers with date components other than year, month, day, hour, minute and second, and the `userInfo` of listed notifications. Each feature page lists the C functions; see also [C ABI](guide/ios/index.md#c-abi) under Library integration.

<!-- id: windows -->
### Windows

- [Dialog features](guide/windows/dialog.md)
  - Basic dialog
  - File picker dialog
  - Multi-file picker dialog
  - Folder picker dialog
  - Multi-folder picker dialog
  - Save file dialog
- [Notification features](guide/windows/notification.md)
  - Show / update / cancel notifications
  - Scheduled notifications
  - Progress notifications
  - Badge (packaged apps)
  - Action buttons and text input

- [Clipboard features](guide/windows/clipboard.md)
  - Copy (text, HTML, files, image, custom format, multiple formats at once)
  - Write options (exclude from history, exclude from roaming, sensitive)
  - Paste (text, HTML, files, image, custom format)
  - Format inspection (has format, format list, preferred format)
  - Clear
  - Clipboard change observation
  - Delayed rendering (reserve formats, render on demand)
  - Clipboard history (availability, list, restore, delete, clear unpinned, cancel)

<!-- id: mac -->
### Mac

- [Dialog features](guide/macos/dialog.md)
  - Basic dialog (icon, suppression check box, help button)
  - File picker dialog
  - Multi-file picker dialog
  - Folder picker dialog
  - Multi-folder picker dialog
  - Save file dialog
  - One request, one result (`DialogRequest`, async)
  - Canceling a dialog
  - What is checked before showing (presenter)
- [Notification features](guide/macos/notification.md)
  - Delegate installed at launch, forwarding to the previous delegate
  - Permission (check, request, authorization status, open the settings)
  - Show / update / cancel / remove notifications
  - Scheduled notifications (time interval, calendar)
  - Badge
  - Categories and actions
  - Notification events (clicks, actions, text input, the system's request to show the app's notification settings) and the launch notification
- [Share features](guide/macos/share.md)
  - Text / URL / image / file share via the picker (single and multiple items)
  - Exclude services from the picker
  - Direct service execution (recipients, subject)
  - Check whether a service can perform
  - Choosing the window and the anchor view (presenter)
- [Clipboard features](guide/macos/clipboard.md)
  - Copy (text, URL, image, multiple items, multiple representations)
  - Copy options (localOnly, on by default)
  - Append
  - Read / data read / snapshot with a type filter
  - Named and unique pasteboard lifecycle
  - Detection (patterns, values, metadata; macOS 15.4+), and canceling one detection
  - Clipboard change observation, with several receivers
  - System paste button (PasteButton)
  - Clear

The macOS features above are also available from C, C++, Objective-C and other languages through the C ABI (`ntk_*` functions in `mac-native-toolkit-capi-{{lib.macos}}.xcframework`), except the system paste button, custom clipboard limits, checking whether a share service can perform, choosing the window or the share anchor (the C ABI uses the window in front), and the trigger of listed scheduled notifications. Each feature page lists the C functions; see also [C ABI](guide/macos/index.md#c-abi) under Library integration.

<!-- id: samples -->
### Samples

- Android sample
  - Install Android Studio.
    - <a href="https://developer.android.com/studio" target="_blank" rel="noopener noreferrer">Reference site</a>
  - Launch Android Studio.
  - Select "File" → "Open...".
  - Select `native-toolkit/android/AndroidLibraryExample` and click "Open".
  - Connect an Android device.
  - Click "Run" to install the sample app.
    <p align="center">
        <img src="/images/android/overview/Example_Top.webp" alt="Example_Top" width="400" />
    </p>

- iOS sample
  - Install Xcode.
    - <a href="https://developer.apple.com/xcode" target="_blank" rel="noopener noreferrer">Reference site</a>
  - Launch Xcode.
  - Select "Open Existing Project...".
  - Select `native-toolkit/ios/IosWorkspace.xcworkspace` and click "Open".
  - Click "Run" to install the sample app.
    <p align="center">
        <img src="/images/ios/overview/Example_Top.webp" alt="Example_Top" width="400" />
    </p>

- Windows sample
  - Install Visual Studio 2022.
    - <a href="https://visualstudio.microsoft.com/vs/" target="_blank" rel="noopener noreferrer">Reference site</a>
  - Launch Visual Studio 2022.
  - Select "Open a project or solution".
  - Select `native-toolkit\windows\WindowsLibraryExample\WindowsLibraryExample.sln` and click "Open".
  - Select "Debug" → "Start Debugging" to install the sample app.
    <p align="center">
        <img src="/images/windows/overview/Example_Top.webp" alt="Example_Top" width="800" />
    </p>

- Mac sample
  - Install Xcode.
    - <a href="https://developer.apple.com/xcode" target="_blank" rel="noopener noreferrer">Reference site</a>
  - Launch Xcode.
  - Select "Open Existing Project...".
  - Select `native-toolkit/mac/MacWorkspace.xcworkspace` and click "Open".
  - Click "Run" to install the sample app.
    <p align="center">
        <img src="/images/macos/overview/Example_Top.webp" alt="Example_Top" width="800" />
    </p>
