---
title: "Dialog (macOS)"
sidebar:
  label: "Dialog"
  order: 11
---

The macOS library offers the dialogs through two public APIs. Both come from one implementation, and the sample app uses the Swift API.

| API | Names | Module / header | XCFramework |
|---|---|---|---|
| Swift API | `MacDialogManager` | `MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_dialog_*` | `<NativeToolkitC/Dialog.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`, embedded together with `mac-native-toolkit-{{lib.macos}}.xcframework` |

- The library needs macOS 15.0 or later. An app that uses the Swift API is built with Xcode 26.3 or later.
- macOS has alerts (`NSAlert`) and open and save panels (`NSOpenPanel`, `NSSavePanel`). The library has no dialog for text input, login or choosing from a list on macOS.
- Code written for the 1.x library has to be updated: see [Migrating the macOS library to 2.0.0](migrate-2-0.md). For dialogs, the `show...` methods keep their names, parameters and defaults, but:
  - Their completions are `@MainActor @Sendable` and are called on the main thread, always asynchronously and exactly once. A failure found before anything is shown (an empty title, no button, more than one default button, an invalid `IconConfiguration`, see the table in [ShowDialog](#showdialog-basic-dialog)) also comes through the completion, after the call returned.
  - While a dialog is open, other work queued on the main queue and on the main actor keeps running, including the completions of other operations. Before 2.0.0 it waited until the dialog had closed.
  - The dialogs, panels and share pickers of this library wait in one queue and are shown one at a time: a dialog requested while another one of this library is open opens after that one has closed.
  - The help button no longer completes the request. It calls `DialogOptions.onHelp` while the alert stays open; `DialogResult.helpButtonPressed` is deprecated and always `false`.
  - A dialog closed by `NSApp.abortModal()` or `NSApp.stopModal()` completes with `DialogError.cancelledBySystem`, and a return value the library does not know with `.executionFailed`. Before 2.0.0 both could look like a press of the first button. A fourth or later button is now reported with its own index (`.button(index: 3)` for the fourth); before 2.0.0 it was reported as the first.
  - `showSaveFileDialog` refuses an empty title, as the other panels do.
  - `DialogError` has new cases with stable numbers (1301 to 1308), and `MacDialogManager` no longer conforms to `NSAlertDelegate`.
  - New in 2.0.0: `show(_:presenter:requestBox:completion:)` and its `async` form, which report one `Result<DialogAnswer, DialogError>` per request, `cancel(_:)`, and the types `DialogRequest`, `DialogAnswer`, `DialogStyle`, `DialogSuppression`, `PresenterSelection` and `RequestBox`.

<!-- id: macdialogmanager -->
## MacDialogManager

- `MacDialogManager.shared` is the process-wide instance. Every method may be called from any thread.
- A dialog is application-modal: the library runs `runModal()`, and it needs no window. The library starts it on the main thread after the call has returned (through the main run loop, not the main queue), never inside the call.
- The dialogs and panels of this library, and its share pickers, wait in one queue and are shown one at a time, in the order the requests reach the main queue. While a dialog of the app itself is open, a dialog of this library opens on top of it.
- **While a dialog is open, the main queue and the main actor keep running.** Timers, `DispatchQueue.main.async` blocks and the completions of other operations run as usual. A completion may start another dialog: it waits in the queue until the open one closed.
- Every completion is called on the main thread, exactly once, never inside the call that showed the dialog. The completion types are `@MainActor @Sendable`, so a closure written in a SwiftUI view can use the view's state directly.
- Close a dialog with `cancel(_:)` (requests made with `show(_:presenter:requestBox:completion:)`), `NSApp.abortModal()` or `NSApp.stopModal()`. Closing the dialog's window with `close()` does not end `runModal()`: the dialog stays modal and no completion comes.
- An app that starts a modal session of its own from inside a `DispatchQueue.main.async` block (for example an `NSAlert` run there) holds the main queue for as long as that session is open, and the completions of this library wait until it closes.
- Avoid capturing large objects strongly in the closures: the library keeps them until the request ends.

There are two ways to show a dialog, and the sample screen shows both, in this order:

- One `show...` method per kind (`showDialog`, `showFileDialog`, `showMultiFileDialog`, `showFolderDialog`, `showMultiFolderDialog`, `showSaveFileDialog`, and `showOpenDialog` with your own `OpenDialogOptions`). This is the 1.x API. They are always application-modal and cannot be canceled.
- `show(_:presenter:requestBox:completion:)` takes a `DialogRequest` and reports one `Result<DialogAnswer, DialogError>`. It can be canceled, and it can be told what to check before the dialog is shown.

The `show...` methods report as follows.

| Method | Success | Closed without choosing |
|---|---|---|
| `showDialog` | `DialogResult`: `buttonIndex` (from 0, in the order of `buttons`), `buttonTitle`, `suppressionButtonState`, `isSuccess == true` | - (an alert closes only with a button) |
| `showFileDialog`, `showMultiFileDialog`, `showFolderDialog`, `showMultiFolderDialog`, `showOpenDialog` | `OpenDialogResult`: `filePaths`, `fileCount`, `directoryURL` (the directory the panel showed when it closed), `isCancelled == false`, `isSuccess == true` | `.success` with `filePaths == []`, `fileCount == 0`, `directoryURL == ""`, `isCancelled == true` |
| `showSaveFileDialog` | `SaveDialogResult`: `filePath`, `fileCount == 1`, `directoryURL` (the folder of `filePath`), `isCancelled == false`, `isSuccess == true` | `.success` with `filePath == ""`, `fileCount == 0`, `directoryURL == ""`, `isCancelled == true` |

A failure is `.failure(DialogError)`; see [Presenter - What is checked before showing](#presenter-what-is-checked-before-showing) for the cases.

The paths of a panel can be read and written by the app for as long as the process lives, also in a sandboxed app (with the entitlement `com.apple.security.files.user-selected.read-only` for an open panel, or `com.apple.security.files.user-selected.read-write` for a save panel). The library does not keep access across launches.

<!-- id: showdialog-basic-dialog -->
### ShowDialog - Basic dialog

- Displays an alert with three buttons, a help button, a suppression checkbox and a symbol icon.
- `buttons` must hold at least one button and at most one default button. `buttonIndex` in the result counts from 0 in the order of `buttons`.
- `showsHelp: true` shows the help button. Pressing it calls `onHelp` on the main thread inside the alert's modal session; the alert stays open and waits for `onHelp` to return, so return quickly. The completion is not called for the help button.
- `accessoryView` is a view embedded below the message text. It exists only in the Swift API.

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "DialogSampleView")

let buttons = [
    // title: the button's text. isDefault: the default button (Return). At most one.
    // keyEquivalent: a one-character shortcut; nil uses Return for the default button.
    DialogButton(title: "OK", isDefault: true),
    DialogButton(title: "Cancel", keyEquivalent: "\u{1b}"),
    DialogButton(title: "Delete", keyEquivalent: "d")
]

var options = DialogOptions(
    // The alert's style: .informational, .warning or .critical.
    alertStyle: .informational,
    // The buttons, in order. At least one.
    buttons: buttons,
    // Show the help button. Defaults to false.
    showsHelp: true,
    // Show the suppression checkbox. Defaults to false.
    showsSuppressionButton: true,
    // The checkbox title. nil uses the system's title.
    suppressionButtonTitle: "Don't show this again",
    // The icon that replaces the app icon (see the table below). nil keeps the app icon.
    icon: IconConfiguration(
        type: .systemSymbol,
        value: "info.square.fill",
        renderingMode: .palette,
        colors: ["white", "systemblue", "systemblue"],
        size: 64,
        weight: .regular,
        scale: .medium
    ),
    // A view below the message text. Defaults to nil.
    accessoryView: nil
)
// Called on the main thread each time the help button is pressed. The alert stays open.
options.onHelp = {
    logger.debug("[ShowDialog] help pressed")
}

MacDialogManager.shared.showDialog(
    // The title. It must not be empty.
    title: "Hello from macOS",
    // The text under the title. nil shows none.
    message: "This is a native macOS dialog!",
    options: options
) { result in
    // Called once, on the main thread.
    switch result {
    case .success(let dialogResult):
        // dialogResult.buttonIndex: 0 for "OK", 1 for "Cancel", 2 for "Delete".
        // dialogResult.buttonTitle: the pressed button's title.
        // dialogResult.suppressionButtonState: whether the checkbox was checked.
        logger.debug("[ShowDialog] button: \(dialogResult.buttonIndex, privacy: .public)")
    case .failure(let error):
        // For example .invalidConfiguration for an empty title, or .cancelledBySystem.
        logger.error("[ShowDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowDialog.webp" alt="Example_MacDialogManager_ShowDialog" width="400" />
</p>

`IconConfiguration` replaces the app icon of the alert. `validateIconConfiguration()` checks one before you use it; the library checks it too and completes with `.invalidConfiguration` when it is invalid (see the table below).

| `type` | `value` | Other fields |
|---|---|---|
| `.systemSymbol` | An SF Symbols name, for example `"info.square.fill"`. Required | `renderingMode` is required (`.monochrome`, `.hierarchical`, `.palette`, `.multicolor`). `.palette` takes 1 to 3 `colors`, `.hierarchical` uses the first one. Colors are `#RRGGBB` or a system color name such as `"systemblue"`. `size` (points), `weight` and `scale` are optional; an alert may ignore `size` and `scale` |
| `.filePath` | The path of an image file. Required | - |
| `.namedImage` | The name of an image in the app's bundle (`NSImage(named:)`). Required | - |
| `.appIcon` | Not used | - |
| `.systemImage` | The name of a system image, for example `"NSCaution"`. Required | - |

`IconConfiguration.from(json:)`, which the 1.x Unity bridge used, is deprecated: build the value with `IconConfiguration(type:value:renderingMode:colors:size:weight:scale:)`.

<!-- id: showfiledialog-file-picker-dialog -->
### ShowFileDialog - File picker dialog

- Displays an open panel that chooses one file.
- `allowedContentTypes` takes filename extensions without the dot; `nil` does not filter. `directoryURL` is the folder the panel starts in; `nil` lets the system choose.

```swift
MacDialogManager.shared.showFileDialog(
    // The panel's title. It must not be empty.
    title: "Select a file",
    // The text shown in the panel. nil shows none.
    message: "Please select a file to open.",
    // Filename extensions to allow. nil does not filter.
    allowedContentTypes: ["txt", "png"],
    // The folder to start in. nil lets the system choose.
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        if openResult.isCancelled {
            // Closed without choosing: filePaths is [] and fileCount is 0.
        } else {
            // openResult.filePaths: one path. Log the count, not the path.
            logger.debug("[ShowFileDialog] files: \(openResult.fileCount, privacy: .public)")
        }
    case .failure(let error):
        logger.error("[ShowFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowFileDialog.webp" alt="Example_MacDialogManager_ShowFileDialog" width="1000" />
</p>

<!-- id: showmultifiledialog-multi-file-picker-dialog -->
### ShowMultiFileDialog - Multi-file picker dialog

- Displays an open panel that chooses one or more files.

```swift
MacDialogManager.shared.showMultiFileDialog(
    title: "Select files",
    message: "Please select files to open.",
    allowedContentTypes: ["txt", "png"],
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: the chosen files, [] when the panel was closed without choosing.
        // openResult.directoryURL: the directory the panel showed when it closed.
        logger.debug("[ShowMultiFileDialog] files: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowMultiFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowMultiFileDialog.webp" alt="Example_MacDialogManager_ShowMultiFileDialog" width="1000" />
</p>

<!-- id: showfolderdialog-folder-picker-dialog -->
### ShowFolderDialog - Folder picker dialog

- Displays an open panel that chooses one folder. The title defaults to `"Select Folder"`.

```swift
MacDialogManager.shared.showFolderDialog(
    title: "Select a folder",
    message: "Please select a folder to open.",
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: one folder, [] when the panel was closed without choosing.
        logger.debug("[ShowFolderDialog] folders: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowFolderDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowFolderDialog.webp" alt="Example_MacDialogManager_ShowFolderDialog" width="1000" />
</p>

<!-- id: showmultifolderdialog-multi-folder-picker-dialog -->
### ShowMultiFolderDialog - Multi-folder picker dialog

- Displays an open panel that chooses one or more folders. The title defaults to `"Select Folders"`.

```swift
MacDialogManager.shared.showMultiFolderDialog(
    title: "Select folders",
    message: "Please select folders to open.",
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: the chosen folders, [] when the panel was closed without choosing.
        logger.debug("[ShowMultiFolderDialog] folders: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowMultiFolderDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowMultiFolderDialog.webp" alt="Example_MacDialogManager_ShowMultiFolderDialog" width="1000" />
</p>

`showOpenDialog(title:message:options:completion:)` takes an `OpenDialogOptions` for anything the four methods above do not set: `canChooseFiles`, `canChooseDirectories`, `allowsMultipleSelection`, `showsHiddenFiles`, `canCreateDirectories`, `treatsFilePackagesAsDirectories`, `allowsOtherFileTypes`, `prompt` (the confirm button, `"Choose"` by default) and others.

<!-- id: showsavefiledialog-save-file-dialog -->
### ShowSaveFileDialog - Save file dialog

- Displays a save panel. The title defaults to `"Save File"`; an empty title fails with `.invalidConfiguration` (since 2.0.0).
- `nameFieldStringValue` is the proposed file name. The library returns the chosen path and does not write the file.

```swift
MacDialogManager.shared.showSaveFileDialog(
    title: "Save File",
    message: "Choose a destination",
    // The proposed file name. nil leaves the field empty.
    nameFieldStringValue: "default",
    // Filename extensions to allow. nil does not filter.
    allowedContentTypes: ["txt"],
    directoryURL: nil
) { result in
    switch result {
    case .success(let saveResult):
        if saveResult.isCancelled {
            // Closed without choosing: filePath is "".
        } else {
            // saveResult.filePath: where to write. saveResult.directoryURL: its folder.
            logger.debug("[ShowSaveFileDialog] chosen")
        }
    case .failure(let error):
        logger.error("[ShowSaveFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowSaveFileDialog.webp" alt="Example_MacDialogManager_ShowSaveFileDialog" width="600" />
</p>

<!-- id: showqueueddialogs-one-request-one-result -->
### ShowQueuedDialogs - One request, one result

- `show(_:presenter:requestBox:completion:)` shows one `DialogRequest` and calls `completion` exactly once, on the main thread, with `Result<DialogAnswer, DialogError>`.
- `show(_:presenter:requestBox:)` without a completion is `async throws(DialogError)` and returns the `DialogAnswer`. Canceling the `Task` does not cancel the dialog: pass a `RequestBox` and call `cancel(_:)` (see [ShowDialogThenCancel - Canceling a dialog](#showdialogthencancel-canceling-a-dialog)).
- The sample requests two alerts in one action. The second one waits in the library's queue and opens after the first one has closed.

| Request (`DialogRequest`) | Answer (`DialogAnswer`) |
|---|---|
| `.alert(title:message:style:buttons:suppression:icon:onHelp:)` | `.button(index:title:suppressionChecked:)`: the position of the button in `buttons` (from 0), its title, and whether the suppression checkbox was checked |
| `.openPanel(title:message:options:)` | `.openPanel(paths:directory:)`: `paths` is `[]` and `directory` is `""` when the panel was closed without choosing (an answer, not a failure) |
| `.savePanel(title:message:nameFieldStringValue:allowedContentTypes:directoryURL:)` | `.savePanel(path:)`: `path` is `nil` when the panel was closed without choosing |

- `style` is a `DialogStyle` (`.informational`, `.warning`, `.critical`). `suppression: DialogSuppression(title:)` shows the suppression checkbox (`title: nil` uses the system's title), and `onHelp` shows the help button. `accessoryView` is available only through `showDialog`.
- The values of a request are plain data, so a request can be built on any thread.
- `DialogAnswer` and `DialogError` can gain cases in a later version. The library is built with library evolution, so a `switch` over its enums needs an `@unknown default` branch even when it lists every case.

```swift
import MacLibrary

let request = DialogRequest.alert(
    title: "Queued dialog 1",
    message: "Shown with the 2.0.0 API.",
    style: .informational,
    buttons: [DialogButton(title: "OK", isDefault: true)],
    suppression: nil,
    icon: nil,
    onHelp: nil
)

// Two requests in one action: the second opens after the first has closed.
for number in [1, 2] {
    let alert = DialogRequest.alert(title: "Queued dialog \(number)", message: "Shown with the 2.0.0 API.",
                                    style: .informational, buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil)
    MacDialogManager.shared.show(alert) { result in
        switch result {
        case .success(.button(let index, let title, let suppressionChecked)):
            // index: 0 ("OK").
            _ = (index, title, suppressionChecked)
        case .success(let answer):
            // .openPanel or .savePanel for the other kinds of request.
            print(answer)
        case .failure(let error):
            // error.errorCode: 1301 to 1308.
            print(error.errorCode)
        }
    }
}

// The async form.
Task {
    do {
        let answer = try await MacDialogManager.shared.show(request)
        switch answer {
        case .button(let index, _, _):
            print(index)
        case .openPanel(let paths, _):
            print(paths.count)
        case .savePanel(let path):
            print(path == nil)
        @unknown default:
            break
        }
    } catch {
        // error is a DialogError.
        print(error.errorCode)
    }
}
```

The request ends without an answer in these cases.

| `DialogError` | `errorCode` | When |
|---|---|---|
| `.invalidConfiguration(String)` | 1301 | An empty title, more than one default button, or an invalid `IconConfiguration` (see the table in [ShowDialog](#showdialog-basic-dialog)). The value describes the problem in English |
| `.noButtons` | 1302 | An alert without buttons |
| `.noPresenter` | 1303 | `presenter` is `.keyOrMainWindow` or `.window(_:)`, and no window was found |
| `.notForeground` | 1304 | `presenter` is `.foreground`, and the app is not in the foreground |
| `.cancelled` | 1305 | `cancel(_:)` ended the request |
| `.cancelledBySystem` | 1306 | The app or the system ended the dialog's modal session (`NSApp.abortModal()`, `NSApp.stopModal()`) without a button or a choice |
| `.invalidRequest` | 1307 | The `RequestBox` passed in is already used by another request. The first request is not affected |
| `.executionFailed(FailureDetail?)` | 1308 | The dialog returned something the library does not know, or the system failed; the detail holds the system error's domain and code when there is one |

- `localizedDescription` of `DialogError` is a fixed English sentence, for logs. Do not show it to users as it is; branch on the case or `errorCode`.

<!-- id: showdialogthencancel-canceling-a-dialog -->
### ShowDialogThenCancel - Canceling a dialog

- `cancel(_:)` takes the `RequestBox` of a request. The completion is called at once with `.failure(.cancelled)`, also when the request has not started yet, and the request's `onHelp` is not called after it. A request that already completed is not changed.
- `cancel(_:)` may be called from any thread and does not wait for the main thread. The completion is delivered on the main thread through the main run loop, not through the main queue, so it arrives even while the app runs a modal session of its own from inside a block of the main queue; it is not ordered with completions that the main queue delivers.
- The dialog closes on its own: a request still waiting in the queue never shows, and an open dialog closes at once. When a modal session of the app is open above it, the library's dialog closes as soon as that session closes, so it can stay visible for a while after its completion.
- To hold the box, create it with `RequestBox()` and pass it as `requestBox`. A box belongs to one request: passing it to a second request ends that request with `.invalidRequest`. A box canceled before its request starts makes the request end at once as `.cancelled` without showing anything.
- The sample cancels the request from a background queue when the help button is pressed.

```swift
import MacLibrary

let box = RequestBox()
let request = DialogRequest.alert(
    title: "This dialog closes itself",
    message: "Press help to cancel it.",
    style: .informational,
    buttons: [DialogButton(title: "OK", isDefault: true)],
    suppression: nil,
    icon: nil,
    onHelp: {
        // The help button cancels the request from a background queue.
        DispatchQueue.global().async {
            MacDialogManager.shared.cancel(box)
        }
    }
)
MacDialogManager.shared.show(request, requestBox: box) { result in
    // .failure(.cancelled) (1305) when cancel(_:) came before a button was pressed.
    print(result)
}
```

<!-- id: showdialogwithtick-the-main-queue-while-a-dialog-is-open -->
### ShowDialogWithTick - The main queue while a dialog is open

- While a dialog of this library is open, blocks queued on the main queue and work on the main actor keep running. The sample checks, every 0.1 seconds from `DispatchQueue.main.asyncAfter`, whether its alert is the modal window, and reports `tick: during the dialog` while the alert is still open.
- Code that relied on the 1.x behavior, where everything on the main queue waited until the dialog closed, has to expect such work to run during the dialog (and re-enter code it did not expect to run then).

```swift
import AppKit
import MacLibrary

let title = "The main queue runs while this is open"
MacDialogManager.shared.show(.alert(title: title, message: "Shown with the 2.0.0 API.", style: .informational,
                                    buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil)) { result in
    print(result)
}

// Runs while the alert is open: NSApp.modalWindow is the alert's window.
DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
    print(NSApp.modalWindow != nil)
}
```

<!-- id: showdialogunderhostalert-under-the-apps-own-alert -->
### ShowDialogUnderHostAlert - Under the app's own alert

- The sample waits until the library's alert is shown, opens its own `NSAlert` on top of it, cancels the library's request 0.5 seconds later from a background queue, and closes its own alert 5 seconds after opening it, with a timer added for the modal run loop mode.
- The library's completion (`.cancelled`) comes at the cancellation, while the app's alert is still open. The library's alert stays under the app's alert until the app's alert closes, and then closes.
- A dialog of this library never closes a modal session of the app: it ends only its own.

```swift
import AppKit
import MacLibrary

let box = RequestBox()
MacDialogManager.shared.show(.alert(title: "This dialog is cancelled under the app's alert", message: "Shown with the 2.0.0 API.",
                                    style: .informational, buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil),
                             requestBox: box) { result in
    // .failure(.cancelled), while the app's own alert is still the modal window.
    print(result)
}
runHostAlertWhenShown(cancelling: box)

// The library's alert is shown after the call returned: wait until it is the modal window.
@MainActor
func runHostAlertWhenShown(cancelling box: RequestBox) {
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) {
        guard NSApp.modalWindow != nil else {
            runHostAlertWhenShown(cancelling: box)
            return
        }
        runHostAlert(cancelling: box)
    }
}

// The app's own alert on top of the library's. The library's request is canceled 0.5 seconds
// later, and the app's alert is closed after 5 seconds by a timer of the modal run loop mode.
@MainActor
func runHostAlert(cancelling box: RequestBox) {
    let host = NSAlert()
    host.messageText = "The app's own alert"
    host.addButton(withTitle: "Close")
    DispatchQueue.global().asyncAfter(deadline: .now() + 0.5) {
        MacDialogManager.shared.cancel(box)
    }
    let closer = Timer(timeInterval: 5, repeats: false) { _ in
        MainActor.assumeIsolated { NSApp.stopModal() }
    }
    RunLoop.main.add(closer, forMode: .modalPanel)
    _ = host.runModal()
    closer.invalidate()
    // The library's alert closes after this one has closed.
}
```

<!-- id: presenter-what-is-checked-before-showing -->
### Presenter - What is checked before showing

- `presenter` is a `PresenterSelection`. A dialog of this library is application-modal whatever `presenter` is; `presenter` only decides what is checked before it is shown. The `show...` methods always use `.applicationModal`.

| `presenter` | Checked before showing | Fails with |
|---|---|---|
| `.applicationModal` (default) | Nothing. The dialog is shown also in an app without windows (a menu bar app, or with every window closed) | - |
| `.keyOrMainWindow` | The app has a key window, or else a main window, that is not a panel or the window of a modal session | `.noPresenter` |
| `.foreground` | That window, and the app is active and the window is visible, not minimized and on the active Space. The C ABI always uses this | `.notForeground` |
| `.window(_:)` | The closure returns a window. It is called once, on the main thread | `.noPresenter` |

- A dialog that is open stays open when the app goes to the background; the user can answer it after coming back.

```swift
import MacLibrary

// Show only while the app is in the foreground.
MacDialogManager.shared.show(.savePanel(title: "Save File", message: "Choose a destination",
                                        nameFieldStringValue: "default", allowedContentTypes: ["txt"],
                                        directoryURL: nil),
                             presenter: .foreground) { result in
    if case .failure(.notForeground) = result {
        // The app was not in the foreground; nothing was shown.
    }
}
```

<!-- id: not-verified -->
## Not verified

These have not been checked in 2.0.0. Do not rely on them without trying them in your app.

- Dialogs and panels with several screens, and while the app's windows are on another Space. The virtual machines used for the tests have one screen and one Space.
- How the icon and the suppression checkbox of an alert look. It needs a person to look, and that has not been done.
- Whether an open panel grays out the files that `allowedContentTypes` leaves out. It needs a person to look, and that has not been done.

<!-- id: c-abi -->
## C ABI

- The same dialogs for C, and for any language that can call a C function (C#, Dart, Rust and others). A Swift app calls `MacDialogManager` instead.
- Embed `mac-native-toolkit-capi-{{lib.macos}}.xcframework` and `mac-native-toolkit-{{lib.macos}}.xcframework`, both with **Embed & Sign** and both of the same version: the C ABI calls the Swift API. Include `<MacLibraryCApi/NativeToolkitC/Dialog.h>`, or `<NativeToolkitC/Dialog.h>` with `dist/{{release}}/mac/include` on the header search path. The requirements and the steps to add them are in [Supported platform: macOS](index.md#supported-platform-macos-arm64-x86-64), and the rules common to every feature in [C ABI](index.md#c-abi), on the manual top.
- The headers are plain C99 and include nothing but `<stddef.h>` and `<stdint.h>`. Strings are NUL-terminated UTF-8 and are checked strictly: invalid UTF-8 is rejected. A `NULL` message shows none. A `NULL` title is passed as empty, and an empty title completes with `NTK_DIALOG_ERROR_INVALID_PARAMETER`.
- A request struct is filled with zeros and given its own `sizeof` in `struct_size`; the zeros are the defaults, and the `reserved` fields have to stay 0. An open panel request with a title and the other fields zero-filled chooses one file; a fully zero-filled request has an empty title and completes with `NTK_DIALOG_ERROR_INVALID_PARAMETER`. Flags are `uint8_t`: 0 is false, any other value true.
- The C ABI is asynchronous only. Every function may be called from any thread and never waits for the main thread. The return value only says whether the request was accepted. A call rejected on entry never calls the callback, and calls `release` (when it is not `NULL`) on the calling thread before it returns.
- An accepted request completes exactly once, on the main thread, and `release` follows, exactly once. Neither runs inside the call that started the request. Called off the main thread, the completion may arrive before that call returns, so tie a completion to its request through `user_data`. `*out_request_id` is written before the function returns.
- The C ABI shows a dialog only while the app is in the foreground (the Swift API's `.foreground`): the app is active and its key window, or else its main window, is visible, not minimized and on the active Space. Otherwise the request completes with `NTK_DIALOG_ERROR_NOT_FOREGROUND`. An app without windows (a menu bar app) cannot show a dialog through the C ABI; the Swift API's default `.applicationModal` can.
- The dialog is application-modal and waits in the library's queue, as in the Swift API. While it is open, the completions, events and `release` of other requests keep arriving on the main thread, and a callback may start another dialog, which opens after this one closed.
- The help button of an alert calls `help` (when it is not `NULL`) zero or more times, on the main thread, before the completion of the same request; the alert stays open. It is never called after the completion.
- The `ntk_dialog_result` handed to the callback is owned by the receiver, which frees it with `ntk_dialog_result_free`, during the callback or later, on any thread. It is `NULL` unless the error is `NTK_DIALOG_ERROR_NONE`. The readers return pointers into the result that stay valid until it is freed; `out_size` may be `NULL`. `ntk_dialog_result_free(NULL)` does nothing. `system_code` and `ntk_last_system_code()` are always 0 on macOS.
- Request IDs are `uint64_t` and never reused. `ntk_dialog_cancel` takes one from any thread, does not wait, and returns `NTK_DIALOG_ERROR_NONE`; it ignores an unknown ID or a request that already completed. The canceled request completes at once with `NTK_DIALOG_ERROR_CANCELED`, on the main thread through the main run loop (not the main queue), also while a modal session of the app is open. The dialog itself closes as in the Swift API: when a modal session of the app is open above it, it stays on screen until that session closes.
- A dialog closed by the app's `NSApp.abortModal()` or `NSApp.stopModal()` completes with `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM`. Closing the dialog's window does not end it.
- A callback must not block the main thread for long or let an exception escape (C++, Objective-C, a Rust panic, a C# exception).
- A panel's paths can be read and written while the process lives, sandboxed or not (see [MacDialogManager](#macdialogmanager) for the entitlements).

<!-- id: alerts -->
### Alerts

`ntk_dialog_result_answer_kind` is `NTK_DIALOG_ANSWER_BUTTON` for an alert. `ntk_dialog_result_button_index` is the position of the pressed button in `buttons`, from 0. The answer kinds can grow in a later version: write a `default` branch.

```c
static void NTK_CALL on_alert_help(void* user_data, uint64_t request_id)
{
    /* On the main thread, each time the help button is pressed. The alert stays open. */
    (void)user_data; (void)request_id;
}

static void NTK_CALL on_alert_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    /* On the main thread, once per accepted request. system_code is always 0 on macOS. */
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        /* result is NULL. CANCELED after ntk_dialog_cancel, CANCELED_BY_SYSTEM when the app ended
           the modal session, NOT_FOREGROUND when the app was not in the foreground,
           INVALID_PARAMETER for an empty title or more than one default button. */
        return;
    }
    switch (ntk_dialog_result_answer_kind(result)) {
    case NTK_DIALOG_ANSWER_BUTTON: {
        int32_t index = ntk_dialog_result_button_index(result);              /* 0 for "OK" */
        size_t size = 0;
        const char* title = ntk_dialog_result_button_title(result, &size);   /* "OK" */
        int32_t suppressed = ntk_dialog_result_suppression_checked(result);  /* 1 when checked */
        (void)index; (void)title; (void)suppressed;
        break;
    }
    default:
        break;
    }
    /* The result belongs to the receiver. Free it here, or later on any thread. */
    ntk_dialog_result_free(result);
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* Called exactly once: on the main thread after the completion, or on the calling
       thread before the call returns when the call was rejected. */
    (void)user_data;
}

ntk_dialog_alert_button buttons[3];
memset(buttons, 0, sizeof(buttons));
buttons[0].struct_size = (uint32_t)sizeof(buttons[0]);
buttons[0].title = "OK";
buttons[0].is_default = 1;                        /* the default button (Return) */
buttons[1].struct_size = (uint32_t)sizeof(buttons[1]);
buttons[1].title = "Cancel";
buttons[1].key_equivalent = "\x1b";               /* Escape */
buttons[2].struct_size = (uint32_t)sizeof(buttons[2]);
buttons[2].title = "Delete";
buttons[2].key_equivalent = "d";

const char* const colors[] = { "white", "systemblue", "systemblue" };
ntk_dialog_icon icon;
memset(&icon, 0, sizeof(icon));
icon.struct_size = (uint32_t)sizeof(icon);
icon.kind = NTK_DIALOG_ICON_SYSTEM_SYMBOL;
icon.value = "info.square.fill";
icon.rendering_mode = NTK_DIALOG_ICON_RENDERING_PALETTE;  /* a symbol needs a rendering mode */
icon.colors = colors;
icon.color_count = 3;                             /* 1 to 3 for PALETTE */
icon.point_size = 64.0;                           /* 0: the default */
icon.weight = NTK_DIALOG_ICON_WEIGHT_REGULAR;     /* 0: the default */
icon.scale = NTK_DIALOG_ICON_SCALE_MEDIUM;        /* 0: the default */

ntk_dialog_alert_request alert;
memset(&alert, 0, sizeof(alert));
alert.struct_size = (uint32_t)sizeof(alert);
alert.title = "Hello from macOS";                 /* must not be empty */
alert.message = "This is a native macOS dialog!"; /* NULL: no message */
alert.style = NTK_DIALOG_STYLE_INFORMATIONAL;
alert.buttons = buttons;
alert.button_count = 3;                           /* at least 1 */
alert.icon = &icon;                               /* NULL: the app icon */
alert.show_suppression = 1;
alert.suppression_title = "Don't show this again"; /* NULL: the system's title */

uint64_t request_id = 0;
ntk_dialog_error error = ntk_dialog_show_alert_async(&alert, &on_alert_help, &on_alert_result, NULL,
                                                     &release_user_data, &request_id);
if (error != NTK_DIALOG_ERROR_NONE) {
    /* Rejected: the callback is never called, and release_user_data has already run. */
    return;
}

/* Later, from any thread: the request completes with NTK_DIALOG_ERROR_CANCELED and the alert
   closes. A finished or unknown ID does nothing. */
ntk_dialog_cancel(request_id);
```

<!-- id: open-and-save-panels -->
### Open and save panels

A panel closed without choosing is not an error: the request completes with `NTK_DIALOG_ERROR_NONE`, `ntk_dialog_result_path_count` is 0 for an open panel, and `ntk_dialog_result_save_path` is `NULL` for a save panel. `ntk_dialog_result_directory` is, for an open panel, the directory the panel showed when it closed and, for a save panel, the folder of the chosen path; it is `""` for a panel closed without choosing, and `NULL` only for an alert. `allowed_types` holds filename extensions without the dot; `NULL` and 0 do not filter. `directory` `NULL` lets the system choose the starting folder; `""` is rejected.

```c
static void NTK_CALL on_panel_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    switch (ntk_dialog_result_answer_kind(result)) {
    case NTK_DIALOG_ANSWER_OPEN_PANEL: {
        size_t count = ntk_dialog_result_path_count(result);   /* 0: closed without choosing */
        for (size_t i = 0; i < count; ++i) {
            size_t size = 0;
            const char* path = ntk_dialog_result_path_at(result, i, &size);   /* UTF-8 */
            (void)path;
        }
        const char* directory = ntk_dialog_result_directory(result, NULL);
        (void)directory;
        break;
    }
    case NTK_DIALOG_ANSWER_SAVE_PANEL: {
        const char* path = ntk_dialog_result_save_path(result, NULL);   /* NULL: closed without choosing */
        (void)path;
        break;
    }
    default:
        break;
    }
    ntk_dialog_result_free(result);
}

/* --- Open panel: files ------------------------------------------------ */
const char* const types[] = { "txt", "png" };

ntk_dialog_open_panel_request open;
memset(&open, 0, sizeof(open));
open.struct_size = (uint32_t)sizeof(open);
open.title = "Select files";
open.message = "Please select files to open.";
open.choose = NTK_DIALOG_CHOOSE_FILES;            /* 0: files */
open.allows_multiple = 1;                         /* 0: one file */
open.allowed_types = types;
open.allowed_type_count = 2;
open.directory = NULL;                            /* NULL: the system chooses */

ntk_dialog_error error = ntk_dialog_show_open_panel_async(&open, &on_panel_result, NULL, NULL, NULL);

/* --- Open panel: one folder -------------------------------------------- */
ntk_dialog_open_panel_request folder;
memset(&folder, 0, sizeof(folder));
folder.struct_size = (uint32_t)sizeof(folder);
folder.title = "Select a folder";
folder.message = "Please select a folder to open.";
folder.choose = NTK_DIALOG_CHOOSE_DIRECTORIES;

error = ntk_dialog_show_open_panel_async(&folder, &on_panel_result, NULL, NULL, NULL);

/* --- Save panel ------------------------------------------------------- */
const char* const save_types[] = { "txt" };

ntk_dialog_save_panel_request save;
memset(&save, 0, sizeof(save));
save.struct_size = (uint32_t)sizeof(save);
save.title = "Save File";
save.message = "Choose a destination";
save.name_field = "default";                      /* NULL: an empty name */
save.allowed_types = save_types;
save.allowed_type_count = 1;

/* out_request_id may be NULL; the request then cannot be canceled. */
error = ntk_dialog_show_save_panel_async(&save, &on_panel_result, NULL, NULL, NULL);
```

| Error | Returned or completed | Meaning |
|---|---|---|
| `NTK_DIALOG_ERROR_NONE` | Both | Accepted, or answered (also a panel closed without choosing) |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | Returned | A `NULL` request or callback, invalid UTF-8, a `struct_size` below the 2.0.0 size, a nonzero reserved field, no button or a button without a title, a style, icon kind (0 included), rendering mode, weight, scale or `choose` out of range, a `point_size` that is negative or not finite, a `NULL` array with a nonzero count, a `suppression_title` while `show_suppression` is 0, or a `directory` of `""` |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | Completed | An empty title (a `NULL` title included), more than one default button, or an invalid icon, such as a symbol without a rendering mode or a palette without 1 to 3 colors (`DialogError.invalidConfiguration`) |
| `NTK_DIALOG_ERROR_NOT_SUPPORTED` | Returned | A newer `struct_size` with nonzero fields this library does not know |
| `NTK_DIALOG_ERROR_CANCELED` | Completed | `ntk_dialog_cancel` (`DialogError.cancelled`) |
| `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` | Completed | The app ended the dialog's modal session (`DialogError.cancelledBySystem`) |
| `NTK_DIALOG_ERROR_NOT_FOREGROUND` | Completed | The app was not in the foreground when the dialog was about to be shown (`DialogError.notForeground`) |
| `NTK_DIALOG_ERROR_SHOW_FAILED` | Completed | The dialog returned something the library does not know, or the system failed (`DialogError.executionFailed`) |

`NTK_DIALOG_ERROR_NOT_INITIALIZED`, `NTK_DIALOG_ERROR_UNKNOWN`, `NTK_DIALOG_ERROR_OUT_OF_MEMORY` and `NTK_DIALOG_ERROR_HOST_START_FAILED` are declared but not returned on macOS.

| Swift API | C ABI |
|---|---|
| `show(.alert(...), presenter: .foreground)`, `showDialog` | `ntk_dialog_show_alert_async` |
| `show(.openPanel(...), presenter: .foreground)`, `showFileDialog`, `showMultiFileDialog`, `showFolderDialog`, `showMultiFolderDialog` | `ntk_dialog_show_open_panel_async` (`choose`, `allows_multiple`) |
| `show(.savePanel(...), presenter: .foreground)`, `showSaveFileDialog` | `ntk_dialog_show_save_panel_async` |
| `cancel(_:)` | `ntk_dialog_cancel` |
| `onHelp` | The `help` callback of `ntk_dialog_show_alert_async` |
| `DialogAnswer` | `ntk_dialog_result_answer_kind` |
| `DialogAnswer.button(index:title:suppressionChecked:)` | `ntk_dialog_result_button_index`, `ntk_dialog_result_button_title`, `ntk_dialog_result_suppression_checked` |
| `DialogAnswer.openPanel(paths:directory:)` | `ntk_dialog_result_path_count`, `ntk_dialog_result_path_at`, `ntk_dialog_result_directory` |
| `DialogAnswer.savePanel(path:)` | `ntk_dialog_result_save_path` |
| - | `ntk_dialog_result_free` |

The Swift API has more than the C ABI: `accessoryView`, the `OpenDialogOptions` that the C open panel request does not have (the C request has what to choose, `allows_multiple`, `allowed_types` and `directory`; only Swift has `showsHiddenFiles`, `canCreateDirectories`, `canSelectHiddenExtension`, `treatsFilePackagesAsDirectories`, `allowsOtherFileTypes`, `resolvesAliases`, `isExtensionHidden` and `prompt`), a dialog in an app without a window in the foreground (`.applicationModal`), and choosing the window to check (`.keyOrMainWindow`, `.window(_:)`).
