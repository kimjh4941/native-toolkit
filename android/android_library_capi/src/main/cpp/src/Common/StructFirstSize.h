// The size of each input struct in the first release that had it (Common/StructSize.h).
//
// When a struct gains a field, its number here stays: a caller built with the older header passes the
// older size. A new struct adds a line, with the sizeof of its first release.
#pragma once

#include "Common/StructSize.h"
#include "NativeToolkitC/Clipboard.h"
#include "NativeToolkitC/Dialog.h"
#include "NativeToolkitC/Notification.h"
#include "NativeToolkitC/Share.h"

namespace nativetoolkit::structs {

// 2.0.0
template <> struct FirstSize<ntk_clipboard_copy_options> { static constexpr uint32_t value = 24; };
template <> struct FirstSize<ntk_dialog_alert_request> { static constexpr uint32_t value = 40; };
template <> struct FirstSize<ntk_dialog_confirm_request> { static constexpr uint32_t value = 48; };
template <> struct FirstSize<ntk_dialog_single_choice_request> { static constexpr uint32_t value = 64; };
template <> struct FirstSize<ntk_dialog_multi_choice_request> { static constexpr uint32_t value = 64; };
template <> struct FirstSize<ntk_dialog_text_input_request> { static constexpr uint32_t value = 64; };
template <> struct FirstSize<ntk_dialog_login_request> { static constexpr uint32_t value = 72; };
template <> struct FirstSize<ntk_notification_schedule_options> { static constexpr uint32_t value = 32; };
template <> struct FirstSize<ntk_notification_action> { static constexpr uint32_t value = 56; };
template <> struct FirstSize<ntk_share_text_content> { static constexpr uint32_t value = 56; };
template <> struct FirstSize<ntk_share_direct_target> { static constexpr uint32_t value = 48; };

}  // namespace nativetoolkit::structs
