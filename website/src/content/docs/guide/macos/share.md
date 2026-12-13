---
title: "Share Feature (macOS)"
sidebar:
  label: "Share Feature"
  order: 13
---

macOS offers two ways to share: the **picker** (`NSSharingServicePicker`), which lets the user choose a service, and a **named service** (`NSSharingService`), which runs one service without the picker, for example Mail with recipients and a subject filled in. Text, URLs, images and files can be shared, alone or mixed in one share. macOS library 2.0.0 offers sharing through two public APIs over one implementation, and the sample app (`MacLibraryExample`) uses the Swift API.

| API | Names | Module / header | Artifact |
|---|---|---|---|
| Swift API | `MacShareManager` | `import MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_share_*` | `<NativeToolkitC/Share.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`, embedded together with `mac-native-toolkit-{{lib.macos}}.xcframework` |

- Artifacts: `dist/{{release}}/mac/` holds both xcframeworks and the C headers (`include/NativeToolkitC/*.h`).
- Minimum macOS: 15.0. Swift code that calls the library is built with Xcode 26.3 or later.
- Scope: sending only. Receiving shares (a Share Extension) is not included.
- Coming from 1.x: see [Migrating the macOS library to 2.0.0](migrate-2-0.md). For sharing:
  - The completions of the callback forms are `@MainActor @Sendable` and run on the main thread.
  - The cases of `ShareError` changed: `presentationFailed` carries a `FailureDetail` in place of an `Error`, `unknown(Error)` is gone, and `invalidItem`, `notForeground` and `noPresenter` are new (see [Error Handling](#error-handling)).
  - A picker waits in one queue with the library's dialogs and panels (see [Share After a Dialog](#share-after-a-dialog)), and a share waits for the service's result without a time limit (see [Threads and presenting](#threads-and-presenting)).
  - `ShareRepository`, for an app that implements it itself, now requires `Sendable`.
  - New in 2.0.0: `share(content:presenter:anchor:completion:)` and its `async` form, `shareViaService(content:serviceName:presenter:completion:)` and its `async` form, and the types `PresenterSelection` and `ShareAnchor`. `shareViaService(content:serviceName:)` (`async`) and `share(content:serviceName:completion:)` are deprecated.

The sections below follow the Share screen of the sample app. [C ABI](#c-abi) at the end covers the same operations for C.

<!-- id: macsharemanager -->
## MacShareManager

`MacShareManager.shared` is the entry point for sharing. The manager is `Sendable`, so it can be called from any thread.

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "ShareSampleView")

let shareManager = MacShareManager.shared
```

| Member | Description |
|---|---|
| `share(content:presenter:anchor:completion:)` | Shows the picker and reports a `Result<ShareResult, ShareError>` to `completion`. `presenter` defaults to `.keyOrMainWindow`, `anchor` to `.presenter` |
| `share(content:presenter:anchor:) async throws(ShareError) -> ShareResult` | The same as an `async` call. Pass `presenter:` or `anchor:` to choose this form (see below) |
| `shareViaService(content:serviceName:presenter:completion:)` | Runs the named service with the picker's rules: it waits in the same queue, checks `presenter`, and is one share at a time. `presenter` has no default |
| `shareViaService(content:serviceName:presenter:) async throws(ShareError) -> ShareResult` | The same as an `async` call |
| `canPerform(content:serviceName:) async throws -> Bool` | Whether the named service exists and can share the content. Shows nothing |
| `share(content:) async throws -> ShareResult` | The 1.x `async` form: the picker on the content view of the key or main window. No window is `ShareError.noAnchorView` |
| `share(content:completion:)` | The 1.x callback form, `(isSuccess, completed, serviceName, errorMessage)`. Same picker as `share(content:)` |
| `shareViaService(content:serviceName:) async throws` (deprecated) | The 1.x named service. It runs at once: it does not wait in the queue and does not check the window. While another share is being shown or performed, it fails with `ShareError.alreadyInProgress` (a share that still waits in the queue does not count) |
| `share(content:serviceName:completion:)` (deprecated) | The same with the 1.x callback |

`share(content:)` with only `content` calls the 1.x `async` form, which throws `any Error` (always a `ShareError`). The sample's picker buttons use it. A call that passes `presenter:` or `anchor:` calls the 2.0.0 form, which throws `ShareError` only. New code should call `share(content:presenter:anchor:)` (or its completion form) for the typed `ShareError`; `share(content:)` stays for code written for 1.x.

The model types are in the `MacLibrary` module:

| Type | Contents |
|---|---|
| `ShareContent` | `items` (`[ShareItem]`, not empty), `recipients` and `subject` (used by a named service, not by the picker), `excludedServiceTitles` (used by the picker only). Everything but `items` has a default |
| `ShareItem` | `.text(String)`, `.url(String)`, `.imageFile(path:)`, `.file(path:)` |
| `ShareResult` | `completed` (`false` when the user closed the picker or cancelled the service) and `serviceName` (the display title of the chosen service, `NSSharingService.title`, or `nil`) |
| `ShareError` | See [Error Handling](#error-handling) |
| `PresenterSelection` | How the window to show the picker on is chosen. See [Choosing the Window](#choosing-the-window) |
| `ShareAnchor` | Where the picker appears: `.presenter` (the content view of the chosen window, the default) or `.view(_:rect:)`. See [Share Anchored to a View](#share-anchored-to-a-view) |

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager.webp" alt="Example_MacShareManager" width="800" />
</p>

<!-- id: setup -->
## Setup

<!-- id: add-the-library -->
### Add the library

1. Add `mac-native-toolkit-{{lib.macos}}.xcframework` to the Xcode project and set it to "Embed & Sign" in the target's Frameworks, Libraries, and Embedded Content (see [Supported platform: macOS](index.md#supported-platform-macos-arm64-x86-64)).
2. Import the module where you share:

```swift
import MacLibrary
```

Sharing needs no initialization.

<!-- id: threads-and-presenting -->
### Threads and presenting

- Every method can be called from any thread. The completion of each callback form runs on the main thread, exactly once, never inside the call, on every path (validation failures included). The `async` forms return when the share ends.
- The user closing the picker, or cancelling the chosen service, is not an error: the result has `completed == false`.
- A share cannot be cancelled. Cancelling the `Task` that awaits it does not end it.
- Show the picker in response to a user action, such as a button click. The library starts it from the main queue after the click; the sample's buttons show it this way.
- One share is in progress at a time. A share requested while another one waits, is shown, or has a service that has not reported yet completes once with `ShareError.alreadyInProgress`. See [Two Shares at Once](#two-shares-at-once).
- Pickers wait in one queue with the library's dialogs and panels. See [Share After a Dialog](#share-after-a-dialog).
- While a modal window of the app itself is open (its own `NSAlert` or panel), the picker is not shown: the 2.0.0 forms fail with `ShareError.noPresenter`, the 1.x forms with `ShareError.noAnchorView`. Share after the app's modal window has closed.
- A share ends when the user closes the picker or when the chosen service reports its result. The library waits for that result without a time limit. Outside the contract, and known weak points:
  - A service that never reports a result keeps its share in progress, and every later share fails with `alreadyInProgress`. Dialogs and panels are not held up: the picker gives its place in the queue back when it closes. No such service was found on macOS 26 (Mail and Copy were checked). When a share does not end, ask the user to close the service's window.
  - A service that reports a second time after its result, while the service of a later share is running: the second report cannot be told apart from the later share's result.
- A file or an image is passed by path. In a sandboxed app, the app must be able to read that path (for example a file in its container, or a file the user chose in an open panel while the process lives).

The examples below use the `async` forms, as the sample does. SwiftUI `Button` actions are synchronous, so each call runs in a `Task`.

<!-- id: picker-basic -->
## Picker - Basic

<!-- id: share-text -->
### Share Text

```swift
Task {
    do {
        let result = try await MacShareManager.shared.share(
            content: ShareContent(items: [.text("Shared from MacLibraryExample")])
        )
        // completed == false: the user closed the picker or cancelled the service
        logger.debug("completed: \(result.completed, privacy: .public), service: \(result.serviceName ?? "nil", privacy: .public)")
    } catch let error as ShareError {
        // See Error Handling
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    } catch {
        // share(content:) throws only ShareError
    }
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareText.webp" alt="Example_MacShareManager_ShareText" width="800" />
</p>

<!-- id: share-url -->
### Share URL

A URL is passed as a string and checked by the library after white space at both ends is removed: `http` and `https` need a host, and `file` must be a file URL. Any other string, an empty one included, fails with `ShareError.invalidURL`.

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.url("https://www.apple.com")])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareURL.webp" alt="Example_MacShareManager_ShareURL" width="800" />
</p>

<!-- id: share-image -->
### Share Image

`.imageFile(path:)` takes the full path of a local image file. The library loads it as an `NSImage` and fails with `ShareError.imageLoadFailed` when it cannot. The sample renders its `test-image` asset to a temporary PNG file, since an asset catalog image has no path.

```swift
guard let image = NSImage(named: "test-image"),
      let tiffData = image.tiffRepresentation,
      let bitmap = NSBitmapImageRep(data: tiffData),
      let pngData = bitmap.representation(using: .png, properties: [:])
else { return }

let imageURL = FileManager.default.temporaryDirectory
    .appendingPathComponent("share-sample-image-\(UUID().uuidString).png")

Task {
    try pngData.write(to: imageURL)
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.imageFile(path: imageURL.path)])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareImage.webp" alt="Example_MacShareManager_ShareImage" width="800" />
</p>

<!-- id: share-file -->
### Share File

`.file(path:)` takes the full path of a local file. The library checks that the file exists (otherwise `ShareError.fileNotFound`) and shares it as a file URL.

```swift
let fileURL = FileManager.default.temporaryDirectory.appendingPathComponent("share-sample.txt")

Task {
    try "Shared from MacLibraryExample.".write(to: fileURL, atomically: true, encoding: .utf8)
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.file(path: fileURL.path)])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareFile.webp" alt="Example_MacShareManager_ShareFile" width="800" />
</p>

<!-- id: picker-multiple -->
## Picker - Multiple

<!-- id: share-multiple-images -->
### Share Multiple Images

`items` takes several entries, so several images are shared at once. The sample renders its one image asset to two temporary files.

```swift
let imagePaths: [String] = /* full paths of local image files */

Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: imagePaths.map { .imageFile(path: $0) })
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareMultipleImages.webp" alt="Example_MacShareManager_ShareMultipleImages" width="800" />
</p>

<!-- id: share-multiple-files -->
### Share Multiple Files

```swift
let fileURLs: [URL] = /* local file URLs */

Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: fileURLs.map { .file(path: $0.path) })
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareMultipleFiles.webp" alt="Example_MacShareManager_ShareMultipleFiles" width="800" />
</p>

<!-- id: share-text-and-url -->
### Share Text and URL

Items of different kinds (text, URL, image, file) can be mixed in one share.

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [
            .text("Check this out"),
            .url("https://www.apple.com")
        ])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareTextAndURL.webp" alt="Example_MacShareManager_ShareTextAndURL" width="800" />
