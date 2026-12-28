---
title: "Notification Feature (Android)"
sidebar:
  label: "Notification Feature"
  order: 12
---

Local notifications on Android 12 (API 31) and later. The Android library 2.0.0 offers them through two public APIs over one implementation, and the sample app uses the Kotlin API.

| API | Names | Package / header | AAR |
|---|---|---|---|
| Kotlin API | `AndroidNotificationManager` | `com.jonghyunkim.nativetoolkit.notification` | `android-native-toolkit-{{lib.android}}.aar` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `android-native-toolkit-capi-{{lib.android}}.aar` |

The C ABI is described in [C ABI](#c-abi) at the end of this section. Coming from 1.x, read [Changes from 1.x](#changes-from-1x) and [Migrating the Android library to 2.0.0](migrate-2-0.md).

<!-- id: androidnotificationmanager -->
## AndroidNotificationManager

- `AndroidNotificationManager.getInstance(context)` returns the one manager of the process. It keeps only the Application Context, so any Context can be passed.
- The operations that post, change or remove notifications return `Result<Unit>`, except the progress foreground service calls (`startProgress`, `updateProgress`, `completeProgress`, `stopProgress`), which return `Unit` and throw when Android refuses the service. The queries (`hasPermission`, `areNotificationsEnabled`, `canScheduleExactAlarms`, `isScheduled`, `getActive`) return their value directly. These calls are synchronous, may be made from any thread, and never wait for the main thread.
- `schedule`, `cancelScheduled` and `cancelAllScheduled` write the saved schedules to a file on the calling thread. Called on the main thread, they touch the disk there and may wait for another thread's write.
- `requestPermission` is asynchronous: its result arrives on the main thread, never inside the call.
- `interactions` and `shown` are event hubs (`EventHub`). Add and remove their listeners on the main thread only (`IllegalStateException` otherwise). Listeners are called on the main thread, and an exception a listener throws is caught and logged.
- `NotificationUseCases`, `ProgressForegroundNotifications` and most of `NotificationPermissionHelper` are deprecated since 3.0.0. They still work, and a later major version removes them: see [Migrating the Android library to 3.0.0](migrate-3-0.md). This page uses the manager.

<!-- id: changes-from-1x -->
## Changes from 1.x

| 1.x | 2.0.0 |
|---|---|
| Packages `android.library.notification.*` | Packages `com.jonghyunkim.nativetoolkit.notification.*`, with the same sub-packages (`domain.model`, `application.model`, `presentation.*`) |
| `NotificationUseCases(context)` | `AndroidNotificationManager.getInstance(context)`, with the same operation names. `isScheduled(context, id)` becomes `isScheduled(id, tag)` |
| `NotificationPermissionHelper(activity).requestPermission { granted -> }` | `manager.requestPermission { result -> }`, or the `suspend` version. No Activity is needed |
| `openNotificationSettings()` / `openExactAlarmSettings()` | `manager.openSettings(NotificationSettingsTarget.NOTIFICATIONS, activity)` / `manager.openSettings(NotificationSettingsTarget.EXACT_ALARM, activity)` |
| `ProgressForegroundNotifications.start(context, command)` and the others | `manager.startProgress(command)` / `updateProgress` / `completeProgress` / `stopProgress` |
| Your own `BroadcastReceiver` for action buttons and dismissals | `NotificationEventIntents` and `manager.interactions` (see [Interaction](#interaction)) |
| `<service>` and `<receiver>` entries for the library in your manifest | Not needed: the AAR declares them under the new names. Delete the `android.library.*` entries the 1.x manual had you add |
| Notifications scheduled with 1.x | Discarded once when the app first runs 2.0.0 (see [Schedules Saved by 1.x](#schedules-saved-by-1x)) |
| Notifications shown by 1.x and still on screen | No longer respond to taps or action buttons after the update: the receivers they point to have new class names. Show them again if needed |

<!-- id: setup -->
## Setup

Add the AAR to your app as described in the [manual top](index.md#option-a-the-maven-repository-recommended).

<!-- id: permissions-and-components -->
### Permissions and Components

The AAR declares everything notifications need, and the manifest merge adds it to your app. Nothing has to be added to your own `AndroidManifest.xml`.

- Permissions: `POST_NOTIFICATIONS`, `RECEIVE_BOOT_COMPLETED`, `SCHEDULE_EXACT_ALARM`, `USE_FULL_SCREEN_INTENT`, `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_DATA_SYNC`, `FOREGROUND_SERVICE_SPECIAL_USE`
- Components: the receivers for notification events and scheduled notifications (including the one that restores schedules after a reboot), an invisible Activity that opens the app from a notification, a transparent Activity that hosts the permission dialog when needed, and the progress (`dataSync`) and call (`specialUse`) foreground services

To remove a permission your app does not use, see [Permissions and components added to your app](index.md#permissions-and-components-added-to-your-app).

<!-- id: initialization -->
### Initialization

The library initializes itself when the app starts, through AndroidX App Startup. An app that disables App Startup calls `LibraryRuntime.ensureInitialized(activity)` itself in its first Activity's `onCreate`, passing that Activity. Until then, a permission request completes with `Failed(NOT_INITIALIZED)`, unless the permission is already granted or the device runs Android 12L (API 32) or lower: then it completes with `Granted` even before initialization. The other operations work without it.

```kotlin
import com.jonghyunkim.nativetoolkit.common.runtime.LibraryRuntime

// In the first Activity's onCreate, only when App Startup is disabled. Pass the Activity:
// it is taken as the foreground Activity.
when (LibraryRuntime.ensureInitialized(this)) {
    LibraryRuntime.InitState.DONE -> Unit        // initialized (also on every later call)
    LibraryRuntime.InitState.IN_PROGRESS -> Unit // another thread is initializing; call again later
    LibraryRuntime.InitState.ERROR -> Unit       // this call failed and undid its work; call again to retry
}
```

<!-- id: getting-the-manager -->
### Getting the Manager

```kotlin
import com.jonghyunkim.nativetoolkit.notification.AndroidNotificationManager

val manager = AndroidNotificationManager.getInstance(activity)
```

<!-- id: permission -->
## Permission

<!-- id: check-the-permission-state -->
### Check the Permission State

```kotlin
// Always true on Android 12L (API 32) and lower, where no runtime permission exists.
val permissionGranted: Boolean = manager.hasPermission()

// False when the user turned the app's notifications off in the settings.
val notificationsEnabled: Boolean = manager.areNotificationsEnabled()

// Whether exact alarms are allowed ("Alarms & reminders").
val exactAlarmAllowed: Boolean = manager.canScheduleExactAlarms()
```

Whether to show a rationale before asking needs an Activity, so it stays on `NotificationPermissionHelper`. Create the helper in the Activity's `onCreate`: it registers an Activity Result launcher, which an Activity accepts only before it is started.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.presentation.permission.NotificationPermissionHelper

class MainActivity : AppCompatActivity() {

    private lateinit var notificationPermissionHelper: NotificationPermissionHelper

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        notificationPermissionHelper = NotificationPermissionHelper(this)
    }

    fun shouldShowRationale(): Boolean =
        notificationPermissionHelper.shouldShowPermissionRationale()
}
```

<!-- id: request-the-permission-callback -->
### Request the Permission (Callback)

The library shows the system dialog over the app's foreground Activity; the caller passes no Activity. The call may be made from any thread and returns a request ID.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.PermissionRequestResult

// The request outlives a recreation of the Activity, so the result goes to the screen shown
// when it comes, not into the state of the screen that asked.
val requestId: Long = manager.requestPermission { result ->
    // On the main thread, exactly once, never inside requestPermission.
    ScreenResults.notificationStatus.deliver(when (result) {
        PermissionRequestResult.Granted -> "Notification permission granted."
        PermissionRequestResult.Denied ->
            "Notification permission is not granted. Use 'Open Notification Settings' above to enable it."
        is PermissionRequestResult.Canceled -> "Permission request ended: ${result.reason}"
        is PermissionRequestResult.Failed -> "Permission request ended: ${result.reason}"
    })
}
```

| Result | When |
|---|---|
| `Granted` | The user allowed it, or it was already granted, or the device runs Android 12L or lower (no dialog is shown in the last two cases) |
| `Denied` | The user denied it, or the system denied it without asking |
| `Canceled(CancelReason.REQUESTED)` | `cancelPermissionRequest` was called |
| `Canceled(CancelReason.HOST_DESTROYED)` | The Activity that showed the dialog was destroyed (not by a configuration change) |
| `Failed(UiUnavailableReason.NOT_FOREGROUND)` | No Activity of the app was in the foreground |
| `Failed(UiUnavailableReason.NOT_INITIALIZED)` | The library was not initialized and the permission is not granted yet (see [Initialization](#initialization)) |
| `Failed(UiUnavailableReason.HOST_START_FAILED)` | The library could not start its transparent host Activity |

`CancelReason` and `UiUnavailableReason` are in `com.jonghyunkim.nativetoolkit.common.domain`.

- A request made while another one is waiting for the dialog shares its answer.
- The request survives a configuration change of the Activity, so the callback can come after the Activity that asked is gone. Do not write into the state of the screen that asked: the sample app passes the result to whichever screen is shown at that time (`ScreenResults.notificationStatus`, a small holder the shown screen attaches to).

<!-- id: request-the-permission-coroutine -->
### Request the Permission (Coroutine)

The `suspend` version returns whether the permission is granted and throws when there is no answer. Cancelling the coroutine cancels the request.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.error.PermissionRequestDomainError

scope.launch {
    statusText = try {
        if (manager.requestPermission()) {
            "Notification permission granted (coroutine)."
        } else {
            "Notification permission is not granted (coroutine)."
        }
    } catch (e: PermissionRequestDomainError.Canceled) {
        "Permission request ended: ${e.reason}"
    } catch (e: PermissionRequestDomainError.Unavailable) {
        "Permission request ended: ${e.reason}"
    }
}
```

<!-- id: cancel-a-permission-request -->
### Cancel a Permission Request

The request then completes with `Canceled(REQUESTED)`, unless it already has a result. The system dialog, if shown, stays for the other requests. An unknown ID is ignored.

```kotlin
manager.cancelPermissionRequest(requestId)
```

<!-- id: open-a-settings-screen -->
### Open a Settings Screen

`openSettings` opens one of the app's settings screens and falls back to the app details screen when the requested one is not available. Pass the Activity to open it from; with `null` it opens from the Application Context in a new task. Whether the app is in the foreground is not checked.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSettingsOpenResult
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSettingsTarget

// The app's notification settings.
val opened = manager.openSettings(NotificationSettingsTarget.NOTIFICATIONS, activity) != NotificationSettingsOpenResult.FAILED

// The app details screen.
manager.openSettings(NotificationSettingsTarget.APP_DETAILS, activity)

// "Alarms & reminders", where the user allows exact alarms.
manager.openSettings(NotificationSettingsTarget.EXACT_ALARM, activity)
```

| `NotificationSettingsOpenResult` | Meaning |
|---|---|
| `OPENED` | The requested screen opened |
| `OPENED_FALLBACK` | The requested screen was not available, and the app details screen opened instead |
| `FAILED` | No screen could be opened |

<!-- id: channel-management -->
## Channel Management

A notification posts to a channel. `show` creates the channel of its content when it does not exist yet; create channels ahead to control when their settings are registered.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationChannel

val sampleChannel = NotificationChannel(
    id = "native_toolkit_sample",
    name = "Native Toolkit Sample",
    description = "Notification sample channel"
)

// Create
manager.createChannel(sampleChannel)
    .onFailure { Log.w(TAG, "[ensureChannel] failed: channelId=${sampleChannel.id}", it) }

// Create multiple at once
manager.createChannels(listOf(sampleChannel, scheduleSampleChannel))

// Delete
manager.deleteChannel("native_toolkit_sample")
```

- `NotificationChannel` here is the library's type (`com.jonghyunkim.nativetoolkit.notification.domain.model`), not `android.app.NotificationChannel`.
- `importance` takes the `android.app.NotificationManager` constants; the default is `IMPORTANCE_DEFAULT` (3). A value the library does not know, such as `IMPORTANCE_MAX`, becomes `IMPORTANCE_DEFAULT`.
- Android keeps a channel's importance, sound and vibration as first created; the user owns them afterwards. Use a new channel ID to change them.

<!-- id: basic-notification-operations -->
## Basic Notification Operations

<!-- id: show -->
### Show

A notification is an `AndroidNotificationCommand`: the content (`NotificationContent`) and the Android-specific options (`AndroidNotificationPlatformOptions`, see [Platform Options](#platform-options)).

```kotlin
import android.app.PendingIntent
import android.content.Intent
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationPlatformOptions
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidPendingIntentRequest
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationContent
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationStyle

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1001,
        title = "Native Toolkit",
        message = "Default style notification sample",
        channel = sampleChannel,
        subText = "Default",
        style = NotificationStyle.Default
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        // Tapping the notification opens MainActivity.
        contentIntent = AndroidPendingIntentRequest(
            intent = Intent(activity, MainActivity::class.java).apply {
                action = "native.toolkit.notification.open"
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            },
            requestCode = 1001,
            flags = PendingIntent.FLAG_UPDATE_CURRENT
        )
    )
)

// When the permission is missing or notifications are off, show fails with NotificationDomainError.PermissionDenied.
if (!manager.hasPermission() || !manager.areNotificationsEnabled()) {
    statusText = "Unable to show notifications. Check permissions or notification settings."
    return
}

manager.show(command)
    .onSuccess { statusText = "Displayed Default style notification." }
    .onFailure { throwable ->
        statusText = "Failed to show notification: ${throwable.message ?: throwable::class.java.simpleName}"
    }
```

- Without `smallIconResId`, the notification uses `android.R.drawable.ic_dialog_info`.
- The other `NotificationContent` properties (`tag`, `largeIconResId`, `priority`, `autoCancel`, `ongoing`, `showTimestamp`, `timestampMillis`, `soundUri`, `category`, `visibility`, `color`, `number`, `ticker`, `onlyAlertOnce`, `localOnly`, `silent`, `usesChronometer`, `timeoutAfterMillis`, and the group and progress properties below) are optional.

<!-- id: update -->
### Update

Pass a command with the same `id` and `tag` to replace a notification that is showing.

```kotlin
manager.update(updatedCommand)
```

<!-- id: cancel -->
### Cancel

```kotlin
// Remove one notification
manager.cancel(command.content.id, command.content.tag)
    .onSuccess { statusText = "Deleted Default Style notification." }

// Remove every notification of the app
manager.cancelAll()
```

<!-- id: get-active-notifications -->
### Get Active Notifications

Returns the notifications the app shows now.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.ActiveNotification

val activeList: List<ActiveNotification> = manager.getActive()
activeList.forEach { it.id; it.tag; it.channelId; it.title; it.message; it.isOngoing; it.groupKey }
```

<!-- id: notification-styles -->
## Notification Styles

Set the `style` property of `NotificationContent`. The values below are the sample app's.

<!-- id: default -->
### Default

```kotlin
style = NotificationStyle.Default
```

<p align="center">
    <img src="/images/android/notification/Example_Default.webp" alt="Example_Default" width="400" />
</p>

<!-- id: bigtext -->
### BigText

Displays long text when the notification is expanded.

```kotlin
style = NotificationStyle.BigText(
    bigText = "This is a BigText notification sample from Native Toolkit Example. Expand the notification to verify the full body text rendering.",
    summaryText = "BigText",
    bigContentTitle = "BigText Style"
)
```

<p align="center">
    <img src="/images/android/notification/Example_BigText.webp" alt="Example_BigText" width="400" />
</p>

<!-- id: inbox -->
### Inbox

Displays multiple lines in a list format when expanded.

```kotlin
style = NotificationStyle.Inbox(
    lines = listOf(
        "• Permission status checked",
        "• Channel created successfully",
        "• Immediate notification sent",
        "• Scheduled notification ready"
    ),
    summaryText = "4 sample events",
    bigContentTitle = "Inbox Style"
)
```

<p align="center">
    <img src="/images/android/notification/Example_Inbox.webp" alt="Example_Inbox" width="400" />
</p>

<!-- id: bigpicture -->
### BigPicture

Displays an image when the notification is expanded. Give the picture as `pictureResId` or as `pictureUriString`.

```kotlin
style = NotificationStyle.BigPicture(
    pictureResId = R.mipmap.ic_launcher,
    summaryText = "Launcher image preview",
    bigContentTitle = "BigPicture Style",
    largeIconResId = R.mipmap.ic_launcher_round  // shown when expanded; hideExpandedLargeIcon = true hides it
)
```

<p align="center">
    <img src="/images/android/notification/Example_BigPicture.webp" alt="Example_BigPicture" width="400" />
</p>

<!-- id: messaging -->
### Messaging

Displays chat history in conversation format.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationMessage

val now = System.currentTimeMillis()

style = NotificationStyle.Messaging(
    userDisplayName = "You",
    conversationTitle = "Native Toolkit Example",
    isGroupConversation = true,
    messages = listOf(
        NotificationMessage(
            text = "Can you verify the notification styles?",
            timestampMillis = now - 120_000L,
            senderName = "Alex"
        ),
        NotificationMessage(
            text = "Sure, BigText / Inbox / BigPicture / Messaging are ready.",
            timestampMillis = now - 60_000L,
            senderName = "Jordan"
        ),
        NotificationMessage(
            text = "Confirmed. This is the Messaging sample.",
            timestampMillis = now,
            senderName = "You"         // null = the local user
        )
    )
)
```

<p align="center">
    <img src="/images/android/notification/Example_Messaging.webp" alt="Example_Messaging" width="400" />
</p>

<!-- id: media -->
### Media

Displays in media player format. `compactActionIndices` lists the action buttons shown in the compact view (up to 3).

```kotlin
import androidx.core.app.NotificationCompat
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationAction
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationEventIntents

// The media buttons report their taps as events and bring the app to the front.
fun buildMediaActions(notificationId: Int): List<AndroidNotificationAction> {
    fun action(actionId: String, label: String, iconResId: Int) = AndroidNotificationAction(
        title = label,
        pendingIntent = NotificationEventIntents.action(
            context = activity,
            notificationId = notificationId,
            tag = null,
            actionId = actionId,
            data = mapOf("label" to label),
            launchApp = true
        ),
        iconResId = iconResId
    )
    return listOf(
        action("previous", "Previous", android.R.drawable.ic_media_previous),
        action("play", "Play", android.R.drawable.ic_media_play),
        action("next", "Next", android.R.drawable.ic_media_next)
    )
}

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1006,
        title = "Native Toolkit Player",
        message = "Media style notification sample",
        channel = sampleChannel,
        subText = "Media",
        largeIconResId = R.mipmap.ic_launcher_round,
        category = NotificationCompat.CATEGORY_TRANSPORT,
        priority = NotificationCompat.PRIORITY_LOW,
        ongoing = true,
        autoCancel = false,
        style = NotificationStyle.Media(compactActionIndices = listOf(0, 1, 2))
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        // buildActivityPendingIntentRequest: see Platform Options
        contentIntent = buildActivityPendingIntentRequest(2000, "native.toolkit.media.open"),
        actions = buildMediaActions(1006)
    )
)
```

<p align="center">
    <img src="/images/android/notification/Example_Media.webp" alt="Example_Media" width="400" />
</p>

`NotificationStyle.Call` (call notifications) is described in [Call Style FGS](#call-style-fgs-call-notifications).

<!-- id: platform-options -->
## Platform Options

`AndroidNotificationPlatformOptions` holds what only Android has. Each `PendingIntent` is described by an `AndroidPendingIntentRequest`, which the library turns into a `PendingIntent` when it posts the notification.

| Property | Type | Use |
|---|---|---|
| `contentIntent` | `AndroidPendingIntentRequest?` | Fired when the notification body is tapped |
| `deleteIntent` | `AndroidPendingIntentRequest?` | Fired when the notification is dismissed |
| `fullScreenIntent` | `AndroidPendingIntentRequest?` | Full-screen presentation (see [FullScreenIntent](#fullscreenintent-full-screen-display)) |
| `actions` | `List<AndroidNotificationAction>` | Action buttons |
| `largeIconBitmap` | `Bitmap?` | Large icon as a bitmap. Do not combine with `NotificationContent.largeIconResId` |
| `callStyleOptions` | `AndroidNotificationCallPlatformOptions?` | `answerIntent`, `declineIntent` and `hangUpIntent` of a `NotificationStyle.Call` notification |
| `customViewOptions` | `AndroidNotificationCustomViewPlatformOptions?` | Contents of a custom view (see [Custom View Styles](#custom-view-styles)) |

`AndroidPendingIntentRequest(intent, requestCode, type, flags, mutable)` takes the `Intent` to wrap, the request code, the target (`AndroidPendingIntentType.ACTIVITY` by default, or `BROADCAST`, `SERVICE`, `FOREGROUND_SERVICE`), extra `PendingIntent` flags, and whether the `PendingIntent` is mutable (`false` by default). The sample app builds its Activity requests with a helper:

```kotlin
import android.app.PendingIntent
import android.content.Intent
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidPendingIntentRequest

fun buildActivityPendingIntentRequest(
    targetActivityClass: Class<*>,
    requestCode: Int,
    action: String
): AndroidPendingIntentRequest {
    return AndroidPendingIntentRequest(
        intent = Intent(activity, targetActivityClass).apply {
            this.action = action
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        },
        requestCode = requestCode,
        flags = PendingIntent.FLAG_UPDATE_CURRENT
    )
}

fun buildActivityPendingIntentRequest(requestCode: Int, action: String): AndroidPendingIntentRequest =
    buildActivityPendingIntentRequest(MainActivity::class.java, requestCode, action)
```

For body taps, action buttons and dismissals that your code should hear about, use the requests `NotificationEventIntents` builds instead: the library then delivers them as events, without a receiver of your own (see [Interaction](#interaction)).

`AndroidNotificationAction` has `title`, `pendingIntent` and, optionally, `iconResId`, `allowGeneratedReplies`, `semanticAction` (a `NotificationCompat.Action` constant), `contextual` and `showsUserInterface`.

`NotificationResourceResolver(context)` (`com.jonghyunkim.nativetoolkit.notification.presentation.resource`) turns a resource name into an ID, for apps that keep icon or layout names in data: `resolve(name, type)` looks the name up as `type` (`drawable`, `mipmap`, `layout` or `id`; with `null`, `drawable` and then `mipmap`), and `defaultSmallIcon()` returns the app icon.

<!-- id: custom-view-styles -->
## Custom View Styles

Display notifications using a custom layout. `RemoteViewAction` sets view content and click targets.

<!-- id: decoratedcustomview -->
### DecoratedCustomView

```kotlin
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCustomViewPlatformOptions
import com.jonghyunkim.nativetoolkit.notification.application.model.RemoteViewAction
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationCustomViewStyleData

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1007,
        title = "Native Toolkit",
        message = "Decorated custom view notification sample",
        channel = sampleChannel,
        subText = "DecoratedCustomView",
        style = NotificationStyle.DecoratedCustomView(
            customView = NotificationCustomViewStyleData(
                layoutResId = R.layout.notification_custom_style_sample,             // collapsed view
                bigLayoutResId = R.layout.notification_custom_style_sample_expanded  // expanded view (optional)
            )
        )
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        contentIntent = buildActivityPendingIntentRequest(2100, "native.toolkit.custom.open"),
        customViewOptions = AndroidNotificationCustomViewPlatformOptions(
            viewActions = listOf(
                // Set text
                RemoteViewAction.SetText(R.id.notification_title, "Native Toolkit"),
                RemoteViewAction.SetText(R.id.notification_message, "Decorated custom view sample"),
                // Set image
                RemoteViewAction.SetImage(R.id.notification_icon, R.mipmap.ic_launcher_round),
                // A click on the view arrives as an ACTION event with this action ID
                RemoteViewAction.SetClickIntent(
                    viewId = R.id.notification_btn_dismiss,
                    pendingIntent = NotificationEventIntents.action(
                        context = activity,
                        notificationId = 1007,
                        tag = null,
                        actionId = "custom_view_dismiss",
                        data = mapOf("label" to "Dismiss")
                    )
                )
            )
        )
    )
)

manager.show(command)
```

<p align="center">
    <img src="/images/android/notification/Example_DecoratedCustomView.webp" alt="Example_DecoratedCustomView" width="400" />
</p>

> **Note:** Due to `RemoteViews` constraints, use `LinearLayout` + `TextView` instead of `Button` for clickable elements. Click events are set via `setOnClickPendingIntent`.

<!-- id: decoratedmediacustomview -->
### DecoratedMediaCustomView

Combines Media style with a custom view.

```kotlin
style = NotificationStyle.DecoratedMediaCustomView(
    customView = NotificationCustomViewStyleData(
        layoutResId = R.layout.notification_media_custom_style_sample,
        bigLayoutResId = R.layout.notification_media_custom_style_sample_expanded
    ),
    compactActionIndices = listOf(0, 1, 2)
)
```

<p align="center">
    <img src="/images/android/notification/Example_DecoratedMediaCustomView.webp" alt="Example_DecoratedMediaCustomView" width="400" />
</p>

`customViewOptions` works as for `DecoratedCustomView`, and the media buttons go in `actions` as for [Media](#media).

<!-- id: group-notifications -->
## Group Notifications

Group multiple notifications together.

```kotlin
val GROUP_SAMPLE_KEY = "native.toolkit.grouping.sample"

// Child notification 1
val child1 = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1101,
        title = "Native Toolkit Group",
        message = "Group child notification #1",
        channel = interactionGroupingSampleChannel,
        groupKey = GROUP_SAMPLE_KEY,
        groupAlertBehavior = NotificationCompat.GROUP_ALERT_SUMMARY,
        sortKey = "01"
    )
)

