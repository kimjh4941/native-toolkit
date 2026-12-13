---
title: "Dialog across the OSes"
description: "What the dialog feature offers on each OS, where the behavior differs, and where each contract is written."
sidebar:
  label: "Dialog"
  order: 11
---

Asking the user something, or letting the user choose a file or a folder, in the system's own dialogs. This page compares the OSes and points to the guides; it holds no contract of its own.

<!-- id: purpose-and-terms -->
## Purpose and terms

| Term | Meaning |
|---|---|
| Alert, message box | A dialog with a message and buttons. Windows calls it a message box |
| Action sheet | iOS's list of actions, shown from the bottom of the screen or, on an iPad, as a popover |
| Panel, picker | The system's dialog that chooses files or folders: a panel on macOS, a picker on Windows |
| Presenter, owner | What a dialog is shown from: a view controller on iOS, a window on Windows. On macOS `presenter` only says what is checked before the dialog is shown |
| Cancel | Three different things: a button the user pressed, a panel closed without choosing, and a request ended by the app's code. The tables tell them apart |

<!-- generated: scripts/common/spec_pages.py write. Edit website/spec/dialog.json instead. -->

<!-- id: operations-by-os -->
## Operations by OS

What to call on each OS. — means that the library does not have the operation there. Two names on one row need not behave the same: the sections they link to hold the contract.

