/**
 * @file Dialog.h
 * @brief Alert, confirmation, choice, text input and login dialogs. Every dialog is asynchronous: the
 *        result arrives in a completion callback on the main thread.
 *
 * Rules for the whole C ABI (C ABI design part 1, chapter 1): every function may be called from any
 * thread and never waits for the main thread; completions, events and accepted releases arrive on
 * the main thread, and an exception must not leave one of those callbacks (the process ends); strings
 * are NUL-terminated UTF-8; this header is C99, includes only <stddef.h> and <stdint.h>, and is ASCII
 * only. The declarations are those of Appendix A of the C ABI design
 * part 2, which scripts/check_c_abi_contract_android.py compares with this file.
 *
 * The ntk_dialog_show_*_async functions return whether the request was accepted. A rejected call never
 * calls the callback, and calls release on the calling thread before it returns. An accepted request
 * completes exactly once on the main thread, never inside the call that started it, and release follows;
 * called off the main thread, the completion may arrive before the call returns, so match it through
 * user_data. user_data and release may be NULL, and so may out_request_id when the dialog is never
 * canceled. A request struct is zero-filled and given its own sizeof in struct_size; the zeros are the
 * defaults. A NULL title or message is an empty string. A reader given NULL returns what its comment
 * says, or NULL or 0, and *out_size receives 0.
 */
#ifndef NATIVETOOLKITC_DIALOG_H
#define NATIVETOOLKITC_DIALOG_H

#include "Common.h"