// Child notification 2
val child2 = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1102,
        title = "Native Toolkit Group",
        message = "Group child notification #2",
        channel = interactionGroupingSampleChannel,
        groupKey = GROUP_SAMPLE_KEY,
        groupAlertBehavior = NotificationCompat.GROUP_ALERT_SUMMARY,
        sortKey = "02"
    )
)

// Summary notification (group header)
val summary = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1100,
        title = "Native Toolkit Group Summary",
        message = "2 notifications grouped together",
        channel = interactionGroupingSampleChannel,
        groupKey = GROUP_SAMPLE_KEY,
        isGroupSummary = true,
        groupAlertBehavior = NotificationCompat.GROUP_ALERT_SUMMARY,
        sortKey = "00",
        style = NotificationStyle.Inbox(
            lines = listOf("Group child notification #1", "Group child notification #2"),
            summaryText = "2 grouped notifications",
            bigContentTitle = "Grouping / Summary"
        )
    )
)

runCatching {
    listOf(child1, child2, summary).forEach { manager.show(it).getOrThrow() }
}
```

<p align="center">
    <img src="/images/android/notification/Example_Group.webp" alt="Example_Group" width="400" />
</p>

> **Tip:** Setting `groupAlertBehavior = GROUP_ALERT_SUMMARY` makes only the summary play sound and vibration; child notifications are silent.

<!-- id: interaction -->
## Interaction

In 2.0.0 the library delivers body taps, action buttons and dismissals to your code as events. `NotificationEventIntents` builds the `AndroidPendingIntentRequest` for each; put it in `AndroidNotificationPlatformOptions` and listen on `manager.interactions`. No `BroadcastReceiver` of your own is needed, and the requests also work in scheduled notifications.

| Function | Use as | Default of `launchApp` |
|---|---|---|
| `NotificationEventIntents.bodyTap(context, notificationId, tag, data, launchApp)` | `contentIntent` | `true` |
| `NotificationEventIntents.action(context, notificationId, tag, actionId, data, launchApp)` | `AndroidNotificationAction.pendingIntent`, `RemoteViewAction.SetClickIntent` | `false` |
| `NotificationEventIntents.dismiss(context, notificationId, tag, data)` | `deleteIntent` | - |
| `NotificationEventIntents.fullScreenLaunch(context, notificationId, tag)` | `fullScreenIntent` | - |

- `data` is a map of strings delivered with the event.
- With `launchApp = true`, the tap also opens the app: the library goes through an invisible Activity of its own, reports the event and starts the app's launch Activity as the launcher does (bringing a running app to the front). This works on Android 12 and later, which do not let a broadcast from a notification start an Activity. With `false`, the event arrives through a broadcast and the app stays where it is.
- `fullScreenLaunch` opens the app's launch Activity as the full-screen intent and returns `null` when the app has none. It reports no event.
- Each request is told apart by its data URI and uses request code 0, so two notifications never share a `PendingIntent`.

<!-- id: receiving-events -->
### Receiving Events

`manager.interactions` delivers `NotificationInteraction`: `kind` (`BODY_TAP`, `ACTION` or `DISMISS`), `notificationId`, `tag`, `actionId` (for `ACTION`) and `data`. `manager.shown` delivers `NotificationShown` (`notificationId`, `tag`, `channelId`) when a scheduled notification fires.

The sample app registers its listeners in `MainActivity.onCreate` and removes them in `onDestroy`:

```kotlin
import com.jonghyunkim.nativetoolkit.common.event.EventHub
import com.jonghyunkim.nativetoolkit.notification.AndroidNotificationManager
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationInteraction

