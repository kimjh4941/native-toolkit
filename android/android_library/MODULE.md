# Module android_library

The Kotlin API of Native Toolkit for Android: dialogs, notifications, sharing and the clipboard. minSdk 31, compileSdk 36, Kotlin 2.1 or later.

## Entry points

One manager per feature, `getInstance(context)`:

| Feature | Manager |
|---|---|
| Dialogs | `com.jonghyunkim.nativetoolkit.dialog.AndroidDialogManager` |
| Notifications | `com.jonghyunkim.nativetoolkit.notification.AndroidNotificationManager` |
| Sharing | `com.jonghyunkim.nativetoolkit.share.AndroidShareManager` |
| Clipboard | `com.jonghyunkim.nativetoolkit.clipboard.AndroidClipboardManager` |

```kotlin
val manager = AndroidNotificationManager.getInstance(context)
val channel = NotificationChannel(id = "updates", name = "Updates")

manager.createChannel(channel)
manager.show(
    AndroidNotificationCommand(
        content = NotificationContent(
            id = 1001,
            title = "Native Toolkit",
            message = "Notification system is ready.",
            channel = channel
        )
    )
)
```

The library initializes itself at app start through AndroidX App Startup. An app that disables it calls `com.jonghyunkim.nativetoolkit.common.runtime.LibraryRuntime.ensureInitialized(activity)` in its first Activity.

Also public: `NotificationEventIntents` (taps, action buttons and dismissals as events), `NotificationResourceResolver`, and the `CallStyle*` classes in `notification.presentation.call`.

## What is public

- The managers, and the types of their parameters, results, errors and events.
- What 1.x offered and a manager replaces is deprecated: `ClipboardUseCases`, `ShareUseCases`, `NotificationUseCases`, `AndroidDialogFragment`, `ProgressForegroundNotifications` and most of `NotificationPermissionHelper`. It still works, and a later major version removes it.
- Everything else is `internal`. The few classes marked `InternalNativeToolkitApi` are shared with the C ABI module only: Kotlin code that uses them does not compile.

## Making this reference

```
./gradlew :android_library:dokkaGeneratePublicationHtml
```

Output: `android_library/build/dokka/html`
