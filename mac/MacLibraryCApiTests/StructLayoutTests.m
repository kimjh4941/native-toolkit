//
//  StructLayoutTests.m
//  MacLibraryCApiTests
//

// The layout of every struct of the public headers, as the C compiler lays them out for the slice
// being built (arm64 and x86_64; C ABI design part 2, 12.1): a wrong number stops the build. C,
// because Swift's MemoryLayout is Swift's view of the import and not sizeof and offsetof. The
// numbers were worked out from Appendix A with the LP64 rules by a script that reads the
// declarations (not printed by a compiler), and bindings in other languages declare the same ones.
// check_c_abi_contract_mac.py checks that every struct and field of the headers is here, and
// compiles this file for both slices. The test target that builds it comes in TB-2.

#include <stddef.h>

#include <MacLibraryCApi/NativeToolkitC/Clipboard.h>
#include <MacLibraryCApi/NativeToolkitC/Dialog.h>
#include <MacLibraryCApi/NativeToolkitC/Notification.h>
#include <MacLibraryCApi/NativeToolkitC/Share.h>

#define LAYOUT_SIZE(type, size) _Static_assert(sizeof(type) == (size), "sizeof(" #type ")")
#define LAYOUT_FIELD(type, field, offset) _Static_assert(offsetof(type, field) == (offset), "offsetof(" #type ", " #field ")")

// Clipboard.h

LAYOUT_SIZE(ntk_clipboard_scope, 24);
LAYOUT_FIELD(ntk_clipboard_scope, struct_size, 0);
LAYOUT_FIELD(ntk_clipboard_scope, reserved0, 4);
LAYOUT_FIELD(ntk_clipboard_scope, kind, 8);
LAYOUT_FIELD(ntk_clipboard_scope, reserved1, 12);
LAYOUT_FIELD(ntk_clipboard_scope, name, 16);

LAYOUT_SIZE(ntk_clipboard_representation, 32);
LAYOUT_FIELD(ntk_clipboard_representation, struct_size, 0);
LAYOUT_FIELD(ntk_clipboard_representation, reserved0, 4);
LAYOUT_FIELD(ntk_clipboard_representation, type, 8);
LAYOUT_FIELD(ntk_clipboard_representation, data, 16);
LAYOUT_FIELD(ntk_clipboard_representation, size, 24);

LAYOUT_SIZE(ntk_clipboard_item, 24);
LAYOUT_FIELD(ntk_clipboard_item, struct_size, 0);
LAYOUT_FIELD(ntk_clipboard_item, reserved0, 4);
LAYOUT_FIELD(ntk_clipboard_item, representations, 8);
LAYOUT_FIELD(ntk_clipboard_item, representation_count, 16);

LAYOUT_SIZE(ntk_clipboard_write_content, 24);
LAYOUT_FIELD(ntk_clipboard_write_content, struct_size, 0);
LAYOUT_FIELD(ntk_clipboard_write_content, reserved0, 4);
LAYOUT_FIELD(ntk_clipboard_write_content, items, 8);
LAYOUT_FIELD(ntk_clipboard_write_content, item_count, 16);

LAYOUT_SIZE(ntk_clipboard_write_options, 16);
LAYOUT_FIELD(ntk_clipboard_write_options, struct_size, 0);
LAYOUT_FIELD(ntk_clipboard_write_options, reserved0, 4);
LAYOUT_FIELD(ntk_clipboard_write_options, not_local_only, 8);
LAYOUT_FIELD(ntk_clipboard_write_options, reserved1, 9);

LAYOUT_SIZE(ntk_clipboard_ownership, 24);
LAYOUT_FIELD(ntk_clipboard_ownership, struct_size, 0);
LAYOUT_FIELD(ntk_clipboard_ownership, reserved0, 4);
LAYOUT_FIELD(ntk_clipboard_ownership, scope, 8);
LAYOUT_FIELD(ntk_clipboard_ownership, change_count, 16);

