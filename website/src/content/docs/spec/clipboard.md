---
title: "Clipboard across the OSes"
description: "What the clipboard feature offers on each OS, where the behavior differs, and where each contract is written."
sidebar:
  label: "Clipboard"
  order: 10
---

Copying, reading, looking at and observing the system clipboard. This page compares the OSes and points to the guides; it holds no contract of its own.

<!-- id: purpose-and-terms -->
## Purpose and terms

| Term | Meaning |
|---|---|
| Clipboard, pasteboard | The same thing: iOS and macOS call it a pasteboard |
| General pasteboard | The clipboard every app shares. iOS and macOS also have named and unique ones |
| Type, format | What a piece of content is: a MIME type on Android, a uniform type identifier on iOS and macOS, a format name on Windows |
| Paste prompt | The question by which iOS and macOS let the user refuse an app that reads what another app copied |

<!-- generated: scripts/common/spec_pages.py write. Edit website/spec/clipboard.json instead. -->

<!-- id: operations-by-os -->
## Operations by OS

What to call on each OS. — means that the library does not have the operation there. Two names on one row need not behave the same: the sections they link to hold the contract.

<!-- id: session-and-pasteboards -->
### Session and pasteboards

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| Open the clipboard | [`getInstance`](../guide/android/clipboard.md#androidclipboardmanager) | [`IosClipboardManager.shared`](../guide/ios/clipboard.md#iosclipboardmanager) | [`MacClipboardManager.shared`](../guide/macos/clipboard.md#macclipboardmanager) | [`Session::Create`](../guide/windows/clipboard.md#create-the-session) |
| Create a named pasteboard | — | [`createPasteboard(.named)`](../guide/ios/clipboard.md#create-named-pasteboard) | [`createPasteboard(.named)`](../guide/macos/clipboard.md#create-named-pasteboard) | — |
| Create a unique pasteboard | — | [`createPasteboard(.unique)`](../guide/ios/clipboard.md#create-unique-pasteboard) | [`createPasteboard(.unique)`](../guide/macos/clipboard.md#create-unique-pasteboard) | — |
| Remove a pasteboard | — | [`removePasteboard`](../guide/ios/clipboard.md#remove-active-pasteboard) | [`removePasteboard`](../guide/macos/clipboard.md#remove-current-pasteboard) | — |

<!-- id: writing -->
### Writing

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| Copy plain text | [`copyPlainText`](../guide/android/clipboard.md#copy-plain-text) | [`copy(.plainText)`](../guide/ios/clipboard.md#copy-plain-text) | [`copy`](../guide/macos/clipboard.md#copy-text) | [`CopyText`](../guide/windows/clipboard.md#copy-plain-text) |
| Copy HTML | [`copyHtmlText`](../guide/android/clipboard.md#copy-html-text) | [`copy(.htmlText)`](../guide/ios/clipboard.md#copy-html-text) | [`copy`](../guide/macos/clipboard.md#copy-multiple-representations) | [`CopyHtml`](../guide/windows/clipboard.md#copy-html) |
| Copy a URL or URI | [`copyUri`](../guide/android/clipboard.md#copy-uri) | [`copy(.url)`](../guide/ios/clipboard.md#copy-url) | [`copy`](../guide/macos/clipboard.md#copy-url) | — |
| Copy image bytes | — | [`copy(.imageData)`](../guide/ios/clipboard.md#copy-image-data) | [`copy`](../guide/macos/clipboard.md#copy-image) | [`CopyDib`](../guide/windows/clipboard.md#copy-image) |
| Copy bytes of any type | — | [`copy(.customData)`](../guide/ios/clipboard.md#copy-custom-data) | [`ClipboardContent`](../guide/macos/clipboard.md#content-is-a-dictionary-of-type-identifiers-and-bytes) | [`CopyCustom`](../guide/windows/clipboard.md#copy-custom-format) |
| Copy several items | [`copyMultipleText`](../guide/android/clipboard.md#copy-multiple-text) | [`copy(.multipleText)`](../guide/ios/clipboard.md#copy-multiple-text) | [`copy`](../guide/macos/clipboard.md#copy-multiple-items) | — |
| Copy one item in several formats | — | [`copy(.multiRepresentation)`](../guide/ios/clipboard.md#copy-multi-representation) | [`copy`](../guide/macos/clipboard.md#copy-multiple-representations) | [`CopyMultiple`](../guide/windows/clipboard.md#copy-multiple-formats) |
| Add to what is there | — | [`append(.plainText)`](../guide/ios/clipboard.md#append-plain-text)<br>[`append(.url)`](../guide/ios/clipboard.md#append-url) | [`append`](../guide/macos/clipboard.md#copy-then-append) | — |
| Mark as sensitive, or limit where it goes | [`isSensitive`](../guide/android/clipboard.md#copy-sensitive) | [`localOnly`](../guide/ios/clipboard.md#copy-with-localonly) | [`localOnly`](../guide/macos/clipboard.md#localonly-defaults-to-true) | [`WriteOptions`](../guide/windows/clipboard.md#setup-write-options) |
| Clear | [`clear`](../guide/android/clipboard.md#clear-clipboard) | [`clear`](../guide/ios/clipboard.md#clear) | [`clear`](../guide/macos/clipboard.md#clear) | [`Clear`](../guide/windows/clipboard.md#clear-clipboard) |

<!-- id: reading -->
### Reading

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| Read the content | [`read`](../guide/android/clipboard.md#read-clipboard) | [`read`](../guide/ios/clipboard.md#read) | [`read`](../guide/macos/clipboard.md#read) | [`PasteText`](../guide/windows/clipboard.md#paste-plain-text)<br>[`PasteHtml`](../guide/windows/clipboard.md#paste-html)<br>[`PasteFiles`](../guide/windows/clipboard.md#paste-files)<br>[`PasteDib`](../guide/windows/clipboard.md#paste-image) |
| Read the bytes of one type | — | [`readData`](../guide/ios/clipboard.md#read-data) | [`readData`](../guide/macos/clipboard.md#read-data-for-one-type) | [`PasteCustom`](../guide/windows/clipboard.md#paste-custom-format) |
| System paste button | — | [`makePasteControl`](../guide/ios/clipboard.md#make-paste-control) | [`makePasteButton`](../guide/macos/clipboard.md#paste-control) | — |

<!-- id: looking-without-reading -->
### Looking without reading

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| See whether there is content | [`hasClip`](../guide/android/clipboard.md#has-clip) | [`snapshot`](../guide/ios/clipboard.md#snapshot) | [`snapshot`](../guide/macos/clipboard.md#snapshot) | [`HasFormat`](../guide/windows/clipboard.md#has-format) |
| List the types | [`getDescription`](../guide/android/clipboard.md#get-description) | [`snapshot`](../guide/ios/clipboard.md#snapshot) | [`snapshot`](../guide/macos/clipboard.md#snapshot) | [`GetFormats`](../guide/windows/clipboard.md#get-clipboard-formats)<br>[`GetPreferredFormat`](../guide/windows/clipboard.md#get-preferred-format) |
| Find the items that have a type | — | [`snapshot(matchingTypes)`](../guide/ios/clipboard.md#snapshot-matching-types) | [`snapshot(matchingTypes)`](../guide/macos/clipboard.md#snapshot-with-a-type-filter) | — |
| Detect patterns | — | [`detectPatterns`](../guide/ios/clipboard.md#detect-patterns) | [`detectPatterns`](../guide/macos/clipboard.md#detect-patterns) | — |
| Detect values | — | [`detectValues`](../guide/ios/clipboard.md#detect-values) | [`detectValues`](../guide/macos/clipboard.md#detect-values) | — |

<!-- id: changes -->
### Changes

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| Start observing | [`startObserving`](../guide/android/clipboard.md#start-observing)<br>[`isObserving`](../guide/android/clipboard.md#start-observing) | [`startObserving`](../guide/ios/clipboard.md#start-observing) | [`startObserving`](../guide/macos/clipboard.md#start-observing)<br>[`changes.add`](../guide/macos/clipboard.md#several-receivers-changes) | [`onClipboardChanged`](../guide/windows/clipboard.md#create-the-session) |
| Receive the changes | [`changes.addListener`](../guide/android/clipboard.md#start-observing) | [`startObserving`](../guide/ios/clipboard.md#start-observing) | [`onEvent`](../guide/macos/clipboard.md#start-observing)<br>[`changes.add`](../guide/macos/clipboard.md#several-receivers-changes) | [`onClipboardChanged`](../guide/windows/clipboard.md#create-the-session) |
| Stop observing | [`stopObserving`](../guide/android/clipboard.md#stop-observing) | [`stopObserving`](../guide/ios/clipboard.md#stop-observing) | [`stopObserving`](../guide/macos/clipboard.md#stop-observing)<br>[`changes.remove`](../guide/macos/clipboard.md#several-receivers-changes) | [Closing the session](../guide/windows/clipboard.md#close) |
| Check for a change since the last look | — | [`checkForegroundChange`](../guide/ios/clipboard.md#check-foreground-change) | [`checkForegroundChange`](../guide/macos/clipboard.md#check-foreground-change) | — |

<!-- id: one-os-only -->
### One OS only

| Operation | OS | API | C function |
|---|---|---|---|
| Close it | Windows | [`Close`](../guide/windows/clipboard.md#close)<br>[`CanClose`](../guide/windows/clipboard.md#canclose) | [`ntk_clipboard_session_close`](../guide/windows/clipboard.md#the-session-its-listeners-and-closing)<br>[`ntk_clipboard_session_can_close`](../guide/windows/clipboard.md#the-session-its-listeners-and-closing)<br>[`ntk_clipboard_session_free`](../guide/windows/clipboard.md#the-session-its-listeners-and-closing) |
| Copy an image from a file | iOS | [`copy(.imageFile)`](../guide/ios/clipboard.md#copy-image-file) | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) |
| Copy files | Windows | [`CopyFiles`](../guide/windows/clipboard.md#copy-files) | [`ntk_clipboard_copy_files`](../guide/windows/clipboard.md#writing) |
| Copy a color | iOS | [`copy(.color)`](../guide/ios/clipboard.md#copy-color) | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) |
| Let the content expire | iOS | [`expirationDate`](../guide/ios/clipboard.md#copy-with-expirationdate) | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) |
| Offer a format and render it later | Windows | [`ReserveDeferred`](../guide/windows/clipboard.md#reserve-deferred-formats)<br>[`RecoverDeferredState`](../guide/windows/clipboard.md#recover-deferred-state) | [`ntk_clipboard_reserve_deferred`](../guide/windows/clipboard.md#c-abi-deferred-rendering)<br>[`ntk_clipboard_recover_deferred_state`](../guide/windows/clipboard.md#c-abi-deferred-rendering) |
| Load one item in the background | iOS | [`loadItem(.text)`](../guide/ios/clipboard.md#load-text)<br>[`loadItem(.url)`](../guide/ios/clipboard.md#load-url)<br>[`loadItem(.image)`](../guide/ios/clipboard.md#load-image)<br>[`loadItem(.file)`](../guide/ios/clipboard.md#load-file) | [`ntk_clipboard_load_item_async`](../guide/ios/clipboard.md#loading-and-cancelling) |
| Cancel a load | iOS | [`cancelLoad`](../guide/ios/clipboard.md#cancel-one-load-requestbox)<br>[`cancelAllLoads`](../guide/ios/clipboard.md#cancel-all-loads) | [`ntk_clipboard_cancel_load`](../guide/ios/clipboard.md#loading-and-cancelling) |
| Detect metadata | macOS | [`detectMetadata`](../guide/macos/clipboard.md#detect-metadata) | [`ntk_clipboard_detect_metadata_async`](../guide/macos/clipboard.md#detecting) |
| Cancel a detection | macOS | [`cancelLoad`](../guide/macos/clipboard.md#cancel-a-detection-requestbox) | [`ntk_clipboard_cancel_detection`](../guide/macos/clipboard.md#detecting) |
| Ask for the user's paste setting | macOS | [`accessBehavior`](../guide/macos/clipboard.md#access-behavior) | [`ntk_clipboard_get_access_behavior_async`](../guide/macos/clipboard.md#reading) |
| Ask whether the history is on | Windows | [`GetHistoryAvailability`](../guide/windows/clipboard.md#get-history-availability) | [`ntk_clipboard_get_history_availability`](../guide/windows/clipboard.md#clipboard-history) |
| Read the history | Windows | [`GetHistory`](../guide/windows/clipboard.md#get-clipboard-history) | [`ntk_clipboard_get_history`](../guide/windows/clipboard.md#clipboard-history) |
| Restore an item | Windows | [`RestoreHistoryItem`](../guide/windows/clipboard.md#restore-history-item) | [`ntk_clipboard_restore_history_item`](../guide/windows/clipboard.md#clipboard-history) |
| Delete an item | Windows | [`DeleteHistoryItem`](../guide/windows/clipboard.md#delete-history-item) | [`ntk_clipboard_delete_history_item`](../guide/windows/clipboard.md#clipboard-history) |
| Clear the unpinned items | Windows | [`ClearUnpinnedHistory`](../guide/windows/clipboard.md#clear-unpinned-history) | [`ntk_clipboard_clear_unpinned_history`](../guide/windows/clipboard.md#clipboard-history) |
| Cancel a history request | Windows | [`CancelRequest`](../guide/windows/clipboard.md#cancel-request) | [`ntk_clipboard_cancel_request`](../guide/windows/clipboard.md#clipboard-history) |
| Receive history changes | Windows | [`SetHistoryHandlers`](../guide/windows/clipboard.md#history-event-handlers) | [`ntk_clipboard_set_history_handlers`](../guide/windows/clipboard.md#the-session-its-listeners-and-closing) |

<!-- id: c-functions-by-os -->
## C functions by OS

The same operations in the C ABI. The functions that read a handle, fill a struct or free something are in the sections linked here and in the API reference. A function with the same name can take other arguments on another OS.

| Operation | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| Open the clipboard | — | — | — | [`ntk_clipboard_session_create`](../guide/windows/clipboard.md#the-session-its-listeners-and-closing) |
| Create a named pasteboard | — | [`ntk_clipboard_create_pasteboard_async`](../guide/ios/clipboard.md#pasteboards) | [`ntk_clipboard_create_pasteboard_async`](../guide/macos/clipboard.md#pasteboards) | — |
| Create a unique pasteboard | — | [`ntk_clipboard_create_pasteboard_async`](../guide/ios/clipboard.md#pasteboards) | [`ntk_clipboard_create_pasteboard_async`](../guide/macos/clipboard.md#pasteboards) | — |
| Remove a pasteboard | — | [`ntk_clipboard_remove_pasteboard_async`](../guide/ios/clipboard.md#pasteboards) | [`ntk_clipboard_remove_pasteboard_async`](../guide/macos/clipboard.md#pasteboards) | — |
| Copy plain text | [`ntk_clipboard_copy_text`](../guide/android/clipboard.md#copying-and-clearing) | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) | [`ntk_clipboard_copy_async`](../guide/macos/clipboard.md#copying) | [`ntk_clipboard_copy_text`](../guide/windows/clipboard.md#writing) |
| Copy HTML | [`ntk_clipboard_copy_html`](../guide/android/clipboard.md#copying-and-clearing) | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) | [`ntk_clipboard_copy_async`](../guide/macos/clipboard.md#copying) | [`ntk_clipboard_copy_html`](../guide/windows/clipboard.md#writing) |
| Copy a URL or URI | [`ntk_clipboard_copy_uri`](../guide/android/clipboard.md#copying-and-clearing) | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) | [`ntk_clipboard_copy_async`](../guide/macos/clipboard.md#copying) | — |
| Copy image bytes | — | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) | [`ntk_clipboard_copy_async`](../guide/macos/clipboard.md#copying) | [`ntk_clipboard_copy_dib`](../guide/windows/clipboard.md#writing) |
| Copy bytes of any type | — | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) | [`ntk_clipboard_copy_async`](../guide/macos/clipboard.md#copying) | [`ntk_clipboard_copy_custom`](../guide/windows/clipboard.md#writing) |
| Copy several items | [`ntk_clipboard_copy_texts`](../guide/android/clipboard.md#copying-and-clearing) | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) | [`ntk_clipboard_copy_async`](../guide/macos/clipboard.md#copying) | — |
| Copy one item in several formats | — | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) | [`ntk_clipboard_copy_async`](../guide/macos/clipboard.md#copying) | [`ntk_clipboard_copy_multiple`](../guide/windows/clipboard.md#writing) |
| Add to what is there | — | [`ntk_clipboard_append_async`](../guide/ios/clipboard.md#copy-options-appending-and-clearing) | [`ntk_clipboard_append_async`](../guide/macos/clipboard.md#copy-options-appending-and-clearing) | — |
| Mark as sensitive, or limit where it goes | [`ntk_clipboard_copy_text`](../guide/android/clipboard.md#copying-and-clearing) | [`ntk_clipboard_copy_async`](../guide/ios/clipboard.md#copying) | [`ntk_clipboard_copy_async`](../guide/macos/clipboard.md#copying) | [`ntk_clipboard_copy_text`](../guide/windows/clipboard.md#writing) |
| Clear | [`ntk_clipboard_clear`](../guide/android/clipboard.md#copying-and-clearing) | [`ntk_clipboard_clear_async`](../guide/ios/clipboard.md#copy-options-appending-and-clearing) | [`ntk_clipboard_clear_async`](../guide/macos/clipboard.md#copy-options-appending-and-clearing) | [`ntk_clipboard_clear`](../guide/windows/clipboard.md#writing) |
| Read the content | [`ntk_clipboard_read`](../guide/android/clipboard.md#reading-and-querying) | [`ntk_clipboard_read_async`](../guide/ios/clipboard.md#reading) | [`ntk_clipboard_read_async`](../guide/macos/clipboard.md#reading) | [`ntk_clipboard_paste_text`](../guide/windows/clipboard.md#reading-and-inspecting)<br>[`ntk_clipboard_paste_html`](../guide/windows/clipboard.md#reading-and-inspecting)<br>[`ntk_clipboard_paste_files`](../guide/windows/clipboard.md#reading-and-inspecting)<br>[`ntk_clipboard_paste_dib`](../guide/windows/clipboard.md#reading-and-inspecting) |
| Read the bytes of one type | — | [`ntk_clipboard_read_data_async`](../guide/ios/clipboard.md#reading) | [`ntk_clipboard_read_data_async`](../guide/macos/clipboard.md#reading) | [`ntk_clipboard_paste_custom`](../guide/windows/clipboard.md#reading-and-inspecting) |
| See whether there is content | [`ntk_clipboard_has_clip`](../guide/android/clipboard.md#reading-and-querying) | [`ntk_clipboard_get_snapshot_async`](../guide/ios/clipboard.md#reading) | [`ntk_clipboard_get_snapshot_async`](../guide/macos/clipboard.md#reading) | [`ntk_clipboard_has_format`](../guide/windows/clipboard.md#reading-and-inspecting) |
| List the types | [`ntk_clipboard_get_description`](../guide/android/clipboard.md#reading-and-querying) | [`ntk_clipboard_get_snapshot_async`](../guide/ios/clipboard.md#reading) | [`ntk_clipboard_get_snapshot_async`](../guide/macos/clipboard.md#reading) | [`ntk_clipboard_get_formats`](../guide/windows/clipboard.md#reading-and-inspecting)<br>[`ntk_clipboard_get_preferred_format`](../guide/windows/clipboard.md#reading-and-inspecting) |
| Find the items that have a type | — | [`ntk_clipboard_get_snapshot_async`](../guide/ios/clipboard.md#reading) | [`ntk_clipboard_get_snapshot_async`](../guide/macos/clipboard.md#reading) | — |
| Detect patterns | — | [`ntk_clipboard_detect_patterns_async`](../guide/ios/clipboard.md#detecting) | [`ntk_clipboard_detect_patterns_async`](../guide/macos/clipboard.md#detecting) | — |
| Detect values | — | [`ntk_clipboard_detect_values_async`](../guide/ios/clipboard.md#detecting) | [`ntk_clipboard_detect_values_async`](../guide/macos/clipboard.md#detecting) | — |
| Start observing | [`ntk_clipboard_start_observing`](../guide/android/clipboard.md#change-events) | [`ntk_clipboard_start_observing_async`](../guide/ios/clipboard.md#change-events) | [`ntk_clipboard_add_change_listener_async`](../guide/macos/clipboard.md#change-events) | [`ntk_clipboard_session_create`](../guide/windows/clipboard.md#the-session-its-listeners-and-closing) |
| Receive the changes | [`ntk_clipboard_add_change_listener`](../guide/android/clipboard.md#change-events) | [`ntk_clipboard_add_change_listener`](../guide/ios/clipboard.md#change-events) | [`ntk_clipboard_add_change_listener_async`](../guide/macos/clipboard.md#change-events) | [`ntk_clipboard_session_create`](../guide/windows/clipboard.md#the-session-its-listeners-and-closing) |
| Stop observing | [`ntk_clipboard_stop_observing`](../guide/android/clipboard.md#change-events) | [`ntk_clipboard_stop_observing_async`](../guide/ios/clipboard.md#change-events) | [`ntk_clipboard_listener_remove`](../guide/macos/clipboard.md#change-events) | [`ntk_clipboard_session_close`](../guide/windows/clipboard.md#the-session-its-listeners-and-closing) |
| Check for a change since the last look | — | [`ntk_clipboard_check_foreground_change_async`](../guide/ios/clipboard.md#change-events) | [`ntk_clipboard_check_foreground_change_async`](../guide/macos/clipboard.md#change-events) | — |

<!-- id: behavior-by-os -->
## Behavior by OS

Each cell is a summary of the section it links to. **The section is the contract**: where the two differ, the section is right. — means that the point does not arise there, or that the guide does not mention it.

<!-- id: behavior-threads-and-results -->
### Threads and results

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| Threads you may call from | [Any; observing on the main thread only](../guide/android/clipboard.md#threads-and-callbacks) | [Main actor; `cancelLoad` any](../guide/ios/clipboard.md#threading) | [Main actor; `cancelLoad` any](../guide/macos/clipboard.md#threading) | [Any; `Close`, history handlers and deferred rendering on the owner thread](../guide/windows/clipboard.md#the-owner-sta-thread) |
| Thread your code is called on | [Main](../guide/android/clipboard.md#threads-and-callbacks) | [Main](../guide/ios/clipboard.md#threading) | [Main](../guide/macos/clipboard.md#threading) | [The owner thread of the session](../guide/windows/clipboard.md#the-owner-sta-thread) |
| How a result arrives | [Returned, or thrown](../guide/android/clipboard.md#androidclipboardmanager) | [`async throws`, or a callback](../guide/ios/clipboard.md#two-calling-styles) | [`async throws`, or a callback](../guide/macos/clipboard.md#two-calling-styles) | [`Result`; the history calls a handler once](../guide/windows/clipboard.md#synchronous-and-asynchronous-operations) · [History](../guide/windows/clipboard.md#history) |
| Defaults and limits | — | [64 MiB; timeouts of 5, 10 and 15 seconds](../guide/ios/clipboard.md#defaults) | [100 MiB for one representation, 200 MiB in total; polls every 0.5 seconds](../guide/macos/clipboard.md#defaults) | — |

<!-- id: behavior-writing -->
### Writing

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| What a copy does to the content before it | [Replaces all of it](../guide/android/clipboard.md#copy) | [Replaces all of it](../guide/ios/clipboard.md#copy) | [Replaces all of it and returns an ownership](../guide/macos/clipboard.md#copy) | — |
| A wrong argument | [Thrown](../guide/android/clipboard.md#error-handling) | [Thrown](../guide/ios/clipboard.md#error-handling) | [Thrown, also for an empty filter, an empty pattern set and a wrong interval](../guide/macos/clipboard.md#error-handling) · [Snapshot with an empty filter (error 1512)](../guide/macos/clipboard.md#snapshot-with-an-empty-filter-error-1512) · [Detect with no patterns (error 1503)](../guide/macos/clipboard.md#detect-with-no-patterns-error-1503) · [Invalid interval (error 1523)](../guide/macos/clipboard.md#invalid-interval-error-1523) | [`InvalidParameter`](../guide/windows/clipboard.md#error-handling) |
| Blank text | [Allowed](../guide/android/clipboard.md#copy-plain-text-empty) | [Allowed](../guide/ios/clipboard.md#copy-plain-text-empty) | — | [Allowed](../guide/windows/clipboard.md#copy-plain-text-empty) |
| Nothing to copy | [`EmptyItemList`](../guide/android/clipboard.md#copy-multiple-text) | [`emptyItemList`](../guide/ios/clipboard.md#copy-multiple-text) | [Error 1501, or 1502 for an item without representations](../guide/macos/clipboard.md#copy-empty-error-1501) · [Copy Empty Representations (error 1502)](../guide/macos/clipboard.md#copy-empty-representations-error-1502) | [`InvalidParameter` for an empty file list](../guide/windows/clipboard.md#copy-files) · [Error Handling](../guide/windows/clipboard.md#error-handling) |
| Other devices and the history, when you set nothing | — | [Not offered to other devices](../guide/ios/clipboard.md#copy-options) | [Not offered to other devices](../guide/macos/clipboard.md#localonly-defaults-to-true) · [Copy Options](../guide/macos/clipboard.md#copy-options) | [Both allowed](../guide/windows/clipboard.md#setup-write-options) · [Write Options](../guide/windows/clipboard.md#write-options) |
| Sensitive content | [Hides the preview from Android 13](../guide/android/clipboard.md#copy-sensitive) · [Copy Sensitive Text](../guide/android/clipboard.md#copy-sensitive-text) | [`localOnly` and an expiration date](../guide/ios/clipboard.md#copy-options) | [`localOnly`; never on a named pasteboard](../guide/macos/clipboard.md#localonly-defaults-to-true) · [Scope](../guide/macos/clipboard.md#scope) | [Kept out of the history and off other devices](../guide/windows/clipboard.md#setup-write-options) |
| What `append` needs | — | [Nothing](../guide/ios/clipboard.md#append) | [The ownership of the last write](../guide/macos/clipboard.md#append) · [Append with lost ownership (error 1511)](../guide/macos/clipboard.md#append-with-lost-ownership-error-1511) | — |
| Privacy of what `append` adds | — | [Not carried over: use `copy`](../guide/ios/clipboard.md#append-does-not-carry-privacy-options) | [That of the copy it adds to](../guide/macos/clipboard.md#append-keeps-the-privacy-of-what-it-appends-to) | — |
| Rendering later | — | — | — | [The provider must not call the clipboard, block, or keep the session](../guide/windows/clipboard.md#reserve-deferred-formats) · [Deferred Rendering](../guide/windows/clipboard.md#deferred-rendering) |

<!-- id: behavior-reading-and-the-paste-prompt -->
### Reading and the paste prompt

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| An empty clipboard | [`null`, not an error](../guide/android/clipboard.md#read-clipboard) | [No items, not an error](../guide/ios/clipboard.md#read) | [No items; a missing type is `nil`; not an error](../guide/macos/clipboard.md#read) · [Read Data for one type](../guide/macos/clipboard.md#read-data-for-one-type) | [`FormatUnavailable`](../guide/windows/clipboard.md#error-handling) |
| When the system keeps the app from reading | [`null` without input focus; `ReadNotAllowed` when the system refuses](../guide/android/clipboard.md#read-clipboard) | [`read` returns an empty item, `loadItem` fails](../guide/ios/clipboard.md#privacy-prompts-and-notifications) | [`read` looks empty; `detectValues` fails with 1514](../guide/macos/clipboard.md#privacy-what-macos-may-ask) · [About 1514 and 1515](../guide/macos/clipboard.md#about-1514-and-1515) | [`Busy` while another process has it open](../guide/windows/clipboard.md#error-handling) |
| The main thread while the user is asked | — | [`read` and `readData` stop it; the others do not](../guide/ios/clipboard.md#read) · [Privacy: prompts and notifications](../guide/ios/clipboard.md#privacy-prompts-and-notifications) | [Keeps running](../guide/macos/clipboard.md#threading) | — |
| Reading without stopping the main thread | — | [Use `loadItem`](../guide/ios/clipboard.md#load-async) | [Every read](../guide/macos/clipboard.md#threading) | — |
| The paste button | — | [General pasteboard only](../guide/ios/clipboard.md#paste-control) · [Make Paste Control](../guide/ios/clipboard.md#make-paste-control) | [General pasteboard only; disabled for good if made while it is empty](../guide/macos/clipboard.md#paste-control) · [Invalid type identifier (error 1504)](../guide/macos/clipboard.md#invalid-type-identifier-error-1504) | — |

<!-- id: behavior-detecting-and-cancelling -->
### Detecting, and cancelling

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| What detection covers | — | [`number` and `probableWebSearch` judge the whole clipboard](../guide/ios/clipboard.md#number-and-probablewebsearch-classify-the-whole-clipboard) · [Detect](../guide/ios/clipboard.md#detect) | [From macOS 15.4; metadata fails for plain text](../guide/macos/clipboard.md#detect) · [Detect Metadata](../guide/macos/clipboard.md#detect-metadata) | — |
| Cancelling a detection | — | [The wait ends; the system call may go on](../guide/ios/clipboard.md#detection-has-no-cancellation-token) | [At once, from any thread](../guide/macos/clipboard.md#cancel-a-detection-requestbox) | — |
| Cancelling a load or a request | — | [Four ways; the completion reports `CLIPBOARD_CANCELLED`](../guide/ios/clipboard.md#cancel-all-loads) · [Cancel One Load (RequestBox)](../guide/ios/clipboard.md#cancel-one-load-requestbox) · [Load Text with a Box Cancelled Before](../guide/ios/clipboard.md#load-text-with-a-box-cancelled-before) | — | [The handler still runs once, with `Canceled`](../guide/windows/clipboard.md#cancel-request) |

<!-- id: behavior-changes -->
### Changes

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| Who shares one observation | [The whole process, the C ABI included](../guide/android/clipboard.md#observe) · [Stop Observing](../guide/android/clipboard.md#stop-observing) | [One per manager; a second start replaces the first](../guide/ios/clipboard.md#start-observing) | [One for `startObserving`; any number with `changes.add`](../guide/macos/clipboard.md#start-observing) · [Several receivers (changes)](../guide/macos/clipboard.md#several-receivers-changes) | [One session per process](../guide/windows/clipboard.md#the-owner-sta-thread) |
| Changes that are not reported | [Those made while the app has no input focus](../guide/android/clipboard.md#observe) | [Those of other apps, and those made in the background](../guide/ios/clipboard.md#start-observing) | [Several made after the app became inactive arrive as one](../guide/macos/clipboard.md#start-observing) | [Its own writes](../guide/windows/clipboard.md#create-the-session) |
| The first `checkForegroundChange` | — | [`false`](../guide/ios/clipboard.md#check-foreground-change) | [`true`](../guide/macos/clipboard.md#check-foreground-change) | — |

<!-- id: behavior-pasteboards-and-sessions -->
### Pasteboards and sessions

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| The general pasteboard | — | [The default scope; it cannot be removed](../guide/ios/clipboard.md#use-general) · [Remove Active Pasteboard](../guide/ios/clipboard.md#remove-active-pasteboard) | [The default scope; it cannot be removed](../guide/macos/clipboard.md#scope) · [Remove General (error 1508)](../guide/macos/clipboard.md#remove-general-error-1508) | — |
| A name nobody created | — | [`CLIPBOARD_UNAVAILABLE`](../guide/ios/clipboard.md#use-fixed-named-scope-no-create) | [Reads as empty; an empty name is 1505](../guide/macos/clipboard.md#error-codes-you-will-not-see-from-ordinary-use) · [Create Empty Named Pasteboard (error 1505)](../guide/macos/clipboard.md#create-empty-named-pasteboard-error-1505) | — |
| Life of a named or unique pasteboard | — | [Outlives the app for an unspecified time](../guide/ios/clipboard.md#named-and-unique-pasteboards-are-not-a-persistent-store) · [Scope](../guide/ios/clipboard.md#scope) | [Stays until you remove it](../guide/macos/clipboard.md#scope) | — |
| Closing | — | — | — | [Can be `Busy`: call it again from the message loop](../guide/windows/clipboard.md#close) |

<!-- id: behavior-errors-c-abi-and-what-is-open -->
### Errors, C ABI and what is open

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| Errors | [`ClipboardDomainError`, seven codes](../guide/android/clipboard.md#error-handling) · [Error values](../guide/android/clipboard.md#error-values) | [`ClipboardError` with a string code](../guide/ios/clipboard.md#error-handling) · [Error values](../guide/ios/clipboard.md#error-values) | [`ClipboardError` with a number from 1501](../guide/macos/clipboard.md#error-handling) · [Error values](../guide/macos/clipboard.md#error-values) · [Error codes you will not see from ordinary use](../guide/macos/clipboard.md#error-codes-you-will-not-see-from-ordinary-use) | [`ErrorCode`, the same numbers as the C ABI](../guide/windows/clipboard.md#error-handling) |
| C ABI contracts | [Any thread; start and stop are posted to the main thread](../guide/android/clipboard.md#c-abi) · [Initialization](../guide/android/clipboard.md#initialization) · [Change events](../guide/android/clipboard.md#change-events) | [Any thread, never waits; each callback comes once on the main thread](../guide/ios/clipboard.md#c-abi) · [Reading](../guide/ios/clipboard.md#reading) · [Loading and cancelling](../guide/ios/clipboard.md#loading-and-cancelling) · [Detecting](../guide/ios/clipboard.md#detecting) · [Change events](../guide/ios/clipboard.md#change-events) | [Any thread, never waits; each callback comes once on the main thread](../guide/macos/clipboard.md#c-abi) · [Reading](../guide/macos/clipboard.md#reading) · [Detecting](../guide/macos/clipboard.md#detecting) · [Change events](../guide/macos/clipboard.md#change-events) · [Swift API equivalents](../guide/macos/clipboard.md#swift-api-equivalents) | [The session is a handle of its STA thread](../guide/windows/clipboard.md#c-abi) · [The session, its listeners and closing](../guide/windows/clipboard.md#the-session-its-listeners-and-closing) · [Deferred rendering](../guide/windows/clipboard.md#c-abi-deferred-rendering) · [Clipboard history](../guide/windows/clipboard.md#clipboard-history) |
| Not verified | — | [When iOS discards a named pasteboard, and whether the paste control is silent](../guide/ios/clipboard.md#named-and-unique-pasteboards-are-not-a-persistent-store) · [Privacy: prompts and notifications](../guide/ios/clipboard.md#privacy-prompts-and-notifications) | [Size limits, other device pairs, and prompts for `snapshot` and for named pasteboards](../guide/macos/clipboard.md#defaults) · [localOnly defaults to true](../guide/macos/clipboard.md#localonly-defaults-to-true) · [Privacy: what macOS may ask](../guide/macos/clipboard.md#privacy-what-macos-may-ask) | — |

<!-- id: declared-error-values -->
## Declared error values

The numbers of `NTK_CLIPBOARD_ERROR_*` in the C header of each OS. **The same name can have another number on another OS**, so compare names, not numbers. A header also declares values that its OS never returns: the error tables of the guides say which are returned, and when.

| Name | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| `NONE` | 0 | 0 | 0 | 0 |
| `INVALID_PARAMETER` | 1 | 1 | 1 | 1 |
| `NOT_INITIALIZED` | 2 | 2 | 2 | 2 |
| `NOT_SUPPORTED` | 3 | 3 | 3 | 3 |
| `UNKNOWN` | 4 | 4 | 4 | 4 |
| `OUT_OF_MEMORY` | 5 | 5 | 5 | 5 |
| `EMPTY_CONTENT` | 6 | 6 | 6 | — |
| `EMPTY_ITEMS` | 7 | 7 | 7 | — |
| `INVALID_URI` | 8 | 8 | 8 | — |
| `UNAVAILABLE` | 9 | 9 | 9 | — |
| `READ_NOT_ALLOWED` | 10 | — | 10 | — |
| `SECURITY` | 11 | — | 11 | — |
| `EMPTY_PATTERNS` | — | 12 | 12 | — |
| `INVALID_TYPE` | — | 13 | 13 | — |
| `INVALID_NAME` | — | 14 | 14 | — |
| `INVALID_COLOR` | — | 15 | 15 | — |
| `INVALID_IMAGE_DATA` | — | 16 | 16 | — |
| `INVALID_EXPIRATION` | — | 17 | 17 | — |
| `CONTENT_TOO_LARGE` | — | 18 | 18 | — |
| `FILE_NOT_FOUND` | — | 19 | 19 | — |
| `IMAGE_LOAD_FAILED` | — | 20 | 20 | — |
| `IMAGE_ENCODE_FAILED` | — | 21 | 21 | — |
| `CANNOT_REMOVE_GENERAL` | — | 22 | 22 | — |
| `NO_MATCHING_ITEM` | — | 23 | 23 | — |
| `LOAD_FAILED` | — | 24 | 24 | — |
| `UNEXPECTED_TYPE` | — | 25 | 25 | — |
| `FILE_COPY_FAILED` | — | 26 | 26 | — |
| `CANCELED` | — | 27 | 27 | 27 |
| `TIMED_OUT` | — | 28 | 28 | — |
| `DETECTION_FAILED` | — | 29 | 29 | — |
| `WRITE_REJECTED` | — | — | 30 | — |
| `OWNERSHIP_LOST` | — | — | 31 | — |
| `BUSY` | — | — | — | 32 |
| `EMPTY` | — | — | — | 33 |
| `FORMAT_UNAVAILABLE` | — | — | — | 34 |
| `INVALID_DATA` | — | — | — | 35 |
| `BUFFER_TOO_SMALL` | — | — | — | 36 |
| `ACCESS_DENIED` | — | — | — | 37 |
| `HISTORY_DISABLED` | — | — | — | 38 |
| `ITEM_DELETED` | — | — | — | 39 |
| `MONITOR_REGISTER_FAILED` | — | — | — | 40 |
| `PARTIAL_STATE` | — | — | — | 41 |
| `WRONG_THREAD` | — | — | — | 42 |
| `NOT_FOREGROUND` | — | — | — | 43 |
| `WRONG_APARTMENT` | — | — | — | 44 |
