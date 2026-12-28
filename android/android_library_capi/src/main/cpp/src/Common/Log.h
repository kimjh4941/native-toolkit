// Logging to logcat under the tag ntk (C ABI design part 1, 5.12). Secrets - clipboard text, dialog input, share
// text, notification titles, messages and data values - are never logged: log their length.
//
// The debug log is silent unless it is asked for, with the same switch as the Kotlin code (NtkLog):
// adb shell setprop log.tag.NativeToolkit DEBUG
#pragma once

#include <android/log.h>

#define NTK_LOGD(...)                                                                              \
    do {                                                                                           \
        if (__android_log_is_loggable(ANDROID_LOG_DEBUG, "NativeToolkit", ANDROID_LOG_INFO)) {     \
            __android_log_print(ANDROID_LOG_DEBUG, "ntk", __VA_ARGS__);                            \
        }                                                                                          \
    } while (0)
#define NTK_LOGW(...) __android_log_print(ANDROID_LOG_WARN, "ntk", __VA_ARGS__)
#define NTK_LOGE(...) __android_log_print(ANDROID_LOG_ERROR, "ntk", __VA_ARGS__)
