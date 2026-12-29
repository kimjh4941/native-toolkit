---
title: "Clipboard Feature (macOS)"
sidebar:
  label: "Clipboard Feature"
  order: 10
---

The system pasteboard (`NSPasteboard`), on macOS 15.0 or later. The macOS library offers it through two public APIs over one implementation, and the sample app uses the Swift API.

| API | Names | Module / header | XCFramework |
|---|---|---|---|
| Swift API | `MacClipboardManager` | `import MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_clipboard_*` | `<MacLibraryCApi/NativeToolkitC/Clipboard.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`, together with `mac-native-toolkit-{{lib.macos}}.xcframework` |

- Minimum deployment target: macOS 15.0
- Xcode: 26.3 or later to build against the Swift API
- Scope: copy and append, read and snapshot, named and unique pasteboards, pattern detection (macOS 15.4 and later) that a `RequestBox` cancels from any thread, change observation with several receivers, and a ready-to-place paste button (Swift API only).
- What changes for the other features and for the app as a whole: [Migrating the macOS library to 2.0.0](migrate-2-0.md)

<!-- id: changes-from-1x -->
## Changes from 1.x

The module name stays `MacLibrary`, and the clipboard operations of 1.x keep their names and arguments. What changes:

| 1.x | 2.0.0 |
|---|---|
| The library XCFramework of version 1.3.0 | `mac-native-toolkit-{{lib.macos}}.xcframework`, built in the Swift 6 language mode |
| `ClipboardCallbackResult`, `ClipboardVoidCallback`, `onEvent` of `startObserving` and `onPaste` of `makePasteButton` | The same, and `@Sendable`. In the Swift 6 language mode, a closure that captures a value that is not `Sendable` no longer compiles |
| `ClipboardLog` and `Log` | Removed. The library logs through `os.Logger` |
| The Unity bridge, a separate XCFramework | Not shipped. C, C++, Objective-C and other languages use the [C ABI](#c-abi) |
| `startObserving(scope:interval:onEvent:)` was the only receiver of changes | It manages one registration of the new `changes` hub; `changes.add` registers more (see [Several receivers (changes)](#several-receivers-changes)) |
| A detection could not be cancelled | `detectPatterns`, `detectValues` and `detectMetadata` take a `RequestBox`, and `cancelLoad(_:)` cancels one from any thread (see [Cancel a detection (RequestBox)](#cancel-a-detection-requestbox)) |

<!-- id: macclipboardmanager -->
## MacClipboardManager

`MacClipboardManager` is the entry point for the clipboard, and `MacClipboardManager.shared` is the instance for ordinary use. The examples below log through `os.Logger`, as the sample app does.

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "ClipboardSampleView")

let manager = MacClipboardManager.shared
```

<p align="center">
    <img src="/images/macos/clipboard/Example_MacClipboardManager_Overview.webp" alt="Example_MacClipboardManager_Overview" width="400" />
</p>

The screenshots in this section come from `MacLibraryExample`, whose Clipboard screen groups the operations in the same order as the sections below.

<!-- id: threading -->
### Threading

| Members | Thread |
|---|---|
| `shared` and every operation | Main actor. SwiftUI and AppKit code already runs there; from another context, use `await MainActor.run { ... }` |
| `cancelLoad(_:)` | Any thread, and it never waits for the main thread. Read `shared` on the main actor once and keep the reference to call it elsewhere |
| Completions of the callback form | Main actor, exactly once |
| `onEvent` of `startObserving`, the handlers of `changes`, `onPaste` of the paste button | Main actor |
| Releasing the paste button view | Main thread: after that, `onPaste` is not called |

While macOS asks the user whether the app may paste, the main thread keeps running: other completions arrive, and the operation that asked completes when the user has answered.

<!-- id: two-calling-styles -->
### Two calling styles

Every operation that reaches the pasteboard has two forms:

- `async throws` (preferred for Swift callers): returns a typed value and throws `ClipboardError` on failure.
- Callback `onResult`: reports one typed `Result` with the same value or `ClipboardError`. It runs exactly once on the main actor, also on an early failure: before the call returns, except for the detections (`detectPatterns`, `detectValues`, `detectMetadata`), whose callback form takes a `RequestBox` and reports later, never inside the call.

The 1.x callback forms, `completion` with `(isSuccess, value?, errorCode, errorMessage?)`, are deprecated since 2.1.0. They still work, and a later major version removes them.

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
MacClipboardManager.shared.copy(content, scope: scope) { result in
    switch result {
    case .success(let ownership):
        logger.info("changeCount=\(ownership.changeCount)")
    case .failure(let error):
        logger.error("errorCode=\(error.errorCode)")
    }
}
```

`accessBehavior`, `startObserving`, `stopObserving`, `checkForegroundChange`, `makePasteButton`, `cancelLoad` and the `changes` hub complete at once, so they have a single, synchronous form only.

The examples below use the `async throws` style, as the sample app does. Because SwiftUI `Button` actions are synchronous, each call is wrapped in `Task { ... }`. `scope` is the pasteboard the sample screen has selected (see [Scope](#scope)).

<!-- id: content-is-a-dictionary-of-type-identifiers-and-bytes -->
### Content is a dictionary of type identifiers and bytes

`ClipboardContent` holds an ordered list of items, and each item holds a dictionary from a uniform type identifier to its bytes. There is no `.plainText` convenience case: what you write is what the pasteboard carries.

```swift
let content = ClipboardContent(items: [
    ClipboardItemData(representations: [
        "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
    ])
])
```

A type identifier is checked by its form, not by whether the system declares it: `com.mycompany.myformat` can be written and read. The paste button is the exception (see [Paste Control](#paste-control)).

<!-- id: defaults -->
### Defaults

| Setting | Default |
|---|---|
| `scope` | `.general`, the system pasteboard |
| `options` of `copy` | `ClipboardCopyOptions.default`, which is `localOnly: true` |
| `interval` of observation | `MacClipboardManager.defaultObservationInterval` (0.5 seconds). It must be greater than 0 and at most 60 |
| `timeout` of the paste button | 15 seconds |
| Size limits (`ClipboardLimits.default`) | A representation above 10 MiB is logged; above 100 MiB, or a content above 200 MiB in total, fails with 1506. Pass other limits to `MacClipboardManager(limits:)` |

The size limits are provisional: they have not been measured on real hardware.

<!-- id: privacy-what-macos-may-ask -->
### Privacy: what macOS may ask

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

<!-- id: setup -->
## Setup

1. Add `mac-native-toolkit-{{lib.macos}}.xcframework` to the app target with **Embed & Sign** (the steps are in [Supported platform: macOS](index.md#supported-platform-macos-arm64-x86-64)).
2. Import the library where you use the clipboard:

```swift
import MacLibrary
```

No initialization and no entitlement are required.

<!-- id: scope -->
## Scope

A scope is `.general`, `.named(String)`, or `.unique(String)`. The general pasteboard always exists. A named or unique pasteboard has to be created, and it is **not released when your app quits**: it lives in the pasteboard server. Release it with `removePasteboard(_:)`, and never place confidential data on a named one.

<!-- id: create-named-pasteboard -->
### Create Named Pasteboard

`createPasteboard` creates the pasteboard **or fetches it if the name already exists**, so asking twice for the same name returns the same pasteboard with its contents intact.

```swift
Task {
    let scope = try await MacClipboardManager.shared.createPasteboard(.named("nt-sample"))
}
```

<!-- id: create-unique-pasteboard -->
### Create Unique Pasteboard

A unique pasteboard is given a new system name every time, and the scope that `createPasteboard` returns addresses it until you remove it; creating another one does not change the first. The sample app keeps one scope at a time, so it removes the previous pasteboard before creating another. Remove the pasteboards you no longer need.

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(previous)
    let scope = try await MacClipboardManager.shared.createPasteboard(.unique)
}
```

<!-- id: remove-current-pasteboard -->
### Remove Current Pasteboard

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(scope)
}
```

<!-- id: remove-general-error-1508 -->
### Remove General (error 1508)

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

<!-- id: create-empty-named-pasteboard-error-1505 -->
### Create Empty Named Pasteboard (error 1505)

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

<!-- id: copy -->
## Copy

`copy` takes ownership of the pasteboard, replaces its contents, and returns a `PasteboardOwnership` (the scope and the change count after the write) that `append` needs later.

<!-- id: copy-text -->
### Copy Text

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

<!-- id: copy-url -->
### Copy URL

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

<!-- id: copy-image -->
### Copy Image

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

<!-- id: copy-multiple-items -->
### Copy Multiple Items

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

<!-- id: copy-multiple-representations -->
### Copy Multiple Representations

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

<!-- id: copy-partial-paste-content -->
### Copy Partial Paste Content

Two items, one of a type the sample's paste button does not accept. It prepares the pasteboard for [Paste Control](#paste-control): the button receives one item, not a partial failure.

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

<!-- id: copy-empty-error-1501 -->
### Copy Empty (error 1501)

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(ClipboardContent(items: []), scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1501
    }
}
```

<!-- id: copy-empty-representations-error-1502 -->
### Copy Empty Representations (error 1502)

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

<!-- id: copy-options -->
## Copy Options

`ClipboardCopyOptions(localOnly:)` decides whether the contents are offered to your other devices through Universal Clipboard.

<!-- id: localonly-defaults-to-true -->
### localOnly defaults to true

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

<!-- id: append -->
## Append

`append` adds items **to the pasteboard the ownership names**. It takes no scope of its own: the ownership carries it.

<!-- id: copy-then-append -->
### Copy Then Append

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

<!-- id: append-keeps-the-privacy-of-what-it-appends-to -->
### Append keeps the privacy of what it appends to

`append` takes no options. Appending to a `localOnly: true` copy does not republish the pasteboard: neither the original contents nor the appended item reach another device. Measured on 2026-09-03 with the same pairing as above.

<!-- id: append-with-lost-ownership-error-1511 -->
### Append with lost ownership (error 1511)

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

The error is the same whether your own app or another application took the pasteboard: the library reports that the ownership no longer holds, not who took it. `append` never succeeds silently after another app has written.

<!-- id: read-inspect -->
## Read / Inspect

<!-- id: read -->
### Read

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

<!-- id: read-data-for-one-type -->
### Read Data for one type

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

<!-- id: snapshot -->
### Snapshot

`snapshot` reports the types of each item and the change count.

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(scope: scope)
    logger.info("items=\(snapshot.itemTypes.count), changeCount=\(snapshot.changeCount)")
}
```

<!-- id: snapshot-with-a-type-filter -->
### Snapshot with a type filter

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

<!-- id: snapshot-with-an-empty-filter-error-1512 -->
### Snapshot with an empty filter (error 1512)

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

<!-- id: access-behavior -->
### Access Behavior

Synchronous. Reports the user's setting for this app's reads of the general pasteboard: `.default`, `.ask`, `.alwaysAllow` or `.alwaysDeny`, and `.unavailable` below macOS 15.4.

```swift
let behavior = try MacClipboardManager.shared.accessBehavior(scope: scope)
logger.info("behavior=\(behavior.rawValue, privacy: .public)")
```

The value differed between the macOS 15 and macOS 26 machines tested, so do not decide whether a read will ask on this value alone.

<!-- id: detect -->
## Detect

Detection requires **macOS 15.4 or later**. Below that the operations throw `detectionUnavailable` (1513) without reading anything. The patterns are `ClipboardDetectionPattern` values: `.probableWebURL`, `.probableWebSearch`, `.number`, `.links`, `.phoneNumbers`, `.emailAddresses`, `.postalAddresses`, `.calendarEvents`, `.shipmentTrackingNumbers`, `.flightNumbers` and `.moneyAmounts`.

The sample app first copies `See https://www.apple.com or write to support@example.com.` to the selected pasteboard, so that each detection has a fixed subject.

<!-- id: detect-patterns -->
### Detect Patterns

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

<!-- id: detect-values -->
### Detect Values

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

<!-- id: detect-metadata -->
### Detect Metadata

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

<!-- id: detect-with-no-patterns-error-1503 -->
### Detect with no patterns (error 1503)

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.detectPatterns([], scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1503
    }
}
```

<!-- id: cancel-a-detection-requestbox -->
### Cancel a detection (RequestBox)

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

<!-- id: observe -->
## Observe

<!-- id: start-observing -->
### Start Observing

Synchronous. `onEvent` runs on the main actor each time the pasteboard changes, with the scope and the new change count. Calling it again replaces the previous observation instead of failing.

```swift
try MacClipboardManager.shared.startObserving(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}
```

Observation pauses while your app is inactive and catches up when it returns: **three changes made while you were in the background arrive as one event**, because a pasteboard keeps no history of what it held. The pause begins when the app becomes inactive: an observation started while the app is already inactive runs until the app has been active once and becomes inactive again. A scope that cannot be resolved throws and leaves the observation that was running.

<!-- id: invalid-interval-error-1523 -->
### Invalid interval (error 1523)

The interval must be greater than 0 and at most 60 seconds.

```swift
do {
    try MacClipboardManager.shared.startObserving(scope: scope, interval: 0) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1523
}
```

<!-- id: stop-observing -->
### Stop Observing

Idempotent and non-throwing. Call it when the screen goes away; the manager is shared and would otherwise keep polling.

```swift
MacClipboardManager.shared.stopObserving()
```

<!-- id: several-receivers-changes -->
### Several receivers (changes)

`startObserving` manages one registration of `MacClipboardManager.shared.changes`, a hub that takes as many registrations as needed, each with its own scope and interval. A scope is polled at the shortest interval of its registrations. `stopObserving` removes only the registration of `startObserving`: the others keep receiving, and a change reaches a component that uses both twice.

```swift
let observation = try MacClipboardManager.shared.changes.add(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}

// Later
MacClipboardManager.shared.changes.remove(observation)
```

`add` throws as `startObserving` does (1523 for the interval). Removing an observation that was already removed does nothing.

<!-- id: check-foreground-change -->
### Check Foreground Change

Synchronous. Reports whether the pasteboard changed since this app last looked, and returns `true` on the first call for a scope.

```swift
let changed = try MacClipboardManager.shared.checkForegroundChange(scope: scope)
logger.info("changed=\(changed)")
```

**Use this instead of observation, not alongside it.** Both move the same mark, so while observation is running this returns `false` almost always: the poll has already seen the change and reported it. It compares change counts only; it does not look at whether the app is in the foreground.

<!-- id: paste-control -->
## Paste Control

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
    <img src="/images/macos/clipboard/Example_MacClipboardManager_PasteControl.webp" alt="Example_MacClipboardManager_PasteControl" width="400" />
</p>

What follows from how the system control behaves:

- **`acceptedTypes` is in priority order.** The first type an item can supply is the one loaded, so the same pasteboard always gives the same representation.
- **The button is general scope only.** It pastes from the system pasteboard whatever scope your other calls use.
- **The system hands the loader only what matches `acceptedTypes`.** An item whose type you did not accept never reaches you: pasting the content of [Copy Partial Paste Content](#copy-partial-paste-content) gives one item, not a partial failure.
- **The button does not follow the pasteboard.** It is not disabled when the pasteboard holds no type you accept. But a button made while the general pasteboard is empty is disabled, and stays so after something is copied (seen on macOS 15.8.3): make the view when the pasteboard holds something.
- **`timeout` covers the whole load.** An item still loading when it passes is a failure with `pasteLoadTimedOut` (1522); an item that cannot be loaded is `pasteLoadFailed` (1521).
- **Release the view on the main thread.** After that, `onPaste` is not called, and a load in progress is cancelled. If the last reference goes away on another thread while a result is being delivered on the main thread, that one result can still arrive.

<!-- id: invalid-type-identifier-error-1504 -->
### Invalid type identifier (error 1504)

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

<!-- id: clear -->
## Clear

`clear` empties the pasteboard and returns **the pasteboard's new change count**, which is what `clearContents()` reports. It is not a count of the items that were removed.

```swift
Task {
    let changeCount = try await MacClipboardManager.shared.clear(scope: scope)
    logger.info("changeCount=\(changeCount)")
}
```

<!-- id: error-handling -->
## Error Handling

Every operation that can fail throws `ClipboardError`, which carries an `errorCode` and an `errorMessage`, and is a `LocalizedError`. Branch on the case or the code, not on the message.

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

<!-- id: about-1514-and-1515 -->
### About 1514 and 1515

1514 comes when the user refuses the prompt of `detectValues`, and also, without any prompt, when `detectMetadata` cannot describe the content (plain text, for one). **Do not branch on 1514 alone.** Treat 1514 and 1515 the same way, as "the content could not be detected".

<!-- id: error-codes-you-will-not-see-from-ordinary-use -->
### Error codes you will not see from ordinary use

1506, 1507, 1509 and 1510 describe conditions the API can report but that an application cannot easily produce on purpose. They are listed so that a code you receive can be looked up, not because you need a branch for each. A pasteboard name that nobody created is not one of them: `read` finds an empty pasteboard there and reports no error.

<!-- id: c-abi -->
## C ABI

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

<!-- id: building -->
### Building

Add both xcframeworks to the app target and set both to "Embed & Sign": `MacLibraryCApi.framework` depends on `MacLibrary.framework`, and the two are one pair of the same version. The app does not need Swift code of its own. The minimum deployment target is macOS 15.0. See [Supported platform: macOS](index.md#supported-platform-macos-arm64-x86-64) for the steps and [C ABI](index.md#c-abi) for what all features share. Completions come through the main queue, so the app's main thread must run its run loop, as an AppKit app's does.

Include `<MacLibraryCApi/NativeToolkitC/Clipboard.h>`; it includes `Common.h`. To include `<NativeToolkitC/Clipboard.h>` instead, put `dist/{{release}}/mac/include` on the header search path; the same headers are there for a binding generator (ClangSharp, bindgen, ffigen). Objective-C with modules enabled can write `@import MacLibraryCApi;`. The headers are C99, ASCII, and include only `<stddef.h>` and `<stdint.h>`. The clipboard has no initialization function. The examples below leave out the `#include` lines.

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

`Common.h` also declares `ntk_string_list`, the list handle that the Windows C ABI returns. No macOS function returns one in 2.0.0; code shared across the OSes reads it the same way:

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

<!-- id: pasteboards -->
### Pasteboards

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

<!-- id: copying -->
### Copying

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

<!-- id: copy-options-appending-and-clearing -->
### Copy options, appending and clearing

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

<!-- id: reading -->
### Reading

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

<!-- id: detecting -->
### Detecting

The patterns are a bit set of `NTK_CLIPBOARD_PATTERN_*`. 0 is `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` and an unknown bit is `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`, both returned at once. Below macOS 15.4 the callback gets `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED`.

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

<!-- id: change-events -->
### Change events

`ntk_clipboard_add_change_listener_async` starts watching one pasteboard and is the C form of `changes.add`: every listener is a registration of its own, with its scope and interval, and a scope is polled at the shortest interval of its listeners. An interval of 0 is the default (0.5 seconds); a negative value, NaN or a value above 60 is `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`. As with the Swift API, polling pauses when the app becomes inactive, and changes made meanwhile arrive as one event when it returns; polling started while the app is already inactive is not paused.

An accepted call writes the listener to `out_listener` and later calls `done` once on the main thread, before the first event:

| `done` gets | Then |
|---|---|
| `NTK_CLIPBOARD_ERROR_NONE` | Events come until you remove the listener. `release` comes after the removal |
| An error, such as `NTK_CLIPBOARD_ERROR_UNAVAILABLE` (the scope cannot be resolved) | No events. `release` comes after `done` |
| `NTK_CLIPBOARD_ERROR_CANCELED` (removed before watching started) | No events. `release` comes after `done` |

Call `ntk_clipboard_listener_remove` once for every non-`NULL` `out_listener`, also after `done` reported a failure. Removed on the main thread, the listener gets no further events; removed from another thread, an event can still come until `release` runs, so free `user_data` in `release`.

`ntk_clipboard_check_foreground_change_async` compares the change count with the last check of the same scope, its own or a change listener's (it does not look at the foreground). **The first check of a scope gives 1.** Use it instead of a listener, not alongside one.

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

<!-- id: error-values -->
### Error values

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

Not returned on macOS: 2 (`NOT_INITIALIZED`), 5 (`OUT_OF_MEMORY`), 8, 11, 15, 16, 17, 19, 20, 21, 23, 25 and 26. 24 (`LOAD_FAILED`) and 28 (`TIMED_OUT`) are the C names of 1521 and 1522, which only the paste button reports, so they do not come from the C ABI either.

<!-- id: swift-api-equivalents -->
### Swift API equivalents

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