</p>

<!-- id: picker-filter -->
## Picker - Filter

<!-- id: share-excluding-services -->
### Share Excluding Services

`excludedServiceTitles` hides services from the picker by their display title (`NSSharingService.title`). This is best-effort: a service has no stable identifier the picker exposes, and its title can be localized, so a title may not match in every environment. Where exact control is needed, run a named service instead (see [Direct Service](#direct-service)).

A title of a service made outside the library that contains U+0000 is not supported: whether the exclusion matches it is not verified (no such service is known).

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(
            items: [.url("https://www.apple.com")],
            excludedServiceTitles: ["Add to Reading List"]
        )
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareExcludingServices.webp" alt="Example_MacShareManager_ShareExcludingServices" width="800" />
</p>

<!-- id: direct-service -->
## Direct Service

<!-- id: share-via-mail -->
### Share via Mail

`shareViaService(content:serviceName:presenter:)` runs one service without the picker. `serviceName` is a raw `NSSharingService.Name` value, such as `"com.apple.share.Mail.compose"`. `recipients` and `subject` are given to the service; the picker does not use them, and a named service does not use `excludedServiceTitles`.

The request follows the picker's rules: it waits in the library's queue, `presenter` is checked before the service starts (`.applicationModal` fails with `noPresenter`, and `.foreground` with `notForeground` while the app is in the background), and it completes with `alreadyInProgress` while another share has not completed. An unknown name, or a service that cannot share the content, fails with `ShareError.serviceUnavailable`. The service gives its place in the queue back when it starts, so dialogs can open while it runs.

```swift
Task {
    do {
        let result = try await MacShareManager.shared.shareViaService(
            content: ShareContent(
                items: [.text("Body text")],
                recipients: ["test@example.com"],
                subject: "Sample Subject"
            ),
            serviceName: "com.apple.share.Mail.compose",
            presenter: .keyOrMainWindow
        )
        logger.debug("completed: \(result.completed, privacy: .public)")
    } catch {
        // The 2.0.0 form throws ShareError only. Log the code: the value of some cases holds a URL, a path or a name.
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareViaMail.webp" alt="Example_MacShareManager_ShareViaMail" width="800" />
</p>

The deprecated `shareViaService(content:serviceName:)` and `share(content:serviceName:completion:)` run the service at once, as in 1.x: they do not wait in the queue and do not check a window. While another share is being shown or performed, they fail with `alreadyInProgress`; a share that still waits in the queue does not stop them. Move to the form above, with `.keyOrMainWindow` (the window the picker uses) or `.foreground`.

<!-- id: check-if-a-service-can-perform -->
### Check if a Service Can Perform

`canPerform(content:serviceName:)` tells whether the named service exists and can share the content, for example to enable a button before the user clicks it. It shows nothing and is not queued. It throws the item errors (`invalidURL`, `imageLoadFailed`, `fileNotFound`) when the content cannot be converted, and returns `false` for an unknown name.

```swift
Task {
    let canPerform = try await MacShareManager.shared.canPerform(
        content: ShareContent(items: [.text("Body text")]),
        serviceName: "com.apple.share.Mail.compose"
    )
    logger.debug("canPerform: \(canPerform, privacy: .public)")
}
```

<!-- id: error-handling -->
## Error Handling

The 2.0.0 forms throw `ShareError`, and the callback forms with a `Result` report it as `.failure`. The user closing the picker is not an error (`completed == false`). Every case has a stable `errorCode`, and none carries an arbitrary system `Error`.

| Error | `errorCode` | When | `errorMessage` |
|---|---|---|---|
| `noValidItems` | 1401 | `items` is empty | `No shareable items were provided.` |
| `invalidURL(String)` | 1402 | A `.url` item is not a valid `http`, `https` or `file` URL | `Invalid URL: <value>.` |
| `imageLoadFailed(path:)` | 1403 | The image of an `.imageFile` item cannot be loaded | `Failed to load image at path: <path>.` |
| `fileNotFound(path:)` | 1404 | The file of a `.file` item does not exist | `File not found at path: <path>.` |
| `noAnchorView` | 1405 | The 1.x forms found no key or main window, or a modal window of the app was open; or the closure of `ShareAnchor.view(_:rect:)` returned `nil` | `No key window available to anchor the sharing picker.` |
| `serviceUnavailable(name:)` | 1406 | The named service is unknown or cannot share the items | `Sharing service unavailable: <name>.` |
| `presentationFailed(FailureDetail)` | 1407 | The service reported an error. `FailureDetail` holds its `domain` and `code` | `Failed to share: <domain> <code>.` |
| `alreadyInProgress` | 1408 | Another share was accepted and has not completed | `A share operation is already in progress.` |
| `invalidItem` | 1409 | An item the C ABI could not read. The Swift API does not report it | `An item cannot be shared.` |
| `notForeground` | 1410 | `presenter` is `.foreground` and the app is not in the foreground | `The app is not in the foreground.` |
| `noPresenter` | 1411 | The 2.0.0 forms found no window, a modal window of the app was open, or `presenter` was `.applicationModal` | `No window to anchor the sharing picker.` |

`errorDescription` (and so `localizedDescription`) is the same text. The texts are fixed English sentences for logs; those of `invalidURL`, `imageLoadFailed`, `fileNotFound` and `serviceUnavailable` contain the value that was passed in, so do not log them where that value is private.

Changes from 1.x: `presentationFailed` carries a `FailureDetail` in place of an `Error`, `unknown(Error)` (1499) is gone, and `invalidItem`, `notForeground` and `noPresenter` are new. A `switch` written for the 1.x cases no longer compiles. The library is built with library evolution, so a `switch` over its enums needs an `@unknown default` branch even when it lists every case.

The Error section of the sample shares an empty list, an invalid URL, a missing file and a missing image, and runs an unknown service:

```swift
Task {
    do {
        _ = try await MacShareManager.shared.share(
            content: ShareContent(items: [.file(path: "/nonexistent/share-missing.txt")])
        )
    } catch let error as ShareError {
        switch error {
        case .noValidItems, .invalidURL, .imageLoadFailed, .fileNotFound, .invalidItem:
            // The content cannot be shared; nothing was shown
            break
        case .noAnchorView, .noPresenter, .notForeground:
            // No window to show the picker on
            break
        case .alreadyInProgress:
            // Another share has not completed
            break
        case .serviceUnavailable:
            // A named service that is unknown or cannot share the items
            break
        case .presentationFailed(let detail):
            logger.error("domain: \(detail.domain, privacy: .public), code: \(detail.code, privacy: .public)")
        @unknown default:
            break
        }
    } catch {
        // share(content:) throws only ShareError
    }
}

Task {
    do {
        _ = try await MacShareManager.shared.shareViaService(
            content: ShareContent(items: [.text("Body text")]),
            serviceName: "invalid.service",
            presenter: .keyOrMainWindow
        )
    } catch {
        // ShareError.serviceUnavailable(name: "invalid.service"), errorCode 1406
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

`share(content:completion:)` reports a failure as `isSuccess == false`, `completed == false`, `serviceName == nil`, and the message above as `errorMessage`:

```swift
MacShareManager.shared.share(
    content: ShareContent(items: [])
) { isSuccess, completed, serviceName, errorMessage in
    // isSuccess == false, errorMessage == "No shareable items were provided."
}
```

<!-- id: presenter-and-anchor -->
## Presenter and Anchor

The 2.0.0 API section of the sample uses `share(content:presenter:anchor:completion:)`.

<!-- id: choosing-the-window -->
### Choosing the Window

`PresenterSelection` decides which window the picker is shown on, and what is checked first:

| Value | Window | When none is found |
|---|---|---|
| `.keyOrMainWindow` (default of `share`) | The key window, otherwise the main window | `noPresenter` |
| `.foreground` | The same window, and the app must be active and the window visible, not minimized and on the active Space | `notForeground` |
| `.window(_:)` | The window the closure returns. The closure is called once, on the main thread | `noPresenter` |
| `.applicationModal` (default of the dialogs) | Not accepted by sharing: a picker is a popover that needs a window | Always `noPresenter`, before anything is shown |

A window counts when it has a content view and is neither a panel nor the window of an open modal session. When the app has several windows, pass the one the user works in:

```swift
// In an NSWindowController or a view that knows its window: capture it weakly.
let presenter: PresenterSelection = .window { [weak window] in window }
```

<!-- id: share-anchored-to-a-view -->
### Share Anchored to a View

`ShareAnchor.view(_:rect:)` attaches the picker to your view, for example the button that started the share, at `rect` in that view's coordinates (`nil` for its bounds). The closure is called once, on the main thread, when the picker is about to be shown; capture the view weakly. When it returns `nil`, the share fails with `noAnchorView`. The view's window is then the window `presenter` checks. The sample attaches the picker to the right half of a marker view:

```swift
let bounds = holder.view?.bounds ?? .zero
let rect = CGRect(x: bounds.midX, y: bounds.minY, width: bounds.width / 2, height: bounds.height)

MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")]),
                             anchor: .view({ [holder] in holder.view }, rect: rect)) { result in
    switch result {
    case .success(let share):
        logger.debug("completed: \(share.completed, privacy: .public)")
    case .failure(let error):
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

`holder` is a small `@MainActor` class of the sample that keeps a weak reference to the marker's `NSView`.

<!-- id: two-shares-at-once -->
### Two Shares at Once

Requests are accepted on the main queue in the order they were made. Of two shares requested in one action, the one accepted first is shown; the other completes once with `alreadyInProgress` (1408), decided when it is accepted, and never reaches the system. The order of the two completions is not guaranteed. The sample anchors the two requests to two different views, so the picker shows which request it belongs to:

```swift
for (request, holder) in [(1, leftAnchor), (2, rightAnchor)] {
    MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")]),
                                 anchor: .view({ [holder] in holder.view }, rect: nil)) { result in
        // One of the two completes with .failure(.alreadyInProgress)
        logger.debug("request: \(request, privacy: .public)")
    }
}
```

<!-- id: share-after-a-dialog -->
### Share After a Dialog

Pickers wait in one queue with the library's dialogs and panels (see [Dialog](dialog.md)):

- A share requested while a dialog or a panel of the library is open (or waiting) is shown after it closed.
- A dialog requested while a picker is shown opens after the picker closed. When the user chose a service, that is at once: dialogs can open while the service runs.

The sample requests an alert and a share in one action; the picker appears after the alert's OK:

```swift
let alert = DialogRequest.alert(title: "The share waits for this dialog", message: nil, style: .informational,
                                buttons: [DialogButton(title: "OK", isDefault: true)],
                                suppression: nil, icon: nil, onHelp: nil)
MacDialogManager.shared.show(alert) { result in
    // The alert's answer
}
MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")])) { result in
    // Comes after the picker that opened when the alert closed
}
```

<!-- id: not-verified -->
## Not verified

These have not been checked in 2.0.0. Do not rely on them without trying them in your app.

- What the compose window of Mail shows for `shareViaService`: the recipient, the subject and the body. The virtual machines used for the tests have no Mail account.
- The preview the picker shows for images. It needs a person to look, and that has not been done.

<!-- id: c-abi -->
## C ABI

- The same sharing for C, and for any language that can call a C function in a framework (C#, Rust, Dart and others). Swift code calls `MacShareManager` instead.
- `mac-native-toolkit-capi-{{lib.macos}}.xcframework` (framework `MacLibraryCApi`) carries the C ABI and its headers `NativeToolkitC/*.h`. It calls the Swift API, so the app embeds both xcframeworks of the same release. The requirements and the steps to add them are in [Supported platform: macOS](index.md#supported-platform-macos-arm64-x86-64), and the rules common to every feature in [C ABI](index.md#c-abi), on the manual top.
- Two functions: `ntk_share_content_async` shows the picker for an array of mixed items, with service titles to leave out; `ntk_share_with_service_async` runs a named service with recipients and a subject. Both return the result as a handle.
- Every function can be called from any thread and never waits for the main thread. The callback and an accepted call's `release` run on the main thread, never inside the function when it is called on the main thread; called from another thread, the callback can arrive before the function returns. Match callbacks to requests with `user_data`. Do not block in callbacks, and do not let an exception leave one.
- `NTK_SHARE_ERROR_NONE` from a share function means the request was accepted; the callback then comes once, followed by `release`. Any other value means it was rejected: no callback, and `release` has already run on the calling thread, so do not free `user_data` yourself. A `NULL` callback is rejected; `release` may be `NULL`.
- The library copies the request (the strings and the items) before the call returns. Strings are NUL-terminated UTF-8, and invalid UTF-8 is rejected with `NTK_SHARE_ERROR_INVALID_PARAMETER`.
- A zero-filled struct with `struct_size` set is the default of every field: nothing excluded, no recipients, no subject (the arrays may then be `NULL`), and also no items, which the call rejects with `NTK_SHARE_ERROR_EMPTY_CONTENT`: set `items` and `item_count`. A zero-filled `ntk_share_item` is `NTK_SHARE_ITEM_TEXT` with a `NULL` `value`, which is rejected with `NTK_SHARE_ERROR_INVALID_PARAMETER`: every item needs its `value`. The reserved fields must be 0, and every element of the item array has the same `struct_size`.
- Sharing needs the foreground. The C ABI uses the window of the Swift API's `.foreground` (the key or main window of the active app, visible, not minimized and on the active Space) and attaches the picker to that window's content view. From the background, or from an app without a window (a menu bar app), the callback gets `NTK_SHARE_ERROR_NOT_FOREGROUND`. The C ABI cannot choose the window or the anchor view.
- A share cannot be cancelled; there is no cancel function and no `CANCELED` value. The callback and `release` (and with them `user_data`) are held until the share ends: until the user closes the picker or the chosen service reports its result. A service that never reports one is outside the contract: the callback does not come, and later shares get `NTK_SHARE_ERROR_SHOW_FAILED`.
- The result handle (`ntk_share_result*`) belongs to the receiver, who frees it with `ntk_share_result_free`, during the callback or later, on any thread. The string from `ntk_share_result_service_name` is valid until the handle is freed. `ntk_share_result_free(NULL)` does nothing.
- `ntk_last_system_code()` and the callback's `system_code` are always 0 on macOS.

<!-- id: building -->
### Building

1. Add `mac-native-toolkit-{{lib.macos}}.xcframework` and `mac-native-toolkit-capi-{{lib.macos}}.xcframework` to the app target and set both to "Embed & Sign".
2. Include the header from the framework, `#include <MacLibraryCApi/NativeToolkitC/Share.h>`, or add `dist/{{release}}/mac/include` to Header Search Paths and write `#include <NativeToolkitC/Share.h>`. `Share.h` includes `Common.h` itself.

<!-- id: sharing-with-the-picker -->
### Sharing with the picker

```c
static void NTK_CALL on_share_result(void* user_data, ntk_share_error error, uint32_t system_code,
                                     ntk_share_result* result)
{
    /* Main thread, exactly once for an accepted call. result is NULL unless error is NONE. */
    (void)user_data; (void)system_code;   /* system_code is always 0 on macOS */
    if (error == NTK_SHARE_ERROR_NONE) {
        if (ntk_share_result_completed(result)) {
            size_t size = 0;
            const char* service = ntk_share_result_service_name(result, &size);   /* "Mail"...; NULL when none */
            (void)service;
        } else {
            /* The user closed the picker or cancelled the service. Not an error. */
        }
        ntk_share_result_free(result);   /* here or later, on any thread */
        return;
    }
    switch (error) {
    case NTK_SHARE_ERROR_NOT_FOREGROUND:    /* no window in the foreground; nothing was shown */
    case NTK_SHARE_ERROR_SHOW_FAILED:       /* another share in progress, a modal window open, or no anchor */
        break;
    case NTK_SHARE_ERROR_INVALID_URI:
    case NTK_SHARE_ERROR_FILE_NOT_FOUND:
    case NTK_SHARE_ERROR_IMAGE_LOAD_FAILED: /* an item cannot be shared; nothing was shown */
        break;
    case NTK_SHARE_ERROR_NO_SHARE_TARGET:   /* the named service is unknown or cannot share the items */
    case NTK_SHARE_ERROR_ACTIVITY_FAILED:   /* the service reported an error */
        break;
    default:
        break;
    }
}

static void NTK_CALL on_share_release(void* user_data)
{
    /* Once: after the callback on the main thread, or on the calling thread when the call
       is rejected. Free user_data here. */
    (void)user_data;
}

/* Text and a URL in one share, without the "Add to Reading List" service. */
static ntk_share_error share_text_and_url(void* user_data)
{
    ntk_share_item items[2];
    memset(items, 0, sizeof(items));
    items[0].struct_size = (uint32_t)sizeof(items[0]);
    items[0].kind = NTK_SHARE_ITEM_TEXT;
    items[0].value = "Check this out";
    items[1].struct_size = (uint32_t)sizeof(items[1]);
    items[1].kind = NTK_SHARE_ITEM_URL;
    items[1].value = "https://www.apple.com";

    const char* excluded[1];
    excluded[0] = "Add to Reading List";   /* a display title, matched best-effort */

    /* Zeroed fields are the defaults: nothing excluded. */
    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;
    request.excluded_service_titles = excluded;
    request.excluded_service_title_count = 1;

    /* The library copies the request before returning: items may go out of scope. */
    return ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
}

/* An image and a file, by full path. */
static ntk_share_error share_image_and_file(const char* image_path, const char* file_path, void* user_data)
{
    ntk_share_item items[2];
    memset(items, 0, sizeof(items));
    items[0].struct_size = (uint32_t)sizeof(items[0]);
    items[0].kind = NTK_SHARE_ITEM_IMAGE_FILE;
    items[0].value = image_path;
    items[1].struct_size = (uint32_t)sizeof(items[1]);
    items[1].kind = NTK_SHARE_ITEM_FILE;
    items[1].value = file_path;

    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;

    ntk_share_error error = ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
    if (error != NTK_SHARE_ERROR_NONE) {
        /* Rejected: no callback, and on_share_release has already run. */
    }
    return error;
}
```

- An item's `value` is the text, the URL, or the full path. Empty strings are not rejected at the call: the library checks a URL or a path, an empty one included, and reports `NTK_SHARE_ERROR_INVALID_URI`, `NTK_SHARE_ERROR_FILE_NOT_FOUND` or `NTK_SHARE_ERROR_IMAGE_LOAD_FAILED` in the callback, as the Swift API does.
- `item_count` 0 returns `NTK_SHARE_ERROR_EMPTY_CONTENT`, before the items are read. An item `kind` out of range, a `NULL` `value`, a `NULL` array with a nonzero count, and a `NULL` excluded title return `NTK_SHARE_ERROR_INVALID_PARAMETER`.
- A service title made outside the library that contains U+0000 is not supported by the exclusion (see [Share Excluding Services](#share-excluding-services)).

<!-- id: sharing-with-a-named-service -->
### Sharing with a named service

`service_name` is a raw `NSSharingService.Name` value. `NULL` and `""` return `NTK_SHARE_ERROR_INVALID_PARAMETER` (checked after the callback and before the request); an unknown name, or a service that cannot share the items, completes with `NTK_SHARE_ERROR_NO_SHARE_TARGET`. The rules of the picker apply: the foreground, one share at a time, and the queue with the dialogs.

```c
static void NTK_CALL on_mail_result(void* user_data, ntk_share_error error, uint32_t system_code,
                                    ntk_share_result* result)
{
    (void)user_data; (void)system_code;
    if (error != NTK_SHARE_ERROR_NONE) {
        /* NO_SHARE_TARGET for an unknown service, NOT_FOREGROUND, SHOW_FAILED... */
        return;
    }
    int32_t completed = ntk_share_result_completed(result);              /* 0: cancelled in Mail */
    const char* service = ntk_share_result_service_name(result, NULL);   /* out_size may be NULL */
    (void)completed; (void)service;
    ntk_share_result_free(result);
}

ntk_share_item item;
memset(&item, 0, sizeof(item));
item.struct_size = (uint32_t)sizeof(item);
item.kind = NTK_SHARE_ITEM_TEXT;
item.value = "Body text";

const char* recipients[1] = { "test@example.com" };

ntk_share_service_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.items = &item;
request.item_count = 1;
request.recipients = recipients;           /* may be NULL when recipient_count is 0 */
request.recipient_count = 1;
request.subject = "Sample Subject";        /* NULL: no subject */

/* user_data and release may be NULL when there is nothing to free. */
ntk_share_error error = ntk_share_with_service_async("com.apple.share.Mail.compose", &request,
                                                     &on_mail_result, NULL, NULL);
if (error != NTK_SHARE_ERROR_NONE) {
    /* Rejected: no callback. */
}
```

<!-- id: one-share-at-a-time -->
### One share at a time

The rules of [Two Shares at Once](#two-shares-at-once) and [Share After a Dialog](#share-after-a-dialog) apply to C:

- While another share (a picker or a named service) was accepted and has not completed, a share call returns `NTK_SHARE_ERROR_NONE` and its callback gets `NTK_SHARE_ERROR_SHOW_FAILED` right after acceptance. That share never reaches the system. The order of the callbacks of several shares is not promised.
- A share accepted while a dialog or a panel of the library is open is shown after it closed, and a dialog accepted while a picker is shown opens after the picker closed.
- A share accepted while a modal window of the host itself is open gets `NTK_SHARE_ERROR_SHOW_FAILED`, without a picker.

<!-- id: error-values -->
### Error values

`ntk_share_error`. 0 to 5 mean the same in every feature of the macOS C ABI. The header also declares numbers that macOS does not return.

| Code | Name | When | Returned by | Swift API |
|---|---|---|---|---|
| 0 | `NTK_SHARE_ERROR_NONE` | Accepted (return value); the share ended with a result (callback) | Both | - |
| 1 | `NTK_SHARE_ERROR_INVALID_PARAMETER` | A `NULL` request or callback, a `NULL` or empty `service_name`, invalid UTF-8, a `struct_size` below the 2.0.0 size or above 4096, a nonzero reserved field, items of different sizes, an item `kind` out of range, a `NULL` value, a `NULL` array with a nonzero count | Return value | `invalidItem` |
| 2 | `NTK_SHARE_ERROR_NOT_INITIALIZED` | Not returned on macOS | - | - |
| 3 | `NTK_SHARE_ERROR_NOT_SUPPORTED` | A nonzero value in the part of a struct this version does not know | Return value | - |
| 4 | `NTK_SHARE_ERROR_UNKNOWN` | A `ShareError` case the C ABI does not know. Not returned while both xcframeworks are of the same release | Callback | - |
| 5 | `NTK_SHARE_ERROR_OUT_OF_MEMORY` | Not returned on macOS | - | - |
| 6 | `NTK_SHARE_ERROR_NOT_FOREGROUND` | No window in the foreground; nothing was shown | Callback | `notForeground` |
| 7 | `NTK_SHARE_ERROR_EMPTY_CONTENT` | `item_count` is 0 | Return value | `noValidItems` |
| 8 | `NTK_SHARE_ERROR_NO_SHARE_TARGET` | The named service is unknown or cannot share the items | Callback | `serviceUnavailable` |
| 9 | `NTK_SHARE_ERROR_FILE_NOT_FOUND` | The file of an `NTK_SHARE_ITEM_FILE` item does not exist | Callback | `fileNotFound` |
| 17 | `NTK_SHARE_ERROR_INVALID_URI` | An `NTK_SHARE_ITEM_URL` item is not a valid `http`, `https` or `file` URL | Callback | `invalidURL` |
| 18 | `NTK_SHARE_ERROR_IMAGE_LOAD_FAILED` | The image of an `NTK_SHARE_ITEM_IMAGE_FILE` item cannot be loaded | Callback | `imageLoadFailed` |
| 19 | `NTK_SHARE_ERROR_SHOW_FAILED` | Another share was accepted and has not completed, a modal window of the host is open, or there was no view to anchor the picker on | Callback | `alreadyInProgress`, `noPresenter`, `noAnchorView` |
| 21 | `NTK_SHARE_ERROR_ACTIVITY_FAILED` | The service reported an error. Its domain and code are not passed to C | Callback | `presentationFailed` |

macOS does not return 10 to 16 (values of Android's `Share.h`) or 20 (`NTK_SHARE_ERROR_CANCELED_BY_SYSTEM`: the release of a service is not taken as the end of a share). There is no `CANCELED`: a share cannot be cancelled, and the user closing the picker is `NTK_SHARE_ERROR_NONE` with `ntk_share_result_completed` returning 0.

| Swift API | C ABI |
|---|---|
| `share(content:presenter:anchor:completion:)` with `.foreground` and `.presenter` | `ntk_share_content_async` with `ntk_share_request` |
| `shareViaService(content:serviceName:presenter:completion:)` with `.foreground` | `ntk_share_with_service_async` with `ntk_share_service_request` |
| `ShareItem` `.text` / `.url` / `.imageFile(path:)` / `.file(path:)` | `ntk_share_item` with `NTK_SHARE_ITEM_TEXT` / `_URL` / `_IMAGE_FILE` / `_FILE` |
| `ShareContent.excludedServiceTitles` | `excluded_service_titles` and `excluded_service_title_count` |
| `ShareContent.recipients` / `subject` | `recipients` and `recipient_count` / `subject` |
| `ShareResult.completed` / `serviceName` | `ntk_share_result_completed` / `ntk_share_result_service_name`, then `ntk_share_result_free` |
| `ShareError` | `ntk_share_error` (see the table above) |
| `PresenterSelection`, `ShareAnchor` | None; the C ABI always uses the foreground window's content view |
| `canPerform(content:serviceName:)` | None |
| The deprecated `shareViaService(content:serviceName:)` (runs at once) | None |
