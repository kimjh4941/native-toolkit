# Notification Feature

Language:

- 日本語: [notification.ja.md](notification.ja.md)
- English (this page)
- 한국어: [notification.ko.md](notification.ko.md)

← [Back to Manual Top](index.md)

---

## Table of Contents

- [Android](#android)
  - [AndroidNotificationManager](#androidnotificationmanager)
  - [Changes from 1.x](#changes-from-1x)
  - [Setup](#setup)
    - [Permissions and Components](#permissions-and-components)
    - [Initialization](#initialization)
    - [Getting the Manager](#getting-the-manager)
  - [Permission](#permission)
    - [Check the Permission State](#check-the-permission-state)
    - [Request the Permission (Callback)](#request-the-permission-callback)
    - [Request the Permission (Coroutine)](#request-the-permission-coroutine)
    - [Cancel a Permission Request](#cancel-a-permission-request)
    - [Open a Settings Screen](#open-a-settings-screen)
  - [Channel Management](#channel-management)
  - [Basic Notification Operations](#basic-notification-operations)
  - [Notification Styles](#notification-styles)
  - [Platform Options](#platform-options)
  - [Custom View Styles](#custom-view-styles)
  - [Group Notifications](#group-notifications)
  - [Interaction](#interaction)
    - [Receiving Events](#receiving-events)
    - [Body Tap Event](#body-tap-event)
    - [Action Buttons](#action-buttons)
    - [DeleteIntent (Dismiss Event)](#deleteintent-dismiss-event)
    - [FullScreenIntent (Full-Screen Display)](#fullscreenintent-full-screen-display)
  - [Progress Notifications](#progress-notifications)
  - [Foreground Service Notifications](#foreground-service-notifications)
  - [Scheduled Notifications](#scheduled-notifications)
    - [Cancel Scheduled Notifications](#cancel-scheduled-notifications)
    - [Check Scheduled Status](#check-scheduled-status)
    - [Restore After Reboot](#restore-after-reboot)
    - [Schedules Saved by 1.x](#schedules-saved-by-1x)
  - [C ABI](#c-abi)
    - [Initialization, the permission and settings](#initialization-the-permission-and-settings)
    - [Channels and the content builder](#channels-and-the-content-builder)
    - [Styles, taps and actions](#styles-taps-and-actions)
    - [Scheduling and progress](#scheduling-and-progress)
    - [Interaction and shown events](#interaction-and-shown-events)
    - [Notification errors](#notification-errors)
- [iOS](#ios)
  - [IosNotificationManager](#iosnotificationmanager)
  - [Changes from 1.x](#changes-from-1x-1)
  - [Setup](#setup-1)
    - [Installing the Delegate](#installing-the-delegate)
    - [Listening at Launch](#listening-at-launch)
  - [Permission](#permission-1)
    - [Request Notification Permission](#request-notification-permission)
    - [Check Permission](#check-permission)
    - [Get Authorization Status](#get-authorization-status)
    - [Open Notification Settings](#open-notification-settings)
  - [Show Notification](#show-notification)
    - [Immediate](#immediate)
    - [Immediate with Attachment](#immediate-with-attachment)
    - [Time Interval Trigger](#time-interval-trigger)
    - [Calendar Trigger](#calendar-trigger)
    - [Location Trigger](#location-trigger)
  - [Update, Cancel and Remove](#update-cancel-and-remove)
  - [Scheduled Notifications](#scheduled-notifications-1)
    - [Cancel Scheduled](#cancel-scheduled)
  - [Query](#query)
  - [Badge](#badge)
  - [Category and Actions](#category-and-actions)
    - [Register Category](#register-category)
    - [Remove Category](#remove-category)
  - [Notification Events](#notification-events)
    - [Adding and Removing Listeners](#adding-and-removing-listeners)
    - [Launch Response](#launch-response)
    - [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate)
  - [Errors and async Forms](#errors-and-async-forms)
    - [userInfo Checks](#userinfo-checks)
    - [Permission and Settings From the Foreground](#permission-and-settings-from-the-foreground)
    - [Error Cases](#error-cases)
  - [C ABI](#c-abi-1)
    - [Installing the delegate and receiving events](#installing-the-delegate-and-receiving-events)
    - [The permission and settings](#the-permission-and-settings)
    - [The content builder, showing and scheduling](#the-content-builder-showing-and-scheduling)
    - [Removing and listing](#removing-and-listing)
    - [The badge and categories](#the-badge-and-categories)
    - [Error values and the Swift API](#error-values-and-the-swift-api)
- [Windows](#windows)
  - [NativeToolkit::Notification](#nativetoolkitnotification)
  - [Setup](#setup-2)
    - [Package.appxmanifest (Packaged apps)](#packageappxmanifest-packaged-apps)
    - [Create the manager (packaged app)](#create-the-manager-packaged-app)
    - [Create the manager (unpackaged app)](#create-the-manager-unpackaged-app)
    - [Close](#close)
  - [Init / Setting](#init--setting)
    - [Get Notification Setting](#get-notification-setting)
    - [Open Notification Settings](#open-notification-settings-1)
  - [Show Notification](#show-notification-1)
    - [Basic](#basic)
    - [With Buttons](#with-buttons)
    - [With Image](#with-image)
    - [With Input](#with-input)
    - [With Progress](#with-progress)
    - [With Expiration](#with-expiration)
    - [With Audio](#with-audio)
  - [Schedule Notification](#schedule-notification)
    - [Cancel Scheduled](#cancel-scheduled-1)
  - [Update Progress](#update-progress)
  - [Badge](#badge-1)
  - [Remove / Query](#remove--query)
    - [Get All Notifications](#get-all-notifications)
    - [Remove by ID](#remove-by-id)
    - [Remove by Tag](#remove-by-tag)
    - [Remove All](#remove-all)
  - [Activation handler](#activation-handler)
  - [Error Codes](#error-codes)
  - [C ABI](#c-abi-2)
    - [The runtime, the manager and activations](#the-runtime-the-manager-and-activations)
    - [Building the content, showing and scheduling](#building-the-content-showing-and-scheduling)
    - [Progress, badge and the OS settings](#progress-badge-and-the-os-settings)
    - [Listing and removing](#listing-and-removing)
- [macOS](#macos)
  - [MacNotificationManager](#macnotificationmanager)
  - [Changes from 1.x](#changes-from-1x-2)
  - [Setup](#setup-3)
    - [Installing the Delegate](#installing-the-delegate-1)
    - [Listening at Launch](#listening-at-launch-1)
    - [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate-1)
  - [Permission](#permission-2)
    - [Request Notification Permission](#request-notification-permission-1)
    - [Check Permission](#check-permission-1)
    - [Get Authorization Status](#get-authorization-status-1)
    - [Open Notification Settings](#open-notification-settings-2)
    - [Reset Notification Permission (macOS 26.3)](#reset-notification-permission-macos-263)
  - [Show Notification](#show-notification-2)
    - [Immediate](#immediate-1)
    - [Time Interval Trigger](#time-interval-trigger-1)
    - [Calendar Trigger](#calendar-trigger-1)
  - [Update, Cancel and Remove](#update-cancel-and-remove-1)
  - [Scheduled Notifications](#scheduled-notifications-2)
    - [Cancel Scheduled](#cancel-scheduled-2)
  - [Query](#query-1)
  - [Badge](#badge-2)
  - [Category and Actions](#category-and-actions-1)
    - [Register Category](#register-category-1)
    - [Remove Category](#remove-category-1)
  - [Notification Events](#notification-events-1)
    - [Adding and Removing Handlers](#adding-and-removing-handlers)
    - [Launch Response](#launch-response-1)
  - [Errors and async Forms](#errors-and-async-forms-1)
    - [async Forms](#async-forms)
    - [Permission Request Forms](#permission-request-forms)
    - [Error Cases](#error-cases-1)
  - [C ABI](#c-abi-3)
    - [Installing the delegate and receiving events](#installing-the-delegate-and-receiving-events-1)
    - [The permission and settings](#the-permission-and-settings-1)
    - [The content builder, showing and scheduling](#the-content-builder-showing-and-scheduling-1)
    - [Removing and listing](#removing-and-listing-1)
    - [The badge and categories](#the-badge-and-categories-1)
    - [Error values and the Swift API](#error-values-and-the-swift-api-1)

---

## Android

Local notifications on Android 12 (API 31) and later. The Android library 2.0.0 offers them through two public APIs over one implementation, and the sample app uses the Kotlin API.

| API | Names | Package / header | AAR |
|---|---|---|---|
| Kotlin API | `AndroidNotificationManager` | `com.jonghyunkim.nativetoolkit.notification` | `android-native-toolkit-2.0.0.aar` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `android-native-toolkit-capi-2.0.0.aar` |

The C ABI is described in [C ABI](#c-abi) at the end of this section. Coming from 1.x, read [Changes from 1.x](#changes-from-1x) and [Migrating the Android library to 2.0.0](index.md#migrating-the-android-library-to-200).

### AndroidNotificationManager

- `AndroidNotificationManager.getInstance(context)` returns the one manager of the process. It keeps only the Application Context, so any Context can be passed.
- The operations that post, change or remove notifications return `Result<Unit>`, except the progress foreground service calls (`startProgress`, `updateProgress`, `completeProgress`, `stopProgress`), which return `Unit` and throw when Android refuses the service. The queries (`hasPermission`, `areNotificationsEnabled`, `canScheduleExactAlarms`, `isScheduled`, `getActive`) return their value directly. These calls are synchronous, may be made from any thread, and never wait for the main thread.
- `schedule`, `cancelScheduled` and `cancelAllScheduled` write the saved schedules to a file on the calling thread. Called on the main thread, they touch the disk there and may wait for another thread's write.
- `requestPermission` is asynchronous: its result arrives on the main thread, never inside the call.
- `interactions` and `shown` are event hubs (`EventHub`). Add and remove their listeners on the main thread only (`IllegalStateException` otherwise). Listeners are called on the main thread, and an exception a listener throws is caught and logged.
- `NotificationUseCases`, `NotificationPermissionHelper` and `ProgressForegroundNotifications` remain public with their 1.x behavior. This page uses the manager.

---

### Changes from 1.x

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

---

### Setup

Add the AAR to your app as described in the [manual top](index.md#option-a-the-maven-repository-recommended).

#### Permissions and Components

The AAR declares everything notifications need, and the manifest merge adds it to your app. Nothing has to be added to your own `AndroidManifest.xml`.

- Permissions: `POST_NOTIFICATIONS`, `RECEIVE_BOOT_COMPLETED`, `SCHEDULE_EXACT_ALARM`, `USE_FULL_SCREEN_INTENT`, `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_DATA_SYNC`, `FOREGROUND_SERVICE_SPECIAL_USE`
- Components: the receivers for notification events and scheduled notifications (including the one that restores schedules after a reboot), an invisible Activity that opens the app from a notification, a transparent Activity that hosts the permission dialog when needed, and the progress (`dataSync`) and call (`specialUse`) foreground services

To remove a permission your app does not use, see [Permissions and components added to your app](index.md#permissions-and-components-added-to-your-app).

#### Initialization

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

#### Getting the Manager

```kotlin
import com.jonghyunkim.nativetoolkit.notification.AndroidNotificationManager

val manager = AndroidNotificationManager.getInstance(activity)
```

---

### Permission

#### Check the Permission State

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

#### Request the Permission (Callback)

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

#### Request the Permission (Coroutine)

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

#### Cancel a Permission Request

The request then completes with `Canceled(REQUESTED)`, unless it already has a result. The system dialog, if shown, stays for the other requests. An unknown ID is ignored.

```kotlin
manager.cancelPermissionRequest(requestId)
```

#### Open a Settings Screen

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

---

### Channel Management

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

---

### Basic Notification Operations

#### Show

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

// show succeeds without posting anything when the permission is missing or notifications are off.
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

#### Update

Pass a command with the same `id` and `tag` to replace a notification that is showing.

```kotlin
manager.update(updatedCommand)
```

#### Cancel

```kotlin
// Remove one notification
manager.cancel(command.content.id, command.content.tag)
    .onSuccess { statusText = "Deleted Default Style notification." }

// Remove every notification of the app
manager.cancelAll()
```

#### Get Active Notifications

Returns the notifications the app shows now.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.ActiveNotification

val activeList: List<ActiveNotification> = manager.getActive()
activeList.forEach { it.id; it.tag; it.channelId; it.title; it.message; it.isOngoing; it.groupKey }
```

---

### Notification Styles

Set the `style` property of `NotificationContent`. The values below are the sample app's.

#### Default

```kotlin
style = NotificationStyle.Default
```

<p align="center">
    <img src="images/android/notification/Example_Default.png" alt="Example_Default" width="400" />
</p>

#### BigText

Displays long text when the notification is expanded.

```kotlin
style = NotificationStyle.BigText(
    bigText = "This is a BigText notification sample from Native Toolkit Example. Expand the notification to verify the full body text rendering.",
    summaryText = "BigText",
    bigContentTitle = "BigText Style"
)
```

<p align="center">
    <img src="images/android/notification/Example_BigText.png" alt="Example_BigText" width="400" />
</p>

#### Inbox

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
    <img src="images/android/notification/Example_Inbox.png" alt="Example_Inbox" width="400" />
</p>

#### BigPicture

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
    <img src="images/android/notification/Example_BigPicture.png" alt="Example_BigPicture" width="400" />
</p>

#### Messaging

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
    <img src="images/android/notification/Example_Messaging.png" alt="Example_Messaging" width="400" />
</p>

#### Media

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
    <img src="images/android/notification/Example_Media.png" alt="Example_Media" width="400" />
</p>

`NotificationStyle.Call` (call notifications) is described in [Call Style FGS](#call-style-fgs-call-notifications).

---

### Platform Options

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

---

### Custom View Styles

Display notifications using a custom layout. `RemoteViewAction` sets view content and click targets.

#### DecoratedCustomView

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
    <img src="images/android/notification/Example_DecoratedCustomView.png" alt="Example_DecoratedCustomView" width="400" />
</p>

> **Note:** Due to `RemoteViews` constraints, use `LinearLayout` + `TextView` instead of `Button` for clickable elements. Click events are set via `setOnClickPendingIntent`.

#### DecoratedMediaCustomView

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
    <img src="images/android/notification/Example_DecoratedMediaCustomView.png" alt="Example_DecoratedMediaCustomView" width="400" />
</p>

`customViewOptions` works as for `DecoratedCustomView`, and the media buttons go in `actions` as for [Media](#media).

---

### Group Notifications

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
    <img src="images/android/notification/Example_Group.png" alt="Example_Group" width="400" />
</p>

> **Tip:** Setting `groupAlertBehavior = GROUP_ALERT_SUMMARY` makes only the summary play sound and vibration; child notifications are silent.

---

### Interaction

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

#### Receiving Events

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

#### Body Tap Event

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

#### Action Buttons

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
    <img src="images/android/notification/Example_ActionButtons.png" alt="Example_ActionButtons" width="400" />
</p>

#### DeleteIntent (Dismiss Event)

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

#### FullScreenIntent (Full-Screen Display)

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
    <img src="images/android/notification/Example_FullScreenIntent.png" alt="Example_FullScreenIntent" width="400" />
</p>

To open the app's launch Activity instead, pass `NotificationEventIntents.fullScreenLaunch(activity, 1111, null)`.

> **Note:** Depending on device state and Android policy, the notification may appear as a heads-up notification instead of full-screen.

---

### Progress Notifications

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
    <img src="images/android/notification/Example_Progress.png" alt="Example_Progress" width="400" />
</p>

---

### Foreground Service Notifications

The AAR declares both services below; your manifest needs nothing.

#### Progress FGS (Long-Running Background Tasks)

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
    <img src="images/android/notification/Example_ProgressForeground.png" alt="Example_ProgressForeground" width="400" />
</p>

#### Call Style FGS (Call Notifications)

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
    <img src="images/android/notification/Example_CallStyle.png" alt="Example_CallStyle" width="400" />
</p>

To post a call notification of your own, set `style = NotificationStyle.Call(callType, person, isVideo, verificationText)` and give the buttons in `callStyleOptions`: `answerIntent` and `declineIntent` for `INCOMING`, `hangUpIntent` for `ONGOING`, `hangUpIntent` and `answerIntent` for `SCREENING`.

---

### Scheduled Notifications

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
    <img src="images/android/notification/Example_Scheduled.png" alt="Example_Scheduled" width="400" />
</p>

| `NotificationSchedule` property | Default | Meaning |
|---|---|---|
| `triggerAtMillis` | - | Unix time in milliseconds. Must be greater than 0 (`IllegalArgumentException` otherwise) |
| `exact` | `true` | An exact alarm. Without the exact alarm permission the library uses an inexact alarm instead, without an error |
| `allowWhileIdle` | `true` | Fires in Doze mode too |
| `persistAcrossBoot` | `true` | Saved, and restored after a reboot or an app update |
| `alarmType` | `0` (`AlarmManager.RTC_WAKEUP`) | The `AlarmManager` alarm type |

- A time that has already passed shows the notification at once, without an alarm. `manager.shown` is not reported for it.
- `manager.shown` is reported when an alarm fires. The permission is checked at that time: without it, nothing is shown, but `manager.shown` is still reported.
- A saved schedule keeps the command as JSON in the app's files (`files/ntk/notification_schedules.json`, included in Auto Backup). An `Intent` in it (for example in `contentIntent`) is saved as a URI: when the schedule is restored after a reboot, an app reinstall or a device transfer, its extras that are not strings or primitive values (`Parcelable`, arrays, `Bundle`, `Uri` and so on) and its `ClipData` are gone.

#### Cancel Scheduled Notifications

```kotlin
// Cancel one schedule, then remove the notification in case it already fired.
manager.cancelScheduled(command.content.id, command.content.tag)
    .mapCatching { manager.cancel(command.content.id, command.content.tag).getOrThrow() }

// Cancel every saved schedule
manager.cancelAllScheduled()
```

`cancelAllScheduled` cancels the saved schedules (`persistAcrossBoot = true`) only; cancel the others by ID.

#### Check Scheduled Status

```kotlin
val isScheduled: Boolean = manager.isScheduled(command.content.id, command.content.tag)
```

`isScheduled` sees the saved schedules (`persistAcrossBoot = true`) only.

#### Restore After Reboot

The library restores the saved schedules by itself after a reboot (`BOOT_COMPLETED`, `LOCKED_BOOT_COMPLETED`) and after an app update (`MY_PACKAGE_REPLACED`); the receiver comes with the AAR. To do the same at another time:

```kotlin
manager.restoreScheduled()
```

#### Schedules Saved by 1.x

2.0.0 saves schedules in a new format and cannot read the ones 1.x saved. When the app first runs 2.0.0, the library cancels the alarms of the schedules 1.x saved and deletes them, once. Schedule them again after the update. A 1.x schedule made with `persistAcrossBoot = false` cannot be found and stays with Android, but shows nothing when it fires.

Notifications that 1.x showed and that are still on screen after the update no longer respond to taps or action buttons, because the receivers they point to have new class names. Show them again with 2.0.0 if they are still needed.

---

### C ABI

- The same notifications for C, and for any language that can call a C library (C#, Rust, Dart, Go and others). The functions are in `libntk.so` in `android-native-toolkit-capi-2.0.0.aar`, which needs `android-native-toolkit-2.0.0.aar` in the app too. Setup, including the requirements, is in [C ABI](index.md#c-abi) on the manual top.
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
- **No silent corrections.** Where the Kotlin API adjusts a value, the C ABI returns `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`: channel importance 0 to 4, lock-screen visibility and `visibility` -1 to 1, `priority` -2 to 2, `group_alert_behavior` 0 to 2, timestamps and timeouts 0 or more, `0 <= current <= max` for a determinate progress bar, `alarm_type` 0 (`RTC_WAKEUP`) or 1 (`RTC`). Strings are NUL-terminated UTF-8, and `NULL` in a setter resets that item to its default.
- **Permission checks.** Where the Kotlin API succeeds without doing anything, the C ABI checks first, at the time of the call: `show`, `update` and a schedule whose time has passed return `PERMISSION_DENIED` when the permission is missing or notifications are off, and an exact schedule for a future time returns `EXACT_ALARM_NOT_ALLOWED` without the exact alarm permission. A change after the check is not caught: notifications turned off between the check and the call, or a schedule a few milliseconds ahead that has passed when it is made, can still return `NONE` and show nothing.
- **Resource names.** Icons, BigPicture images, layouts and view IDs are given by name and looked up when the content is passed to `ntk_notification_show`, `_update`, `_schedule` or a progress function (icons and images as `drawable`, then `mipmap`, layouts as `layout`, view IDs as `id`): a name that is not found makes that function return `RESOURCE_NOT_FOUND`. The setters do not look names up. Resource shrinking removes resources that only a name refers to, so keep them, for example in `res/raw/keep.xml`:

```xml
<resources xmlns:tools="http://schemas.android.com/tools"
    tools:keep="@drawable/ic_notification,@layout/notification_custom_style_sample" />
```

#### Initialization, the permission and settings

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

#### Channels and the content builder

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

/* Text and identity. UTF-8 throughout; NULL resets an item. */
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

#### Styles, taps and actions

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

#### Scheduling and progress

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

#### Interaction and shown events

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

#### Notification errors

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

`ntk_android_init` returns `ntk_android_error`: `NONE` (0), `INVALID_PARAMETER` (1, `env` or `context` is `NULL`), `CLASS_NOT_FOUND` (2, the AAR's classes are missing or were renamed by R8; retrying does not help), `JNI_FAILURE` (3, transient; call again later, logcat tag `ntk` has the detail) and `IN_PROGRESS` (4, another thread is initializing; call again later).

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

---

## iOS

Local notifications on iOS 18.0 and later. The iOS library 2.0.0 offers them through two public APIs over one implementation, and the sample app uses the Swift API.

| API | Names | Module / header | Artifact |
|---|---|---|---|
| Swift API | `IosNotificationManager` | `import IosLibrary` | `ios-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `ios-native-toolkit-capi-2.0.0.xcframework` (with `ios-native-toolkit-2.0.0.xcframework`) |

The C ABI is described in [C ABI](#c-abi-1) at the end of this section. Coming from 1.x, read [Changes from 1.x](#changes-from-1x-1) and [Migrating the iOS library to 2.0.0](index.md#migrating-the-ios-library-to-200).

### IosNotificationManager

- `IosNotificationManager.shared` is the one manager of the process. It is `Sendable`, and every method may be called from any thread unless noted.
- Events (taps, action buttons, replies) and the presentation of notifications while the app is in the foreground come through the system's notification delegate, so they need `IosNotificationManager.installDelegate()` at launch (see [Setup](#setup-1)). Showing, scheduling, listing, removing, the badge, categories and the permission work without it.
- Every `completion` is called on the main thread, exactly once, and never inside the call. The completion types are `@MainActor @Sendable`, so a closure written in a SwiftUI view can use the view's state directly.
- The operations keep their 1.x callback forms, such as `(isSuccess, errorMessage)`, where `errorMessage` is the fixed English description of a `NotificationError`. Each also has an `async` form of the same name: `show`, `update`, `schedule`, `setBadgeCount`, `requestPermission(options:presenter:)` and `openNotificationSettings(presenter:)` are `async throws`; `getScheduled`, `getDelivered`, `hasPermission`, `authorizationStatus`, `registerCategory` and `removeCategory` are `async` and do not throw.
- The library adds the userInfo key `com.jonghyunkim.nativetoolkit` to every notification it adds, to tell its notifications from others. A userInfo of yours that uses the key is rejected (`reservedUserInfoKey`), and the key is removed from every userInfo the library hands back.
- Without the notification permission, the system reports success for `show`, `update` and `schedule` and keeps nothing: no pending request remains, and a notification scheduled before the permission was granted does not fire later. Check `authorizationStatus` or `hasPermission` first; the sample app checks `hasPermission` before each of these calls. The C ABI does this check itself (see [C ABI](#c-abi-1)).
- `setup()`, `onActionReceived`, `onTextInputActionReceived` and `NotificationPermissionHelper` remain with their behavior but are deprecated. This page uses their replacements.

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager.png" alt="Example_IosNotificationManager" width="400" />
</p>

---

### Changes from 1.x

| 1.x | 2.0.0 |
|---|---|
| `IosNotificationManager.setup()` | `IosNotificationManager.installDelegate()` on the main thread, before the launch ends. `setup()` is deprecated and calls it; on another thread it installs nothing |
| The manager was the `UNUserNotificationCenterDelegate` and replaced the app's delegate | An internal delegate that keeps the delegate set before it and forwards to it the notifications that are not the library's (see [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate)) |
| `onActionReceived` / `onTextInputActionReceived` | Listeners of `responses` (see [Notification Events](#notification-events)). The old receivers are still called, in addition to the listeners: use one or the other |
| `openSettingsFor` opened the app's page of the Settings app | The request is delivered to `settingsRequests`; the library opens nothing |
| Any userInfo was passed on | The key `com.jonghyunkim.nativetoolkit` is reserved, and every value must be a property-list value (see [userInfo Checks](#userinfo-checks)) |
| `NotificationError` cases carried a system `Error` | Stable cases; a system failure carries a `FailureDetail` (domain and code): `attachmentLoadFailed(_:)` became `attachmentLoadFailed(identifier:detail:)`, and `addRequestFailed(_:)` and `setBadgeCountFailed(_:)` carry a `FailureDetail`. Removed: `permissionNotDetermined`, `attachmentInvalidURL` and `unknown(_:)`. Added: `authorizationFailed(_:)`, `reservedUserInfoKey`, `invalidUserInfo`, `invalidTrigger`, `notForeground`, `openSettingsFailed` and `delegateNotInstalled` (see [Error Cases](#error-cases)) |
| `registerCategory(_:)` returned before the category was registered | Changes are applied in the order of the calls, a category with the same identifier is replaced, and an optional `completion` comes after the change |
| Notifications scheduled or shown by 1.x | Listed and cancelled as before, with their userInfo unchanged. Their taps reach `responses` unless the delegate set before `installDelegate()` implements `didReceive`; then they go to that delegate |

The other 2.0.0 changes of the iOS library, such as the calls that need `await` in an `async` context, are in [Migrating the iOS library to 2.0.0](index.md#migrating-the-ios-library-to-200).

---

### Setup

Add `ios-native-toolkit-2.0.0.xcframework` to the app target (Embed & Sign) and `import IosLibrary`. Build with Xcode 26.3 or later.

#### Installing the Delegate

`installDelegate()` installs the library's `UNUserNotificationCenter` delegate. The library needs it to present its notifications while the app is in the foreground and to receive the user's responses.

- **Main thread only.** On another thread it returns `.notMainThread` and changes nothing. It is synchronous, never waits, and returns `.installed` (also when the delegate was already installed).
- **Before the launch ends.** Call it before `application(_:didFinishLaunchingWithOptions:)` returns, or inside `scene(_:willConnectTo:options:)`. In a SwiftUI app, `App.init` and the `UIApplicationDelegateAdaptor`'s `application(_:didFinishLaunchingWithOptions:)` both work. The system hands the response that launched the app (a tap at a cold start) only to the delegate that is set when the launch returns: installed later, the library still works but loses that response.
- **Without it,** the library's notifications are not presented while the app is in the foreground, and no event arrives: `responses.addListener`, `settingsRequests.addListener` and `launchResponse()` throw `NotificationError.delegateNotInstalled`.
- **The delegate set before it** (your own, or another component's) becomes the previous delegate, and receives the notifications that are not the library's (see [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate)). Set your own delegate before calling `installDelegate()`. The library holds the previous delegate weakly, as `UNUserNotificationCenter` holds its delegate: keep a strong reference to it in your app, or it is released and the notifications it should receive are handled by the library.
- **Do not replace `UNUserNotificationCenter.current().delegate` afterwards.** The library only logs a warning, and its events and foreground presentation stop. Calling `installDelegate()` again restores them, with the object that replaced it as the only previous delegate; the tap of a cold start is lost when this happens after the launch. If the object that replaced it forwards to the library asynchronously, do not call `installDelegate()` again: that is outside the contract.
- `IosNotificationManager.isDelegateInstalled` tells whether the delegate has been installed in this process.

The sample app installs it from its application delegate:

```swift
import IosLibrary
import SwiftUI
import UIKit

@main
struct MyApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}

final class AppDelegate: NSObject, UIApplicationDelegate {
    private var responseRegistration: NotificationEventRegistration?
    private var settingsRegistration: NotificationEventRegistration?

    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil
    ) -> Bool {
        // On the main thread, before the launch returns.
        IosNotificationManager.installDelegate()   // .installed; .notMainThread off the main thread
        // Add the listeners here too, so that the response that launched the app reaches them.
        addListeners()
        return true
    }
}
```

#### Listening at Launch

`responses` delivers `NotificationResponseEvent` for a tap on the body, an action button, a text input reply, and the custom dismiss action (a category with `.customDismissAction`). `settingsRequests` delivers `NotificationSettingsRequest` when the system asks the app to show its own notification settings (see [Permission and Settings From the Foreground](#permission-and-settings-from-the-foreground)).

```swift
extension AppDelegate {
    func addListeners() {
        do {
            responseRegistration = try IosNotificationManager.shared.responses.addListener { event, _ in
                // event.notificationIdentifier, event.actionIdentifier, event.categoryIdentifier,
                // event.userText (a reply, or nil), event.userInfo, event.isLaunchResponse
                if event.userText != nil {
                    // A text input reply.
                } else if event.actionIdentifier == UNNotificationDefaultActionIdentifier {
                    // A tap on the body.
                } else if event.actionIdentifier == UNNotificationDismissActionIdentifier {
                    // Dismissed, for a category with .customDismissAction.
                } else {
                    // An action button: "open" or "delete" in the sample's category.
                }
            }
            settingsRegistration = try IosNotificationManager.shared.settingsRequests.addListener { request, _ in
                // Show your own notification settings screen.
                // request.notificationIdentifier is nil when the request came from the Settings app.
            }
        } catch {
            // NotificationError.delegateNotInstalled: installDelegate() has not installed the delegate.
        }
    }
}
```

`UNNotificationDefaultActionIdentifier` and `UNNotificationDismissActionIdentifier` come from `import UserNotifications`.

- Add and remove listeners on the main actor. Listeners are called on the main actor, after the system's delegate call has returned and before the library calls the system's completion handler.
- Every listener receives every event. While a hub has no listener, it keeps up to 32 events (dropping the oldest, for the life of the process) and hands them to the next listener inside `addListener`, in the order they arrived. A listener added at launch therefore receives the tap that launched the app.
- `event.userInfo` is a `[String: NotificationUserInfoValue]` tree without the library's key. The description of an event shows only the length of the reply and the number of userInfo keys.

---

### Permission

#### Request Notification Permission

```swift
IosNotificationManager.shared.requestPermission { isSuccess, errorMessage in
    if isSuccess {
        // Granted
    } else {
        // Denied: errorMessage is "Notification permission was denied." The dialog will not
        // appear again; the user enables notifications in Settings.
    }
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_RequestPermission.png" alt="Example_IosNotificationManager_RequestPermission" width="400" />
</p>

This form asks for `[.alert, .sound, .badge]` without checking whether the app is in the foreground, as in 1.x. For a result that tells a denial from a failure, or with a check of the foreground, see [Permission and Settings From the Foreground](#permission-and-settings-from-the-foreground).

#### Check Permission

```swift
IosNotificationManager.shared.hasPermission { hasPermission in
    // true for authorized and provisional; false otherwise (ephemeral included)
}
```

#### Get Authorization Status

```swift
IosNotificationManager.shared.authorizationStatus { status in
    // .notDetermined / .denied / .authorized / .provisional / .ephemeral / .unknown
}
```

#### Open Notification Settings

```swift
IosNotificationManager.shared.openNotificationSettings()
```

This opens the app's notification settings page in the Settings app and does not report whether it opened. `openNotificationSettings(presenter:completion:)` reports it.

---

### Show Notification

Create a `NotificationContent` and call `show(content:trigger:completion:)`. Without a trigger the notification is delivered now. The request's identifier is `content.id`, and a new request with the same identifier replaces the old one.

#### Immediate

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Immediate Notification",
    body: "Displayed now",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.show(content: content) { isSuccess, errorMessage in
    // errorMessage is nil, or the fixed English text of a NotificationError
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_ShowImmediate.png" alt="Example_IosNotificationManager_ShowImmediate" width="400" />
</p>

`content` is a `sending` parameter: pass a value that is not used after the call.

#### Immediate with Attachment

An image file bundled in the app is attached. Expand the notification (long-press) to see it.

```swift
guard let imageURL = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png") else { return }

let attachment = NotificationAttachment(identifier: "app-icon", fileURL: imageURL)
let content = NotificationContent(
    id: "sample-notification",
    title: "Immediate Notification with Attachment",
    body: "Displayed with app icon attachment",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"],
    attachments: [attachment]
)

IosNotificationManager.shared.show(content: content) { isSuccess, errorMessage in
    // A file that does not exist fails with attachmentLoadFailed, and nothing is added.
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_ShowImmediateWithAttachment.png" alt="Example_IosNotificationManager_ShowImmediateWithAttachment" width="400" />
</p>

Images, audio and video can be attached. The library checks that the file of a file URL exists before it adds the request.

#### Time Interval Trigger

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "5s Notification",
    body: "Will be shown after 5 seconds",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.show(
    content: content,
    trigger: .timeInterval(5.0, repeats: false)
) { isSuccess, errorMessage in
    // ...
}
```

The interval must be above 0, and 60 seconds or more when it repeats; any other interval fails with `invalidTrigger` and nothing is added (the system would end the process). `NotificationTrigger.isValid` tells it in advance.

#### Calendar Trigger

The sample app fires one minute from now:

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Calendar Notification",
    body: "Will be shown in one minute",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)
let nextDate = Calendar.current.date(byAdding: .minute, value: 1, to: Date()) ?? Date()
let components = Calendar.current.dateComponents([.year, .month, .day, .hour, .minute, .second], from: nextDate)

IosNotificationManager.shared.show(
    content: content,
    trigger: .calendar(components, repeats: false)
) { isSuccess, errorMessage in
    // ...
}
```

#### Location Trigger

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Location Notification",
    body: "You arrived at Tokyo Station",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.show(
    content: content,
    trigger: .location(
        identifier: "tokyo-station",
        latitude: 35.6812,
        longitude: 139.7671,
        radius: 100,
        notifyOnEntry: true,
        notifyOnExit: false
    )
) { isSuccess, errorMessage in
    // Registered: the notification fires when the device enters the region.
}
```

A location trigger needs the location permission and a location usage description in `Info.plist`. The library does not ask for the location permission.

---

### Update, Cancel and Remove

```swift
let updated = NotificationContent(
    id: "sample-notification",
    title: "Updated Notification",
    body: "This content was updated",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.update(
    identifier: "sample-notification",
    content: updated,
    trigger: nil
) { isSuccess, errorMessage in
    // ...
}

// Cancel a pending (scheduled) notification
IosNotificationManager.shared.cancel(identifier: "sample-notification")

// Cancel all pending notifications
IosNotificationManager.shared.cancelAll()

// Remove a delivered notification from Notification Center
IosNotificationManager.shared.removeDelivered(identifier: "sample-notification")

// Remove all delivered notifications from Notification Center
IosNotificationManager.shared.removeAllDelivered()
```

- `update` removes the pending request with `identifier` and adds the new content under that identifier (also when nothing was pending); `content.id` is not used. A content rejected by the checks (the userInfo, the trigger, a missing attachment file) leaves the pending request in place. When the system then does not add the new request (`addRequestFailed`), the old one is already gone.
- `cancel` and `cancelScheduled` are the same operation: they remove the pending request and leave a delivered notification in place. `cancelAll` and `cancelAllScheduled` are the same too.
- `cancelAll`, `cancelAllScheduled` and `removeAllDelivered` also remove what other parts of the app (another component, or your own code) added.
- The removals run asynchronously. `removeDelivered`, `removeAllDelivered`, `cancelScheduled` and `cancelAllScheduled` take an optional `completion`: to add a notification after a removal, start it from that completion.

---

### Scheduled Notifications

```swift
let content = NotificationContent(
    id: "scheduled-notification",
    title: "Scheduled Notification",
    body: "Scheduled in 10 seconds",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "scheduled-notification"]
)

IosNotificationManager.shared.schedule(
    content: content,
    trigger: .timeInterval(10.0, repeats: false),
    identifier: "scheduled-notification"
) { isSuccess, errorMessage in
    // ...
}
```

The trigger is required and may be any of the three kinds shown in [Show Notification](#show-notification). The request's identifier is `identifier`; `content.id` is not used.

#### Cancel Scheduled

```swift
// Cancel a specific scheduled notification
IosNotificationManager.shared.cancelScheduled(identifier: "scheduled-notification")

// Cancel all scheduled notifications
IosNotificationManager.shared.cancelAllScheduled()
```

---

### Query

```swift
// Pending (not yet delivered) notification requests
IosNotificationManager.shared.getScheduled { requests in
    let ids = requests.map { $0.identifier }.joined(separator: ", ")
}

// Notifications shown in Notification Center
IosNotificationManager.shared.getDelivered { notifications in
    let ids = notifications.map { $0.identifier }.joined(separator: ", ")
}
```

`ScheduledNotification` and `ActiveNotification` carry the identifier, title, subtitle, body and category identifier (`ActiveNotification` also the delivery `date`). Their userInfo, without the library's key, is in `userInfoValues` as a tree, and `userInfo` builds a Foundation dictionary from it that reads as in 1.x.

---

### Badge

```swift
// Set the badge count
IosNotificationManager.shared.setBadgeCount(1) { isSuccess, errorMessage in
    // ...
}

// 0 clears the badge
IosNotificationManager.shared.setBadgeCount(0) { isSuccess, errorMessage in
    // ...
}
```

---

### Category and Actions

A category adds action buttons and text input to the notifications that name it in `categoryIdentifier`.

#### Register Category

```swift
let category = NotificationCategory(
    identifier: "sample-category",
    actions: [
        NotificationAction(
            identifier: "open",
            title: "Open",
            options: [.foreground]
        ),
        NotificationAction(
            identifier: "delete",
            title: "Delete",
            options: [.destructive]
        )
    ],
    textInputActions: [
        TextInputNotificationAction(
            identifier: "reply",
            title: "Reply",
            buttonTitle: "Send",
            textInputPlaceholder: "IosLibraryExample reply"
        )
    ],
    options: [.customDismissAction]
)

IosNotificationManager.shared.registerCategory(category)
```

Show a notification with `categoryIdentifier: "sample-category"` and long-press it to see the actions:

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_Category.png" alt="Example_IosNotificationManager_Category" width="400" />
</p>

- The taps on the actions and the replies arrive as events (see [Listening at Launch](#listening-at-launch)): `actionIdentifier` is `"open"`, `"delete"` or `"reply"`, and a reply carries `userText`.
- Category changes are applied one at a time, in the order of the calls. Registering a category replaces the one with the same identifier.
- `NotificationCategoryOptions.allowAnnouncement` is deprecated and has no effect (the system ignores it since iOS 15).

To post a notification that uses the category right after registering it, start it from the `completion`, which comes once the category is registered:

```swift
IosNotificationManager.shared.registerCategory(category) {
    // Registered: a notification posted from now on shows the actions.
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_RegisterCategoryWithCompletion.png" alt="Example_IosNotificationManager_RegisterCategoryWithCompletion" width="400" />
</p>

#### Remove Category

```swift
IosNotificationManager.shared.removeCategory(identifier: "sample-category")
```

`removeCategory` also takes an optional `completion`.

---

### Notification Events

The sample app's "Swift API (2.0.0)" section exercises the event hubs. The listeners themselves are added at launch (see [Listening at Launch](#listening-at-launch)).

#### Adding and Removing Listeners

A hub has any number of listeners. Keep the `NotificationEventRegistration` to remove the listener later: dropping it does not remove the listener.

```swift
// On the main actor.
do {
    secondRegistration = try IosNotificationManager.shared.responses.addListener { event, registration in
        // Called for every response, as the first listener is.
        // registration.remove() here stops this listener from inside it.
    }
} catch {
    // NotificationError.delegateNotInstalled
}

// Later:
secondRegistration?.remove()   // at once; a second call does nothing
secondRegistration = nil
```

Kept events go to the first listener added while there was none, once. A listener added while others are registered receives only the events that arrive after it.

#### Launch Response

`launchResponse()` returns the response that launched the app, with `isLaunchResponse` set, or `nil`:

```swift
// On the main actor.
do {
    if let event = try IosNotificationManager.shared.launchResponse() {
        // event.notificationIdentifier, event.actionIdentifier, event.isLaunchResponse == true
    } else {
        // None (yet)
    }
} catch {
    // NotificationError.delegateNotInstalled
}
```

- The launch response is the first response of the process that brings the app to the foreground (a tap on the body, or an action with `.foreground`), when it arrived before the app first became active and the library handled it. A response forwarded to the previous delegate is never the launch response.
- Before the app first becomes active, `nil` may still turn into the response. After that, the result does not change. When the delegate was first installed while the app was already active, it is `nil`.
- The same response is also delivered to the `responses` listeners with `isLaunchResponse` set. Handle it in one place only; the listener is the reliable one.
- When the user brings the app to the foreground right after a background action launched it, that action can count as the launch response.

#### Other Notifications and the Previous Delegate

The library handles its own notifications (those with its key in the userInfo) and never shows them to the previous delegate. A notification without the key (one of your own, another component's, a push notification, or one 1.x of the library added) goes to the previous delegate when that delegate implements the delegate method; otherwise the library handles it like its own:

| Delegate method | The previous delegate implements it | No previous delegate, or it does not implement it |
|---|---|---|
| `willPresent` | The previous delegate decides how it is presented | Presented with `foregroundPresentationOptions` (default `[.banner, .list, .sound, .badge]`) |
| `didReceive` | Goes to the previous delegate; no library event | Delivered to `responses` |
| `openSettingsFor` | Goes to the previous delegate (also a request from the Settings app) | Delivered to `settingsRequests` |

So in an app without a delegate of its own, notifications that 1.x scheduled before the update, and the app's own notifications, are presented in the foreground and their taps reach `responses`, as in 1.x. In an app whose own delegate implements `didReceive`, their taps go to that delegate.

`IosNotificationManager.shared.foregroundPresentationOptions` sets how the notifications the library handles are presented while the app is in the foreground.

---

### Errors and async Forms

#### userInfo Checks

`show`, `update` and `schedule` check the userInfo first and add nothing (and `update` removes nothing) when it uses the reserved key or holds a value that is not a property-list value (string, number, Boolean, date, data, array, or dictionary with string keys). The sample app shows this with the `async` form:

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Reserved Key",
    body: "Never shown",
    categoryIdentifier: "sample-category",
    userInfo: ["com.jonghyunkim.nativetoolkit": 1]
)

Task {
    do {
        try await IosNotificationManager.shared.show(content: content, trigger: nil)
    } catch let error as NotificationError {
        // .reservedUserInfoKey here. A value such as URL(string: "https://example.com")!
        // fails with .invalidUserInfo.
    } catch {
        // Not reached here: IosNotificationManager throws NotificationError only. The clause is
        // untyped because the use cases also accept a NotificationRepository of your own.
    }
}
```

The `async` forms are declared `async throws` without a thrown type; the library throws only `NotificationError`. Without a trigger, write `trigger: nil` to select the `async` form: `show(content:)` alone is the callback form.

#### Permission and Settings From the Foreground

`requestPermission(options:presenter:completion:)` and `openNotificationSettings(presenter:completion:)` take a `PresenterSelection` and report a typed result:

| `presenter` | `requestPermission` | `openNotificationSettings` |
|---|---|---|
| `.firstActiveScene` | Asks at once, as the 1.x form | Opens at once, as the 1.x form |
| `.foreground`, `.viewController(_:)` | Reads the status first. When it is decided, nothing is asked and the status answers (`authorized`, `provisional` and `ephemeral` are `true`). When it is `notDetermined`, fails with `notForeground` while the app is not in the foreground (no dialog is shown), and asks otherwise | Fails with `notForeground` while the app is not in the foreground, and opens otherwise |

```swift
// The async form: true when granted, false when denied (a denial is not an error).
Task {
    do {
        let granted = try await IosNotificationManager.shared.requestPermission(
            options: [.alert, .sound, .badge, .providesAppNotificationSettings],
            presenter: .foreground
        )
    } catch let error as NotificationError {
        // .notForeground, or .authorizationFailed(detail) when the request itself failed
    } catch {
    }
}

// The callback form, as the C ABI uses it.
IosNotificationManager.shared.openNotificationSettings(presenter: .foreground) { result in
    // .success(()) when the system opened the page; .failure(.notForeground) or
    // .failure(.openSettingsFailed). Usually comes after the app has moved to the background.
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_RequestPermissionWithAppSettings.png" alt="Example_IosNotificationManager_RequestPermissionWithAppSettings" width="400" />
</p>

- The system sends a request to show the app's own notification settings (`settingsRequests`) only to an app that asked for `.providesAppNotificationSettings`: Settings then shows a link to the app's settings in its notification page.
- With `.foreground` or `.viewController(_:)`, an app whose permission is already decided is not asked again, so an option added later, such as `.providesAppNotificationSettings`, is not requested. Put every option in the first request, or ask with `.firstActiveScene`.
- `.viewController { [weak self] in self }` checks a view controller of yours instead of looking for the foreground scene.

#### Error Cases

`NotificationError` (its `errorDescription` is a fixed English sentence, also given as the `errorMessage` of the callback forms):

| Case | When |
|---|---|
| `permissionDenied` | The 1.x callback form of `requestPermission` reports a denial with its text. Thrown only by the deprecated `NotificationPermissionHelper` |
| `attachmentLoadFailed(identifier:detail:)` | An attachment could not be made, or its file does not exist (`NSCocoaErrorDomain`, `NSFileReadNoSuchFileError`) |
| `addRequestFailed(_:)` | The system did not add the request (`show`, `update`, `schedule`) |
| `setBadgeCountFailed(_:)` | The system did not set the badge count |
| `authorizationFailed(_:)` | The permission request itself failed (not a denial) |
| `reservedUserInfoKey` | The userInfo uses the key `com.jonghyunkim.nativetoolkit` |
| `invalidUserInfo` | The userInfo holds a value that is not a property-list value |
| `invalidTrigger` | A time interval not above 0, or below 60 when repeating |
| `notForeground` | `.foreground` or `.viewController(_:)` while the app is not in the foreground |
| `openSettingsFailed` | The system did not open the settings page |
| `delegateNotInstalled` | A listener or `launchResponse()` before `installDelegate()` |

`FailureDetail` carries the `NSError` domain and code that the system reported. The library is built for library evolution and cases can be added: write `@unknown default` in a `switch` over `NotificationError`.

---

### C ABI

- The same notifications for C, and for any language that can call a C library (C#, Rust, Dart, Go and others). The functions are in `IosLibraryCApi.framework` in `ios-native-toolkit-capi-2.0.0.xcframework`, which calls the Swift API: add both `ios-native-toolkit-capi-2.0.0.xcframework` and `ios-native-toolkit-2.0.0.xcframework` to the app target (Embed & Sign). The headers are `<NativeToolkitC/Common.h>` and `<NativeToolkitC/Notification.h>` (from the framework, `<IosLibraryCApi/NativeToolkitC/Notification.h>`; also in `dist/1.15.0/ios/include/NativeToolkitC/`), and Objective-C can import the framework's module with `@import IosLibraryCApi;`. The requirements and the steps to add the XCFrameworks are in [Supported platform: iOS](index.md#supported-platform-ios-device-arm64--simulator-arm64-x86_64), and the rules common to every feature in [C ABI](index.md#c-abi-1), on the manual top.
- **The delegate.** Events and the foreground presentation need `ntk_notification_install`, called by the host's native code (the application delegate, or the scene delegate in `scene:willConnectToSession:options:`) on the main thread before the launch ends, as `installDelegate()` in [Installing the Delegate](#installing-the-delegate). It is the only function that must be called on the main thread: elsewhere it returns `NTK_NOTIFICATION_ERROR_WRONG_THREAD` at once and does nothing. Calling it before `UIApplicationMain` is outside the contract. The C ABI and the Swift API install the same delegate, so either may be called, or both. Until it has been installed, the two `_add_*_listener` functions and `ntk_notification_get_launch_response_async` return `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED`; the other functions work. The rules for the previous delegate are those of [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate).
- **Threads.** Every other function may be called from any thread, and none waits for the main thread. Completions, events and the `release` of an accepted call are called on the main thread, never inside the call when it was made on the main thread. Called from another thread, a completion may come before the function returns, so match completions by `user_data`.
- **`release`.** `NTK_NOTIFICATION_ERROR_NONE` from a function with a callback means accepted: the callback then comes exactly once while the process lives, and `release` (when not `NULL`) after it. Any other value means rejected: the callback is not called, and `release` has already been called on your thread before the function returned. A `NULL` callback is rejected.
- **The content builder** (`ntk_notification_content`) starts from the Swift API's defaults (the default sound, no badge), copies what its setters receive, and is not thread-safe. A `NULL` string in a setter restores the default. The operations copy the content, so it may be freed or changed after the call returns. `_free(NULL)` does nothing.
- **Structs.** A zero-filled struct with `struct_size` set to `sizeof` the struct is the default, and the `reserved` fields must be 0. In `ntk_notification_trigger`, zero is a `TIME_INTERVAL` trigger that does not repeat, notifies on entering a region (`not_notify_on_entry` 0) and not on leaving it (`notify_on_exit` 0); its `interval_seconds` of 0 is rejected, so set the fields of the kind you use. In `ntk_notification_action`, zero is no SF Symbol and no options; in `ntk_notification_category`, no options, no actions and no text input actions. The identifiers and titles, and the button title and placeholder of a text input action, are required: `NULL` is rejected, and a title may be an empty string. A value out of range, an unknown bit, an empty identifier where one is required, or a bad `struct_size` returns `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`. Booleans are `int32_t`.
- **Strings** are NUL-terminated UTF-8 and checked strictly: invalid UTF-8 is `INVALID_PARAMETER`. Returned text is UTF-8, with invalid surrogates and U+0000 replaced by U+FFFD, and stays valid until its handle is freed. `out_size` may be `NULL`.
- **Permission check.** Unlike the Swift API, `ntk_notification_show_async`, `_update_async` and `_schedule_async` read the permission first: when the status is not authorized, provisional or ephemeral, they complete with `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` and add nothing. A status that changes right after the check is not caught.
- **Foreground.** `ntk_notification_request_permission_async` (while the status is not determined) and `ntk_notification_open_settings_async` need the app in the foreground: from the background they are accepted and complete with `NTK_NOTIFICATION_ERROR_NOT_FOREGROUND`. They work as the `.foreground` forms of [Permission and Settings From the Foreground](#permission-and-settings-from-the-foreground).
- **`system_code`** and `ntk_last_system_code()` are always 0 on iOS.
- **Callbacks must not throw** (a C++ or C# exception, or a Rust panic, must not leave a callback) and must not block the main thread for long. Enumerations can grow: write a `default` branch.

#### Installing the delegate and receiving events

```c
static void NTK_CALL on_interaction(void* user_data, ntk_notification_interaction* event)
{
    /* On the main thread. The event is yours: free it, now or later. */
    ntk_notification_event_kind kind = ntk_notification_interaction_kind(event);
    size_t id_size = 0;
    const char* notification_id = ntk_notification_interaction_notification_id(event, &id_size);
    const char* action_id = ntk_notification_interaction_action_id(event, NULL);
    const char* category_id = ntk_notification_interaction_category_id(event, NULL);   /* "" without one */
    const char* user_text = ntk_notification_interaction_user_text(event, NULL);       /* NULL unless TEXT_INPUT */
    const char* user_info = ntk_notification_interaction_user_info_json(event, NULL);  /* a JSON object */
    int32_t launched_the_app = ntk_notification_interaction_is_launch(event);
    switch (kind) {
    case NTK_NOTIFICATION_EVENT_KIND_BODY_TAP:
        break;   /* action_id is the system's default action identifier */
    case NTK_NOTIFICATION_EVENT_KIND_ACTION:
        break;   /* a button of the category: "open" or "delete" */
    case NTK_NOTIFICATION_EVENT_KIND_DISMISS:
        break;   /* dismissed, for a category with CUSTOM_DISMISS_ACTION */
    case NTK_NOTIFICATION_EVENT_KIND_TEXT_INPUT:
        break;   /* a reply: user_text ("" for an empty reply) */
    default:
        break;
    }
    (void)user_data; (void)notification_id; (void)action_id; (void)category_id;
    (void)user_text; (void)user_info; (void)launched_the_app;
    ntk_notification_interaction_free(event);
}

static void NTK_CALL on_settings_request(void* user_data, ntk_notification_settings_request* request)
{
    /* The system asked the app to show its own notification settings. */
    const char* notification_id = ntk_notification_settings_request_notification_id(request, NULL);
    if (notification_id == NULL) {
        /* The request came from the Settings app. */
    }
    (void)user_data;
    ntk_notification_settings_request_free(request);
}

static void NTK_CALL on_launch_response(void* user_data, ntk_notification_error error, uint32_t system_code,
                                        ntk_notification_interaction* response)
{
    /* NULL when there is none for now: until the app first becomes active it can appear later. */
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

/* The host's launch code, on the main thread: application:willFinishLaunchingWithOptions:, or
   application:didFinishLaunchingWithOptions: before it returns. */
ntk_notification_error error = ntk_notification_install();
if (error == NTK_NOTIFICATION_ERROR_WRONG_THREAD) {
    return;   /* Not on the main thread: nothing was installed. */
}

/* Add the listeners during the launch too: up to 32 events that came while there was no
   listener, the tap that launched the app among them, go to the next listener added. */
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

`action_id` is the raw identifier: the category's action, or the system's `com.apple.UNNotificationDefaultActionIdentifier` and `com.apple.UNNotificationDismissActionIdentifier` for `BODY_TAP` and `DISMISS`. The userInfo JSON carries dates as ISO 8601 strings, data as Base64, and values that are not finite as `null`; the library's key is removed.

#### The permission and settings

```c
static void NTK_CALL on_permission(void* user_data, ntk_notification_error error, uint32_t system_code,
                                   int32_t granted)
{
    if (error == NTK_NOTIFICATION_ERROR_NONE) {
        /* granted is 1 or 0: a denial is NONE with 0. */
    } else if (error == NTK_NOTIFICATION_ERROR_NOT_FOREGROUND) {
        /* Not determined yet, and the app was not in the foreground: nothing was shown. */
    } else if (error == NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED) {
        /* The request itself failed. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL on_status(void* user_data, ntk_notification_error error, uint32_t system_code,
                               ntk_notification_authorization_status status)
{
    switch (status) {
    case NTK_NOTIFICATION_STATUS_NOT_DETERMINED:
    case NTK_NOTIFICATION_STATUS_DENIED:
    case NTK_NOTIFICATION_STATUS_AUTHORIZED:
    case NTK_NOTIFICATION_STATUS_PROVISIONAL:
    case NTK_NOTIFICATION_STATUS_EPHEMERAL:
    case NTK_NOTIFICATION_STATUS_UNKNOWN:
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

/* 0 asks for ALERT, SOUND and BADGE. Put every option in the first request: once the status is
   decided, the system is not asked again and the request reports the current status
   (authorized, provisional and ephemeral are 1). */
uint32_t options = NTK_NOTIFICATION_AUTH_ALERT | NTK_NOTIFICATION_AUTH_SOUND | NTK_NOTIFICATION_AUTH_BADGE
                 | NTK_NOTIFICATION_AUTH_PROVIDES_APP_SETTINGS;
ntk_notification_error error = ntk_notification_request_permission_async(options, &on_permission, NULL,
                                                                         &release_user_data);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    /* Rejected (an unknown bit): on_permission is not called, release_user_data already was. */
}

/* 1 for authorized and provisional, 0 otherwise (ephemeral included). */
error = ntk_notification_has_permission_async(&on_permission, NULL, &release_user_data);
error = ntk_notification_get_authorization_status_async(&on_status, NULL, &release_user_data);

/* The app's page of the Settings app; needs the foreground. */
error = ntk_notification_open_settings_async(&on_settings_opened, NULL, &release_user_data);

uint32_t system_code = ntk_last_system_code();   /* always 0 on iOS */
```

The settings request listener receives requests only when the app asked for `NTK_NOTIFICATION_AUTH_PROVIDES_APP_SETTINGS`. An app whose status is already decided (an app updated from 1.x, for example) cannot add it with this function: its native code calls `requestAuthorization` of `UNUserNotificationCenter` itself.

#### The content builder, showing and scheduling

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_PERMISSION_DENIED) {
        /* No permission: nothing was added (and update removed nothing). */
    } else if (error == NTK_NOTIFICATION_ERROR_ATTACHMENT_LOAD_FAILED) {
        /* An attachment could not be made, or its file does not exist. */
    } else if (error == NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED) {
        /* The system did not add the request; after update, the previous one is gone. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* The content: the id (not empty) and the title are required. */
ntk_notification_content* content = NULL;
if (ntk_notification_content_create("sample-notification", "Immediate Notification", &content)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_content_set_body(content, "Displayed now");
ntk_notification_content_set_subtitle(content, NULL);               /* NULL: the default (none) */
ntk_notification_content_set_category(content, "sample-category");
/* A JSON object without null and without the key "com.jonghyunkim.nativetoolkit". */
ntk_notification_content_set_user_info_json(content, "{\"source\":\"IosLibraryExample\",\"id\":\"sample-notification\"}");
ntk_notification_content_set_badge(content, -1);                    /* 0 or more; -1: not set */
ntk_notification_content_set_sound(content, NTK_NOTIFICATION_SOUND_DEFAULT, NULL);  /* NAMED takes a name */
ntk_notification_content_set_interruption_level(content, NTK_NOTIFICATION_INTERRUPTION_ACTIVE);
ntk_notification_content_set_thread(content, NULL);
ntk_notification_content_set_target_content(content, NULL);
ntk_notification_content_set_relevance_score(content, 0.5);         /* 0.0 to 1.0 */
ntk_notification_content_set_filter_criteria(content, NULL);

/* Now: no trigger. The request's identifier is the content's id. */
ntk_notification_error error = ntk_notification_show_async(content, NULL, &on_done, NULL, &release_user_data);

/* In 5 seconds. Above 0; 60 or more when repeating. */
ntk_notification_trigger trigger;
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL;
trigger.interval_seconds = 5.0;
error = ntk_notification_show_async(content, &trigger, &on_done, NULL, &release_user_data);

/* Every day at 9:00. Only the fields whose bits are set are read. */
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_CALENDAR;
trigger.calendar_fields = NTK_NOTIFICATION_CALENDAR_HOUR | NTK_NOTIFICATION_CALENDAR_MINUTE;
trigger.hour = 9;
trigger.minute = 0;
trigger.repeats = 1;
/* schedule: the identifier is the first argument (the content's id is not used), the trigger is required. */
error = ntk_notification_schedule_async("scheduled-notification", content, &trigger, &on_done, NULL,
                                        &release_user_data);

/* On entering the region. Needs the location permission and its Info.plist text. */
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_LOCATION;
trigger.location_identifier = "tokyo-station";
trigger.latitude = 35.6812;
trigger.longitude = 139.7671;
trigger.radius = 100.0;
trigger.not_notify_on_entry = 0;   /* 0: notify when entering */
trigger.notify_on_exit = 0;
/* Another identifier: a request with the same identifier replaces the pending one (the calendar one above). */
error = ntk_notification_schedule_async("scheduled-location", content, &trigger, &on_done, NULL,
                                        &release_user_data);
ntk_notification_content_free(content);

/* Replace the pending request "sample-notification" (or add it); NULL trigger: now. */
ntk_notification_content* updated = NULL;
if (ntk_notification_content_create("sample-notification", "Updated Notification", &updated)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(updated, "This content was updated");
    error = ntk_notification_update_async("sample-notification", updated, NULL, &on_done, NULL,
                                          &release_user_data);
    ntk_notification_content_free(updated);
}

/* An attachment: a file:// URL. The system moves the file when the notification is added, so
   a builder with an attachment serves one operation; a second one fails with
   ATTACHMENT_LOAD_FAILED. */
ntk_notification_content* with_image = NULL;
if (ntk_notification_content_create("sample-notification", "Immediate Notification with Attachment", &with_image)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_add_attachment(with_image, "app-icon", "file:///path/to/app-icon-attachment.png");
    error = ntk_notification_show_async(with_image, NULL, &on_done, NULL, &release_user_data);
    ntk_notification_content_free(with_image);
}
```

The checks of the Swift API become entry checks: the reserved key, a JSON `null`, a time interval out of range, a calendar trigger without fields, an invalid location, and an attachment URL that is not `file://` return `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`. A file that does not exist completes with `NTK_NOTIFICATION_ERROR_ATTACHMENT_LOAD_FAILED`.

#### Removing and listing

```c
static void NTK_CALL on_list(void* user_data, ntk_notification_error error, uint32_t system_code,
                             ntk_notification_list* list)
{
    /* list is NULL unless error is NONE. The list is yours: free it. */
    size_t count = (error == NTK_NOTIFICATION_ERROR_NONE) ? ntk_notification_list_count(list) : 0;
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* identifier = ntk_notification_list_identifier_at(list, i, NULL);
        const char* title = ntk_notification_list_title_at(list, i, NULL);        /* may be "" */
        const char* subtitle = ntk_notification_list_subtitle_at(list, i, NULL);  /* NULL: none */
        const char* body = ntk_notification_list_body_at(list, i, NULL);          /* NULL: none */
        const char* category = ntk_notification_list_category_at(list, i, NULL);  /* may be "" */
        int64_t delivered_at = ntk_notification_list_date_millis_at(list, i);     /* 0 when scheduled */
        (void)identifier; (void)title; (void)subtitle; (void)body; (void)category; (void)delivered_at;
    }
    (void)user_data; (void)system_code;
    ntk_notification_list_free(list);
}

static void NTK_CALL on_removed(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    /* Removals have no failure value. To add a request after a removal, add it from here. */
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* Pending requests and delivered notifications: no userInfo, no trigger. */
ntk_notification_error error = ntk_notification_get_scheduled_async(&on_list, NULL, &release_user_data);
error = ntk_notification_get_delivered_async(&on_list, NULL, &release_user_data);

/* "" removes nothing and completes with NONE. */
error = ntk_notification_cancel_scheduled_async("scheduled-notification", &on_removed, NULL, &release_user_data);
error = ntk_notification_remove_async("sample-notification", &on_removed, NULL, &release_user_data);

/* These also remove what the host app scheduled or delivered itself. */
error = ntk_notification_cancel_all_scheduled_async(&on_removed, NULL, &release_user_data);
error = ntk_notification_remove_all_async(&on_removed, NULL, &release_user_data);
```

#### The badge and categories

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED) {
        /* The system did not set the badge count. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0 clears the badge; a negative count is INVALID_PARAMETER. */
ntk_notification_error error = ntk_notification_set_badge_count_async(1, &on_done, NULL, &release_user_data);

/* The sample's category: Open (foreground), Delete (destructive), Reply (text input), and the
   custom dismiss action. Every element of an array has the same struct_size. */
ntk_notification_action actions[2];
memset(actions, 0, sizeof actions);
actions[0].struct_size = (uint32_t)sizeof actions[0];
actions[0].identifier = "open";
actions[0].title = "Open";
actions[0].options = NTK_NOTIFICATION_ACTION_FOREGROUND;
actions[1].struct_size = (uint32_t)sizeof actions[1];
actions[1].identifier = "delete";
actions[1].title = "Delete";
actions[1].sf_symbol_name = NULL;                 /* an SF Symbol name, or NULL */
actions[1].options = NTK_NOTIFICATION_ACTION_DESTRUCTIVE;

ntk_notification_text_input_action reply;
memset(&reply, 0, sizeof reply);
reply.struct_size = (uint32_t)sizeof reply;
reply.identifier = "reply";
reply.title = "Reply";
reply.button_title = "Send";
reply.placeholder = "IosLibraryExample reply";

ntk_notification_category category;
memset(&category, 0, sizeof category);
category.struct_size = (uint32_t)sizeof category;
category.identifier = "sample-category";
category.options = NTK_NOTIFICATION_CATEGORY_CUSTOM_DISMISS_ACTION;
category.actions = actions;
category.action_count = 2;
category.text_input_actions = &reply;
category.text_input_action_count = 1;

/* Applied in the order of the calls, replacing a category with the same identifier. The
   callback comes once it is registered: post the notifications that use it from there. */
error = ntk_notification_register_category_async(&category, &on_done, NULL, &release_user_data);

/* "" removes nothing and completes with NONE. */
error = ntk_notification_remove_category_async("sample-category", &on_done, NULL, &release_user_data);
```

`NTK_NOTIFICATION_CATEGORY_ALLOW_ANNOUNCEMENT` is accepted and has no effect, as `allowAnnouncement` in the Swift API.

#### Error values and the Swift API

`ntk_notification_error`. Values 0 to 5 mean the same in every feature of the iOS C ABI. The numbers that are not listed are not declared on iOS.

| Value | Name | When |
|---|---|---|
| 0 | `NTK_NOTIFICATION_ERROR_NONE` | Success; from a function with a callback, accepted |
| 1 | `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` | A bad argument: `NULL`, invalid UTF-8, an empty identifier, a value out of range, an unknown bit, a wrong `struct_size` or nonzero `reserved`, a JSON `null` or the reserved key, an attachment URL that is not `file://`, an invalid trigger |
| 2 | `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` | A listener or the launch response before `ntk_notification_install` (or `installDelegate()`) |
| 3 | `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` | A struct carries nonzero values in a part this version does not know |
| 4 | `NTK_NOTIFICATION_ERROR_UNKNOWN` | Any other failure (the detail is in the log) |
| 5 | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` | Declared for every OS; not returned on iOS |
| 8 | `NTK_NOTIFICATION_ERROR_NOT_FOREGROUND` | The permission request (while not determined) or the settings page while the app was not in the foreground |
| 10 | `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` | `show`, `update` or `schedule` without the permission |
| 15 | `NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED` | The system did not open the settings page |
| 16 | `NTK_NOTIFICATION_ERROR_WRONG_THREAD` | `ntk_notification_install` off the main thread (its return value only) |
| 17 | `NTK_NOTIFICATION_ERROR_ATTACHMENT_LOAD_FAILED` | An attachment could not be made, or its file does not exist |
| 18 | `NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED` | The system did not add the request |
| 19 | `NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED` | The system did not set the badge count |
| 20 | `NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED` | The permission request itself failed (not a denial) |

| Swift API | C ABI |
|---|---|
| `IosNotificationManager.shared` | - (the functions need no manager) |
| `installDelegate()` / `isDelegateInstalled` | `ntk_notification_install` / - |
| `NotificationContent` | `ntk_notification_content_create` and its setters |
| `NotificationTrigger` | `ntk_notification_trigger` |
| `show` / `update` / `schedule` | `ntk_notification_show_async` / `_update_async` / `_schedule_async` |
| `cancel`, `cancelScheduled` / `cancelAll`, `cancelAllScheduled` | `ntk_notification_cancel_scheduled_async` / `_cancel_all_scheduled_async` |
| `removeDelivered` / `removeAllDelivered` | `ntk_notification_remove_async` / `_remove_all_async` |
| `getScheduled` / `getDelivered` | `ntk_notification_get_scheduled_async` / `_get_delivered_async` (without the userInfo) |
| `hasPermission` / `authorizationStatus` | `ntk_notification_has_permission_async` / `_get_authorization_status_async` |
| `requestPermission(options:presenter: .foreground)` | `ntk_notification_request_permission_async` |
| `openNotificationSettings(presenter: .foreground)` | `ntk_notification_open_settings_async` |
| `setBadgeCount` | `ntk_notification_set_badge_count_async` |
| `registerCategory` / `removeCategory` | `ntk_notification_register_category_async` / `_remove_category_async` |
| `responses` / `settingsRequests` | `ntk_notification_add_interaction_listener` / `_add_settings_request_listener` |
| `NotificationEventRegistration.remove()` | `ntk_notification_listener_remove` |
| `launchResponse()` | `ntk_notification_get_launch_response_async` |

Not in the C ABI: `foregroundPresentationOptions`, the `.provisional` authorization option (and the other `UNAuthorizationOptions` beyond the `NTK_NOTIFICATION_AUTH_*` bits), calendar triggers with `DateComponents` fields other than year, month, day, hour, minute and second (such as `weekday` or `timeZone`), the 1.x callback forms of the permission request and the settings page, `.firstActiveScene` and `.viewController(_:)`, the userInfo of the listed notifications, and the deprecated receivers.

---

## Windows

Toast notifications for **packaged** (MSIX) and **unpackaged** (plain Win32) apps, on Windows 11 or later. The Windows library offers them through two public APIs over one implementation, and the sample app uses the C++ API.

| API | Names | Header | NuGet package |
|---|---|---|---|
| C++ API | `NativeToolkit::Notification` | `<NativeToolkit/Notification.h>` | `NativeToolkit` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `NativeToolkit.CApi` |

### NativeToolkit::Notification

- `Notification::Manager` is the notification service of the process. Windows registers one activation handler per process, so there is one `Manager` at a time: a second `Create` fails with `ErrorCode::NotSupported`.
- Every operation is synchronous and blocks the calling thread.
- A call returns `Notification::Result<T>`: `has_value()` tells the two cases apart, and `error()` carries a `Notification::ErrorCode` plus the raw `systemCode`.
- `Manager::Create` puts the calling thread into a multi-threaded apartment. A thread left as an MTA cannot create a `Clipboard::Session`, which needs an STA - initialise the thread as an STA first when both run on it.
- Unpackaged apps get `ErrorCode::NotSupported` from `SetBadge`, `RemoveById` and `GetAll`, which the platform offers to packaged apps only.

---

### Setup

#### Package.appxmanifest (Packaged apps)

Add the following extensions inside the `<Application>` element to enable toast activation:

```xml
<Extensions>
  <com:Extension Category="windows.comServer">
    <com:ComServer>
      <com:ExeServer Executable="YourApp.exe"
                     DisplayName="Native Toolkit Notification Activator"
                     Arguments="----AppNotificationActivated:">
        <com:Class Id="5F6A1B27-7C0B-4E1B-9070-6F1966502BAF"
                   DisplayName="Toast Activator"/>
      </com:ExeServer>
    </com:ComServer>
  </com:Extension>
  <desktop:Extension Category="windows.toastNotificationActivation">
    <desktop:ToastNotificationActivation
        ToastActivatorCLSID="5F6A1B27-7C0B-4E1B-9070-6F1966502BAF"/>
  </desktop:Extension>
</Extensions>
```

Replace the CLSID with the one registered in your own manifest. The sample app uses `5F6A1B27-7C0B-4E1B-9070-6F1966502BAF`.

#### Create the manager (packaged app)

```cpp
#include <NativeToolkit/Notification.h>

#include <optional>

namespace Notification = NativeToolkit::Notification;

// The one Manager this process may have. It is move only, so keep it where it
// outlives the screen that created it.
std::optional<Notification::Manager> g_manager;

void OnNotificationInvoked(Notification::ActivationArgs const& args)
{
    // Runs on a thread the OS picks. Marshal to the UI thread before touching
    // UI elements; see "Activation handler" below.
}

Notification::ManagerOptions options;
// Called when the user acts on a notification. Leaving it empty drops activations.
options.onInvoked = &OnNotificationInvoked;
// A packaged (MSIX) app needs neither a display name nor an icon.
options.isPackaged = true;

auto created = Notification::Manager::Create(options);
if (created.has_value())
{
    g_manager.emplace(std::move(created).value());
}
else
{
    // NotSupported: a Manager already exists in this process.
    const Notification::ErrorCode code = created.error().code;
}
```

#### Create the manager (unpackaged app)

An app without package identity loads the Windows App SDK runtime first and keeps the token alive for as long as notifications are used.

```cpp
#include <NativeToolkit/Notification.h>

namespace Notification = NativeToolkit::Notification;

// Step 1: bootstrap the Windows App SDK runtime. 0x00010007 is 1.7.
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00010007 });
if (!runtime.has_value())
{
    // HResultFailure: systemCode holds the bootstrapper's HRESULT.
    return;
}
// Keep the value alive; destroying it shuts the runtime down again.
Notification::Runtime held = std::move(runtime).value();

// Step 2: create the manager with a display name and an icon, both required here.
Notification::ManagerOptions options;
options.onInvoked = &OnNotificationInvoked;
options.isPackaged = false;
options.displayName = L"MyApp";
options.iconUri = L"C:\\path\\to\\app-icon.png";

auto created = Notification::Manager::Create(options);
```

`displayName` is more than a label here: it becomes the app's AppUserModelID (AUMID). `Create` names the Start Menu shortcut after it, derives the activator's CLSID from it, and writes `HKCU\Software\Classes\AppUserModelId\<displayName>`, including `CustomActivator`, which routes an activation to the running process. These writes overwrite, so give each app its own name: two apps that pass the same `displayName` take each other's activations. The same holds for `display_name` in the C ABI.

#### Close

```cpp
// Unregisters the process and stops activations. Doing it twice does nothing.
g_manager->Close();
g_manager.reset();
```

---

### Init / Setting

#### Get Notification Setting

```cpp
const auto setting = g_manager->GetSetting();
if (setting.has_value())
{
    switch (setting.value())
    {
    case Notification::NotificationSetting::Enabled:                break; // 0
    case Notification::NotificationSetting::DisabledForApplication: break; // 1
    case Notification::NotificationSetting::DisabledForUser:        break; // 2
    case Notification::NotificationSetting::DisabledByGroupPolicy:  break; // 3
    case Notification::NotificationSetting::DisabledByManifest:     break; // 4
    }
}
```

#### Open Notification Settings

Opens the Windows notification settings page. Use it when `GetSetting` reports anything but `Enabled`, to let the user turn notifications back on.

```cpp
const auto result = g_manager->OpenSettings();
```

---

### Show Notification

Everything a toast can carry lives in `NotificationContent`. The sample fills a title, a body and a tag, and adds one thing at a time from there.

```cpp
Notification::NotificationContent MakeContent(std::wstring title, std::wstring body, std::wstring tag)
{
    Notification::NotificationContent content;
    content.title = std::move(title);
    content.body = std::move(body);
    content.tag = std::move(tag);
    return content;
}
```

#### Basic

```cpp
const auto content = MakeContent(L"Hello", L"Basic toast", L"sample");
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowBasic.png" alt="Example_WindowsNotificationManager_ShowBasic" width="800" />
</p>

#### With Buttons

A button carries its own arguments, which reach the activation handler when it is pressed. At most five buttons.

```cpp
Notification::Button MakeButton(std::wstring label, std::wstring action)
{
    Notification::Button button;
    button.label = std::move(label);
    // Any keys you like; they come back in ActivationArgs::values.
    button.args = Notification::ArgumentPairs{ { L"action", std::move(action) } };
    return button;
}

auto content = MakeContent(L"Actionable", L"Toast with buttons", L"sample");
content.buttons = { MakeButton(L"Open", L"open"), MakeButton(L"Dismiss", L"dismiss") };
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithButtons.png" alt="Example_WindowsNotificationManager_ShowWithButtons" width="800" />
</p>

#### With Image

```cpp
auto content = MakeContent(L"With Image", L"Toast with hero image", L"sample");
// A packaged app can use ms-appx:///; a file:/// or http(s):// URI works too.
content.heroImage = L"ms-appx:///Assets/StoreLogo.png";
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithImage.png" alt="Example_WindowsNotificationManager_ShowWithImage" width="800" />
</p>

#### With Input

The values the user typed or picked arrive in the activation handler, keyed by the field ids.

```cpp
auto content = MakeContent(L"Reply", L"Type a reply and pick an option", L"sample");

Notification::TextInput reply;
reply.id = L"reply";
reply.placeholder = L"Type a message";
content.textInputs = { reply };

Notification::ComboInput status;
status.id = L"opt";
status.title = L"Status";
// Not checked against items; an id that is not there leaves the field unset.
status.defaultSelection = L"busy";
status.items = { { L"free", L"Free" }, { L"busy", L"Busy" } };
content.comboInputs = { status };

content.buttons = { MakeButton(L"Send", L"send") };
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithInput.png" alt="Example_WindowsNotificationManager_ShowWithInput" width="800" />
</p>

#### With Progress

Shows a progress bar. Update it later with `UpdateProgress` and the same tag.

```cpp
auto content = MakeContent(L"Downloading", L"In progress", L"progress-sample");

Notification::ProgressSpec progress;
progress.title = L"Toolkit.zip";
// 0.0 - 1.0. The value is not range checked here.
progress.value = 0.3;
progress.valueStr = L"30%";
progress.status = L"Downloading";
content.progress = progress;

const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithProgress.png" alt="Example_WindowsNotificationManager_ShowWithProgress" width="800" />
</p>

#### With Expiration

The notification leaves the action centre once the time has passed. It is relative to delivery, and `Schedule` ignores it.

```cpp
auto content = MakeContent(L"Expires", L"This toast expires in 10 seconds", L"sample");
content.expiration = std::chrono::seconds(10);
const auto result = g_manager->Show(content);
```

#### With Audio

```cpp
auto content = MakeContent(L"Reminder", L"Toast with reminder sound", L"sample");

Notification::AudioSpec audio;
// Event: a named system sound. Mute: no sound. Uri: the sound at audio.uri.
audio.kind = Notification::AudioKind::Event;
audio.eventName = L"reminder";
content.audio = audio;

const auto result = g_manager->Show(content);
```

---

### Schedule Notification

`Schedule` takes an absolute time as a `std::chrono::system_clock::time_point`. `expiration` and `progress` are ignored when scheduling.

```cpp
#include <chrono>

const auto when = std::chrono::system_clock::now() + std::chrono::seconds(60);
const auto content = MakeContent(L"Scheduled", L"Fires in ~1 minute", L"scheduled");
const auto result = g_manager->Schedule(content, when);
```

> **Note:** Notifications scheduled more than 5 minutes in the past may be discarded by the OS if the app was not running at delivery time.

#### Cancel Scheduled

```cpp
// The tag and the group of the scheduled notification.
const auto result = g_manager->CancelScheduled(L"scheduled", L"");
```

---

### Update Progress

Updates the progress bar of a notification that is already showing one. `ErrorCode::ProgressNotFound` means there is no such notification in the action centre, or the sequence number was stale.

```cpp
Notification::ProgressUpdate update;
// Must match the tag and group given to Show.
update.tag = L"progress-sample";
update.group = L"";
update.value = 0.6;
update.valueString = L"60%";
update.status = L"Downloading";
// Yours to increase; the OS drops an update that goes backwards.
update.sequenceNumber = seq++;

const auto result = g_manager->UpdateProgress(update);
if (!result.has_value() && result.error().code == Notification::ErrorCode::ProgressNotFound)
{
    // Nothing to update: show a progress notification first.
}
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_UpdateProgress.png" alt="Example_WindowsNotificationManager_UpdateProgress" width="800" />
</p>

---

### Badge

Sets the badge on the taskbar icon. Packaged apps only: an unpackaged app gets `ErrorCode::NotSupported`.

```cpp
g_manager->SetBadge(5);   // numeric badge
g_manager->SetBadge(-1);  // glyph: alert
g_manager->SetBadge(0);   // clear the badge
```

**Glyph values:** `-1`=alert, `-2`=activity, `-3`=newMessage, `-4`=available, `-5`=busy, `-6`=away. A value below -6 is `ErrorCode::InvalidParameter`.

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_Badge.png" alt="Example_WindowsNotificationManager_Badge" width="800" />
</p>

---

### Remove / Query

#### Get All Notifications

Lists what is in the action centre. Packaged apps only.

```cpp
const auto result = g_manager->GetAll();
if (result.has_value())
{
    for (const Notification::NotificationRef& notification : result.value())
    {
        const uint32_t id = notification.id;
        const std::wstring& tag = notification.tag;
        const std::wstring& group = notification.group;
    }
}
```

#### Remove by ID

Removes one notification by the id `GetAll` reported. Packaged apps only.

```cpp
const auto result = g_manager->RemoveById(notificationId);
```

#### Remove by Tag

```cpp
const auto result = g_manager->RemoveByTag(L"sample", L"");
```

#### Remove All

```cpp
const auto result = g_manager->RemoveAll();
```

---

### Activation handler

The handler runs on whichever thread the OS delivers the activation on, and it is not moved to yours. `ActivationArgs::values` holds the arguments of the button that was pressed merged with the contents of every text and selection field, keyed by their ids; `rawArguments` is the untouched argument string.

When an unpackaged app is launched by clicking a toast (cold start), that activation comes the same way as any other, exactly once, and it can arrive before `Manager::Create` returns: with the calling thread an STA, it has been seen to arrive inside `Create`, on that thread. A handler must not assume the manager it belongs to already exists. The process's command line only says that COM launched it (`-ToastActivated -Embedding`); it carries nothing of the toast.

The sample app installs the handler once, at creation, and forwards it to whichever page is on screen:

```cpp
namespace
{
    std::function<void(winrt::hstring)> g_notificationHandler;

    void OnNotificationInvoked(Notification::ActivationArgs const& args)
    {
        if (g_notificationHandler)
        {
            g_notificationHandler(winrt::hstring{ args.rawArguments });
        }
    }
}

// In OnNavigatedTo - register, and marshal to the UI thread.
auto weakText = winrt::make_weak(ResultTextBlock());
auto dq = DispatcherQueue();
g_notificationHandler = [weakText, dq](winrt::hstring args)
{
    dq.TryEnqueue([weakText, args]()
    {
        if (auto text = weakText.get())
            text.Text(L"\U0001F514 Notification invoked:\n" + args);
    });
};

// In OnNavigatedFrom - unregister.
g_notificationHandler = nullptr;
```

---

### Error Codes

`Notification::ErrorCode` (`NativeToolkit::NotificationError`). The same numbers are the C ABI's `NTK_NOTIFICATION_ERROR_*`.

| Code | Name | Description |
|---|---|---|
| 0 | `None` | Success |
| 1 | `NotInitialized` | Used before `Create`, or after `Close` |
| 2 | `Disabled` | Notifications are off for this app or user |
| 3 | `InvalidPayload` | Reserved: never returned. The 1.x C ABI's JSON payload did not parse |
| 4 | `ProgressNotFound` | No notification to update, or a stale sequence number |
| 5 | `HResultFailure` | Registration, the shortcut, or the runtime bootstrap failed |
| 6 | `BadgeFailed` | The badge update failed |
| 7 | `InvalidParameter` | A bad argument, such as a badge value below -6 |
| 8 | `NotSupported` | Not available for this app type (`SetBadge` / `RemoveById` / `GetAll` for unpackaged apps), or a second manager |

### C ABI

- The same notifications for C, and for any language that can call a C DLL.
- The content is built through a handle instead of a struct, one setter at a time, and freed with `ntk_notification_content_free`.
- A registration carries `user_data` and a `release` callback. `release` is called exactly once for every registration, whatever the registering function returned, so it is where a binding frees what it allocated.
- Handles are freed with `ntk_notification_manager_free`, `ntk_notification_runtime_free` and `ntk_notification_list_free`.
- Every function may be called from any thread. Activations arrive on a thread the OS picks, and everything the activation hands over is valid only during that call.

#### The runtime, the manager and activations

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

static void NTK_CALL on_invoked(void* user_data, const ntk_notification_activation* activation)
{
    /* On a thread the OS picks. Nothing read here outlives the call. */
    size_t size = 0;
    const char* raw = ntk_notification_activation_raw_arguments(activation, &size);
    (void)raw; (void)user_data;

    /* The button's arguments and the user's input, merged, keyed by id. */
    size_t count = ntk_notification_activation_value_count(activation);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* key = ntk_notification_activation_key_at(activation, i, NULL);
        const char* value = ntk_notification_activation_value_at(activation, i, NULL);
        (void)key; (void)value;
    }
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* Called exactly once, even when the registering call failed. */
    (void)user_data;
}

/* An app without package identity loads the Windows App SDK runtime first and
   keeps the handle for as long as notifications are used. 0x00010007 is 1.7.
   A packaged app skips this. */
ntk_notification_runtime* runtime = NULL;
ntk_notification_error error = ntk_notification_runtime_initialize(0x00010007u, &runtime);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

ntk_notification_manager_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.on_invoked = &on_invoked;
options.user_data = NULL;
options.release = &release_user_data;
options.is_unpackaged = 1;                 /* 0 for a packaged (MSIX) app */
options.display_name = "MyApp";            /* required when unpackaged */
options.icon_uri = "C:\\path\\to\\app-icon.png";

ntk_notification_manager* manager = NULL;
error = ntk_notification_manager_create(&options, &manager);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_runtime_free(runtime);
    return;
}

/* Replacing the handler later: the previous registration's release follows
   once no activation is still running it. */
error = ntk_notification_manager_set_invoked_handler(manager, &on_invoked, NULL, &release_user_data);

/* Shutting down: close, free the manager, then free the runtime. */
ntk_notification_manager_close(manager);
ntk_notification_manager_free(manager);
ntk_notification_runtime_free(runtime);
```

#### Building the content, showing and scheduling

Every setter is optional except what the OS itself requires. `add_button` and `add_combo` hand back the index of what they added, which the argument and item setters then address.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

ntk_notification_content* content = NULL;
if (ntk_notification_content_create(&content) != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

/* Text and identity. UTF-8 throughout. */
ntk_notification_content_set_title(content, "Hello");
ntk_notification_content_set_body(content, "Basic toast");
ntk_notification_content_set_tag(content, "sample");
ntk_notification_content_set_group(content, "");
ntk_notification_content_set_attribution(content, "native-toolkit");
ntk_notification_content_set_scenario(content, NTK_NOTIFICATION_SCENARIO_DEFAULT);
ntk_notification_content_set_duration(content, NTK_NOTIFICATION_DURATION_SHORT);

/* Images. */
ntk_notification_content_set_hero_image(content, "ms-appx:///Assets/StoreLogo.png");
ntk_notification_content_set_inline_image(content, NULL);   /* NULL removes it */
ntk_notification_content_set_app_logo(content, "ms-appx:///Assets/StoreLogo.png",
                                      NTK_NOTIFICATION_LOGO_CROP_CIRCLE);

/* Sound: a named system sound, no looping. */
ntk_notification_content_set_audio(content, NTK_NOTIFICATION_AUDIO_KIND_EVENT,
                                   "reminder", NULL, 0);

/* Buttons. with_arguments non-zero starts an argument list to add to. */
size_t button = 0;
ntk_notification_content_add_button(content, "Open", NULL, 1, &button);
ntk_notification_content_add_button_argument(content, button, "action", "open");

/* A text field and a selection field. */
ntk_notification_content_add_text_input(content, "reply", "Type a message", NULL);

size_t combo = 0;
ntk_notification_content_add_combo(content, "opt", "Status", "busy", &combo);
ntk_notification_content_add_combo_item(content, combo, "free", "Free");
ntk_notification_content_add_combo_item(content, combo, "busy", "Busy");

/* A progress bar, and the timings. Both are ignored when scheduling. */
ntk_notification_content_set_progress(content, "Toolkit.zip", 0.3, "30%", "Downloading");
ntk_notification_content_set_expiration(content, 10);            /* seconds after delivery */
ntk_notification_content_set_expires_on_reboot(content, 0);      /* packaged apps only */
ntk_notification_content_set_timestamp(content, 1758585600000);  /* Unix milliseconds */

/* Show it now... */
ntk_notification_error error = ntk_notification_show(manager, content);

/* ...or at an absolute time, again in Unix milliseconds. */
error = ntk_notification_schedule(manager, content, 1758585660000);

ntk_notification_content_free(content);

/* Cancel a scheduled notification by tag and group. */
error = ntk_notification_cancel_scheduled(manager, "scheduled", "");
```

#### Progress, badge and the OS settings

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* Update the bar of a notification that is already showing one. */
ntk_notification_progress_update update;
memset(&update, 0, sizeof(update));
update.struct_size = (uint32_t)sizeof(update);
update.tag = "progress-sample";      /* as given to ntk_notification_show */
update.group = "";
update.value = 0.6;
update.value_string = "60%";
update.status = "Downloading";
update.sequence_number = 2;          /* yours to increase */

ntk_notification_error error = ntk_notification_update_progress(manager, &update);
if (error == NTK_NOTIFICATION_ERROR_PROGRESS_NOT_FOUND) {
    /* Nothing to update, or the sequence number was stale. */
}

/* Badge on the taskbar icon. Packaged apps only: NOT_SUPPORTED otherwise.
   5 is a number, -1 the alert glyph, 0 clears it. */
error = ntk_notification_set_badge(manager, 5);

/* What the OS reports, and the page that changes it. */
ntk_notification_setting setting = NTK_NOTIFICATION_SETTING_ENABLED;
error = ntk_notification_get_setting(manager, &setting);
if (setting != NTK_NOTIFICATION_SETTING_ENABLED) {
    error = ntk_notification_open_settings(manager);
}
```

#### Listing and removing

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* What is in the action centre. Packaged apps only. */
ntk_notification_list* list = NULL;
ntk_notification_error error = ntk_notification_get_all(manager, &list);
if (error == NTK_NOTIFICATION_ERROR_NONE) {
    size_t count = ntk_notification_list_count(list);
    size_t i;
    for (i = 0; i < count; ++i) {
        uint32_t id = ntk_notification_list_id_at(list, i);
        const char* tag = ntk_notification_list_tag_at(list, i, NULL);
        const char* group = ntk_notification_list_group_at(list, i, NULL);
        (void)id; (void)tag; (void)group;
    }
    /* The pointers above are valid until this call. */
    ntk_notification_list_free(list);
}

/* Removing: by the id get_all reported (packaged apps only), by tag and
   group, or everything this app put there. */
error = ntk_notification_remove_by_id(manager, 1u);
error = ntk_notification_remove_by_tag(manager, "sample", "");
error = ntk_notification_remove_all(manager);
```

| C++ API | C ABI |
|---|---|
| `Runtime::Initialize` / destructor | `ntk_notification_runtime_initialize` / `ntk_notification_runtime_free` |
| `Manager::Create` | `ntk_notification_manager_create` |
| `Manager::SetInvokedHandler` | `ntk_notification_manager_set_invoked_handler` |
| `Manager::Close` | `ntk_notification_manager_close` / `ntk_notification_manager_free` |
| `NotificationContent` | `ntk_notification_content_create` and its 22 setters |
| `ActivationArgs` | `ntk_notification_activation_raw_arguments` / `_value_count` / `_key_at` / `_value_at` |
| `Manager::Show` | `ntk_notification_show` |
| `Manager::Schedule` | `ntk_notification_schedule` (the time is Unix milliseconds) |
| `Manager::CancelScheduled` | `ntk_notification_cancel_scheduled` |
| `Manager::UpdateProgress` | `ntk_notification_update_progress` |
| `Manager::SetBadge` | `ntk_notification_set_badge` |
| `Manager::GetAll` | `ntk_notification_get_all` and `ntk_notification_list_*` |
| `Manager::RemoveById` / `RemoveByTag` / `RemoveAll` | `ntk_notification_remove_by_id` / `_by_tag` / `_all` |
| `Manager::GetSetting` | `ntk_notification_get_setting` |
| `Manager::OpenSettings` | `ntk_notification_open_settings` |

---

## macOS

Local notifications on macOS 15.0 and later. The macOS library 2.0.0 offers them through two public APIs over one implementation, and the sample app uses the Swift API.

| API | Names | Module / header | XCFramework |
|---|---|---|---|
| Swift API | `MacNotificationManager` | `import MacLibrary` | `mac-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `mac-native-toolkit-capi-2.0.0.xcframework` (with `mac-native-toolkit-2.0.0.xcframework`) |

- macOS 15.0 or later. Build the Swift API with Xcode 26.3 or later.
- The C ABI is described in [C ABI](#c-abi-3) at the end of this section.
- Coming from 1.x, read [Changes from 1.x](#changes-from-1x-2) and [Migrating the macOS library to 2.0.0](index.md#migrating-the-macos-library-to-200).

### MacNotificationManager

- `MacNotificationManager.shared` is the one manager of the process. It is `Sendable`, and every method may be called from any thread, except `installDelegate()`, `events` and `launchResponse()`, which are `@MainActor`.
- Events (a click on a notification, an action button, a reply) and the presentation of notifications while the app is active come through the system's notification delegate, so they need `installDelegate()` at launch (see [Setup](#setup-3)). Showing, scheduling, listing, removing, the badge, categories and the permission work without it.
- Every `completion` is called on the main queue, exactly once, and never inside the call. The completion types are `@MainActor @Sendable`, so a closure written in a SwiftUI view can use the view's state directly.
- The operations with a completion keep their 1.x form and report a `Result<_, NotificationDomainError>`. Each of them except `openNotificationSettings` also has an `async` form of the same name, which throws `NotificationDomainError` (typed throws): `requestPermission(options:presenter:)`, `getAuthorizationStatus()`, `hasPermission()`, `show`, `update`, `schedule`, `getScheduled()`, `getDelivered()`, `registerCategory`, `removeCategory(identifier:)` and `setBadgeCount`.
- The library adds the userInfo key `com.jonghyunkim.nativetoolkit` to every notification it adds, to tell its notifications from others. A userInfo of yours that uses the key is rejected (`invalidUserInfo`), and the key is removed from every userInfo the library hands back.
- Without the notification permission, the system reports success for `show`, `update` and `schedule` and shows nothing. Check `getAuthorizationStatus` or `hasPermission` first; the sample app checks the status before each of these calls and asks for the permission when it is missing. The C ABI does this check itself (see [C ABI](#c-abi-3)).
- In a process without an app bundle (a command line tool), the library does not touch the notification center: `installDelegate()` returns `.unavailable`, the operations with a completion fail with `unavailableInProcess`, and the removals without a completion do nothing.
- `setup()`, `onActionReceived`, `onTextInputActionReceived`, `setActionReceivedHandler(_:)`, `setTextInputActionReceivedHandler(_:)`, `NotificationPermissionHelper`, the use case types and `NotificationRepositoryImpl(center:)` remain with their behavior but are deprecated. This page uses their replacements.

---

### Changes from 1.x

| 1.x | 2.0.0 |
|---|---|
| `MacNotificationManager.shared.setup()` made the manager the `UNUserNotificationCenterDelegate`, replacing the app's delegate | `installDelegate()` on the main actor, in `main` or by `applicationWillFinishLaunching(_:)`. An internal delegate keeps the delegate set before it and forwards to it the notifications that are not the library's (see [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate-1)). `setup()` is deprecated and calls it (from another thread, in a later main-queue block) |
| `setActionReceivedHandler(_:)` / `setTextInputActionReceivedHandler(_:)` (`onActionReceived` / `onTextInputActionReceived`) | Handlers of `events` (see [Notification Events](#notification-events-1)). The old receivers are still called, in addition to the handlers: use one or the other |
| - | The system's request to show the app's own notification settings arrives as `NotificationEvent.openSettings`; the library opens nothing |
| Any userInfo was passed on | The key `com.jonghyunkim.nativetoolkit` is reserved (`invalidUserInfo`, 1105) |
| `registerCategory(_:)` set the categories of the notification center to those the library had registered | The library reads the categories of the notification center, changes only the one given, and writes them back: the host app's categories stay. Changes are applied in the order of the calls, and the completion comes after the change has been read back |
| `cancelScheduled`, `cancelAllScheduled`, `removeDelivered` and `removeAllDelivered` had no completion | They keep that form. A second form with a `completion` reports when the system's removal call has returned |
| `NotificationDomainError` cases carried a system `Error` | A system failure carries a `FailureDetail` (domain and code). Removed: `notificationNotFound` (1104), `removeFailed` (1202), `queryFailed` (1203) and `unknown` (1999). Added: `delegateNotInstalled` (1006), `unavailableInProcess` (1007), `notForeground` (1008) and `invalidUserInfo` (1105) (see [Error Cases](#error-cases-1)) |
| `requestPermission` reported a denial as `permissionDenied` | Unchanged. `requestPermission(options:presenter:completion:)` and its `async` form report a denial as `false` (see [Permission Request Forms](#permission-request-forms)) |
| Notifications scheduled or shown by 1.x | Listed and cancelled as before. Their responses reach `events` unless the delegate set before `installDelegate()` implements `didReceive`; then they go to that delegate |

The other 2.0.0 changes of the macOS library, such as the calls that need `await` in an `async` context, are in [Migrating the macOS library to 2.0.0](index.md#migrating-the-macos-library-to-200).

---

### Setup

Add `mac-native-toolkit-2.0.0.xcframework` to the app target (Embed & Sign) and `import MacLibrary`. Build with Xcode 26.3 or later.

#### Installing the Delegate

`installDelegate()` installs the library's `UNUserNotificationCenter` delegate. The library needs it to present its notifications while the app is active and to receive the user's responses.

- **On the main actor.** It is synchronous, never waits, does not need `NSApp`, and may be called more than once. It returns `.installed` the first time, `.alreadyInstalled` when nothing changed, `.reinstalled` when another object had replaced the library's delegate, and `.unavailable` in a process without an app bundle.
- **Before the launch ends.** Call it in `main`, in a SwiftUI `App.init`, or by `applicationWillFinishLaunching(_:)` of your application delegate (also one given with `@NSApplicationDelegateAdaptor`). Then a response that launched the app is classified as the launch response (see [Launch Response](#launch-response-1)). Installed later, from `applicationDidFinishLaunching(_:)` on, responses are still delivered, but none is the launch response.
- **Without it,** no event arrives: `events.add(_:)` and `launchResponse()` throw `NotificationDomainError.delegateNotInstalled`.
- **While the app is active,** the library presents the notifications it handles with `[.list, .banner, .sound, .badge]`.
- **The delegate set before it** (your own, or another component's) becomes the previous delegate, and receives the notifications that are not the library's (see [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate-1)). Set your own delegate before calling `installDelegate()`. The library holds the previous delegate weakly, as `UNUserNotificationCenter` holds its delegate: keep a strong reference to it in your app.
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

#### Listening at Launch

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

#### Other Notifications and the Previous Delegate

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

---

### Permission

#### Request Notification Permission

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
    <img src="images/mac/notification/Example_MacNotificationManager_RequestPermission.png" alt="Example_MacNotificationManager_RequestPermission" width="400" />
</p>

- `options` defaults to `[.alert, .sound, .badge]`.
- The system asks in Notification Center, also while the app is in the background.
- To receive a denial as `false` instead of an error, use `requestPermission(options:presenter:completion:)` or its `async` form (see [Permission Request Forms](#permission-request-forms)).

#### Check Permission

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

#### Get Authorization Status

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

#### Open Notification Settings

Opens the notification page of System Settings.

```swift
MacNotificationManager.shared.openNotificationSettings { result in
    if case .failure(let error) = result {
        // .openSettingsFailed when the system did not open the page.
        logger.error("[openNotificationSettings] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

#### Reset Notification Permission (macOS 26.3)

Use this procedure during development to reset a permission that was denied.

1. Open **System Settings** → **Notifications**.
2. **Right-click** the app in the list.
3. Select **"Reset Notifications..."**.
4. Press **"Reset Notifications"** in the confirmation dialog.
5. The permission dialog appears again at the next request.

---

### Show Notification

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

#### Immediate

`trigger` defaults to `.immediate`.

```swift
let immediateId = "\(notificationId)-\(Int(Date().timeIntervalSince1970))"
let content = makeContent(id: immediateId, title: "Immediate Notification", body: "Displayed now")
MacNotificationManager.shared.show(content: content) { result in
    // .success(()) once the system has added the request.
}
```

<p align="center">
    <img src="images/mac/notification/Example_MacNotificationManager_ShowImmediate.png" alt="Example_MacNotificationManager_ShowImmediate" width="400" />
</p>

#### Time Interval Trigger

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

#### Calendar Trigger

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

---

### Update, Cancel and Remove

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
    <img src="images/mac/notification/Example_MacNotificationManager_UpdateById.png" alt="Example_MacNotificationManager_UpdateById" width="400" />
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

---

### Scheduled Notifications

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

#### Cancel Scheduled

```swift
MacNotificationManager.shared.cancelScheduled(identifier: scheduledId)
MacNotificationManager.shared.cancelAllScheduled()
```

---

### Query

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

---

### Badge

```swift
MacNotificationManager.shared.setBadgeCount(1) { result in
    // .failure(.setBadgeFailed) when the system did not set it.
}

// 0 removes the badge.
MacNotificationManager.shared.setBadgeCount(0) { result in
}
```

The sample app checks the permission before both calls, as before `show`.

---

### Category and Actions

#### Register Category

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
    <img src="images/mac/notification/Example_MacNotificationManager_RegisterCategory.png" alt="Example_MacNotificationManager_RegisterCategory" width="400" />
</p>

- A category with the same identifier is replaced; the other categories stay, the host app's included.
- Changes are applied in the order of the calls. The completion comes after the categories have been read back: post the notifications that use the category from there.

#### Remove Category

```swift
MacNotificationManager.shared.removeCategory(identifier: categoryId) { result in
    // .failure(.invalidCategory) for an empty identifier.
}
```

---

### Notification Events

#### Adding and Removing Handlers

`MacNotificationManager.shared.events` is a `NotificationEventHub` (see [Listening at Launch](#listening-at-launch-1)). `add(_:)` returns a `NotificationEventRegistration`; pass it to `remove(_:)` when the handler is no longer needed.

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

#### Launch Response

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

---

### Errors and async Forms

#### async Forms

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

#### Permission Request Forms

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

#### Error Cases

`NotificationDomainError` (`errorCode` is the number below; `errorMessage` is a fixed English sentence):

| Code | Case | When |
|---|---|---|
| 1001 | `unsupportedOS(minimum:)` | The OS is older than macOS 15.0 |
| 1002 | `permissionDenied` | The 1.x `requestPermission` reports a denial that came without an error |
| 1003 | `permissionRequestFailed(underlying:)` | The permission request failed with a system error. The system also reports a denial this way (`UNError.notificationsNotAllowed`): the 1.x `requestPermission` passes it on as 1003 |
| 1006 | `delegateNotInstalled` | `events.add(_:)` or `launchResponse()` before `installDelegate()` |
| 1007 | `unavailableInProcess` | A process without an app bundle: the notification center was not touched |
| 1008 | `notForeground` | `presenter: .foreground` while the app was not active |
| 1101 | `invalidContent(reason:)` | An `id`, `title` or `body` outside the rules of [Show Notification](#show-notification-2) |
| 1102 | `invalidTrigger(reason:)` | A time interval not above 0 or below 60 when repeating; below 1 second for `show` and `schedule`; `.immediate` for `schedule` |
| 1103 | `invalidCategory(reason:)` | A category id that is not 1 to 64 characters, an empty identifier for `removeCategory`, or a change not seen when the categories were read back (`isCategoryNotReadBack`) |
| 1105 | `invalidUserInfo` | The userInfo uses the key `com.jonghyunkim.nativetoolkit` |
| 1201 | `addFailed(underlying:)` | The system did not add the request (`show`, `update`, `schedule`) |
| 1204 | `setBadgeFailed(underlying:)` | The system did not set the badge count |
| 1205 | `openSettingsFailed(underlying:)` | The system did not open the settings page |

`FailureDetail` carries the `NSError` domain and code that the system reported. Cases can be added in a later version. The library is built with library evolution, so a `switch` over its enums needs an `@unknown default` branch even when it lists every case.

---

### C ABI

- The same notifications for C, and for any language that can call a C library (C#, Rust, Dart, Go and others). The functions are in `MacLibraryCApi.framework` in `mac-native-toolkit-capi-2.0.0.xcframework`, which calls the Swift API: add both `mac-native-toolkit-capi-2.0.0.xcframework` and `mac-native-toolkit-2.0.0.xcframework` of the same version to the app target (Embed & Sign). The headers are `<NativeToolkitC/Common.h>` and `<NativeToolkitC/Notification.h>` (from the framework, `<MacLibraryCApi/NativeToolkitC/Notification.h>`; also in `dist/1.15.0/mac/include/NativeToolkitC/`). The requirements and the steps to add the XCFrameworks are in [Supported platform: macOS](index.md#supported-platform-macos-arm64-x86_64), and the rules common to every feature in [C ABI](index.md#c-abi-2), on the manual top.
- **The delegate.** Events and the presentation while the app is active need `ntk_notification_install`, called by the host's native code on the main thread before the launch ends: in `main`, or by `applicationWillFinishLaunching:`, as `installDelegate()` in [Installing the Delegate](#installing-the-delegate-1). It does not need `NSApp`. It is the only function that must be called on the main thread, and it checks the thread first: elsewhere it returns `NTK_NOTIFICATION_ERROR_WRONG_THREAD` at once and does nothing, also in a process without an app bundle. On the main thread in a process without an app bundle it returns `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED`. The C ABI and the Swift API install the same delegate, so either may be called, or both. Until it has been installed, the two `_add_*_listener` functions and `ntk_notification_get_launch_response_async` return `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED`; the other functions work. The rules for the previous delegate are those of [Other Notifications and the Previous Delegate](#other-notifications-and-the-previous-delegate-1).
- **Threads.** Every other function may be called from any thread, and none waits for the main thread. Completions, events and the `release` of an accepted call are called on the main thread, never inside the call when it was made on the main thread. Called from another thread, a completion may come before the function returns, so match completions by `user_data`.
- **`release`.** `NTK_NOTIFICATION_ERROR_NONE` from a function with a completion callback means accepted: the callback then comes exactly once while the process lives, and `release` (when not `NULL`) after it. A listener (`ntk_notification_add_interaction_listener`, `ntk_notification_add_settings_request_listener`) gets zero or more events until it is removed, and its `release` comes after the removal. Any other value means rejected: the callback is not called, and `release` has already been called on your thread before the function returned. A `NULL` callback is rejected. After removing a listener from another thread, events can still come until its `release`: free `user_data` there.
- **No app bundle.** Every function that can reach the notification center (all but the readers, the `_free` functions, the content setters and `ntk_notification_listener_remove`) returns `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` in a process without an app bundle, before any other check. `ntk_notification_install` checks the thread before that.
- **The content builder** (`ntk_notification_content`) copies what its setters receive and is not thread-safe. The operations copy the content, so it may be freed or changed after the call returns. `_free(NULL)` does nothing.
- **Limits of macOS.** `ntk_notification_content_create` rejects an empty id or title with `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`. An id that is not 1 to 128 characters of `A-Z`, `a-z`, `0-9`, `-` and `_`, a title above 128 characters and a body above 1024 characters are accepted by the builder and complete `show` and `schedule` with `INVALID_PARAMETER` (without the permission, `PERMISSION_DENIED` comes first). `ntk_notification_update_async` does not use the content's id: its `identifier` argument is the notification's identifier (`NULL` or `""` is `INVALID_PARAMETER` from the call), and an `identifier` outside the rules above, or a title or body above the limits, completes it with `INVALID_PARAMETER`. A category id is 1 to 64 characters. iOS has none of these limits but the empty id.
- **Structs.** A zero-filled struct with `struct_size` set to `sizeof` the struct is the default, and the `reserved` fields must be 0. A zero-filled `ntk_notification_trigger` is a `TIME_INTERVAL` trigger of 0 seconds, which is rejected: set `kind` and the fields of the kind you use. A `NULL` trigger is `IMMEDIATE`. A value out of range, an unknown bit, an empty identifier where one is required, or a bad `struct_size` returns `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`; nonzero bytes beyond the struct this version knows return `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED`. The flags of `ntk_notification_trigger` and `ntk_notification_action` are `uint8_t`.
- **Strings** are NUL-terminated UTF-8 and checked strictly: invalid UTF-8 is `INVALID_PARAMETER`. Returned text stays valid until its handle is freed. `out_size` may be `NULL`.
- **Identifiers with U+0000.** A notification whose identifier contains U+0000, which only code outside the library can create, is untested and not supported: the identifier the C ABI hands out for it may not remove or replace it.
- **Permission check.** Unlike the Swift API, `ntk_notification_show_async`, `_update_async` and `_schedule_async` read the permission first: when the status is not authorized or provisional, they complete with `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` and add nothing (`update` replaces nothing). A status that changes right after the check is not caught.
- **The permission request** needs no foreground: the system asks in Notification Center. A denial completes with `NTK_NOTIFICATION_ERROR_NONE` and the value 0.
- **`system_code`** and `ntk_last_system_code()` are always 0 on macOS.
- **Callbacks must not throw** (a C++ or C# exception, or a Rust panic, must not leave a callback) and must not block the main thread for long. Enumerations can grow: write a `default` branch.

#### Installing the delegate and receiving events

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

#### The permission and settings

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

#### The content builder, showing and scheduling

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

#### Removing and listing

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

#### The badge and categories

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

#### Error values and the Swift API

`ntk_notification_error`. Values 0 to 5 mean the same in every feature of the macOS C ABI. Every value from 0 to 20 is declared on every OS; the notification functions of macOS never return 5 to 9, 11, 12, 14 and 17.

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
