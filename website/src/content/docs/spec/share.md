---
title: "Share across the OSes"
description: "What the share feature offers on each OS, where the behavior differs, and where each contract is written."
sidebar:
  label: "Share"
  order: 13
---

Handing text, URLs, images and files to another app through the system's own share screen. Windows is not covered: the library has no share feature there. This page compares the OSes and points to the guides; it holds no contract of its own.

<!-- id: purpose-and-terms -->
## Purpose and terms

| Term | Meaning |
|---|---|
| Share sheet, Sharesheet, picker | The system's screen on which the user chooses where the content goes: the Sharesheet on Android, the activity sheet on iOS, the sharing service picker on macOS |
| Service, activity, target | What the user chooses on that screen: an app on Android, an activity on iOS, a sharing service on macOS |
| Direct Share | Android's way of offering a recipient inside an app, such as a conversation |

<!-- generated: scripts/common/spec_pages.py write. Edit website/spec/share.json instead. -->

The library does not offer this feature on Windows.

<!-- id: operations-by-os -->
## Operations by OS

What to call on each OS. — means that the library does not have the operation there. Two names on one row need not behave the same: the sections they link to hold the contract.

<!-- id: sharing -->
### Sharing

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) |
|---|---|---|---|
| Share text | [`shareText`](../guide/android/share.md#share-text) | [`share(.text)`](../guide/ios/share.md#share-text) | [`share(.text)`](../guide/macos/share.md#share-text) |
| Share a URL | [`shareText`](../guide/android/share.md#share-url) | [`share(.url)`](../guide/ios/share.md#share-url) | [`share(.url)`](../guide/macos/share.md#share-url) |
| Share an image | [`shareImage`](../guide/android/share.md#image-share) | [`share(.imageFile)`](../guide/ios/share.md#share-image) | [`share(.imageFile)`](../guide/macos/share.md#share-image) |
| Share several images | [`shareImages`](../guide/android/share.md#multiple-images) | [`share(.imageFile)`](../guide/ios/share.md#share-multiple-images) | [`share(.imageFile)`](../guide/macos/share.md#share-multiple-images) |
| Share a file | [`shareFile`](../guide/android/share.md#file-share) | [`share(.file)`](../guide/ios/share.md#share-file) | [`share(.file)`](../guide/macos/share.md#share-file) |
| Share several files | [`shareFiles`](../guide/android/share.md#multiple-files) | [`share(.file)`](../guide/ios/share.md#share-multiple-files) | [`share(.file)`](../guide/macos/share.md#share-multiple-files) |
| Mix kinds in one share | — | [`items`](../guide/ios/share.md#share-multiple-items) | [`items`](../guide/macos/share.md#share-text-and-url) |

<!-- id: what-the-user-sees -->
### What the user sees

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) |
|---|---|---|---|
| Give a title or a preview | [`SharePreviewOptions`](../guide/android/share.md#share-text-with-rich-preview)<br>[`title`](../guide/android/share.md#share-with-subject-and-title) | [`previewTitle`](../guide/ios/share.md#share-url-with-preview) | — |
| Give a subject | [`subject`](../guide/android/share.md#share-with-subject-and-title) | [`subject`](../guide/ios/share.md#share-with-subject) | [`subject`, with `shareViaService` only](../guide/macos/share.md#share-via-mail) |
| Leave services out | — | [`excludedActivityTypes`](../guide/ios/share.md#exclude-activity-types) | [`excludedServiceTitles`](../guide/macos/share.md#share-excluding-services) |
| Choose where it is shown | — | [`presenter`](../guide/ios/share.md#presenter-and-result) | [`presenter`](../guide/macos/share.md#choosing-the-window)<br>[`anchor`](../guide/macos/share.md#share-anchored-to-a-view) |

<!-- id: services-and-results -->
### Services and results

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) |
|---|---|---|---|
| Learn what the user picked | [`shareWithCallback`](../guide/android/share.md#share-with-callback)<br>[`shareForSelection`](../guide/android/share.md#share-for-selection)<br>[`selections`](../guide/android/share.md#selection-event) | [`activityType`](../guide/ios/share.md#iossharemanager) | [`serviceName`](../guide/macos/share.md#macsharemanager) |

<!-- id: one-os-only -->
### One OS only

| Operation | OS | API | C function |
|---|---|---|---|
| Add your own actions | Android | [`shareTextWithActions`](../guide/android/share.md#share-text-with-custom-chooser-action)<br>[`chooserActions`](../guide/android/share.md#chooser-action-events) | [`ntk_share_text`](../guide/android/share.md#opening-the-sharesheet)<br>[`ntk_share_add_chooser_action_listener`](../guide/android/share.md#selection-and-chooser-action-events) |
| Offer recipients of your app | Android | [`registerDirectShareTarget`](../guide/android/share.md#register-direct-share-target)<br>[`removeDirectShareTargets`](../guide/android/share.md#remove-direct-share-target) | [`ntk_share_register_direct_target`](../guide/android/share.md#direct-share-targets)<br>[`ntk_share_remove_direct_targets`](../guide/android/share.md#direct-share-targets) |
| Fill in the recipients | macOS | [`recipients`](../guide/macos/share.md#share-via-mail) | [`ntk_share_with_service_async`](../guide/macos/share.md#sharing-with-a-named-service) |
| Run one service without the picker | macOS | [`shareViaService`](../guide/macos/share.md#share-via-mail) | [`ntk_share_with_service_async`](../guide/macos/share.md#sharing-with-a-named-service) |
| Ask whether a service can share | macOS | [`canPerform`](../guide/macos/share.md#check-if-a-service-can-perform) | — |
| Stop waiting for the pick | Android | [`cancelPendingCallback`](../guide/android/share.md#cancel-pending-callback)<br>[`cancelShareSelection`](../guide/android/share.md#cancel-share-selection) | [`ntk_share_cancel_selection`](../guide/android/share.md#selection-and-chooser-action-events) |

<!-- id: c-functions-by-os -->
## C functions by OS

The same operations in the C ABI. The functions that read a handle, fill a struct or free something are in the sections linked here and in the API reference. A function with the same name can take other arguments on another OS.

| Operation | Android | iOS | macOS |
|---|---|---|---|
| Share text | [`ntk_share_text`](../guide/android/share.md#opening-the-sharesheet) | [`ntk_share_content_async`](../guide/ios/share.md#sharing-content) | [`ntk_share_content_async`](../guide/macos/share.md#sharing-with-the-picker) |
| Share a URL | [`ntk_share_text`](../guide/android/share.md#opening-the-sharesheet) | [`ntk_share_content_async`](../guide/ios/share.md#sharing-content) | [`ntk_share_content_async`](../guide/macos/share.md#sharing-with-the-picker) |
| Share an image | [`ntk_share_image`](../guide/android/share.md#opening-the-sharesheet) | [`ntk_share_content_async`](../guide/ios/share.md#sharing-content) | [`ntk_share_content_async`](../guide/macos/share.md#sharing-with-the-picker) |
| Share several images | [`ntk_share_images`](../guide/android/share.md#opening-the-sharesheet) | [`ntk_share_content_async`](../guide/ios/share.md#sharing-content) | [`ntk_share_content_async`](../guide/macos/share.md#sharing-with-the-picker) |
| Share a file | [`ntk_share_file`](../guide/android/share.md#opening-the-sharesheet) | [`ntk_share_content_async`](../guide/ios/share.md#sharing-content) | [`ntk_share_content_async`](../guide/macos/share.md#sharing-with-the-picker) |
| Share several files | [`ntk_share_files`](../guide/android/share.md#opening-the-sharesheet) | [`ntk_share_content_async`](../guide/ios/share.md#sharing-content) | [`ntk_share_content_async`](../guide/macos/share.md#sharing-with-the-picker) |
| Mix kinds in one share | — | [`ntk_share_content_async`](../guide/ios/share.md#sharing-content) | [`ntk_share_content_async`](../guide/macos/share.md#sharing-with-the-picker) |
| Give a title or a preview | [`ntk_share_text`](../guide/android/share.md#opening-the-sharesheet) | [`ntk_share_content_async`](../guide/ios/share.md#sharing-content) | — |
| Give a subject | [`ntk_share_text`](../guide/android/share.md#opening-the-sharesheet) | [`ntk_share_content_async`](../guide/ios/share.md#sharing-content) | [`ntk_share_with_service_async`](../guide/macos/share.md#sharing-with-a-named-service) |
| Leave services out | — | [`ntk_share_content_async`](../guide/ios/share.md#sharing-content) | [`ntk_share_content_async`](../guide/macos/share.md#sharing-with-the-picker) |
| Learn what the user picked | [`ntk_share_text_for_selection`](../guide/android/share.md#selection-and-chooser-action-events)<br>[`ntk_share_add_selection_listener`](../guide/android/share.md#selection-and-chooser-action-events) | [`ntk_share_result_activity_type`](../guide/ios/share.md#sharing-content)<br>[`ntk_share_result_completed`](../guide/ios/share.md#sharing-content) | [`ntk_share_result_service_name`](../guide/macos/share.md#sharing-with-the-picker)<br>[`ntk_share_result_completed`](../guide/macos/share.md#sharing-with-the-picker) |

<!-- id: behavior-by-os -->
## Behavior by OS

Each cell is a summary of the section it links to. **The section is the contract**: where the two differ, the section is right. — means that the point does not arise there, or that the guide does not mention it.

<!-- id: behavior-threads-and-results -->
### Threads and results

| Point | Android | iOS | macOS |
|---|---|---|---|
| Threads you may call from | [Any; listeners are added on the main thread](../guide/android/share.md#threads-and-events) | [Any](../guide/ios/share.md#threads-and-presenting) | [Any](../guide/macos/share.md#threads-and-presenting) |
| Thread your code is called on | [Main](../guide/android/share.md#threads-and-events) | [Main](../guide/ios/share.md#threads-and-presenting) | [Main](../guide/macos/share.md#threads-and-presenting) |
| When a share ends | [When the Sharesheet opens; the pick comes separately](../guide/android/share.md#share-with-callback) · [Basic Callback](../guide/android/share.md#basic-callback) · [Callback with Rich Preview](../guide/android/share.md#callback-with-rich-preview) · [Selection Event](../guide/android/share.md#selection-event) | [When the sheet ends](../guide/ios/share.md#threads-and-presenting) · [Result Callback](../guide/ios/share.md#result-callback) | [When the picker closes, or the service reports; no time limit](../guide/macos/share.md#threads-and-presenting) |
| Shares that report the pick | [Text only](../guide/android/share.md#share-with-callback) · [Share For Selection](../guide/android/share.md#share-for-selection) | [All](../guide/ios/share.md#threads-and-presenting) | [All](../guide/macos/share.md#threads-and-presenting) |
| When the user closes the sheet | [Nothing is reported](../guide/android/share.md#share-with-callback) | [`completed` is `false`, not an error](../guide/ios/share.md#threads-and-presenting) | [`completed` is `false`, not an error](../guide/macos/share.md#threads-and-presenting) |
| Cancelling from code | [Only the wait for the pick](../guide/android/share.md#cancel-pending-callback) · [Cancel Share Selection](../guide/android/share.md#cancel-share-selection) | [Not possible](../guide/ios/share.md#threads-and-presenting) | [Not possible](../guide/macos/share.md#threads-and-presenting) |

<!-- id: behavior-files-and-foreground -->
### Files and foreground

| Point | Android | iOS | macOS |
|---|---|---|---|
| Files that can be shared | [Those in the app's files, cache and external files folders](../guide/android/share.md#fileprovider) | [Any the app can read by path](../guide/ios/share.md#share-file) | [Any the app can read by path](../guide/macos/share.md#share-file) · [Threads and presenting](../guide/macos/share.md#threads-and-presenting) |
| Type of a file | [From its extension; for one image you give it](../guide/android/share.md#file-share) · [Multiple Images](../guide/android/share.md#multiple-images) | [An image is decoded first](../guide/ios/share.md#share-image) | [An image is decoded first](../guide/macos/share.md#share-image) |
| Items refused before anything is shown | [Blank text, a missing file, a wrong action](../guide/android/share.md#error-handling) · [Share Text with Invalid Action](../guide/android/share.md#share-text-with-invalid-action) | [An empty list, a wrong URL, a missing file or image](../guide/ios/share.md#error-handling) | [An empty list, a wrong URL, a missing file or image](../guide/macos/share.md#error-handling) |
| Where the sheet appears | [Over the app](../guide/android/share.md#c-abi) | [On the view controller of `presenter`; a popover on an iPad](../guide/ios/share.md#threads-and-presenting) · [Presenter and Result](../guide/ios/share.md#presenter-and-result) | [On the window of `presenter`, at `anchor`](../guide/macos/share.md#presenter-and-anchor) · [Choosing the Window](../guide/macos/share.md#choosing-the-window) |
| In the background | [C ABI: `NOT_FOREGROUND`](../guide/android/share.md#c-abi) | [`.foreground` fails with `notForeground`](../guide/ios/share.md#presenter-and-result) · [Share from the Foreground](../guide/ios/share.md#share-from-the-foreground) | [`.foreground` fails with `notForeground`](../guide/macos/share.md#choosing-the-window) |

<!-- id: behavior-two-at-once -->
### Two at once

| Point | Android | iOS | macOS |
|---|---|---|---|
| A second share | [Opens; if it waits for a pick too, the earlier wait ends](../guide/android/share.md#share-with-callback) | [One of the two fails with `presentationFailed`](../guide/ios/share.md#two-shares-in-one-turn) | [Fails with `alreadyInProgress`](../guide/macos/share.md#two-shares-at-once) |
| A share and a dialog of the library | — | [With `.foreground`, the later one opens over the first](../guide/ios/share.md#not-verified) | [One queue: the later one waits](../guide/macos/share.md#share-after-a-dialog) |

<!-- id: behavior-actions-and-recipients -->
### Actions and recipients

| Point | Android | iOS | macOS |
|---|---|---|---|
| Custom actions | [From Android 14; a later share with actions stops the earlier ones, and in C any `ntk_share_text` does](../guide/android/share.md#share-text-with-custom-chooser-action) · [Opening the Sharesheet](../guide/android/share.md#opening-the-sharesheet) | — | — |
| Recipients of your app | [Need a share target in the manifest](../guide/android/share.md#direct-share-target) | — | — |
| Events with no listener | [Dropped](../guide/android/share.md#threads-and-events) | — | — |
| Receiving shares | [Not in the library; the sample shows how](../guide/android/share.md#receiving-incoming-shares) | — | — |

<!-- id: behavior-errors-c-abi-and-what-is-open -->
### Errors, C ABI and what is open

| Point | Android | iOS | macOS |
|---|---|---|---|
| Errors | [`ShareDomainError`, without a message](../guide/android/share.md#error-handling) · [Error values](../guide/android/share.md#error-values) | [`ShareError`](../guide/ios/share.md#error-handling) · [Error values](../guide/ios/share.md#error-values) | [`ShareError` with a number from 1401](../guide/macos/share.md#error-handling) · [Error values](../guide/macos/share.md#error-values) |
| C ABI contracts | [The completion says that the sheet opened; needs the foreground](../guide/android/share.md#c-abi) · [Opening the Sharesheet](../guide/android/share.md#opening-the-sharesheet) · [Selection and chooser action events](../guide/android/share.md#selection-and-chooser-action-events) · [Direct Share targets](../guide/android/share.md#direct-share-targets) | [One function for every kind; needs the foreground and cannot choose the window](../guide/ios/share.md#c-abi) · [Sharing content](../guide/ios/share.md#sharing-content) · [One share sheet at a time](../guide/ios/share.md#one-share-sheet-at-a-time) | [A picker and a named service; needs the foreground and cannot choose the window](../guide/macos/share.md#c-abi) · [Sharing with the picker](../guide/macos/share.md#sharing-with-the-picker) · [Sharing with a named service](../guide/macos/share.md#sharing-with-a-named-service) · [One share at a time](../guide/macos/share.md#one-share-at-a-time) |
| Not verified | — | [A dialog without `.foreground` while the sheet appears; saving to Files on a device; what arrives](../guide/ios/share.md#not-verified) | [What Mail shows; the preview of images; a service title with U+0000](../guide/macos/share.md#not-verified) · [Share Excluding Services](../guide/macos/share.md#share-excluding-services) |

<!-- id: declared-error-values -->
## Declared error values

The numbers of `NTK_SHARE_ERROR_*` in the C header of each OS. **The same name can have another number on another OS**, so compare names, not numbers. A header also declares values that its OS never returns: the error tables of the guides say which are returned, and when.

| Name | Android | iOS | macOS |
|---|---|---|---|
| `NONE` | 0 | 0 | 0 |
| `INVALID_PARAMETER` | 1 | 1 | 1 |
| `NOT_INITIALIZED` | 2 | 2 | 2 |
| `NOT_SUPPORTED` | 3 | 3 | 3 |
| `UNKNOWN` | 4 | 4 | 4 |
| `OUT_OF_MEMORY` | 5 | 5 | 5 |
| `NOT_FOREGROUND` | 6 | 6 | 6 |
| `EMPTY_CONTENT` | 7 | 7 | 7 |
| `NO_SHARE_TARGET` | 8 | — | 8 |
| `FILE_NOT_FOUND` | 9 | 9 | 9 |
| `ILLEGAL_FILE_ACCESS` | 10 | — | 10 |
| `INVALID_MIME_TYPE` | 11 | — | 11 |
| `DIRECT_SHARE_REGISTRATION_FAILED` | 12 | — | 12 |
| `EMPTY_ID_LIST` | 13 | — | 13 |
| `EMPTY_FILE_LIST` | 14 | — | 14 |
| `INVALID_ICON` | 15 | — | 15 |
| `INVALID_CHOOSER_ACTION` | 16 | — | 16 |
| `INVALID_URI` | — | 17 | 17 |
| `IMAGE_LOAD_FAILED` | — | 18 | 18 |
| `SHOW_FAILED` | — | 19 | 19 |
| `CANCELED_BY_SYSTEM` | — | 20 | 20 |
| `ACTIVITY_FAILED` | — | 21 | 21 |
