---
title: "Notification Feature (Windows)"
sidebar:
  label: "Notification Feature"
  order: 12
---

Toast notifications for **packaged** (MSIX) and **unpackaged** (plain Win32) apps, on Windows 11 or later. The Windows library offers them through two public APIs over one implementation, and the sample app uses the C++ API.

| API | Names | Header | NuGet package |
|---|---|---|---|
| C++ API | `NativeToolkit::Notification` | `<NativeToolkit/Notification.h>` | `NativeToolkit` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `NativeToolkit.CApi` |

<!-- id: nativetoolkitnotification -->
## NativeToolkit::Notification

- `Notification::Manager` is the notification service of the process. Windows registers one activation handler per process, so there is one `Manager` at a time: a second `Create` fails with `ErrorCode::NotSupported`.
- Every operation is synchronous and blocks the calling thread.
- A call returns `Notification::Result<T>`: `has_value()` tells the two cases apart, and `error()` carries a `Notification::ErrorCode` plus the raw `systemCode`, which is 0 when the library has no value from Windows.
- `Manager::Create` puts the calling thread into a multi-threaded apartment. A thread left as an MTA cannot create a `Clipboard::Session`, which needs an STA - initialise the thread as an STA first when both run on it.
- Unpackaged apps get `ErrorCode::NotSupported` from `SetBadge`, `RemoveById` and `GetAll`, which the platform offers to packaged apps only.

<!-- id: setup -->
## Setup

<!-- id: packageappxmanifest-packaged-apps -->
### Package.appxmanifest (Packaged apps)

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

<!-- id: create-the-manager-packaged-app -->
### Create the manager (packaged app)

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

<!-- id: create-the-manager-unpackaged-app -->
### Create the manager (unpackaged app)

An app without package identity loads the Windows App SDK runtime first and keeps the token alive for as long as notifications are used.

```cpp
#include <NativeToolkit/Notification.h>

namespace Notification = NativeToolkit::Notification;

// Step 1: bootstrap the Windows App SDK runtime. 0x00020000 is 2.x.
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00020000 });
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

<!-- id: close -->
### Close

```cpp
// Unregisters the process and stops activations. Doing it twice does nothing.
g_manager->Close();
g_manager.reset();
```

<!-- id: init-setting -->
## Init / Setting

<!-- id: get-notification-setting -->
### Get Notification Setting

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

<!-- id: open-notification-settings -->
### Open Notification Settings

Opens the Windows notification settings page. Use it when `GetSetting` reports anything but `Enabled`, to let the user turn notifications back on.

```cpp
const auto result = g_manager->OpenSettings();
```

<!-- id: show-notification -->
## Show Notification

Everything a toast can carry lives in `NotificationContent`. The sample fills a title, a body and a tag, and adds one thing at a time from there. The fields the sample does not show are `scenario` (how insistent the toast is: a reminder, an alarm or an incoming call), `duration`, `timestamp`, `attribution`, `appLogo`, `inlineImage` and `expiresOnReboot` (packaged apps only).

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

<!-- id: basic -->
### Basic

```cpp
const auto content = MakeContent(L"Hello", L"Basic toast", L"sample");
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="/images/windows/notification/Example_WindowsNotificationManager_ShowBasic.webp" alt="Example_WindowsNotificationManager_ShowBasic" width="800" />
</p>

<!-- id: with-buttons -->
### With Buttons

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
    <img src="/images/windows/notification/Example_WindowsNotificationManager_ShowWithButtons.webp" alt="Example_WindowsNotificationManager_ShowWithButtons" width="800" />
</p>

<!-- id: with-image -->
### With Image

```cpp
auto content = MakeContent(L"With Image", L"Toast with hero image", L"sample");
// A packaged app can use ms-appx:///; a file:/// or http(s):// URI works too.
content.heroImage = L"ms-appx:///Assets/StoreLogo.png";
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="/images/windows/notification/Example_WindowsNotificationManager_ShowWithImage.webp" alt="Example_WindowsNotificationManager_ShowWithImage" width="800" />
</p>

<!-- id: with-input -->
### With Input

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
    <img src="/images/windows/notification/Example_WindowsNotificationManager_ShowWithInput.webp" alt="Example_WindowsNotificationManager_ShowWithInput" width="800" />
</p>

<!-- id: with-progress -->
### With Progress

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
    <img src="/images/windows/notification/Example_WindowsNotificationManager_ShowWithProgress.webp" alt="Example_WindowsNotificationManager_ShowWithProgress" width="800" />
</p>

<!-- id: with-expiration -->
### With Expiration

The notification leaves the action centre once the time has passed. It is relative to delivery, and `Schedule` ignores it.

```cpp
auto content = MakeContent(L"Expires", L"This toast expires in 10 seconds", L"sample");
content.expiration = std::chrono::seconds(10);
const auto result = g_manager->Show(content);
```

<!-- id: with-audio -->
### With Audio

```cpp
auto content = MakeContent(L"Reminder", L"Toast with reminder sound", L"sample");