class MainActivity : AppCompatActivity() {

    private var eventRegistrations: List<EventHub.Registration> = emptyList()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val notifications = AndroidNotificationManager.getInstance(this)
        // Events kept by the library while no listener was registered arrive inside this call.
        eventRegistrations = listOf(
            notifications.interactions.addListener { event, _ ->
                val label = event.data["label"] ?: "Notification"
                when (event.kind) {
                    NotificationInteraction.Kind.BODY_TAP -> { /* event.notificationId, event.tag */ }
                    NotificationInteraction.Kind.ACTION -> { /* event.actionId, label */ }
                    NotificationInteraction.Kind.DISMISS -> { /* "$label dismissed (deleteIntent)" */ }
                }
            },
            notifications.shown.addListener { event, _ ->
                // A scheduled notification fired: event.notificationId, event.tag, event.channelId
            }
        )
    }

    override fun onDestroy() {
        eventRegistrations.forEach { it.remove() }
        eventRegistrations = emptyList()
        super.onDestroy()
    }
}
```

- While `interactions` has no listener, it keeps up to 32 events (dropping the oldest) and hands them to the next listener inside `addListener`, in the order they arrived. A tap that started the app therefore reaches a listener added in the first Activity's `onCreate`. `shown` keeps nothing.
- `addListener` and `Registration.remove` are main-thread only. The listener receives its own `Registration` as the second argument and may remove itself there.
- `NotificationInteraction.toString()` hides the values of `data`.

<!-- id: body-tap-event -->
### Body Tap Event

```kotlin
val EVENT_SAMPLE_NOTIFICATION_ID = 1120

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = EVENT_SAMPLE_NOTIFICATION_ID,
        title = "Native Toolkit Event",
        message = "Tap this notification to send a body tap event.",
        channel = interactionGroupingSampleChannel,
        subText = "Interaction / Body Tap Event"
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        // Opens the app and reports BODY_TAP.
        contentIntent = NotificationEventIntents.bodyTap(
            context = activity,
            notificationId = EVENT_SAMPLE_NOTIFICATION_ID,
            tag = null,
            launchApp = true
        )
    )
)
```

<!-- id: action-buttons -->
### Action Buttons

```kotlin
val ACTION_SAMPLE_NOTIFICATION_ID = 1112

