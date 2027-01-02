/**
 * @file Notification.h
 * @brief Toast notifications, their content and the values they carry back.
 * @details
 *  This header carries the content types, and the Manager and Runtime that
 *  use them.
 *
 *  The fields come from what the JSON payload of the 1.x C ABI accepted. That
 *  payload is gone, but the "JSON: <key>" notes below stay: they name the key
 *  each field takes the place of. One shape there does not reduce to fixed
 *  fields and is kept open: a button's arguments are an arbitrary string map.
 *
 *  Several fields are optional where a plain string would do, because the
 *  platform tells an absent value from an empty one and the two are not the
 *  same: an empty title is a blank line on the toast, an empty image URI is a
 *  failure rather than no image, and whether a button carries arguments at all
 *  is what decides its exclusivity with invokeUri. The fields that are plain
 *  strings come out identical either way.
 *
 *  Keep this header ASCII only.
 */
#pragma once

#include <chrono>
#include <cstdint>
#include <functional>
#include <optional>
#include <string>
#include <utility>
#include <vector>

#include "NativeToolkit/BuildStamp.h"
#include "NativeToolkit/Error.h"

namespace NativeToolkit::Notification {

/// How the system treats the notification. JSON: scenario.
enum class Scenario {
    Default,      ///< No scenario; the plain toast.
    Reminder,     ///< "reminder"
    Alarm,        ///< "alarm"
    Urgent,       ///< "urgent"
    IncomingCall, ///< "incomingCall"
};

/// Which sound to play. JSON: audio.type.
enum class AudioKind {
    Event,  ///< "event", the default: a named system sound.
    Mute,   ///< "mute": no sound. The loop and event fields are then ignored.
    Uri,    ///< "uri": the sound at AudioSpec::uri.
};

/// How long the toast stays on screen. JSON: duration.
enum class Duration {
    Short,  ///< The default.
    Long,   ///< "long". Required before a looping sound is allowed.
};

/// How the app logo is cropped. JSON: appLogo.crop.
enum class LogoCrop {
    None,    ///< Anything other than "circle".
    Circle,  ///< "circle"
};

/// What the notification settings of the OS report. Matches getNotificationSetting.
enum class NotificationSetting {
    Enabled                = 0,
    DisabledForApplication = 1,
    DisabledForUser        = 2,
    DisabledByGroupPolicy  = 3,
    DisabledByManifest     = 4,
};

/// The version of the Windows App Runtime to bootstrap, as 0xMMMMmmmm.
struct RuntimeVersion {
    uint32_t majorMinor = 0;  ///< The major version in the high 16 bits and the minor in the low, e.g. 0x00020000 for 2. The minor version is ignored from 2 on.
};

/// Arbitrary key/value pairs, kept in order. Used for button arguments and activation values.
using ArgumentPairs = std::vector<std::pair<std::wstring, std::wstring>>;

/**
 * @brief A button on the toast. JSON: an entry of buttons.
 * @details args and invokeUri are mutually exclusive, per button - not for the
 *          notification as a whole.
 */
struct Button {
    std::wstring                 label;      ///< JSON: label. Required.
    std::optional<ArgumentPairs> args;       ///< JSON: args. Any keys the caller likes.
    std::optional<std::wstring>  invokeUri;  ///< JSON: invokeUri.
};

/// A text field on the toast. JSON: an entry of textBoxes.
struct TextInput {
    std::wstring                id;           ///< JSON: id. Required.
    std::optional<std::wstring> placeholder;  ///< JSON: placeholder.
    std::optional<std::wstring> title;        ///< JSON: title.
};

/// One choice of a selection field. JSON: an entry of comboBoxes[].items.
struct ComboItem {
    std::wstring id;     ///< JSON: id. Required.
    std::wstring label;  ///< JSON: label. Required.
};

/// A selection field on the toast. JSON: an entry of comboBoxes.
struct ComboInput {
    std::wstring           id;                ///< JSON: id. Required.
    std::wstring           title;             ///< JSON: title.
    std::wstring           defaultSelection;  ///< JSON: defaultSelection. Not checked against items.
    std::vector<ComboItem> items;             ///< JSON: items. The choices, in order.
};

/// The app logo override. JSON: appLogo.
struct AppLogo {
    std::wstring uri;                  ///< JSON: appLogo.uri. Required once appLogo is given.
    LogoCrop     crop = LogoCrop::None;///< JSON: appLogo.crop.
};

/// The sound. JSON: audio.
struct AudioSpec {
    AudioKind    kind = AudioKind::Event;  ///< JSON: audio.type.
    std::wstring eventName;   ///< JSON: audio.event, e.g. "reminder", "alarm", "loopingAlarm", "loopingCall".
    std::optional<std::wstring> uri;  ///< JSON: audio.uri. Required when kind is Uri.
    bool         loop = false;///< JSON: audio.loop. Requires Duration::Long.
};

/**
 * @brief The progress bar. JSON: progress.
 * @details valueStr and status are optional because the presence of the key,
 *          not its content, decides whether the bar binds that part at all.
 */
struct ProgressSpec {
    std::optional<std::wstring> title;        ///< JSON: progress.title.
    double                      value = 0.0;  ///< JSON: progress.value. Not range checked.
    std::optional<std::wstring> valueStr;     ///< JSON: progress.valueStr.
    std::optional<std::wstring> status;       ///< JSON: progress.status.
};

/**
 * @brief Everything a toast can carry.
 * @details
 *  Schedule ignores expiration and progress, and an unpackaged app ignores
 *  expiresOnReboot; both are how the implementation behaves today and the C++
 *  API does not change it.
 */
struct NotificationContent {
    std::optional<std::wstring> title;            ///< JSON: title. Shown first.
    std::optional<std::wstring> body;             ///< JSON: body. Shown second.
    std::wstring                tag;              ///< JSON: tag.
    std::wstring                group;            ///< JSON: group.
    Scenario                    scenario = Scenario::Default;  ///< JSON: scenario.
    std::optional<std::wstring> heroImage;        ///< JSON: heroImage.
    std::optional<std::wstring> inlineImage;      ///< JSON: inlineImage.
    std::optional<AppLogo>      appLogo;          ///< JSON: appLogo.
    std::optional<std::wstring> attribution;      ///< JSON: attribution.
    Duration                    duration = Duration::Short;    ///< JSON: duration.
    std::optional<AudioSpec>    audio;            ///< JSON: audio. Absent leaves the sound to the OS.
    std::vector<Button>         buttons;          ///< At most five.
    std::vector<TextInput>      textInputs;       ///< JSON: textBoxes.
    std::vector<ComboInput>     comboInputs;      ///< JSON: comboBoxes.
    std::optional<ProgressSpec> progress;         ///< Ignored when scheduling.
    std::optional<std::chrono::system_clock::time_point> timestamp;   ///< JSON: timestamp, an absolute time.
    std::optional<std::chrono::seconds>                  expiration;  ///< JSON: expiration, relative to delivery.
    bool                        expiresOnReboot = false;              ///< Packaged apps only.
};

/// What to change on a notification that is already showing a progress bar.
struct ProgressUpdate {
    std::wstring tag;                 ///< The tag the notification was shown with.
    std::wstring group;               ///< The group the notification was shown with.
    double       value = 0.0;         ///< 0.0 to 1.0.
    std::wstring valueString;         ///< The text shown for the value, in place of the percentage.
    std::wstring status;              ///< The status text of the bar.
    uint32_t     sequenceNumber = 0;  ///< The caller owns this; the OS rejects stale ones. 0 is always applied.
};

/// A notification that is currently in the action centre.
struct NotificationRef {
    uint32_t     id = 0;  ///< What RemoveById takes.
    std::wstring tag;     ///< The tag it was shown with.
    std::wstring group;   ///< The group it was shown with.
};

/**
 * @brief What the user did, as it reaches the invoked handler.
 * @details
 *  values holds the merged dictionary the OS hands over: the arguments of the
 *  button that was pressed, whatever the platform added, and the contents of
 *  every text and selection field, keyed by their ids. A field overwrites an
 *  argument of the same name.
 */
struct ActivationArgs {
    ArgumentPairs values;        ///< See above.
    std::wstring  rawArguments;  ///< The untouched argument string, for anything values cannot express.
};

/// What Manager::Create needs to know about the app it is running in.
struct ManagerOptions {
    /// Called when the user acts on a notification, on whichever thread the OS
    /// delivers the activation. Leaving it empty means activations are dropped.
    std::function<void(const ActivationArgs&)> onInvoked;

