/**
 * @file Notification.h
 * @brief Notifications: content and channel builders, showing, scheduling, progress, the
 *        permission, and interaction and shown events.
 *
 * Rules for the whole C ABI (C ABI design part 1, chapter 1): every function may be called from any
 * thread and never waits for the main thread; completions, events and accepted releases arrive on
 * the main thread, and an exception must not leave one of those callbacks (the process ends); strings
 * are NUL-terminated UTF-8; this header is C99, includes only <stddef.h> and <stdint.h>, and is ASCII
 * only. The declarations are those of Appendix A of the C ABI design
 * part 2, which scripts/check_c_abi_contract_android.py compares with this file.
 *
 * Operations run on the calling thread unless they say they are asynchronous. An asynchronous call
 * returns whether it was accepted; a call rejected on entry never calls the completion, and calls
 * release on the calling thread before it returns. Completions, events and the release of an accepted
 * registration come on the main thread, never inside the call that registered them; called off the
 * main thread, a completion may come before the call returns, so match it through user_data.
 *
 * The content and channel builders start from the library's defaults, copy what their setters receive,
 * may be used before initialization, and are not thread-safe. NULL in a setter resets an optional item
 * to its default. Where the Kotlin API adjusts a value, these functions return INVALID_PARAMETER instead.
 * Resource names (icons, pictures, layouts, view IDs) are looked up when the content is passed to show,
 * update, schedule or a progress function, not by the setters: icons and pictures as drawable, then
 * mipmap, layouts as layout, view IDs as id. Event readers return pointers that stay valid until the
 * event is freed; out_size may be NULL, and receives 0 with NULL. A reader given NULL returns NULL or 0
 * (BODY_TAP for the kind).
 */
#ifndef NATIVETOOLKITC_NOTIFICATION_H
#define NATIVETOOLKITC_NOTIFICATION_H

#include "Common.h"

