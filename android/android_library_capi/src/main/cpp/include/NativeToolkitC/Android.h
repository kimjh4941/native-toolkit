/**
 * @file Android.h
 * @brief Initializing the C ABI on Android: ntk_android_init for apps that disable androidx.startup
 *        or load libntk.so with dlopen only, and ntk_android_is_initialized.
 *
 * Rules for the whole C ABI (C ABI design part 1, chapter 1): every function may be called from any
 * thread and never waits for the main thread; completions, events and accepted releases arrive on
 * the main thread, and an exception must not leave one of those callbacks (the process ends); strings
 * are NUL-terminated UTF-8; this header is C99, includes only <stddef.h> and <stdint.h>, and is ASCII
 * only. The declarations are those of Appendix A of the C ABI design
 * part 2, which scripts/check_c_abi_contract_android.py compares with this file.
 */
#ifndef NATIVETOOLKITC_ANDROID_H
#define NATIVETOOLKITC_ANDROID_H

#include "Common.h"

#ifdef __cplusplus
extern "C" {
#endif

/** What ntk_android_init returns: one of NTK_ANDROID_ERROR_*. */
typedef int32_t ntk_android_error;
/** The values of ntk_android_error. */
enum {
    NTK_ANDROID_ERROR_NONE = 0,                   /**< Initialized, by this call or an earlier one. */
    NTK_ANDROID_ERROR_INVALID_PARAMETER = 1,      /**< env or context is NULL. */
    NTK_ANDROID_ERROR_CLASS_NOT_FOUND = 2,        /**< The classes of the AARs are missing or were renamed by R8: calling again does not help. */
    NTK_ANDROID_ERROR_JNI_FAILURE = 3,            /**< A JNI call failed, or the Kotlin side could not be initialized: call again later (logcat has the detail). */
    NTK_ANDROID_ERROR_IN_PROGRESS = 4             /**< Another thread is initializing: call again later. */
};

/**
 * @brief Initializes the C ABI when androidx.startup does not.
 * @details Needed only by an app that disables androidx.startup, calls from a process other than
 *          the default one, loads libntk.so with dlopen only, or calls from its own ContentProvider
 *          (which may run before androidx.startup). Never waits, and may be called more than once.
 * @param env The JNIEnv* of the calling thread, as void* so that this header does not need jni.h.
 * @param context Any Context (a jobject). While the C ABI is not yet initialized, an Activity is also
 *        taken as the current foreground Activity.
 */
ntk_android_error NTK_CALL ntk_android_init(void* env, void* context);
/** 1 once both the native tables and the Kotlin side are ready, 0 before. Never waits. */
int32_t           NTK_CALL ntk_android_is_initialized(void);

#ifdef __cplusplus
}
#endif
#endif