Notification::AudioSpec audio;
// Event: a named system sound. Mute: no sound. Uri: the sound at audio.uri.
audio.kind = Notification::AudioKind::Event;
audio.eventName = L"reminder";
content.audio = audio;

const auto result = g_manager->Show(content);
```

<!-- id: schedule-notification -->
## Schedule Notification

`Schedule` takes an absolute time as a `std::chrono::system_clock::time_point`. `expiration` and `progress` are ignored when scheduling.

```cpp
#include <chrono>

const auto when = std::chrono::system_clock::now() + std::chrono::seconds(60);
const auto content = MakeContent(L"Scheduled", L"Fires in ~1 minute", L"scheduled");
const auto result = g_manager->Schedule(content, when);
```

- The time has to be in the future. Windows refuses a time that has passed, and `Schedule` then fails with `ErrorCode::HResultFailure`.
- The app does not have to be running at that time, but the PC has to be on: when it is off at the scheduled time and stays off for more than 5 minutes after it, Windows drops the notification ([Microsoft: scheduled notifications](https://learn.microsoft.com/windows/apps/design/shell/tiles-and-notifications/scheduled-toast)).

<!-- id: cancel-scheduled -->
### Cancel Scheduled

```cpp
// The tag and the group of the scheduled notification.
const auto result = g_manager->CancelScheduled(L"scheduled", L"");
```

An empty tag or group matches any: the call above cancels every scheduled notification with the tag `scheduled`, whatever its group, and with both empty it cancels all that the app scheduled.

<!-- id: update-progress -->
## Update Progress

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
    <img src="/images/windows/notification/Example_WindowsNotificationManager_UpdateProgress.webp" alt="Example_WindowsNotificationManager_UpdateProgress" width="800" />
</p>

<!-- id: badge -->
## Badge

Sets the badge on the taskbar icon. Packaged apps only: an unpackaged app gets `ErrorCode::NotSupported`.

```cpp
g_manager->SetBadge(5);   // numeric badge
g_manager->SetBadge(-1);  // glyph: alert
g_manager->SetBadge(0);   // clear the badge
```

**Glyph values:** `-1`=alert, `-2`=activity, `-3`=newMessage, `-4`=available, `-5`=busy, `-6`=away. A value below -6 is `ErrorCode::InvalidParameter`.

<p align="center">
    <img src="/images/windows/notification/Example_WindowsNotificationManager_Badge.webp" alt="Example_WindowsNotificationManager_Badge" width="800" />
</p>

<!-- id: remove-query -->
## Remove / Query

<!-- id: get-all-notifications -->
### Get All Notifications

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

<!-- id: remove-by-id -->
### Remove by ID

Removes one notification by the id `GetAll` reported. Packaged apps only.

```cpp
const auto result = g_manager->RemoveById(notificationId);
```

<!-- id: remove-by-tag -->
### Remove by Tag

```cpp
const auto result = g_manager->RemoveByTag(L"sample", L"");
```

<!-- id: remove-all -->
### Remove All

```cpp
const auto result = g_manager->RemoveAll();
```

<!-- id: activation-handler -->
## Activation handler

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

<!-- id: error-codes -->
## Error Codes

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

<!-- id: c-abi -->
## C ABI

- The same notifications for C, and for any language that can call a C DLL.
- The content is built through a handle instead of a struct, one setter at a time, and freed with `ntk_notification_content_free`.
- A registration carries `user_data` and a `release` callback. `release` is called exactly once for every registration, whatever the registering function returned, so it is where a binding frees what it allocated.
- Handles are freed with `ntk_notification_manager_free`, `ntk_notification_runtime_free` and `ntk_notification_list_free`.
- Every function may be called from any thread. Activations arrive on a thread the OS picks, and everything the activation hands over is valid only during that call.

<!-- id: the-runtime-the-manager-and-activations -->
### The runtime, the manager and activations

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
   keeps the handle for as long as notifications are used. 0x00020000 is 2.x.
   A packaged app skips this. */
ntk_notification_runtime* runtime = NULL;
ntk_notification_error error = ntk_notification_runtime_initialize(0x00020000u, &runtime);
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

<!-- id: building-the-content-showing-and-scheduling -->
### Building the content, showing and scheduling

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

<!-- id: progress-badge-and-the-os-settings -->
### Progress, badge and the OS settings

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

<!-- id: listing-and-removing -->
### Listing and removing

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