    bool         isPackaged = true;  ///< False for a plain Win32 app with no package identity.

    /**
     * @brief Required when isPackaged is false, and then more than a label: it
     *        is the app's AUMID.
     * @details Create names the Start Menu shortcut after it, derives the
     *          activator CLSID from it, and writes
     *          `HKCU\Software\Classes\AppUserModelId\<displayName>`, including
     *          CustomActivator - the value that routes an activation to a
     *          process that is already running. Those writes overwrite, so two
     *          apps that pass the same displayName take each other's
     *          activations. A value left there by an earlier Windows App SDK
     *          registration of the same AUMID is replaced.
     */
    std::wstring displayName;
    std::wstring iconUri;            ///< Required when isPackaged is false.
};

/**
 * @brief The Windows App Runtime, held for as long as notifications are used.
 * @details
 *  Only an unpackaged app needs this: a packaged one already has the runtime.
 *  Destroying the token shuts the bootstrapper down again, which the 1.x C
 *  ABI never did: initWinAppSdk had no counterpart and left the runtime
 *  loaded for the life of the process. The 2.x C ABI has the matching
 *  pair as well - ntk_notification_runtime_free shuts it down, waiting for
 *  the last manager to close first.
 *
 *  Move only, because shutting the runtime down twice is not the same as
 *  shutting it down once.
 */
class Runtime {
public:
    /**
     * @brief Makes the runtime of that version available to this process.
     * @details
     *  For an unpackaged app only, and before Manager::Create. A packaged app
     *  has the runtime through its package and does not call this.
     *  Nothing in the types enforces that; calling it from a packaged app is
     *  an HRESULT failure from the bootstrapper.
     *
     * @param version The major and minor version, as 0xMMMMmmmm.
     * @retval HResultFailure The bootstrapper refused; systemCode holds its HRESULT.
     */
    static Result<Runtime> Initialize(RuntimeVersion version);

