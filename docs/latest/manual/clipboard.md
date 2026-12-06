# Clipboard Feature

Language:

- 日本語: [clipboard.ja.md](clipboard.ja.md)
- English (this page)
- 한국어: [clipboard.ko.md](clipboard.ko.md)

← [Back to Manual Top](index.md)

---

## Table of Contents

- [Android](#android)
  - [AndroidClipboardManager](#androidclipboardmanager)
    - [Threads and callbacks](#threads-and-callbacks)
  - [Setup](#setup)
    - [Gradle dependency](#gradle-dependency)
  - [Copy](#copy)
    - [Copy Plain Text](#copy-plain-text)
    - [Copy Plain Text (Empty)](#copy-plain-text-empty)
    - [Copy HTML Text](#copy-html-text)
    - [Copy URI](#copy-uri)
    - [Copy Multiple Text](#copy-multiple-text)
  - [Copy - Sensitive](#copy---sensitive)
    - [Copy Sensitive Text](#copy-sensitive-text)
  - [Read / Inspect](#read--inspect)
    - [Read Clipboard](#read-clipboard)
    - [Has Clip](#has-clip)
    - [Get Description](#get-description)
  - [Clear](#clear)
    - [Clear Clipboard](#clear-clipboard)
  - [Observe](#observe)
    - [Start Observing](#start-observing)
    - [Stop Observing](#stop-observing)
  - [Error Handling](#error-handling)
  - [C ABI](#c-abi)
    - [Building](#building)
    - [Initialization](#initialization)
    - [Copying and clearing](#copying-and-clearing)
    - [Reading and querying](#reading-and-querying)
    - [Change events](#change-events)
    - [Error values](#error-values)
- [iOS](#ios)
  - [IosClipboardManager](#iosclipboardmanager)
    - [Threading](#threading)
    - [Two calling styles](#two-calling-styles)
    - [Defaults](#defaults)
  - [Setup](#setup-1)
  - [Scope](#scope)
    - [Use General](#use-general)
    - [Create Named Pasteboard](#create-named-pasteboard)
    - [Use Fixed Named Scope (no create)](#use-fixed-named-scope-no-create)
    - [Create Unique Pasteboard](#create-unique-pasteboard)
    - [Remove Active Pasteboard](#remove-active-pasteboard)
    - [Named and unique pasteboards are not a persistent store](#named-and-unique-pasteboards-are-not-a-persistent-store)
  - [Copy](#copy-1)
    - [Copy Plain Text](#copy-plain-text-1)
    - [Copy Plain Text (Empty)](#copy-plain-text-empty-1)
    - [Copy HTML Text](#copy-html-text-1)
    - [Copy URL](#copy-url)
    - [Copy Image File](#copy-image-file)
    - [Copy Image Data](#copy-image-data)
    - [Copy Color](#copy-color)
    - [Copy Custom Data](#copy-custom-data)
    - [Copy Multiple Text](#copy-multiple-text-1)
    - [Copy Multi Representation](#copy-multi-representation)
  - [Copy Options](#copy-options)
    - [Copy with localOnly](#copy-with-localonly)
    - [Copy with expirationDate](#copy-with-expirationdate)
  - [Append](#append)
    - [Append Plain Text](#append-plain-text)
    - [Append URL](#append-url)
    - [append does not carry privacy options](#append-does-not-carry-privacy-options)
  - [Read / Inspect](#read--inspect-1)
    - [Read](#read)
    - [Read Data](#read-data)
    - [Snapshot](#snapshot)
    - [Snapshot (Matching Types)](#snapshot-matching-types)
    - [Privacy: prompts and notifications](#privacy-prompts-and-notifications)
  - [Load (async)](#load-async)
    - [Load Text](#load-text)
    - [Load URL](#load-url)
    - [Load Image](#load-image)
    - [Load File](#load-file)
    - [Cancel All Loads](#cancel-all-loads)
  - [Detect](#detect)
    - [Detect Patterns](#detect-patterns)
    - [Detect Values](#detect-values)
    - [number and probableWebSearch classify the whole clipboard](#number-and-probablewebsearch-classify-the-whole-clipboard)
    - [Detection has no cancellation token](#detection-has-no-cancellation-token)
  - [Observe](#observe-1)
    - [Start Observing](#start-observing-1)
    - [Stop Observing](#stop-observing-1)
    - [Check Foreground Change](#check-foreground-change)
  - [Paste Control](#paste-control)
    - [Make Paste Control](#make-paste-control)
  - [Clear](#clear-1)
  - [Error Handling](#error-handling-1)
  - [Cancel One Load (RequestBox)](#cancel-one-load-requestbox)
    - [Load Text, Then Cancel at Once](#load-text-then-cancel-at-once)
    - [Load Text with a Box Cancelled Before](#load-text-with-a-box-cancelled-before)
  - [C ABI](#c-abi-1)
    - [Building](#building-1)
    - [Pasteboards](#pasteboards)
    - [Copying](#copying)
    - [Copy options, appending and clearing](#copy-options-appending-and-clearing)
    - [Reading](#reading)
    - [Loading and cancelling](#loading-and-cancelling)
    - [Detecting](#detecting)
    - [Change events](#change-events-1)
    - [Error values](#error-values-1)
- [macOS](#macos)
  - [Changes from 1.x](#changes-from-1x)
  - [MacClipboardManager](#macclipboardmanager)
    - [Threading](#threading-1)
    - [Two calling styles](#two-calling-styles-1)
    - [Content is a dictionary of type identifiers and bytes](#content-is-a-dictionary-of-type-identifiers-and-bytes)
    - [Defaults](#defaults-1)
    - [Privacy: what macOS may ask](#privacy-what-macos-may-ask)
  - [Setup](#setup-2)
  - [Scope](#scope-1)
    - [Create Named Pasteboard](#create-named-pasteboard-1)
    - [Create Unique Pasteboard](#create-unique-pasteboard-1)
    - [Remove Current Pasteboard](#remove-current-pasteboard)
    - [Remove General (error 1508)](#remove-general-error-1508)
    - [Create Empty Named Pasteboard (error 1505)](#create-empty-named-pasteboard-error-1505)
  - [Copy](#copy-2)
    - [Copy Text](#copy-text)
    - [Copy URL](#copy-url-1)
    - [Copy Image](#copy-image)
    - [Copy Multiple Items](#copy-multiple-items)
    - [Copy Multiple Representations](#copy-multiple-representations)
    - [Copy Partial Paste Content](#copy-partial-paste-content)
    - [Copy Empty (error 1501)](#copy-empty-error-1501)
    - [Copy Empty Representations (error 1502)](#copy-empty-representations-error-1502)
  - [Copy Options](#copy-options-1)
    - [localOnly defaults to true](#localonly-defaults-to-true)
  - [Append](#append-1)
    - [Copy Then Append](#copy-then-append)
    - [Append keeps the privacy of what it appends to](#append-keeps-the-privacy-of-what-it-appends-to)
    - [Append with lost ownership (error 1511)](#append-with-lost-ownership-error-1511)
  - [Read / Inspect](#read--inspect-2)
    - [Read](#read-1)
    - [Read Data for one type](#read-data-for-one-type)
    - [Snapshot](#snapshot-1)
    - [Snapshot with a type filter](#snapshot-with-a-type-filter)
    - [Snapshot with an empty filter (error 1512)](#snapshot-with-an-empty-filter-error-1512)
    - [Access Behavior](#access-behavior)
  - [Detect](#detect-1)
    - [Detect Patterns](#detect-patterns-1)
    - [Detect Values](#detect-values-1)
    - [Detect Metadata](#detect-metadata)
    - [Detect with no patterns (error 1503)](#detect-with-no-patterns-error-1503)
    - [Cancel a detection (RequestBox)](#cancel-a-detection-requestbox)
  - [Observe](#observe-2)
    - [Start Observing](#start-observing-2)
    - [Invalid interval (error 1523)](#invalid-interval-error-1523)
    - [Stop Observing](#stop-observing-2)
    - [Several receivers (changes)](#several-receivers-changes)
    - [Check Foreground Change](#check-foreground-change-1)
  - [Paste Control](#paste-control-1)
    - [Invalid type identifier (error 1504)](#invalid-type-identifier-error-1504)
  - [Clear](#clear-2)
  - [Error Handling](#error-handling-2)
    - [About 1514 and 1515](#about-1514-and-1515)
    - [Error codes you will not see from ordinary use](#error-codes-you-will-not-see-from-ordinary-use)
  - [C ABI](#c-abi-2)
    - [Building](#building-2)
    - [Pasteboards](#pasteboards-1)
    - [Copying](#copying-1)
    - [Copy options, appending and clearing](#copy-options-appending-and-clearing-1)
    - [Reading](#reading-1)
    - [Detecting](#detecting-1)
    - [Change events](#change-events-2)
    - [Error values](#error-values-2)
    - [Swift API equivalents](#swift-api-equivalents)
- [Windows](#windows)
  - [Setup](#setup-3)
    - [The owner STA thread](#the-owner-sta-thread)
    - [Synchronous and asynchronous operations](#synchronous-and-asynchronous-operations)
    - [Write options](#write-options)
  - [Init / Lifecycle](#init--lifecycle)
    - [Create the session](#create-the-session)
    - [History event handlers](#history-event-handlers)
    - [Close](#close)
    - [CanClose](#canclose)
  - [Copy](#copy-3)
    - [Copy Plain Text](#copy-plain-text-2)
    - [Copy Plain Text (Empty)](#copy-plain-text-empty-2)
    - [Copy HTML](#copy-html)
    - [Copy Files](#copy-files)
    - [Copy Image](#copy-image-1)
    - [Copy Custom Format](#copy-custom-format)
    - [Copy Multiple Formats](#copy-multiple-formats)
  - [Write Options](#write-options-1)
  - [Paste](#paste)
    - [Paste Plain Text](#paste-plain-text)
    - [Paste HTML](#paste-html)
    - [Paste Files](#paste-files)
    - [Paste Image](#paste-image)
    - [Paste Custom Format](#paste-custom-format)
  - [Inspect / Clear](#inspect--clear)
    - [Has Format](#has-format)
    - [Get Clipboard Formats](#get-clipboard-formats)
    - [Get Preferred Format](#get-preferred-format)
    - [Clear Clipboard](#clear-clipboard-1)
  - [Deferred Rendering](#deferred-rendering)
    - [Reserve Deferred Formats](#reserve-deferred-formats)
    - [Recover Deferred State](#recover-deferred-state)
  - [History](#history)
    - [Get History Availability](#get-history-availability)
    - [Get Clipboard History](#get-clipboard-history)
    - [Restore History Item](#restore-history-item)
    - [Delete History Item](#delete-history-item)
    - [Clear Unpinned History](#clear-unpinned-history)
    - [Cancel Request](#cancel-request)
  - [Error Handling](#error-handling-3)
  - [C ABI](#c-abi-3)
    - [The session, its listeners and closing](#the-session-its-listeners-and-closing)
    - [Writing](#writing)
    - [Reading and inspecting](#reading-and-inspecting)
    - [Deferred rendering](#deferred-rendering-1)
    - [Clipboard history](#clipboard-history)

---

## Android

The system clipboard (`ClipboardManager`), on Android 12 (API 31) or later. The Android library offers it through two public APIs over one implementation, and the sample app uses the Kotlin API.

| API | Names | Header / package | Artifact |
|---|---|---|---|
| Kotlin API | `AndroidClipboardManager` | `com.jonghyunkim.nativetoolkit.clipboard` | `android-native-toolkit-2.0.0.aar` |
| C ABI | `ntk_clipboard_*` | `<NativeToolkitC/Clipboard.h>` | `android-native-toolkit-capi-2.0.0.aar` |

- Minimum SDK: Android 12 (API 31)
- Sensitive content preview suppression: Android 13 (API 33)+
- Scope: copy (plain text, HTML, URI, multiple text), sensitive copy, read, metadata inspection, clear, and clipboard change observation.

Version 2.0.0 of the Android library changes the Kotlin package from `android.library.*` to `com.jonghyunkim.nativetoolkit.*`. Code written against 1.x does not compile unchanged; see [Migrating the Android library to 2.0.0](index.md#migrating-the-android-library-to-200).

### AndroidClipboardManager

`AndroidClipboardManager` is the entry point for the clipboard. `getInstance(context)` returns the one instance of the process; it keeps only the Application Context, so any `Context` will do.

```kotlin
import com.jonghyunkim.nativetoolkit.clipboard.AndroidClipboardManager
import com.jonghyunkim.nativetoolkit.clipboard.domain.error.ClipboardDomainError
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent

// In a composable, as the sample app does. Elsewhere, call getInstance directly.
val context = LocalContext.current
val clipboardManager = remember(context) { AndroidClipboardManager.getInstance(context) }
```

The copy, read, inspect and clear operations are synchronous: they return their result, or throw a `ClipboardDomainError` (see [Error Handling](#error-handling)). The 1.x entry points `ClipboardUseCases(context)` and `ClipboardChangeMonitor` are still public, but `AndroidClipboardManager` is the recommended entry point, and it is what the C ABI calls.

#### Threads and callbacks

| Operations | Thread |
|---|---|
| `copyPlainText`, `copyHtmlText`, `copyUri`, `copyMultipleText`, `clear`, `read`, `hasClip`, `getDescription`, `errorCodeOf` | Any thread. They run on the calling thread and return when the system call returns |
| `startObserving`, `stopObserving`, `isObserving` | Main thread only. Any other thread gets `IllegalStateException` |
| `changes.addListener`, `EventHub.Registration.remove` | Main thread only. Any other thread gets `IllegalStateException` |
| Listeners of `changes` | Called on the main thread. An exception a listener throws is caught and logged, and the other listeners still run |

---

### Setup

#### Gradle dependency

`dist/1.15.0/android/` holds the AAR and a file-based Maven repository, `m2/`, that carries it with its POM. Resolving the library from `m2/` is recommended, because Gradle then also resolves the androidx libraries it depends on.

**settings.gradle.kts:**

```kotlin
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
        // dist/1.15.0/android/m2, copied into the project
        maven { url = uri("third_party/native-toolkit-m2") }
    }
}
```

**app/build.gradle.kts:**

```kotlin
dependencies {
    implementation("io.github.kimjh4941:android-native-toolkit:2.0.0")
}
```

If you add `android-native-toolkit-2.0.0.aar` as a file instead, Gradle does not learn its dependencies, and you declare them yourself. [Library integration](index.md#library-integration) has both ways step by step, the dependency list and the permissions the library adds to your manifest.

| Requirement | Value |
|---|---|
| `minSdk` | 31 or later |
| `compileSdk` | 36 or later |
| Kotlin compiler (Kotlin callers) | 2.1 or later |

The library registers its initializer with androidx.startup (`InitializationProvider`). The clipboard does not depend on it: every clipboard operation works even in an app that disables androidx.startup. Such an app initializes the library for its other features with `LibraryRuntime.ensureInitialized(activity)` (`com.jonghyunkim.nativetoolkit.common.runtime`), passing the current Activity; see [Library integration](index.md#library-integration).

No permission and no manifest entry are needed for the clipboard. To copy a `content://` URI (see [Copy URI](#copy-uri)), you need a `FileProvider` that can serve the file. The sample app reuses the one the library declares for the Share feature, whose authority is `<applicationId>.native_toolkit.share.fileprovider` and which serves the app's files, cache and external files directories. An app that wants a provider of its own declares a subclass of `FileProvider` (for example `class ClipboardFileProvider : FileProvider()`) with its own authority: declaring `androidx.core.content.FileProvider` itself again conflicts with the library's entry in the manifest merge.

---

### Copy

Each copy replaces the whole clipboard with one clip. Every `ClipContent` also takes an optional `label` (default `""`) and `isSensitive` (default `false`; see [Copy - Sensitive](#copy---sensitive)).

#### Copy Plain Text

```kotlin
try {
    clipboardManager.copyPlainText(
        ClipContent.PlainText(text = "Hello from native-toolkit", label = "sample")
    )
} catch (e: ClipboardDomainError) {
    // handle error (see Error Handling)
}
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyPlainText.png" alt="Example_ClipboardSampleScreen_CopyPlainText" width="400" />
</p>

#### Copy Plain Text (Empty)

Blank text is allowed and does not throw.

```kotlin
clipboardManager.copyPlainText(ClipContent.PlainText(text = ""))
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyPlainTextEmpty.png" alt="Example_ClipboardSampleScreen_CopyPlainTextEmpty" width="400" />
</p>

#### Copy HTML Text

`htmlText` must not be blank (`ClipboardDomainError.EmptyContent`); `plainText` is the plain-text alternative that apps without HTML support paste.

```kotlin
clipboardManager.copyHtmlText(
    ClipContent.HtmlText(plainText = "Hello", htmlText = "<b>Hello</b>")
)
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyHtmlText.png" alt="Example_ClipboardSampleScreen_CopyHtmlText" width="400" />
</p>

#### Copy URI

Copies a URI string. Only the `content` and `file` schemes are accepted; a blank URI or any other scheme throws `ClipboardDomainError.InvalidUri`. Use a `content://` URI from a `FileProvider`, so that the app that pastes it can read the file.

The sample app writes the file on a background thread, then copies its URI:

```kotlin
private fun prepareSampleUri(context: Context): String {
    val file = File(context.cacheDir, "clipboard_sample.txt")
    file.writeText("Clipboard sample file content")
    val uri = FileProvider.getUriForFile(
        context,
        "${context.packageName}.native_toolkit.share.fileprovider",
        file
    )
    return uri.toString()
}

scope.launch(Dispatchers.IO) {
    val uri = prepareSampleUri(context)
    withContext(Dispatchers.Main) {
        try {
            clipboardManager.copyUri(ClipContent.UriContent(uri = uri))
        } catch (e: ClipboardDomainError) {
            // handle error (see Error Handling)
        }
    }
}
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyUri.png" alt="Example_ClipboardSampleScreen_CopyUri" width="400" />
</p>

#### Copy Multiple Text

Several plain-text items in one clip (a single `ClipData` with one item per text). The list must not be empty (`ClipboardDomainError.EmptyItemList`).

```kotlin
clipboardManager.copyMultipleText(
    ClipContent.MultipleText(texts = listOf("first", "second", "third"))
)
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyMultipleText.png" alt="Example_ClipboardSampleScreen_CopyMultipleText" width="400" />
</p>

---

### Copy - Sensitive

Set `isSensitive = true` to mark the copied content as sensitive (a password, a one-time code, etc.). The library sets `ClipDescription.EXTRA_IS_SENSITIVE` on the clip.

- On Android 13 (API 33) and above, the system's own copy-confirmation UI suppresses the content preview.
- On Android 12L (API 32) and below, there is no system confirmation UI at all; show your own feedback (for example a `Toast`) after copying.

#### Copy Sensitive Text

```kotlin
clipboardManager.copyPlainText(
    ClipContent.PlainText(text = "P@ssw0rd-sample", isSensitive = true)
)

if (Build.VERSION.SDK_INT <= Build.VERSION_CODES.S_V2) {
    Toast.makeText(context, "Copied (sensitive)", Toast.LENGTH_SHORT).show()
}
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopySensitiveText.png" alt="Example_ClipboardSampleScreen_CopySensitiveText" width="400" />
</p>

---

### Read / Inspect

#### Read Clipboard

An empty clipboard is a **normal case**, not an error: `read()` returns `null`.

Since Android 10, only the app that has input focus (or the default keyboard) can read the clipboard. Without focus, for example before your window has gained it, the system hands back nothing and `read()` also returns `null`: it cannot be told apart from an empty clipboard. Read in response to a user action, as the sample app does. `ClipboardDomainError.ReadNotAllowed` is thrown only when the system refuses the read with a `SecurityException`.

```kotlin
try {
    val result = clipboardManager.read()
    if (result != null) {
        // result.label, result.mimeTypes
        // result.items: text / htmlText / uri / coercedText per item
    } else {
        // clipboard is empty (normal), or the app has no input focus
    }
} catch (e: ClipboardDomainError) {
    // handle error (see Error Handling)
}
```

Each `ClipItemData` has `text`, `htmlText` and `uri`, each `null` when the item does not hold it, and `coercedText`, a best-effort plain-text form (the text, otherwise the URI string). `coercedText` does not resolve a `content://` URI into its contents.

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_ReadClipboard.png" alt="Example_ClipboardSampleScreen_ReadClipboard" width="400" />
</p>

#### Has Clip

```kotlin
val hasClip: Boolean = clipboardManager.hasClip()
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_HasClip.png" alt="Example_ClipboardSampleScreen_HasClip" width="400" />
</p>

#### Get Description

Reads metadata only, without touching the clip body (avoids the Android 12+ "pasted from clipboard" access notification). Also `null` when the clipboard is empty (normal case).

```kotlin
val info = clipboardManager.getDescription()
if (info != null) {
    // info.label, info.mimeTypes
    // info.isStyledText: whether the content is styled (rich) text
    // info.classificationStatus: raw ClipDescription.CLASSIFICATION_* value, or null if unavailable
}
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_GetDescription.png" alt="Example_ClipboardSampleScreen_GetDescription" width="400" />
</p>

---

### Clear

#### Clear Clipboard

```kotlin
clipboardManager.clear()
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_ClearClipboard.png" alt="Example_ClipboardSampleScreen_ClearClipboard" width="400" />
</p>

---

### Observe

There is one clipboard observation per process, shared by every listener of `changes` (and by the C ABI's listeners). Observing and listening are separate:

- `startObserving()` and `stopObserving()` start and stop the one system listener. Both do nothing when already in that state. `isObserving()` reports the state.
- `changes.addListener` adds a listener and returns its `EventHub.Registration`. A listener receives changes only while observation runs; changes that arrive while no listener is registered are dropped.
- Removing a listener does not stop observation, and stopping observation stops it for every listener.

All of these are main-thread only, and listeners are called on the main thread. Observation is only reliable while the app is in the foreground: the system does not report changes while the app lacks input focus (Android 10 and later).

#### Start Observing

In the sample app, the Clipboard screen is the only part of the app that observes, so it owns observation: it adds its listener when it is shown, starts observation from a button, and both removes its listener and stops observation when it closes.

```kotlin
// This screen owns observation. Changes arrive on the main thread while it is shown.
DisposableEffect(clipboardManager) {
    val registration = clipboardManager.changes.addListener { _, _ ->
        changeCount++
        statusText = "Clipboard changed ($changeCount)"
    }
    onDispose {
        registration.remove()
        // Only because this screen is the one owner of observation.
        clipboardManager.stopObserving()
    }
}

clipboardManager.startObserving()
val isObserving: Boolean = clipboardManager.isObserving()
```

The listener's second argument is its own `Registration`, so a listener can remove itself while it runs. If the system `ClipboardManager` cannot be obtained, `startObserving()` does not start and `isObserving()` stays `false`.

#### Stop Observing

```kotlin
clipboardManager.stopObserving()
```

Every subscriber removes its own listener when it is torn down. Stopping is different: observation is one per process, so `stopObserving()` stops it for every subscriber of `changes` (and for the C ABI's listeners). Calling it from each subscriber's teardown, as the single-owner example above does, would let the first screen that closes stop observation for all the others. An app that observes from several places gives start and stop one owner, for example a reference count kept by the app that calls `startObserving()` when the first subscriber arrives and `stopObserving()` when the last one leaves.

---

### Error Handling

The synchronous operations throw `ClipboardDomainError` subtypes. `errorCodeOf(error)` classifies any failure into one of seven `ClipboardErrorCode` values, the same classification the C ABI returns (`ClipboardErrorCode.of(error)` does the same). It only reads the exception; the thrown types are unchanged.

| `ClipboardDomainError` | `ClipboardErrorCode` | Thrown by | Cause |
|---|---|---|---|
| `EmptyContent` | `EMPTY_CONTENT` | `copyHtmlText` | `htmlText` is blank |
| `EmptyItemList` | `EMPTY_ITEMS` | `copyMultipleText` | `texts` is empty |
| `InvalidUri` | `INVALID_URI` | `copyUri` | `uri` is blank, or its scheme is neither `content` nor `file`. The `uri` property holds the rejected value |
| `ClipboardUnavailable` | `UNAVAILABLE` | Every copy, read, inspect and clear operation | The system `ClipboardManager` could not be obtained |
| `ReadNotAllowed` | `READ_NOT_ALLOWED` | `read` | The system refused the read (`SecurityException`) |
| (a `SecurityException` from the system) | `SECURITY` | Any other operation | Passed through unchanged |
| (anything else) | `UNKNOWN` | - | - |

An empty clipboard is **not** one of these errors: `read()` and `getDescription()` return `null` as a normal case.

The sample app names the error and adds its code:

```kotlin
try {
    clipboardManager.copyUri(ClipContent.UriContent(uri = ""))
} catch (e: ClipboardDomainError) {
    statusText = clipboardErrorMessage(e, clipboardManager)
}

private fun clipboardErrorMessage(e: ClipboardDomainError, manager: AndroidClipboardManager): String {
    val text = when (e) {
        is ClipboardDomainError.EmptyContent -> "EmptyContent: HTML body is empty"
        is ClipboardDomainError.EmptyItemList -> "EmptyItemList: no items to copy"
        is ClipboardDomainError.InvalidUri -> "InvalidUri: ${e.uri}"
        is ClipboardDomainError.ClipboardUnavailable -> "ClipboardUnavailable"
        is ClipboardDomainError.ReadNotAllowed -> "ReadNotAllowed: app must be in foreground"
    }
    return "$text [errorCode=${manager.errorCodeOf(e)}]"
}
```

### C ABI

- The same clipboard for C, and for any language that can call a C function (C#, Dart, Rust, Go and others). Kotlin and Java apps call `AndroidClipboardManager` directly instead.
- Every function can be called from any thread and **never waits** for the main thread. Copy, clear, read and the queries run on the calling thread and return their result. `ntk_clipboard_start_observing` and `ntk_clipboard_stop_observing` are posted to the main thread: `NTK_CLIPBOARD_ERROR_NONE` means the request was accepted, not that observation has started.
- Change events, and the `release` of an accepted listener, are called on the **Android main thread**. Do not block it, and do not let an exception leave a callback: an exception that reaches the library ends the process.
- Reads hand back handles that the caller owns: `ntk_clipboard_content` and `ntk_clipboard_description`, each freed with its own `_free`. A pointer read from a handle stays valid until that handle is freed. A listener's `user_data` belongs to the caller, who may free it once `release` has been called.
- Copy options are a `ntk_clipboard_copy_options` struct; `NULL` means no label and not sensitive.
- The C ABI exists only on 64-bit ABIs (`arm64-v8a`, `x86_64`). The app must also have Kotlin or Java code (the C ABI calls the Kotlin library through JNI), and calls from the app's default process unless it initializes the C ABI itself.

#### Building

Add both AARs, enable Prefab, and limit both the APK and your CMake build to the 64-bit ABIs. AGP checks the Prefab package for every ABI your CMake build targets, so a CMake build that also targets a 32-bit ABI fails with CXX1210 (see [C ABI](index.md#c-abi) in the manual top). An app that also ships 32-bit code installs without `libntk.so` on 32-bit devices; it does not crash, but loading the library fails (`DllNotFoundException` in C#, an exception from `DynamicLibrary.open` in Dart), which the app then has to handle.

**app/build.gradle.kts:**

```kotlin
android {
    defaultConfig {
        minSdk = 31
        // What the APK carries.
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        // What your CMake build targets: every ABI here must exist in the Prefab package.
        externalNativeBuild {
            cmake { abiFilters("arm64-v8a", "x86_64") }
        }
    }
    externalNativeBuild {
        cmake { path = file("src/main/cpp/CMakeLists.txt") }
    }
    buildFeatures { prefab = true }
}

dependencies {
    implementation("io.github.kimjh4941:android-native-toolkit-capi:2.0.0")
    implementation("io.github.kimjh4941:android-native-toolkit:2.0.0")
}
```

**CMakeLists.txt:**

```cmake
find_package(ntk REQUIRED CONFIG)

add_library(app SHARED app.c)
target_link_libraries(app PRIVATE ntk::ntk)
```

The headers are `NativeToolkitC/Common.h`, `NativeToolkitC/Android.h` and `NativeToolkitC/Clipboard.h`. The AAR carries its own R8 keep rules. For a binding generator (ClangSharp, bindgen, ffigen), the same headers are in `dist/1.15.0/android/include/NativeToolkitC/`.

#### Initialization

By default there is nothing to call: the capi AAR initializes the C ABI through androidx.startup when the app starts. Until it has, every clipboard function that returns `ntk_clipboard_error` returns `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED` (argument errors are reported first). The readers and the `_free` functions work regardless.

Call `ntk_android_init` yourself when the app disables androidx.startup, runs in a process other than the default one, loads `libntk.so` with `dlopen` only, or calls from its own `ContentProvider` (which may run before androidx.startup). It never waits and can be called more than once; it returns `NTK_ANDROID_ERROR_NONE` once initialized.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Android.h>

/* Called from your JNI code. env: the JNIEnv* of the calling thread. context: any Context
   (a jobject). Both are passed as void* so that the header does not need jni.h. */
static int32_t init_native_toolkit(void* env, void* context)
{
    ntk_android_error error = ntk_android_init(env, context);
    if (error == NTK_ANDROID_ERROR_IN_PROGRESS || error == NTK_ANDROID_ERROR_JNI_FAILURE) {
        /* Not ready yet: call again later. */
    } else if (error == NTK_ANDROID_ERROR_CLASS_NOT_FOUND) {
        /* The Kotlin classes are missing or renamed (R8): calling again does not help. */
    }
    return ntk_android_is_initialized();   /* nonzero once initialized */
}
```

Kotlin code can call `NativeToolkitCApi.init(context)` instead.

#### Copying and clearing

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* Plain text. NULL options: no label, not sensitive. An empty string is valid. */
ntk_clipboard_error error = ntk_clipboard_copy_text("Hello from native-toolkit", NULL);

/* A label, or the sensitive flag: zero the struct, then set struct_size. */
ntk_clipboard_copy_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.label = "sample";
error = ntk_clipboard_copy_text("Hello from native-toolkit", &options);

memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.sensitive = 1;
error = ntk_clipboard_copy_text("P@ssw0rd-sample", &options);

/* HTML and its plain text. A blank html is EMPTY_CONTENT; a NULL plain_text is "". */
error = ntk_clipboard_copy_html("<b>Hello</b>", "Hello", NULL);

/* A content:// URI. A blank URI or another scheme is INVALID_URI. */
const char* uri = "content://com.example.app.native_toolkit.share.fileprovider/cache/clipboard_sample.txt";
error = ntk_clipboard_copy_uri(uri, NULL);

/* Several texts in one clip. A count of 0 is EMPTY_ITEMS. */
const char* texts[3];
texts[0] = "first";
texts[1] = "second";
texts[2] = "third";
error = ntk_clipboard_copy_texts(texts, 3, NULL);

/* Empty the clipboard. */
error = ntk_clipboard_clear();
```

#### Reading and querying

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

ntk_clipboard_content* content = NULL;
ntk_clipboard_error error = ntk_clipboard_read(&content);
if (error == NTK_CLIPBOARD_ERROR_NONE && content == NULL) {
    /* Empty, or the app has no input focus: the two cannot be told apart. */
} else if (error == NTK_CLIPBOARD_ERROR_NONE) {
    const char* label = ntk_clipboard_content_label(content, NULL);   /* NULL when there is none */
    size_t mime_count = ntk_clipboard_content_mime_type_count(content);
    size_t item_count = ntk_clipboard_content_item_count(content);
    size_t i;
    for (i = 0; i < mime_count; ++i) {
        const char* mime_type = ntk_clipboard_content_mime_type_at(content, i, NULL);
        (void)mime_type;
    }
    for (i = 0; i < item_count; ++i) {
        size_t size = 0;
        /* Each is NULL when the item does not hold it. */
        const char* text = ntk_clipboard_content_item_text_at(content, i, &size);
        const char* html = ntk_clipboard_content_item_html_at(content, i, NULL);
        const char* uri = ntk_clipboard_content_item_uri_at(content, i, NULL);
        const char* coerced = ntk_clipboard_content_item_coerced_text_at(content, i, NULL);
        (void)text; (void)html; (void)uri; (void)coerced;
    }
    (void)label;
    ntk_clipboard_content_free(content);
} else if (error == NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED) {
    /* The system refused the read. */
}

/* Whether there is a clip. A failure is returned, not reported as 0. */
int32_t has_clip = 0;
error = ntk_clipboard_has_clip(&has_clip);

/* The metadata, without reading the clip body. NULL when the clipboard is empty. */
ntk_clipboard_description* description = NULL;
error = ntk_clipboard_get_description(&description);
if (error == NTK_CLIPBOARD_ERROR_NONE && description != NULL) {
    const char* label = ntk_clipboard_description_label(description, NULL);
    size_t mime_count = ntk_clipboard_description_mime_type_count(description);
    const char* first = ntk_clipboard_description_mime_type_at(description, 0, NULL);   /* NULL when out of range */
    int32_t styled = ntk_clipboard_description_is_styled_text(description);
    int32_t classification = ntk_clipboard_description_classification_status(description);   /* -1: not reported */
    (void)label; (void)mime_count; (void)first; (void)styled; (void)classification;
    ntk_clipboard_description_free(description);
}
```

`Common.h` is shared with Windows and also declares the `ntk_string`, `ntk_bytes` and `ntk_string_list` handles. No Android 2.0.0 function returns an `ntk_bytes` or `ntk_string_list` handle; their helpers exist for the shared header, and like every reader they accept `NULL`:

```c
#include <NativeToolkitC/Common.h>

/* Readers return NULL or 0 for a NULL handle, and _free does nothing for NULL. */
ntk_bytes* bytes = NULL;
const uint8_t* data = ntk_bytes_data(bytes);       /* NULL */
size_t byte_count = ntk_bytes_size(bytes);         /* 0 */
ntk_bytes_free(bytes);

ntk_string_list* list = NULL;
size_t count = ntk_string_list_count(list);        /* 0 */
const char* first = ntk_string_list_at(list, 0, NULL);   /* NULL */
ntk_string_list_free(list);

ntk_string* text = NULL;
size_t length = ntk_string_size(text);             /* 0 */
ntk_string_free(text);
(void)data; (void)byte_count; (void)count; (void)first; (void)length;
```

#### Change events

A listener alone does not start observation, and removing it does not stop observation: start and stop it with their own functions. Observation is the same one the Kotlin API uses, so `ntk_clipboard_stop_observing` also stops it for Kotlin listeners. There is no C function for `isObserving`.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_clipboard_changed(void* user_data)
{
    /* On the Android main thread. Keep it short and let no exception escape. */
    (void)user_data;
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* Called exactly once: on the main thread after the listener is removed, or before
       ntk_clipboard_add_change_listener returns when it fails. Free user_data here. */
    (void)user_data;
}

void* state = NULL;   /* your own state, handed back as user_data */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener(
    &on_clipboard_changed, state, &release_listener_state, &listener);   /* release may be NULL */

/* Posted to the main thread: NONE means accepted. Calling it again does nothing. */
error = ntk_clipboard_start_observing();

/* Later. The handle is invalid after remove. Removed on the main thread, the listener gets no
   further calls; removed from another thread, a call can still arrive until release runs. */
ntk_clipboard_listener_remove(listener);
listener = NULL;
error = ntk_clipboard_stop_observing();
```

#### Error values

`ntk_clipboard_error` is the return value of every function above except the readers, the `_free` functions and `ntk_clipboard_listener_remove`. `ntk_last_system_code()` is always 0 on Android. Arguments are checked before initialization, so a bad argument gets its own error even before the C ABI is initialized.

| Value | Name | When | `ClipboardErrorCode` |
|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | Success | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | A `NULL` argument, invalid UTF-8, a `struct_size` below the 2.0.0 size or above 4096, a nonzero reserved field | - |
| 2 | `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED` | Called before the C ABI is initialized | - |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | A nonzero value in the part of a struct this version does not know | - |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | Anything else, including a JNI failure (logcat has the detail) | `UNKNOWN` |
| 5 | `NTK_CLIPBOARD_ERROR_OUT_OF_MEMORY` | An allocation failed | - |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | `ntk_clipboard_copy_html` with a blank `html` | `EMPTY_CONTENT` |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | `ntk_clipboard_copy_texts` with a `count` of 0 | `EMPTY_ITEMS` |
| 8 | `NTK_CLIPBOARD_ERROR_INVALID_URI` | A blank URI, or a scheme other than `content` and `file` | `INVALID_URI` |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | The system `ClipboardManager` could not be obtained | `UNAVAILABLE` |
| 10 | `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` | The system refused the read | `READ_NOT_ALLOWED` |
| 11 | `NTK_CLIPBOARD_ERROR_SECURITY` | Another `SecurityException` from the system | `SECURITY` |

| Kotlin API | C ABI |
|---|---|
| `AndroidClipboardManager.getInstance` | None: the functions are global |
| `copyPlainText` / `copyHtmlText` / `copyUri` / `copyMultipleText` | `ntk_clipboard_copy_text` / `_copy_html` / `_copy_uri` / `_copy_texts` |
| `label` and `isSensitive` of `ClipContent` | `ntk_clipboard_copy_options` (`label`, `sensitive`) |
| `clear` | `ntk_clipboard_clear` |
| `read` and `ClipReadResult` | `ntk_clipboard_read` and `ntk_clipboard_content_label` / `_content_mime_type_count` / `_content_mime_type_at` / `_content_item_count` / `_content_item_text_at` / `_content_item_html_at` / `_content_item_uri_at` / `_content_item_coerced_text_at` / `_content_free` |
| `hasClip` | `ntk_clipboard_has_clip` |
| `getDescription` and `ClipDescriptionInfo` | `ntk_clipboard_get_description` and `ntk_clipboard_description_label` / `_description_mime_type_count` / `_description_mime_type_at` / `_description_is_styled_text` / `_description_classification_status` / `_description_free` |
| `startObserving` / `stopObserving` | `ntk_clipboard_start_observing` / `_stop_observing` |
| `isObserving` | None |
| `changes.addListener` / `EventHub.Registration.remove` | `ntk_clipboard_add_change_listener` / `ntk_clipboard_listener_remove` |
| `errorCodeOf` and `ClipboardErrorCode` | The returned `ntk_clipboard_error` |

---

## iOS

The system pasteboard (`UIPasteboard`), on iOS 18.0 or later. The iOS library offers it through two public APIs over one implementation, and the sample app uses the Swift API.

| API | Names | Module / header | Artifact |
|---|---|---|---|
| Swift API | `IosClipboardManager` | `import IosLibrary` | `ios-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_clipboard_*` | `<IosLibraryCApi/NativeToolkitC/Clipboard.h>` | `ios-native-toolkit-capi-2.0.0.xcframework`, together with `ios-native-toolkit-2.0.0.xcframework` |

- Minimum deployment target: iOS 18.0
- Xcode: 26.3 or later to build against the Swift API
- Scope: copy and append, synchronous read, metadata snapshot, named and unique pasteboards, asynchronous `NSItemProvider` loading with per-request cancellation, pattern detection, change observation, and a ready-to-place `UIPasteControl` paste button (Swift API only).

Version 2.0.0 of the iOS library keeps the module name `IosLibrary`, and the clipboard declarations of 1.x are unchanged. It adds a load that a `RequestBox` cancels from any thread (see [Cancel One Load (RequestBox)](#cancel-one-load-requestbox)). What changes for the other features and for the app as a whole is in [Migrating the iOS library to 2.0.0](index.md#migrating-the-ios-library-to-200).

### IosClipboardManager

`IosClipboardManager` is the entry point for the clipboard, and `IosClipboardManager.shared` is the instance for ordinary use.

```swift
import IosLibrary

let manager = IosClipboardManager.shared
```

#### Threading

| Members | Thread |
|---|---|
| `shared` and every operation | Main actor. SwiftUI and UIKit code already runs there; from another context, use `await MainActor.run { ... }`. The pasteboard itself is used on the main thread |
| `cancelLoad(_:)` | Any thread, and it never waits for the main thread. Where `shared` cannot be read (off the main actor), call the static form `IosClipboardManager.cancelLoad(box)` |
| Completions of the callback form | Main actor, once |
| `onEvent` of `startObserving` | Main thread |
| Releasing a manager made with `init(timeouts:limits:)` | Any thread. Its cleanup (removing the observers, cancelling its loads) runs once on the main actor |

`read` and `readData` can stop the main thread while iOS asks the user to allow the paste; see [Read](#read).

#### Two calling styles

Every data-bearing operation offers both forms:

- `async throws` (preferred for Swift callers): returns a typed value and throws `ClipboardError` on failure.
- Callback: `(isSuccess, value?, errorCode?, errorMessage?)`, or `(isSuccess, errorCode?, errorMessage?)` for operations without a return value.

```swift
// async throws (recommended for Swift callers)
Task {
    do {
        try await IosClipboardManager.shared.copy(.plainText("Hello from IosLibraryExample"))
    } catch let error as ClipboardError {
        print(error.errorCode, error.errorDescription ?? "nil")
    }
}

// callback (equivalent)
IosClipboardManager.shared.copy(.plainText("Hello from IosLibraryExample")) { isSuccess, errorCode, errorMessage in
    print(isSuccess, errorCode ?? "nil", errorMessage ?? "nil")
}
```

`cancelAllLoads`, `cancelLoad(_:)`, `startObserving`, `stopObserving`, `checkForegroundChange` and `makePasteControl` complete synchronously, so they have a single, synchronous form only.

The examples below use the `async throws` style, as the sample app does. Because SwiftUI `Button` actions are synchronous, each call is wrapped in `Task { ... }`.

#### Defaults

| Setting | Default |
|---|---|
| Maximum copy size | 64 MiB |
| Maximum load size | 64 MiB |
| Maximum image pixel count | 100,000,000 |
| Detection timeout | 5 seconds |
| Provider load timeout | 15 seconds |
| Image encode timeout | 10 seconds |

`IosClipboardManager(timeouts:limits:)` builds an instance with other values, from a `ClipboardTimeouts` and a `ClipboardLimits`; both initializers return `nil` unless every value is greater than zero (and every timeout is finite). Such an instance has its own loads, observation and change-count baselines. Prefer `shared` for ordinary use; the C ABI always uses `shared`.

---

### Setup

1. Add `ios-native-toolkit-2.0.0.xcframework` to your Xcode project: drag it into the project and set "Embed & Sign" in the target's Frameworks, Libraries, and Embedded Content.
2. Import the library where you use the clipboard:

```swift
import IosLibrary
```

No initialization and no `Info.plist` entry are required for the clipboard. The framework carries its own privacy manifest (`PrivacyInfo.xcprivacy`).

---

### Scope

Every operation takes a `scope: PasteboardScope` parameter that defaults to `.general`. The general pasteboard is shared with every app and persists across launches; named and unique pasteboards are for handing data between live apps.

```swift
public enum PasteboardScope {
    case general
    case named(String)   // shared with apps of the same Team ID
    case unique(String)  // created via withUniqueName(); the name is an output
}
```

#### Use General

`.general` is the default, so it can also be omitted.

```swift
let scope: PasteboardScope = .general
```

#### Create Named Pasteboard

`createPasteboard(.named(_:))` resolves an existing pasteboard of that name, or creates it if none exists. It returns the resulting `PasteboardScope`, which is what later calls should be given. A blank name fails with `CLIPBOARD_INVALID_NAME`.

```swift
Task {
    let scope = try await IosClipboardManager.shared.createPasteboard(
        .named("com.jonghyunkim.nativetoolkit.example.sample")
    )
    // scope == .named("com.jonghyunkim.nativetoolkit.example.sample")
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CreateNamedPasteboard.png" alt="Example_IosClipboardManager_CreateNamedPasteboard" width="400" />
</p>

#### Use Fixed Named Scope (no create)

Referring to a name without creating it is legal, but every operation on it fails with `CLIPBOARD_UNAVAILABLE` until something creates it.

```swift
let scope = PasteboardScope.named("com.jonghyunkim.nativetoolkit.example.sample")
```

#### Create Unique Pasteboard

`.unique` asks the system to generate the name. The generated name comes back in the returned scope, so keep it if the pasteboard is to be used again.

```swift
Task {
    let scope = try await IosClipboardManager.shared.createPasteboard(.unique)
    // scope == .unique("<system-generated name>")
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CreateUniquePasteboard.png" alt="Example_IosClipboardManager_CreateUniquePasteboard" width="400" />
</p>

#### Remove Active Pasteboard

```swift
Task {
    try await IosClipboardManager.shared.removePasteboard(scope)
}
```

Removing `.general` throws `ClipboardError.cannotRemoveGeneralPasteboard`. Removing a name that does not exist succeeds. After the removal, every operation on that scope fails with `CLIPBOARD_UNAVAILABLE` (the sample app's "Probe Last Removed Scope" button reads a removed scope to show it).

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_RemovePasteboard.png" alt="Example_IosClipboardManager_RemovePasteboard" width="400" />
</p>

#### Named and unique pasteboards are not a persistent store

A pasteboard created via `createPasteboard(.named(_:))` or `.unique` is not meant to persist, but its contents are **not guaranteed to be discarded when the creating app quits** either. Measured on iOS 18.7.2: after force-quitting the app and relaunching it, a named pasteboard written before the quit was still readable. The system does not specify when such a pasteboard is reclaimed.

Use these scopes only to hand data between live apps, and **delete sensitive data explicitly with `removePasteboard(_:)`**. Do not rely on app termination to discard it: a force-quit does not run `deinit`, so no cleanup the library could perform on teardown would help here.

For sharing that must outlive the creating app by design, use an App Group shared container instead; that is outside this library's scope.

---

### Copy

`copy` replaces the pasteboard contents. `ClipboardContent` covers every supported form.

#### Copy Plain Text

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .plainText("Hello from IosLibraryExample"),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyPlainText.png" alt="Example_IosClipboardManager_CopyPlainText" width="400" />
</p>

#### Copy Plain Text (Empty)

Blank text is allowed and does not throw.

```swift
Task {
    try await IosClipboardManager.shared.copy(.plainText(""), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyPlainTextEmpty.png" alt="Example_IosClipboardManager_CopyPlainTextEmpty" width="400" />
</p>

#### Copy HTML Text

Written as a single item carrying two representations, so an app that cannot render HTML still finds the plain-text fallback.

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .htmlText(plain: "plain body", html: "<b>html body</b>"),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyHtmlText.png" alt="Example_IosClipboardManager_CopyHtmlText" width="400" />
</p>

#### Copy URL

A URL is passed as a raw string and validated in the library: only the `http`, `https`, and `file` schemes are accepted (otherwise `ClipboardError.invalidURL` is thrown).

```swift
Task {
    try await IosClipboardManager.shared.copy(.url("https://www.apple.com"), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyURL.png" alt="Example_IosClipboardManager_CopyURL" width="400" />
</p>

#### Copy Image File

Loads an image from a file path. A missing path throws `ClipboardError.fileNotFound`; a file that is not a decodable image throws `ClipboardError.imageLoadFailed`. The image is decoded and encoded off the main actor before the pasteboard is written.

```swift
Task {
    guard let path = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png")?.path else { return }
    try await IosClipboardManager.shared.copy(.imageFile(path: path), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyImageFile.png" alt="Example_IosClipboardManager_CopyImageFile" width="400" />
</p>

#### Copy Image Data

Raw image bytes with an explicit, known image uniform type identifier. Data that cannot be decoded as an image throws `ClipboardError.invalidImageData`.

```swift
Task {
    guard let url = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png"),
          let data = try? Data(contentsOf: url) else { return }
    try await IosClipboardManager.shared.copy(
        .imageData(data, utType: "public.png"),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyImageData.png" alt="Example_IosClipboardManager_CopyImageData" width="400" />
</p>

#### Copy Color

Each RGBA component must be finite and within `0.0...1.0`, otherwise `ClipboardError.invalidColor` is thrown.

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .color(red: 0.2, green: 0.4, blue: 0.8, alpha: 1.0),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyColor.png" alt="Example_IosClipboardManager_CopyColor" width="400" />
</p>

#### Copy Custom Data

Arbitrary bytes under an application-defined uniform type identifier. The identifier is validated for syntax; an invalid one throws `ClipboardError.invalidTypeIdentifier`.

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .customData(Data([0xCA, 0xFE]), utType: "com.jonghyunkim.nativetoolkit.example.custom"),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyCustomData.png" alt="Example_IosClipboardManager_CopyCustomData" width="400" />
</p>

A custom identifier that is not declared in your app's `Info.plist` does not conform to `public.data`, so `Load File (public.data)` will not find it. Use the `public.data` identifier itself when the item is meant to be loaded as a generic file:

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .customData(Data(repeating: 0x41, count: 64), utType: "public.data"),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyFileFixture.png" alt="Example_IosClipboardManager_CopyFileFixture" width="400" />
</p>

#### Copy Multiple Text

Multiple plain-text items of the same form. An empty array throws `ClipboardError.emptyItemList`.

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .multipleText(["first", "second", "third"]),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyMultipleText.png" alt="Example_IosClipboardManager_CopyMultipleText" width="400" />
</p>

#### Copy Multi Representation

A single item exposing several representations, keyed by uniform type identifier. Receiving apps pick whichever they understand. An empty dictionary throws `ClipboardError.emptyItemList`.

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .multiRepresentation([
            "public.plain-text": Data("multi representation".utf8),
            "public.utf8-plain-text": Data("multi representation".utf8)
        ]),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyMultiRepresentation.png" alt="Example_IosClipboardManager_CopyMultiRepresentation" width="400" />
</p>

---

### Copy Options

`ClipboardCopyOptions` carries the privacy settings of a `copy`. The default is `localOnly: true` with no expiration.

```swift
public struct ClipboardCopyOptions {
    public let localOnly: Bool       // do not transfer to nearby devices (Universal Clipboard)
    public let expirationDate: Date? // the system discards the item after this instant
    public static let `default` = ClipboardCopyOptions(localOnly: true, expirationDate: nil)
}
```

#### Copy with localOnly

`localOnly: true` asks the system not to hand the item to nearby devices through Universal Clipboard. Set it to `false` only when cross-device transfer is intended.

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .plainText("LOCALONLY-BODY"),
        options: ClipboardCopyOptions(localOnly: true, expirationDate: nil),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyLocalOnly.png" alt="Example_IosClipboardManager_CopyLocalOnly" width="400" />
</p>

#### Copy with expirationDate

The date must be in the future, otherwise `ClipboardError.invalidExpirationDate` is thrown.

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .plainText("expiring body"),
        options: ClipboardCopyOptions(
            localOnly: true,
            expirationDate: Date().addingTimeInterval(30)
        ),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyExpiring.png" alt="Example_IosClipboardManager_CopyExpiring" width="400" />
</p>

---

### Append

`append` adds an item after the items already on the pasteboard, without replacing them.

#### Append Plain Text

```swift
Task {
    try await IosClipboardManager.shared.append(.plainText("appended item"), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_AppendPlainText.png" alt="Example_IosClipboardManager_AppendPlainText" width="400" />
</p>

#### Append URL

```swift
Task {
    try await IosClipboardManager.shared.append(.url("https://developer.apple.com"), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_AppendURL.png" alt="Example_IosClipboardManager_AppendURL" width="400" />
</p>

#### append does not carry privacy options

`append` cannot accept `ClipboardCopyOptions`, and does not guarantee that a prior `copy`'s `localOnly` / `expirationDate` apply to the appended item. **Always use `copy(_:options:)` for sensitive data.**

---

### Read / Inspect

#### Read

Reads the pasteboard synchronously: the type identifiers, text and URL of each item. Large payloads (image bytes) are not included in the result; only the uniform type identifier is reported. An empty pasteboard is a **normal case**, not an error: `numberOfItems` is `0`.

```swift
Task {
    let result = try await IosClipboardManager.shared.read(scope: scope)
    print(result.numberOfItems)
    for item in result.items {
        // item.typeIdentifiers, item.text, item.urlString, item.imageDataUTType
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_Read.png" alt="Example_IosClipboardManager_Read" width="400" />
</p>

**`read` can stop the main thread.** When another app wrote the content, iOS asks the user to allow the paste, and `read` waits for the answer on the main thread: the app does not respond until the user answers. Measured on a device (iOS 18.7.2), the main thread stopped for 44 seconds, until the user answered, and the system did not end the app; on the iOS 26.2 simulator the prompt also appeared while the app was in the background. Content your own app wrote is read without a prompt.

- Call `read` and `readData` only where the main thread may wait, for example in response to a tap that asks for a paste.
- To read without stopping the main thread, use [`loadItem`](#load-async). Its wait for the answer can be cancelled, from any thread, with a request box (see [Cancel One Load (RequestBox)](#cancel-one-load-requestbox)).
- A denied paste is not an error: `read` returns one item with no type identifiers and no text, and `readData` returns `nil`.

#### Read Data

Returns the raw bytes registered under one uniform type identifier, or `nil` when no item matches. Like `read`, it can wait on the main thread for the user to allow the paste.

```swift
Task {
    let data = try await IosClipboardManager.shared.readData(utType: "public.png", scope: scope)
    print(data?.count ?? 0)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_ReadData.png" alt="Example_IosClipboardManager_ReadData" width="400" />
</p>

#### Snapshot

Reads metadata only, without touching the body. Prefer it for pre-checks: it is built exclusively from APIs Apple documents as triggering neither the iOS 16+ permission prompt nor the iOS 14+ access notification. `typeIdentifiers` holds the types of the first item, and `allTypeIdentifiers` the types of every item, in pasteboard order.

```swift
Task {
    let snapshot = try await IosClipboardManager.shared.snapshot(scope: scope)
    // snapshot.hasStrings, snapshot.hasURLs, snapshot.hasImages, snapshot.hasColors
    // snapshot.numberOfItems, snapshot.typeIdentifiers, snapshot.allTypeIdentifiers
    if snapshot.hasStrings {
        // show a paste affordance
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_Snapshot.png" alt="Example_IosClipboardManager_Snapshot" width="400" />
</p>

`hasStrings` cannot decide whether a paste will succeed for a specific type. For example `public.vcard` is a sibling of `public.plain-text`, not a subtype, so an item can satisfy `hasStrings` and still not be loadable as plain text. Declare the types you accept explicitly (see [Paste Control](#paste-control)).

#### Snapshot (Matching Types)

Pass `matchingTypes` to also learn which item indexes carry one of those types. `matchingItemIndexes` is `nil` when `matchingTypes` was not supplied.

```swift
Task {
    let snapshot = try await IosClipboardManager.shared.snapshot(
        matchingTypes: ["public.plain-text"],
        scope: scope
    )
    print(snapshot.matchingItemIndexes ?? [])
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_SnapshotMatching.png" alt="Example_IosClipboardManager_SnapshotMatching" width="400" />
</p>

#### Privacy: prompts and notifications

`read` / `readData` / `loadItem` / `detectValues` pull data from the pasteboard and may trigger the iOS 16+ permission prompt and/or the iOS 14+ access notification, at the system's discretion. Use `snapshot` and `detectPatterns` for pre-checks.

| Operation | When the user is asked to allow the paste |
|---|---|
| `read`, `readData` | Waits for the answer on the main thread. A denied paste returns an empty item / `nil` |
| `loadItem` | Does not stop the main thread. The 15-second timeout includes the time to answer (`CLIPBOARD_TIMED_OUT`, and a later answer delivers nothing). A denied paste is `CLIPBOARD_LOAD_FAILED` |
| `detectValues` | Does not stop the main thread. The 5-second timeout includes the time to answer (`CLIPBOARD_TIMED_OUT`). A denied paste is `CLIPBOARD_DETECTION_FAILED` |

`UIPasteControl` (via `makePasteControl`) avoids the iOS 16+ permission prompt, but Apple does not document it as avoiding the iOS 14+ access notification as well. Verify on a device for your target OS versions before relying on either being silent.

---

### Load (async)

`loadItem` resolves the first matching item through `NSItemProvider`, which can convert between representations and decode images off the main thread. Use it when `read` alone is not enough, or when the main thread must not wait for the paste prompt (see [Privacy: prompts and notifications](#privacy-prompts-and-notifications)).

#### Load Text

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(.text, scope: scope)
    if case .text(let value) = item {
        print(value.count)
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadText.png" alt="Example_IosClipboardManager_LoadText" width="400" />
</p>

#### Load URL

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(.url, scope: scope)
    if case .url(let value) = item {
        print(value)
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadURL.png" alt="Example_IosClipboardManager_LoadURL" width="400" />
</p>

#### Load Image

The image is re-encoded as PNG on a background executor, so the returned uniform type identifier is always `public.png`.

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(.image, scope: scope)
    if case .imageData(let data, let utType) = item {
        print(data.count, utType)
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadImage.png" alt="Example_IosClipboardManager_LoadImage" width="400" />
</p>

#### Load File

Copies the item to a temporary file and hands over the URL. **The caller owns the returned URL and its parent directory** and must delete them once done; undelivered files (failure, cancellation, timeout) are cleaned up internally.

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(
        .file(utType: "public.data"),
        scope: scope
    )
    if case .file(let url) = item {
        let size = (try? url.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? -1
        print(size)
        // Delete the directory the library handed over, not the file alone.
        try? FileManager.default.removeItem(at: url.deletingLastPathComponent())
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadFile.png" alt="Example_IosClipboardManager_LoadFile" width="400" />
</p>

The library's enums, `ClipboardLoadedItem` among them, are not frozen: a `switch` over one needs an `@unknown default` branch, as the sample app has.

#### Cancel All Loads

A cancelled load throws `ClipboardError.cancelled` (`CLIPBOARD_CANCELLED`) in the `async throws` form, or reports `isSuccess == false` with that code in the callback form; callers may treat it as a normal, ignorable outcome. There are four ways to cancel:

| Way | Cancels | Thread |
|---|---|---|
| `cancelAllLoads()` | Every pending load of this manager, of all three `loadItem` forms. Loads started later are not cancelled | Main actor |
| `cancel()` of the `ClipboardLoadToken` that the callback form returns | That load | Main actor |
| Cancelling the task that awaits the `async` form | That load | Any |
| `cancelLoad(_:)` with the `RequestBox` of `loadItem(_:scope:requestBox:completion:)` | That load, also before it starts | Any |

```swift
IosClipboardManager.shared.cancelAllLoads()
```

The callback form returns a `ClipboardLoadToken`, so a single load can be cancelled on its own:

```swift
let token = IosClipboardManager.shared.loadItem(.image, scope: scope) { isSuccess, item, errorCode, errorMessage in
    print(isSuccess, errorCode ?? "nil")
}
token.cancel()
```

To cancel from another thread, or before the load starts, use a request box: see [Cancel One Load (RequestBox)](#cancel-one-load-requestbox).

---

### Detect

Data detection reports what the pasteboard *contains*. `detectPatterns` does so without reading (and thus without prompting for) the body.

```swift
public enum ClipboardDetectionPattern: String, CaseIterable {
    case probableWebURL, probableWebSearch, number, link, emailAddress, phoneNumber
    case postalAddress, calendarEvent, flightNumber, moneyAmount, shipmentTrackingNumber
}
```

The sample app's Detect section first has two buttons that copy a value on its own ("Copy Number Fixture (42 only)", "Copy Search Fixture (phrase only)"); see [number and probableWebSearch classify the whole clipboard](#number-and-probablewebsearch-classify-the-whole-clipboard).

#### Detect Patterns

Returns which of the requested patterns were found. An empty request set throws `ClipboardError.emptyDetectionPatterns`.

```swift
Task {
    let patterns = try await IosClipboardManager.shared.detectPatterns(
        Set(ClipboardDetectionPattern.allCases),
        scope: scope
    )
    print(patterns.map(\.rawValue).sorted())
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_DetectPatterns.png" alt="Example_IosClipboardManager_DetectPatterns" width="400" />
</p>

#### Detect Values

Returns the detected values themselves. This does read the content, so iOS can ask the user to allow the paste (see [Privacy: prompts and notifications](#privacy-prompts-and-notifications)); it does not stop the main thread.

```swift
Task {
    let values = try await IosClipboardManager.shared.detectValues(
        Set(ClipboardDetectionPattern.allCases),
        scope: scope
    )
    print(values.detectedPatterns.count)
    // values.links, values.emailAddresses, values.phoneNumbers, values.postalAddresses,
    // values.calendarEvents, values.flightNumbers, values.moneyAmounts,
    // values.shipmentTrackingNumbers, values.number, values.probableWebURL, values.probableWebSearch
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_DetectValues.png" alt="Example_IosClipboardManager_DetectValues" width="400" />
</p>

#### number and probableWebSearch classify the whole clipboard

`number` and `probableWebSearch` describe the clipboard **as a whole** rather than extracting occurrences from it. A paragraph that merely mentions a number is neither a number nor a search phrase, so those two patterns do not appear for mixed content. Copy the value on its own to exercise them:

```swift
Task {
    try await IosClipboardManager.shared.copy(.plainText("42"), scope: scope)                 // number
}
// or
Task {
    try await IosClipboardManager.shared.copy(.plainText("swift concurrency"), scope: scope)  // probableWebSearch
}
```

#### Detection has no cancellation token

`detectPatterns` / `detectValues` wrap `UIPasteboard`'s `async` detection APIs, which have no native cancellation support. A Task cancellation or the internal 5-second timeout returns control to the caller immediately, but the underlying system call may continue running in the background; its eventual result is discarded.

---

### Observe

#### Start Observing

Starts observing changes for one scope. A second call (for the same or a different scope) first stops the previous observation, so there is never more than one active subscription per manager. If the new scope cannot be resolved, `startObserving` throws `pasteboardUnavailable`, and the previous observation has already stopped.

Events are delivered on the main thread.

```swift
do {
    try IosClipboardManager.shared.startObserving(scope: scope) { event in
        switch event.kind {
        case .changed(let typesAdded, let typesRemoved):
            print(typesAdded, typesRemoved)
        case .removed:
            // the named pasteboard itself was removed
            break
        case .changedDetectedOnForeground:
            // not delivered by 2.0.0: use checkForegroundChange
            break
        @unknown default:
            break
        }
    }
} catch let error as ClipboardError {
    // pasteboardUnavailable: the scope could not be resolved; observation was not started
    print(error.errorCode)
} catch {
    // startObserving is declared `throws`, so the catch has to be exhaustive; the library throws only ClipboardError
    print(error.localizedDescription)
}
```

`UIPasteboard.changedNotification` is only posted for changes made by **this app while it is in the foreground**. A change made by another app, or while this app was backgrounded, produces no notification; use `checkForegroundChange` for that case.

The observation of `IosClipboardManager.shared` is the one the C ABI starts and stops too: in an app that uses both, starting it from either side replaces the other's.

#### Stop Observing

Stops the observation; no event is delivered after this call, also one already queued. Does nothing when not observing.

```swift
IosClipboardManager.shared.stopObserving()
```

Call it when the observing screen is torn down, as the sample app does:

```swift
.onDisappear {
    IosClipboardManager.shared.stopObserving()
}
```

#### Check Foreground Change

Compares the pasteboard's `changeCount` against the last value this manager recorded and returns whether it moved. It reads no contents. Call it when the app returns to the foreground to catch the changes that produce no notification.

```swift
let changed = IosClipboardManager.shared.checkForegroundChange(scope: scope)
```

The first call for a scope establishes the baseline and therefore returns `false`. The baseline is also updated by `startObserving` and by receiving a change notification. The `Bool` return value cannot distinguish "resolved and unchanged" from "unresolvable"; use `snapshot` if that difference matters.

---

### Paste Control

`UIPasteControl` is the system paste button. Because the user's tap is itself the consent, it avoids the iOS 16+ permission prompt. The paste control has no C ABI.

#### Make Paste Control

`makePasteControl` returns a single ready-to-place view, a `ClipboardPasteControlContainerView`, whose internal receiver joins the responder chain automatically. Add it to your hierarchy as-is; its `control` property is the `UIPasteControl` itself.

`acceptedTypes` must not be empty (`ClipboardError.invalidRequest`) and every entry must be a valid uniform type identifier (`ClipboardError.invalidTypeIdentifier`).

```swift
let pasteView = try IosClipboardManager.shared.makePasteControl(
    acceptedTypes: ["public.plain-text", "public.url", "public.image"],
    onPaste: { items in
        print(items.count)
    },
    onPartialFailure: { errors in
        // some of the pasted items could not be loaded
        print(errors.map(\.errorCode))
    },
    onPasteFailure: { error in
        // the paste itself failed
        print(error.errorCode)
    }
)
```

`displayMode` defaults to `.iconAndLabel`. Pass `.iconOnly`, `.labelOnly`, or `.arrowAndLabel` to change the button's appearance; the paste behaviour is the same in every mode.

In SwiftUI, wrap it with your own `UIViewRepresentable`, as the sample app does:

```swift
struct ClipboardPasteControlView: UIViewRepresentable {
    let acceptedTypes: [String]
    let onPaste: ([ClipboardLoadedItem]) -> Void
    let onPartialFailure: ([ClipboardError]) -> Void
    let onPasteFailure: (ClipboardError) -> Void
    let onCreationFailure: (ClipboardError) -> Void

    func makeUIView(context: Context) -> UIView {
        do {
            let container = try IosClipboardManager.shared.makePasteControl(
                acceptedTypes: acceptedTypes,
                onPaste: onPaste,
                onPartialFailure: onPartialFailure,
                onPasteFailure: onPasteFailure
            )
            return container
        } catch let error as ClipboardError {
            // Reporting synchronously inside makeUIView triggers "Modifying state during view
            // update", so defer it to the next main-actor turn.
            Task { @MainActor in onCreationFailure(error) }
            return UIView()
        } catch {
            Task { @MainActor in onCreationFailure(.unknown(ClipboardFailureDetail(systemError: error))) }
            return UIView()
        }
    }

    func updateUIView(_ uiView: UIView, context: Context) {}
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_PasteControl.png" alt="Example_IosClipboardManager_PasteControl" width="400" />
</p>

The paste button always targets the system general pasteboard, independently of any `scope` used elsewhere.

Cancelling a pending paste (a new paste arriving, or the view being torn down) does **not** invoke `onPaste` / `onPartialFailure` / `onPasteFailure`. Cancellation is caller-initiated and is never surfaced as a paste result.

`PasteControlFactory.makeComponents` is available for advanced cases where the button and its receiver must be placed independently; in that case **you** are responsible for retaining and placing the receiver.

---

### Clear

Removes every item from the scope. The pasteboard itself remains.

```swift
Task {
    try await IosClipboardManager.shared.clear(scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_Clear.png" alt="Example_IosClipboardManager_Clear" width="400" />
</p>

---

### Error Handling

The `async throws` form throws `ClipboardError`. The callback form reports the same failure as `errorCode` / `errorMessage`; on success both are `nil`.

`errorMessage` is a fixed, English, per-case string that **never embeds the input value**, so it is safe to log. `diagnosticDetail` carries a domain and a numeric code, and only for the cases that hold a `ClipboardFailureDetail`.

| `errorCode` | Case | Cause | Error message |
|---|---|---|---|
| `CLIPBOARD_EMPTY_CONTENT` | `emptyContent` | Content carries neither text nor HTML | `"Clipboard content is empty. Please provide text or HTML."` |
| `CLIPBOARD_EMPTY_ITEMS` | `emptyItemList` | `.multipleText([])` or `.multiRepresentation([:])` | `"No items provided for clipboard copy."` |
| `CLIPBOARD_EMPTY_PATTERNS` | `emptyDetectionPatterns` | Detection called with an empty pattern set | `"No detection patterns were specified."` |
| `CLIPBOARD_INVALID_URL` | `invalidURL` | URL is blank, or its scheme is not `http` / `https` / `file` | `"The URL is invalid."` |
| `CLIPBOARD_INVALID_TYPE` | `invalidTypeIdentifier` | Uniform type identifier is syntactically invalid | `"The uniform type identifier is invalid."` |
| `CLIPBOARD_INVALID_NAME` | `invalidPasteboardName` | Pasteboard name is blank or otherwise unusable | `"The pasteboard name is invalid."` |
| `CLIPBOARD_INVALID_COLOR` | `invalidColor` | An RGBA component is not finite or is outside `0.0...1.0` | `"Color components must be finite and within 0.0...1.0."` |
| `CLIPBOARD_INVALID_IMAGE_DATA` | `invalidImageData` | The supplied bytes could not be decoded as an image | `"The provided image data could not be decoded."` |
| `CLIPBOARD_INVALID_EXPIRATION` | `invalidExpirationDate` | `expirationDate` is not in the future | `"expirationDate must be in the future."` |
| `CLIPBOARD_INVALID_REQUEST` | `invalidRequest` | Request is malformed (empty `acceptedTypes`, or a `RequestBox` that another request already uses) | `"The request is invalid."` |
| `CLIPBOARD_CONTENT_TOO_LARGE` | `contentTooLarge` | Payload exceeds the configured size limit (64 MiB by default) | `"The clipboard content exceeds the configured size limit."` |
| `CLIPBOARD_FILE_NOT_FOUND` | `fileNotFound` | `.imageFile(path:)` points at a path that does not exist | `"The requested file was not found."` |
| `CLIPBOARD_IMAGE_LOAD_FAILED` | `imageLoadFailed` | The file exists but is not a decodable image | `"Failed to load the image."` |
| `CLIPBOARD_IMAGE_ENCODE_FAILED` | `imageEncodingFailed` | A pasted image could not be re-encoded as PNG | `"Failed to encode the pasted image."` |
| `CLIPBOARD_UNAVAILABLE` | `pasteboardUnavailable` | The named / unique pasteboard could not be resolved | `"The requested pasteboard is unavailable."` |
| `CLIPBOARD_CANNOT_REMOVE_GENERAL` | `cannotRemoveGeneralPasteboard` | `removePasteboard(.general)` was called | `"The general pasteboard cannot be removed."` |
| `CLIPBOARD_NO_MATCHING_ITEM` | `noMatchingItem` | No item carries the requested type | `"No clipboard item matches the requested type."` |
| `CLIPBOARD_LOAD_FAILED` | `providerLoadFailed` | `NSItemProvider` failed to load the item, or the user denied the paste | `"Failed to load the clipboard item."` |
| `CLIPBOARD_UNEXPECTED_TYPE` | `unexpectedType` | The item could not be converted to the requested type | `"The clipboard item could not be converted to the requested type."` |
| `CLIPBOARD_FILE_COPY_FAILED` | `fileCopyFailed` | Copying the pasted file to a temporary location failed | `"Failed to copy the pasted file."` |
| `CLIPBOARD_CANCELLED` | `cancelled` | The load was cancelled by the caller | `"The clipboard load was cancelled."` |
| `CLIPBOARD_TIMED_OUT` | `timedOut` | The operation exceeded its timeout, including the time the user takes to answer the paste prompt | `"The clipboard operation timed out."` |
| `CLIPBOARD_DETECTION_FAILED` | `detectionFailed` | The data detection system reported a failure, or the user denied the paste in `detectValues` | `"Pattern detection failed."` |
| `CLIPBOARD_UNKNOWN` | `unknown` | An unclassified system error | `"An unknown error occurred."` |

An empty clipboard is **not** one of these errors: `read` returns `numberOfItems == 0` and `readData` returns `nil` as normal cases.

```swift
Task {
    do {
        try await IosClipboardManager.shared.copy(.url("example.com"), scope: scope)
    } catch ClipboardError.invalidURL {
        // no scheme
    } catch let error as ClipboardError {
        print(error.errorCode, error.errorDescription ?? "nil")
    }
}
```

The sample app's Error Cases section triggers `CLIPBOARD_EMPTY_ITEMS`, `CLIPBOARD_FILE_NOT_FOUND`, `CLIPBOARD_INVALID_TYPE`, `CLIPBOARD_INVALID_URL`, `CLIPBOARD_INVALID_COLOR`, `CLIPBOARD_CANNOT_REMOVE_GENERAL`, `CLIPBOARD_UNAVAILABLE` (observing a named pasteboard that does not exist), `CLIPBOARD_EMPTY_PATTERNS` and `CLIPBOARD_INVALID_REQUEST` (a paste control with no accepted types).

---

### Cancel One Load (RequestBox)

`loadItem(_:scope:requestBox:completion:)` is the same load as the callback form, made in the request of a `RequestBox` that you create before the call. `cancelLoad(_:)` cancels that request from any thread, also before the load starts, and never waits for the main thread. The completion comes exactly once, on the main thread, never inside the call.

| Completion | When |
|---|---|
| `(true, item, nil, nil)` | The item was loaded |
| `(false, nil, "CLIPBOARD_CANCELLED", <fixed text>)` | `cancelLoad(_:)` closed the box before the result: during the load, or before the call (then nothing is read). Also `cancelAllLoads()` |
| `(false, nil, "CLIPBOARD_INVALID_REQUEST", <fixed text>)` | Another request already uses the box (a box is used once). That request is not affected, and nothing is read |
| `(false, nil, <errorCode>, <fixed text>)` | The load failed, as in the other forms |

The first of the result and the cancellation closes the box, and only it is reported. A result that arrives after the cancellation is dropped, and a `.file` item dropped so is deleted. A cancellation after the result changes nothing. `box.isClosed` tells whether the request has ended; the completion may still be on its way to the main thread when it becomes `true`.

`cancelLoad(_:)` closes whatever box it is given: pass only the box of a Clipboard load (a box that a Dialog request uses would end that request).

#### Load Text, Then Cancel at Once

```swift
let manager = IosClipboardManager.shared
let box = RequestBox()
manager.loadItem(.text, scope: scope, requestBox: box) { isSuccess, item, errorCode, errorMessage in
    if isSuccess, case .text(let value)? = item {
        print(value.count)
    } else if errorCode == "CLIPBOARD_CANCELLED" {
        // cancelled: a normal outcome
    } else {
        print(errorCode ?? "nil", errorMessage ?? "nil")
    }
}
manager.cancelLoad(box)
// box.isClosed is true here. The completion reports CLIPBOARD_CANCELLED once, later, on the main thread.
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadTextThenCancel.png" alt="Example_IosClipboardManager_LoadTextThenCancel" width="400" />
</p>

From a thread where `shared` cannot be read, keep the box and call the static form:

```swift
IosClipboardManager.cancelLoad(box)
```

#### Load Text with a Box Cancelled Before

A box cancelled before the call stays closed: the load reads nothing and reports `CLIPBOARD_CANCELLED`.

```swift
let box = RequestBox()
manager.cancelLoad(box)
manager.loadItem(.text, scope: scope, requestBox: box) { isSuccess, item, errorCode, errorMessage in
    // isSuccess == false, errorCode == "CLIPBOARD_CANCELLED"
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadTextWithCancelledBox.png" alt="Example_IosClipboardManager_LoadTextWithCancelledBox" width="400" />
</p>

---

### C ABI

- The same clipboard for C, and for any language that can call a C function (C#, Dart, Rust and others). Swift apps call `IosClipboardManager` directly instead. The C ABI calls `IosClipboardManager.shared`, with its default timeouts and limits.
- Every function can be called from any thread and **never waits** for the main thread. The pasteboard is used on the main thread, so every operation is asynchronous (`_async`): the function checks its arguments, queues the request on the main queue and returns. `NTK_CLIPBOARD_ERROR_NONE` means accepted, and the callback then comes **exactly once, on the main thread**. `ntk_clipboard_cancel_load`, `ntk_clipboard_add_change_listener`, `ntk_clipboard_listener_remove`, the readers and the `_free` functions run on the calling thread.
- Called on the main thread, a callback comes after the function returns. Called on another thread, it can come before the function returns, before an output such as the request ID is visible: match results through `user_data`.
- Any other return value means rejected: no callback, and `release` (when not `NULL`) has already been called on your thread. A `NULL` callback is rejected. After an accepted call, `release` is called once on the main thread after the callback; free `user_data` there. A change listener has no single callback: its `release` is called once on the main thread after `ntk_clipboard_listener_remove`, never while the listener is registered, so free its `user_data` there and not when the remove returns.
- Inputs (strings, arrays, structs and the pointers in them) need to be valid only during the call: the library copies what it needs before the function returns.
- A handle that a callback receives (`ntk_clipboard_read_result`, `ntk_clipboard_snapshot`, `ntk_clipboard_loaded_item`, `ntk_clipboard_change`, `ntk_string`, `ntk_bytes`) belongs to the receiver, who frees it with its own `_free`; it is `NULL` unless the error is `NTK_CLIPBOARD_ERROR_NONE`. A pointer read from a handle stays valid until that handle is freed. `_free(NULL)` does nothing.
- Strings are NUL-terminated UTF-8. Invalid UTF-8 in an argument is `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`; in text that comes back, invalid surrogates and U+0000 become U+FFFD. Booleans are `int32_t`. Fill a struct with zeros, set `struct_size`, then set the fields you need: zero is the default of every field, and the reserved fields must stay 0.
- `system_code` in every callback, and `ntk_last_system_code()`, are always 0 on iOS.
- Callbacks run on the main thread: do not block it for long, and do not let an exception (C++, Objective-C, C#) leave a callback.
- The clipboard needs no foreground scene: the functions do not check it. Reading content another app wrote can show the paste prompt as with the Swift API (see [Privacy: prompts and notifications](#privacy-prompts-and-notifications)).
- Not in the C ABI: the paste control, `cancelAllLoads` (cancel each request by its ID), and custom timeouts and limits. The `.changedDetectedOnForeground` event has no C value either, but nothing is lost: the Swift API does not deliver it in 2.0.0 (use `ntk_clipboard_check_foreground_change_async`, as Swift code uses `checkForegroundChange`).

#### Building

Add both xcframeworks to the app target and set both to "Embed & Sign": `IosLibraryCApi.framework` depends on `IosLibrary.framework`, and the two are one pair of the same version. The app does not need Swift code of its own. Any Xcode 26 builds a C-only app; the minimum deployment target is iOS 18.0. Call the functions from the app's process (a UIKit app), not from an app extension.

Include `<IosLibraryCApi/NativeToolkitC/Clipboard.h>`; it includes `Common.h`. The headers are C99, ASCII, and include only `<stddef.h>` and `<stdint.h>`. For a binding generator (ClangSharp, bindgen, ffigen), the same headers are in `dist/1.15.0/ios/include/NativeToolkitC/`. The clipboard has no initialization function. The examples below leave out the `#include` lines.

```c
/* The library and the headers must be the same version. */
uint32_t version = ntk_version();   /* (MAJOR << 16) | (MINOR << 8) | PATCH: 0x020000 for 2.0.0 */
if (version != NTK_VERSION) {
    /* The embedded frameworks are not the ones these headers describe. */
}

/* Always 0 on iOS, as is the system_code of every callback. */
uint32_t system_code = ntk_last_system_code();
(void)system_code;
```

`Common.h` also declares `ntk_string_list`, the list handle that the Windows C ABI returns (`Common.h` is the same on every OS). No iOS function returns one in 2.0.0; code shared across the OSes reads it the same way:

```c
/* Reads and frees a string list (not returned by any iOS function in 2.0.0). */
static void read_string_list(ntk_string_list* list)
{
    size_t count = ntk_string_list_count(list);           /* 0 for NULL */
    for (size_t i = 0; i < count; i++) {
        size_t length = 0;
        const char* text = ntk_string_list_at(list, i, &length);
        (void)text; (void)length;
    }
    ntk_string_list_free(list);                           /* does nothing for NULL */
}
```

#### Pasteboards

`NULL` for a scope is the general pasteboard. A named or unique pasteboard is given by an `ntk_clipboard_scope` whose `name` is required.

```c
static void NTK_CALL on_pasteboard_created(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                           ntk_string* name)
{
    /* On the main thread. name is NULL unless error is NONE. */
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* text = ntk_string_data(name);   /* the name to put in ntk_clipboard_scope */
        size_t length = ntk_string_size(name);      /* in bytes, without the terminator */
        /* Copy it if you need it later: it is valid until ntk_string_free. */
        (void)text; (void)length;
    }
    ntk_string_free(name);                          /* does nothing for NULL */
}

static void NTK_CALL on_pasteboard_removed(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* CANNOT_REMOVE_GENERAL for the general pasteboard. A name that does not exist is removed without error. */
}

static void NTK_CALL release_request(void* user_data)
{
    /* Once: on the main thread after the callback, or on your thread before a rejected call returns.
       Free user_data here. */
}

/* A named pasteboard: created, or opened when it exists. A NULL or empty name is INVALID_PARAMETER. */
ntk_clipboard_error error = ntk_clipboard_create_pasteboard_async(
    NTK_CLIPBOARD_SCOPE_NAMED, "com.jonghyunkim.nativetoolkit.example.sample",
    &on_pasteboard_created, NULL, &release_request);

/* A unique pasteboard: the system makes the name, and the callback receives it. name is not read. */
error = ntk_clipboard_create_pasteboard_async(NTK_CLIPBOARD_SCOPE_UNIQUE, NULL,
                                              &on_pasteboard_created, NULL, &release_request);

/* Later calls name the pasteboard with a scope. */
ntk_clipboard_scope scope;
memset(&scope, 0, sizeof(scope));
scope.struct_size = (uint32_t)sizeof(scope);
scope.kind = NTK_CLIPBOARD_SCOPE_NAMED;   /* or UNIQUE, with the name the callback gave */
scope.name = "com.jonghyunkim.nativetoolkit.example.sample";

/* Removing takes a scope, never NULL. */
error = ntk_clipboard_remove_pasteboard_async(&scope, &on_pasteboard_removed, NULL, &release_request);
```

#### Copying

`ntk_clipboard_write_content` holds one content: `kind` decides which fields are read, and the others are not. The checks of the content itself (the URL scheme, the color range, the file, the type identifier) are the library's and come in the callback.

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* On the main thread. INVALID_URI, INVALID_COLOR, FILE_NOT_FOUND, IMAGE_LOAD_FAILED,
       INVALID_IMAGE_DATA, INVALID_TYPE, EMPTY_CONTENT, CONTENT_TOO_LARGE, UNAVAILABLE come here. */
}

static void reset_content(ntk_clipboard_write_content* content, ntk_clipboard_content_kind kind)
{
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->kind = kind;
}

/* path: a file in the app's bundle or container. NULL or "" is INVALID_PARAMETER. */
static void copy_image_file(const char* path)
{
    ntk_clipboard_write_content content;
    reset_content(&content, NTK_CLIPBOARD_CONTENT_IMAGE_FILE);
    content.path = path;
    (void)ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
}

/* png, png_size: the bytes of a PNG image. */
static void copy_image_data(const uint8_t* png, size_t png_size)
{
    ntk_clipboard_write_content content;
    reset_content(&content, NTK_CLIPBOARD_CONTENT_IMAGE_DATA);
    content.data = png;
    content.data_size = png_size;      /* 0 is EMPTY_CONTENT */
    content.ut_type = "public.png";
    (void)ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
}

/* Plain text into the general pasteboard (scope NULL). An empty string is valid.
   NULL options: local to this device, no expiration. release may be NULL. */
ntk_clipboard_write_content content;
reset_content(&content, NTK_CLIPBOARD_CONTENT_PLAIN_TEXT);
content.text = "Hello from IosLibraryExample";
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* HTML and its plain text, in one item. A blank html is EMPTY_CONTENT; a NULL text is "". */
reset_content(&content, NTK_CLIPBOARD_CONTENT_HTML);
content.text = "plain body";
content.html = "<b>html body</b>";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* A URL: http, https or file; anything else is INVALID_URI. */
reset_content(&content, NTK_CLIPBOARD_CONTENT_URL);
content.url = "https://www.apple.com";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* A color: each component 0.0 to 1.0. alpha is required: a zero-filled struct is transparent. */
reset_content(&content, NTK_CLIPBOARD_CONTENT_COLOR);
content.red = 0.2;
content.green = 0.4;
content.blue = 0.8;
content.alpha = 1.0;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* Bytes under a type of your own. */
const uint8_t custom[2] = {0xCA, 0xFE};
reset_content(&content, NTK_CLIPBOARD_CONTENT_CUSTOM_DATA);
content.data = custom;
content.data_size = sizeof(custom);
content.ut_type = "com.jonghyunkim.nativetoolkit.example.custom";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* Several plain-text items. A count of 0 is EMPTY_ITEMS, returned at once. */
const char* const texts[3] = {"first", "second", "third"};
reset_content(&content, NTK_CLIPBOARD_CONTENT_MULTIPLE_TEXT);
content.texts = texts;
content.text_count = 3;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* One item with several representations. Every element has the same struct_size; the same ut_type
   twice is INVALID_PARAMETER. */
const char* body = "multi representation";
ntk_clipboard_representation representations[2];
memset(representations, 0, sizeof(representations));
representations[0].struct_size = (uint32_t)sizeof(representations[0]);
representations[0].ut_type = "public.plain-text";
representations[0].data = (const uint8_t*)body;
representations[0].data_size = strlen(body);
representations[1] = representations[0];
representations[1].ut_type = "public.utf8-plain-text";
reset_content(&content, NTK_CLIPBOARD_CONTENT_MULTI_REPRESENTATION);
content.representations = representations;
content.representation_count = 2;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
```

#### Copy options, appending and clearing

`ntk_clipboard_copy_options` is the C form of `ClipboardCopyOptions`. `NULL`, or a zero-filled struct, is the default: local to this device, no expiration. Its field is `not_local_only`, so that zero keeps the default.

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* INVALID_EXPIRATION: the expiration is not in the future. */
}

/* now_unix_seconds: the current time, for example from time(NULL). */
static void copy_expiring(const ntk_clipboard_scope* scope, double now_unix_seconds)
{
    ntk_clipboard_write_content content;
    memset(&content, 0, sizeof(content));
    content.struct_size = (uint32_t)sizeof(content);
    content.kind = NTK_CLIPBOARD_CONTENT_PLAIN_TEXT;
    content.text = "expiring body";

    ntk_clipboard_copy_options options;
    memset(&options, 0, sizeof(options));
    options.struct_size = (uint32_t)sizeof(options);
    options.has_expiration = 1;                                 /* expiration_unix_seconds is read */
    options.expiration_unix_seconds = now_unix_seconds + 30.0;  /* not finite: INVALID_PARAMETER */
    (void)ntk_clipboard_copy_async(&content, &options, scope, &on_written, NULL, NULL);
}

ntk_clipboard_write_content content;
memset(&content, 0, sizeof(content));
content.struct_size = (uint32_t)sizeof(content);
content.kind = NTK_CLIPBOARD_CONTENT_PLAIN_TEXT;
content.text = "LOCALONLY-BODY";

/* Allow Handoff to carry the item to the user's other devices. */
ntk_clipboard_copy_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.not_local_only = 1;
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, &options, NULL, &on_written, NULL, NULL);

/* Append: a new item after the existing ones. It takes no options; use copy for sensitive data. */
content.text = "appended item";
error = ntk_clipboard_append_async(&content, NULL, &on_written, NULL, NULL);

/* Remove every item. The pasteboard itself remains. */
error = ntk_clipboard_clear_async(NULL, &on_written, NULL, NULL);
```

#### Reading

**`ntk_clipboard_read_async` and `ntk_clipboard_read_data_async` stop the main thread** while iOS asks the user to allow the paste of content another app wrote, whichever thread you call them from (see [Read](#read)). A denied paste is not a failure: the read gives one item with no types and no text, and the data read gives `NULL`. To avoid the wait, use [`ntk_clipboard_load_item_async`](#loading-and-cancelling). `ntk_clipboard_get_snapshot_async` reads metadata only.

```c
static void NTK_CALL on_read(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                             ntk_clipboard_read_result* result)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                                    /* result is NULL */
    }
    size_t item_count = ntk_clipboard_read_result_item_count(result);   /* 0: empty, not an error */
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_read_result_item_type_count(result, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_read_result_item_type_at(result, item, index, NULL);
            (void)type;
        }
        size_t text_size = 0;
        /* Each is NULL when the item does not hold it. Image bytes are not read: only their type. */
        const char* text = ntk_clipboard_read_result_item_text_at(result, item, &text_size);
        const char* url = ntk_clipboard_read_result_item_url_at(result, item, NULL);
        const char* image_type = ntk_clipboard_read_result_item_image_type_at(result, item, NULL);
        (void)text; (void)url; (void)image_type;
    }
    ntk_clipboard_read_result_free(result);
}

static void NTK_CALL on_read_data(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_bytes* data)
{
    /* data is NULL when no item has the type, and when the user denied the paste. */
    if (error == NTK_CLIPBOARD_ERROR_NONE && data != NULL) {
        const uint8_t* bytes = ntk_bytes_data(data);   /* never NULL for a handle, also for 0 bytes */
        size_t size = ntk_bytes_size(data);
        (void)bytes; (void)size;
    }
    ntk_bytes_free(data);
}

static void NTK_CALL on_snapshot(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                 ntk_clipboard_snapshot* snapshot)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;
    }
    int32_t has_strings = ntk_clipboard_snapshot_has_strings(snapshot);
    int32_t has_urls = ntk_clipboard_snapshot_has_urls(snapshot);
    int32_t has_images = ntk_clipboard_snapshot_has_images(snapshot);
    int32_t has_colors = ntk_clipboard_snapshot_has_colors(snapshot);
    size_t number_of_items = ntk_clipboard_snapshot_number_of_items(snapshot);
    /* The types of the first item. */
    size_t type_count = ntk_clipboard_snapshot_type_count(snapshot);
    const char* first_type = ntk_clipboard_snapshot_type_at(snapshot, 0, NULL);   /* NULL when out of range */
    /* The types of each item. */
    size_t item_type_count = ntk_clipboard_snapshot_item_type_count(snapshot, 0);
    const char* item_type = ntk_clipboard_snapshot_item_type_at(snapshot, 0, 0, NULL);
    if (ntk_clipboard_snapshot_has_matching(snapshot)) {
        size_t count = ntk_clipboard_snapshot_matching_count(snapshot);
        size_t i;
        for (i = 0; i < count; ++i) {
            int64_t matching_item = ntk_clipboard_snapshot_matching_at(snapshot, i);   /* -1 when out of range */
            (void)matching_item;
        }
    }
    (void)has_strings; (void)has_urls; (void)has_images; (void)has_colors; (void)number_of_items;
    (void)type_count; (void)first_type; (void)item_type_count; (void)item_type;
    ntk_clipboard_snapshot_free(snapshot);
}

/* Call where the main thread may wait, for example after the user asked for a paste. */
ntk_clipboard_error error = ntk_clipboard_read_async(NULL, &on_read, NULL, NULL);
error = ntk_clipboard_read_data_async("public.png", NULL, &on_read_data, NULL, NULL);

/* Metadata only. With no types, matching_types may be NULL and has_matching is 0. */
error = ntk_clipboard_get_snapshot_async(NULL, 0, NULL, &on_snapshot, NULL, NULL);
const char* const matching_types[1] = {"public.plain-text"};
error = ntk_clipboard_get_snapshot_async(matching_types, 1, NULL, &on_snapshot, NULL, NULL);
```

#### Loading and cancelling

`ntk_clipboard_load_item_async` does not stop the main thread. Its 15-second timeout includes the time the user takes to answer the paste prompt (`NTK_CLIPBOARD_ERROR_TIMED_OUT`, and a later answer delivers nothing); a denied paste is `NTK_CLIPBOARD_ERROR_LOAD_FAILED`. The request ID it writes cancels the load from any thread with `ntk_clipboard_cancel_load`; the load then ends with `NTK_CLIPBOARD_ERROR_CANCELED`. Cancelled before the load has started, nothing is read; cancelled as it starts, the paste prompt can still appear.

```c
static void NTK_CALL on_loaded(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                               uint32_t system_code, ntk_clipboard_loaded_item* item)
{
    if (error == NTK_CLIPBOARD_ERROR_CANCELED) {
        return;                     /* cancelled: a normal outcome */
    }
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                     /* TIMED_OUT, LOAD_FAILED, NO_MATCHING_ITEM, ...; item is NULL */
    }
    size_t size = 0;
    switch (ntk_clipboard_loaded_item_kind(item)) {
    case NTK_CLIPBOARD_ITEM_TEXT: {
        const char* text = ntk_clipboard_loaded_item_text(item, &size);
        (void)text;
        break;
    }
    case NTK_CLIPBOARD_ITEM_URL: {
        const char* url = ntk_clipboard_loaded_item_url(item, &size);
        (void)url;
        break;
    }
    case NTK_CLIPBOARD_ITEM_IMAGE: {
        const uint8_t* png = ntk_clipboard_loaded_item_image_data(item, &size);
        const char* type = ntk_clipboard_loaded_item_image_type(item, NULL);   /* always "public.png" */
        (void)png; (void)type;
        break;
    }
    case NTK_CLIPBOARD_ITEM_FILE: {
        /* You own the file and its parent directory: delete both when done. _free does not. */
        const char* path = ntk_clipboard_loaded_item_file_path(item, NULL);
        (void)path;
        break;
    }
    default:
        break;                      /* a kind of a later version */
    }
    ntk_clipboard_loaded_item_free(item);
}

uint64_t request_id = 0;
ntk_clipboard_error error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_TEXT, NULL, NULL,
                                                          &on_loaded, NULL, NULL, &request_id);
/* Any thread, any time. An unknown or finished request_id does nothing; it returns NONE. */
error = ntk_clipboard_cancel_load(request_id);

/* A file of one type: ut_type is required for FILE and not read for the other kinds.
   A NULL out_request_id is allowed; the load then cannot be cancelled. */
error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_FILE, "public.data", NULL,
                                      &on_loaded, NULL, NULL, NULL);
error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_IMAGE, NULL, NULL, &on_loaded, NULL, NULL, NULL);
```

#### Detecting

The patterns are a bit set of `NTK_CLIPBOARD_PATTERN_*`. 0 is `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` and an unknown bit is `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`, both returned at once. `ntk_clipboard_detect_values_async` reads the content: the 5-second timeout includes the time to answer the paste prompt, and a denied paste is `NTK_CLIPBOARD_ERROR_DETECTION_FAILED`. Its values come as a UTF-8 JSON object. The form is part of the ABI: every key below is always there, whatever patterns were requested or found, and a later version may add keys but does not change these. A value that was not found is `null` or `[]`, as the last column says.

| Key | Type | Not found |
|---|---|---|
| `detectedPatterns` | Array of strings: the `rawValue`s of `ClipboardDetectionPattern` (`"probableWebURL"`, `"emailAddress"` and so on), in no promised order | `[]` |
| `probableWebURL`, `probableWebSearch` | String | `null` |
| `number` | Number; `null` for a value that is not finite | `null` |
| `links` | Array of strings | `[]` |
| `emailAddresses`, `phoneNumbers` | Array of objects `{"value": string, "label": string or null}` | `[]` |
| `postalAddresses` | Array of objects `{"street", "city", "state", "postalCode", "country"}`, each a string or `null` | `[]` |
| `calendarEvents` | Array of objects: `"startDate"` and `"endDate"` (ISO 8601 in UTC with fractional seconds, such as `"2027-03-03T10:00:00.000Z"`, or `null`), `"startTimeZone"` and `"endTimeZone"` (a time zone identifier or `null`), `"isAllDay"` (`true` or `false`) | `[]` |
| `flightNumbers` | Array of objects `{"airline": string, "flightNumber": string}` | `[]` |
| `moneyAmounts` | Array of objects `{"amount": number, "currency": string}`; `amount` is `null` when it is not finite | `[]` |
| `shipmentTrackingNumbers` | Array of objects `{"carrier": string, "trackingNumber": string}` | `[]` |

As in other returned text, U+0000 in a string becomes U+FFFD.

```c
static void NTK_CALL on_patterns(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                 ntk_clipboard_patterns patterns)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE && (patterns & NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL) != 0) {
        /* The pasteboard probably holds a web URL. */
    }
}

static void NTK_CALL on_values(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                               ntk_string* values_json)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* json = ntk_string_data(values_json);   /* parse it with your JSON library */
        (void)json;
    }
    ntk_string_free(values_json);
}

ntk_clipboard_patterns all = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_SEARCH |
                             NTK_CLIPBOARD_PATTERN_NUMBER | NTK_CLIPBOARD_PATTERN_LINK |
                             NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS | NTK_CLIPBOARD_PATTERN_PHONE_NUMBER |
                             NTK_CLIPBOARD_PATTERN_POSTAL_ADDRESS | NTK_CLIPBOARD_PATTERN_CALENDAR_EVENT |
                             NTK_CLIPBOARD_PATTERN_FLIGHT_NUMBER | NTK_CLIPBOARD_PATTERN_MONEY_AMOUNT |
                             NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER;
/* Without reading the content: no paste prompt. */
ntk_clipboard_error error = ntk_clipboard_detect_patterns_async(all, NULL, &on_patterns, NULL, NULL);
error = ntk_clipboard_detect_values_async(all, NULL, &on_values, NULL, NULL);
```

#### Change events

Listening and observing are separate. A listener alone does not start observation, and removing it does not stop observation: start and stop it with their own functions. Only one pasteboard is observed at a time, and a start replaces the previous one; when it fails with `NTK_CLIPBOARD_ERROR_UNAVAILABLE`, the previous one has already stopped. `ntk_clipboard_stop_observing_async` stops observation for everyone in the process, also when another component (or Swift code using `IosClipboardManager.shared`) started it. Events are not kept for a listener that registers later.

As with the Swift API, iOS reports only changes this app makes while it is in the foreground. `ntk_clipboard_check_foreground_change_async` compares the change count with the last check (it does not look at the foreground itself); the first check of a pasteboard gives 0, and so does a pasteboard that cannot be resolved.

```c
static void NTK_CALL on_clipboard_changed(void* user_data, ntk_clipboard_change* change)
{
    /* On the main thread. You own change. */
    if (ntk_clipboard_change_kind(change) == NTK_CLIPBOARD_CHANGE_CHANGED) {
        size_t added = ntk_clipboard_change_types_added_count(change);
        size_t removed = ntk_clipboard_change_types_removed_count(change);
        size_t i;
        for (i = 0; i < added; ++i) {
            const char* type = ntk_clipboard_change_types_added_at(change, i, NULL);
            (void)type;
        }
        for (i = 0; i < removed; ++i) {
            const char* type = ntk_clipboard_change_types_removed_at(change, i, NULL);
            (void)type;
        }
    } else if (ntk_clipboard_change_kind(change) == NTK_CLIPBOARD_CHANGE_REMOVED) {
        /* The observed named pasteboard was removed. */
    }
    ntk_clipboard_scope_kind scope_kind = ntk_clipboard_change_scope_kind(change);
    const char* scope_name = ntk_clipboard_change_scope_name(change, NULL);   /* NULL for the general pasteboard */
    (void)scope_kind; (void)scope_name;
    ntk_clipboard_change_free(change);
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* Once: on the main thread after the listener is removed, or on your thread when adding it fails.
       Free user_data here. */
}

static void NTK_CALL on_observing(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* Start: UNAVAILABLE when the scope cannot be resolved. Stop: always NONE. */
}

static void NTK_CALL on_foreground_change(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                          int32_t changed)
{
    /* changed is nonzero when the pasteboard changed since the last check. */
}

void* state = NULL;   /* your own state, handed back as user_data */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener(&on_clipboard_changed, state,
                                                              &release_listener_state, &listener);
error = ntk_clipboard_start_observing_async(NULL, &on_observing, NULL, NULL);

/* When the app returns to the foreground. */
error = ntk_clipboard_check_foreground_change_async(NULL, &on_foreground_change, NULL, NULL);

/* Later. The handle is invalid after remove; NULL does nothing. Removed on the main thread, the listener
   gets no further events; removed from another thread, an event can still come until release runs. */
ntk_clipboard_listener_remove(listener);
listener = NULL;
error = ntk_clipboard_stop_observing_async(&on_observing, NULL, NULL);
```

#### Error values

`ntk_clipboard_error` is the return value of every function above except the readers, the `_free` functions and `ntk_clipboard_listener_remove`, and the `error` of every callback. A value can come from either place: the return value says whether the call was accepted, and the callback says how the accepted operation ended. Write a `default` branch: the values can grow.

| Value | Name | Where | When | Swift `errorCode` |
|---|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | Both | Accepted / succeeded | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | Return | A `NULL` callback or required argument, invalid UTF-8, a `struct_size` below the 2.0.0 size or above 4096, a nonzero reserved field, a kind or pattern bit out of range, a `NULL` or empty pasteboard name or image path, the same `ut_type` twice in the representations, an expiration that is not finite, `GENERAL` to create, a `NULL` scope to remove, a `NULL` `out_listener` | `CLIPBOARD_INVALID_REQUEST` cannot come from C |
| 2 | `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED` | - | Not returned on iOS | - |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | Return | A nonzero value in the part of a struct this version does not know | - |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | Callback | An unclassified failure | `CLIPBOARD_UNKNOWN` |
| 5 | `NTK_CLIPBOARD_ERROR_OUT_OF_MEMORY` | - | Not returned on iOS | - |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | Callback | A blank `html`, or 0 bytes of image data, custom data or a representation | `CLIPBOARD_EMPTY_CONTENT` |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | Return | A `text_count` or `representation_count` of 0 | `CLIPBOARD_EMPTY_ITEMS` |
| 8 | `NTK_CLIPBOARD_ERROR_INVALID_URI` | Callback | A blank URL, or a scheme other than `http`, `https` and `file` | `CLIPBOARD_INVALID_URL` |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | Callback | The named or unique pasteboard cannot be resolved | `CLIPBOARD_UNAVAILABLE` |
| 12 | `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` | Return | `patterns` is 0 | `CLIPBOARD_EMPTY_PATTERNS` |
| 13 | `NTK_CLIPBOARD_ERROR_INVALID_TYPE` | Callback | A uniform type identifier that is not valid | `CLIPBOARD_INVALID_TYPE` |
| 14 | `NTK_CLIPBOARD_ERROR_INVALID_NAME` | Callback | A pasteboard name that is blank or otherwise unusable | `CLIPBOARD_INVALID_NAME` |
| 15 | `NTK_CLIPBOARD_ERROR_INVALID_COLOR` | Callback | A color component outside 0.0 to 1.0, or not finite | `CLIPBOARD_INVALID_COLOR` |
| 16 | `NTK_CLIPBOARD_ERROR_INVALID_IMAGE_DATA` | Callback | Image data that cannot be decoded | `CLIPBOARD_INVALID_IMAGE_DATA` |
| 17 | `NTK_CLIPBOARD_ERROR_INVALID_EXPIRATION` | Callback | An expiration that is not in the future | `CLIPBOARD_INVALID_EXPIRATION` |
| 18 | `NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE` | Callback | More than 64 MiB | `CLIPBOARD_CONTENT_TOO_LARGE` |
| 19 | `NTK_CLIPBOARD_ERROR_FILE_NOT_FOUND` | Callback | The image file does not exist | `CLIPBOARD_FILE_NOT_FOUND` |
| 20 | `NTK_CLIPBOARD_ERROR_IMAGE_LOAD_FAILED` | Callback | The image file cannot be read as an image | `CLIPBOARD_IMAGE_LOAD_FAILED` |
| 21 | `NTK_CLIPBOARD_ERROR_IMAGE_ENCODE_FAILED` | Callback | A loaded image could not be re-encoded as PNG | `CLIPBOARD_IMAGE_ENCODE_FAILED` |
| 22 | `NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL` | Callback | The general pasteboard was given to remove | `CLIPBOARD_CANNOT_REMOVE_GENERAL` |
| 23 | `NTK_CLIPBOARD_ERROR_NO_MATCHING_ITEM` | Callback | No item has the requested kind or type (also `FILE` with an empty `ut_type`) | `CLIPBOARD_NO_MATCHING_ITEM` |
| 24 | `NTK_CLIPBOARD_ERROR_LOAD_FAILED` | Callback | The load failed, also when the user denied the paste | `CLIPBOARD_LOAD_FAILED` |
| 25 | `NTK_CLIPBOARD_ERROR_UNEXPECTED_TYPE` | Callback | The item could not be converted to the requested kind | `CLIPBOARD_UNEXPECTED_TYPE` |
| 26 | `NTK_CLIPBOARD_ERROR_FILE_COPY_FAILED` | Callback | The loaded file could not be copied to a temporary location | `CLIPBOARD_FILE_COPY_FAILED` |
| 27 | `NTK_CLIPBOARD_ERROR_CANCELED` | Callback | `ntk_clipboard_cancel_load` | `CLIPBOARD_CANCELLED` (the C name has one L) |
| 28 | `NTK_CLIPBOARD_ERROR_TIMED_OUT` | Callback | Detection (5 seconds) or a load (15 seconds) took too long, including the time to answer the paste prompt | `CLIPBOARD_TIMED_OUT` |
| 29 | `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` | Callback | Detection failed, also when the user denied the paste in `ntk_clipboard_detect_values_async` | `CLIPBOARD_DETECTION_FAILED` |

10 and 11 are not used on iOS (Android's `READ_NOT_ALLOWED` and `SECURITY`). The values with the same name have the same number on Android.

| Swift API | C ABI |
|---|---|
| `IosClipboardManager.shared` | None: the functions are global and use `shared` |
| `PasteboardScope` | `ntk_clipboard_scope` (`NULL` is `.general`) |
| `createPasteboard` / `removePasteboard` | `ntk_clipboard_create_pasteboard_async` (the name comes as an `ntk_string`) / `ntk_clipboard_remove_pasteboard_async` |
| `copy` / `append` / `clear` | `ntk_clipboard_copy_async` / `_append_async` / `_clear_async` |
| `ClipboardContent` | `ntk_clipboard_write_content` (`kind` and its fields) and `ntk_clipboard_representation` |
| `ClipboardCopyOptions` | `ntk_clipboard_copy_options` (`not_local_only`, `has_expiration`, `expiration_unix_seconds`) |
| `read` and `ClipboardReadResult` | `ntk_clipboard_read_async` and `ntk_clipboard_read_result_item_count` / `_item_type_count` / `_item_type_at` / `_item_text_at` / `_item_url_at` / `_item_image_type_at` / `_free` |
| `readData` | `ntk_clipboard_read_data_async` and `ntk_bytes_data` / `ntk_bytes_size` / `ntk_bytes_free` |
| `snapshot` and `ClipboardSnapshot` | `ntk_clipboard_get_snapshot_async` and `ntk_clipboard_snapshot_*` (`typeIdentifiers`: `_type_count` / `_type_at`; `allTypeIdentifiers`: `_item_type_count` / `_item_type_at`; `matchingItemIndexes`: `_has_matching` / `_matching_count` / `_matching_at`) |
| `loadItem(_:scope:requestBox:completion:)` / `cancelLoad(_:)` | `ntk_clipboard_load_item_async` (the request ID) / `ntk_clipboard_cancel_load` |
| `ClipboardLoadedItem` | `ntk_clipboard_loaded_item_kind` / `_text` / `_url` / `_image_data` / `_image_type` / `_file_path` / `_free` |
| `cancelAllLoads` | None: cancel each request |
| `detectPatterns` | `ntk_clipboard_detect_patterns_async` with the `NTK_CLIPBOARD_PATTERN_*` bits |
| `detectValues` and `ClipboardDetectedValues` | `ntk_clipboard_detect_values_async` and a JSON object |
| `startObserving` / `stopObserving` | `ntk_clipboard_start_observing_async` / `_stop_observing_async` |
| `onEvent` and `ClipboardChangeEvent` | `ntk_clipboard_add_change_listener` / `ntk_clipboard_listener_remove` and `ntk_clipboard_change_kind` / `_scope_kind` / `_scope_name` / `_types_added_count` / `_types_added_at` / `_types_removed_count` / `_types_removed_at` / `_free` |
| `checkForegroundChange` | `ntk_clipboard_check_foreground_change_async` |
| `makePasteControl`, `PasteControlFactory` | None |
| `init(timeouts:limits:)` | None: the defaults of `shared` |
| `ClipboardError.errorCode` | The `ntk_clipboard_error` (table above) |

---

## macOS

The system pasteboard (`NSPasteboard`), on macOS 15.0 or later. The macOS library offers it through two public APIs over one implementation, and the sample app uses the Swift API.

| API | Names | Module / header | XCFramework |
|---|---|---|---|
| Swift API | `MacClipboardManager` | `import MacLibrary` | `mac-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_clipboard_*` | `<MacLibraryCApi/NativeToolkitC/Clipboard.h>` | `mac-native-toolkit-capi-2.0.0.xcframework`, together with `mac-native-toolkit-2.0.0.xcframework` |

- Minimum deployment target: macOS 15.0
- Xcode: 26.3 or later to build against the Swift API
- Scope: copy and append, read and snapshot, named and unique pasteboards, pattern detection (macOS 15.4 and later) that a `RequestBox` cancels from any thread, change observation with several receivers, and a ready-to-place paste button (Swift API only).
- What changes for the other features and for the app as a whole: [Migrating the macOS library to 2.0.0](index.md#migrating-the-macos-library-to-200)

### Changes from 1.x

The module name stays `MacLibrary`, and the clipboard operations of 1.x keep their names and arguments. What changes:

| 1.x | 2.0.0 |
|---|---|
| The library XCFramework of version 1.3.0 | `mac-native-toolkit-2.0.0.xcframework`, built in the Swift 6 language mode |
| `ClipboardCallbackResult`, `ClipboardVoidCallback`, `onEvent` of `startObserving` and `onPaste` of `makePasteButton` | The same, and `@Sendable`. In the Swift 6 language mode, a closure that captures a value that is not `Sendable` no longer compiles |
| `ClipboardLog` and `Log` | Removed. The library logs through `os.Logger` |
| The Unity bridge, a separate XCFramework | Not shipped. C, C++, Objective-C and other languages use the [C ABI](#c-abi-2) |
| `startObserving(scope:interval:onEvent:)` was the only receiver of changes | It manages one registration of the new `changes` hub; `changes.add` registers more (see [Several receivers (changes)](#several-receivers-changes)) |
| A detection could not be cancelled | `detectPatterns`, `detectValues` and `detectMetadata` take a `RequestBox`, and `cancelLoad(_:)` cancels one from any thread (see [Cancel a detection (RequestBox)](#cancel-a-detection-requestbox)) |

### MacClipboardManager

`MacClipboardManager` is the entry point for the clipboard, and `MacClipboardManager.shared` is the instance for ordinary use. The examples below log through `os.Logger`, as the sample app does.

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "ClipboardSampleView")

let manager = MacClipboardManager.shared
```

<p align="center">
    <img src="images/mac/clipboard/Example_MacClipboardManager_Overview.png" alt="Example_MacClipboardManager_Overview" width="400" />
</p>

The screenshots in this section come from `MacLibraryExample`, whose Clipboard screen groups the operations in the same order as the sections below.

#### Threading

| Members | Thread |
|---|---|
| `shared` and every operation | Main actor. SwiftUI and AppKit code already runs there; from another context, use `await MainActor.run { ... }` |
| `cancelLoad(_:)` | Any thread, and it never waits for the main thread. Read `shared` on the main actor once and keep the reference to call it elsewhere |
| Completions of the callback form | Main actor, exactly once |
| `onEvent` of `startObserving`, the handlers of `changes`, `onPaste` of the paste button | Main actor |
| Releasing the paste button view | Main thread: after that, `onPaste` is not called |

While macOS asks the user whether the app may paste, the main thread keeps running: other completions arrive, and the operation that asked completes when the user has answered.

#### Two calling styles

Every operation that reaches the pasteboard has two forms:

- `async throws` (preferred for Swift callers): returns a typed value and throws `ClipboardError` on failure.
- Callback: `(isSuccess, value?, errorCode, errorMessage?)`, or `(isSuccess, errorCode, errorMessage?)` for `removePasteboard`. The callback runs exactly once on the main actor, also on an early failure; `nil` performs the operation without reporting.

```swift
// async throws (recommended for Swift callers)
Task {
    do {
        let ownership = try await MacClipboardManager.shared.copy(content, scope: scope)
        logger.info("changeCount=\(ownership.changeCount)")
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")
    }
}

// callback (equivalent)
MacClipboardManager.shared.copy(content, scope: scope) { isSuccess, ownership, errorCode, errorMessage in
    logger.info("isSuccess=\(isSuccess), errorCode=\(errorCode)")
}
```

`accessBehavior`, `startObserving`, `stopObserving`, `checkForegroundChange`, `makePasteButton`, `cancelLoad` and the `changes` hub complete at once, so they have a single, synchronous form only.

The examples below use the `async throws` style, as the sample app does. Because SwiftUI `Button` actions are synchronous, each call is wrapped in `Task { ... }`. `scope` is the pasteboard the sample screen has selected (see [Scope](#scope-1)).

#### Content is a dictionary of type identifiers and bytes

`ClipboardContent` holds an ordered list of items, and each item holds a dictionary from a uniform type identifier to its bytes. There is no `.plainText` convenience case: what you write is what the pasteboard carries.

```swift
let content = ClipboardContent(items: [
    ClipboardItemData(representations: [
        "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
    ])
])
```

A type identifier is checked by its form, not by whether the system declares it: `com.mycompany.myformat` can be written and read. The paste button is the exception (see [Paste Control](#paste-control-1)).

#### Defaults

| Setting | Default |
|---|---|
| `scope` | `.general`, the system pasteboard |
| `options` of `copy` | `ClipboardCopyOptions.default`, which is `localOnly: true` |
| `interval` of observation | `MacClipboardManager.defaultObservationInterval` (0.5 seconds). It must be greater than 0 and at most 60 |
| `timeout` of the paste button | 15 seconds |
| Size limits (`ClipboardLimits.default`) | A representation above 10 MiB is logged; above 100 MiB, or a content above 200 MiB in total, fails with 1506. Pass other limits to `MacClipboardManager(limits:)` |

The size limits are provisional: they have not been measured on real hardware.

#### Privacy: what macOS may ask

From macOS 15.4, reading what another app put on the general pasteboard can make macOS ask the user whether to allow the paste. What each operation does:

| Operation | Reads the content | Can ask the user | When the user refuses | Cancellable |
|---|---|---|---|---|
| `detectPatterns` | No | No | - | Yes, with a `RequestBox` |
| `detectMetadata` | No | No | - (it can fail with 1514 without asking; see [Detect Metadata](#detect-metadata)) | Yes, with a `RequestBox` |
| `detectValues` | Yes | Yes | Throws `detectionDenied` (1514) | Yes, with a `RequestBox` |
| `read`, `readData` | Yes | Yes | No error: the pasteboard reads as empty | No |
| `snapshot` | No: it lists the advertised types and fetches no payload | Not measured (macOS may still tell the user about the access) | Not measured | No |
| `accessBehavior` | No | No | - | - |
| `copy`, `append`, `clear` | - | No | - | - |

- Avoiding a content read is not a promise that the user is not told: macOS may tell the user about any read.
- A refused `read` or `readData` cannot be told apart from an empty pasteboard.
- Whether named and unique pasteboards can ask has not been measured.

### Setup

1. Add `mac-native-toolkit-2.0.0.xcframework` to the app target with **Embed & Sign** (the steps are in [Supported platform: macOS](index.md#supported-platform-macos-arm64-x86_64)).
2. Import the library where you use the clipboard:

```swift
import MacLibrary
```

No initialization and no entitlement are required.

### Scope

A scope is `.general`, `.named(String)`, or `.unique(String)`. The general pasteboard always exists. A named or unique pasteboard has to be created, and it is **not released when your app quits**: it lives in the pasteboard server. Release it with `removePasteboard(_:)`, and never place confidential data on a named one.

#### Create Named Pasteboard

`createPasteboard` creates the pasteboard **or fetches it if the name already exists**, so asking twice for the same name returns the same pasteboard with its contents intact.

```swift
Task {
    let scope = try await MacClipboardManager.shared.createPasteboard(.named("nt-sample"))
}
```

#### Create Unique Pasteboard

A unique pasteboard is given a new system name every time, and the scope that `createPasteboard` returns addresses it until you remove it; creating another one does not change the first. The sample app keeps one scope at a time, so it removes the previous pasteboard before creating another. Remove the pasteboards you no longer need.

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(previous)
    let scope = try await MacClipboardManager.shared.createPasteboard(.unique)
}
```

#### Remove Current Pasteboard

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(scope)
}
```

#### Remove General (error 1508)

The general pasteboard and the other standard pasteboards cannot be released.

```swift
Task {
    do {
        try await MacClipboardManager.shared.removePasteboard(.general)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1508
    }
}
```

#### Create Empty Named Pasteboard (error 1505)

An empty name is rejected.

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.createPasteboard(.named(""))
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1505
    }
}
```

### Copy

`copy` takes ownership of the pasteboard, replaces its contents, and returns a `PasteboardOwnership` (the scope and the change count after the write) that `append` needs later.

#### Copy Text

```swift
Task {
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
            ])
        ]),
        scope: scope
    )
    logger.info("changeCount=\(ownership.changeCount)")
}
```

#### Copy URL

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.url": Data("https://www.apple.com".utf8)
            ])
        ]),
        scope: scope
    )
}
```

#### Copy Image

`pngData` holds the bytes of a PNG image; the sample app draws an 8 x 8 swatch.

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.png": pngData])
        ]),
        scope: scope
    )
}
```

#### Copy Multiple Items

Every item reaches the pasteboard. **Which of them a receiving app uses is that app's decision**: TextEdit, for one, pastes all of them.

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("first".utf8)]),
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("second".utf8)]),
        ]),
        scope: scope
    )
}
```

#### Copy Multiple Representations

One item carrying the same content twice, so an app that cannot read one format finds the other.

```swift
Task {
    let text = "Copied from MacLibraryExample."
    let rtf = "{\\rtf1\\ansi \(text)}"
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data(text.utf8),
                "public.rtf": Data(rtf.utf8),
            ])
        ]),
        scope: scope
    )
}
```

#### Copy Partial Paste Content

Two items, one of a type the sample's paste button does not accept. It prepares the pasteboard for [Paste Control](#paste-control-1): the button receives one item, not a partial failure.

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)]),
            ClipboardItemData(representations: ["com.example.unaccepted": Data("opaque".utf8)]),
        ]),
        scope: scope
    )
}
```

#### Copy Empty (error 1501)

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(ClipboardContent(items: []), scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1501
    }
}
```

#### Copy Empty Representations (error 1502)

An item with no representations is rejected.

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(
            ClipboardContent(items: [ClipboardItemData(representations: [:])]),
            scope: scope
        )
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1502
    }
}
```

### Copy Options

`ClipboardCopyOptions(localOnly:)` decides whether the contents are offered to your other devices through Universal Clipboard.

#### localOnly defaults to true

**Nothing you copy is offered to another device unless you ask for it.** `ClipboardCopyOptions.default` is `localOnly: true`, and `copy` uses it when you pass no options. To let the contents travel, pass `localOnly: false`. The sample app's toggle sets the value.

```swift
Task {
    let options = ClipboardCopyOptions(localOnly: false)   // offer to other devices
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
            ])
        ]),
        options: options,
        scope: scope
    )
    logger.info("localOnly=\(options.localOnly), changeCount=\(ownership.changeCount)")
}
```

Measured on 2026-09-03 between macOS 26.3 and iOS 18.7.2 over Handoff: with `localOnly: false` the contents reached the paired device in about a second; with `localOnly: true` they did not arrive, and the other device kept its own clipboard. That is one device pairing, so treat it as evidence for that pairing rather than a guarantee for every device and OS.

### Append

`append` adds items **to the pasteboard the ownership names**. It takes no scope of its own: the ownership carries it.

#### Copy Then Append

```swift
Task {
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)])
        ]),
        scope: scope
    )
    let appended = try await MacClipboardManager.shared.append(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("appended".utf8)])
        ]),
        ownership: ownership
    )
    logger.info("changeCount=\(appended.changeCount)")
}
```

`append` returns an ownership too: pass it to the next `append`, as the sample app's AppendWithLastOwnership button does.

#### Append keeps the privacy of what it appends to

`append` takes no options. Appending to a `localOnly: true` copy does not republish the pasteboard: neither the original contents nor the appended item reach another device. Measured on 2026-09-03 with the same pairing as above.

#### Append with lost ownership (error 1511)

Ownership is lost as soon as anything else writes to the pasteboard, including your own app and other applications. `append` compares the change count first and throws without writing. The sample app copies twice and appends with the first ownership:

```swift
Task {
    let stale = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("first".utf8)])]),
        scope: scope
    )
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("second".utf8)])]),
        scope: scope
    )
    do {
        _ = try await MacClipboardManager.shared.append(
            ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("late".utf8)])]),
            ownership: stale
        )
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1511
    }
}
```

The error is the same whether your own app or another application took the pasteboard: the library reports that the ownership no longer holds, not who took it. Unlike iOS, `append` never succeeds silently after another app has written.

### Read / Inspect

#### Read

`read` returns every item with all of its representations, and the change count.

```swift
Task {
    let result = try await MacClipboardManager.shared.read(scope: scope)
    for (index, item) in result.items.enumerated() {
        logger.info("item \(index): \(item.totalBytes) bytes, \(item.representations.count) types")
    }
}
```

Two things about what comes back are worth knowing before you write code against it.

**An item carries more representations than the writer asked for.** AppKit adds types it can convert to: copying rich text from TextEdit yields `public.rtf`, `public.utf8-plain-text` and `public.utf16-external-plain-text` together. Match the type you need; do not compare the set of types for equality.

**`totalBytes` is the sum of every representation of the item, not the size of what was copied.** Copying a single text file in Finder measured about 850 KB, because the pasteboard also carries the file's icon as `com.apple.icns`.

#### Read Data for one type

`readData` returns the bytes of a single type from the first item that has it, or `nil` when the pasteboard has no such type. **A missing type is an ordinary result, not an error.**

```swift
Task {
    let data = try await MacClipboardManager.shared.readData(
        utType: "public.utf8-plain-text",
        scope: scope
    )
    logger.info("bytes=\(data?.count ?? -1)")   // -1: no plain text
}
```

A file copied in Finder does carry `public.utf8-plain-text`, and those bytes are generally the file's full path. Treat what you read as content the user may not have meant to hand over: the sample app shows only the size.

#### Snapshot

`snapshot` reports the types of each item and the change count.

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(scope: scope)
    logger.info("items=\(snapshot.itemTypes.count), changeCount=\(snapshot.changeCount)")
}
```

#### Snapshot with a type filter

`matchingItemIndexes` lists the items that have one of the types.

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(
        matchingTypes: ["public.utf8-plain-text"],
        scope: scope
    )
    logger.info("matching=\(snapshot.matchingItemIndexes.count) of \(snapshot.itemTypes.count)")
}
```

#### Snapshot with an empty filter (error 1512)

An empty filter would match nothing, which reads the same as an empty pasteboard at the call site, so it is rejected instead. Pass `nil` (the default) not to filter.

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.snapshot(matchingTypes: [], scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1512
    }
}
```

#### Access Behavior

Synchronous. Reports the user's setting for this app's reads of the general pasteboard: `.default`, `.ask`, `.alwaysAllow` or `.alwaysDeny`, and `.unavailable` below macOS 15.4.

```swift
let behavior = try MacClipboardManager.shared.accessBehavior(scope: scope)
logger.info("behavior=\(behavior.rawValue, privacy: .public)")
```

The value differed between the macOS 15 and macOS 26 machines tested, so do not decide whether a read will ask on this value alone.

### Detect

Detection requires **macOS 15.4 or later**. Below that the operations throw `detectionUnavailable` (1513) without reading anything. The patterns are `ClipboardDetectionPattern` values: `.probableWebURL`, `.probableWebSearch`, `.number`, `.links`, `.phoneNumbers`, `.emailAddresses`, `.postalAddresses`, `.calendarEvents`, `.shipmentTrackingNumbers`, `.flightNumbers` and `.moneyAmounts`.

The sample app first copies `See https://www.apple.com or write to support@example.com.` to the selected pasteboard, so that each detection has a fixed subject.

#### Detect Patterns

Reports which of the patterns the content has, without reading it. The sample app passes a `RequestBox`, so that leaving the screen cancels a detection that is still waiting; the result is the same otherwise.

```swift
let box = RequestBox()
Task {
    let found = try await MacClipboardManager.shared.detectPatterns(
        [.probableWebURL, .links, .emailAddresses],
        scope: scope,
        requestBox: box
    )
    logger.info("found=\(found.map(\.rawValue).sorted().joined(separator: ", "), privacy: .public)")
}
```

#### Detect Values

Returns the matched values (`ClipboardDetectedValues`). **This one reads the content, and macOS may ask the user first**, so call it from a user action. A refusal throws `detectionDenied` (1514).

```swift
Task {
    let values = try await MacClipboardManager.shared.detectValues(
        [.probableWebURL, .links, .emailAddresses],
        scope: scope
    )
    // Counts only: the values are the user's content.
    logger.info("links=\(values.links.count), emails=\(values.emailAddresses.count)")
}
```

#### Detect Metadata

Reports the metadata macOS gives without reading the content (`ClipboardDetectedMetadata`: `metadataTypes` and `contentTypeIdentifier`). **It fails for content it cannot describe, which includes plain text**, without asking the user. The sample app copies plain text first and expects the failure.

```swift
Task {
    do {
        let metadata = try await MacClipboardManager.shared.detectMetadata(scope: scope)
        logger.info("types=\(metadata.metadataTypes.count)")
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // plain text: 1514 or 1515
    }
}
```

The library's measurements on macOS 15 and 26 gave `detectionDenied` (1514) for plain text, and the sample app expects `detectionFailed` (1515). Treat both as "no metadata": "nothing to report" and "could not report" cannot be told apart.

#### Detect with no patterns (error 1503)

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.detectPatterns([], scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1503
    }
}
```

#### Cancel a detection (RequestBox)

Each detection has a `requestBox:` form, in both calling styles. `cancelLoad(_:)` ends the detection of the box: its completion comes at once with `cancelled` (1524), also when the detection has not started, and the system's answer is dropped when it comes. Nothing happens when the detection has already completed. The sample app cancels when its screen goes away:

```swift
// On the main actor: MacClipboardManager.shared is @MainActor, so get the manager there.
let manager = MacClipboardManager.shared

// When the screen goes away. cancelLoad(_:) is nonisolated: any thread.
// pendingDetection: the box of the detection that may still be waiting.
if let box = pendingDetection {
    manager.cancelLoad(box)
}
```

- A box belongs to one request. Passing a box that was already used fails with `invalidConfiguration` (1523).
- Cancelling is how to stop waiting for the user's answer to the paste prompt of `detectValues`. `read`, `readData` and `snapshot` cannot be cancelled.
- `RequestBox` is `Sendable`. Its `isClosed`, readable on any thread, is `true` once the request has ended or was cancelled; the completion may still be on its way to the main thread then.

### Observe

#### Start Observing

Synchronous. `onEvent` runs on the main actor each time the pasteboard changes, with the scope and the new change count. Calling it again replaces the previous observation instead of failing.

```swift
try MacClipboardManager.shared.startObserving(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}
```

Observation pauses while your app is inactive and catches up when it returns: **three changes made while you were in the background arrive as one event**, because a pasteboard keeps no history of what it held. A scope that cannot be resolved throws and leaves the observation that was running.

#### Invalid interval (error 1523)

The interval must be greater than 0 and at most 60 seconds.

```swift
do {
    try MacClipboardManager.shared.startObserving(scope: scope, interval: 0) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1523
}
```

#### Stop Observing

Idempotent and non-throwing. Call it when the screen goes away; the manager is shared and would otherwise keep polling.

```swift
MacClipboardManager.shared.stopObserving()
```

#### Several receivers (changes)

`startObserving` manages one registration of `MacClipboardManager.shared.changes`, a hub that takes as many registrations as needed, each with its own scope and interval. A scope is polled at the shortest interval of its registrations. `stopObserving` removes only the registration of `startObserving`: the others keep receiving, and a change reaches a component that uses both twice.

```swift
let observation = try MacClipboardManager.shared.changes.add(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}

// Later
MacClipboardManager.shared.changes.remove(observation)
```

`add` throws as `startObserving` does (1523 for the interval). Removing an observation that was already removed does nothing.

#### Check Foreground Change

Synchronous. Reports whether the pasteboard changed since this app last looked, and returns `true` on the first call for a scope.

```swift
let changed = try MacClipboardManager.shared.checkForegroundChange(scope: scope)
logger.info("changed=\(changed)")
```

**Use this instead of observation, not alongside it.** Both move the same mark, so while observation is running this returns `false` almost always: the poll has already seen the change and reported it. It compares change counts only; it does not look at whether the app is in the foreground.

### Paste Control

`makePasteButton` returns a system paste button as an `NSView`. It is synchronous: building a view is an immediate factory operation, and the load it starts when pressed reports through `onPaste` once per press, with the items and the failures together. A new press while the previous one is still loading supersedes it: the previous press's result is dropped, and only the new press reports.

```swift
let button = try MacClipboardManager.shared.makePasteButton(
    acceptedTypes: ["public.utf8-plain-text", "public.png"],
    timeout: 5
) { result in
    logger.info("items=\(result.items.count), failures=\(result.failures.count), partial=\(result.isPartial)")
}
```

Host it in SwiftUI with an `NSViewRepresentable`, and build it **once**: each call registers a loader.

```swift
struct PasteButtonHost: NSViewRepresentable {
    let view: NSView

    func makeNSView(context: Context) -> NSView { view }
    func updateNSView(_ nsView: NSView, context: Context) {}
}
```

<p align="center">
    <img src="images/mac/clipboard/Example_MacClipboardManager_PasteControl.png" alt="Example_MacClipboardManager_PasteControl" width="400" />
</p>

What follows from how the system control behaves:

- **`acceptedTypes` is in priority order.** The first type an item can supply is the one loaded, so the same pasteboard always gives the same representation.
- **The button is general scope only.** It pastes from the system pasteboard whatever scope your other calls use.
- **The system hands the loader only what matches `acceptedTypes`.** An item whose type you did not accept never reaches you: pasting the content of [Copy Partial Paste Content](#copy-partial-paste-content) gives one item, not a partial failure.
- **The button stays enabled** whether or not the pasteboard holds a type you accept, unlike the iOS paste control.
- **`timeout` covers the whole load.** An item still loading when it passes is a failure with `pasteLoadTimedOut` (1522); an item that cannot be loaded is `pasteLoadFailed` (1521).
- **Release the view on the main thread.** After that, `onPaste` is not called, and a load in progress is cancelled. If the last reference goes away on another thread while a result is being delivered on the main thread, that one result can still arrive.

#### Invalid type identifier (error 1504)

A type identifier that is not well formed, or that the system does not declare, is rejected when the button is built, not when it is pressed. Unlike `copy`, the button needs a declared type: `com.mycompany.myformat` is rejected here.

```swift
do {
    _ = try MacClipboardManager.shared.makePasteButton(acceptedTypes: ["not a uti"], timeout: 5) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1504
}

do {
    _ = try MacClipboardManager.shared.makePasteButton(acceptedTypes: ["com.mycompany.myformat"], timeout: 5) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1504
}
```

### Clear

`clear` empties the pasteboard and returns **the pasteboard's new change count**, which is what `clearContents()` reports. It is not a count of the items that were removed.

```swift
Task {
    let changeCount = try await MacClipboardManager.shared.clear(scope: scope)
    logger.info("changeCount=\(changeCount)")
}
```

### Error Handling

Every operation throws `ClipboardError`, which carries an `errorCode` and an `errorMessage`, and is a `LocalizedError`. Branch on the case or the code, not on the message.

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(content, scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")
    }
}
```

| Code | Case | When |
|---|---|---|
| 1501 | `emptyContent` | `copy` or `append` with no items |
| 1502 | `emptyRepresentations(itemIndex:)` | An item with no representations |
| 1503 | `emptyDetectionPatterns` | Detection with an empty pattern set |
| 1504 | `invalidTypeIdentifier` | A type identifier that is not well formed; for the paste button, also one the system does not declare |
| 1505 | `invalidPasteboardName` | An empty or unusable pasteboard name |
| 1506 | `contentTooLarge(bytes:limit:)` | The content is above the size limits |
| 1507 | `pasteboardUnavailable(name:)` | The named or unique pasteboard could not be resolved |
| 1508 | `cannotReleaseStandardPasteboard(name:)` | `removePasteboard` on the general or another standard pasteboard |
| 1509 | `writeRejected` | The pasteboard refused the write |
| 1510 | `appendRejected` | The pasteboard refused the append while ownership still held |
| 1511 | `ownershipLost(expected:actual:)` | Something else wrote to the pasteboard since the copy |
| 1512 | `emptyTypeFilter` | `snapshot` with an empty filter |
| 1513 | `detectionUnavailable(minimumOS:)` | Detection below macOS 15.4 |
| 1514 | `detectionDenied` | The system did not let the app read during detection (see below) |
| 1515 | `detectionFailed` | Detection failed for any other reason |
| 1521 | `pasteLoadFailed` | An item could not be loaded after a press of the paste button |
| 1522 | `pasteLoadTimedOut(seconds:)` | The paste load passed its `timeout` |
| 1523 | `invalidConfiguration` | An observation interval outside 0 to 60 seconds, invalid `ClipboardLimits`, or a `RequestBox` used twice |
| 1524 | `cancelled` | A detection cancelled with `cancelLoad(_:)` |
| 1599 | `unknown` | Anything else |

#### About 1514 and 1515

1514 comes when the user refuses the prompt of `detectValues`, and also, without any prompt, when `detectMetadata` cannot describe the content (plain text, for one). **Do not branch on 1514 alone.** Treat 1514 and 1515 the same way, as "the content could not be detected".

#### Error codes you will not see from ordinary use

1506, 1507, 1509 and 1510 describe conditions the API can report but that an application cannot easily produce on purpose. They are listed so that a code you receive can be looked up, not because you need a branch for each.

### C ABI

- The same clipboard for C, and for any language that can call a C function (C#, Dart, Rust and others). Swift apps call `MacClipboardManager` directly instead. The C ABI calls `MacClipboardManager.shared`, with its default limits.
- Every function can be called from any thread and **never waits** for the main thread. The pasteboard is used on the main thread, so every operation is asynchronous (`_async`): the function checks its arguments, queues the request on the main queue and returns. `NTK_CLIPBOARD_ERROR_NONE` means accepted, and the callback then comes **exactly once, on the main thread**. A change listener (`ntk_clipboard_add_change_listener_async`) differs: its `done` comes once and tells whether the registration started, then `callback` gets zero or more change events until the listener is removed, and its `release` comes only after `ntk_clipboard_listener_remove`; keep `user_data` alive until then. `ntk_clipboard_cancel_detection`, `ntk_clipboard_listener_remove`, the readers and the `_free` functions run on the calling thread.
- Called on the main thread, a callback comes after the function returns. Called on another thread, it can come before the function returns, before an output such as the request ID is visible to you: match results through `user_data`.
- Any other return value means rejected: no callback, and `release` (when not `NULL`) has already been called on your thread. A `NULL` callback is rejected. After an accepted call, `release` is called once on the main thread after the callback; free `user_data` there.
- Inputs (strings, arrays, structs and the pointers in them) need to be valid only during the call: the library copies what it needs before the function returns.
- A handle that a callback receives (`ntk_clipboard_read_result`, `ntk_clipboard_snapshot`, `ntk_clipboard_change`, `ntk_string`, `ntk_bytes`) belongs to the receiver, who frees it with its own `_free`; it is `NULL` unless the error is `NTK_CLIPBOARD_ERROR_NONE`. A pointer read from a handle stays valid until that handle is freed. `_free(NULL)` does nothing, and a reader given `NULL` returns `NULL`, 0 or -1.
- Strings are NUL-terminated UTF-8, and text that is not strict UTF-8 is `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`. In text that comes back, U+0000 becomes U+FFFD. Booleans are integers (nonzero is true). Fill a struct with zeros, set `struct_size`, then set the fields you need: zero is the default of every field, and the reserved fields must stay 0. A `struct_size` below the 2.0.0 size or above 4096 is `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`; a nonzero byte beyond the part this version knows is `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED`.
- `system_code` in every callback, and `ntk_last_system_code()`, are always 0 on macOS.
- Callbacks run on the main thread: do not block it for long, and do not let an exception (C++, Objective-C, C#) leave a callback. Enumerations can grow: write a `default` branch.
- Reading the general pasteboard can make macOS ask the user (macOS 15.4 and later), as with the Swift API (see [Privacy: what macOS may ask](#privacy-what-macos-may-ask)). The main thread keeps running while macOS asks. A refused read reads as empty, not as an error; a refused `ntk_clipboard_detect_values_async` is `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED`.
- Not in the C ABI: the paste button, custom limits, and `startObserving`/`stopObserving` (every change listener is a registration of its own, as with `changes.add`). The errors are values without the Swift cases' associated values.

#### Building

Add both xcframeworks to the app target and set both to "Embed & Sign": `MacLibraryCApi.framework` depends on `MacLibrary.framework`, and the two are one pair of the same version. The app does not need Swift code of its own. The minimum deployment target is macOS 15.0. See [Supported platform: macOS](index.md#supported-platform-macos-arm64-x86_64) for the steps and [C ABI](index.md#c-abi-2) for what all features share. Completions come through the main queue, so the app's main thread must run its run loop, as an AppKit app's does.

Include `<MacLibraryCApi/NativeToolkitC/Clipboard.h>`; it includes `Common.h`. To include `<NativeToolkitC/Clipboard.h>` instead, put `dist/1.15.0/mac/include` on the header search path; the same headers are there for a binding generator (ClangSharp, bindgen, ffigen). Objective-C with modules enabled can write `@import MacLibraryCApi;`. The headers are C99, ASCII, and include only `<stddef.h>` and `<stdint.h>`. The clipboard has no initialization function. The examples below leave out the `#include` lines.

```c
/* The library and the headers must be the same version. */
uint32_t version = ntk_version();   /* (MAJOR << 16) | (MINOR << 8) | PATCH: 0x020000 for 2.0.0 */
if (version != NTK_VERSION) {
    /* The embedded frameworks are not the ones these headers describe. */
}

/* Always 0 on macOS, as is the system_code of every callback. */
uint32_t system_code = ntk_last_system_code();
(void)system_code;
```

`Common.h` also declares `ntk_string_list`, the list handle that the Windows C ABI returns (`Common.h` is the same on every OS). No macOS function returns one in 2.0.0; code shared across the OSes reads it the same way:

```c
/* Reads and frees a string list (not returned by any macOS function in 2.0.0). */
static void read_string_list(ntk_string_list* list)
{
    size_t count = ntk_string_list_count(list);           /* 0 for NULL */
    for (size_t i = 0; i < count; i++) {
        size_t length = 0;
        const char* text = ntk_string_list_at(list, i, &length);
        (void)text; (void)length;
    }
    ntk_string_list_free(list);                           /* does nothing for NULL */
}
```

#### Pasteboards

`NULL` for a scope is the general pasteboard, and so is a zero-filled `ntk_clipboard_scope`. A named or unique pasteboard is an `ntk_clipboard_scope` with its kind and its name. `GENERAL` takes no name: a name there is `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`.

`ntk_clipboard_create_pasteboard_async` takes an `ntk_clipboard_create_request`: `NAMED` with a name, or `UNIQUE` with no name (the system makes one). The callback receives the kind and the name to put in the scope of later calls. A `NULL` or empty name is `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` at once (the Swift API reports an empty name as 1505). As in Swift, a named or unique pasteboard outlives the app: remove it when done.

```c
static void NTK_CALL on_pasteboard_created(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                           ntk_clipboard_scope_kind kind, ntk_string* name)
{
    /* On the main thread. name is NULL unless error is NONE. */
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* text = ntk_string_data(name);   /* the name to put in ntk_clipboard_scope */
        size_t length = ntk_string_size(name);      /* in bytes, without the terminator */
        /* Copy it if you need it later: it is valid until ntk_string_free. */
        (void)kind; (void)text; (void)length;
    }
    ntk_string_free(name);                          /* does nothing for NULL */
}

static void NTK_CALL on_pasteboard_removed(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* CANNOT_REMOVE_GENERAL for the general pasteboard. */
}

static void NTK_CALL release_request(void* user_data)
{
    /* Once: on the main thread after the callback, or on your thread before a rejected call returns.
       Free user_data here. */
}

/* A named pasteboard: created, or opened when it exists. */
ntk_clipboard_create_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.kind = NTK_CLIPBOARD_SCOPE_NAMED;
request.name = "nt-sample";
ntk_clipboard_error error = ntk_clipboard_create_pasteboard_async(&request, &on_pasteboard_created, NULL,
                                                                  &release_request);

/* A unique pasteboard: name stays NULL, and the callback receives the name the system made. */
request.kind = NTK_CLIPBOARD_SCOPE_UNIQUE;
request.name = NULL;
error = ntk_clipboard_create_pasteboard_async(&request, &on_pasteboard_created, NULL, &release_request);

/* Later calls name the pasteboard with a scope. */
ntk_clipboard_scope scope;
memset(&scope, 0, sizeof(scope));
scope.struct_size = (uint32_t)sizeof(scope);
scope.kind = NTK_CLIPBOARD_SCOPE_NAMED;   /* or UNIQUE, with the name the callback gave */
scope.name = "nt-sample";

/* Removing takes a scope, never NULL. */
error = ntk_clipboard_remove_pasteboard_async(&scope, &on_pasteboard_removed, NULL, &release_request);

/* The general pasteboard cannot be removed: the callback gets CANNOT_REMOVE_GENERAL. */
ntk_clipboard_scope general;
memset(&general, 0, sizeof(general));
general.struct_size = (uint32_t)sizeof(general);
general.kind = NTK_CLIPBOARD_SCOPE_GENERAL;
error = ntk_clipboard_remove_pasteboard_async(&general, &on_pasteboard_removed, NULL, NULL);
```

#### Copying

`ntk_clipboard_write_content` is the C form of `ClipboardContent`: items (`ntk_clipboard_item`), each with representations (`ntk_clipboard_representation`: a type and its bytes). The elements of one array have the same `struct_size`. 0 items is `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT`, an item with 0 representations `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS`, and the same type twice in one item `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`, all returned at once. Whether a type is well formed and whether the content fits the limits come in the callback.

The callback of a copy receives the pasteboard's change count after the write (-1 on a failure). Keep it to append later.

```c
static void NTK_CALL on_copied(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count)
{
    /* On the main thread. INVALID_TYPE, CONTENT_TOO_LARGE, UNAVAILABLE and WRITE_REJECTED come here. */
}

static void set_representation(ntk_clipboard_representation* representation, const char* type,
                               const uint8_t* data, size_t size)
{
    memset(representation, 0, sizeof(*representation));
    representation->struct_size = (uint32_t)sizeof(*representation);
    representation->type = type;
    representation->data = data;      /* may be NULL when size is 0 */
    representation->size = size;
}

static void set_item(ntk_clipboard_item* item, const ntk_clipboard_representation* representations, size_t count)
{
    memset(item, 0, sizeof(*item));
    item->struct_size = (uint32_t)sizeof(*item);
    item->representations = representations;
    item->representation_count = count;
}

static void set_content(ntk_clipboard_write_content* content, const ntk_clipboard_item* items, size_t count)
{
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->items = items;
    content->item_count = count;
}

/* png, png_size: the bytes of a PNG image. */
static void copy_png(const uint8_t* png, size_t png_size, const ntk_clipboard_scope* scope)
{
    ntk_clipboard_representation representation;
    ntk_clipboard_item item;
    ntk_clipboard_write_content content;
    set_representation(&representation, "public.png", png, png_size);
    set_item(&item, &representation, 1);
    set_content(&content, &item, 1);
    (void)ntk_clipboard_copy_async(&content, NULL, scope, &on_copied, NULL, NULL);
}

/* Text into the general pasteboard (scope NULL). NULL options: local to this Mac. release may be NULL. */
const char* text = "Copied from MacLibraryExample.";
ntk_clipboard_representation representation;
ntk_clipboard_item item;
ntk_clipboard_write_content content;
set_representation(&representation, "public.utf8-plain-text", (const uint8_t*)text, strlen(text));
set_item(&item, &representation, 1);
set_content(&content, &item, 1);
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* A URL is bytes under public.url. */
const char* url = "https://www.apple.com";
set_representation(&representation, "public.url", (const uint8_t*)url, strlen(url));
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* Two items. */
ntk_clipboard_representation first;
ntk_clipboard_representation second;
set_representation(&first, "public.utf8-plain-text", (const uint8_t*)"first", 5);
set_representation(&second, "public.utf8-plain-text", (const uint8_t*)"second", 6);
ntk_clipboard_item items[2];
set_item(&items[0], &first, 1);
set_item(&items[1], &second, 1);
set_content(&content, items, 2);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* One item with two representations of the same text. */
const char* rtf = "{\\rtf1\\ansi Copied from MacLibraryExample.}";
ntk_clipboard_representation both[2];
set_representation(&both[0], "public.utf8-plain-text", (const uint8_t*)text, strlen(text));
set_representation(&both[1], "public.rtf", (const uint8_t*)rtf, strlen(rtf));
set_item(&item, both, 2);
set_content(&content, &item, 1);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* Rejected at once, with no callback: 0 items is EMPTY_CONTENT, an item with 0 representations EMPTY_ITEMS. */
set_content(&content, &item, 0);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);
set_item(&item, both, 0);
set_content(&content, &item, 1);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);
```

#### Copy options, appending and clearing

`ntk_clipboard_write_options` is the C form of `ClipboardCopyOptions`. `NULL`, or a zero-filled struct, is the default: local to this Mac. Its field is `not_local_only`, so that zero keeps the default.

`ntk_clipboard_append_async` takes an `ntk_clipboard_ownership`: the scope given to the copy (`NULL` for the general pasteboard) and the change count its callback received. When anything else wrote to the pasteboard after that copy, the callback gets `NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST` and nothing is written. Append takes no options.

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count)
{
    /* change_count: after a copy or an append, the value for the next append; after a clear, the
       pasteboard's new change count (not a number of removed items). -1 on a failure. */
}

static void set_text(ntk_clipboard_representation* representation, ntk_clipboard_item* item,
                     ntk_clipboard_write_content* content, const char* text)
{
    memset(representation, 0, sizeof(*representation));
    representation->struct_size = (uint32_t)sizeof(*representation);
    representation->type = "public.utf8-plain-text";
    representation->data = (const uint8_t*)text;
    representation->size = strlen(text);
    memset(item, 0, sizeof(*item));
    item->struct_size = (uint32_t)sizeof(*item);
    item->representations = representation;
    item->representation_count = 1;
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->items = item;
    content->item_count = 1;
}

/* Called with the change count the callback of a copy into scope received. */
static void append_text(const ntk_clipboard_scope* scope, int64_t change_count)
{
    ntk_clipboard_representation representation;
    ntk_clipboard_item item;
    ntk_clipboard_write_content content;
    set_text(&representation, &item, &content, "appended");

    ntk_clipboard_ownership ownership;
    memset(&ownership, 0, sizeof(ownership));
    ownership.struct_size = (uint32_t)sizeof(ownership);
    ownership.scope = scope;                  /* NULL: the general pasteboard */
    ownership.change_count = change_count;
    /* OWNERSHIP_LOST in the callback when something else wrote after the copy. */
    (void)ntk_clipboard_append_async(&content, &ownership, &on_written, NULL, NULL);
}

ntk_clipboard_representation representation;
ntk_clipboard_item item;
ntk_clipboard_write_content content;
set_text(&representation, &item, &content, "Copied from MacLibraryExample.");

/* Offer the content to the user's other devices through Universal Clipboard. */
ntk_clipboard_write_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.not_local_only = 1;
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, &options, NULL, &on_written, NULL, NULL);

/* Remove every item. The pasteboard itself remains. */
error = ntk_clipboard_clear_async(NULL, &on_written, NULL, NULL);
```

#### Reading

`ntk_clipboard_read_async` reads every item with all its types and their bytes; `ntk_clipboard_read_data_async` reads the bytes of one type from the first item that has it, and gives `NULL` with `NTK_CLIPBOARD_ERROR_NONE` when no item has it. `ntk_clipboard_get_snapshot_async` gives the types of each item, and which items have a type that conforms to one of the types you pass (`public.text` matches `public.utf8-plain-text`), without fetching any payload. None of them can be cancelled. When the user refuses the paste, the two reads read an empty pasteboard, without an error (see [Privacy: what macOS may ask](#privacy-what-macos-may-ask)).

Type names come as the readers give them: U+0000 in a name the pasteboard holds becomes U+FFFD, and when two names become the same, both are listed. `ntk_clipboard_read_result_data` with a listed name finds the data of the type whose own name it is, or else of the first of them in the sorted order of the names the pasteboard holds. A type whose own name holds U+0000 cannot be read by name with `ntk_clipboard_read_data_async`, because a C string cannot hold it; read it with `ntk_clipboard_read_async`.

```c
static void NTK_CALL on_read(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                             ntk_clipboard_read_result* result)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                                    /* result is NULL */
    }
    int64_t change_count = ntk_clipboard_read_result_change_count(result);
    size_t item_count = ntk_clipboard_read_result_item_count(result);   /* 0: empty, not an error */
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_read_result_item_type_count(result, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_read_result_item_type_at(result, item, index, NULL);
            size_t size = 0;
            const uint8_t* data = ntk_clipboard_read_result_data(result, item, type, &size);
            (void)data;
        }
    }
    (void)change_count;
    ntk_clipboard_read_result_free(result);
}

static void NTK_CALL on_read_data(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_bytes* data)
{
    /* data is NULL when no item has the type. */
    if (error == NTK_CLIPBOARD_ERROR_NONE && data != NULL) {
        const uint8_t* bytes = ntk_bytes_data(data);   /* never NULL for a handle, also for 0 bytes */
        size_t size = ntk_bytes_size(data);
        (void)bytes; (void)size;
    }
    ntk_bytes_free(data);
}

static void NTK_CALL on_snapshot(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                 ntk_clipboard_snapshot* snapshot)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;
    }
    int64_t change_count = ntk_clipboard_snapshot_change_count(snapshot);
    size_t item_count = ntk_clipboard_snapshot_item_count(snapshot);
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_snapshot_item_type_count(snapshot, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_snapshot_item_type_at(snapshot, item, index, NULL);
            (void)type;
        }
    }
    /* Without a type filter every item matches: the count is the number of items. */
    size_t matching_count = ntk_clipboard_snapshot_matching_count(snapshot);
    size_t i;
    for (i = 0; i < matching_count; ++i) {
        int64_t matching_item = ntk_clipboard_snapshot_matching_at(snapshot, i);   /* -1 when out of range */
        (void)matching_item;
    }
    (void)change_count;
    ntk_clipboard_snapshot_free(snapshot);
}

static void NTK_CALL on_access_behavior(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                        ntk_clipboard_access_behavior behavior)
{
    switch (behavior) {
    case NTK_CLIPBOARD_ACCESS_DEFAULT:
    case NTK_CLIPBOARD_ACCESS_ASK:
    case NTK_CLIPBOARD_ACCESS_ALWAYS_ALLOW:
    case NTK_CLIPBOARD_ACCESS_ALWAYS_DENY:
        break;
    case NTK_CLIPBOARD_ACCESS_UNAVAILABLE:   /* below macOS 15.4 */
        break;
    default:
        break;                               /* a value of a later version */
    }
}

ntk_clipboard_error error = ntk_clipboard_read_async(NULL, &on_read, NULL, NULL);
error = ntk_clipboard_read_data_async("public.utf8-plain-text", NULL, &on_read_data, NULL, NULL);

/* Without types: NULL and 0. A non-NULL array with a count of 0 is INVALID_PARAMETER. */
error = ntk_clipboard_get_snapshot_async(NULL, 0, NULL, &on_snapshot, NULL, NULL);
const char* const matching_types[1] = {"public.utf8-plain-text"};
error = ntk_clipboard_get_snapshot_async(matching_types, 1, NULL, &on_snapshot, NULL, NULL);

/* The user's setting for reads of the general pasteboard. Do not decide on it alone. */
error = ntk_clipboard_get_access_behavior_async(NULL, &on_access_behavior, NULL, NULL);
```

#### Detecting

The patterns are a bit set of `NTK_CLIPBOARD_PATTERN_*`; the names and bits are those of iOS. 0 is `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` and an unknown bit is `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`, both returned at once. Below macOS 15.4 the callback gets `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED`.

Each detection function writes a request ID to `out_request_id` (which may be `NULL`) before it returns. `ntk_clipboard_cancel_detection` with that ID, from any thread, makes the callback come at once with `NTK_CLIPBOARD_ERROR_CANCELED`, and the system's answer is dropped when it comes. An unknown ID, or one whose callback has come, returns `NTK_CLIPBOARD_ERROR_NONE` and does nothing.

`ntk_clipboard_detect_values_async` reads the content, and macOS may ask the user first: a refusal is `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED`. `ntk_clipboard_detect_metadata_async` does not read the content and does not ask, but it fails for content it cannot describe, such as plain text (`READ_NOT_ALLOWED` or `DETECTION_FAILED`; treat both as "no metadata").

The values come as a UTF-8 JSON object, the same as the 1.x Unity bridge gave. The form is part of the ABI: every key below is always there, with sorted keys, whatever patterns were requested or found; a later version may add keys but does not change these. Every object in an array also has `matchedString`, the text that matched. As in other returned text, U+0000 in a string becomes U+FFFD.

| Key | Type | Not found |
|---|---|---|
| `patterns` | Array of strings: the `rawValue`s of `ClipboardDetectionPattern` (`"links"`, `"emailAddresses"` and so on), sorted | `[]` |
| `probableWebURL`, `probableWebSearch` | String | `null` |
| `number` | Number; `null` for a value that is not finite | `null` |
| `links` | Array of objects `{"matchedString", "url"}` | `[]` |
| `phoneNumbers` | Array of objects `{"label", "matchedString", "phoneNumber"}`; `label` is a string or `null` | `[]` |
| `emailAddresses` | Array of objects `{"emailAddress", "label", "matchedString"}`; `label` is a string or `null` | `[]` |
| `postalAddresses` | Array of objects `{"city", "country", "matchedString", "postalCode", "state", "street"}`, each but `matchedString` a string or `null` | `[]` |
| `calendarEvents` | Array of objects: `"startDate"` and `"endDate"` (ISO 8601 in UTC, such as `"2027-03-03T10:00:00Z"`, or `null`), `"startTimeZoneIdentifier"` and `"endTimeZoneIdentifier"` (a time zone identifier or `null`), `"isAllDay"` (`true` or `false`), `"matchedString"` | `[]` |
| `flightNumbers` | Array of objects `{"airline", "flightNumber", "matchedString"}` | `[]` |
| `moneyAmounts` | Array of objects `{"amount", "currencyCode", "matchedString"}`; `amount` is a number, or `null` when it is not finite | `[]` |
| `shipmentTrackingNumbers` | Array of objects `{"carrier", "matchedString", "trackingNumber"}` | `[]` |

```c
static void NTK_CALL on_patterns(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                                 uint32_t system_code, ntk_clipboard_patterns patterns)
{
    if (error == NTK_CLIPBOARD_ERROR_CANCELED) {
        return;                     /* ntk_clipboard_cancel_detection: a normal outcome */
    }
    if (error == NTK_CLIPBOARD_ERROR_NONE && (patterns & NTK_CLIPBOARD_PATTERN_LINK) != 0) {
        /* The pasteboard holds a link. */
    }
}

static void NTK_CALL on_values(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                               uint32_t system_code, ntk_string* values_json)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* json = ntk_string_data(values_json);   /* parse it with your JSON library */
        (void)json;
    } else if (error == NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED) {
        /* The user refused the paste. */
    }
    ntk_string_free(values_json);
}

static void NTK_CALL on_metadata(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                                 uint32_t system_code, ntk_clipboard_metadata_types types, ntk_string* content_type)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE && (types & NTK_CLIPBOARD_METADATA_CONTENT_TYPE) != 0) {
        const char* type = ntk_string_data(content_type);   /* a uniform type identifier */
        (void)type;
    }
    /* READ_NOT_ALLOWED or DETECTION_FAILED for plain text: no metadata. */
    ntk_string_free(content_type);                          /* NULL without CONTENT_TYPE */
}

ntk_clipboard_patterns patterns = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_LINK |
                                  NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS;
ntk_clipboard_patterns all = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_SEARCH |
                             NTK_CLIPBOARD_PATTERN_NUMBER | NTK_CLIPBOARD_PATTERN_LINK |
                             NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS | NTK_CLIPBOARD_PATTERN_PHONE_NUMBER |
                             NTK_CLIPBOARD_PATTERN_POSTAL_ADDRESS | NTK_CLIPBOARD_PATTERN_CALENDAR_EVENT |
                             NTK_CLIPBOARD_PATTERN_FLIGHT_NUMBER | NTK_CLIPBOARD_PATTERN_MONEY_AMOUNT |
                             NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER;

/* Without reading the content: no prompt. */
uint64_t request_id = 0;
ntk_clipboard_error error = ntk_clipboard_detect_patterns_async(patterns, NULL, &on_patterns, NULL, NULL,
                                                                &request_id);

/* Reads the content: macOS may ask the user. Cancel to stop waiting for the answer. */
uint64_t values_request = 0;
error = ntk_clipboard_detect_values_async(all, NULL, &on_values, NULL, NULL, &values_request);
/* Any thread, any time. */
error = ntk_clipboard_cancel_detection(values_request);

/* NULL out_request_id: the detection cannot be cancelled. */
error = ntk_clipboard_detect_metadata_async(NULL, &on_metadata, NULL, NULL, NULL);
```

#### Change events

`ntk_clipboard_add_change_listener_async` starts watching one pasteboard and is the C form of `changes.add`: every listener is a registration of its own, with its scope and interval, and a scope is polled at the shortest interval of its listeners. An interval of 0 is the default (0.5 seconds); a negative value, NaN or a value above 60 is `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`. As with the Swift API, polling pauses while the app is inactive, and changes made meanwhile arrive as one event when it returns.

An accepted call writes the listener to `out_listener` and later calls `done` once on the main thread, before the first event:

| `done` gets | Then |
|---|---|
| `NTK_CLIPBOARD_ERROR_NONE` | Events come until you remove the listener. `release` comes after the removal |
| An error, such as `NTK_CLIPBOARD_ERROR_UNAVAILABLE` (the scope cannot be resolved) | No events. `release` comes after `done` |
| `NTK_CLIPBOARD_ERROR_CANCELED` (removed before watching started) | No events. `release` comes after `done` |

Call `ntk_clipboard_listener_remove` once for every non-`NULL` `out_listener`, also after `done` reported a failure. Removed on the main thread, the listener gets no further events; removed from another thread, an event can still come until `release` runs, so free `user_data` in `release`.

`ntk_clipboard_check_foreground_change_async` compares the change count with the last check of the same scope, its own or a change listener's (it does not look at the foreground). **The first check of a scope gives 1 on macOS** (iOS gives 0). Use it instead of a listener, not alongside one.

```c
static void NTK_CALL on_clipboard_changed(void* user_data, ntk_clipboard_change* change)
{
    /* On the main thread. You own change. */
    ntk_clipboard_scope_kind kind = ntk_clipboard_change_scope_kind(change);   /* -1 for NULL */
    const char* name = ntk_clipboard_change_scope_name(change, NULL);           /* NULL for the general pasteboard */
    int64_t change_count = ntk_clipboard_change_count(change);
    (void)kind; (void)name; (void)change_count;
    ntk_clipboard_change_free(change);
}

static void NTK_CALL on_listening(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* Once, before the first event: NONE when watching started. */
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* Once, on the main thread, or on your thread when the call was rejected. Free user_data here. */
}

static void NTK_CALL on_foreground_change(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                          int32_t changed)
{
    /* changed is 1 when the change count differs from the last check (and on the first check). */
}

void* state = NULL;   /* your own state, handed back as user_data */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener_async(NULL, 0.0, &on_clipboard_changed,
                                                                    &on_listening, state,
                                                                    &release_listener_state, &listener);

/* Later, once for the listener the call wrote. NULL does nothing; the handle is invalid after this. */
ntk_clipboard_listener_remove(listener);
listener = NULL;

/* Without a listener: when the app returns to the foreground. */
error = ntk_clipboard_check_foreground_change_async(NULL, &on_foreground_change, NULL, NULL);
```

#### Error values

`ntk_clipboard_error` is the return value of every function above except the readers, the `_free` functions and `ntk_clipboard_listener_remove`, and the `error` of every callback. The return value says whether the call was accepted, and the callback says how the accepted operation ended. Write a `default` branch: the values can grow.

| Value | Name | Where | When | Swift `errorCode` |
|---|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | Both | Accepted / succeeded | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | Return | A `NULL` callback or required argument, invalid UTF-8, a `struct_size` below the 2.0.0 size or above 4096, a nonzero reserved field, a scope kind or pattern bit out of range, a name with `GENERAL`, a `NULL` or empty name with `NAMED` or `UNIQUE` (a name with `UNIQUE` to create), the same type twice in an item, a non-`NULL` type array with a count of 0, an interval below 0, above 60 or NaN | 1512, 1523 (checked here first) |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | Both | Return: a nonzero byte in the part of a struct this version does not know. Callback: detection below macOS 15.4 | 1513 |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | Callback | An unclassified failure | 1599 |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | Return | `item_count` is 0 | 1501 |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | Return | An item's `representation_count` is 0 | 1502 |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | Callback | The named or unique pasteboard cannot be resolved | 1507 |
| 10 | `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` | Callback | The user refused the paste in `ntk_clipboard_detect_values_async`; `ntk_clipboard_detect_metadata_async` for content it cannot describe | 1514 |
| 12 | `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` | Return | `patterns` is 0 | 1503 |
| 13 | `NTK_CLIPBOARD_ERROR_INVALID_TYPE` | Callback | A type identifier that is not well formed | 1504 |
| 14 | `NTK_CLIPBOARD_ERROR_INVALID_NAME` | Callback | A pasteboard name the library cannot use | 1505 |
| 18 | `NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE` | Callback | A representation above 100 MiB, or a content above 200 MiB | 1506 |
| 22 | `NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL` | Callback | The general or another standard pasteboard was given to remove | 1508 |
| 27 | `NTK_CLIPBOARD_ERROR_CANCELED` | Callback | `ntk_clipboard_cancel_detection`; for `done`, a listener removed before watching started | 1524 (`cancelled`: the C name has one L) |
| 29 | `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` | Callback | Detection failed for another reason | 1515 |
| 30 | `NTK_CLIPBOARD_ERROR_WRITE_REJECTED` | Callback | The pasteboard refused the write or the append | 1509, 1510 |
| 31 | `NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST` | Callback | Something else wrote to the pasteboard after the write the ownership's change count is from | 1511 |

Not returned on macOS: 2 (`NOT_INITIALIZED`), 5 (`OUT_OF_MEMORY`), 8, 11, 15, 16, 17, 19, 20, 21, 23, 25 and 26, which other OSes use. 24 (`LOAD_FAILED`) and 28 (`TIMED_OUT`) are the C names of 1521 and 1522, which only the paste button reports, so they do not come from the C ABI either. The values with the same name have the same number on every OS.

#### Swift API equivalents

| Swift API | C ABI |
|---|---|
| `MacClipboardManager.shared` | None: the functions are global and use `shared` |
| `PasteboardScope` | `ntk_clipboard_scope` (`NULL` is `.general`) |
| `createPasteboard` / `removePasteboard` | `ntk_clipboard_create_pasteboard_async` with `ntk_clipboard_create_request` (the kind and the name come back, the name as an `ntk_string`) / `ntk_clipboard_remove_pasteboard_async` |
| `copy` / `append` / `clear` | `ntk_clipboard_copy_async` / `_append_async` / `_clear_async` (the callback gets the change count) |
| `ClipboardContent`, `ClipboardItemData` | `ntk_clipboard_write_content`, `ntk_clipboard_item`, `ntk_clipboard_representation` |
| `ClipboardCopyOptions` | `ntk_clipboard_write_options` (`not_local_only`) |
| `PasteboardOwnership` | `ntk_clipboard_ownership` (the scope and the change count) |
| `read` and `ClipboardReadResult` | `ntk_clipboard_read_async` and `ntk_clipboard_read_result_change_count` / `_item_count` / `_item_type_count` / `_item_type_at` / `_data` / `_free` |
| `readData` | `ntk_clipboard_read_data_async` and `ntk_bytes_data` / `ntk_bytes_size` / `ntk_bytes_free` |
| `snapshot` and `ClipboardSnapshot` | `ntk_clipboard_get_snapshot_async` and `ntk_clipboard_snapshot_change_count` / `_item_count` / `_item_type_count` / `_item_type_at` / `_matching_count` / `_matching_at` / `_free` |
| `accessBehavior` | `ntk_clipboard_get_access_behavior_async` |
| `detectPatterns(_:scope:requestBox:)` | `ntk_clipboard_detect_patterns_async` with the `NTK_CLIPBOARD_PATTERN_*` bits |
| `detectValues(_:scope:requestBox:)` and `ClipboardDetectedValues` | `ntk_clipboard_detect_values_async` and a JSON object |
| `detectMetadata(scope:requestBox:)` and `ClipboardDetectedMetadata` | `ntk_clipboard_detect_metadata_async` (`NTK_CLIPBOARD_METADATA_*` bits and the content type) |
| `RequestBox` / `cancelLoad(_:)` | The request ID written to `out_request_id` / `ntk_clipboard_cancel_detection` |
| `changes.add` / `changes.remove` and `ClipboardChangeEvent` | `ntk_clipboard_add_change_listener_async` / `ntk_clipboard_listener_remove` and `ntk_clipboard_change_scope_kind` / `_scope_name` / `ntk_clipboard_change_count` / `ntk_clipboard_change_free` |
| `startObserving` / `stopObserving` | None: use a change listener |
| `checkForegroundChange` | `ntk_clipboard_check_foreground_change_async` |
| `makePasteButton` | None |
| `MacClipboardManager(limits:)` | None: the defaults of `shared` |
| `ClipboardError.errorCode` | The `ntk_clipboard_error` (table above) |

---

## Windows

The Win32 clipboard and the WinRT clipboard history, on Windows 11 or later. The Windows library offers them through two public APIs over one implementation, and the sample app uses the C++ API.

| API | Names | Header | NuGet package |
|---|---|---|---|
| C++ API | `NativeToolkit::Clipboard` | `<NativeToolkit/Clipboard.h>` | `NativeToolkit` |
| C ABI | `ntk_clipboard_*` | `<NativeToolkitC/Clipboard.h>` | `NativeToolkit.CApi` |

- Scope: copy and paste for text, HTML, files, images and custom formats; multi-format writes; content inspection; change monitoring; delayed rendering; and clipboard history.

The screenshot in this section comes from `WindowsLibraryExample`, whose Clipboard screen groups the operations in the same order as the sections below.

<p align="center">
    <img src="images/windows/clipboard/Example_WindowsClipboardManager.png" alt="Example_WindowsClipboardManager" width="800" />
</p>

---

### Setup

```cpp
#include <NativeToolkit/Clipboard.h>

namespace Clipboard = NativeToolkit::Clipboard;
```

#### The owner STA thread

The thread that calls `Clipboard::Session::Create` owns the session, and it has two obligations:

1. It must run a message pump for the lifetime of the session. This cannot be checked at run time, so it is a caller contract rather than a reported error.
2. It must already be a single-threaded apartment (`CoInitializeEx` with `COINIT_APARTMENTTHREADED`, or `winrt::init_apartment(winrt::apartment_type::single_threaded)`). This **is** checked: an MTA or uninitialised thread gets `ErrorCode::WrongApartment` and no session is created.

The toolkit never initialises or uninitialises the apartment; it belongs to the host.

There is one clipboard per process, so a second `Create` fails: `ErrorCode::NotSupported` from the owning thread, `ErrorCode::WrongThread` from any other.

Operations that touch process-wide state are limited to the owner thread and return `ErrorCode::WrongThread` elsewhere: `SetHistoryHandlers`, `Close`, `ReserveDeferred` and `RecoverDeferredState`. Every handler is delivered on the owner thread.

Inside a handler, do not destroy the session and do not call `Close` or `SetHistoryHandlers` on it. Do not capture the session in a handler you give it either - that is a cycle.

#### Synchronous and asynchronous operations

| Shape | Result | Used by |
|---|---|---|
| Synchronous | `Clipboard::Result<T>`, before returning | Every copy, paste and inspection operation |
| Asynchronous request | `Clipboard::Result<RequestId>`; the handler runs exactly once | The five clipboard history operations |

An accepted request returns its `RequestId` and its handler runs exactly once, on the owner thread. A rejected request returns a failure and never runs the handler.

The values are typed: reads hand back a `std::wstring` or a `std::vector<std::byte>`, so there is no sizing call and no buffer to manage.

#### Write options

Every copy operation takes `Clipboard::WriteOptions`, which controls how Windows may propagate the content. Both fields default to allowed.

| Field | Effect |
|---|---|
| (none set) | No restriction |
| `excludeFromHistory` | Keeps the entry out of the clipboard history (Win+V) |
| `excludeFromRoaming` | Keeps the entry from syncing to other devices |
| both | What the C ABI calls SENSITIVE |

These affect history and roaming only. Content written with any of them is still pasted normally with Ctrl+V. Placing the markers is not best effort: a failure rolls the whole write back.

---

### Init / Lifecycle

#### Create the session

```cpp
#include <optional>

// Move only, and it outlives the screen that created it.
std::optional<Clipboard::Session> g_session;

void OnClipboardChanged()
{
    // Someone other than this session wrote to the clipboard.
    // Delivered on the owner thread, never inside the call that caused it.
}

Clipboard::SessionOptions options;
// Leaving this empty skips registering the listener.
options.onClipboardChanged = &OnClipboardChanged;

auto created = Clipboard::Session::Create(options);
if (created.has_value())
{
    g_session.emplace(std::move(created).value());
}
else
{
    // WrongApartment: the calling thread is not an initialised STA.
    const Clipboard::ErrorCode code = created.error().code;
}
```

#### History event handlers

Owner thread only. A default-constructed `HistoryHandlers` unregisters everything. `onHistoryChanged` fires when an item is added, not when one is removed or the history is cleared.

```cpp
Clipboard::HistoryHandlers handlers;
handlers.onHistoryChanged = &OnHistoryChanged;                  // void()
handlers.onHistoryEnabledChanged = &OnHistoryEnabledChanged;    // void(bool)
handlers.onRoamingEnabledChanged = &OnRoamingEnabledChanged;    // void(bool)

const auto result = g_session->SetHistoryHandlers(std::move(handlers));
// On failure the previous handlers stay in place.
```

#### Close

Owner thread only. Closing is the caller's job: `Close` reports why it could not finish, and a caller that gets a failure is expected to try again. Every failure except `WrongThread` leaves the session open and can clear on a later attempt, so call `Close` from the owner's message loop (for example once per frame) until it succeeds.

Requests still in flight are cancelled, and their completions arrive inside `Close`. The work a cancelled history request had started does not stop with it: `Close` is `Busy` until that WinRT work has finished, and the work finishes only while the owner thread handles its messages. A retry loop that does not handle messages stays `Busy`.

```cpp
const auto closed = g_session->Close();
if (closed.has_value())
{
    g_session.reset();
}
else
{
    // Not closed yet: Busy (a history request's WinRT work, or another thread's
    // read or write, still in flight), Canceled, PartialState or
    // MonitorRegisterFailed. Keep handling messages and call Close again.
}
```

Destroying a session that was never closed successfully **abandons** it: its window, its listeners and its pending requests stay in place until the process exits, and `Create` keeps failing from then on with no way back.

#### CanClose

Answers, between two `Close` attempts, whether a close that is under way has nothing left to wait for. An open session that has not started closing answers false, and a closed one true, so it is no test for whether to call `Close` the first time.

```cpp
const bool canClose = !g_session.has_value() || g_session->CanClose();
```

---

### Copy

#### Copy Plain Text

```cpp
const auto result = g_session->CopyText(L"Hello from native-toolkit", Clipboard::WriteOptions{});
```

#### Copy Plain Text (Empty)

An empty string is a valid payload, not an error.

```cpp
const auto result = g_session->CopyText(L"", Clipboard::WriteOptions{});
```

#### Copy HTML

The CF_HTML header is built inside the library. The second argument is the plain-text alternative written alongside it.

```cpp
const auto result = g_session->CopyHtml(
    L"<b>Hello</b> from native-toolkit",   // the HTML fragment
    L"Hello from native-toolkit",          // the plain text alternative
    Clipboard::WriteOptions{});
```

#### Copy Files

Every path is a full path, and the list must not be empty.

```cpp
const std::vector<std::wstring> paths{ firstFilePath, secondFilePath };
const auto result = g_session->CopyFiles(paths, Clipboard::WriteOptions{});
```

#### Copy Image

The bytes are a packed DIB (a `BITMAPINFOHEADER`, its colour table if any, and the pixels). The library checks the header.

```cpp
const std::vector<std::byte> dib = BuildSampleDib();  // 8x8, 32bpp, BI_RGB
const auto result = g_session->CopyDib(dib, Clipboard::WriteOptions{});
```

#### Copy Custom Format

The name is registered with Windows if it is not a standard one.

```cpp
const std::vector<std::byte> blob = ToBytes("native-toolkit-sample-payload");
const auto result = g_session->CopyCustom(L"NativeToolkitSample", blob, Clipboard::WriteOptions{});
```

#### Copy Multiple Formats

One clipboard write that places several formats at once. An item is text, HTML or bytes - never half of each - and the placement order is part of what receiving applications see, so the richest format goes first.

```cpp
const std::vector<Clipboard::FormatPayload> items{
    Clipboard::HtmlPayload{ L"HTML Format", L"<b>Hello</b> from native-toolkit" },
    Clipboard::TextPayload{ L"CF_UNICODETEXT", L"Hello from native-toolkit" },
    Clipboard::BytesPayload{ L"CF_DIB", BuildSampleDib() },
};
const auto result = g_session->CopyMultiple(items, Clipboard::WriteOptions{});
```

A duplicate format name, or an item whose payload does not suit its format, is `ErrorCode::InvalidParameter` and nothing is written.

---

### Write Options

```cpp
// Both exclusions at once: what the C ABI calls SENSITIVE.
const Clipboard::WriteOptions sensitive{ true, true };
const auto result = g_session->CopyText(L"Sensitive sample value", sensitive);

// One at a time.
const Clipboard::WriteOptions excludeHistory{ true, false };
const Clipboard::WriteOptions excludeRoaming{ false, true };
```

---

### Paste

#### Paste Plain Text

```cpp
const auto text = g_session->PasteText();
if (text.has_value())
{
    const std::wstring& value = text.value();
}
else if (text.error().code == Clipboard::ErrorCode::FormatUnavailable)
{
    // There is no text on the clipboard.
}
```

#### Paste HTML

Returns the fragment, with the CF_HTML header removed.

```cpp
const auto html = g_session->PasteHtml();
```

#### Paste Files

```cpp
const auto files = g_session->PasteFiles();
if (files.has_value())
{
    for (const std::wstring& path : files.value())
    {
        // One dropped file.
    }
}
```

#### Paste Image

Hands back the packed DIB as it sits on the clipboard.

```cpp
const auto pasted = g_session->PasteDib();
if (pasted.has_value())
{
    const std::vector<std::byte>& dib = pasted.value();
}
```

#### Paste Custom Format

```cpp
const auto pasted = g_session->PasteCustom(L"NativeToolkitSample");
```

---

### Inspect / Clear

#### Has Format

```cpp
const auto present = g_session->HasFormat(L"CF_UNICODETEXT");
const bool yes = present.has_value() && present.value();
```

#### Get Clipboard Formats

Every format currently on the clipboard, by name.

```cpp
const auto formats = g_session->GetFormats();
```

#### Get Preferred Format

The format Windows would hand over first. An empty string means there is no candidate.

```cpp
const auto name = g_session->GetPreferredFormat();
```

#### Clear Clipboard

```cpp
const auto result = g_session->Clear();
```

---

### Deferred Rendering

The session offers formats without producing their bytes, and the provider is asked for them only when an application pastes.

#### Reserve Deferred Formats

Owner thread only. The provider runs on the owner thread, inside the message that collects the data, which sets three hard limits: it must not call any clipboard operation, it must not block, and it must not capture the session.

```cpp
Clipboard::Result<std::vector<std::byte>> RenderDeferredFormat(std::wstring_view formatName)
{
    const auto it = g_deferredPayloads.find(std::wstring(formatName));
    if (it == g_deferredPayloads.end())
    {
        return NativeToolkit::Unexpected{ Clipboard::Error{ Clipboard::ErrorCode::FormatUnavailable } };
    }
    return it->second;   // the bytes, decided when the formats were offered
}

const std::vector<std::wstring> formats{ L"HTML Format", L"CF_UNICODETEXT" };
const auto result = g_session->ReserveDeferred(formats, &RenderDeferredFormat);
```

Returning a failure, or throwing, renders that format as nothing: by then the asking application is mid-paste and there is no one left to report to. Both are logged.

#### Recover Deferred State

Owner thread only. Clears a half-placed reservation after `ErrorCode::PartialState`.

```cpp
const auto result = g_session->RecoverDeferredState();
```

---

### History

The five history operations are asynchronous: each returns a `RequestId` and calls its handler exactly once, on the owner thread. `ErrorCode::HistoryDisabled` means the user has the history turned off in Windows Settings.

#### Get History Availability

```cpp
const auto accepted = g_session->GetHistoryAvailability(
    [](Clipboard::RequestId id, Clipboard::Result<Clipboard::HistoryAvailability> result)
    {
        if (result.has_value())
        {
            const bool historyEnabled = result.value().historyEnabled;
            const bool roamingEnabled = result.value().roamingEnabled;
        }
    });
```

#### Get Clipboard History

```cpp
const auto accepted = g_session->GetHistory(
    [](Clipboard::RequestId id, Clipboard::Result<std::vector<Clipboard::HistoryItem>> result)
    {
        if (!result.has_value()) return;
        for (const Clipboard::HistoryItem& item : result.value())
        {
            const std::wstring& id = item.id;                  // for restore / delete
            const std::optional<std::wstring>& text = item.text;  // absent for a non-text item
            const std::vector<std::wstring>& types = item.contentTypes;
            const int64_t ticks = item.timestampTicks;
        }
    });
```

#### Restore History Item

Puts the item back on the clipboard. The id comes from `GetHistory`.

A successful completion means the shell accepted the request, not that the clipboard now holds that item. Windows reports success and leaves the clipboard untouched when the content it would replace was written with `excludeFromHistory` (which `sensitive` includes), and gives no status for having declined. Read the clipboard back, or compare `GetClipboardSequenceNumber` across the call, when it has to be certain.

```cpp
const auto accepted = g_session->RestoreHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

#### Delete History Item

`ErrorCode::ItemDeleted` means the item is already gone.

```cpp
const auto accepted = g_session->DeleteHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

#### Clear Unpinned History

Removes everything the user has not pinned.

```cpp
const auto accepted = g_session->ClearUnpinnedHistory(
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

#### Cancel Request

Cancels a request that has not completed. Its handler still runs, once, with `ErrorCode::Canceled`.

```cpp
if (accepted.has_value())
{
    const auto result = g_session->CancelRequest(accepted.value());
}
```

---

### Error Handling

Synchronous operations report through the returned `Result`; asynchronous requests report through the `Result` their handler receives. `Clipboard::Error` carries the case and the raw `systemCode`.

```cpp
const auto result = g_session->CopyText(text, Clipboard::WriteOptions{});
if (!result.has_value())
{
    const Clipboard::ErrorCode code = result.error().code;
    const uint32_t systemCode = result.error().systemCode;
}
```

`Clipboard::ErrorCode` (`NativeToolkit::ClipboardError`). The same numbers are the C ABI's `NTK_CLIPBOARD_ERROR_*`.

| Code | Name | When |
|---|---|---|
| 0 | `None` | Success |
| 1 | `InvalidParameter` | A malformed argument, an empty file list, a duplicate or mismatched multi-format entry, `CF_BITMAP` |
| 2 | `NotInitialized` | Used before `Create`, or after `Close` |
| 3 | `Busy` | The clipboard could not be opened, or `Close` still has work in flight (a history request's WinRT work, or another thread's read or write) |
| 4 | `Empty` | The format is present but carries no data |
| 5 | `FormatUnavailable` | The requested format is not on the clipboard |
| 6 | `InvalidData` | The data failed structural validation, such as a malformed DIB |
| 7 | `BufferTooSmall` | Reserved: never returned. The 1.x C ABI's caller buffer was too small |
| 8 | `OutOfMemory` | An allocation failed |
| 9 | `AccessDenied` | The system refused the operation |
| 10 | `HistoryDisabled` | Clipboard history is turned off in Windows Settings |
| 11 | `ItemDeleted` | The history item no longer exists |
| 12 | `MonitorRegisterFailed` | A listener or event token could not be registered or revoked |
| 13 | `PartialState` | A placement failed and the rollback failed too; call `RecoverDeferredState` |
| 14 | `WrongThread` | An owner-thread-only operation was called from another thread |
| 15 | `Canceled` | Cancelled, or drained by `Close` |
| 16 | `NotSupported` | No Windows equivalent, or a second session |
| 17 | `NotForeground` | This process is not in the foreground; reported through the handler |
| 18 | `WrongApartment` | The calling thread is not an STA |
| 19 | `Unknown` | Anything else |

### C ABI

- The same clipboard for C, and for any language that can call a C DLL.
- The session is a handle: `ntk_clipboard_session_create` on an STA thread that pumps messages, then `ntk_clipboard_session_close` from that same thread and `ntk_clipboard_session_free`.
- `ntk_clipboard_reserve_deferred` takes `user_data` and a `release` callback, and `release` is called exactly once whatever the call returned - that is where a binding frees what it allocated. The session options and the history handlers carry `user_data` only; they last as long as the session.
- Reads hand back handles: `ntk_string`, `ntk_bytes` and `ntk_string_list`, each freed with its own `_free`. A pointer read from a handle stays valid until that handle is freed.
- The write flags are `NTK_CLIPBOARD_WRITE_DEFAULT`, `_EXCLUDE_HISTORY`, `_EXCLUDE_ROAMING` and `_SENSITIVE` (both exclusions).

#### The session, its listeners and closing

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_clipboard_changed(void* user_data)
{
    /* On the owner thread, and never inside the call that caused it.
       Changes this session made itself are not reported. */
    (void)user_data;
}

static void NTK_CALL on_history_changed(void* user_data)         { (void)user_data; }
static void NTK_CALL on_history_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }
static void NTK_CALL on_roaming_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }

/* The calling thread must already be an STA and must pump messages. */
ntk_clipboard_session_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.on_clipboard_changed = &on_clipboard_changed;   /* NULL: no listener */
options.user_data = NULL;

ntk_clipboard_session* session = NULL;
ntk_clipboard_error error = ntk_clipboard_session_create(&options, &session);
if (error != NTK_CLIPBOARD_ERROR_NONE) {
    return;   /* WRONG_APARTMENT when the thread is not an STA */
}

/* History events. Owner thread only; a zeroed struct unregisters all three. */
ntk_clipboard_history_handlers handlers;
memset(&handlers, 0, sizeof(handlers));
handlers.struct_size = (uint32_t)sizeof(handlers);
handlers.on_history_changed = &on_history_changed;
handlers.on_history_enabled_changed = &on_history_enabled;
handlers.on_roaming_enabled_changed = &on_roaming_enabled;
handlers.user_data = NULL;
error = ntk_clipboard_set_history_handlers(session, &handlers);

/* Closing is the caller's job and can fail. Call close from the owner's
   message loop (for example once per frame) until it succeeds: every
   failure but WRONG_THREAD leaves the session open and can clear later. */
error = ntk_clipboard_session_close(session);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_session_free(session);
    session = NULL;
} else if (error != NTK_CLIPBOARD_ERROR_WRONG_THREAD) {
    /* Not closed yet (BUSY while a history request's WinRT work or another
       thread's read or write is in flight). Handle messages, then call close
       again; can_close says whether anything is left to wait for. */
    int32_t nothing_left = ntk_clipboard_session_can_close(session);
    (void)nothing_left;
}
```

#### Writing

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* Text. An empty string is a valid payload. */
ntk_clipboard_error error =
    ntk_clipboard_copy_text(session, "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* Sensitive: kept out of the history and off other devices. */
error = ntk_clipboard_copy_text(session, "Sensitive sample value", NTK_CLIPBOARD_WRITE_SENSITIVE);

/* HTML. The CF_HTML header is built inside the library; the second string is
   the plain text alternative written alongside it. */
error = ntk_clipboard_copy_html(session, "<b>Hello</b> from native-toolkit",
                                "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* Files. Every path is a full path and the list must not be empty. */
const char* paths[2];
paths[0] = "C:\\temp\\native-toolkit-1.txt";
paths[1] = "C:\\temp\\native-toolkit-2.txt";
error = ntk_clipboard_copy_files(session, paths, 2, NTK_CLIPBOARD_WRITE_DEFAULT);

/* An image, as a packed DIB. The header is checked. */
error = ntk_clipboard_copy_dib(session, dib_bytes, dib_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* A custom format. The name is registered with Windows if it is not standard. */
error = ntk_clipboard_copy_custom(session, "NativeToolkitSample",
                                  payload_bytes, payload_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* Several formats in one write. Build the list, then copy it: the richest
   format goes first, because the order is what receiving programs see. */
ntk_clipboard_items* items = NULL;
if (ntk_clipboard_items_create(&items) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_items_add_html(items, "HTML Format", "<b>Hello</b> from native-toolkit");
    ntk_clipboard_items_add_text(items, "CF_UNICODETEXT", "Hello from native-toolkit");
    ntk_clipboard_items_add_bytes(items, "CF_DIB", dib_bytes, dib_size);
    error = ntk_clipboard_copy_multiple(session, items, NTK_CLIPBOARD_WRITE_DEFAULT);
    ntk_clipboard_items_free(items);
}

/* Empty the clipboard. */
error = ntk_clipboard_clear(session);
```

#### Reading and inspecting

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* Text and HTML come back as ntk_string. */
ntk_string* text = NULL;
ntk_clipboard_error error = ntk_clipboard_paste_text(session, &text);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    const char* utf8 = ntk_string_data(text);   /* valid until ntk_string_free */
    size_t size = ntk_string_size(text);
    (void)utf8; (void)size;
    ntk_string_free(text);
} else if (error == NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE) {
    /* There is no text on the clipboard. */
}

ntk_string* html = NULL;
if (ntk_clipboard_paste_html(session, &html) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_free(html);   /* the fragment, with the CF_HTML header removed */
}

/* Files come back as a list. */
ntk_string_list* files = NULL;
if (ntk_clipboard_paste_files(session, &files) == NTK_CLIPBOARD_ERROR_NONE) {
    size_t count = ntk_string_list_count(files);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* path = ntk_string_list_at(files, i, NULL);
        (void)path;
    }
    ntk_string_list_free(files);
}

/* Images and custom formats come back as bytes. */
ntk_bytes* dib = NULL;
if (ntk_clipboard_paste_dib(session, &dib) == NTK_CLIPBOARD_ERROR_NONE) {
    const uint8_t* data = ntk_bytes_data(dib);
    size_t size = ntk_bytes_size(dib);
    (void)data; (void)size;
    ntk_bytes_free(dib);
}

ntk_bytes* custom = NULL;
if (ntk_clipboard_paste_custom(session, "NativeToolkitSample", &custom) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_bytes_free(custom);
}

/* What is on the clipboard: one format, every format, the preferred one. */
int32_t present = 0;
error = ntk_clipboard_has_format(session, "CF_UNICODETEXT", &present);

ntk_string_list* formats = NULL;
if (ntk_clipboard_get_formats(session, &formats) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_list_free(formats);
}

ntk_string* preferred = NULL;
if (ntk_clipboard_get_preferred_format(session, &preferred) == NTK_CLIPBOARD_ERROR_NONE) {
    /* An empty string means there is no candidate. */
    ntk_string_free(preferred);
}
```

#### Deferred rendering

Owner thread only. The provider runs on the owner thread, inside the message that collects the data: it must not call any clipboard function, must not block, and hands the bytes over with at most one `ntk_clipboard_render_target_set`.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static ntk_clipboard_error NTK_CALL render(void* user_data, const char* format_name,
                                           ntk_clipboard_render_target* target)
{
    const uint8_t* bytes = NULL;
    size_t size = 0;
    if (!lookup_payload(user_data, format_name, &bytes, &size)) {
        return NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE;   /* renders nothing */
    }
    return ntk_clipboard_render_target_set(target, bytes, size);
}

static void NTK_CALL release_payloads(void* user_data)
{
    /* Called exactly once: when the reservation ends (a later reservation, a
       write, a clear, another program emptying the clipboard, recovery, a
       successful close or free), and before the call returns when it failed. */
    (void)user_data;
}

const char* formats[2];
formats[0] = "HTML Format";
formats[1] = "CF_UNICODETEXT";

ntk_clipboard_error error =
    ntk_clipboard_reserve_deferred(session, formats, 2, &render, payloads, &release_payloads);

/* After PARTIAL_STATE, clear what the failed reservation left behind. */
if (error == NTK_CLIPBOARD_ERROR_PARTIAL_STATE) {
    error = ntk_clipboard_recover_deferred_state(session);
}
```

#### Clipboard history

Each of the five is asynchronous: the call reports whether the request was accepted, and the completion comes later on the owner thread, exactly once, never inside the call that started it. `NTK_CLIPBOARD_ERROR_HISTORY_DISABLED` means the user has the history turned off.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_availability(void* user_data, uint32_t request_id,
                                     ntk_clipboard_error error, uint32_t system_code,
                                     int32_t history_enabled, int32_t roaming_enabled)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        (void)history_enabled; (void)roaming_enabled;
    }
}

static void NTK_CALL on_history(void* user_data, uint32_t request_id,
                                ntk_clipboard_error error, uint32_t system_code,
                                const ntk_clipboard_history* history)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;   /* history is NULL on failure */
    }
    /* Valid during this call only. */
    size_t count = ntk_clipboard_history_count(history);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* id = ntk_clipboard_history_item_id(history, i, NULL);
        const char* text = ntk_clipboard_history_item_text(history, i, NULL);  /* NULL when it carries none */
        int64_t when = ntk_clipboard_history_item_timestamp_unix_ms(history, i);
        size_t types = ntk_clipboard_history_item_content_type_count(history, i);
        size_t t;
        for (t = 0; t < types; ++t) {
            const char* type = ntk_clipboard_history_item_content_type_at(history, i, t, NULL);
            (void)type;
        }
        (void)id; (void)text; (void)when;
    }
}

static void NTK_CALL on_done(void* user_data, uint32_t request_id,
                             ntk_clipboard_error error, uint32_t system_code)
{
    /* CANCELED when the request was cancelled or drained by close. */
    (void)user_data; (void)request_id; (void)error; (void)system_code;
}

uint32_t request = 0;
ntk_clipboard_error error =
    ntk_clipboard_get_history_availability(session, &on_availability, NULL, &request);

error = ntk_clipboard_get_history(session, &on_history, NULL, &request);

/* item_id comes from ntk_clipboard_history_item_id, copied out of the callback. */
error = ntk_clipboard_restore_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_delete_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_clear_unpinned_history(session, &on_done, NULL, &request);

/* Cancel one that has not completed; its completion still runs, with CANCELED. */
error = ntk_clipboard_cancel_request(session, request);
```

| C++ API | C ABI |
|---|---|
| `Session::Create` | `ntk_clipboard_session_create` |
| `Session::Close` / destructor | `ntk_clipboard_session_close` / `ntk_clipboard_session_free` |
| `Session::CanClose` | `ntk_clipboard_session_can_close` |
| `Session::SetHistoryHandlers` | `ntk_clipboard_set_history_handlers` |
| `CopyText` / `CopyHtml` / `CopyFiles` / `CopyDib` / `CopyCustom` | `ntk_clipboard_copy_text` / `_copy_html` / `_copy_files` / `_copy_dib` / `_copy_custom` |
| `CopyMultiple` with `FormatPayload` | `ntk_clipboard_items_create` and its `_add_text` / `_add_html` / `_add_bytes`, then `ntk_clipboard_copy_multiple` |
| `PasteText` / `PasteHtml` / `PasteFiles` / `PasteDib` / `PasteCustom` | `ntk_clipboard_paste_text` / `_paste_html` / `_paste_files` / `_paste_dib` / `_paste_custom` |
| `HasFormat` / `GetFormats` / `GetPreferredFormat` / `Clear` | `ntk_clipboard_has_format` / `_get_formats` / `_get_preferred_format` / `_clear` |
| `ReserveDeferred` / `RecoverDeferredState` | `ntk_clipboard_reserve_deferred` (with `ntk_clipboard_render_target_set`) / `_recover_deferred_state` |
| `GetHistory` / `RestoreHistoryItem` / `DeleteHistoryItem` / `ClearUnpinnedHistory` / `GetHistoryAvailability` | `ntk_clipboard_get_history` / `_restore_history_item` / `_delete_history_item` / `_clear_unpinned_history` / `_get_history_availability` |
| `HistoryItem` | `ntk_clipboard_history_count` / `_item_id` / `_item_text` / `_item_content_type_at` / `_item_timestamp_unix_ms` |
| `CancelRequest` | `ntk_clipboard_cancel_request` |
| `WriteOptions` | The `flags` argument: `NTK_CLIPBOARD_WRITE_DEFAULT` / `_EXCLUDE_HISTORY` / `_EXCLUDE_ROAMING` / `_SENSITIVE` |