LAYOUT_SIZE(ntk_clipboard_create_request, 24);
LAYOUT_FIELD(ntk_clipboard_create_request, struct_size, 0);
LAYOUT_FIELD(ntk_clipboard_create_request, reserved0, 4);
LAYOUT_FIELD(ntk_clipboard_create_request, kind, 8);
LAYOUT_FIELD(ntk_clipboard_create_request, reserved1, 12);
LAYOUT_FIELD(ntk_clipboard_create_request, name, 16);

// Dialog.h

LAYOUT_SIZE(ntk_dialog_alert_button, 32);
LAYOUT_FIELD(ntk_dialog_alert_button, struct_size, 0);
LAYOUT_FIELD(ntk_dialog_alert_button, reserved0, 4);
LAYOUT_FIELD(ntk_dialog_alert_button, title, 8);
LAYOUT_FIELD(ntk_dialog_alert_button, key_equivalent, 16);
LAYOUT_FIELD(ntk_dialog_alert_button, is_default, 24);
LAYOUT_FIELD(ntk_dialog_alert_button, reserved1, 25);

LAYOUT_SIZE(ntk_dialog_icon, 56);
LAYOUT_FIELD(ntk_dialog_icon, struct_size, 0);
LAYOUT_FIELD(ntk_dialog_icon, reserved0, 4);
LAYOUT_FIELD(ntk_dialog_icon, kind, 8);
LAYOUT_FIELD(ntk_dialog_icon, rendering_mode, 12);
LAYOUT_FIELD(ntk_dialog_icon, value, 16);
LAYOUT_FIELD(ntk_dialog_icon, colors, 24);
LAYOUT_FIELD(ntk_dialog_icon, color_count, 32);
LAYOUT_FIELD(ntk_dialog_icon, point_size, 40);
LAYOUT_FIELD(ntk_dialog_icon, weight, 48);
LAYOUT_FIELD(ntk_dialog_icon, scale, 52);

LAYOUT_SIZE(ntk_dialog_alert_request, 64);
LAYOUT_FIELD(ntk_dialog_alert_request, struct_size, 0);
LAYOUT_FIELD(ntk_dialog_alert_request, reserved0, 4);
LAYOUT_FIELD(ntk_dialog_alert_request, title, 8);
LAYOUT_FIELD(ntk_dialog_alert_request, message, 16);
LAYOUT_FIELD(ntk_dialog_alert_request, style, 24);
LAYOUT_FIELD(ntk_dialog_alert_request, show_suppression, 28);
LAYOUT_FIELD(ntk_dialog_alert_request, reserved1, 29);
LAYOUT_FIELD(ntk_dialog_alert_request, buttons, 32);
LAYOUT_FIELD(ntk_dialog_alert_request, button_count, 40);
LAYOUT_FIELD(ntk_dialog_alert_request, icon, 48);
LAYOUT_FIELD(ntk_dialog_alert_request, suppression_title, 56);

LAYOUT_SIZE(ntk_dialog_open_panel_request, 56);
LAYOUT_FIELD(ntk_dialog_open_panel_request, struct_size, 0);
LAYOUT_FIELD(ntk_dialog_open_panel_request, reserved0, 4);
LAYOUT_FIELD(ntk_dialog_open_panel_request, title, 8);
LAYOUT_FIELD(ntk_dialog_open_panel_request, message, 16);
LAYOUT_FIELD(ntk_dialog_open_panel_request, choose, 24);
LAYOUT_FIELD(ntk_dialog_open_panel_request, allows_multiple, 28);
LAYOUT_FIELD(ntk_dialog_open_panel_request, reserved1, 29);
LAYOUT_FIELD(ntk_dialog_open_panel_request, allowed_types, 32);
LAYOUT_FIELD(ntk_dialog_open_panel_request, allowed_type_count, 40);
LAYOUT_FIELD(ntk_dialog_open_panel_request, directory, 48);

LAYOUT_SIZE(ntk_dialog_save_panel_request, 56);
LAYOUT_FIELD(ntk_dialog_save_panel_request, struct_size, 0);
LAYOUT_FIELD(ntk_dialog_save_panel_request, reserved0, 4);
LAYOUT_FIELD(ntk_dialog_save_panel_request, title, 8);
LAYOUT_FIELD(ntk_dialog_save_panel_request, message, 16);
LAYOUT_FIELD(ntk_dialog_save_panel_request, name_field, 24);
LAYOUT_FIELD(ntk_dialog_save_panel_request, allowed_types, 32);
LAYOUT_FIELD(ntk_dialog_save_panel_request, allowed_type_count, 40);
LAYOUT_FIELD(ntk_dialog_save_panel_request, directory, 48);