#ifdef __cplusplus
extern "C" {
#endif

/** The error of a notification function or completion: one of NTK_NOTIFICATION_ERROR_*. Values 0 to 5 mean
    the same in every feature of the Android C ABI. */
typedef int32_t ntk_notification_error;
/** The values of ntk_notification_error. */
enum {
    NTK_NOTIFICATION_ERROR_NONE = 0,                  /**< Success. */
    NTK_NOTIFICATION_ERROR_INVALID_PARAMETER = 1,     /**< A bad argument: NULL where not allowed, invalid UTF-8, a value out of range, a struct_size below the 2.0.0 size or above 4096, or a nonzero reserved field. */
    NTK_NOTIFICATION_ERROR_NOT_INITIALIZED = 2,       /**< Called before the C ABI is initialized (see ntk_android_init). */
    NTK_NOTIFICATION_ERROR_NOT_SUPPORTED = 3,         /**< A nonzero value in the part of a struct this version does not know. */
    NTK_NOTIFICATION_ERROR_UNKNOWN = 4,               /**< Any other failure (logcat has the detail). */
    NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY = 5,         /**< An allocation failed. */
    NTK_NOTIFICATION_ERROR_CANCELED = 6,              /**< The permission request was canceled with ntk_notification_cancel_permission_request. */
    NTK_NOTIFICATION_ERROR_CANCELED_BY_SYSTEM = 7,    /**< The Activity showing the permission dialog was destroyed. */
    NTK_NOTIFICATION_ERROR_NOT_FOREGROUND = 8,        /**< The permission or a settings screen was asked for from the background. */
    NTK_NOTIFICATION_ERROR_HOST_START_FAILED = 9,     /**< The library's transparent Activity did not start. */
    NTK_NOTIFICATION_ERROR_PERMISSION_DENIED = 10,    /**< The notification permission is missing, or the app's notifications are off. */
    NTK_NOTIFICATION_ERROR_EXACT_ALARM_NOT_ALLOWED = 11, /**< An exact schedule for a future time without the exact alarm permission. */
    NTK_NOTIFICATION_ERROR_RESOURCE_NOT_FOUND = 12,   /**< An icon, image, layout or view name was not found. */
    NTK_NOTIFICATION_ERROR_STORAGE_FAILED = 13,       /**< The saved schedules could not be written. */
    NTK_NOTIFICATION_ERROR_SERVICE_START_NOT_ALLOWED = 14, /**< Android refused to start or reach the progress foreground service. */
    NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED = 15   /**< No settings screen could be opened. */
};

/** The screen ntk_notification_open_settings_async opens: one of NTK_NOTIFICATION_SETTINGS_TARGET_*. */
typedef int32_t ntk_notification_settings_target;
/** The values of ntk_notification_settings_target. */
enum {
    NTK_NOTIFICATION_SETTINGS_TARGET_NOTIFICATIONS = 0, /**< The notification settings of the app. */
    NTK_NOTIFICATION_SETTINGS_TARGET_APP_DETAILS = 1, /**< The app details screen. */
    NTK_NOTIFICATION_SETTINGS_TARGET_EXACT_ALARM = 2  /**< The exact alarm permission screen. */
};

/** Which screen opened: one of NTK_NOTIFICATION_SETTINGS_RESULT_*. */
typedef int32_t ntk_notification_settings_result;
/** The values of ntk_notification_settings_result. */
enum {
    NTK_NOTIFICATION_SETTINGS_RESULT_OPENED = 0,      /**< The requested screen opened. */
    NTK_NOTIFICATION_SETTINGS_RESULT_OPENED_FALLBACK = 1 /**< The requested screen was not available; the app details screen opened. */
};

/** The answer to a permission request: one of NTK_NOTIFICATION_PERMISSION_RESULT_*. */
typedef int32_t ntk_notification_permission_result;
/** The values of ntk_notification_permission_result. */
enum {
    NTK_NOTIFICATION_PERMISSION_RESULT_GRANTED = 0,   /**< Granted, already granted, or not needed (Android 12L and lower). */
    NTK_NOTIFICATION_PERMISSION_RESULT_DENIED = 1     /**< Denied. */
};

/** What a tap on the body does: one of NTK_NOTIFICATION_TAP_*. */
typedef int32_t ntk_notification_tap;
/** The values of ntk_notification_tap. */
enum {
    NTK_NOTIFICATION_TAP_OPEN_APP = 0,                /**< The default: open the app and send a BODY_TAP event. */
    NTK_NOTIFICATION_TAP_EVENT_ONLY = 1,              /**< Send a BODY_TAP event only. */
    NTK_NOTIFICATION_TAP_NONE = 2                     /**< Nothing happens. */
};

/** The kind of an interaction event: one of NTK_NOTIFICATION_EVENT_KIND_*. */
typedef int32_t ntk_notification_event_kind;
/** The values of ntk_notification_event_kind. */
enum {
    NTK_NOTIFICATION_EVENT_KIND_BODY_TAP = 0,         /**< The body was tapped. */
    NTK_NOTIFICATION_EVENT_KIND_ACTION = 1,           /**< A button or a custom view click: see ntk_notification_interaction_action_id. */
    NTK_NOTIFICATION_EVENT_KIND_DISMISS = 2           /**< The notification was swiped away. */
};

/** A notification being built. Not thread-safe; usable before initialization. Setters copy their arguments. */
typedef struct ntk_notification_content ntk_notification_content;
/** A channel being built. Not thread-safe; usable before initialization. */
typedef struct ntk_notification_channel ntk_notification_channel;
/** An event listener registration. */
typedef struct ntk_notification_listener ntk_notification_listener;
/** A tap, an action or a dismissal. Owned by the receiver: free it. */
typedef struct ntk_notification_interaction ntk_notification_interaction;
/** A scheduled notification was shown. Owned by the receiver: free it. */
typedef struct ntk_notification_shown ntk_notification_shown;

/** Called once on the main thread with the result of ntk_notification_open_settings_async. result is
    meaningful when error is NONE; system_code is always 0. */
typedef void (NTK_CALL *ntk_notification_settings_fn)(void* user_data, ntk_notification_error error,
                                                      uint32_t system_code,
                                                      ntk_notification_settings_result result);
/** Called once on the main thread with the answer to ntk_notification_request_permission. result is
    meaningful when error is NONE; system_code is always 0. */
typedef void (NTK_CALL *ntk_notification_permission_fn)(void* user_data, uint64_t request_id,
                                                        ntk_notification_error error, uint32_t system_code,
                                                        ntk_notification_permission_result result);
/** A tap, an action or a dismissal, on the main thread. The receiver owns event: free it with
    ntk_notification_interaction_free, now or later. */
typedef void (NTK_CALL *ntk_notification_interaction_fn)(void* user_data, ntk_notification_interaction* event);
/** A scheduled notification was shown, on the main thread. The receiver owns event: free it with
    ntk_notification_shown_free, now or later. */
typedef void (NTK_CALL *ntk_notification_shown_fn)(void* user_data, ntk_notification_shown* event);

#pragma pack(push, 8)
/** Zero-filled apart from struct_size, and with trigger_at_millis set, it is the default schedule. */
typedef struct ntk_notification_schedule_options {
    uint32_t struct_size;                         /**< sizeof(ntk_notification_schedule_options). */
    uint32_t reserved0;                           /**< 0. */
    int64_t  trigger_at_millis;                   /**< Unix time in milliseconds; at least 1. */
    int32_t  inexact;                             /**< Nonzero: an inexact alarm. */
    int32_t  not_allow_while_idle;                /**< Nonzero: not while idle (Doze). */
    int32_t  not_persist_across_boot;             /**< Nonzero: not restored after a reboot. */
    int32_t  alarm_type;                          /**< 0 (RTC_WAKEUP) or 1 (RTC). */
} ntk_notification_schedule_options;

/** An action button. title and action_id are required. */
typedef struct ntk_notification_action {
    uint32_t    struct_size;                  /**< sizeof(ntk_notification_action). */
    uint32_t    reserved0;                    /**< 0. */
    const char* title;                        /**< The button label; required. */
    const char* action_id;                        /**< Delivered in the ACTION event. */
    const char* icon_name;                        /**< NULL: no icon. */
    int32_t     launch_app;                       /**< Nonzero: open the app when pressed. */
    int32_t     allow_generated_replies;      /**< Nonzero: setAllowGeneratedReplies(true). */
    int32_t     semantic_action;              /**< 0 to 12: NotificationCompat.Action.SEMANTIC_ACTION_*. */
    int32_t     contextual;                   /**< Nonzero: setContextual(true). */
    int32_t     no_user_interface;                /**< Nonzero: the action does not show UI. */
    uint32_t    reserved1;                    /**< 0. */
} ntk_notification_action;
#pragma pack(pop)

/** Shows the notification now, looking up its resource names. PERMISSION_DENIED when notifications are not
    allowed (checked before showing). */
ntk_notification_error NTK_CALL ntk_notification_show(const ntk_notification_content* content);
/** Replaces the notification with the same ID and tag. PERMISSION_DENIED when notifications are not allowed
    (checked before updating). */
ntk_notification_error NTK_CALL ntk_notification_update(const ntk_notification_content* content);
/** Removes the notification with this ID and tag (NULL: no tag). */
ntk_notification_error NTK_CALL ntk_notification_remove(int32_t id, const char* tag);
/** Removes every notification of the app. */
ntk_notification_error NTK_CALL ntk_notification_remove_all(void);
/** Creates the channel the builder describes, and its group when it has one. */
ntk_notification_error NTK_CALL ntk_notification_create_channel(const ntk_notification_channel* channel);
/** Deletes the channel with this ID. */
ntk_notification_error NTK_CALL ntk_notification_delete_channel(const char* channel_id);
/** Schedules the notification at schedule->trigger_at_millis. Writes the saved schedules on the calling
    thread. A future exact schedule without the exact alarm permission returns EXACT_ALARM_NOT_ALLOWED; a
    past one without the notification permission returns PERMISSION_DENIED. */
ntk_notification_error NTK_CALL ntk_notification_schedule(const ntk_notification_content* content,
                                                          const ntk_notification_schedule_options* schedule);
/** Cancels the schedule with this ID and tag (NULL: no tag). */
ntk_notification_error NTK_CALL ntk_notification_cancel_scheduled(int32_t id, const char* tag);
/** Cancels only schedules persisted across boot (as in 1.x). */
ntk_notification_error NTK_CALL ntk_notification_cancel_all_scheduled(void);
/** Shows content as a progress notification of a foreground service. content needs a progress bar; the
    library sets ongoing, auto cancel and alert once itself. Reports whether the request reached the
    service: a failure inside it only appears in logcat. The same holds for update and complete. */
ntk_notification_error NTK_CALL ntk_notification_start_progress(const ntk_notification_content* content);
/** Updates the progress notification with content, which needs a progress bar. */
ntk_notification_error NTK_CALL ntk_notification_update_progress(const ntk_notification_content* content);
/** Ends the foreground service and shows content as the finished notification: the bar at its maximum (an
    indeterminate bar stays indeterminate), not ongoing, and removed when tapped. content needs a progress
    bar. */
ntk_notification_error NTK_CALL ntk_notification_complete_progress(const ntk_notification_content* content);
/** Stops the progress service and removes its notification. */
ntk_notification_error NTK_CALL ntk_notification_stop_progress(void);
/** *out_value is 1 when the app holds the notification permission (always on Android 12L and lower), else
    0. */
ntk_notification_error NTK_CALL ntk_notification_has_permission(int32_t* out_value);
/** *out_value is 1 when the notifications of the app are enabled, else 0. */
ntk_notification_error NTK_CALL ntk_notification_are_enabled(int32_t* out_value);
/** *out_value is 1 when a schedule with this ID and tag (NULL: no tag) exists, else 0. Sees only schedules
    persisted across boot (as in 1.x). */
ntk_notification_error NTK_CALL ntk_notification_is_scheduled(int32_t id, const char* tag, int32_t* out_value);
/** *out_value is 1 when the app may schedule exact alarms, else 0. */
ntk_notification_error NTK_CALL ntk_notification_can_schedule_exact_alarms(int32_t* out_value);
/** Opens a settings screen. Asynchronous; needs the app in the foreground: called from the background, it
    is accepted and completes with NOT_FOREGROUND. */
ntk_notification_error NTK_CALL ntk_notification_open_settings_async(ntk_notification_settings_target target,
                                                                     ntk_notification_settings_fn callback,
                                                                     void* user_data, ntk_release_fn release);
/** Asks for the notification permission. Asynchronous; when the permission is not granted yet, needs the
    app in the foreground. out_request_id may be NULL. */
ntk_notification_error NTK_CALL ntk_notification_request_permission(ntk_notification_permission_fn callback,
                                                                    void* user_data, ntk_release_fn release,
                                                                    uint64_t* out_request_id);
/** The request completes with CANCELED. Never waits. Does nothing after completion or for an unknown ID;
    returns NONE before initialization. */
ntk_notification_error NTK_CALL ntk_notification_cancel_permission_request(uint64_t request_id);
/** Registers callback for taps, actions and dismissals. Those that came while no listener was registered
    (up to 32) arrive at the first listener added. release may be NULL. */
ntk_notification_error NTK_CALL ntk_notification_add_interaction_listener(ntk_notification_interaction_fn callback,
                                                                          void* user_data, ntk_release_fn release,
                                                                          ntk_notification_listener** out_listener);
/** Registers callback for scheduled notifications that were shown. These events are not kept while no
    listener is registered. release may be NULL. */
ntk_notification_error NTK_CALL ntk_notification_add_shown_listener(ntk_notification_shown_fn callback,
                                                                    void* user_data, ntk_release_fn release,
                                                                    ntk_notification_listener** out_listener);
/** The handle is invalid afterwards. Does nothing for NULL. Removed on the main thread, no event reaches
    the callback afterwards; removed elsewhere, events may still come until release runs. The library never
    removes a listener by itself. */
void NTK_CALL ntk_notification_listener_remove(ntk_notification_listener* listener);

/** Creates a content builder with the notification's ID, title and message. Free it with
    ntk_notification_content_free. */
ntk_notification_error NTK_CALL ntk_notification_content_create(int32_t id, const char* title, const char* message,
                                                                ntk_notification_content** out_content);
/** Releases the builder. Does nothing for NULL. */
void NTK_CALL ntk_notification_content_free(ntk_notification_content* content);
/** The tag; with the ID it identifies the notification. NULL: no tag. */
ntk_notification_error NTK_CALL ntk_notification_content_set_tag(ntk_notification_content* content, const char* value);
/** The channel, copied: changing or freeing the channel builder later does not change the content. NULL
    resets it. */
ntk_notification_error NTK_CALL ntk_notification_content_set_channel(ntk_notification_content* content,
                                                                     const ntk_notification_channel* channel);
/** The small icon, a drawable or mipmap resource name. NULL resets it. */
ntk_notification_error NTK_CALL ntk_notification_content_set_small_icon(ntk_notification_content* content,
                                                                        const char* name);
/** The large icon, a drawable or mipmap resource name. NULL resets it. */
ntk_notification_error NTK_CALL ntk_notification_content_set_large_icon(ntk_notification_content* content,
                                                                        const char* name);
/** The priority, -2 to 2 (NotificationCompat.PRIORITY_*). */
ntk_notification_error NTK_CALL ntk_notification_content_set_priority(ntk_notification_content* content, int32_t value);
/** Nonzero: setAutoCancel(true), a tap removes the notification. */
ntk_notification_error NTK_CALL ntk_notification_content_set_auto_cancel(ntk_notification_content* content,
                                                                         int32_t value);
/** Nonzero: setOngoing(true). */
ntk_notification_error NTK_CALL ntk_notification_content_set_ongoing(ntk_notification_content* content, int32_t value);
/** The sub text (setSubText). NULL resets it. */
ntk_notification_error NTK_CALL ntk_notification_content_set_sub_text(ntk_notification_content* content,
                                                                      const char* value);
/** Nonzero: show the timestamp (setShowWhen). */
ntk_notification_error NTK_CALL ntk_notification_content_set_show_timestamp(ntk_notification_content* content,
                                                                            int32_t value);
/** The timestamp in Unix milliseconds, 0 or more (setWhen). */
ntk_notification_error NTK_CALL ntk_notification_content_set_timestamp(ntk_notification_content* content,
                                                                       int64_t unix_ms);
/** A sound URI (setSound). NULL resets it. */
ntk_notification_error NTK_CALL ntk_notification_content_set_sound(ntk_notification_content* content,
                                                                   const char* uri);
/** A category such as "status" (setCategory). NULL resets it. */
ntk_notification_error NTK_CALL ntk_notification_content_set_category(ntk_notification_content* content,
                                                                      const char* value);
/** The lock-screen visibility, -1 to 1: secret, private, public (setVisibility). */
ntk_notification_error NTK_CALL ntk_notification_content_set_visibility(ntk_notification_content* content,
                                                                        int32_t value);
/** The accent color, ARGB (setColor). */
ntk_notification_error NTK_CALL ntk_notification_content_set_color(ntk_notification_content* content, uint32_t argb);
/** The number (setNumber). */
ntk_notification_error NTK_CALL ntk_notification_content_set_number(ntk_notification_content* content, int32_t value);
/** The ticker text (setTicker). NULL resets it. */
ntk_notification_error NTK_CALL ntk_notification_content_set_ticker(ntk_notification_content* content,
                                                                    const char* value);
/** The group key (setGroup). NULL: no group. */
ntk_notification_error NTK_CALL ntk_notification_content_set_group(ntk_notification_content* content, const char* key);
/** Nonzero: the summary of its group (setGroupSummary). */
ntk_notification_error NTK_CALL ntk_notification_content_set_group_summary(ntk_notification_content* content,
                                                                           int32_t value);
/** Which notifications of the group alert, 0 to 2: all, summary, children (setGroupAlertBehavior). */
ntk_notification_error NTK_CALL ntk_notification_content_set_group_alert_behavior(ntk_notification_content* content,
                                                                                  int32_t value);
/** The sort key within the group (setSortKey). NULL resets it. */
ntk_notification_error NTK_CALL ntk_notification_content_set_sort_key(ntk_notification_content* content,
                                                                      const char* value);
/** Nonzero: alert only the first time (setOnlyAlertOnce). */
ntk_notification_error NTK_CALL ntk_notification_content_set_only_alert_once(ntk_notification_content* content,
                                                                             int32_t value);
/** Nonzero: not bridged to other devices (setLocalOnly). */
ntk_notification_error NTK_CALL ntk_notification_content_set_local_only(ntk_notification_content* content,
                                                                        int32_t value);
/** Nonzero: no sound or vibration (setSilent). */
ntk_notification_error NTK_CALL ntk_notification_content_set_silent(ntk_notification_content* content, int32_t value);
/** Nonzero: show a chronometer instead of the timestamp (setUsesChronometer). */
ntk_notification_error NTK_CALL ntk_notification_content_set_uses_chronometer(ntk_notification_content* content,
                                                                              int32_t value);
/** Removes the notification after millis milliseconds (setTimeoutAfter). 0 or more; 0, the default, is no
    timeout. */
ntk_notification_error NTK_CALL ntk_notification_content_set_timeout_after(ntk_notification_content* content,
                                                                           int64_t millis);
/** A progress bar: max, current, and indeterminate (nonzero). Unless indeterminate, 0 <= current <= max. */
ntk_notification_error NTK_CALL ntk_notification_content_set_progress(ntk_notification_content* content,
                                                                      int32_t max, int32_t current,
                                                                      int32_t indeterminate);
/** The BigText style. big_text is required; summary_text and big_content_title may be NULL. The last style
    set wins. */
ntk_notification_error NTK_CALL ntk_notification_content_set_style_big_text(ntk_notification_content* content,
                                                                            const char* big_text,
                                                                            const char* summary_text,
                                                                            const char* big_content_title);
/** The Inbox style with line_count lines. summary_text and big_content_title may be NULL. The last style
    set wins. */
ntk_notification_error NTK_CALL ntk_notification_content_set_style_inbox(ntk_notification_content* content,
                                                                         const char* const* lines, size_t line_count,
                                                                         const char* summary_text,
                                                                         const char* big_content_title);
/** The BigPicture style: a picture by resource name or by URI, at least one (with both, the name wins),
    then the large icon of the expanded view and whether to hide it. The last style set wins. */
ntk_notification_error NTK_CALL ntk_notification_content_set_style_big_picture(ntk_notification_content* content,
                                                                               const char* picture_name,
                                                                               const char* picture_uri,
                                                                               const char* summary_text,
                                                                               const char* big_content_title,
                                                                               const char* large_icon_name,
                                                                               int32_t hide_expanded_large_icon);
/** The Messaging style. user_display_name is required. group_conversation: -1 leaves it unset, 0 or 1 sets
    it. The last style set wins. */
ntk_notification_error NTK_CALL ntk_notification_content_set_style_messaging(ntk_notification_content* content,
                                                                             const char* user_display_name,
                                                                             const char* conversation_title,
                                                                             int32_t group_conversation);
/** Adds a message to the Messaging style, which must be set first. timestamp_ms is 0 or more; a NULL
    sender_name is the local user. */
ntk_notification_error NTK_CALL ntk_notification_content_add_message(ntk_notification_content* content,
                                                                     const char* text, int64_t timestamp_ms,
                                                                     const char* sender_name);
/** The DecoratedCustomView style: layout resource names; big_layout_name may be NULL. The last style set
    wins. */
ntk_notification_error NTK_CALL ntk_notification_content_set_style_custom_view(ntk_notification_content* content,
                                                                               const char* layout_name,
                                                                               const char* big_layout_name);
/** A click on the view view_id_name (an id resource name) of the custom view, sent as an ACTION event with
    action_id. Needs the custom view style first. */
ntk_notification_error NTK_CALL ntk_notification_content_add_view_click(ntk_notification_content* content,
                                                                        const char* view_id_name,
                                                                        const char* action_id);
/** What a tap on the body does; OPEN_APP by default. */
ntk_notification_error NTK_CALL ntk_notification_content_set_tap(ntk_notification_content* content,
                                                                 ntk_notification_tap mode);
/** A key and a value delivered with every interaction event (tap, action, dismiss) of this notification.
    key and value are required. A key added again replaces its value. */
ntk_notification_error NTK_CALL ntk_notification_content_add_data(ntk_notification_content* content, const char* key,
                                                                  const char* value);
/** Nonzero (the default): a DISMISS event when the notification is swiped away. */
ntk_notification_error NTK_CALL ntk_notification_content_set_dismiss_event(ntk_notification_content* content,
                                                                           int32_t enabled);
/** Nonzero: a full-screen intent that opens the app's launch Activity. */
ntk_notification_error NTK_CALL ntk_notification_content_set_full_screen(ntk_notification_content* content,
                                                                         int32_t enabled);
/** Adds an action button, copied. */
ntk_notification_error NTK_CALL ntk_notification_content_add_action(ntk_notification_content* content,
                                                                    const ntk_notification_action* action);

/** Creates a channel builder. id is not empty; importance is 0 to 4 (5 is rejected because the library
    would silently lower it to 3). Free it with ntk_notification_channel_free. */
ntk_notification_error NTK_CALL ntk_notification_channel_create(const char* id, const char* name, int32_t importance,
                                                                ntk_notification_channel** out_channel);
/** Releases the builder. Does nothing for NULL. */
void NTK_CALL ntk_notification_channel_free(ntk_notification_channel* channel);
/** The description. NULL resets it. */
ntk_notification_error NTK_CALL ntk_notification_channel_set_description(ntk_notification_channel* channel,
                                                                         const char* value);
/** Nonzero: show a badge (setShowBadge). */
ntk_notification_error NTK_CALL ntk_notification_channel_set_show_badge(ntk_notification_channel* channel,
                                                                        int32_t value);
/** Nonzero: blink the light (enableLights). */
ntk_notification_error NTK_CALL ntk_notification_channel_set_enable_lights(ntk_notification_channel* channel,
                                                                           int32_t value);
/** The light color, ARGB (setLightColor). */
ntk_notification_error NTK_CALL ntk_notification_channel_set_light_color(ntk_notification_channel* channel,
                                                                         uint32_t argb);
/** Nonzero: vibrate (enableVibration). */
ntk_notification_error NTK_CALL ntk_notification_channel_set_enable_vibration(ntk_notification_channel* channel,
                                                                              int32_t value);
/** The vibration pattern: count durations in milliseconds, none negative. count 0 unsets it. */
ntk_notification_error NTK_CALL ntk_notification_channel_set_vibration_pattern(ntk_notification_channel* channel,
                                                                               const int64_t* pattern, size_t count);
/** A sound URI. NULL: the default sound. */
ntk_notification_error NTK_CALL ntk_notification_channel_set_sound(ntk_notification_channel* channel, const char* uri);
/** The lock-screen visibility, -1 to 1: secret, private, public. */
ntk_notification_error NTK_CALL ntk_notification_channel_set_lockscreen_visibility(ntk_notification_channel* channel,
                                                                                   int32_t value);
/** The channel group. A NULL group_id unsets it; with a group_id, group_name is required. */
ntk_notification_error NTK_CALL ntk_notification_channel_set_group(ntk_notification_channel* channel,
                                                                   const char* group_id, const char* group_name);

/** The kind of the event. */
ntk_notification_event_kind NTK_CALL ntk_notification_interaction_kind(const ntk_notification_interaction* event);
/** The ID of the notification; 0 for NULL. */
int32_t     NTK_CALL ntk_notification_interaction_notification_id(const ntk_notification_interaction* event);
/** The tag of the notification, or NULL when it has none. */
const char* NTK_CALL ntk_notification_interaction_tag(const ntk_notification_interaction* event, size_t* out_size);
/** The action ID, or NULL unless the kind is ACTION. */
const char* NTK_CALL ntk_notification_interaction_action_id(const ntk_notification_interaction* event,
                                                            size_t* out_size);
/** The number of key and value pairs added with ntk_notification_content_add_data; 0 for NULL. */
size_t      NTK_CALL ntk_notification_interaction_data_count(const ntk_notification_interaction* event);
/** The key at index, or NULL when index is out of range. */
const char* NTK_CALL ntk_notification_interaction_data_key_at(const ntk_notification_interaction* event, size_t index,
                                                              size_t* out_size);
/** The value at index, or NULL when index is out of range. */
const char* NTK_CALL ntk_notification_interaction_data_value_at(const ntk_notification_interaction* event,
                                                                size_t index, size_t* out_size);
/** Releases the event. Does nothing for NULL. */
void        NTK_CALL ntk_notification_interaction_free(ntk_notification_interaction* event);

/** The ID of the notification; 0 for NULL. */
int32_t     NTK_CALL ntk_notification_shown_notification_id(const ntk_notification_shown* event);
/** The tag of the notification, or NULL when it has none. */
const char* NTK_CALL ntk_notification_shown_tag(const ntk_notification_shown* event, size_t* out_size);
/** The channel ID of the notification. */
const char* NTK_CALL ntk_notification_shown_channel_id(const ntk_notification_shown* event, size_t* out_size);
/** Releases the event. Does nothing for NULL. */
void        NTK_CALL ntk_notification_shown_free(ntk_notification_shown* event);

#ifdef __cplusplus
}
#endif
#endif