fun buildAcceptDeclineActions(): List<AndroidNotificationAction> {
    fun action(actionId: String, label: String, iconResId: Int) = AndroidNotificationAction(
        title = label,
        pendingIntent = NotificationEventIntents.action(
            context = activity,
            notificationId = ACTION_SAMPLE_NOTIFICATION_ID,
            tag = null,
            actionId = actionId,
            data = mapOf("label" to label),
            launchApp = false
        ),
        iconResId = iconResId
    )
    return listOf(
        action("accept", "Accept", android.R.drawable.ic_menu_call),
        action("decline", "Decline", android.R.drawable.ic_menu_close_clear_cancel)
    )
}

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = ACTION_SAMPLE_NOTIFICATION_ID,
        title = "Native Toolkit Action Sample",
        message = "Use Accept / Decline action buttons",
        channel = interactionGroupingSampleChannel,
        autoCancel = false
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        contentIntent = buildActivityPendingIntentRequest(5130, "native.toolkit.notification.grouping.open"),
        actions = buildAcceptDeclineActions()
    )
)

// In the interactions listener:
// NotificationInteraction.Kind.ACTION -> "Action button pressed: ${event.data["label"]} (id=${event.actionId})"
```

<p align="center">
    <img src="/images/android/notification/Example_ActionButtons.webp" alt="Example_ActionButtons" width="400" />
</p>

<!-- id: deleteintent-dismiss-event -->
### DeleteIntent (Dismiss Event)

Reported as `DISMISS` when the user swipes the notification away.

```kotlin
platformOptions = AndroidNotificationPlatformOptions(
    contentIntent = buildActivityPendingIntentRequest(5110, "native.toolkit.notification.grouping.open"),
    deleteIntent = NotificationEventIntents.dismiss(
        context = activity,
        notificationId = 1110,
        tag = null,
        data = mapOf("label" to "DeleteIntent Sample")
    )
)
```

<!-- id: fullscreenintent-full-screen-display -->
### FullScreenIntent (Full-Screen Display)

Launches a full-screen activity when the device is locked or the screen is off (e.g. alarms, incoming calls). The sample app opens an Activity of its own:

```kotlin
// Requires a high-priority channel and an appropriate category
val fullScreenSampleChannel = NotificationChannel(
    id = "native_toolkit_fullscreen_sample",
    name = "Native Toolkit FullScreen Sample",
    importance = NotificationManager.IMPORTANCE_HIGH,
    description = "Reference fullScreenIntent notification sample channel"
)

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1111,
        title = "Native Toolkit Alarm Sample",
        message = "Reference fullScreenIntent notification sample",
        channel = fullScreenSampleChannel,
        category = NotificationCompat.CATEGORY_ALARM,
        priority = NotificationCompat.PRIORITY_HIGH
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        contentIntent = buildActivityPendingIntentRequest(5120, "native.toolkit.notification.grouping.open"),
        fullScreenIntent = buildActivityPendingIntentRequest(
            targetActivityClass = NotificationFullScreenSampleActivity::class.java,
            requestCode = 5121,
            action = "native.toolkit.notification.fullscreen.open"
        )
    )
)
```

<p align="center">
    <img src="/images/android/notification/Example_FullScreenIntent.webp" alt="Example_FullScreenIntent" width="400" />
</p>

To open the app's launch Activity instead, pass `NotificationEventIntents.fullScreenLaunch(activity, 1111, null)`.

> **Note:** Depending on device state and Android policy, the notification may appear as a heads-up notification instead of full-screen.

<!-- id: progress-notifications -->
## Progress Notifications

Display a progress bar for downloads or long-running operations. Showing the same `id` again updates the bar.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationProgress

fun buildProgressCommand(progressValue: Int, max: Int = 100): AndroidNotificationCommand {
    val safeProgress = progressValue.coerceIn(0, max)
    val isComplete = safeProgress >= max
    return AndroidNotificationCommand(
        content = NotificationContent(
            id = 1009,
            title = "Native Toolkit Download",
            message = if (isComplete) "Download completed" else "Downloading sample asset... $safeProgress%",
            channel = sampleChannel,
            subText = "Progress",
            ongoing = !isComplete,
            autoCancel = isComplete,
            progress = NotificationProgress(max = max, current = safeProgress, indeterminate = false)
        )
    )
}

manager.show(buildProgressCommand(progressValue = 50))

// Indeterminate progress bar (max and current are ignored)
val indeterminate = NotificationProgress(max = 0, current = 0, indeterminate = true)
```

