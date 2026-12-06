/* The smoke of the macOS C ABI, its C part (C ABI design part 2, 12.4; plan 7).
 *
 * The app is built from the two distributed xcframeworks only: this file reads the public headers
 * through the framework, as a C user does, and calls the C functions. It has no Swift code, so it
 * also shows that the C ABI runs without the app embedding a Swift runtime. Each asynchronous
 * request counts its completions and releases, which must each come once, on the main thread.
 *
 * It reads and writes no pasteboard but a named one of its own, never the general pasteboard
 * (agent-rules/device-testing.md), and it is run in the qualified VMs only (scripts/run_mac_capi_smoke.sh).
 */
#include "Smoke.h"

#include <MacLibraryCApi/NativeToolkitC/Clipboard.h>
#include <MacLibraryCApi/NativeToolkitC/Dialog.h>
#include <MacLibraryCApi/NativeToolkitC/Notification.h>
#include <MacLibraryCApi/NativeToolkitC/Share.h>

#include <dispatch/dispatch.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#if defined(__arm64__) || defined(__aarch64__)
static const char k_arch[] = "arm64";
#elif defined(__x86_64__)
static const char k_arch[] = "x86_64";
#else
static const char k_arch[] = "unknown";
#endif

/* Text with a four-byte UTF-8 character, written and read back. */
static const char k_text[] = "ntk smoke \xF0\x9F\x99\x82 text";
static const char k_text_type[] = "public.utf8-plain-text";
/* How long the dialog stays up before it is cancelled. */
static const int64_t k_dialog_seconds = 1500 * NSEC_PER_MSEC;

/* Counted on the main thread only: a call off it ends the app first (main_thread_only). Atomic all the
   same, so that a wrong thread cannot also make the counts a data race. */
typedef struct smoke_request {
    const char* name;
    int expected_completions;
    atomic_int completions;
    atomic_int releases;
} smoke_request;

enum { CREATE, COPY, READ, REMOVE, DIALOG, LISTENER, PANEL, SHARE, REQUEST_COUNT };

static smoke_request g_requests[REQUEST_COUNT] = {
    {"clipboard create", 1, 0, 0}, {"clipboard copy", 1, 0, 0}, {"clipboard read", 1, 0, 0},
    {"clipboard remove", 1, 0, 0}, {"dialog", 1, 0, 0}, {"notification listener", 0, 0, 0},
    {"open panel", 1, 0, 0}, {"share", 1, 0, 0},
};
/* The requests a run uses: the others are not counted. */
static int g_used[REQUEST_COUNT];
static int g_failures;
static int g_finished;
static smoke_finished_fn g_finished_fn;
static char g_pasteboard_name[96];
static ntk_clipboard_scope g_scope;
static uint64_t g_dialog_id;
static char g_chosen_path[1024];

static void report(int ok, const char* step, const char* format, ...) {
    char detail[256];
    va_list arguments;
    va_start(arguments, format);
    vsnprintf(detail, sizeof detail, format, arguments);
    va_end(arguments);
    if (!ok) {
        g_failures++;
    }
    printf("SMOKE %s %s: %s\n", ok ? "PASS" : "FAIL", step, detail);
    fflush(stdout);
}

/* Every callback and release must come on the main thread. One that does not ends the app at once,
   before it touches any state the main thread uses. */
static void main_thread_only(const smoke_request* request, const char* what) {
    if (!pthread_main_np()) {
        printf("SMOKE FAIL callbacks: %s: %s off the main thread\nSMOKE RESULT FAIL\n", request->name, what);
        fflush(stdout);
        _exit(1);
    }
}

static void completed(smoke_request* request) {
    main_thread_only(request, "a completion");
    atomic_fetch_add(&request->completions, 1);
}

static void NTK_CALL released(void* user_data) {
    smoke_request* request = user_data;
    main_thread_only(request, "a release");
    atomic_fetch_add(&request->releases, 1);
}

static void verdict(void* context) {
    (void)context;
    for (int index = 0; index < REQUEST_COUNT; index++) {
        if (!g_used[index]) {
            continue;
        }
        smoke_request* request = &g_requests[index];
        int completions = atomic_load(&request->completions);
        int releases = atomic_load(&request->releases);
        report(completions == request->expected_completions && releases == 1, "callbacks",
               "%s: %d completions, %d releases, all on the main thread", request->name, completions, releases);
    }
    g_finished_fn(g_failures);
}