// Notification.h

LAYOUT_SIZE(ntk_notification_trigger, 56);
LAYOUT_FIELD(ntk_notification_trigger, struct_size, 0);
LAYOUT_FIELD(ntk_notification_trigger, reserved0, 4);
LAYOUT_FIELD(ntk_notification_trigger, kind, 8);
LAYOUT_FIELD(ntk_notification_trigger, repeats, 12);
LAYOUT_FIELD(ntk_notification_trigger, reserved1, 13);
LAYOUT_FIELD(ntk_notification_trigger, seconds, 16);
LAYOUT_FIELD(ntk_notification_trigger, calendar_fields, 24);
LAYOUT_FIELD(ntk_notification_trigger, year, 28);
LAYOUT_FIELD(ntk_notification_trigger, month, 32);
LAYOUT_FIELD(ntk_notification_trigger, day, 36);
LAYOUT_FIELD(ntk_notification_trigger, hour, 40);
LAYOUT_FIELD(ntk_notification_trigger, minute, 44);
LAYOUT_FIELD(ntk_notification_trigger, second, 48);
LAYOUT_FIELD(ntk_notification_trigger, weekday, 52);

LAYOUT_SIZE(ntk_notification_action, 40);
LAYOUT_FIELD(ntk_notification_action, struct_size, 0);
LAYOUT_FIELD(ntk_notification_action, reserved0, 4);
LAYOUT_FIELD(ntk_notification_action, id, 8);
LAYOUT_FIELD(ntk_notification_action, title, 16);
LAYOUT_FIELD(ntk_notification_action, text_input_placeholder, 24);
LAYOUT_FIELD(ntk_notification_action, is_foreground, 32);
LAYOUT_FIELD(ntk_notification_action, is_text_input, 33);
LAYOUT_FIELD(ntk_notification_action, reserved1, 34);

LAYOUT_SIZE(ntk_notification_category, 32);
LAYOUT_FIELD(ntk_notification_category, struct_size, 0);
LAYOUT_FIELD(ntk_notification_category, reserved0, 4);
LAYOUT_FIELD(ntk_notification_category, id, 8);
LAYOUT_FIELD(ntk_notification_category, actions, 16);
LAYOUT_FIELD(ntk_notification_category, action_count, 24);

// Share.h

LAYOUT_SIZE(ntk_share_item, 24);
LAYOUT_FIELD(ntk_share_item, struct_size, 0);
LAYOUT_FIELD(ntk_share_item, reserved0, 4);
LAYOUT_FIELD(ntk_share_item, kind, 8);
LAYOUT_FIELD(ntk_share_item, reserved1, 12);
LAYOUT_FIELD(ntk_share_item, value, 16);

LAYOUT_SIZE(ntk_share_request, 40);
LAYOUT_FIELD(ntk_share_request, struct_size, 0);
LAYOUT_FIELD(ntk_share_request, reserved0, 4);
LAYOUT_FIELD(ntk_share_request, items, 8);
LAYOUT_FIELD(ntk_share_request, item_count, 16);
LAYOUT_FIELD(ntk_share_request, excluded_service_titles, 24);
LAYOUT_FIELD(ntk_share_request, excluded_service_title_count, 32);

LAYOUT_SIZE(ntk_share_service_request, 48);
LAYOUT_FIELD(ntk_share_service_request, struct_size, 0);
LAYOUT_FIELD(ntk_share_service_request, reserved0, 4);
LAYOUT_FIELD(ntk_share_service_request, items, 8);
LAYOUT_FIELD(ntk_share_service_request, item_count, 16);
LAYOUT_FIELD(ntk_share_service_request, recipients, 24);
LAYOUT_FIELD(ntk_share_service_request, recipient_count, 32);
LAYOUT_FIELD(ntk_share_service_request, subject, 40);
