#pragma once
// The size of each input struct in the first release that had it (Common/StructInput.h).
//
// When a struct gains a field, its number here stays: a caller built with the older header passes the
// older size. A new struct adds a line, with the sizeof of its first release.

#include "Common/StructInput.h"
#include "NativeToolkitC/Clipboard.h"
#include "NativeToolkitC/Dialog.h"
#include "NativeToolkitC/Notification.h"

namespace NativeToolkitC::Detail {

// 2.0.0
template <> struct FirstSize<ntk_clipboard_session_options> { static constexpr uint32_t value = 24; };
template <> struct FirstSize<ntk_clipboard_history_handlers> { static constexpr uint32_t value = 40; };
template <> struct FirstSize<ntk_dialog_alert_request> { static constexpr uint32_t value = 56; };
template <> struct FirstSize<ntk_dialog_file_request> { static constexpr uint32_t value = 32; };
template <> struct FirstSize<ntk_dialog_save_file_request> { static constexpr uint32_t value = 40; };
template <> struct FirstSize<ntk_dialog_folder_request> { static constexpr uint32_t value = 24; };
template <> struct FirstSize<ntk_notification_manager_options> { static constexpr uint32_t value = 56; };
template <> struct FirstSize<ntk_notification_progress_update> { static constexpr uint32_t value = 56; };

}  // namespace NativeToolkitC::Detail