<p align="center">
    <img src="/images/android/notification/Example_Progress.webp" alt="Example_Progress" width="400" />
</p>

<!-- id: foreground-service-notifications -->
## Foreground Service Notifications

The AAR declares both services below; your manifest needs nothing.

<!-- id: progress-fgs-long-running-background-tasks -->
### Progress FGS (Long-Running Background Tasks)

The manager shows a progress notification tied to a `dataSync` foreground service. The calls return nothing and throw when Android refuses to start or reach the service (for example when started from the background), so wrap them.

```kotlin
val progressForegroundSampleChannel = NotificationChannel(
    id = "native_toolkit_progress_fgs",
    name = "Native Toolkit Progress FGS",
    importance = NotificationManager.IMPORTANCE_LOW,
    description = "Foreground service progress sample channel"
)

// Start the foreground service (also shows the notification)
runCatching { manager.startProgress(buildProgressForegroundCommand(progressValue = 10)) }
    .onFailure { throwable -> statusText = "Failed to start progress foreground service: ${throwable.message}" }

// Update progress
runCatching { manager.updateProgress(buildProgressForegroundCommand(progressValue = 50)) }

// Complete (stop the service and leave a regular notification)
runCatching { manager.completeProgress(buildProgressForegroundCompleteCommand()) }

// Force stop (also removes the notification)
runCatching { manager.stopProgress() }
```

`buildProgressForegroundCommand` builds a command like `buildProgressCommand` above with `id = 1011`, `channel = progressForegroundSampleChannel`, `ongoing = true` and `autoCancel = false`; `buildProgressForegroundCompleteCommand` uses the same `id` with `ongoing = false`, `autoCancel = true` and a `BigText` style.

<p align="center">
    <img src="/images/android/notification/Example_ProgressForeground.webp" alt="Example_ProgressForeground" width="400" />
</p>

<!-- id: call-style-fgs-call-notifications -->
### Call Style FGS (Call Notifications)

`CallStyleForegroundService` shows a `CallStyle` notification (incoming, ongoing or screening) from a `specialUse` foreground service. It shows a fixed sample call from `CallStyleNotificationFactory` and is meant for demonstration: a real calling app uses a `phoneCall` foreground service and has to meet Android's requirements for calling apps.

```kotlin
import androidx.core.content.ContextCompat
import com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleForegroundService
import com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleNotificationFactory

// The channel the call notification uses
manager.createChannel(CallStyleNotificationFactory.createChannel())

// Start the incoming call notification
ContextCompat.startForegroundService(activity, CallStyleForegroundService.createIncomingStartIntent(activity))

// Switch to the ongoing call notification
ContextCompat.startForegroundService(activity, CallStyleForegroundService.createOngoingStartIntent(activity))

// Switch to the screening call notification
ContextCompat.startForegroundService(activity, CallStyleForegroundService.createScreeningStartIntent(activity))

// Stop
activity.startService(CallStyleForegroundService.createStopIntent(activity))
```

<p align="center">
    <img src="/images/android/notification/Example_CallStyle.webp" alt="Example_CallStyle" width="400" />
</p>

To post a call notification of your own, set `style = NotificationStyle.Call(callType, person, isVideo, verificationText)` and give the buttons in `callStyleOptions`: `answerIntent` and `declineIntent` for `INCOMING`, `hangUpIntent` for `ONGOING`, `hangUpIntent` and `answerIntent` for `SCREENING`.

<!-- id: scheduled-notifications -->
## Scheduled Notifications

Shows a notification at a specified time.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSchedule

manager.createChannel(scheduleSampleChannel)
if (!manager.hasPermission() || !manager.areNotificationsEnabled()) {
    statusText = "Unable to schedule notifications. Check permissions or notification settings."
} else if (!manager.canScheduleExactAlarms()) {
    statusText = "Exact alarms are not allowed. Use 'Open Exact Alarm Settings' above to enable them."
} else {
    val triggerAt = System.currentTimeMillis() + 15_000L // 15 seconds from now
    manager.schedule(
        buildScheduledCommand(),
        NotificationSchedule(triggerAtMillis = triggerAt)
    ).onSuccess {
        val command = buildScheduledCommand()
        val scheduled = manager.isScheduled(command.content.id, command.content.tag)
        statusText = "Scheduled a high-priority notification for 15 seconds later. (isScheduled=$scheduled)"
    }.onFailure { throwable ->
        statusText = "Failed to schedule notification: ${throwable.message ?: throwable::class.java.simpleName}"
    }
}
```

<p align="center">
    <img src="/images/android/notification/Example_Scheduled.webp" alt="Example_Scheduled" width="400" />
</p>

| `NotificationSchedule` property | Default | Meaning |
|---|---|---|
| `triggerAtMillis` | - | Unix time in milliseconds. Must be greater than 0 (`IllegalArgumentException` otherwise) |
| `exact` | `true` | An exact alarm. Without the exact alarm permission the library uses an inexact alarm instead, without an error |
| `allowWhileIdle` | `true` | Fires in Doze mode too |
| `persistAcrossBoot` | `true` | Saved, and restored after a reboot or an app update |
| `alarmType` | `0` (`AlarmManager.RTC_WAKEUP`) | The `AlarmManager` alarm type |

- A time that has already passed shows the notification at once, without an alarm, and replaces an earlier schedule with the same ID and tag. `manager.shown` is not reported for it. When the permission is missing or notifications are off, the call fails with `NotificationDomainError.PermissionDenied` and the earlier schedule stays.
- `manager.shown` is reported when an alarm fires. The permission is checked at that time: when it is missing or notifications are off, nothing is shown, `manager.shown` is not reported, and the schedule is removed.
- A saved schedule keeps the command as JSON in the app's files (`files/ntk/notification_schedules.json`, included in Auto Backup). An `Intent` in it (for example in `contentIntent`) is saved as a URI: when the schedule is restored after a reboot, an app reinstall or a device transfer, its extras that are not strings or primitive values (`Parcelable`, arrays, `Bundle`, `Uri` and so on) and its `ClipData` are gone.

<!-- id: cancel-scheduled-notifications -->
### Cancel Scheduled Notifications

```kotlin
// Cancel one schedule, then remove the notification in case it already fired.
manager.cancelScheduled(command.content.id, command.content.tag)
    .mapCatching { manager.cancel(command.content.id, command.content.tag).getOrThrow() }

