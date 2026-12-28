---
title: "Notification across the OSes"
description: "What the notification feature offers on each OS, where the behavior differs, and where each contract is written."
sidebar:
  label: "Notification"
  order: 12
---

Local notifications: asking for the permission, showing, scheduling and removing them, and hearing what the user did with them. This page compares the OSes and points to the guides; it holds no contract of its own.

<!-- id: purpose-and-terms -->
## Purpose and terms

| Term | Meaning |
|---|---|
| Notification, toast | The same thing: Windows calls it a toast |
| Identifier | What tells one notification from another: `id` and `tag` on Android, the request's identifier on iOS and macOS, a tag and a group on Windows |
| Channel | Android's group of notifications whose sound and importance the user controls |
| Category | The set of buttons and replies a notification offers on iOS and macOS. Register it, then name it in the content |
| Delegate | The object to which iOS and macOS hand the events of notifications. The library installs its own, and passes on what is not the library's to the delegate set before it, when that one handles it |
| Packaged app | A Windows app installed with package identity (MSIX). Some operations need it |

<!-- generated: scripts/common/spec_pages.py write. Edit website/spec/notification.json instead. -->

<!-- id: operations-by-os -->
## Operations by OS

What to call on each OS. — means that the library does not have the operation there. Two names on one row need not behave the same: the sections they link to hold the contract.

