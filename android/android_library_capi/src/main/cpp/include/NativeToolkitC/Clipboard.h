/**
 * @file Clipboard.h
 * @brief The clipboard: copying, reading, the description of the clip and change events.
 *
 * Rules for the whole C ABI (C ABI design part 1, chapter 1): every function may be called from any
 * thread and never waits for the main thread; completions, events and accepted releases arrive on
 * the main thread, and an exception must not leave one of those callbacks (the process ends); strings
 * are NUL-terminated UTF-8; this header is C99, includes only <stddef.h> and <stdint.h>, and is ASCII
 * only. The declarations are those of Appendix A of the C ABI design
 * part 2, which scripts/check_c_abi_contract_android.py compares with this file.
 *
 * Copying, clearing, reading and the queries run on the calling thread and return their result.
 * Starting and stopping observation is posted to the main thread. A NULL argument, invalid UTF-8 and bad
 * options are checked before the initialization, so they get INVALID_PARAMETER even before the C ABI
 * is initialized.
 *
 * A reader given NULL, or an index out of range, returns NULL or 0 (-1 for the classification status),
 * and *out_size receives 0. A pointer a reader returns stays valid until the content or description it
 * came from is freed.
 */
#ifndef NATIVETOOLKITC_CLIPBOARD_H
#define NATIVETOOLKITC_CLIPBOARD_H

#include "Common.h"