// Cancel every saved schedule
manager.cancelAllScheduled()
```

`cancelAllScheduled` cancels the saved schedules (`persistAcrossBoot = true`) only; cancel the others by ID.

<!-- id: check-scheduled-status -->
### Check Scheduled Status

```kotlin
val isScheduled: Boolean = manager.isScheduled(command.content.id, command.content.tag)
```

`isScheduled` sees the saved schedules (`persistAcrossBoot = true`) only.

<!-- id: restore-after-reboot -->
### Restore After Reboot

The library restores the saved schedules by itself after a reboot (`BOOT_COMPLETED`, `LOCKED_BOOT_COMPLETED`) and after an app update (`MY_PACKAGE_REPLACED`); the receiver comes with the AAR. To do the same at another time:

```kotlin
manager.restoreScheduled()
```

<!-- id: schedules-saved-by-1x -->
### Schedules Saved by 1.x

2.0.0 saves schedules in a new format and cannot read the ones 1.x saved. When the app first runs 2.0.0, the library cancels the alarms of the schedules 1.x saved and deletes them, once. Schedule them again after the update. A 1.x schedule made with `persistAcrossBoot = false` cannot be found and stays with Android, but shows nothing when it fires.

Notifications that 1.x showed and that are still on screen after the update no longer respond to taps or action buttons, because the receivers they point to have new class names. Show them again with 2.0.0 if they are still needed.

<!-- id: c-abi -->
## C ABI

- The same notifications for C, and for any language that can call a C library (C#, Rust, Dart, Go and others). The functions are in `libntk.so` in `android-native-toolkit-capi-{{lib.android}}.aar`, which needs `android-native-toolkit-{{lib.android}}.aar` in the app too. Setup, including the requirements, is in [C ABI](index.md#c-abi) on the manual top.
- `libntk.so` exists for 64-bit ABIs only (`arm64-v8a`, `x86_64`). In an app installed as 32-bit, loading it fails while the app keeps running.
- C and C++ with CMake get the headers and the library through Prefab. Limit both the APK and your CMake build to the 64-bit ABIs: the Android Gradle Plugin checks the Prefab package for every ABI CMake builds, and stops with `CXX1210` on a 32-bit one (see [C ABI](index.md#c-abi) on the manual top).

```kotlin
android {
    buildFeatures { prefab = true }
    defaultConfig {
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        externalNativeBuild {
            cmake { abiFilters("arm64-v8a", "x86_64") }
        }
    }
}
```

```cmake
find_package(ntk REQUIRED CONFIG)
target_link_libraries(your_library PRIVATE ntk::ntk)
```

- **Threads.** Every function may be called from any thread, and none waits for the main thread. Completions, events and the `release` of an accepted registration are called on the Android main thread, never inside the call that registered them. Called from the main thread, a completion comes after the function returns; called from another thread, it may come before the function returns, so match completions by `user_data`.
- **`release`.** A registration carries `user_data` and a `release` callback, called exactly once. A call rejected at the entry (a bad argument, not initialized) returns the error, never calls the completion, and calls `release` on the calling thread before returning. When the process ends, neither the completion nor `release` is called.
- **Handles.** The content and channel builders start from the library's defaults, copy what their setters receive, may be used before initialization, and are not thread-safe. They are freed with `ntk_notification_content_free` and `ntk_notification_channel_free`. An event handle passed to a callback belongs to the receiver: it stays valid after the callback returns, until the receiver frees it.
- **Request IDs** are `uint64_t` and never reused. Cancelling after completion, or with an unknown ID, does nothing.
- **Initialization.** App Startup initializes the C ABI when the app starts. An app that disables App Startup, or calls from a process other than its default one, calls `ntk_android_init` first. Before initialization, operations return `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` (an argument error is reported first; a cancellation returns `NONE`).
- **Foreground.** `ntk_notification_request_permission` (when the permission is not granted yet) and `ntk_notification_open_settings_async` need the app in the foreground. Called from the background, they are accepted and complete with `NTK_NOTIFICATION_ERROR_NOT_FOREGROUND`: their return value only says that the request was accepted.
- **Callbacks must not throw.** A C++ exception, a C# exception or a Rust panic that leaves a callback ends the process.
- **No silent corrections.** Where the Kotlin API adjusts a value, the C ABI returns `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`: channel importance 0 to 4, lock-screen visibility and `visibility` -1 to 1, `priority` -2 to 2, `group_alert_behavior` 0 to 2, timestamps and timeouts 0 or more, `0 <= current <= max` for a determinate progress bar, `alarm_type` 0 (`RTC_WAKEUP`) or 1 (`RTC`). Strings are NUL-terminated UTF-8, and `NULL` in a setter resets an optional item to its default. A required argument (such as the text of a style or a message, a line, a data key or value, a button's title or ID) is `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` when `NULL`.
- **Permission checks.** `show`, `update` and a schedule whose time has passed return `PERMISSION_DENIED` when the permission is missing or notifications are off, as the Kotlin API does. An exact schedule for a future time returns `EXACT_ALARM_NOT_ALLOWED` without the exact alarm permission, where the Kotlin API uses an inexact alarm instead.
- **Resource names.** Icons, BigPicture images, layouts and view IDs are given by name and looked up when the content is passed to `ntk_notification_show`, `_update`, `_schedule` or a progress function (icons and images as `drawable`, then `mipmap`, layouts as `layout`, view IDs as `id`): a name that is not found makes that function return `RESOURCE_NOT_FOUND`. The setters do not look names up. Resource shrinking removes resources that only a name refers to, so keep them, for example in `res/raw/keep.xml`:

```xml
<resources xmlns:tools="http://schemas.android.com/tools"
    tools:keep="@drawable/ic_notification,@layout/notification_custom_style_sample" />
```

<!-- id: initialization-the-permission-and-settings -->
### Initialization, the permission and settings

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Android.h>
#include <NativeToolkitC/Notification.h>

/* Only for an app that disables App Startup or calls from another process. env is the
   calling thread's JNIEnv*, context any Context: pass the Activity when there is one. */
static void initialize_without_startup(void* env, void* context)
{
    ntk_android_error result = ntk_android_init(env, context);
    if (result == NTK_ANDROID_ERROR_IN_PROGRESS || result == NTK_ANDROID_ERROR_JNI_FAILURE) {
        /* It never waits: call it again later. CLASS_NOT_FOUND does not pass by retrying. */
    }
}

static void NTK_CALL on_permission(void* user_data, uint64_t request_id, ntk_notification_error error,
                                   uint32_t system_code, ntk_notification_permission_result result)
{
    /* On the Android main thread, once per accepted request. system_code is always 0. */
    (void)user_data; (void)request_id; (void)system_code;
    if (error == NTK_NOTIFICATION_ERROR_NONE && result == NTK_NOTIFICATION_PERMISSION_RESULT_GRANTED) {
        /* Granted, already granted, or not needed (Android 12L and lower). */
    } else if (error == NTK_NOTIFICATION_ERROR_NONE && result == NTK_NOTIFICATION_PERMISSION_RESULT_DENIED) {
        /* Denied. */
    } else if (error == NTK_NOTIFICATION_ERROR_NOT_FOREGROUND) {
        /* Asked while the app was in the background. */
    } else if (error == NTK_NOTIFICATION_ERROR_CANCELED || error == NTK_NOTIFICATION_ERROR_CANCELED_BY_SYSTEM) {
        /* Cancelled by the caller, or the Activity showing the dialog was destroyed. */
    }
}

static void NTK_CALL on_settings(void* user_data, ntk_notification_error error, uint32_t system_code,
                                 ntk_notification_settings_result result)
{
    (void)user_data; (void)system_code;
    if (error == NTK_NOTIFICATION_ERROR_NONE && result == NTK_NOTIFICATION_SETTINGS_RESULT_OPENED_FALLBACK) {
        /* The requested screen was not available; the app details screen opened. */
    } else if (error == NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED) {
        /* No screen could be opened. */
    }
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* Called exactly once per registration, even when the registering call failed. */
    (void)user_data;
}

/* The headers' version and the library's. */
if (ntk_version() != NTK_VERSION) {
    return;
}
if (!ntk_android_is_initialized()) {
    return;   /* App Startup has not run yet, or initialize_without_startup is needed. */
}

/* The permission state. */
int32_t granted = 0;
int32_t enabled = 0;
int32_t exact_alarms = 0;
ntk_notification_error error = ntk_notification_has_permission(&granted);
error = ntk_notification_are_enabled(&enabled);
error = ntk_notification_can_schedule_exact_alarms(&exact_alarms);
uint32_t system_code = ntk_last_system_code();   /* always 0 on Android */

/* Asking for the permission. */
uint64_t request_id = 0;
error = ntk_notification_request_permission(&on_permission, NULL, &release_user_data, &request_id);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    /* Rejected at the entry: on_permission is not called, release_user_data already was. */
}

/* No longer interested: the request completes with CANCELED unless it already completed. */
error = ntk_notification_cancel_permission_request(request_id);

/* A settings screen: NOTIFICATIONS, APP_DETAILS or EXACT_ALARM. */
error = ntk_notification_open_settings_async(NTK_NOTIFICATION_SETTINGS_TARGET_EXACT_ALARM,
                                             &on_settings, NULL, &release_user_data);
```