static void finish(void) {
    if (g_finished) {
        return;
    }
    g_finished = 1;
    /* Releases may come right after the completion that ended the last step. */
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW, 500 * NSEC_PER_MSEC), dispatch_get_main_queue(), NULL, verdict);
}

static void watchdog(void* context) {
    if (!g_finished) {
        report(0, "timeout", "the steps did not end within %ld seconds", (long)(intptr_t)context);
        finish();
    }
}

static void start_watchdog(long seconds) {
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW, seconds * (int64_t)NSEC_PER_SEC), dispatch_get_main_queue(),
                     (void*)(intptr_t)seconds, watchdog);
}

/* --- version and notification -------------------------------------------------------------------- */

int smoke_load_only(void) {
    uint32_t version = ntk_version();
    printf("SMOKE LOAD arch=%s version=0x%06x header=0x%06x\n", k_arch, version, (unsigned)NTK_VERSION);
    fflush(stdout);
    return version == NTK_VERSION ? 0 : 1;
}

static void NTK_CALL interaction(void* user_data, ntk_notification_interaction* event) {
    completed(user_data);
    ntk_notification_interaction_free(event);
}

static void check_version_and_install(int32_t install_result) {
    uint32_t version = ntk_version();
    printf("SMOKE INFO arch=%s\n", k_arch);
    report(version == NTK_VERSION, "version", "ntk_version() is 0x%06x, the header says 0x%06x", version, NTK_VERSION);
    report(install_result == NTK_NOTIFICATION_ERROR_NONE, "notification install", "returned %d at launch", (int)install_result);
    /* A listener is NOT_INITIALIZED until the delegate is installed: this shows the install took. */
    g_used[LISTENER] = 1;
    ntk_notification_listener* listener = NULL;
    ntk_notification_error error = ntk_notification_add_interaction_listener(interaction, &g_requests[LISTENER], released,
                                                                             &listener);
    report(error == NTK_NOTIFICATION_ERROR_NONE && listener != NULL, "notification listener", "returned %d", (int)error);
    ntk_notification_listener_remove(listener);
}

/* --- dialog ------------------------------------------------------------------------------------ */

static void NTK_CALL dialog_done(void* user_data, uint64_t request_id, ntk_dialog_error error, uint32_t system_code,
                                 ntk_dialog_result* result) {
    completed(user_data);
    report(error == NTK_DIALOG_ERROR_CANCELED && result == NULL && request_id == g_dialog_id, "dialog",
           "completion %d for request %llu (system code %u)", (int)error, (unsigned long long)request_id, system_code);
    ntk_dialog_result_free(result);
    finish();
}

static void cancel_dialog(void* context) {
    (void)context;
    ntk_dialog_error error = ntk_dialog_cancel(g_dialog_id);
    report(error == NTK_DIALOG_ERROR_NONE, "dialog cancel", "returned %d", (int)error);
}

static void show_dialog(void) {
    g_used[DIALOG] = 1;
    ntk_dialog_alert_button button;
    memset(&button, 0, sizeof button);
    button.struct_size = sizeof button;
    button.title = "OK";
    button.is_default = 1;
    ntk_dialog_alert_request request;
    memset(&request, 0, sizeof request);
    request.struct_size = sizeof request;
    request.title = "MacLibraryCApiSmoke";
    request.message = "Shown from C; the smoke cancels it.";
    request.style = NTK_DIALOG_STYLE_INFORMATIONAL;
    request.buttons = &button;
    request.button_count = 1;
    ntk_dialog_error error = ntk_dialog_show_alert_async(&request, NULL, dialog_done, &g_requests[DIALOG], released,
                                                         &g_dialog_id);
    report(error == NTK_DIALOG_ERROR_NONE && g_dialog_id != 0, "dialog show", "returned %d, request %llu", (int)error,
           (unsigned long long)g_dialog_id);
    if (error != NTK_DIALOG_ERROR_NONE) {
        finish();
        return;
    }
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW, k_dialog_seconds), dispatch_get_main_queue(), NULL, cancel_dialog);
}

/* --- clipboard --------------------------------------------------------------------------------- */