    /// Takes over other's runtime; other then holds none.
    Runtime(Runtime&& other) noexcept;
    /// Shuts down the runtime this one held, then takes over other's.
    Runtime& operator=(Runtime&& other) noexcept;
    Runtime(const Runtime&) = delete;
    Runtime& operator=(const Runtime&) = delete;
    ~Runtime();

    /// Shuts the runtime down. Doing it twice is allowed and does nothing.
    void Close() noexcept;

private:
    Runtime() = default;
    bool held_ = false;
};

namespace Detail { class TestAccess; }

/**
 * @brief The notification service of this process.
 * @details
 *  Windows registers one activation handler per process, so there can be one
 *  Manager at a time and a second Create fails with NotSupported rather than
 *  quietly taking the first one's place. Move only, for the same reason as
 *  Runtime.
 *
 *  Every operation is synchronous and blocks the calling thread, including the
 *  ones the platform exposes asynchronously; that is what the implementation
 *  does today and the C++ API does not change it.
 *
 *  **Where the handler runs.** On whichever thread the OS delivers the
 *  activation, and it is not moved to yours: a handler that touches UI has to
 *  marshal to the UI thread itself. It is called outside the
 *  library's own locks.
 *
 *  **The first activation can arrive before Create returns.** When an
 *  unpackaged app is launched by clicking a toast (cold start), that
 *  activation comes the same way as every other one, exactly once, and can
 *  arrive as soon as Create has registered the process, before Create
 *  returns. With the calling thread an STA it has been seen to arrive inside
 *  Create, on that thread. A handler must not assume the Manager it was given
 *  to already exists. The process's command line says only that COM
 *  launched it (`-ToastActivated -Embedding`); it carries nothing of the
 *  toast.
 *
 *  **COM.** Create initialises COM on the calling thread as a multi-threaded
 *  apartment, accepts RPC_E_CHANGED_MODE when the thread already has another
 *  apartment, and never uninitialises it. A thread that Create
 *  leaves as an MTA cannot then create a Clipboard::Session, which needs an
 *  STA: initialise the thread as an STA first if both run on it.
 *
 *  **Unpackaged apps** get NotSupported from SetBadge, RemoveById and GetAll,
 *  which the platform offers to packaged apps only.
 */
class Manager {
public:
    /**
     * @brief Registers this process for notifications.
     * @details The handler in options is installed before the registration,
     *          so an activation that arrives during it is not lost.
     * @retval InvalidParameter An unpackaged app without a display name or an icon.
     * @retval HResultFailure   COM, the shortcut or the activator registration failed.
     * @retval NotSupported     A Manager already exists in this process.
     */
    static Result<Manager> Create(const ManagerOptions& options);

    /// Takes over other's registration; other is left closed.
    Manager(Manager&& other) noexcept;
    /// Closes this one, then takes over other's registration.
    Manager& operator=(Manager&& other) noexcept;
    Manager(const Manager&) = delete;
    Manager& operator=(const Manager&) = delete;
    ~Manager();

    /**
     * @brief Replaces the activation handler.
     * @details An empty handler drops activations. Takes effect for the next
     *          activation; one being delivered right now finishes with the
     *          handler it started with.
     */
    void SetInvokedHandler(std::function<void(const ActivationArgs&)> handler);