<!-- id: questions -->
### Questions

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| A message with one button | [`DialogRequest.Alert`](../guide/android/dialog.md#basic-dialog) | [`showAlert`](../guide/ios/dialog.md#basic-dialog)<br>[`show(.alert)`](../guide/ios/dialog.md#one-request-one-result) | [`showDialog`](../guide/macos/dialog.md#showdialog-basic-dialog)<br>[`show(.alert)`](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | [`ShowAlert`](../guide/windows/dialog.md#showalert-basic-dialog) |
| A question with two buttons | [`DialogRequest.Confirm`](../guide/android/dialog.md#confirmation-dialog) | [`showConfirmDialog`](../guide/ios/dialog.md#confirmation-dialog)<br>[`show(.confirm)`](../guide/ios/dialog.md#one-request-one-result) | [`showDialog`](../guide/macos/dialog.md#showdialog-basic-dialog)<br>[`show(.alert)`](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | [`ShowAlert`](../guide/windows/dialog.md#showalert-basic-dialog) |
| A question with three buttons | — | [`showDialog`](../guide/ios/dialog.md#iosdialogmanager) | [`showDialog`](../guide/macos/dialog.md#showdialog-basic-dialog)<br>[`show(.alert)`](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | [`ShowAlert`](../guide/windows/dialog.md#showalert-basic-dialog) |
| Enter text | [`DialogRequest.TextInput`](../guide/android/dialog.md#text-input-dialog) | [`showTextInputDialog`](../guide/ios/dialog.md#text-input-dialog)<br>[`show(.textInput)`](../guide/ios/dialog.md#one-request-one-result) | — | — |
| Enter a username and a password | [`DialogRequest.Login`](../guide/android/dialog.md#login-dialog) | [`showLoginDialog`](../guide/ios/dialog.md#login-dialog)<br>[`show(.login)`](../guide/ios/dialog.md#one-request-one-result) | — | — |

<!-- id: files-and-folders -->
### Files and folders

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| Choose a file | — | — | [`showFileDialog`](../guide/macos/dialog.md#showfiledialog-file-picker-dialog)<br>[`show(.openPanel)`](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | [`ShowOpenFile`](../guide/windows/dialog.md#showopenfile-file-picker-dialog) |
| Choose several files | — | — | [`showMultiFileDialog`](../guide/macos/dialog.md#showmultifiledialog-multi-file-picker-dialog)<br>[`show(.openPanel)`](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | [`ShowOpenFiles`](../guide/windows/dialog.md#showopenfiles-multi-file-picker-dialog) |
| Choose a folder | — | — | [`showFolderDialog`](../guide/macos/dialog.md#showfolderdialog-folder-picker-dialog)<br>[`show(.openPanel)`](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | [`ShowPickFolder`](../guide/windows/dialog.md#showpickfolder-folder-picker-dialog) |
| Choose several folders | — | — | [`showMultiFolderDialog`](../guide/macos/dialog.md#showmultifolderdialog-multi-folder-picker-dialog)<br>[`show(.openPanel)`](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | [`ShowPickFolders`](../guide/windows/dialog.md#showpickfolders-multi-folder-picker-dialog) |
| Choose where to save | — | — | [`showSaveFileDialog`](../guide/macos/dialog.md#showsavefiledialog-save-file-dialog)<br>[`show(.savePanel)`](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | [`ShowSaveFile`](../guide/windows/dialog.md#showsavefile-save-file-dialog) |

<!-- id: the-request -->
### The request

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| Wait for the answer without a callback | [`show`](../guide/android/dialog.md#waiting-with-a-coroutine) | [`show(_:presenter:)`](../guide/ios/dialog.md#one-request-one-result) | [`show(_:presenter:requestBox:)`](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | [Every call](../guide/windows/dialog.md#nativetoolkitdialog) |
| Cancel from code | [`cancel`](../guide/android/dialog.md#canceling-a-dialog) | [`cancel`](../guide/ios/dialog.md#canceling-a-dialog) | [`cancel`](../guide/macos/dialog.md#showdialogthencancel-canceling-a-dialog) | — |
| Choose where it is shown, or what is checked first | — | [`presenter`](../guide/ios/dialog.md#choosing-the-view-controller) | [`presenter`](../guide/macos/dialog.md#presenter-what-is-checked-before-showing) | [`request.owner`](../guide/windows/dialog.md#nativetoolkitdialog) |

<!-- id: one-os-only -->
### One OS only

| Operation | OS | API | C function |
|---|---|---|---|
| A question about something destructive | iOS | [`showDestructiveDialog`](../guide/ios/dialog.md#destructive-dialog)<br>[`show(.destructive)`](../guide/ios/dialog.md#one-request-one-result) | [`ntk_dialog_show_destructive_async`](../guide/ios/dialog.md#alert-confirmation-and-destructive-dialogs) |
| Choose one of several actions | iOS | [`showActionSheet`](../guide/ios/dialog.md#action-sheet)<br>[`show(.actionSheet)`](../guide/ios/dialog.md#one-request-one-result) | [`ntk_dialog_show_action_sheet_async`](../guide/ios/dialog.md#action-sheets) |
| Choose one item of a list | Android | [`DialogRequest.SingleChoice`](../guide/android/dialog.md#single-choice-dialog) | [`ntk_dialog_show_single_choice_async`](../guide/android/dialog.md#choice-list-dialogs) |
| Choose any items of a list | Android | [`DialogRequest.MultiChoice`](../guide/android/dialog.md#multi-choice-dialog) | [`ntk_dialog_show_multi_choice_async`](../guide/android/dialog.md#choice-list-dialogs) |
| Open a panel with options of your own | macOS | [`showOpenDialog`](../guide/macos/dialog.md#showmultifolderdialog-multi-folder-picker-dialog) | — |
| Let the user close it outside its buttons | Android | [`DialogOptions`](../guide/android/dialog.md#closing-with-back-or-an-outside-tap) | [`ntk_dialog_show_alert_async`](../guide/android/dialog.md#alert-and-confirmation-dialogs) |

<!-- id: c-functions-by-os -->
## C functions by OS

The same operations in the C ABI. The functions that read a handle, fill a struct or free something are in the sections linked here and in the API reference. A function with the same name can take other arguments on another OS.

| Operation | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| A message with one button | [`ntk_dialog_show_alert_async`](../guide/android/dialog.md#alert-and-confirmation-dialogs) | [`ntk_dialog_show_alert_async`](../guide/ios/dialog.md#alert-confirmation-and-destructive-dialogs) | [`ntk_dialog_show_alert_async`](../guide/macos/dialog.md#alerts) | [`ntk_dialog_show_alert`](../guide/windows/dialog.md#message-box) |
| A question with two buttons | [`ntk_dialog_show_confirm_async`](../guide/android/dialog.md#alert-and-confirmation-dialogs) | [`ntk_dialog_show_confirm_async`](../guide/ios/dialog.md#alert-confirmation-and-destructive-dialogs) | [`ntk_dialog_show_alert_async`](../guide/macos/dialog.md#alerts) | [`ntk_dialog_show_alert`](../guide/windows/dialog.md#message-box) |
| A question with three buttons | — | — | [`ntk_dialog_show_alert_async`](../guide/macos/dialog.md#alerts) | [`ntk_dialog_show_alert`](../guide/windows/dialog.md#message-box) |
| Enter text | [`ntk_dialog_show_text_input_async`](../guide/android/dialog.md#text-input-and-login-dialogs) | [`ntk_dialog_show_text_input_async`](../guide/ios/dialog.md#text-input-and-login-dialogs) | — | — |
| Enter a username and a password | [`ntk_dialog_show_login_async`](../guide/android/dialog.md#text-input-and-login-dialogs) | [`ntk_dialog_show_login_async`](../guide/ios/dialog.md#text-input-and-login-dialogs) | — | — |
| Choose a file | — | — | [`ntk_dialog_show_open_panel_async`](../guide/macos/dialog.md#open-and-save-panels) | [`ntk_dialog_show_open_file`](../guide/windows/dialog.md#file-pickers) |
| Choose several files | — | — | [`ntk_dialog_show_open_panel_async`](../guide/macos/dialog.md#open-and-save-panels) | [`ntk_dialog_show_open_files`](../guide/windows/dialog.md#file-pickers) |
| Choose a folder | — | — | [`ntk_dialog_show_open_panel_async`](../guide/macos/dialog.md#open-and-save-panels) | [`ntk_dialog_show_pick_folder`](../guide/windows/dialog.md#folder-pickers) |
| Choose several folders | — | — | [`ntk_dialog_show_open_panel_async`](../guide/macos/dialog.md#open-and-save-panels) | [`ntk_dialog_show_pick_folders`](../guide/windows/dialog.md#folder-pickers) |
| Choose where to save | — | — | [`ntk_dialog_show_save_panel_async`](../guide/macos/dialog.md#open-and-save-panels) | [`ntk_dialog_show_save_file`](../guide/windows/dialog.md#file-pickers) |
| Cancel from code | [`ntk_dialog_cancel`](../guide/android/dialog.md#alert-and-confirmation-dialogs) | [`ntk_dialog_cancel`](../guide/ios/dialog.md#alert-confirmation-and-destructive-dialogs) | [`ntk_dialog_cancel`](../guide/macos/dialog.md#alerts) | — |

<!-- id: behavior-by-os -->
## Behavior by OS

Each cell is a summary of the section it links to. **The section is the contract**: where the two differ, the section is right. — means that the point does not arise there, or that the guide does not mention it.

<!-- id: behavior-threads-and-results -->
### Threads and results

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| Threads you may call from | [Any](../guide/android/dialog.md#androiddialogmanager) | [Any](../guide/ios/dialog.md#iosdialogmanager) | [Any](../guide/macos/dialog.md#macdialogmanager) | [The UI thread](../guide/windows/dialog.md#nativetoolkitdialog) |
| While the dialog is open | [The call has returned](../guide/android/dialog.md#androiddialogmanager) | [The call has returned](../guide/ios/dialog.md#iosdialogmanager) | [The call has returned; the main queue keeps running](../guide/macos/dialog.md#macdialogmanager) · [ShowDialogWithTick - The main queue while a dialog is open](../guide/macos/dialog.md#showdialogwithtick-the-main-queue-while-a-dialog-is-open) | [The call blocks its thread](../guide/windows/dialog.md#nativetoolkitdialog) |
| Thread your code is called on | [Main](../guide/android/dialog.md#androiddialogmanager) | [Main](../guide/ios/dialog.md#iosdialogmanager) | [Main](../guide/macos/dialog.md#macdialogmanager) | — |
| How often it is called | [Once](../guide/android/dialog.md#androiddialogmanager) | [`show`: once. the button callbacks of `show...`: not if the dialog goes away without a button](../guide/ios/dialog.md#one-request-one-result) · [IosDialogManager](../guide/ios/dialog.md#iosdialogmanager) | [Once](../guide/macos/dialog.md#macdialogmanager) | — |
| A list, a panel or a picker closed without choosing | [`Dismissed`, or the negative button without a value](../guide/android/dialog.md#androiddialogmanager) · [Choice list dialogs](../guide/android/dialog.md#choice-list-dialogs) | [The cancel button](../guide/ios/dialog.md#action-sheet) · [Action sheets](../guide/ios/dialog.md#action-sheets) | [An answer without paths, not an error](../guide/macos/dialog.md#macdialogmanager) · [Open and save panels](../guide/macos/dialog.md#open-and-save-panels) | [`ErrorCode::Canceled`](../guide/windows/dialog.md#nativetoolkitdialog) · [File pickers](../guide/windows/dialog.md#file-pickers) · [Folder pickers](../guide/windows/dialog.md#folder-pickers) |
| Text in logs | [A result hides what the user entered](../guide/android/dialog.md#androiddialogmanager) | [An answer shows only the lengths](../guide/ios/dialog.md#one-request-one-result) | — | — |

<!-- id: behavior-appearing-and-going-away -->
### Appearing and going away

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| In the background | [Fails with `NOT_FOREGROUND`](../guide/android/dialog.md#androiddialogmanager) | [`show` fails with `notForeground`](../guide/ios/dialog.md#one-request-one-result) · [Choosing the view controller](../guide/ios/dialog.md#choosing-the-view-controller) | [Shown; `.foreground` fails with `notForeground`](../guide/macos/dialog.md#presenter-what-is-checked-before-showing) | — |
| A tap outside, or Back | [Closes it, unless `DialogOptions` says no](../guide/android/dialog.md#closing-with-back-or-an-outside-tap) | [An alert stays; an action sheet takes it as cancel on an iPad and from iOS 26](../guide/ios/dialog.md#action-sheet) | — | — |
| A second dialog while one is open | — | [Opens over the first with `.foreground`; may fail otherwise](../guide/ios/dialog.md#choosing-the-view-controller) | [Waits in a queue](../guide/macos/dialog.md#macdialogmanager) · [ShowQueuedDialogs - One request, one result](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | — |
| Closed by the system or by other code | [`HOST_DESTROYED`; a rotation keeps the dialog](../guide/android/dialog.md#androiddialogmanager) | [`dismissedBySystem`](../guide/ios/dialog.md#one-request-one-result) | [`cancelledBySystem`](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) · [ShowDialogUnderHostAlert - Under the app's own alert](../guide/macos/dialog.md#showdialogunderhostalert-under-the-apps-own-alert) | — |
| Canceling from code | [Any thread](../guide/android/dialog.md#canceling-a-dialog) | [Any thread; stays while another screen covers it](../guide/ios/dialog.md#canceling-a-dialog) | [Any thread; stays while a modal session of the app is above it](../guide/macos/dialog.md#showdialogthencancel-canceling-a-dialog) | — |

<!-- id: behavior-errors-c-abi-and-what-is-open -->
### Errors, C ABI and what is open

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| A wrong request | [Throws `IllegalArgumentException`](../guide/android/dialog.md#androiddialogmanager) | [`invalidRequest` for a box used twice](../guide/ios/dialog.md#one-request-one-result) | [`invalidConfiguration` or `noButtons`](../guide/macos/dialog.md#showdialog-basic-dialog) · [ShowQueuedDialogs - One request, one result](../guide/macos/dialog.md#showqueueddialogs-one-request-one-result) | [A `Dialog::Error` with `code` and `systemCode`](../guide/windows/dialog.md#nativetoolkitdialog) |
| C ABI contracts | [Accepted or rejected at once; the answer comes once on the main thread](../guide/android/dialog.md#c-abi) · [Alert and confirmation dialogs](../guide/android/dialog.md#alert-and-confirmation-dialogs) · [Choice list dialogs](../guide/android/dialog.md#choice-list-dialogs) · [Text input and login dialogs](../guide/android/dialog.md#text-input-and-login-dialogs) | [Accepted or rejected at once; the answer comes once on the main thread](../guide/ios/dialog.md#c-abi) · [Alert, confirmation and destructive dialogs](../guide/ios/dialog.md#alert-confirmation-and-destructive-dialogs) · [Action sheets](../guide/ios/dialog.md#action-sheets) · [Text input and login dialogs](../guide/ios/dialog.md#text-input-and-login-dialogs) | [Accepted or rejected at once; needs a window in the foreground](../guide/macos/dialog.md#c-abi) · [Alerts](../guide/macos/dialog.md#alerts) · [Open and save panels](../guide/macos/dialog.md#open-and-save-panels) | [Blocks and returns the answer](../guide/windows/dialog.md#c-abi) · [Message box](../guide/windows/dialog.md#message-box) · [File pickers](../guide/windows/dialog.md#file-pickers) · [Folder pickers](../guide/windows/dialog.md#folder-pickers) |
| Not verified | — | [The login dialog on a device](../guide/ios/dialog.md#not-verified) | [Several screens and Spaces; the look of the alert and of the panel filter](../guide/macos/dialog.md#not-verified) | — |

<!-- id: declared-error-values -->
## Declared error values

The numbers of `NTK_DIALOG_ERROR_*` in the C header of each OS. **The same name can have another number on another OS**, so compare names, not numbers. A header also declares values that its OS never returns: the error tables of the guides say which are returned, and when.

| Name | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| `NONE` | 0 | 0 | 0 | 0 |
| `INVALID_PARAMETER` | 1 | 1 | 1 | 1 |
| `NOT_INITIALIZED` | 2 | 2 | 2 | — |
| `BUFFER_TOO_SMALL` | — | — | — | 3 |
| `NOT_SUPPORTED` | 3 | 3 | 3 | — |
| `SYSTEM_ERROR` | — | — | — | 4 |
| `UNKNOWN` | 4 | 4 | 4 | 5 |
| `OUT_OF_MEMORY` | 5 | 5 | 5 | — |
| `CANCELED` | 6 | 6 | 6 | 2 |
| `CANCELED_BY_SYSTEM` | 7 | 7 | 7 | — |
| `NOT_FOREGROUND` | 8 | 8 | 8 | — |
| `HOST_START_FAILED` | 9 | — | 9 | — |
| `SHOW_FAILED` | 10 | 10 | 10 | — |