static void NTK_CALL removed(void* user_data, ntk_clipboard_error error, uint32_t system_code) {
    completed(user_data);
    report(error == NTK_CLIPBOARD_ERROR_NONE, "clipboard remove", "completion %d (system code %u)", (int)error, system_code);
    show_dialog();
}

static void remove_pasteboard(void) {
    g_used[REMOVE] = 1;
    ntk_clipboard_error error = ntk_clipboard_remove_pasteboard_async(&g_scope, removed, &g_requests[REMOVE], released);
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        report(0, "clipboard remove", "returned %d", (int)error);
        show_dialog();
    }
}

static void NTK_CALL read_done(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                               ntk_clipboard_read_result* result) {
    completed(user_data);
    size_t size = 0;
    size_t items = result != NULL ? ntk_clipboard_read_result_item_count(result) : 0;
    const uint8_t* data = result != NULL && items > 0 ? ntk_clipboard_read_result_data(result, 0, k_text_type, &size) : NULL;
    int same = data != NULL && size == strlen(k_text) && memcmp(data, k_text, size) == 0;
    report(error == NTK_CLIPBOARD_ERROR_NONE && result != NULL && items == 1 && same, "clipboard read",
           "completion %d (system code %u), %zu items, %s", (int)error, system_code, items,
           same ? "the text written" : "not the text written");
    ntk_clipboard_read_result_free(result);
    remove_pasteboard();
}

static void NTK_CALL copied(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count) {
    completed(user_data);
    report(error == NTK_CLIPBOARD_ERROR_NONE, "clipboard copy", "completion %d (system code %u), change count %lld",
           (int)error, system_code, (long long)change_count);
    g_used[READ] = 1;
    ntk_clipboard_error started = ntk_clipboard_read_async(&g_scope, read_done, &g_requests[READ], released);
    if (started != NTK_CLIPBOARD_ERROR_NONE) {
        report(0, "clipboard read", "returned %d", (int)started);
        remove_pasteboard();
    }
}

static void NTK_CALL created(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_clipboard_scope_kind kind,
                             ntk_string* name) {
    completed(user_data);
    const char* given = ntk_string_data(name);
    report(error == NTK_CLIPBOARD_ERROR_NONE && kind == NTK_CLIPBOARD_SCOPE_NAMED && given != NULL &&
               strcmp(given, g_pasteboard_name) == 0,
           "clipboard create", "completion %d (system code %u), kind %d", (int)error, system_code, (int)kind);
    ntk_string_free(name);
    ntk_clipboard_representation representation;
    memset(&representation, 0, sizeof representation);
    representation.struct_size = sizeof representation;
    representation.type = k_text_type;
    representation.data = (const uint8_t*)k_text;
    representation.size = strlen(k_text);
    ntk_clipboard_item item;
    memset(&item, 0, sizeof item);
    item.struct_size = sizeof item;
    item.representations = &representation;
    item.representation_count = 1;
    ntk_clipboard_write_content content;
    memset(&content, 0, sizeof content);
    content.struct_size = sizeof content;
    content.items = &item;
    content.item_count = 1;
    g_used[COPY] = 1;
    ntk_clipboard_error started = ntk_clipboard_copy_async(&content, NULL, &g_scope, copied, &g_requests[COPY], released);
    if (started != NTK_CLIPBOARD_ERROR_NONE) {
        report(0, "clipboard copy", "returned %d", (int)started);
        remove_pasteboard();
    }
}

static void start_clipboard(void) {
    /* A named pasteboard of its own: the smoke never reads or writes the general one. */
    snprintf(g_pasteboard_name, sizeof g_pasteboard_name, "com.jonghyunkim.nativetoolkit.MacLibraryCApiSmoke.%d", (int)getpid());
    memset(&g_scope, 0, sizeof g_scope);
    g_scope.struct_size = sizeof g_scope;
    g_scope.kind = NTK_CLIPBOARD_SCOPE_NAMED;
    g_scope.name = g_pasteboard_name;
    ntk_clipboard_create_request request;
    memset(&request, 0, sizeof request);
    request.struct_size = sizeof request;
    request.kind = NTK_CLIPBOARD_SCOPE_NAMED;
    request.name = g_pasteboard_name;
    g_used[CREATE] = 1;
    ntk_clipboard_error error = ntk_clipboard_create_pasteboard_async(&request, created, &g_requests[CREATE], released);
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        report(0, "clipboard create", "returned %d", (int)error);
        show_dialog();
    }
}