<!-- id: channels-and-the-content-builder -->
### Channels and the content builder

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* A channel: id, name and importance (0 to 4; 3 is IMPORTANCE_DEFAULT). */
ntk_notification_channel* channel = NULL;
if (ntk_notification_channel_create("native_toolkit_sample", "Native Toolkit Sample", 3, &channel)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_channel_set_description(channel, "Notification sample channel");
ntk_notification_channel_set_show_badge(channel, 1);
ntk_notification_channel_set_enable_lights(channel, 1);
ntk_notification_channel_set_light_color(channel, 0xFF2196F3u);   /* ARGB */
ntk_notification_channel_set_enable_vibration(channel, 1);
const int64_t pattern[] = { 0, 200, 100, 200 };                    /* milliseconds */
ntk_notification_channel_set_vibration_pattern(channel, pattern, 4);
ntk_notification_channel_set_sound(channel, NULL);                 /* NULL: the default sound */
ntk_notification_channel_set_lockscreen_visibility(channel, 1);   /* -1 to 1 */
ntk_notification_channel_set_group(channel, "samples", "Samples");
ntk_notification_error error = ntk_notification_create_channel(channel);

/* The content: id, title and message are required. */
ntk_notification_content* content = NULL;
error = ntk_notification_content_create(1001, "Native Toolkit", "Default style notification sample", &content);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_channel_free(channel);
    return;
}
ntk_notification_content_set_channel(content, channel);           /* copied */
ntk_notification_channel_free(channel);

/* Text and identity. UTF-8 throughout; NULL resets an optional item. */
ntk_notification_content_set_tag(content, NULL);
ntk_notification_content_set_sub_text(content, "Default");
ntk_notification_content_set_ticker(content, "Native Toolkit");
ntk_notification_content_set_category(content, "status");
ntk_notification_content_set_sound(content, NULL);

/* Icons by resource name, looked up by show, update, schedule and the progress functions.
   Without a small icon, the app icon is used. */
ntk_notification_content_set_small_icon(content, "ic_notification");
ntk_notification_content_set_large_icon(content, "ic_launcher_round");

/* Numbers. priority -2 to 2, visibility -1 to 1. */
ntk_notification_content_set_priority(content, 0);
ntk_notification_content_set_visibility(content, 1);
ntk_notification_content_set_color(content, 0xFF2196F3u);
ntk_notification_content_set_number(content, 1);
ntk_notification_content_set_timestamp(content, 1760054400000);   /* Unix milliseconds */
ntk_notification_content_set_timeout_after(content, 600000);      /* removed after 10 minutes */

/* Flags. */
ntk_notification_content_set_auto_cancel(content, 1);
ntk_notification_content_set_ongoing(content, 0);
ntk_notification_content_set_show_timestamp(content, 1);
ntk_notification_content_set_only_alert_once(content, 0);
ntk_notification_content_set_local_only(content, 0);
ntk_notification_content_set_silent(content, 0);
ntk_notification_content_set_uses_chronometer(content, 0);

/* Groups: the key, whether this is the summary, which notification alerts (0 to 2), the order. */
ntk_notification_content_set_group(content, "native.toolkit.grouping.sample");
ntk_notification_content_set_group_summary(content, 0);
ntk_notification_content_set_group_alert_behavior(content, 1);    /* GROUP_ALERT_SUMMARY */
ntk_notification_content_set_sort_key(content, "01");

/* A progress bar: max, current, indeterminate. */
ntk_notification_content_set_progress(content, 100, 50, 0);

/* Show it, replace it, remove it. */
error = ntk_notification_show(content);
if (error == NTK_NOTIFICATION_ERROR_PERMISSION_DENIED) {
    /* No permission, or the app's notifications are off. */
} else if (error == NTK_NOTIFICATION_ERROR_RESOURCE_NOT_FOUND) {
    /* An icon, image, layout or view name was not found. */
}
error = ntk_notification_update(content);
ntk_notification_content_free(content);

error = ntk_notification_remove(1001, NULL);   /* the tag, or NULL */
error = ntk_notification_remove_all();
error = ntk_notification_delete_channel("native_toolkit_sample");
```

<!-- id: styles-taps-and-actions -->
### Styles, taps and actions

The last style set wins. `add_message` and `add_view_click` need their style to be set first.

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

ntk_notification_content* content = NULL;
ntk_notification_error error = ntk_notification_content_create(1002, "Native Toolkit",
                                                               "BigText style notification sample", &content);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

/* BigText: big_text is required. */
ntk_notification_content_set_style_big_text(content,
    "This is a BigText notification sample from Native Toolkit Example.", "BigText", "BigText Style");

/* Inbox. */
const char* const lines[] = { "Permission status checked", "Channel created successfully" };
ntk_notification_content_set_style_inbox(content, lines, 2, "2 sample events", "Inbox Style");

/* BigPicture: a picture name or a URI (the name wins), then the large icon of the expanded view. */
ntk_notification_content_set_style_big_picture(content, "ic_launcher", NULL, "Launcher image preview",
                                               "BigPicture Style", "ic_launcher_round", 0);

/* Messaging: group_conversation -1 leaves it unset. A NULL sender is the local user. */
ntk_notification_content_set_style_messaging(content, "You", "Native Toolkit Example", 1);
ntk_notification_content_add_message(content, "Can you verify the notification styles?", 1760054280000, "Alex");
ntk_notification_content_add_message(content, "Confirmed. This is the Messaging sample.", 1760054400000, NULL);

/* DecoratedCustomView: layout names, then clicks that arrive as ACTION events. */
ntk_notification_content_set_style_custom_view(content, "notification_custom_style_sample",
                                               "notification_custom_style_sample_expanded");
ntk_notification_content_add_view_click(content, "notification_btn_dismiss", "custom_view_dismiss");

/* The body tap: OPEN_APP (the default) opens the app and sends BODY_TAP,
   EVENT_ONLY sends BODY_TAP only, NONE does nothing. */
ntk_notification_content_set_tap(content, NTK_NOTIFICATION_TAP_OPEN_APP);

/* Strings delivered with every event of this notification (tap, actions, clicks, dismissal). */
ntk_notification_content_add_data(content, "label", "Sample");

/* The DISMISS event is sent by default; 0 turns it off. */
ntk_notification_content_set_dismiss_event(content, 1);

/* A full-screen intent that opens the app's launch Activity. */
ntk_notification_content_set_full_screen(content, 0);

/* An action button. */
ntk_notification_action accept;
memset(&accept, 0, sizeof(accept));
accept.struct_size = (uint32_t)sizeof(accept);
accept.title = "Accept";
accept.action_id = "accept";        /* delivered in the ACTION event */
accept.icon_name = NULL;            /* or a drawable / mipmap name */
accept.launch_app = 0;              /* nonzero: also open the app */
error = ntk_notification_content_add_action(content, &accept);

error = ntk_notification_show(content);
ntk_notification_content_free(content);
```

<!-- id: scheduling-and-progress -->
### Scheduling and progress

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