<!-- id: setup-and-permission -->
### Setup and permission

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| Open the manager | [`getInstance`](../guide/android/notification.md#getting-the-manager) | [`IosNotificationManager.shared`](../guide/ios/notification.md#iosnotificationmanager) | [`MacNotificationManager.shared`](../guide/macos/notification.md#macnotificationmanager) | [`Manager::Create`](../guide/windows/notification.md#create-the-manager-packaged-app) |
| Take the events from the system | — | [`installDelegate`](../guide/ios/notification.md#installing-the-delegate) | [`installDelegate`](../guide/macos/notification.md#installing-the-delegate) | — |
| Ask for the permission | [`requestPermission`](../guide/android/notification.md#request-the-permission-callback) | [`requestPermission`](../guide/ios/notification.md#request-notification-permission)<br>[`requestPermission(presenter:)`](../guide/ios/notification.md#permission-and-settings-from-the-foreground) | [`requestPermission`](../guide/macos/notification.md#request-notification-permission)<br>[`requestPermission(presenter:)`](../guide/macos/notification.md#permission-request-forms) | — |
| Read the permission or the setting | [`hasPermission`](../guide/android/notification.md#check-the-permission-state)<br>[`areNotificationsEnabled`](../guide/android/notification.md#check-the-permission-state) | [`hasPermission`](../guide/ios/notification.md#check-permission)<br>[`authorizationStatus`](../guide/ios/notification.md#get-authorization-status) | [`getAuthorizationStatus`](../guide/macos/notification.md#get-authorization-status)<br>[`hasPermission`](../guide/macos/notification.md#check-permission) | [`GetSetting`](../guide/windows/notification.md#get-notification-setting) |
| Open the settings of the OS | [`openSettings`](../guide/android/notification.md#open-a-settings-screen) | [`openNotificationSettings`](../guide/ios/notification.md#open-notification-settings) | [`openNotificationSettings`](../guide/macos/notification.md#open-notification-settings) | [`OpenSettings`](../guide/windows/notification.md#open-notification-settings) |
| Be asked for the settings of the app | — | [`settingsRequests`](../guide/ios/notification.md#listening-at-launch) | [`.openSettings`](../guide/macos/notification.md#listening-at-launch) | — |

<!-- id: showing-and-removing -->
### Showing and removing

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| Show a notification now | [`show`](../guide/android/notification.md#show) | [`show`](../guide/ios/notification.md#immediate) | [`show`](../guide/macos/notification.md#immediate) | [`Show`](../guide/windows/notification.md#basic) |
| Replace a notification | [`update`](../guide/android/notification.md#update) | [`update`](../guide/ios/notification.md#update-cancel-and-remove) | [`update`](../guide/macos/notification.md#update-cancel-and-remove) | — |
| Remove one that is shown | [`cancel`](../guide/android/notification.md#cancel) | [`removeDelivered`](../guide/ios/notification.md#update-cancel-and-remove) | [`removeDelivered`](../guide/macos/notification.md#update-cancel-and-remove) | [`RemoveByTag`](../guide/windows/notification.md#remove-by-tag)<br>[`RemoveById`](../guide/windows/notification.md#remove-by-id) |
| Remove all that are shown | [`cancelAll`](../guide/android/notification.md#cancel) | [`removeAllDelivered`](../guide/ios/notification.md#update-cancel-and-remove) | [`removeAllDelivered`](../guide/macos/notification.md#update-cancel-and-remove) | [`RemoveAll`](../guide/windows/notification.md#remove-all) |
| List those that are shown | [`getActive`](../guide/android/notification.md#get-active-notifications) | [`getDelivered`](../guide/ios/notification.md#query) | [`getDelivered`](../guide/macos/notification.md#query) | [`GetAll`](../guide/windows/notification.md#get-all-notifications) |
| Set the badge of the app | — | [`setBadgeCount`](../guide/ios/notification.md#badge) | [`setBadgeCount`](../guide/macos/notification.md#badge) | [`SetBadge`](../guide/windows/notification.md#badge) |

<!-- id: content -->
### Content

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| A picture | [`NotificationStyle.BigPicture`](../guide/android/notification.md#bigpicture) | [`NotificationAttachment`](../guide/ios/notification.md#immediate-with-attachment) | — | [`heroImage`](../guide/windows/notification.md#with-image)<br>[`inlineImage`](../guide/windows/notification.md#show-notification)<br>[`appLogo`](../guide/windows/notification.md#show-notification) |
| Buttons | [`actions`](../guide/android/notification.md#action-buttons) | [`NotificationAction`](../guide/ios/notification.md#register-category) | [`NotificationAction`](../guide/macos/notification.md#register-category) | [`buttons`](../guide/windows/notification.md#with-buttons) |
| Remove a set of buttons | — | [`removeCategory`](../guide/ios/notification.md#remove-category) | [`removeCategory`](../guide/macos/notification.md#remove-category) | — |
| A reply or another input | — | [`TextInputNotificationAction`](../guide/ios/notification.md#register-category) | [`isTextInput`](../guide/macos/notification.md#register-category) | [`textInputs`](../guide/windows/notification.md#with-input)<br>[`comboInputs`](../guide/windows/notification.md#with-input) |
| A progress bar | [`NotificationProgress`](../guide/android/notification.md#progress-notifications) | — | — | [`progress`](../guide/windows/notification.md#with-progress)<br>[`UpdateProgress`](../guide/windows/notification.md#update-progress) |
| Groups | [`groupKey`](../guide/android/notification.md#group-notifications) | [`threadIdentifier`](../guide/ios/notification.md#show-notification) | — | — |
| How much it interrupts | [`importance`](../guide/android/notification.md#channel-management) | [`interruptionLevel`](../guide/ios/notification.md#show-notification) | — | [`scenario`](../guide/windows/notification.md#show-notification) |
| A sound of your choice | [`soundUri`](../guide/android/notification.md#show) | [`sound`](../guide/ios/notification.md#show-notification) | — | [`audio`](../guide/windows/notification.md#with-audio) |
| Removed by itself after a time | [`timeoutAfterMillis`](../guide/android/notification.md#show) | — | — | [`expiration`](../guide/windows/notification.md#with-expiration) |

<!-- id: scheduling -->
### Scheduling

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| Show at a given time | [`schedule`](../guide/android/notification.md#scheduled-notifications) | [`schedule`](../guide/ios/notification.md#scheduled-notifications)<br>[`show(.calendar)`](../guide/ios/notification.md#calendar-trigger) | [`schedule`](../guide/macos/notification.md#scheduled-notifications)<br>[`show(.calendar)`](../guide/macos/notification.md#calendar-trigger) | [`Schedule`](../guide/windows/notification.md#schedule-notification) |
| Show after a time, also repeated | — | [`schedule`](../guide/ios/notification.md#scheduled-notifications)<br>[`show(.timeInterval)`](../guide/ios/notification.md#time-interval-trigger) | [`schedule`](../guide/macos/notification.md#scheduled-notifications)<br>[`show(.timeInterval)`](../guide/macos/notification.md#time-interval-trigger) | — |
| Cancel a scheduled one | [`cancelScheduled`](../guide/android/notification.md#cancel-scheduled-notifications) | [`cancelScheduled`](../guide/ios/notification.md#cancel-scheduled) | [`cancelScheduled`](../guide/macos/notification.md#cancel-scheduled) | [`CancelScheduled`](../guide/windows/notification.md#cancel-scheduled) |
| Cancel all scheduled ones | [`cancelAllScheduled`](../guide/android/notification.md#cancel-scheduled-notifications) | [`cancelAllScheduled`](../guide/ios/notification.md#cancel-scheduled) | [`cancelAllScheduled`](../guide/macos/notification.md#cancel-scheduled) | [`CancelScheduled` with an empty tag and group](../guide/windows/notification.md#cancel-scheduled) |
| Ask what is scheduled | [`isScheduled`](../guide/android/notification.md#check-scheduled-status) | [`getScheduled`](../guide/ios/notification.md#query) | [`getScheduled`](../guide/macos/notification.md#query) | — |

<!-- id: events -->
### Events

| Operation | Android (Kotlin) | iOS (Swift) | macOS (Swift) | Windows (C++) |
|---|---|---|---|---|
| A tap, a button or a reply | [`interactions`](../guide/android/notification.md#receiving-events) | [`responses`](../guide/ios/notification.md#listening-at-launch) | [`events`](../guide/macos/notification.md#listening-at-launch) | [`onInvoked`](../guide/windows/notification.md#create-the-manager-packaged-app)<br>[`ActivationArgs`](../guide/windows/notification.md#activation-handler) |
| The user cleared it | [`NotificationEventIntents.dismiss`](../guide/android/notification.md#deleteintent-dismiss-event) | [`.customDismissAction`](../guide/ios/notification.md#listening-at-launch) | — | — |
| The response that launched the app | — | [`launchResponse`](../guide/ios/notification.md#launch-response) | [`launchResponse`](../guide/macos/notification.md#launch-response) | — |

<!-- id: one-os-only -->
### One OS only

| Operation | OS | API | C function |
|---|---|---|---|
| Load the Windows App SDK runtime | Windows | [`Runtime::Initialize`](../guide/windows/notification.md#create-the-manager-unpackaged-app) | [`ntk_notification_runtime_initialize`](../guide/windows/notification.md#the-runtime-the-manager-and-activations)<br>[`ntk_notification_runtime_free`](../guide/windows/notification.md#the-runtime-the-manager-and-activations) |
| Close it | Windows | [`Close`](../guide/windows/notification.md#close) | [`ntk_notification_manager_close`](../guide/windows/notification.md#the-runtime-the-manager-and-activations)<br>[`ntk_notification_manager_free`](../guide/windows/notification.md#the-runtime-the-manager-and-activations) |
| Ask whether to explain first | Android | [`shouldShowPermissionRationale`](../guide/android/notification.md#check-the-permission-state) | — |
| Cancel the permission request | Android | [`cancelPermissionRequest`](../guide/android/notification.md#cancel-a-permission-request) | [`ntk_notification_cancel_permission_request`](../guide/android/notification.md#initialization-the-permission-and-settings) |
| Ask whether exact alarms are allowed | Android | [`canScheduleExactAlarms`](../guide/android/notification.md#check-the-permission-state) | [`ntk_notification_can_schedule_exact_alarms`](../guide/android/notification.md#initialization-the-permission-and-settings) |
| Create or delete a channel | Android | [`createChannel`](../guide/android/notification.md#channel-management)<br>[`deleteChannel`](../guide/android/notification.md#channel-management) | [`ntk_notification_create_channel`](../guide/android/notification.md#channels-and-the-content-builder)<br>[`ntk_notification_delete_channel`](../guide/android/notification.md#channels-and-the-content-builder) |
| Long text, or a list of lines | Android | [`NotificationStyle.BigText`](../guide/android/notification.md#bigtext)<br>[`NotificationStyle.Inbox`](../guide/android/notification.md#inbox) | [`ntk_notification_content_set_style_big_text`](../guide/android/notification.md#styles-taps-and-actions)<br>[`ntk_notification_content_set_style_inbox`](../guide/android/notification.md#styles-taps-and-actions) |
| A conversation | Android | [`NotificationStyle.Messaging`](../guide/android/notification.md#messaging) | [`ntk_notification_content_set_style_messaging`](../guide/android/notification.md#styles-taps-and-actions)<br>[`ntk_notification_content_add_message`](../guide/android/notification.md#styles-taps-and-actions) |
| Media controls | Android | [`NotificationStyle.Media`](../guide/android/notification.md#media) | — |
| A layout of your own | Android | [`DecoratedCustomView`](../guide/android/notification.md#decoratedcustomview)<br>[`DecoratedMediaCustomView`](../guide/android/notification.md#decoratedmediacustomview) | [`ntk_notification_content_set_style_custom_view`](../guide/android/notification.md#styles-taps-and-actions)<br>[`ntk_notification_content_add_view_click`](../guide/android/notification.md#styles-taps-and-actions) |
| Progress of a foreground service | Android | [`startProgress`](../guide/android/notification.md#progress-fgs-long-running-background-tasks)<br>[`updateProgress`](../guide/android/notification.md#progress-fgs-long-running-background-tasks)<br>[`completeProgress`](../guide/android/notification.md#progress-fgs-long-running-background-tasks)<br>[`stopProgress`](../guide/android/notification.md#progress-fgs-long-running-background-tasks) | [`ntk_notification_start_progress`](../guide/android/notification.md#scheduling-and-progress)<br>[`ntk_notification_update_progress`](../guide/android/notification.md#scheduling-and-progress)<br>[`ntk_notification_complete_progress`](../guide/android/notification.md#scheduling-and-progress)<br>[`ntk_notification_stop_progress`](../guide/android/notification.md#scheduling-and-progress) |
| A call | Android | [`NotificationStyle.Call`](../guide/android/notification.md#call-style-fgs-call-notifications) | — |
| The whole screen | Android | [`fullScreenIntent`](../guide/android/notification.md#fullscreenintent-full-screen-display) | [`ntk_notification_content_set_full_screen`](../guide/android/notification.md#styles-taps-and-actions) |
| Show at a place | iOS | [`show(.location)`](../guide/ios/notification.md#location-trigger) | [`ntk_notification_schedule_async`](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) |
| Restore the scheduled ones | Android | [`restoreScheduled`](../guide/android/notification.md#restore-after-reboot) | — |
| The time of a scheduled one came | Android | [`shown`](../guide/android/notification.md#receiving-events) | [`ntk_notification_add_shown_listener`](../guide/android/notification.md#interaction-and-shown-events) |
| How it is shown while the app is in front | iOS | [`foregroundPresentationOptions`](../guide/ios/notification.md#other-notifications-and-the-previous-delegate) | — |

<!-- id: c-functions-by-os -->
## C functions by OS

The same operations in the C ABI. The functions that read a handle, fill a struct or free something are in the sections linked here and in the API reference. A function with the same name can take other arguments on another OS.

| Operation | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| Open the manager | — | — | — | [`ntk_notification_manager_create`](../guide/windows/notification.md#the-runtime-the-manager-and-activations) |
| Take the events from the system | — | [`ntk_notification_install`](../guide/ios/notification.md#installing-the-delegate-and-receiving-events) | [`ntk_notification_install`](../guide/macos/notification.md#installing-the-delegate-and-receiving-events) | — |
| Ask for the permission | [`ntk_notification_request_permission`](../guide/android/notification.md#initialization-the-permission-and-settings) | [`ntk_notification_request_permission_async`](../guide/ios/notification.md#the-permission-and-settings) | [`ntk_notification_request_permission_async`](../guide/macos/notification.md#the-permission-and-settings) | — |
| Read the permission or the setting | [`ntk_notification_has_permission`](../guide/android/notification.md#initialization-the-permission-and-settings)<br>[`ntk_notification_are_enabled`](../guide/android/notification.md#initialization-the-permission-and-settings) | [`ntk_notification_has_permission_async`](../guide/ios/notification.md#the-permission-and-settings)<br>[`ntk_notification_get_authorization_status_async`](../guide/ios/notification.md#the-permission-and-settings) | [`ntk_notification_has_permission_async`](../guide/macos/notification.md#the-permission-and-settings)<br>[`ntk_notification_get_authorization_status_async`](../guide/macos/notification.md#the-permission-and-settings) | [`ntk_notification_get_setting`](../guide/windows/notification.md#progress-badge-and-the-os-settings) |
| Open the settings of the OS | [`ntk_notification_open_settings_async`](../guide/android/notification.md#initialization-the-permission-and-settings) | [`ntk_notification_open_settings_async`](../guide/ios/notification.md#the-permission-and-settings) | [`ntk_notification_open_settings_async`](../guide/macos/notification.md#the-permission-and-settings) | [`ntk_notification_open_settings`](../guide/windows/notification.md#progress-badge-and-the-os-settings) |
| Be asked for the settings of the app | — | [`ntk_notification_add_settings_request_listener`](../guide/ios/notification.md#installing-the-delegate-and-receiving-events) | [`ntk_notification_add_settings_request_listener`](../guide/macos/notification.md#installing-the-delegate-and-receiving-events) | — |
| Show a notification now | [`ntk_notification_show`](../guide/android/notification.md#channels-and-the-content-builder) | [`ntk_notification_show_async`](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) | [`ntk_notification_show_async`](../guide/macos/notification.md#the-content-builder-showing-and-scheduling) | [`ntk_notification_show`](../guide/windows/notification.md#building-the-content-showing-and-scheduling) |
| Replace a notification | [`ntk_notification_update`](../guide/android/notification.md#channels-and-the-content-builder) | [`ntk_notification_update_async`](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) | [`ntk_notification_update_async`](../guide/macos/notification.md#the-content-builder-showing-and-scheduling) | — |
| Remove one that is shown | [`ntk_notification_remove`](../guide/android/notification.md#channels-and-the-content-builder) | [`ntk_notification_remove_async`](../guide/ios/notification.md#removing-and-listing) | [`ntk_notification_remove_delivered_async`](../guide/macos/notification.md#removing-and-listing) | [`ntk_notification_remove_by_tag`](../guide/windows/notification.md#listing-and-removing)<br>[`ntk_notification_remove_by_id`](../guide/windows/notification.md#listing-and-removing) |
| Remove all that are shown | [`ntk_notification_remove_all`](../guide/android/notification.md#channels-and-the-content-builder) | [`ntk_notification_remove_all_async`](../guide/ios/notification.md#removing-and-listing) | [`ntk_notification_remove_all_delivered_async`](../guide/macos/notification.md#removing-and-listing) | [`ntk_notification_remove_all`](../guide/windows/notification.md#listing-and-removing) |
| List those that are shown | — | [`ntk_notification_get_delivered_async`](../guide/ios/notification.md#removing-and-listing) | [`ntk_notification_get_delivered_async`](../guide/macos/notification.md#removing-and-listing) | [`ntk_notification_get_all`](../guide/windows/notification.md#listing-and-removing) |
| Set the badge of the app | — | [`ntk_notification_set_badge_count_async`](../guide/ios/notification.md#the-badge-and-categories) | [`ntk_notification_set_badge_count_async`](../guide/macos/notification.md#the-badge-and-categories) | [`ntk_notification_set_badge`](../guide/windows/notification.md#progress-badge-and-the-os-settings) |
| A picture | [`ntk_notification_content_set_style_big_picture`](../guide/android/notification.md#styles-taps-and-actions) | [`ntk_notification_content_add_attachment`](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) | — | [`ntk_notification_content_set_hero_image`](../guide/windows/notification.md#building-the-content-showing-and-scheduling)<br>[`ntk_notification_content_set_inline_image`](../guide/windows/notification.md#building-the-content-showing-and-scheduling)<br>[`ntk_notification_content_set_app_logo`](../guide/windows/notification.md#building-the-content-showing-and-scheduling) |
| Buttons | [`ntk_notification_content_add_action`](../guide/android/notification.md#styles-taps-and-actions) | [`ntk_notification_register_category_async`](../guide/ios/notification.md#the-badge-and-categories)<br>[`ntk_notification_content_set_category`](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) | [`ntk_notification_register_category_async`](../guide/macos/notification.md#the-badge-and-categories)<br>[`ntk_notification_content_set_category`](../guide/macos/notification.md#the-content-builder-showing-and-scheduling) | [`ntk_notification_content_add_button`](../guide/windows/notification.md#building-the-content-showing-and-scheduling)<br>[`ntk_notification_content_add_button_argument`](../guide/windows/notification.md#building-the-content-showing-and-scheduling) |
| Remove a set of buttons | — | [`ntk_notification_remove_category_async`](../guide/ios/notification.md#the-badge-and-categories) | [`ntk_notification_remove_category_async`](../guide/macos/notification.md#the-badge-and-categories) | — |
| A reply or another input | — | [`ntk_notification_register_category_async`](../guide/ios/notification.md#the-badge-and-categories) | [`ntk_notification_register_category_async`](../guide/macos/notification.md#the-badge-and-categories) | [`ntk_notification_content_add_text_input`](../guide/windows/notification.md#building-the-content-showing-and-scheduling)<br>[`ntk_notification_content_add_combo`](../guide/windows/notification.md#building-the-content-showing-and-scheduling)<br>[`ntk_notification_content_add_combo_item`](../guide/windows/notification.md#building-the-content-showing-and-scheduling) |
| A progress bar | [`ntk_notification_content_set_progress`](../guide/android/notification.md#scheduling-and-progress) | — | — | [`ntk_notification_content_set_progress`](../guide/windows/notification.md#building-the-content-showing-and-scheduling)<br>[`ntk_notification_update_progress`](../guide/windows/notification.md#progress-badge-and-the-os-settings) |
| Groups | [`ntk_notification_content_set_group`](../guide/android/notification.md#channels-and-the-content-builder)<br>[`ntk_notification_content_set_group_summary`](../guide/android/notification.md#channels-and-the-content-builder)<br>[`ntk_notification_content_set_group_alert_behavior`](../guide/android/notification.md#channels-and-the-content-builder) | [`ntk_notification_content_set_thread`](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) | — | — |
| How much it interrupts | [`ntk_notification_channel_create`](../guide/android/notification.md#channels-and-the-content-builder) | [`ntk_notification_content_set_interruption_level`](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) | — | [`ntk_notification_content_set_scenario`](../guide/windows/notification.md#building-the-content-showing-and-scheduling) |
| A sound of your choice | [`ntk_notification_channel_set_sound`](../guide/android/notification.md#channels-and-the-content-builder)<br>[`ntk_notification_content_set_sound`](../guide/android/notification.md#channels-and-the-content-builder) | [`ntk_notification_content_set_sound`](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) | — | [`ntk_notification_content_set_audio`](../guide/windows/notification.md#building-the-content-showing-and-scheduling) |
| Removed by itself after a time | [`ntk_notification_content_set_timeout_after`](../guide/android/notification.md#channels-and-the-content-builder) | — | — | [`ntk_notification_content_set_expiration`](../guide/windows/notification.md#building-the-content-showing-and-scheduling) |
| Show at a given time | [`ntk_notification_schedule`](../guide/android/notification.md#scheduling-and-progress) | [`ntk_notification_schedule_async`](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) | [`ntk_notification_schedule_async`](../guide/macos/notification.md#the-content-builder-showing-and-scheduling) | [`ntk_notification_schedule`](../guide/windows/notification.md#building-the-content-showing-and-scheduling) |
| Show after a time, also repeated | — | [`ntk_notification_schedule_async`](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) | [`ntk_notification_schedule_async`](../guide/macos/notification.md#the-content-builder-showing-and-scheduling) | — |
| Cancel a scheduled one | [`ntk_notification_cancel_scheduled`](../guide/android/notification.md#scheduling-and-progress) | [`ntk_notification_cancel_scheduled_async`](../guide/ios/notification.md#removing-and-listing) | [`ntk_notification_cancel_scheduled_async`](../guide/macos/notification.md#removing-and-listing) | [`ntk_notification_cancel_scheduled`](../guide/windows/notification.md#building-the-content-showing-and-scheduling) |
| Cancel all scheduled ones | [`ntk_notification_cancel_all_scheduled`](../guide/android/notification.md#scheduling-and-progress) | [`ntk_notification_cancel_all_scheduled_async`](../guide/ios/notification.md#removing-and-listing) | [`ntk_notification_cancel_all_scheduled_async`](../guide/macos/notification.md#removing-and-listing) | [`ntk_notification_cancel_scheduled`](../guide/windows/notification.md#building-the-content-showing-and-scheduling) |
| Ask what is scheduled | [`ntk_notification_is_scheduled`](../guide/android/notification.md#scheduling-and-progress) | [`ntk_notification_get_scheduled_async`](../guide/ios/notification.md#removing-and-listing) | [`ntk_notification_get_scheduled_async`](../guide/macos/notification.md#removing-and-listing) | — |
| A tap, a button or a reply | [`ntk_notification_add_interaction_listener`](../guide/android/notification.md#interaction-and-shown-events) | [`ntk_notification_add_interaction_listener`](../guide/ios/notification.md#installing-the-delegate-and-receiving-events) | [`ntk_notification_add_interaction_listener`](../guide/macos/notification.md#installing-the-delegate-and-receiving-events) | [`ntk_notification_manager_set_invoked_handler`](../guide/windows/notification.md#the-runtime-the-manager-and-activations) |
| The user cleared it | [`ntk_notification_content_set_dismiss_event`](../guide/android/notification.md#styles-taps-and-actions) | [`ntk_notification_register_category_async`](../guide/ios/notification.md#the-badge-and-categories) | — | — |
| The response that launched the app | — | [`ntk_notification_get_launch_response_async`](../guide/ios/notification.md#installing-the-delegate-and-receiving-events) | [`ntk_notification_get_launch_response_async`](../guide/macos/notification.md#installing-the-delegate-and-receiving-events) | — |

<!-- id: behavior-by-os -->
## Behavior by OS

Each cell is a summary of the section it links to. **The section is the contract**: where the two differ, the section is right. — means that the point does not arise there, or that the guide does not mention it.

<!-- id: behavior-threads-and-setup -->
### Threads and setup

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| Threads you may call from | [Any](../guide/android/notification.md#androidnotificationmanager) | [Any, except `installDelegate`, `launchResponse` and the listeners](../guide/ios/notification.md#iosnotificationmanager) · [Installing the Delegate](../guide/ios/notification.md#installing-the-delegate) · [Listening at Launch](../guide/ios/notification.md#listening-at-launch) · [Launch Response](../guide/ios/notification.md#launch-response) | [Any, except `installDelegate`, `events` and `launchResponse`](../guide/macos/notification.md#macnotificationmanager) | [Any; `Create` makes the thread an MTA](../guide/windows/notification.md#nativetoolkitnotification) · [C ABI](../guide/windows/notification.md#c-abi) |
| Whether a call waits | [It returns when it is done; scheduling writes a file](../guide/android/notification.md#androidnotificationmanager) | [Never; the completion comes later](../guide/ios/notification.md#iosnotificationmanager) | [Never; the completion comes later](../guide/macos/notification.md#macnotificationmanager) | [It blocks the thread](../guide/windows/notification.md#nativetoolkitnotification) |
| Thread your code is called on | [Main](../guide/android/notification.md#androidnotificationmanager) | [Main](../guide/ios/notification.md#iosnotificationmanager) | [Main](../guide/macos/notification.md#macnotificationmanager) | [Any; the OS picks it](../guide/windows/notification.md#activation-handler) |
| Needed at launch | [Nothing, unless App Startup is off](../guide/android/notification.md#initialization) · [Permissions and Components](../guide/android/notification.md#permissions-and-components) | [`installDelegate`, before the launch ends](../guide/ios/notification.md#installing-the-delegate) | [`installDelegate`, by `applicationWillFinishLaunching`](../guide/macos/notification.md#installing-the-delegate) | [`Manager::Create`, once in a process; an unpackaged app loads the runtime first](../guide/windows/notification.md#nativetoolkitnotification) · [Create the manager (unpackaged app)](../guide/windows/notification.md#create-the-manager-unpackaged-app) |
| What the app needs | [A channel; `show` creates it](../guide/android/notification.md#channel-management) | — | [An app bundle](../guide/macos/notification.md#macnotificationmanager) | [A package for `SetBadge`, `RemoveById` and `GetAll`](../guide/windows/notification.md#nativetoolkitnotification) · [Badge](../guide/windows/notification.md#badge) |

<!-- id: behavior-permission -->
### Permission

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| Without the permission | [`PermissionDenied` (C ABI: `PERMISSION_DENIED`); a schedule for later is accepted, and shows nothing if the permission is still missing then](../guide/android/notification.md#show) · [C ABI](../guide/android/notification.md#c-abi) · [Scheduled Notifications](../guide/android/notification.md#scheduled-notifications) | [Nothing is shown and no error comes; the C ABI completes with `PERMISSION_DENIED`](../guide/ios/notification.md#iosnotificationmanager) · [C ABI](../guide/ios/notification.md#c-abi) | [Nothing is shown and no error comes; the C ABI completes with `PERMISSION_DENIED`](../guide/macos/notification.md#macnotificationmanager) · [C ABI](../guide/macos/notification.md#c-abi) | [`Disabled`](../guide/windows/notification.md#error-codes) · [Open Notification Settings](../guide/windows/notification.md#open-notification-settings) |
| A denial | [`Denied`; the coroutine returns `false`](../guide/android/notification.md#request-the-permission-callback) · [Request the Permission (Coroutine)](../guide/android/notification.md#request-the-permission-coroutine) | [`false` with `presenter`; the 1.x form reports an error text](../guide/ios/notification.md#permission-and-settings-from-the-foreground) · [Error Cases](../guide/ios/notification.md#error-cases) | [`false` with `presenter`; the 1.x form fails](../guide/macos/notification.md#permission-request-forms) · [Request Notification Permission](../guide/macos/notification.md#request-notification-permission) | — |
| Asking from the background | [Fails with `NOT_FOREGROUND`](../guide/android/notification.md#request-the-permission-callback) | [`.foreground` fails with `notForeground`](../guide/ios/notification.md#permission-and-settings-from-the-foreground) | [The system asks; `.foreground` fails with `notForeground`](../guide/macos/notification.md#request-notification-permission) · [Permission Request Forms](../guide/macos/notification.md#permission-request-forms) | — |
| Exact times | [Need a permission; without it the time is inexact](../guide/android/notification.md#scheduled-notifications) | — | — | — |

<!-- id: behavior-showing-and-scheduling -->
### Showing and scheduling

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| The same identifier again | [Replaces it (`id` and `tag`)](../guide/android/notification.md#update) | [Replaces it](../guide/ios/notification.md#show-notification) | [Replaces it](../guide/macos/notification.md#update-cancel-and-remove) · [Scheduled Notifications](../guide/macos/notification.md#scheduled-notifications) | — |
| While the app is in front | — | [Shown with `foregroundPresentationOptions`; not without the delegate](../guide/ios/notification.md#installing-the-delegate) · [Other Notifications and the Previous Delegate](../guide/ios/notification.md#other-notifications-and-the-previous-delegate) | [Shown, when the delegate is installed](../guide/macos/notification.md#installing-the-delegate) | — |
| Limits of the content | — | [A reserved userInfo key; property-list values only](../guide/ios/notification.md#userinfo-checks) · [IosNotificationManager](../guide/ios/notification.md#iosnotificationmanager) | [Lengths of `id`, `title` and `body`; a reserved userInfo key](../guide/macos/notification.md#show-notification) | [At most five buttons](../guide/windows/notification.md#with-buttons) |
| Where the content is given | [The content, and the options only Android has](../guide/android/notification.md#show) · [Notification Styles](../guide/android/notification.md#notification-styles) · [Platform Options](../guide/android/notification.md#platform-options) · [Custom View Styles](../guide/android/notification.md#custom-view-styles) | [The content, and a category for the buttons](../guide/ios/notification.md#show-notification) · [Category and Actions](../guide/ios/notification.md#category-and-actions) | [The content, and a category for the buttons](../guide/macos/notification.md#show-notification) · [Category and Actions](../guide/macos/notification.md#category-and-actions) | [The content alone](../guide/windows/notification.md#show-notification) |
| Foreground services | [Declared by the library; the calls throw when Android refuses](../guide/android/notification.md#foreground-service-notifications) · [Progress FGS (Long-Running Background Tasks)](../guide/android/notification.md#progress-fgs-long-running-background-tasks) | — | — | — |
| Settings fixed at first use | [The importance, sound and vibration of a channel](../guide/android/notification.md#channel-management) | — | — | — |
| Scheduled ones the library can find | [Those saved with `persistAcrossBoot` only, to ask and to cancel all](../guide/android/notification.md#check-scheduled-status) · [Cancel Scheduled Notifications](../guide/android/notification.md#cancel-scheduled-notifications) | — | — | — |
| Removing or cancelling all | — | [Also what other code of the app added](../guide/ios/notification.md#update-cancel-and-remove) | [Also what other code of the app added](../guide/macos/notification.md#update-cancel-and-remove) | — |
| A time that has passed, or is too short | [Shown at once](../guide/android/notification.md#scheduled-notifications) | [`invalidTrigger`: above 0 s, and 60 s or more to repeat](../guide/ios/notification.md#time-interval-trigger) | [`invalidTrigger`: 1 s or more (`update`: above 0 s), and 60 s or more to repeat](../guide/macos/notification.md#time-interval-trigger) | [Refused: `HResultFailure`](../guide/windows/notification.md#schedule-notification) |
| The device was off at the time | [Restored after the start, when saved with `persistAcrossBoot`](../guide/android/notification.md#restore-after-reboot) · [Scheduled Notifications](../guide/android/notification.md#scheduled-notifications) | — | — | [Dropped, when it stays off for over 5 minutes](../guide/windows/notification.md#schedule-notification) |
| Not used when scheduling | — | — | — | [`expiration` and `progress`](../guide/windows/notification.md#schedule-notification) · [With Expiration](../guide/windows/notification.md#with-expiration) |

<!-- id: behavior-events -->
### Events

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| Events with no listener | [Up to 32 are kept; `shown` keeps none](../guide/android/notification.md#receiving-events) | [Up to 32 are kept](../guide/ios/notification.md#listening-at-launch) · [Notification Events](../guide/ios/notification.md#notification-events) · [Adding and Removing Listeners](../guide/ios/notification.md#adding-and-removing-listeners) | [Up to 32 are kept](../guide/macos/notification.md#listening-at-launch) · [Adding and Removing Handlers](../guide/macos/notification.md#adding-and-removing-handlers) | — |
| A tap that starts the app | [Reaches a listener added in the first `onCreate`](../guide/android/notification.md#receiving-events) | [Only with the delegate installed before the launch ends](../guide/ios/notification.md#installing-the-delegate) · [Launch Response](../guide/ios/notification.md#launch-response) | [Arrives; marked as the launch response only when installed in time](../guide/macos/notification.md#installing-the-delegate) · [Launch Response](../guide/macos/notification.md#launch-response) | [Arrives once, possibly before `Create` returns](../guide/windows/notification.md#activation-handler) |
| Opening the app from a tap or a button | [`launchApp`: yes for a tap, no for a button](../guide/android/notification.md#interaction) · [Body Tap Event](../guide/android/notification.md#body-tap-event) | — | — | — |
| Notifications that are not the library's | — | [Go to the delegate set before, if it handles them; otherwise treated as its own](../guide/ios/notification.md#other-notifications-and-the-previous-delegate) | [Go to the delegate set before, if it handles them; otherwise treated as its own](../guide/macos/notification.md#other-notifications-and-the-previous-delegate) | — |

<!-- id: behavior-errors-c-abi-and-what-is-open -->
### Errors, C ABI and what is open

| Point | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| Errors | [A `Result`; the progress service calls throw](../guide/android/notification.md#androidnotificationmanager) · [Notification errors](../guide/android/notification.md#notification-errors) | [`NotificationError`](../guide/ios/notification.md#error-cases) · [Error values and the Swift API](../guide/ios/notification.md#error-values-and-the-swift-api) | [`NotificationDomainError` with a number from 1001](../guide/macos/notification.md#error-cases) · [async Forms](../guide/macos/notification.md#async-forms) · [Error values and the Swift API](../guide/macos/notification.md#error-values-and-the-swift-api) | [`ErrorCode`, the same numbers as the C ABI](../guide/windows/notification.md#error-codes) |
| C ABI contracts | [Refuses what the Kotlin API corrects; resources are given by name](../guide/android/notification.md#c-abi) · [Initialization, the permission and settings](../guide/android/notification.md#initialization-the-permission-and-settings) · [Channels and the content builder](../guide/android/notification.md#channels-and-the-content-builder) · [Styles, taps and actions](../guide/android/notification.md#styles-taps-and-actions) · [Scheduling and progress](../guide/android/notification.md#scheduling-and-progress) · [Interaction and shown events](../guide/android/notification.md#interaction-and-shown-events) | [`install` on the main thread; each callback comes once on the main thread](../guide/ios/notification.md#c-abi) · [Installing the delegate and receiving events](../guide/ios/notification.md#installing-the-delegate-and-receiving-events) · [The permission and settings](../guide/ios/notification.md#the-permission-and-settings) · [The content builder, showing and scheduling](../guide/ios/notification.md#the-content-builder-showing-and-scheduling) · [Removing and listing](../guide/ios/notification.md#removing-and-listing) · [The badge and categories](../guide/ios/notification.md#the-badge-and-categories) | [`install` on the main thread; each callback comes once on the main thread](../guide/macos/notification.md#c-abi) · [Installing the delegate and receiving events](../guide/macos/notification.md#installing-the-delegate-and-receiving-events) · [The permission and settings](../guide/macos/notification.md#the-permission-and-settings) · [The content builder, showing and scheduling](../guide/macos/notification.md#the-content-builder-showing-and-scheduling) · [Removing and listing](../guide/macos/notification.md#removing-and-listing) · [The badge and categories](../guide/macos/notification.md#the-badge-and-categories) | [The manager and the content are handles; `release` comes once for every registration](../guide/windows/notification.md#c-abi) · [The runtime, the manager and activations](../guide/windows/notification.md#the-runtime-the-manager-and-activations) · [Building the content, showing and scheduling](../guide/windows/notification.md#building-the-content-showing-and-scheduling) · [Progress, badge and the OS settings](../guide/windows/notification.md#progress-badge-and-the-os-settings) · [Listing and removing](../guide/windows/notification.md#listing-and-removing) |
| Not verified | — | [The first permission request after reinstalling, on a device; Notification Center](../guide/ios/notification.md#not-verified) | [The badge on the Dock icon; a reply from the banner on macOS 26; identifiers with U+0000](../guide/macos/notification.md#not-verified) · [C ABI](../guide/macos/notification.md#c-abi) | — |

<!-- id: declared-error-values -->
## Declared error values

The numbers of `NTK_NOTIFICATION_ERROR_*` in the C header of each OS. **The same name can have another number on another OS**, so compare names, not numbers. A header also declares values that its OS never returns: the error tables of the guides say which are returned, and when.

| Name | Android | iOS | macOS | Windows |
|---|---|---|---|---|
| `NONE` | 0 | 0 | 0 | 0 |
| `INVALID_PARAMETER` | 1 | 1 | 1 | 7 |
| `DISABLED` | — | — | — | 2 |
| `NOT_INITIALIZED` | 2 | 2 | 2 | 1 |
| `INVALID_PAYLOAD` | — | — | — | 3 |
| `NOT_SUPPORTED` | 3 | 3 | 3 | 8 |
| `PROGRESS_NOT_FOUND` | — | — | — | 4 |
| `UNKNOWN` | 4 | 4 | 4 | — |
| `HRESULT_FAILURE` | — | — | — | 5 |
| `OUT_OF_MEMORY` | 5 | 5 | 5 | — |
| `BADGE_FAILED` | — | — | — | 6 |
| `CANCELED` | 6 | — | 6 | — |
| `CANCELED_BY_SYSTEM` | 7 | — | 7 | — |
| `NOT_FOREGROUND` | 8 | 8 | 8 | — |
| `HOST_START_FAILED` | 9 | — | 9 | — |
| `PERMISSION_DENIED` | 10 | 10 | 10 | — |
| `EXACT_ALARM_NOT_ALLOWED` | 11 | — | 11 | — |
| `RESOURCE_NOT_FOUND` | 12 | — | 12 | — |
| `STORAGE_FAILED` | 13 | — | 13 | — |
| `SERVICE_START_NOT_ALLOWED` | 14 | — | 14 | — |
| `SETTINGS_NOT_OPENED` | 15 | 15 | 15 | — |
| `WRONG_THREAD` | — | 16 | 16 | — |
| `ATTACHMENT_LOAD_FAILED` | — | 17 | 17 | — |
| `ADD_REQUEST_FAILED` | — | 18 | 18 | — |
| `SET_BADGE_COUNT_FAILED` | — | 19 | 19 | — |
| `AUTHORIZATION_FAILED` | — | 20 | 20 | — |