void smoke_run(int32_t install_result, smoke_finished_fn finished) {
    g_finished_fn = finished;
    start_watchdog(60);
    check_version_and_install(install_result);
    start_clipboard();
}

/* --- the sandbox step: a path from the open panel, read later and shared ------------------------- */

static void NTK_CALL shared(void* user_data, ntk_share_error error, uint32_t system_code, ntk_share_result* result) {
    completed(user_data);
    size_t size = 0;
    const char* service = result != NULL ? ntk_share_result_service_name(result, &size) : NULL;
    /* Closing the picker without a service is a completed share request with completed = 0. */
    report(error == NTK_SHARE_ERROR_NONE && result != NULL, "share", "completion %d (system code %u), completed %d, service %s",
           (int)error, system_code, result != NULL ? ntk_share_result_completed(result) : -1,
           service != NULL ? "named" : "none");
    ntk_share_result_free(result);
    finish();
}

static void read_later_and_share(void* context) {
    (void)context;
    /* The path is read after the completion returned: the access the panel gave a sandboxed app lasts. */
    FILE* file = fopen(g_chosen_path, "rb");
    char buffer[64];
    size_t count = file != NULL ? fread(buffer, 1, sizeof buffer, file) : 0;
    int readable = file != NULL && !ferror(file);
    if (file != NULL) {
        fclose(file);
    }
    report(readable, "panel path read later", "%s, %zu bytes read", readable ? "readable" : "not readable", count);
    ntk_share_item item;
    memset(&item, 0, sizeof item);
    item.struct_size = sizeof item;
    item.kind = NTK_SHARE_ITEM_FILE;
    item.value = g_chosen_path;
    ntk_share_request request;
    memset(&request, 0, sizeof request);
    request.struct_size = sizeof request;
    request.items = &item;
    request.item_count = 1;
    g_used[SHARE] = 1;
    ntk_share_error error = ntk_share_content_async(&request, shared, &g_requests[SHARE], released);
    report(error == NTK_SHARE_ERROR_NONE, "share start", "returned %d; close the picker without choosing a service", (int)error);
    if (error != NTK_SHARE_ERROR_NONE) {
        finish();
    }
}

static void NTK_CALL panel_done(void* user_data, uint64_t request_id, ntk_dialog_error error, uint32_t system_code,
                                ntk_dialog_result* result) {
    (void)request_id;
    completed(user_data);
    size_t size = 0;
    size_t count = result != NULL ? ntk_dialog_result_path_count(result) : 0;
    const char* path = count == 1 ? ntk_dialog_result_path_at(result, 0, &size) : NULL;
    int ok = error == NTK_DIALOG_ERROR_NONE && path != NULL && size < sizeof g_chosen_path;
    /* The path itself is not printed: it may name the VM user's folders. */
    report(ok, "open panel", "completion %d (system code %u), %zu paths", (int)error, system_code, count);
    if (ok) {
        memcpy(g_chosen_path, path, size);
        g_chosen_path[size] = '\0';
    }
    ntk_dialog_result_free(result);
    if (!ok) {
        finish();
        return;
    }
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC), dispatch_get_main_queue(), NULL, read_later_and_share);
}

void smoke_run_panel_share(int32_t install_result, smoke_finished_fn finished) {
    g_finished_fn = finished;
    start_watchdog(300);
    check_version_and_install(install_result);
    ntk_dialog_open_panel_request request;
    memset(&request, 0, sizeof request);
    request.struct_size = sizeof request;
    request.title = "MacLibraryCApiSmoke: choose a file";
    request.choose = NTK_DIALOG_CHOOSE_FILES;
    g_used[PANEL] = 1;
    uint64_t id = 0;
    ntk_dialog_error error = ntk_dialog_show_open_panel_async(&request, panel_done, &g_requests[PANEL], released, &id);
    report(error == NTK_DIALOG_ERROR_NONE, "open panel show", "returned %d; choose one file", (int)error);
    if (error != NTK_DIALOG_ERROR_NONE) {
        finish();
    }
}