ntk_notification_content* content = NULL;
if (ntk_notification_content_create(1010, "Native Toolkit", "Scheduled notification sample", &content)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

/* Zero-filled with trigger_at_millis set: exact, also in Doze, kept across a reboot, RTC_WAKEUP. */
const int64_t now_unix_ms = 1760054400000;   /* the current time, from your clock */
ntk_notification_schedule_options schedule;
memset(&schedule, 0, sizeof(schedule));
schedule.struct_size = (uint32_t)sizeof(schedule);
schedule.trigger_at_millis = now_unix_ms + 15000;

/* Writes the saved schedules on the calling thread. */
ntk_notification_error error = ntk_notification_schedule(content, &schedule);
if (error == NTK_NOTIFICATION_ERROR_EXACT_ALARM_NOT_ALLOWED) {
    /* Ask the user through NTK_NOTIFICATION_SETTINGS_TARGET_EXACT_ALARM, or set inexact. */
} else if (error == NTK_NOTIFICATION_ERROR_STORAGE_FAILED) {
    /* The schedule could not be saved. */
}
ntk_notification_content_free(content);

/* Saved schedules only (not_persist_across_boot == 0), as in the Kotlin API. */
int32_t scheduled = 0;
error = ntk_notification_is_scheduled(1010, NULL, &scheduled);
error = ntk_notification_cancel_scheduled(1010, NULL);
error = ntk_notification_cancel_all_scheduled();

/* A progress notification in a foreground service. The library sets ongoing, auto cancel
   and alert once itself; a content without a progress bar is INVALID_PARAMETER. */
ntk_notification_content* progress = NULL;
if (ntk_notification_content_create(1011, "Native Toolkit Background Sync", "Running background sync... 10%",
                                    &progress) != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_content_set_progress(progress, 100, 10, 0);
error = ntk_notification_start_progress(progress);
if (error == NTK_NOTIFICATION_ERROR_SERVICE_START_NOT_ALLOWED) {
    /* Android refused to start the service, for example from the background. */
}
ntk_notification_content_set_progress(progress, 100, 50, 0);
error = ntk_notification_update_progress(progress);
error = ntk_notification_complete_progress(progress);   /* the bar is filled; a regular notification stays */
ntk_notification_content_free(progress);

error = ntk_notification_stop_progress();               /* stops and removes the notification */
```

The progress functions report whether the request reached the service. A failure inside the service, such as a missing foreground service permission, only appears in logcat.

<!-- id: interaction-and-shown-events -->
### Interaction and shown events

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

static void NTK_CALL on_interaction(void* user_data, ntk_notification_interaction* event)
{
    /* On the Android main thread. The event is yours: free it, now or later. */
    ntk_notification_event_kind kind = ntk_notification_interaction_kind(event);
    int32_t id = ntk_notification_interaction_notification_id(event);
    const char* tag = ntk_notification_interaction_tag(event, NULL);              /* NULL: no tag */
    const char* action_id = ntk_notification_interaction_action_id(event, NULL);  /* ACTION only */
    size_t count = ntk_notification_interaction_data_count(event);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* key = ntk_notification_interaction_data_key_at(event, i, NULL);
        const char* value = ntk_notification_interaction_data_value_at(event, i, NULL);
        (void)key; (void)value;
    }
    if (kind == NTK_NOTIFICATION_EVENT_KIND_BODY_TAP) {
        /* The body was tapped. */
    } else if (kind == NTK_NOTIFICATION_EVENT_KIND_ACTION) {
        /* A button or a custom view click: action_id. */
    } else if (kind == NTK_NOTIFICATION_EVENT_KIND_DISMISS) {
        /* Swiped away. */
    }
    (void)user_data; (void)id; (void)tag; (void)action_id;
    ntk_notification_interaction_free(event);
}

static void NTK_CALL on_shown(void* user_data, ntk_notification_shown* event)
{
    /* A scheduled notification fired. */
    int32_t id = ntk_notification_shown_notification_id(event);
    const char* tag = ntk_notification_shown_tag(event, NULL);
    const char* channel_id = ntk_notification_shown_channel_id(event, NULL);
    (void)user_data; (void)id; (void)tag; (void)channel_id;
    ntk_notification_shown_free(event);
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* Taps, actions and dismissals that came while no listener was registered (up to 32)
   arrive at the first listener added; shown events are not kept. */
ntk_notification_listener* interactions = NULL;
ntk_notification_error error = ntk_notification_add_interaction_listener(&on_interaction, NULL,
                                                                         &release_user_data, &interactions);
ntk_notification_listener* shown = NULL;
error = ntk_notification_add_shown_listener(&on_shown, NULL, &release_user_data, &shown);

/* From the main thread, no event reaches the callback after this returns; from another
   thread, events may still come until release_user_data is called. The handle is invalid
   afterwards. The library never removes a listener by itself. */
ntk_notification_listener_remove(interactions);
ntk_notification_listener_remove(shown);
```

<!-- id: notification-errors -->
### Notification errors

`ntk_notification_error`. Values 0 to 5 mean the same in every feature of the Android C ABI.

| Value | Name | When |
|---|---|---|
| 0 | `NTK_NOTIFICATION_ERROR_NONE` | Success |
| 1 | `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` | A bad argument: `NULL`, invalid UTF-8, a value out of range, a wrong `struct_size` |
| 2 | `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` | Called before initialization |
| 3 | `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` | A struct carries nonzero values in a part this version does not know |
| 4 | `NTK_NOTIFICATION_ERROR_UNKNOWN` | Any other failure |
| 5 | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` | Memory ran out |
| 6 | `NTK_NOTIFICATION_ERROR_CANCELED` | The permission request was cancelled with `ntk_notification_cancel_permission_request` |
| 7 | `NTK_NOTIFICATION_ERROR_CANCELED_BY_SYSTEM` | The Activity showing the permission dialog was destroyed |
| 8 | `NTK_NOTIFICATION_ERROR_NOT_FOREGROUND` | The permission request or a settings screen was asked for from the background |
| 9 | `NTK_NOTIFICATION_ERROR_HOST_START_FAILED` | The library could not start its transparent host Activity |
| 10 | `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` | `show`, `update` or a past-time `schedule` without the permission, or with notifications off |
| 11 | `NTK_NOTIFICATION_ERROR_EXACT_ALARM_NOT_ALLOWED` | An exact `schedule` for a future time without the exact alarm permission |
| 12 | `NTK_NOTIFICATION_ERROR_RESOURCE_NOT_FOUND` | An icon, image, layout or view name was not found |
| 13 | `NTK_NOTIFICATION_ERROR_STORAGE_FAILED` | The saved schedules could not be written |
| 14 | `NTK_NOTIFICATION_ERROR_SERVICE_START_NOT_ALLOWED` | Android refused to start or reach the progress foreground service |
| 15 | `NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED` | No settings screen could be opened |

`ntk_android_init` returns `ntk_android_error`: `NONE` (0), `INVALID_PARAMETER` (1, `env` or `context` is `NULL`), `CLASS_NOT_FOUND` (2, the AAR's classes are missing or were renamed by R8; retrying does not help), `JNI_FAILURE` (3, transient; call again later, logcat has the detail) and `IN_PROGRESS` (4, another thread is initializing; call again later).

| Kotlin API | C ABI |
|---|---|
| `AndroidNotificationManager.getInstance` | - (the functions need no manager) |
| `LibraryRuntime.ensureInitialized` | `ntk_android_init` / `ntk_android_is_initialized` |
| `NotificationChannel` | `ntk_notification_channel_create` and its 9 setters |
| `AndroidNotificationCommand` | `ntk_notification_content_create` and its setters |
| `NotificationEventIntents` | `ntk_notification_content_set_tap` / `_add_action` / `_add_view_click` / `_set_dismiss_event` / `_set_full_screen` / `_add_data` |
| `show` / `update` | `ntk_notification_show` / `ntk_notification_update` |
| `cancel` / `cancelAll` | `ntk_notification_remove` / `ntk_notification_remove_all` |
| `createChannel` / `deleteChannel` | `ntk_notification_create_channel` / `ntk_notification_delete_channel` |
| `schedule` / `cancelScheduled` / `cancelAllScheduled` / `isScheduled` | `ntk_notification_schedule` / `_cancel_scheduled` / `_cancel_all_scheduled` / `_is_scheduled` |
| `startProgress` / `updateProgress` / `completeProgress` / `stopProgress` | `ntk_notification_start_progress` / `_update_progress` / `_complete_progress` / `_stop_progress` |
| `hasPermission` / `areNotificationsEnabled` / `canScheduleExactAlarms` | `ntk_notification_has_permission` / `_are_enabled` / `_can_schedule_exact_alarms` |
| `requestPermission` / `cancelPermissionRequest` | `ntk_notification_request_permission` / `ntk_notification_cancel_permission_request` |
| `openSettings` | `ntk_notification_open_settings_async` (from the foreground Activity) |
| `interactions` / `shown` | `ntk_notification_add_interaction_listener` / `ntk_notification_add_shown_listener` |
| `EventHub.Registration.remove` | `ntk_notification_listener_remove` |

Not in the C ABI: `createChannels`, `getActive`, `restoreScheduled`, the Media, DecoratedMediaCustomView and Call styles, `largeIconBitmap`, `PendingIntent`s of your own, and the call foreground service.