#ifdef __cplusplus
extern "C" {
#endif

/** The error of a clipboard function: one of NTK_CLIPBOARD_ERROR_*. Values 0 to 5 mean the same in
    every feature of the Android C ABI. */
typedef int32_t ntk_clipboard_error;
/** The values of ntk_clipboard_error. */
enum {
    NTK_CLIPBOARD_ERROR_NONE = 0,                 /**< Success. */
    NTK_CLIPBOARD_ERROR_INVALID_PARAMETER = 1,    /**< A NULL argument where one is required, invalid UTF-8, a struct_size below the 2.0.0 size or above 4096, or a nonzero reserved field. */
    NTK_CLIPBOARD_ERROR_NOT_INITIALIZED = 2,      /**< Called before the C ABI is initialized (see ntk_android_init). */
    NTK_CLIPBOARD_ERROR_NOT_SUPPORTED = 3,        /**< A nonzero value in the part of a struct this version does not know. */
    NTK_CLIPBOARD_ERROR_UNKNOWN = 4,              /**< Any other failure, including a JNI failure (logcat has the detail). */
    NTK_CLIPBOARD_ERROR_OUT_OF_MEMORY = 5,        /**< An allocation failed. */
    NTK_CLIPBOARD_ERROR_EMPTY_CONTENT = 6,        /**< The HTML to copy is blank. */
    NTK_CLIPBOARD_ERROR_EMPTY_ITEMS = 7,          /**< There are no texts to copy. */
    NTK_CLIPBOARD_ERROR_INVALID_URI = 8,          /**< The URI is blank, or its scheme is neither content nor file. */
    NTK_CLIPBOARD_ERROR_UNAVAILABLE = 9,          /**< The system ClipboardManager could not be obtained. */
    NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED = 10,    /**< The system refused the read. */
    NTK_CLIPBOARD_ERROR_SECURITY = 11             /**< Another SecurityException from the system. */
};

/** What ntk_clipboard_read returned. */
typedef struct ntk_clipboard_content ntk_clipboard_content;
/** What ntk_clipboard_get_description returned. */
typedef struct ntk_clipboard_description ntk_clipboard_description;
/** A change listener registration. */
typedef struct ntk_clipboard_listener ntk_clipboard_listener;

/** The clipboard changed. Called on the main thread. */
typedef void (NTK_CALL *ntk_clipboard_change_fn)(void* user_data);

#pragma pack(push, 8)
/** NULL means: no label, not sensitive. */
typedef struct ntk_clipboard_copy_options {
    uint32_t    struct_size;                      /**< sizeof(ntk_clipboard_copy_options). */
    uint32_t    reserved0;                        /**< 0. */
    const char* label;            /**< NULL: no label. */
    int32_t     sensitive;        /**< Nonzero: mark the clip as sensitive. */
    uint32_t    reserved1;                        /**< 0. */
} ntk_clipboard_copy_options;
#pragma pack(pop)

/** Copies text. An empty string is valid. options may be NULL. */
ntk_clipboard_error NTK_CALL ntk_clipboard_copy_text(const char* text, const ntk_clipboard_copy_options* options);
/** Copies HTML and its plain text. html must not be blank; a NULL plain_text is "". options may be NULL. */
ntk_clipboard_error NTK_CALL ntk_clipboard_copy_html(const char* html, const char* plain_text,
                                                     const ntk_clipboard_copy_options* options);
/** Copies a URI that starts with content:// or file://. options may be NULL. */
ntk_clipboard_error NTK_CALL ntk_clipboard_copy_uri(const char* uri, const ntk_clipboard_copy_options* options);
/** Copies count texts as the items of one clip. count must not be 0. options may be NULL. */
ntk_clipboard_error NTK_CALL ntk_clipboard_copy_texts(const char* const* texts, size_t count,
                                                      const ntk_clipboard_copy_options* options);
/** Empties the clipboard. */
ntk_clipboard_error NTK_CALL ntk_clipboard_clear(void);
/** Reads the clip. *out_content is NULL when the clipboard is empty or the app has no input focus (the
    two cannot be told apart); otherwise free it with ntk_clipboard_content_free. */
ntk_clipboard_error NTK_CALL ntk_clipboard_read(ntk_clipboard_content** out_content);
/** Whether there is a clip: *out_has_clip is 1 or 0. A failure is returned, not reported as 0. */
ntk_clipboard_error NTK_CALL ntk_clipboard_has_clip(int32_t* out_has_clip);
/** Reads the metadata of the clip without its body. *out_description is NULL when the clipboard is
    empty; otherwise free it with ntk_clipboard_description_free. */
ntk_clipboard_error NTK_CALL ntk_clipboard_get_description(ntk_clipboard_description** out_description);

/** Starts observing the clipboard for change listeners. Posted to the main thread: NONE means accepted,
    not that observing started. Calling it again does nothing. Observation is shared with the Kotlin API. */
ntk_clipboard_error NTK_CALL ntk_clipboard_start_observing(void);
/** Stops observing, also for listeners of the Kotlin API. Posted to the main thread: NONE means accepted.
    Calling it again does nothing. */
ntk_clipboard_error NTK_CALL ntk_clipboard_stop_observing(void);

/** Registers callback for change events. Adding a listener does not start observing. release may be NULL;
    *out_listener is the handle for ntk_clipboard_listener_remove. */
ntk_clipboard_error NTK_CALL ntk_clipboard_add_change_listener(ntk_clipboard_change_fn callback, void* user_data,
                                                               ntk_release_fn release,
                                                               ntk_clipboard_listener** out_listener);
/** Removes the registration. The handle is invalid afterwards. Does nothing for NULL. Removed on the main
    thread, the listener gets no further calls; removed elsewhere, a call can still arrive until release
    runs. Observing goes on. */
void NTK_CALL ntk_clipboard_listener_remove(ntk_clipboard_listener* listener);

/** The label of the clip, or NULL when there is none. The pointer stays valid until the content is freed.
    out_size may be NULL; it receives 0 with NULL. */
const char* NTK_CALL ntk_clipboard_content_label(const ntk_clipboard_content* content, size_t* out_size);
/** The number of MIME types of the clip; 0 for NULL. */
size_t      NTK_CALL ntk_clipboard_content_mime_type_count(const ntk_clipboard_content* content);
/** The MIME type at index, or NULL when index is out of range. out_size may be NULL. */
const char* NTK_CALL ntk_clipboard_content_mime_type_at(const ntk_clipboard_content* content, size_t index,
                                                        size_t* out_size);
/** The number of items of the clip; 0 for NULL. */
size_t      NTK_CALL ntk_clipboard_content_item_count(const ntk_clipboard_content* content);
/** The text of the item at index, or NULL when the item holds none or index is out of range. out_size may
    be NULL. */
const char* NTK_CALL ntk_clipboard_content_item_text_at(const ntk_clipboard_content* content, size_t index,
                                                        size_t* out_size);
/** The HTML of the item at index, or NULL when the item holds none or index is out of range. out_size may
    be NULL. */
const char* NTK_CALL ntk_clipboard_content_item_html_at(const ntk_clipboard_content* content, size_t index,
                                                        size_t* out_size);
/** The URI of the item at index, or NULL when the item holds none or index is out of range. out_size may
    be NULL. */
const char* NTK_CALL ntk_clipboard_content_item_uri_at(const ntk_clipboard_content* content, size_t index,
                                                       size_t* out_size);
/** The text of the item at index, or else its URI as a string; NULL when the item holds neither or index
    is out of range. Not ClipData.Item.coerceToText. out_size may be NULL. */
const char* NTK_CALL ntk_clipboard_content_item_coerced_text_at(const ntk_clipboard_content* content, size_t index,
                                                                size_t* out_size);
/** Releases the content. Does nothing for NULL. */
void        NTK_CALL ntk_clipboard_content_free(ntk_clipboard_content* content);

/** The label of the clip, or NULL when there is none. The pointer stays valid until the description is
    freed. out_size may be NULL; it receives 0 with NULL. */
const char* NTK_CALL ntk_clipboard_description_label(const ntk_clipboard_description* description,
                                                     size_t* out_size);
/** The number of MIME types of the clip; 0 for NULL. */
size_t      NTK_CALL ntk_clipboard_description_mime_type_count(const ntk_clipboard_description* description);
/** The MIME type at index, or NULL when index is out of range. out_size may be NULL. */
const char* NTK_CALL ntk_clipboard_description_mime_type_at(const ntk_clipboard_description* description,
                                                            size_t index, size_t* out_size);
/** Nonzero when the clip is styled text; 0 for NULL. */
int32_t     NTK_CALL ntk_clipboard_description_is_styled_text(const ntk_clipboard_description* description);
/** The classification status, or -1 when the OS did not report one. */
int32_t     NTK_CALL ntk_clipboard_description_classification_status(const ntk_clipboard_description* description);
/** Releases the description. Does nothing for NULL. */
void        NTK_CALL ntk_clipboard_description_free(ntk_clipboard_description* description);

#ifdef __cplusplus
}
#endif
#endif