    /**
     * @brief Unregisters.
     * @details The registration is revoked before the handler is dropped, so an
     *          activation cannot arrive with nothing to receive it.
     *          Doing it twice is allowed and does nothing. Returns nothing:
     *          there is nothing a caller could do about a failure to
     *          unregister, and ntk_notification_manager_close says as much.
     */
    void Close() noexcept;

    /**
     * @brief Shows a notification now.
     * @details The content is checked before anything is built. A content that
     *          breaks a rule - a sixth button, a looping sound on a short
     *          toast - is refused whole rather than shown in part.
     * @retval NotInitialized   Closed, or moved from.
     * @retval Disabled         Notifications are off for this app or this user.
     * @retval InvalidParameter The content breaks one of the rules.
     * @retval HResultFailure   The platform refused, for instance an image URI that does not parse.
     */
    Result<void> Show(const NotificationContent& content);

    /**
     * @brief Shows a notification at a time.
     * @details
     *  Expiration and the progress data are ignored: the scheduled
     *  notification is given neither.
     *
     *  The time has to be in the future: Windows refuses a time that has
     *  passed, and this fails with HResultFailure. The app does not have to be
     *  running at that time, but the PC has to be on: when it is off at the
     *  scheduled time and stays off for more than 5 minutes after it, Windows
     *  drops the notification.
     * @retval NotInitialized   Closed, or moved from.
     * @retval Disabled         Notifications are off for this app or this user.
     * @retval InvalidParameter The content breaks one of the rules.
     * @retval HResultFailure   The platform refused.
     */
    Result<void> Schedule(const NotificationContent& content,
                          std::chrono::system_clock::time_point when);

    /**
     * @brief Takes back a scheduled notification, by the tag and group it was given.
     * @details An empty tag or group matches any, so with both empty every
     *          notification this app scheduled is cancelled.
     * @retval NotInitialized Closed, or moved from.
     * @retval HResultFailure The platform refused.
     */
    Result<void> CancelScheduled(const std::wstring& tag, const std::wstring& group);

    /**
     * @brief Changes the progress bar of a notification that is showing.
     * @details The sequence number is the caller's to keep: the OS discards an
     *          update whose number is not newer than the last it saw. 0 is
     *          always applied.
     * @retval NotInitialized   Closed, or moved from.
     * @retval ProgressNotFound No such notification, or the update was stale.
     * @retval HResultFailure   The platform refused.
     */
    Result<void> UpdateProgress(const ProgressUpdate& update);

    /**
     * @brief Sets the badge on the taskbar icon.
     * @details
     *  The sign decides the meaning: a positive value is a count with no upper
     *  limit, zero clears the badge, and -1 to -6 name the glyphs alert,
     *  activity, newMessage, available, busy and away.
     * @retval NotInitialized   Closed, or moved from.
     * @retval InvalidParameter A value below -6.
     * @retval BadgeFailed      The platform refused.
     * @retval NotSupported     An unpackaged app.
     */
    Result<void> SetBadge(int value);

    /**
     * @brief Removes one notification from the action centre.
     * @retval NotInitialized Closed, or moved from.
     * @retval HResultFailure The platform refused.
     * @retval NotSupported   An unpackaged app.
     */
    Result<void> RemoveById(uint32_t id);

    /**
     * @brief Removes the notifications with a tag and group from the action centre.
     * @retval NotInitialized Closed, or moved from.
     * @retval HResultFailure The platform refused.
     */
    Result<void> RemoveByTag(const std::wstring& tag, const std::wstring& group);

    /**
     * @brief Removes every notification of this app from the action centre.
     * @retval NotInitialized Closed, or moved from.
     * @retval HResultFailure The platform refused.
     */
    Result<void> RemoveAll();

    /**
     * @brief The notifications of this app in the action centre.
     * @retval NotInitialized Closed, or moved from.
     * @retval HResultFailure The platform refused.
     * @retval NotSupported   An unpackaged app.
     */
    Result<std::vector<NotificationRef>> GetAll();

    /**
     * @brief Whether the OS lets this app show notifications, and if not, why.
     * @retval NotInitialized Closed, or moved from.
     * @retval HResultFailure The setting could not be read.
     */
    Result<NotificationSetting> GetSetting();

    /**
     * @brief Opens the notification page of the Windows settings.
     * @retval NotInitialized Closed, or moved from.
     * @retval HResultFailure The settings could not be launched.
     */
    Result<void> OpenSettings();

private:
    // Create registers this process with the OS, which a test host cannot do.
    // This lets the library's own tests build a Manager without it; nothing
    // outside the library can define the class it names.
    friend class Detail::TestAccess;

    Manager() = default;
    bool held_ = false;
};

}  // namespace NativeToolkit::Notification
