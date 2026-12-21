---
title: "Notification Feature (macOS)"
sidebar:
  label: "Notification Feature"
  order: 12
---

Local notifications on macOS 15.0 and later. The macOS library 2.0.0 offers them through two public APIs over one implementation, and the sample app uses the Swift API.

| API | Names | Module / header | XCFramework |
|---|---|---|---|
| Swift API | `MacNotificationManager` | `import MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework` (with `mac-native-toolkit-{{lib.macos}}.xcframework`) |

- macOS 15.0 or later. Build the Swift API with Xcode 26.3 or later.
- The C ABI is described in [C ABI](#c-abi) at the end of this section.
- Coming from 1.x, read [Changes from 1.x](#changes-from-1x) and [Migrating the macOS library to 2.0.0](migrate-2-0.md).

<!-- id: macnotificationmanager -->
## MacNotificationManager

- `MacNotificationManager.shared` is the one manager of the process. It is `Sendable`, and every method may be called from any thread, except `installDelegate()`, `events` and `launchResponse()`, which are `@MainActor`.
- Events (a click on a notification, an action button, a reply) and the presentation of notifications while the app is active come through the system's notification delegate, so they need `installDelegate()` at launch (see [Setup](#setup)). Showing, scheduling, listing, removing, the badge, categories and the permission work without it.
- Every `completion` is called on the main queue, exactly once, and never inside the call. The completion types are `@MainActor @Sendable`, so a closure written in a SwiftUI view can use the view's state directly.
- The operations with a completion keep their 1.x form and report a `Result<_, NotificationDomainError>`. Each of them except `openNotificationSettings` also has an `async` form of the same name, which throws `NotificationDomainError` (typed throws): `requestPermission(options:presenter:)`, `getAuthorizationStatus()`, `hasPermission()`, `show`, `update`, `schedule`, `getScheduled()`, `getDelivered()`, `registerCategory`, `removeCategory(identifier:)` and `setBadgeCount`.
- The library adds the userInfo key `com.jonghyunkim.nativetoolkit` to every notification it adds, to tell its notifications from others. A userInfo of yours that uses the key is rejected (`invalidUserInfo`), and the key is removed from every userInfo the library hands back.
- Without the notification permission, the system reports success for `show`, `update` and `schedule` and shows nothing. Check `getAuthorizationStatus` or `hasPermission` first; the sample app checks the status before each of these calls and asks for the permission when it is missing. The C ABI does this check itself (see [C ABI](#c-abi)).
- In a process without an app bundle (a command line tool), the library does not touch the notification center: `installDelegate()` returns `.unavailable`, the operations with a completion fail with `unavailableInProcess`, and the removals without a completion do nothing.
- `setup()`, `onActionReceived`, `onTextInputActionReceived`, `setActionReceivedHandler(_:)`, `setTextInputActionReceivedHandler(_:)`, `NotificationPermissionHelper`, the use case types and `NotificationRepositoryImpl(center:)` remain with their behavior but are deprecated. This page uses their replacements.

<!-- id: changes-from-1x -->
## Changes from 1.x

| 1.x | 2.0.0 |
|---|---|
| `MacNotificationManager.shared.setup()` made the manager the `UNUserNotificationCenterDelegate`, replacing the app's delegate | `installDelegate()` on the main actor, in `main` or by `applicationWillFinishLaunching(_:)`. An internal delegate keeps the delegate set before it and forwards to it the notifications that are not the library's (see [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate)). `setup()` is deprecated and calls it (from another thread, in a later main-queue block) |
| `setActionReceivedHandler(_:)` / `setTextInputActionReceivedHandler(_:)` (`onActionReceived` / `onTextInputActionReceived`) | Handlers of `events` (see [Notification Events](#notification-events)). The old receivers are still called, in addition to the handlers: use one or the other |
| - | The system's request to show the app's own notification settings arrives as `NotificationEvent.openSettings`; the library opens nothing |
| Any userInfo was passed on | The key `com.jonghyunkim.nativetoolkit` is reserved (`invalidUserInfo`, 1105) |
| `registerCategory(_:)` set the categories of the notification center to those the library had registered | The library reads the categories of the notification center, changes only the one given, and writes them back: the host app's categories stay. Changes are applied in the order of the calls, and the completion comes after the change has been read back |
| `cancelScheduled`, `cancelAllScheduled`, `removeDelivered` and `removeAllDelivered` had no completion | They keep that form. A second form with a `completion` reports when the system's removal call has returned |
| `NotificationDomainError` cases carried a system `Error` | A system failure carries a `FailureDetail` (domain and code). Removed: `notificationNotFound` (1104), `removeFailed` (1202), `queryFailed` (1203) and `unknown` (1999). Added: `delegateNotInstalled` (1006), `unavailableInProcess` (1007), `notForeground` (1008) and `invalidUserInfo` (1105) (see [Error Cases](#error-cases)) |
| `requestPermission` reported a denial as `permissionDenied` | Unchanged. `requestPermission(options:presenter:completion:)` and its `async` form report a denial as `false` (see [Permission Request Forms](#permission-request-forms)) |
| Notifications scheduled or shown by 1.x | Listed and cancelled as before. Their responses reach `events` unless the delegate set before `installDelegate()` implements `didReceive`; then they go to that delegate |

The other 2.0.0 changes of the macOS library, such as the calls that need `await` in an `async` context, are in [Migrating the macOS library to 2.0.0](migrate-2-0.md).

<!-- id: setup -->
## Setup

Add `mac-native-toolkit-{{lib.macos}}.xcframework` to the app target (Embed & Sign) and `import MacLibrary`. Build with Xcode 26.3 or later.

<!-- id: installing-the-delegate -->
### Installing the Delegate

`installDelegate()` installs the library's `UNUserNotificationCenter` delegate. The library needs it to present its notifications while the app is active and to receive the user's responses.

- **On the main actor.** It is synchronous, never waits, does not need `NSApp`, and may be called more than once. It returns `.installed` the first time, `.alreadyInstalled` when nothing changed, `.reinstalled` when another object had replaced the library's delegate, and `.unavailable` in a process without an app bundle.
- **Before the launch ends.** Call it in `main`, in a SwiftUI `App.init`, or by `applicationWillFinishLaunching(_:)` of your application delegate (also one given with `@NSApplicationDelegateAdaptor`). Then a response that launched the app is classified as the launch response (see [Launch Response](#launch-response)). Installed later, from `applicationDidFinishLaunching(_:)` on, responses are still delivered, but none is the launch response.
- **Without it,** no event arrives: `events.add(_:)` and `launchResponse()` throw `NotificationDomainError.delegateNotInstalled`.
- **While the app is active,** the library presents the notifications it handles with `[.list, .banner, .sound, .badge]`.
- **The delegate set before it** (your own, or another component's) becomes the previous delegate, and receives the notifications that are not the library's (see [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate)). Set your own delegate before calling `installDelegate()`. The library holds the previous delegate weakly, as `UNUserNotificationCenter` holds its delegate: keep a strong reference to it in your app.
- **Do not replace `UNUserNotificationCenter.current().delegate` afterwards.** The library notices it and logs a warning, and its events and presentation stop. Calling `installDelegate()` again returns `.reinstalled` and puts the library in front of the object that replaced it, which becomes the only previous delegate.
- `MacNotificationManager.isDelegateInstalled` tells, on any thread, whether the delegate has been installed in this process.

The sample app installs it in `App.init`, after setting its own delegate:

```swift
import MacLibrary
import SwiftUI
import UserNotifications
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "MacLibraryExampleApp")

@main
struct MacLibraryExampleApp: App {
    init() {
        // The app's own delegate first: the library keeps it and forwards to it the
        // notifications the library did not make.
        UNUserNotificationCenter.current().delegate = SampleHostNotificationDelegate.shared
        // On the main actor, before the app finishes launching.
        let installed = MacNotificationManager.shared.installDelegate()
        logger.debug("[init] installDelegate: \(String(describing: installed), privacy: .public)")
        // Add the event handler here too, so that the response that launched the app reaches it.
        addEventHandler()
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}
```

An AppKit app calls it from its application delegate:

```swift
import AppKit
import MacLibrary

final class AppDelegate: NSObject, NSApplicationDelegate {
    func applicationWillFinishLaunching(_ notification: Notification) {
        _ = MacNotificationManager.shared.installDelegate()
    }
}
```

<!-- id: listening-at-launch -->
### Listening at Launch

`events` delivers `NotificationEvent.response` for a click on the body, an action button and a text input reply, and `NotificationEvent.openSettings` when the system asks the app to show its own notification settings.

```swift
extension MacLibraryExampleApp {
    func addEventHandler() {
        do {
            _ = try MacNotificationManager.shared.events.add { event in
                switch event {
                case .response(let response):
                    // response.notificationIdentifier, response.actionIdentifier,
                    // response.userText (a reply, or nil), response.userInfo, response.isLaunchResponse
                    if response.userText != nil {
                        // A text input reply: "reply" in the sample's category.
                    } else if response.actionIdentifier == UNNotificationDefaultActionIdentifier {
                        // A click on the body.
                    } else {
                        // An action button: "open" in the sample's category.
                    }
                case .openSettings(let notificationIdentifier):
                    // Show your own notification settings screen. notificationIdentifier is nil
                    // when the request did not come from a notification.
                    logger.debug("[event] openSettings: \(notificationIdentifier ?? "-", privacy: .private)")
                @unknown default:
                    break
                }
            }
        } catch {
            // NotificationDomainError.delegateNotInstalled: installDelegate() has not installed the delegate.
            logger.error("[init] events.add failed: \(String(describing: error), privacy: .public)")
        }
    }
}
```

`UNNotificationDefaultActionIdentifier` comes from `import UserNotifications`.

- Add and remove handlers on the main actor. Handlers are called on the main actor, after the system's delegate call has returned and before the library calls the system's completion handler.
- Every handler receives every event. While there is no handler, the library keeps up to 32 events (dropping the oldest, for the life of the process, never on disk) and hands them to the next handler inside `add(_:)`, in the order they arrived. A handler added at launch therefore receives the click that launched the app.
- `response.userInfo` is a `[String: String]` without the library's key. A value that is not a string (possible only in a notification the library did not make) is left out. The library never logs the reply or the userInfo values.

<!-- id: other-notifications-and-the-previous-delegate -->
### Other Notifications and the Previous Delegate

The library handles its own notifications (those with its key in the userInfo) and never shows them to the previous delegate. A notification without the key (one of your own, another component's, or one 1.x of the library added) goes to the previous delegate when that delegate implements the delegate method; otherwise the library handles it like its own. A push notification is never the library's.

| Delegate method | The previous delegate implements it | No previous delegate, or it does not implement it |
|---|---|---|
| `willPresent` | The previous delegate decides how it is presented | Presented with `[.list, .banner, .sound, .badge]` |
| `didReceive` | Goes to the previous delegate; no library event | Delivered to `events` as `.response` |
| `openSettingsFor` | Goes to the previous delegate | Delivered to `events` as `.openSettings` |

The sample app's own delegate presents its notification with `[.banner, .list]` and records its responses. Its **ShowHostNotification** button posts a notification without the library, which that delegate receives:

```swift
let content = UNMutableNotificationContent()
content.title = "Host Notification"
content.subtitle = "MacLibraryExample"
content.body = "Posted without the library"
content.userInfo = ["source": "host"]
let request = UNNotificationRequest(identifier: "mac-sample-host", content: content, trigger: nil)
UNUserNotificationCenter.current().add(request) { error in
    // The sample app's delegate presents it and receives its responses; no library event.
}
```

<!-- id: permission -->
## Permission

<!-- id: request-notification-permission -->
### Request Notification Permission

The 1.x form reports a denial as a failure: `permissionDenied` (1002), or `permissionRequestFailed` (1003) when the system reports the denial with an error (`UNError.notificationsNotAllowed`). Treat both as a denial, as the sample app does:

```swift
MacNotificationManager.shared.requestPermission { result in
    switch result {
    case .success:
        logger.debug("[requestPermission] granted")
    case .failure(let error):
        if error.errorCode == 1002 || error.errorCode == 1003 {
            // Denied. The dialog will not appear again: the user enables notifications in System Settings.
        } else {
            logger.error("[requestPermission] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
        }
    }
}
```

<p align="center">
    <img src="/images/macos/notification/Example_MacNotificationManager_RequestPermission.webp" alt="Example_MacNotificationManager_RequestPermission" width="400" />
</p>

- `options` defaults to `[.alert, .sound, .badge]`.
- The system asks in Notification Center, also while the app is in the background. The question is a notification: when Focus or the notification settings keep its banner from showing, the user may not notice it, and when the app quits before the user answers, the permission is denied.
- To receive a denial as `false` instead of an error, use `requestPermission(options:presenter:completion:)` or its `async` form (see [Permission Request Forms](#permission-request-forms)).

<!-- id: check-permission -->
### Check Permission

The sample app reads the status, and treats `authorized` and `provisional` as allowed:

```swift
MacNotificationManager.shared.getAuthorizationStatus { result in
    switch result {
    case .success(let status):
        let has = status == .authorized || status == .provisional
        logger.debug("[hasPermission] \(has, privacy: .public)")
    case .failure(let error):
        logger.error("[hasPermission] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

`hasPermission(completion:)` gives the same answer as a `Result<Bool, NotificationDomainError>`.

<!-- id: get-authorization-status -->
### Get Authorization Status

```swift
MacNotificationManager.shared.getAuthorizationStatus { result in
    switch result {
    case .success(let status):
        switch status {
        case .notDetermined, .denied, .authorized, .provisional, .unsupported:
            logger.debug("[authorizationStatus] \(String(describing: status), privacy: .public)")
        @unknown default:
            logger.debug("[authorizationStatus] unknown")
        }
    case .failure(let error):
        logger.error("[authorizationStatus] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

<!-- id: open-notification-settings -->
### Open Notification Settings

Opens the notification page of System Settings.

```swift
MacNotificationManager.shared.openNotificationSettings { result in
    if case .failure(let error) = result {
        // .openSettingsFailed when the system did not open the page.
        logger.error("[openNotificationSettings] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

<!-- id: reset-notification-permission-macos-263 -->
### Reset Notification Permission (macOS 26.3)

Use this procedure during development to reset a permission that was denied.

1. Open **System Settings** → **Notifications**.
2. **Right-click** the app in the list.
3. Select **"Reset Notifications..."**.
4. Press **"Reset Notifications"** in the confirmation dialog.
5. The permission dialog appears again at the next request.

<!-- id: show-notification -->
## Show Notification

Create a `NotificationContent` and call `show`. The request's identifier is `content.id`.

| Field | Rule |
|---|---|
| `id` | 1 to 128 characters of `A-Z`, `a-z`, `0-9`, `-` and `_` |
| `title` | 1 to 128 characters |
| `body` | Up to 1024 characters (optional) |
| `subtitle`, `categoryIdentifier` | Optional |
| `userInfo` | `[String: String]`, without the key `com.jonghyunkim.nativetoolkit` (optional) |
| `badge` | The badge the notification gives the app's icon; `nil` leaves it unchanged |

The sample app builds every content with the same helper:

```swift
NotificationContent(
    id: id,
    title: title,
    body: body,
    subtitle: "MacLibraryExample",
    categoryIdentifier: categoryId,
    userInfo: ["source": "MacLibraryExample", "id": id],
    badge: nil
)
```

`notificationId` is `"mac-sample-notification"`, `scheduledId` is `"mac-sample-scheduled"` and `categoryId` is `"mac-sample-category"`.

<!-- id: immediate -->
### Immediate

`trigger` defaults to `.immediate`.

```swift
let immediateId = "\(notificationId)-\(Int(Date().timeIntervalSince1970))"
let content = makeContent(id: immediateId, title: "Immediate Notification", body: "Displayed now")
MacNotificationManager.shared.show(content: content) { result in
    // .success(()) once the system has added the request.
}
```

<p align="center">
    <img src="/images/macos/notification/Example_MacNotificationManager_ShowImmediate.webp" alt="Example_MacNotificationManager_ShowImmediate" width="400" />
</p>

<!-- id: time-interval-trigger -->
### Time Interval Trigger

```swift
let content = makeContent(id: notificationId, title: "10s Notification", body: "Will be shown after 10 seconds")
MacNotificationManager.shared.show(
    content: content,
    trigger: .timeInterval(seconds: 10, repeats: false)
) { result in
    // .failure(.invalidTrigger) for a time interval below 1 second, or below 60 when repeating.
}
```

`NotificationTrigger.isValid` is `false` for a time interval that is not above 0 (NaN included) or below 60 seconds when repeating; `show`, `update` and `schedule` report such a trigger as `invalidTrigger` and add nothing. `show` and `schedule` also refuse a time interval below 1 second; `update` does not.

<!-- id: calendar-trigger -->
### Calendar Trigger

```swift
let content = makeContent(id: notificationId, title: "Calendar Notification", body: "Will be shown in one minute")
let components = calendarComponents(afterMinutes: 1)
MacNotificationManager.shared.show(
    content: content,
    trigger: .calendar(dateComponents: components, repeats: false)
) { result in
}
```

`calendarComponents(afterMinutes:)` of the sample app returns the year, month, day, hour and minute of one minute from now, with `second` set to 0. A calendar trigger without components is accepted but never fires.

<!-- id: update-cancel-and-remove -->
## Update, Cancel and Remove

`update` adds a request with the same identifier, which replaces the pending one and the delivered one. The request's identifier is `content.id`: pass the same value as `identifier`.

```swift
let content = makeContent(id: notificationId, title: "Updated Notification", body: "This content was updated")
MacNotificationManager.shared.update(
    identifier: notificationId,
    content: content,
    trigger: .immediate
) { result in
}
```

<p align="center">
    <img src="/images/macos/notification/Example_MacNotificationManager_UpdateById.webp" alt="Example_MacNotificationManager_UpdateById" width="400" />
</p>

The removals return at once, without a completion:

```swift
// A pending request, and every pending request.
MacNotificationManager.shared.cancelScheduled(identifier: notificationId)
MacNotificationManager.shared.cancelAllScheduled()

// A delivered notification, and every delivered notification.
MacNotificationManager.shared.removeDelivered(identifier: notificationId)
MacNotificationManager.shared.removeAllDelivered()
```

- `cancelAllScheduled` and `removeAllDelivered` also remove what the host app scheduled or delivered itself.
- Each removal also has a form with a `completion`, called after the system's removal call has returned. It tells the order of the calls, not that the system has applied the removal: to add a request after a removal, add it from the completion. Without an app bundle it reports `unavailableInProcess`.

```swift
MacNotificationManager.shared.cancelScheduled(identifier: notificationId) { result in
    // .success(()) after the removal call; then add the next request from here.
}
```

<!-- id: scheduled-notifications -->
## Scheduled Notifications

`schedule` takes a `.timeInterval` or `.calendar` trigger; `.immediate` fails with `invalidTrigger`.

```swift
let content = makeContent(id: scheduledId, title: "Scheduled Notification", body: "Scheduled in 10 seconds")
MacNotificationManager.shared.schedule(
    content: content,
    trigger: .timeInterval(seconds: 10, repeats: false)
) { result in
}
```

```swift
let content = makeContent(id: scheduledId, title: "Scheduled Calendar", body: "Scheduled by calendar")
let components = calendarComponents(afterMinutes: 1)
MacNotificationManager.shared.schedule(
    content: content,
    trigger: .calendar(dateComponents: components, repeats: false)
) { result in
}
```

A request with the identifier of a pending one replaces it.

<!-- id: cancel-scheduled -->
### Cancel Scheduled

```swift
MacNotificationManager.shared.cancelScheduled(identifier: scheduledId)
MacNotificationManager.shared.cancelAllScheduled()
```

<!-- id: query -->
## Query

```swift
MacNotificationManager.shared.getScheduled { result in
    switch result {
    case .success(let items):
        // ScheduledNotification: identifier, title, body, trigger
        let ids = items.map { $0.identifier }.joined(separator: ", ")
        logger.debug("[getScheduled] count=\(items.count), ids=[\(ids, privacy: .private)]")
    case .failure(let error):
        logger.error("[getScheduled] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}

MacNotificationManager.shared.getDelivered { result in
    switch result {
    case .success(let items):
        // ActiveNotification: identifier, title, body, date
        let ids = items.map { $0.identifier }.joined(separator: ", ")
        logger.debug("[getDelivered] count=\(items.count), ids=[\(ids, privacy: .private)]")
    case .failure(let error):
        logger.error("[getDelivered] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

<!-- id: badge -->
## Badge

```swift
MacNotificationManager.shared.setBadgeCount(1) { result in
    // .failure(.setBadgeFailed) when the system did not set it.
}

// 0 removes the badge.
MacNotificationManager.shared.setBadgeCount(0) { result in
}
```

The sample app checks the permission before both calls, as before `show`.

<!-- id: category-and-actions -->
## Category and Actions

<!-- id: register-category -->
### Register Category

A category gives a notification its action buttons. `isForeground: true` brings the app to the front; `isTextInput: true` asks for a reply, with `textInputPlaceholder`.

```swift
let category = NotificationCategory(
    id: categoryId,
    actions: [
        NotificationAction(id: "open", title: "Open", isForeground: true),
        NotificationAction(id: "reply", title: "Reply", isTextInput: true, textInputPlaceholder: "MacLibraryExample reply")
    ]
)
MacNotificationManager.shared.registerCategory(category) { result in
    switch result {
    case .success:
        // Registered. Send a notification, hover over its banner and click Options (▼) to see Open / Reply.
        break
    case .failure(let error):
        // .invalidCategory: an id that is not 1 to 64 characters, or the change was not seen when the
        // categories were read back (error.isCategoryNotReadBack; it may still be applied).
        logger.error("[registerCategory] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

A notification shows the actions of the category named by its `categoryIdentifier`: every content of the sample app uses `"mac-sample-category"`.

<p align="center">
    <img src="/images/macos/notification/Example_MacNotificationManager_RegisterCategory.webp" alt="Example_MacNotificationManager_RegisterCategory" width="400" />
</p>

- A category with the same identifier is replaced; the other categories stay, the host app's included.
- Changes are applied in the order of the calls. The completion comes after the categories have been read back: post the notifications that use the category from there.

<!-- id: remove-category -->
### Remove Category

```swift
MacNotificationManager.shared.removeCategory(identifier: categoryId) { result in
    // .failure(.invalidCategory) for an empty identifier.
}
```

<!-- id: notification-events -->
## Notification Events

<!-- id: adding-and-removing-handlers -->
### Adding and Removing Handlers

`MacNotificationManager.shared.events` is a `NotificationEventHub` (see [Listening at Launch](#listening-at-launch)). `add(_:)` returns a `NotificationEventRegistration`; pass it to `remove(_:)` when the handler is no longer needed.

```swift
@MainActor
final class NotificationEventObserver {
    private var registration: NotificationEventRegistration?

    func start() throws(NotificationDomainError) {
        registration = try MacNotificationManager.shared.events.add { event in
            // On the main actor.
        }
    }

    func stop() {
        if let registration {
            // At once: the handler receives no more events, also none of the current delivery.
            MacNotificationManager.shared.events.remove(registration)
        }
        registration = nil
    }
}
```

- A second `remove(_:)` of the same registration does nothing.
- A handler that removes itself while kept events are handed to it passes the rest to the oldest remaining handler; with none left, they are kept again.
- The deprecated receivers (`onActionReceived`, `onTextInputActionReceived`) are not handlers: they neither take the kept events nor stop the library from keeping them. Using both, an event arrives twice.

<!-- id: launch-response -->
### Launch Response

`launchResponse()` returns the response that launched the app, or `nil`.

```swift
do throws(NotificationDomainError) {
    if let response = try MacNotificationManager.shared.launchResponse() {
        // The same response also reaches events, with isLaunchResponse true.
        logger.debug("[launchResponse] actionId: \(response.actionIdentifier, privacy: .public)")
    }
} catch {
    // .delegateNotInstalled before installDelegate().
}
```

- The launch response is the first response of the process, when it arrived before the app first became active and the library handled it (not the previous delegate).
- It is classified only when `installDelegate()` was called in `main` or by `applicationWillFinishLaunching(_:)`; otherwise `launchResponse()` is always `nil`. Right after the launch it can still be `nil` before the response has arrived: rely on the handler of `events` and `isLaunchResponse`.

<!-- id: errors-and-async-forms -->
## Errors and async Forms

<!-- id: async-forms -->
### async Forms

The `async` forms throw `NotificationDomainError` only (typed throws), so a `catch` can switch over the cases:

```swift
Task {
    do throws(NotificationDomainError) {
        let content = makeContent(id: notificationId, title: "Immediate Notification", body: "Displayed now")
        try await MacNotificationManager.shared.show(content: content, trigger: .immediate)
        let scheduled = try await MacNotificationManager.shared.getScheduled()
        logger.debug("[getScheduled] count=\(scheduled.count)")
    } catch {
        switch error {
        case .invalidContent, .invalidTrigger, .invalidUserInfo:
            // The content or the trigger: nothing was added.
            break
        case .addFailed(let detail):
            // The system did not add the request (detail.domain, detail.code).
            logger.error("[show] addFailed: \(detail.domain, privacy: .public) \(detail.code)")
        case .unavailableInProcess:
            // A process without an app bundle.
            break
        default:
            logger.error("[show] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
        }
    }
}
```

`openNotificationSettings` has no `async` form. A removal without a completion has none either.

<!-- id: permission-request-forms -->
### Permission Request Forms

| Form | A denial | Foreground |
|---|---|---|
| `requestPermission(options:completion:)` (1.x) | `.failure(.permissionDenied)`, or `.failure(.permissionRequestFailed)` when the system reports the denial as an error | Not checked |
| `requestPermission(options:presenter:completion:)` and its `async` form | `.success(false)` / `false` | Checked only for `presenter: .foreground`, which fails with `notForeground` while the app is not active |

```swift
Task {
    do throws(NotificationDomainError) {
        let granted = try await MacNotificationManager.shared.requestPermission(options: [.alert, .sound, .badge], presenter: .applicationModal)
        logger.debug("[requestPermission] granted: \(granted, privacy: .public)")
    } catch {
        // .permissionRequestFailed(underlying:) when the request itself failed (not a denial).
    }
}
```

- The request is always handed to the system, also when the user has already decided, so that options added later can be requested; the result is the system's answer.
- The system sends `.openSettings` events only to an app that asked for `.providesAppNotificationSettings`.

<!-- id: error-cases -->
### Error Cases

`NotificationDomainError` (`errorCode` is the number below; `errorMessage` is a fixed English sentence):

| Code | Case | When |
|---|---|---|
| 1001 | `unsupportedOS(minimum:)` | The OS is older than macOS 15.0 |
| 1002 | `permissionDenied` | The 1.x `requestPermission` reports a denial that came without an error |
| 1003 | `permissionRequestFailed(underlying:)` | The permission request failed with a system error. The system also reports a denial this way (`UNError.notificationsNotAllowed`): the 1.x `requestPermission` passes it on as 1003 |
| 1006 | `delegateNotInstalled` | `events.add(_:)` or `launchResponse()` before `installDelegate()` |
| 1007 | `unavailableInProcess` | A process without an app bundle: the notification center was not touched |
| 1008 | `notForeground` | `presenter: .foreground` while the app was not active |
| 1101 | `invalidContent(reason:)` | An `id`, `title` or `body` outside the rules of [Show Notification](#show-notification) |
| 1102 | `invalidTrigger(reason:)` | A time interval not above 0 or below 60 when repeating; below 1 second for `show` and `schedule`; `.immediate` for `schedule` |
| 1103 | `invalidCategory(reason:)` | A category id that is not 1 to 64 characters, an empty identifier for `removeCategory`, or a change not seen when the categories were read back (`isCategoryNotReadBack`) |
| 1105 | `invalidUserInfo` | The userInfo uses the key `com.jonghyunkim.nativetoolkit` |
| 1201 | `addFailed(underlying:)` | The system did not add the request (`show`, `update`, `schedule`) |
| 1204 | `setBadgeFailed(underlying:)` | The system did not set the badge count |
| 1205 | `openSettingsFailed(underlying:)` | The system did not open the settings page |

`FailureDetail` carries the `NSError` domain and code that the system reported. Cases can be added in a later version. The library is built with library evolution, so a `switch` over its enums needs an `@unknown default` branch even when it lists every case.

<!-- id: not-verified -->
## Not verified

These have not been checked in 2.0.0. Do not rely on them without trying them in your app.

- The badge on the Dock icon after `setBadgeCount`. The call and its result were checked; the icon needs a person to look, and that has not been done.
- A text reply typed into the banner on macOS 26. The tests could not operate the banner there; on macOS 15 it was checked.

<!-- id: c-abi -->
## C ABI

- The same notifications for C, and for any language that can call a C library (C#, Rust, Dart, Go and others). The functions are in `MacLibraryCApi.framework` in `mac-native-toolkit-capi-{{lib.macos}}.xcframework`, which calls the Swift API: add both `mac-native-toolkit-capi-{{lib.macos}}.xcframework` and `mac-native-toolkit-{{lib.macos}}.xcframework` of the same version to the app target (Embed & Sign). The headers are `<NativeToolkitC/Common.h>` and `<NativeToolkitC/Notification.h>` (from the framework, `<MacLibraryCApi/NativeToolkitC/Notification.h>`; also in `dist/{{release}}/mac/include/NativeToolkitC/`). The requirements and the steps to add the XCFrameworks are in [Supported platform: macOS](index.md#supported-platform-macos-arm64-x86-64), and the rules common to every feature in [C ABI](index.md#c-abi), on the manual top.
- **The delegate.** Events and the presentation while the app is active need `ntk_notification_install`, called by the host's native code on the main thread before the launch ends: in `main`, or by `applicationWillFinishLaunching:`, as `installDelegate()` in [Installing the Delegate](#installing-the-delegate). It does not need `NSApp`. It is the only function that must be called on the main thread, and it checks the thread first: elsewhere it returns `NTK_NOTIFICATION_ERROR_WRONG_THREAD` at once and does nothing, also in a process without an app bundle. On the main thread in a process without an app bundle it returns `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED`. The C ABI and the Swift API install the same delegate, so either may be called, or both. Until it has been installed, the two `_add_*_listener` functions and `ntk_notification_get_launch_response_async` return `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED`; the other functions work. The rules for the previous delegate are those of [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate).
- **Threads.** Every other function may be called from any thread, and none waits for the main thread. Completions, events and the `release` of an accepted call are called on the main thread, never inside the call when it was made on the main thread. Called from another thread, a completion may come before the function returns, so match completions by `user_data`.
- **`release`.** `NTK_NOTIFICATION_ERROR_NONE` from a function with a completion callback means accepted: the callback then comes exactly once while the process lives, and `release` (when not `NULL`) after it. A listener (`ntk_notification_add_interaction_listener`, `ntk_notification_add_settings_request_listener`) gets zero or more events until it is removed, and its `release` comes after the removal. Any other value means rejected: the callback is not called, and `release` has already been called on your thread before the function returned. A `NULL` callback is rejected. After removing a listener from another thread, events can still come until its `release`: free `user_data` there.
- **No app bundle.** Every function that can reach the notification center (all but the readers, the `_free` functions, the content setters and `ntk_notification_listener_remove`) returns `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` in a process without an app bundle, before any other check. `ntk_notification_install` checks the thread before that.
- **The content builder** (`ntk_notification_content`) copies what its setters receive and is not thread-safe. The operations copy the content, so it may be freed or changed after the call returns. `_free(NULL)` does nothing.
- **Limits of macOS.** `ntk_notification_content_create` rejects an empty id or title with `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`. An id that is not 1 to 128 characters of `A-Z`, `a-z`, `0-9`, `-` and `_`, a title above 128 characters and a body above 1024 characters are accepted by the builder and complete `show` and `schedule` with `INVALID_PARAMETER` (without the permission, `PERMISSION_DENIED` comes first). `ntk_notification_update_async` does not use the content's id: its `identifier` argument is the notification's identifier (`NULL` or `""` is `INVALID_PARAMETER` from the call), and an `identifier` outside the rules above, or a title or body above the limits, completes it with `INVALID_PARAMETER`. A category id is 1 to 64 characters.
- **Structs.** A zero-filled struct with `struct_size` set to `sizeof` the struct is the default, and the `reserved` fields must be 0. A zero-filled `ntk_notification_trigger` is a `TIME_INTERVAL` trigger of 0 seconds, which is rejected: set `kind` and the fields of the kind you use. A `NULL` trigger is `IMMEDIATE`. A value out of range, an unknown bit, an empty identifier where one is required, or a bad `struct_size` returns `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`; nonzero bytes beyond the struct this version knows return `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED`. The flags of `ntk_notification_trigger` and `ntk_notification_action` are `uint8_t`.
- **Strings** are NUL-terminated UTF-8 and checked strictly: invalid UTF-8 is `INVALID_PARAMETER`. Returned text stays valid until its handle is freed. `out_size` may be `NULL`.
- **Identifiers with U+0000.** A notification whose identifier contains U+0000, which only code outside the library can create, is untested and not supported: the identifier the C ABI hands out for it may not remove or replace it.
- **Permission check.** Unlike the Swift API, `ntk_notification_show_async`, `_update_async` and `_schedule_async` read the permission first: when the status is not authorized or provisional, they complete with `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` and add nothing (`update` replaces nothing). A status that changes right after the check is not caught.
- **The permission request** needs no foreground: the system asks in Notification Center. The question is a notification: under Focus, or with banners turned off, the user may not notice it, and when the app quits before the user answers, the permission is denied. A denial completes with `NTK_NOTIFICATION_ERROR_NONE` and the value 0.
- **`system_code`** and `ntk_last_system_code()` are always 0 on macOS.
- **Callbacks must not throw** (a C++ or C# exception, or a Rust panic, must not leave a callback) and must not block the main thread for long. Enumerations can grow: write a `default` branch.

<!-- id: installing-the-delegate-and-receiving-events -->
### Installing the delegate and receiving events

```c
static void NTK_CALL on_interaction(void* user_data, ntk_notification_interaction* event)
{
    /* On the main thread. The event is yours: free it, now or later. */
    size_t id_size = 0;
    const char* notification_id = ntk_notification_interaction_notification_id(event, &id_size);
    const char* action_id = ntk_notification_interaction_action_id(event, NULL);
    const char* user_text = ntk_notification_interaction_user_text(event, NULL);       /* NULL unless a text input action */
    const char* user_info = ntk_notification_interaction_user_info_json(event, NULL);  /* a JSON object of strings */
    int32_t launched_the_app = ntk_notification_interaction_is_launch(event);
    if (user_text != NULL) {
        /* A reply ("" for an empty one): "reply" in the sample's category. */
    } else if (action_id != NULL && strcmp(action_id, "com.apple.UNNotificationDefaultActionIdentifier") == 0) {
        /* A click on the body. */
    } else {
        /* An action button: "open" in the sample's category. */
    }
    (void)user_data; (void)notification_id; (void)user_info; (void)launched_the_app;
    ntk_notification_interaction_free(event);
}

static void NTK_CALL on_settings_request(void* user_data, ntk_notification_settings_request* request)
{
    /* The system asked the app to show its own notification settings. */
    const char* notification_id = ntk_notification_settings_request_notification_id(request, NULL);
    if (notification_id == NULL) {
        /* The request did not come from a notification. */
    }
    (void)user_data;
    ntk_notification_settings_request_free(request);
}

static void NTK_CALL on_launch_response(void* user_data, ntk_notification_error error, uint32_t system_code,
                                        ntk_notification_interaction* response)
{
    /* NULL when no response launched the app, or none has arrived yet. */
    if (error == NTK_NOTIFICATION_ERROR_NONE && response != NULL) {
        /* The same response also reaches the interaction listener, with is_launch set. */
    }
    (void)user_data; (void)system_code;
    ntk_notification_interaction_free(response);   /* does nothing for NULL */
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* Called exactly once per accepted registration, after its last callback. */
    (void)user_data;
}

/* The host's launch code, on the main thread: in main before NSApplicationMain, or in
   applicationWillFinishLaunching:. */
ntk_notification_error error = ntk_notification_install();
if (error == NTK_NOTIFICATION_ERROR_WRONG_THREAD) {
    return;   /* Not on the main thread: nothing was installed. */
}
if (error == NTK_NOTIFICATION_ERROR_NOT_SUPPORTED) {
    return;   /* No app bundle (a command line tool): notifications are unavailable. */
}

/* Add the listeners during the launch too. Until the first C listener is added, the library keeps
   the last 32 events of both kinds together (none when a Swift handler of events already takes
   them), the click that launched the app among them, and hands them over at that first add. From
   then on, events of a kind that come while no listener of that kind is active are kept, the last
   32 of each kind, for the next listener of that kind. */
ntk_notification_listener* interactions = NULL;
error = ntk_notification_add_interaction_listener(&on_interaction, NULL, &release_user_data, &interactions);
ntk_notification_listener* settings_requests = NULL;
error = ntk_notification_add_settings_request_listener(&on_settings_request, NULL, &release_user_data,
                                                       &settings_requests);
if (error == NTK_NOTIFICATION_ERROR_NOT_INITIALIZED) {
    /* ntk_notification_install has not installed the delegate. */
}

/* Where a listener cannot be registered yet, ask for the launch response instead. */
error = ntk_notification_get_launch_response_async(&on_launch_response, NULL, &release_user_data);

/* No longer interested. From the main thread no event reaches the callback afterwards; from
   another thread events may still come until release_user_data. The handle is invalid now. */
ntk_notification_listener_remove(interactions);
ntk_notification_listener_remove(settings_requests);
```

`action_id` is the raw identifier: the category's action, or the system's `com.apple.UNNotificationDefaultActionIdentifier` for a click on the body. The userInfo JSON holds string values only, without the library's key.

<!-- id: the-permission-and-settings -->
### The permission and settings

```c
static void NTK_CALL on_permission(void* user_data, ntk_notification_error error, uint32_t system_code,
                                   int32_t granted)
{
    if (error == NTK_NOTIFICATION_ERROR_NONE) {
        /* granted is 1 or 0: a denial is NONE with 0. */
    } else if (error == NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED) {
        /* The request itself failed. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL on_status(void* user_data, ntk_notification_error error, uint32_t system_code,
                               ntk_notification_authorization_status status)
{
    /* A failed completion's status is NOT_DETERMINED. */
    switch (status) {
    case NTK_NOTIFICATION_STATUS_NOT_DETERMINED:
    case NTK_NOTIFICATION_STATUS_DENIED:
    case NTK_NOTIFICATION_STATUS_AUTHORIZED:
    case NTK_NOTIFICATION_STATUS_PROVISIONAL:
    case NTK_NOTIFICATION_STATUS_UNSUPPORTED:
    default:
        break;
    }
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL on_settings_opened(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED) {
        /* The system did not open the page. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0 asks for ALERT, SOUND and BADGE. The request is always handed to the system, so an option
   added later is requested too. */
ntk_notification_permission_options options = NTK_NOTIFICATION_PERMISSION_ALERT | NTK_NOTIFICATION_PERMISSION_SOUND
                                            | NTK_NOTIFICATION_PERMISSION_BADGE
                                            | NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS;
ntk_notification_error error = ntk_notification_request_permission_async(options, &on_permission, NULL,
                                                                         &release_user_data);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    /* Rejected (an unknown bit): on_permission is not called, release_user_data already was. */
}

/* 1 for authorized and provisional, 0 otherwise. */
error = ntk_notification_has_permission_async(&on_permission, NULL, &release_user_data);
error = ntk_notification_get_authorization_status_async(&on_status, NULL, &release_user_data);

/* The notification page of System Settings. */
error = ntk_notification_open_settings_async(&on_settings_opened, NULL, &release_user_data);

uint32_t system_code = ntk_last_system_code();   /* always 0 on macOS */
```

The settings request listener receives requests only when the app asked for `NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS`.

<!-- id: the-content-builder-showing-and-scheduling -->
### The content builder, showing and scheduling

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_PERMISSION_DENIED) {
        /* No permission: nothing was added (and update replaced nothing). */
    } else if (error == NTK_NOTIFICATION_ERROR_INVALID_PARAMETER) {
        /* The id, the title or the body is outside the limits of macOS: nothing was added. */
    } else if (error == NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED) {
        /* The system did not add the request. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* The content: the id and the title are required and not empty. */
ntk_notification_content* content = NULL;
if (ntk_notification_content_create("mac-sample-notification", "Immediate Notification", &content)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_content_set_body(content, "Displayed now");
ntk_notification_content_set_subtitle(content, "MacLibraryExample");    /* NULL removes it */
ntk_notification_content_set_category(content, "mac-sample-category");  /* NULL or "" removes it */
/* String values; the same key replaces the entry. "com.jonghyunkim.nativetoolkit" is rejected. */
ntk_notification_content_add_user_info(content, "source", "MacLibraryExample");
ntk_notification_content_add_user_info(content, "id", "mac-sample-notification");
ntk_notification_content_set_badge(content, -1);                        /* 0 or more; -1: not set */

/* Now: a NULL trigger is IMMEDIATE. The request's identifier is the content's id. */
ntk_notification_error error = ntk_notification_show_async(content, NULL, &on_done, NULL, &release_user_data);

/* In 10 seconds: at least 1, and 60 or more when repeating. */
ntk_notification_trigger trigger;
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL;
trigger.seconds = 10.0;
error = ntk_notification_show_async(content, &trigger, &on_done, NULL, &release_user_data);
ntk_notification_content_free(content);

/* Every Monday at 9:00. Only the fields whose bits are set are read; weekday 1 is Sunday. */
ntk_notification_content* scheduled = NULL;
if (ntk_notification_content_create("mac-sample-scheduled", "Scheduled Calendar", &scheduled)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(scheduled, "Scheduled by calendar");
    memset(&trigger, 0, sizeof trigger);
    trigger.struct_size = (uint32_t)sizeof trigger;
    trigger.kind = NTK_NOTIFICATION_TRIGGER_CALENDAR;
    trigger.calendar_fields = NTK_NOTIFICATION_CALENDAR_WEEKDAY | NTK_NOTIFICATION_CALENDAR_HOUR
                            | NTK_NOTIFICATION_CALENDAR_MINUTE;
    trigger.weekday = 2;
    trigger.hour = 9;
    trigger.minute = 0;
    trigger.repeats = 1;
    /* schedule takes TIME_INTERVAL or CALENDAR: IMMEDIATE and NULL are INVALID_PARAMETER. */
    error = ntk_notification_schedule_async(scheduled, &trigger, &on_done, NULL, &release_user_data);
    ntk_notification_content_free(scheduled);
}

/* Replace "mac-sample-notification" (or add it); NULL trigger: now. The identifier is the first
   argument, and the content's id is not used. */
ntk_notification_content* updated = NULL;
if (ntk_notification_content_create("mac-sample-notification", "Updated Notification", &updated)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(updated, "This content was updated");
    error = ntk_notification_update_async("mac-sample-notification", updated, NULL, &on_done, NULL,
                                          &release_user_data);
    ntk_notification_content_free(updated);
}
```

A trigger out of range (seconds not finite or not above 0, below 1 without repeating or below 60 when repeating, a calendar trigger without fields, a field out of range: month 1-12, day 1-31, hour 0-23, minute and second 0-59, weekday 1-7) returns `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` from the call, before anything is added.

<!-- id: removing-and-listing -->
### Removing and listing

```c
static void NTK_CALL on_list(void* user_data, ntk_notification_error error, uint32_t system_code,
                             ntk_notification_list* list)
{
    /* list is NULL unless error is NONE. The list is yours: free it. */
    size_t count = (error == NTK_NOTIFICATION_ERROR_NONE) ? ntk_notification_list_count(list) : 0;
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* identifier = ntk_notification_list_identifier_at(list, i, NULL);
        const char* title = ntk_notification_list_title_at(list, i, NULL);
        const char* body = ntk_notification_list_body_at(list, i, NULL);          /* NULL: none */
        int64_t delivered_at = ntk_notification_list_date_millis_at(list, i);     /* 0 when scheduled */
        (void)identifier; (void)title; (void)body; (void)delivered_at;
    }
    (void)user_data; (void)system_code;
    ntk_notification_list_free(list);
}

static void NTK_CALL on_removed(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    /* After the system's removal call returned. To add a request after a removal, add it from here. */
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* Pending requests and delivered notifications: no userInfo, no trigger. */
ntk_notification_error error = ntk_notification_get_scheduled_async(&on_list, NULL, &release_user_data);
error = ntk_notification_get_delivered_async(&on_list, NULL, &release_user_data);

/* "" removes nothing and completes with NONE; NULL is INVALID_PARAMETER. */
error = ntk_notification_cancel_scheduled_async("mac-sample-scheduled", &on_removed, NULL, &release_user_data);
error = ntk_notification_remove_delivered_async("mac-sample-notification", &on_removed, NULL, &release_user_data);

/* These also remove what the host app scheduled or delivered itself. */
error = ntk_notification_cancel_all_scheduled_async(&on_removed, NULL, &release_user_data);
error = ntk_notification_remove_all_delivered_async(&on_removed, NULL, &release_user_data);
```

`ntk_notification_list_date_millis_at` is in milliseconds since 1970 (negative before 1970), and 0 for a scheduled notification or an index out of range.

<!-- id: the-badge-and-categories -->
### The badge and categories

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED) {
        /* The system did not set the badge count. */
    } else if (error == NTK_NOTIFICATION_ERROR_STORAGE_FAILED) {
        /* The category change was not seen when the categories were read back; it may still be applied. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0 removes the badge; a negative count is INVALID_PARAMETER. */
ntk_notification_error error = ntk_notification_set_badge_count_async(1, &on_done, NULL, &release_user_data);

/* The sample's category: Open (brings the app to the front) and Reply (text input). Every
   element of an array has the same struct_size. */
ntk_notification_action actions[2];
memset(actions, 0, sizeof actions);
actions[0].struct_size = (uint32_t)sizeof actions[0];
actions[0].id = "open";
actions[0].title = "Open";
actions[0].is_foreground = 1;
actions[1].struct_size = (uint32_t)sizeof actions[1];
actions[1].id = "reply";
actions[1].title = "Reply";
actions[1].is_text_input = 1;
actions[1].text_input_placeholder = "MacLibraryExample reply";   /* only with is_text_input */

ntk_notification_category category;
memset(&category, 0, sizeof category);
category.struct_size = (uint32_t)sizeof category;
category.id = "mac-sample-category";   /* 1 to 64 characters */
category.actions = actions;
category.action_count = 2;

/* Applied in the order of the calls, replacing a category with the same id; the others stay.
   The callback comes after the categories were read back: post the notifications that use it from there. */
error = ntk_notification_register_category_async(&category, &on_done, NULL, &release_user_data);

/* "" removes nothing and completes with NONE; above 64 characters is INVALID_PARAMETER. */
error = ntk_notification_remove_category_async("mac-sample-category", &on_done, NULL, &release_user_data);
```

<!-- id: error-values-and-the-swift-api -->
### Error values and the Swift API

`ntk_notification_error`. Values 0 to 5 mean the same in every feature of the macOS C ABI. The header declares every value from 0 to 20; the notification functions of macOS never return 5 to 9, 11, 12, 14 and 17.

| Value | Name | When |
|---|---|---|
| 0 | `NTK_NOTIFICATION_ERROR_NONE` | Success; from a function with a callback, accepted |
| 1 | `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` | A bad argument: `NULL`, invalid UTF-8, an empty identifier, a value out of range, an unknown bit, a wrong `struct_size` or nonzero `reserved`, the reserved userInfo key, an invalid trigger; in a completion, the limits of macOS for the content and the category |
| 2 | `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` | A listener or the launch response before `ntk_notification_install` (or `installDelegate()`) |
| 3 | `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` | A process without an app bundle, an OS older than macOS 15.0, or a struct with nonzero values in a part this version does not know |
| 4 | `NTK_NOTIFICATION_ERROR_UNKNOWN` | Any other failure (the detail is in the log) |
| 10 | `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` | `show`, `update` or `schedule` without the permission |
| 13 | `NTK_NOTIFICATION_ERROR_STORAGE_FAILED` | A category change was not seen when the categories were read back (it may still be applied) |
| 15 | `NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED` | The system did not open the settings page |
| 16 | `NTK_NOTIFICATION_ERROR_WRONG_THREAD` | `ntk_notification_install` off the main thread (its return value only) |
| 18 | `NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED` | The system did not add the request |
| 19 | `NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED` | The system did not set the badge count |
| 20 | `NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED` | The permission request itself failed (not a denial) |

| Swift API | C ABI |
|---|---|
| `MacNotificationManager.shared` | - (the functions need no manager) |
| `installDelegate()` / `isDelegateInstalled` | `ntk_notification_install` (`NONE` for `.installed`, `.alreadyInstalled` and `.reinstalled`) / - |
| `NotificationContent` | `ntk_notification_content_create` and its setters |
| `NotificationTrigger` | `ntk_notification_trigger` (`NULL` is `IMMEDIATE`) |
| `NotificationAction` / `NotificationCategory` | `ntk_notification_action` / `ntk_notification_category` |
| `show` / `update` / `schedule` | `ntk_notification_show_async` / `_update_async` / `_schedule_async` (with the permission check) |
| `cancelScheduled` / `cancelAllScheduled` (with a completion) | `ntk_notification_cancel_scheduled_async` / `_cancel_all_scheduled_async` |
| `removeDelivered` / `removeAllDelivered` (with a completion) | `ntk_notification_remove_delivered_async` / `_remove_all_delivered_async` |
| `getScheduled` / `getDelivered` | `ntk_notification_get_scheduled_async` / `_get_delivered_async` (without the trigger) |
| `hasPermission` / `getAuthorizationStatus` | `ntk_notification_has_permission_async` / `_get_authorization_status_async` |
| `requestPermission(options:presenter: .applicationModal)` | `ntk_notification_request_permission_async` |
| `openNotificationSettings` | `ntk_notification_open_settings_async` |
| `setBadgeCount` | `ntk_notification_set_badge_count_async` |
| `registerCategory` / `removeCategory` | `ntk_notification_register_category_async` / `_remove_category_async` |
| `events` (`.response` / `.openSettings`) | `ntk_notification_add_interaction_listener` / `_add_settings_request_listener` |
| `events.remove(_:)` | `ntk_notification_listener_remove` |
| `launchResponse()` | `ntk_notification_get_launch_response_async` |

Not in the C ABI: the result of `installDelegate()` beyond success, `isDelegateInstalled`, the 1.x form of the permission request (a denial as a failure), `presenter: .foreground` and `.window(_:)`, the trigger of the listed scheduled notifications, the removals without a completion, the `FailureDetail` of a system failure, and the deprecated receivers.