#ifdef __cplusplus
extern "C" {
#endif

/** The error of a dialog function or completion: one of NTK_DIALOG_ERROR_*. Values 0 to 5 mean the same
    in every feature of the Android C ABI. */
typedef int32_t ntk_dialog_error;
/** The values of ntk_dialog_error. */
enum {
    NTK_DIALOG_ERROR_NONE = 0,                    /**< Accepted, or answered. */
    NTK_DIALOG_ERROR_INVALID_PARAMETER = 1,       /**< A NULL callback or request, invalid UTF-8, no items, an index out of range, a struct_size below the 2.0.0 size or above 4096, or a nonzero reserved field. */
    NTK_DIALOG_ERROR_NOT_INITIALIZED = 2,         /**< Called before the C ABI is initialized (see ntk_android_init). */
    NTK_DIALOG_ERROR_NOT_SUPPORTED = 3,           /**< A nonzero value in the part of a struct this version does not know. */
    NTK_DIALOG_ERROR_UNKNOWN = 4,                 /**< Any other failure (logcat has the detail). */
    NTK_DIALOG_ERROR_OUT_OF_MEMORY = 5,           /**< An allocation failed. */
    NTK_DIALOG_ERROR_CANCELED = 6,                /**< The request was canceled with ntk_dialog_cancel. */
    NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM = 7,      /**< The Activity showing the dialog was destroyed. */
    NTK_DIALOG_ERROR_NOT_FOREGROUND = 8,          /**< The app was not in the foreground. */
    NTK_DIALOG_ERROR_HOST_START_FAILED = 9,       /**< The library's transparent Activity did not start. */
    NTK_DIALOG_ERROR_SHOW_FAILED = 10             /**< Showing the dialog failed. */
};

/** How a dialog was answered: one of NTK_DIALOG_ANSWER_*. */
typedef int32_t ntk_dialog_answer;
/** The values of ntk_dialog_answer. */
enum {
    NTK_DIALOG_ANSWER_BUTTON = 0,                 /**< A button was pressed: see ntk_dialog_result_button. */
    NTK_DIALOG_ANSWER_DISMISSED = 1               /**< Closed with Back or a tap outside. It carries no value. */
};

/** The button that answered a dialog: one of NTK_DIALOG_BUTTON_*. */
typedef int32_t ntk_dialog_button;
/** The values of ntk_dialog_button. */
enum {
    NTK_DIALOG_BUTTON_POSITIVE = 0,               /**< The positive button (OK, Yes, Login). */
    NTK_DIALOG_BUTTON_NEGATIVE = 1                /**< The negative button (No, Cancel). It carries no value. */
};

/** The answer of a dialog. Owned by the receiver: free it with ntk_dialog_result_free. */
typedef struct ntk_dialog_result ntk_dialog_result;

/** Called once on the main thread. result is NULL unless error is NTK_DIALOG_ERROR_NONE. */
typedef void (NTK_CALL *ntk_dialog_result_fn)(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                              uint32_t system_code, ntk_dialog_result* result);

#pragma pack(push, 8)
/** An alert with one button. */
typedef struct ntk_dialog_alert_request {
    uint32_t    struct_size;                      /**< sizeof(ntk_dialog_alert_request). */
    uint32_t    reserved0;                        /**< 0. */
    const char* title;                            /**< NULL: "". */
    const char* message;                          /**< NULL: "". */
    const char* button_text;                      /**< NULL: "OK". */
    int32_t     not_cancelable;                   /**< Nonzero: Back does not close it. */
    int32_t     not_cancelable_on_touch_outside;  /**< Nonzero: an outside tap does not close it. */
} ntk_dialog_alert_request;

/** A confirmation with a negative and a positive button. */
typedef struct ntk_dialog_confirm_request {
    uint32_t    struct_size;                      /**< sizeof(ntk_dialog_confirm_request). */
    uint32_t    reserved0;                        /**< 0. */
    const char* title;                            /**< NULL: "". */
    const char* message;                          /**< NULL: "". */
    const char* negative_text;                    /**< NULL: "No". */
    const char* positive_text;                    /**< NULL: "Yes". */
    int32_t     not_cancelable;                   /**< Nonzero: Back does not close it. */
    int32_t     not_cancelable_on_touch_outside;  /**< Nonzero: an outside tap does not close it. */
} ntk_dialog_confirm_request;

/** A list to choose one item from. */
typedef struct ntk_dialog_single_choice_request {
    uint32_t           struct_size;               /**< sizeof(ntk_dialog_single_choice_request). */
    uint32_t           reserved0;                 /**< 0. */
    const char*        title;                     /**< NULL: "". */
    const char* const* items;                     /**< The items, item_count of them. */
    size_t             item_count;                /**< At least 1. */
    int32_t            checked_index;             /**< -1: none checked. */
    int32_t            not_cancelable;            /**< Nonzero: Back does not close it. */
    int32_t            not_cancelable_on_touch_outside;  /**< Nonzero: an outside tap does not close it. */
    uint32_t           reserved1;                 /**< 0. */
    const char*        negative_text;             /**< NULL: "Cancel". */
    const char*        positive_text;             /**< NULL: "OK". */
} ntk_dialog_single_choice_request;

/** A list to check any number of items in. */
typedef struct ntk_dialog_multi_choice_request {
    uint32_t           struct_size;               /**< sizeof(ntk_dialog_multi_choice_request). */
    uint32_t           reserved0;                 /**< 0. */
    const char*        title;                     /**< NULL: "". */
    const char* const* items;                     /**< The items, item_count of them. */
    size_t             item_count;                /**< At least 1. */
    const int32_t*     checked;                   /**< NULL: none checked; else item_count values. */
    const char*        negative_text;             /**< NULL: "Cancel". */
    const char*        positive_text;             /**< NULL: "OK". */
    int32_t            not_cancelable;            /**< Nonzero: Back does not close it. */
    int32_t            not_cancelable_on_touch_outside;  /**< Nonzero: an outside tap does not close it. */
} ntk_dialog_multi_choice_request;

/** A text field. */
typedef struct ntk_dialog_text_input_request {
    uint32_t    struct_size;                      /**< sizeof(ntk_dialog_text_input_request). */
    uint32_t    reserved0;                        /**< 0. */
    const char* title;                            /**< NULL: "". */
    const char* message;                          /**< NULL: "". */
    const char* hint;                             /**< NULL: no hint. */
    const char* negative_text;                    /**< NULL: "Cancel". */
    const char* positive_text;                    /**< NULL: "OK". */
    int32_t     enable_positive_when_empty;       /**< Nonzero: the positive button works while the field is empty. */
    int32_t     not_cancelable;                   /**< Nonzero: Back does not close it. */
    int32_t     not_cancelable_on_touch_outside;  /**< Nonzero: an outside tap does not close it. */
    uint32_t    reserved1;                        /**< 0. */
} ntk_dialog_text_input_request;

/** A username and a password field. */
typedef struct ntk_dialog_login_request {
    uint32_t    struct_size;                      /**< sizeof(ntk_dialog_login_request). */
    uint32_t    reserved0;                        /**< 0. */
    const char* title;                            /**< NULL: "". */
    const char* message;                          /**< NULL: "". */
    const char* username_hint;                    /**< NULL: "Username". */
    const char* password_hint;                    /**< NULL: "Password". */
    const char* negative_text;                    /**< NULL: "Cancel". */
    const char* positive_text;                    /**< NULL: "Login". */
    int32_t     enable_positive_when_empty;       /**< Nonzero: the positive button works while a field is empty. */
    int32_t     not_cancelable;                   /**< Nonzero: Back does not close it. */
    int32_t     not_cancelable_on_touch_outside;  /**< Nonzero: an outside tap does not close it. */
    uint32_t    reserved1;                        /**< 0. */
} ntk_dialog_login_request;
#pragma pack(pop)

/** Shows an alert. Asynchronous: NONE means accepted, and the answer comes through callback. */
ntk_dialog_error NTK_CALL ntk_dialog_show_alert_async(const ntk_dialog_alert_request* request,
                                                      ntk_dialog_result_fn callback, void* user_data,
                                                      ntk_release_fn release, uint64_t* out_request_id);
/** Shows a confirmation. Asynchronous: NONE means accepted, and the answer comes through callback. */
ntk_dialog_error NTK_CALL ntk_dialog_show_confirm_async(const ntk_dialog_confirm_request* request,
                                                        ntk_dialog_result_fn callback, void* user_data,
                                                        ntk_release_fn release, uint64_t* out_request_id);
/** Shows a single choice list. Asynchronous: NONE means accepted, and the answer comes through callback. */
ntk_dialog_error NTK_CALL ntk_dialog_show_single_choice_async(const ntk_dialog_single_choice_request* request,
                                                              ntk_dialog_result_fn callback, void* user_data,
                                                              ntk_release_fn release, uint64_t* out_request_id);
/** Shows a multi choice list. Asynchronous: NONE means accepted, and the answer comes through callback. */
ntk_dialog_error NTK_CALL ntk_dialog_show_multi_choice_async(const ntk_dialog_multi_choice_request* request,
                                                             ntk_dialog_result_fn callback, void* user_data,
                                                             ntk_release_fn release, uint64_t* out_request_id);
/** Shows a text input. Asynchronous: NONE means accepted, and the answer comes through callback. */
ntk_dialog_error NTK_CALL ntk_dialog_show_text_input_async(const ntk_dialog_text_input_request* request,
                                                           ntk_dialog_result_fn callback, void* user_data,
                                                           ntk_release_fn release, uint64_t* out_request_id);
/** Shows a login. Asynchronous: NONE means accepted, and the answer comes through callback. */
ntk_dialog_error NTK_CALL ntk_dialog_show_login_async(const ntk_dialog_login_request* request,
                                                      ntk_dialog_result_fn callback, void* user_data,
                                                      ntk_release_fn release, uint64_t* out_request_id);
/** Closes the dialog of a request, which then completes with CANCELED. Never waits. Does nothing after
    completion or for an unknown ID; returns NONE before initialization. */
ntk_dialog_error NTK_CALL ntk_dialog_cancel(uint64_t request_id);

/** BUTTON or DISMISSED; DISMISSED for NULL. */
ntk_dialog_answer NTK_CALL ntk_dialog_result_answer(const ntk_dialog_result* result);
/** The button pressed, when the answer is BUTTON; POSITIVE for NULL. */
ntk_dialog_button NTK_CALL ntk_dialog_result_button(const ntk_dialog_result* result);
/** The label of the button pressed, or NULL when the dialog was dismissed. The pointer stays valid until
    the result is freed. out_size may be NULL. */
const char*       NTK_CALL ntk_dialog_result_button_text(const ntk_dialog_result* result, size_t* out_size);
/** Single choice: the checked index, or -1. */
int32_t           NTK_CALL ntk_dialog_result_checked_index(const ntk_dialog_result* result);
/** Multi choice: the number of items, 0 for other answers. */
size_t            NTK_CALL ntk_dialog_result_checked_count(const ntk_dialog_result* result);
/** Multi choice: nonzero when the item at index is checked; 0 when index is out of range. */
int32_t           NTK_CALL ntk_dialog_result_checked_at(const ntk_dialog_result* result, size_t index);
/** Text input: the text, or NULL for other answers. The pointer stays valid until the result is freed.
    out_size may be NULL. */
const char*       NTK_CALL ntk_dialog_result_text(const ntk_dialog_result* result, size_t* out_size);
/** Login: the username, or NULL for other answers. The pointer stays valid until the result is freed.
    out_size may be NULL. */
const char*       NTK_CALL ntk_dialog_result_username(const ntk_dialog_result* result, size_t* out_size);
/** Login: the password, or NULL for other answers. Never log it. The pointer stays valid until the result
    is freed. out_size may be NULL. */
const char*       NTK_CALL ntk_dialog_result_password(const ntk_dialog_result* result, size_t* out_size);
/** Releases the result, during the callback or later, on any thread. Does nothing for NULL. */
void              NTK_CALL ntk_dialog_result_free(ntk_dialog_result* result);

#ifdef __cplusplus
}
#endif
#endif
