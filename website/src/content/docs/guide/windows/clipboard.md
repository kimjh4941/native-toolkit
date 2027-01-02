---
title: "Clipboard Feature (Windows)"
sidebar:
  label: "Clipboard Feature"
  order: 10
---

The Win32 clipboard and the WinRT clipboard history, on Windows 11 or later. The Windows library offers them through two public APIs over one implementation, and the sample app uses the C++ API.

| API | Names | Header | NuGet package |
|---|---|---|---|
| C++ API | `NativeToolkit::Clipboard` | `<NativeToolkit/Clipboard.h>` | `NativeToolkit` |
| C ABI | `ntk_clipboard_*` | `<NativeToolkitC/Clipboard.h>` | `NativeToolkit.CApi` |

- Scope: copy and paste for text, HTML, files, images and custom formats; multi-format writes; content inspection; change monitoring; delayed rendering; and clipboard history.

The screenshot in this section comes from `WindowsLibraryExample`, whose Clipboard screen groups the operations in the same order as the sections below.

<p align="center">
    <img src="/images/windows/clipboard/Example_WindowsClipboardManager.webp" alt="Example_WindowsClipboardManager" width="800" />
</p>

<!-- id: setup -->
## Setup

```cpp
#include <NativeToolkit/Clipboard.h>

namespace Clipboard = NativeToolkit::Clipboard;
```

<!-- id: the-owner-sta-thread -->
### The owner STA thread

The thread that calls `Clipboard::Session::Create` owns the session, and it has two obligations:

1. It must run a message pump for the lifetime of the session. This cannot be checked at run time, so it is a caller contract rather than a reported error.
2. It must already be a single-threaded apartment (`CoInitializeEx` with `COINIT_APARTMENTTHREADED`, or `winrt::init_apartment(winrt::apartment_type::single_threaded)`). This **is** checked: an MTA or uninitialised thread gets `ErrorCode::WrongApartment` and no session is created.

The toolkit never initialises or uninitialises the apartment; it belongs to the host.

There is one clipboard per process, so a second `Create` fails: `ErrorCode::NotSupported` from the owning thread, `ErrorCode::WrongThread` from any other.

Operations that touch process-wide state are limited to the owner thread and return `ErrorCode::WrongThread` elsewhere: `SetHistoryHandlers`, `Close`, `ReserveDeferred` and `RecoverDeferredState`. Every handler is delivered on the owner thread.

Inside a handler, do not destroy the session and do not call `Close` or `SetHistoryHandlers` on it. Do not capture the session in a handler you give it either - that is a cycle.

<!-- id: synchronous-and-asynchronous-operations -->
### Synchronous and asynchronous operations

| Shape | Result | Used by |
|---|---|---|
| Synchronous | `Clipboard::Result<T>`, before returning | Every copy, paste and inspection operation |
| Asynchronous request | `Clipboard::Result<RequestId>`; the handler runs exactly once | The five clipboard history operations |

An accepted request returns its `RequestId` and its handler runs exactly once, on the owner thread. A rejected request returns a failure and never runs the handler.

The values are typed: reads hand back a `std::wstring` or a `std::vector<std::byte>`, so there is no sizing call and no buffer to manage.

<!-- id: setup-write-options -->
### Write options

Every copy operation takes `Clipboard::WriteOptions`, which controls how Windows may propagate the content. Both fields default to allowed.

| Field | Effect |
|---|---|
| (none set) | No restriction |
| `excludeFromHistory` | Keeps the entry out of the clipboard history (Win+V) |
| `excludeFromRoaming` | Keeps the entry from syncing to other devices |
| both | What the C ABI calls SENSITIVE |

These affect history and roaming only. Content written with any of them is still pasted normally with Ctrl+V. Placing the markers is not best effort: a failure rolls the whole write back.

<!-- id: init-lifecycle -->
## Init / Lifecycle

<!-- id: create-the-session -->
### Create the session

```cpp
#include <optional>

// Move only, and it outlives the screen that created it.
std::optional<Clipboard::Session> g_session;

void OnClipboardChanged()
{
    // Someone other than this session wrote to the clipboard.
    // Delivered on the owner thread, never inside the call that caused it.
}

Clipboard::SessionOptions options;
// Leaving this empty skips registering the listener.
options.onClipboardChanged = &OnClipboardChanged;

auto created = Clipboard::Session::Create(options);
if (created.has_value())
{
    g_session.emplace(std::move(created).value());
}
else
{
    // WrongApartment: the calling thread is not an initialised STA.
    const Clipboard::ErrorCode code = created.error().code;
}
```

<!-- id: history-event-handlers -->
### History event handlers

Owner thread only. A default-constructed `HistoryHandlers` unregisters everything. `onHistoryChanged` fires when an item is added, not when one is removed or the history is cleared.

```cpp
Clipboard::HistoryHandlers handlers;
handlers.onHistoryChanged = &OnHistoryChanged;                  // void()
handlers.onHistoryEnabledChanged = &OnHistoryEnabledChanged;    // void(bool)
handlers.onRoamingEnabledChanged = &OnRoamingEnabledChanged;    // void(bool)

const auto result = g_session->SetHistoryHandlers(std::move(handlers));
// On failure the previous handlers stay in place.
```

<!-- id: close -->
### Close

Owner thread only. Closing is the caller's job: `Close` reports why it could not finish, and a caller that gets a failure is expected to try again. Every failure except `WrongThread` leaves the session open and can clear on a later attempt, so call `Close` from the owner's message loop (for example once per frame) until it succeeds.

Requests still in flight are cancelled, and their completions arrive inside `Close`. The work a cancelled history request had started does not stop with it: `Close` is `Busy` until that WinRT work has finished, and the work finishes only while the owner thread handles its messages. A retry loop that does not handle messages stays `Busy`.

```cpp
const auto closed = g_session->Close();
if (closed.has_value())
{
    g_session.reset();
}
else
{
    // Not closed yet: Busy (a history request's WinRT work, or another thread's
    // read or write, still in flight), Canceled, PartialState or
    // MonitorRegisterFailed. Keep handling messages and call Close again.
}
```

Destroying a session that was never closed successfully **abandons** it: its window, its listeners and its pending requests stay in place until the process exits, and `Create` keeps failing from then on with no way back.

<!-- id: canclose -->
### CanClose

Answers, between two `Close` attempts, whether a close that is under way has nothing left to wait for. An open session that has not started closing answers false, and a closed one true, so it is no test for whether to call `Close` the first time.

```cpp
const bool canClose = !g_session.has_value() || g_session->CanClose();
```

<!-- id: copy -->
## Copy

<!-- id: copy-plain-text -->
### Copy Plain Text

```cpp
const auto result = g_session->CopyText(L"Hello from native-toolkit", Clipboard::WriteOptions{});
```

<!-- id: copy-plain-text-empty -->
### Copy Plain Text (Empty)

An empty string is a valid payload, not an error.

```cpp
const auto result = g_session->CopyText(L"", Clipboard::WriteOptions{});
```

<!-- id: copy-html -->
### Copy HTML

The CF_HTML header is built inside the library. The second argument is the plain-text alternative written alongside it.

```cpp
const auto result = g_session->CopyHtml(
    L"<b>Hello</b> from native-toolkit",   // the HTML fragment
    L"Hello from native-toolkit",          // the plain text alternative
    Clipboard::WriteOptions{});
```

<!-- id: copy-files -->
### Copy Files

Every path is a full path, and the list must not be empty.

```cpp
const std::vector<std::wstring> paths{ firstFilePath, secondFilePath };
const auto result = g_session->CopyFiles(paths, Clipboard::WriteOptions{});
```

<!-- id: copy-image -->
### Copy Image

The bytes are a packed DIB (a `BITMAPINFOHEADER`, its colour table if any, and the pixels). The library checks the header.

```cpp
const std::vector<std::byte> dib = BuildSampleDib();  // 8x8, 32bpp, BI_RGB
const auto result = g_session->CopyDib(dib, Clipboard::WriteOptions{});
```

<!-- id: copy-custom-format -->
### Copy Custom Format

The name is registered with Windows if it is not a standard one.

```cpp
const std::vector<std::byte> blob = ToBytes("native-toolkit-sample-payload");
const auto result = g_session->CopyCustom(L"NativeToolkitSample", blob, Clipboard::WriteOptions{});
```

<!-- id: copy-multiple-formats -->
### Copy Multiple Formats

One clipboard write that places several formats at once. An item is text, HTML or bytes - never half of each - and the placement order is part of what receiving applications see, so the richest format goes first.

```cpp
const std::vector<Clipboard::FormatPayload> items{
    Clipboard::HtmlPayload{ L"HTML Format", L"<b>Hello</b> from native-toolkit" },
    Clipboard::TextPayload{ L"CF_UNICODETEXT", L"Hello from native-toolkit" },
    Clipboard::BytesPayload{ L"CF_DIB", BuildSampleDib() },
};
const auto result = g_session->CopyMultiple(items, Clipboard::WriteOptions{});
```

A duplicate format name, or an item whose payload does not suit its format, is `ErrorCode::InvalidParameter` and nothing is written.

<!-- id: write-options -->
## Write Options

```cpp
// Both exclusions at once: what the C ABI calls SENSITIVE.
const Clipboard::WriteOptions sensitive{ true, true };
const auto result = g_session->CopyText(L"Sensitive sample value", sensitive);

// One at a time.
const Clipboard::WriteOptions excludeHistory{ true, false };
const Clipboard::WriteOptions excludeRoaming{ false, true };
```

<!-- id: paste -->
## Paste

<!-- id: paste-plain-text -->
### Paste Plain Text

```cpp
const auto text = g_session->PasteText();
if (text.has_value())
{
    const std::wstring& value = text.value();
}
else if (text.error().code == Clipboard::ErrorCode::FormatUnavailable)
{
    // There is no text on the clipboard.
}
```

<!-- id: paste-html -->
### Paste HTML

Returns the fragment, with the CF_HTML header removed.

```cpp
const auto html = g_session->PasteHtml();
```

<!-- id: paste-files -->
### Paste Files

```cpp
const auto files = g_session->PasteFiles();
if (files.has_value())
{
    for (const std::wstring& path : files.value())
    {
        // One dropped file.
    }
}
```

<!-- id: paste-image -->
### Paste Image

Hands back the packed DIB as it sits on the clipboard.

```cpp
const auto pasted = g_session->PasteDib();
if (pasted.has_value())
{
    const std::vector<std::byte>& dib = pasted.value();
}
```

<!-- id: paste-custom-format -->
### Paste Custom Format

```cpp
const auto pasted = g_session->PasteCustom(L"NativeToolkitSample");
```

<!-- id: inspect-clear -->
## Inspect / Clear

<!-- id: has-format -->
### Has Format

```cpp
const auto present = g_session->HasFormat(L"CF_UNICODETEXT");
const bool yes = present.has_value() && present.value();
```

<!-- id: get-clipboard-formats -->
### Get Clipboard Formats

Every format currently on the clipboard, by name.

```cpp
const auto formats = g_session->GetFormats();
```

<!-- id: get-preferred-format -->
### Get Preferred Format

The format Windows would hand over first. An empty string means there is no candidate.

```cpp
const auto name = g_session->GetPreferredFormat();
```

<!-- id: clear-clipboard -->
### Clear Clipboard

```cpp
const auto result = g_session->Clear();
```

<!-- id: deferred-rendering -->
## Deferred Rendering

The session offers formats without producing their bytes, and the provider is asked for them only when an application pastes.

<!-- id: reserve-deferred-formats -->
### Reserve Deferred Formats

Owner thread only. The provider runs on the owner thread, inside the message that collects the data, which sets three hard limits: it must not call any clipboard operation, it must not block, and it must not capture the session.

```cpp
Clipboard::Result<std::vector<std::byte>> RenderDeferredFormat(std::wstring_view formatName)
{
    const auto it = g_deferredPayloads.find(std::wstring(formatName));
    if (it == g_deferredPayloads.end())
    {
        return NativeToolkit::Unexpected{ Clipboard::Error{ Clipboard::ErrorCode::FormatUnavailable } };
    }
    return it->second;   // the bytes, decided when the formats were offered
}

const std::vector<std::wstring> formats{ L"HTML Format", L"CF_UNICODETEXT" };
const auto result = g_session->ReserveDeferred(formats, &RenderDeferredFormat);
```

Returning a failure, or throwing, renders that format as nothing: by then the asking application is mid-paste and there is no one left to report to. Both are logged.

<!-- id: recover-deferred-state -->
### Recover Deferred State

Owner thread only. Clears a half-placed reservation after `ErrorCode::PartialState`.

```cpp
const auto result = g_session->RecoverDeferredState();
```

<!-- id: history -->
## History

The five history operations are asynchronous: each returns a `RequestId` and calls its handler exactly once, on the owner thread. `ErrorCode::HistoryDisabled` means the user has the history turned off in Windows Settings.

<!-- id: get-history-availability -->
### Get History Availability

```cpp
const auto accepted = g_session->GetHistoryAvailability(
    [](Clipboard::RequestId id, Clipboard::Result<Clipboard::HistoryAvailability> result)
    {
        if (result.has_value())
        {
            const bool historyEnabled = result.value().historyEnabled;
            const bool roamingEnabled = result.value().roamingEnabled;
        }
    });
```

<!-- id: get-clipboard-history -->
### Get Clipboard History

```cpp
const auto accepted = g_session->GetHistory(
    [](Clipboard::RequestId id, Clipboard::Result<std::vector<Clipboard::HistoryItem>> result)
    {
        if (!result.has_value()) return;
        for (const Clipboard::HistoryItem& item : result.value())
        {
            const std::wstring& id = item.id;                  // for restore / delete
            const std::optional<std::wstring>& text = item.text;  // absent for a non-text item
            const std::vector<std::wstring>& types = item.contentTypes;
            const int64_t ticks = item.timestampTicks;
        }
    });
```

<!-- id: restore-history-item -->
### Restore History Item

Puts the item back on the clipboard. The id comes from `GetHistory`.

A successful completion means the shell accepted the request, not that the clipboard now holds that item. Windows reports success and leaves the clipboard untouched when the content it would replace was written with `excludeFromHistory` (which `sensitive` includes), and gives no status for having declined. Read the clipboard back, or compare `GetClipboardSequenceNumber` across the call, when it has to be certain.

```cpp
const auto accepted = g_session->RestoreHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

<!-- id: delete-history-item -->
### Delete History Item

`ErrorCode::ItemDeleted` means the item is already gone.

```cpp
const auto accepted = g_session->DeleteHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

<!-- id: clear-unpinned-history -->
### Clear Unpinned History

Removes everything the user has not pinned.

```cpp
const auto accepted = g_session->ClearUnpinnedHistory(
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

<!-- id: cancel-request -->
### Cancel Request

Cancels a request that has not completed. Its handler still runs, once, with `ErrorCode::Canceled`.

```cpp
if (accepted.has_value())
{
    const auto result = g_session->CancelRequest(accepted.value());
}
```

<!-- id: error-handling -->
## Error Handling

Synchronous operations report through the returned `Result`; asynchronous requests report through the `Result` their handler receives. `Clipboard::Error` carries the case and the raw `systemCode`, which is 0 when the library has no value from Windows.

```cpp
const auto result = g_session->CopyText(text, Clipboard::WriteOptions{});
if (!result.has_value())
{
    const Clipboard::ErrorCode code = result.error().code;
    const uint32_t systemCode = result.error().systemCode;
}
```

`Clipboard::ErrorCode` (`NativeToolkit::ClipboardError`). The same numbers are the C ABI's `NTK_CLIPBOARD_ERROR_*`.

| Code | Name | When |
|---|---|---|
| 0 | `None` | Success |
| 1 | `InvalidParameter` | A malformed argument, an empty file list, a duplicate or mismatched multi-format entry, `CF_BITMAP` |
| 2 | `NotInitialized` | Used before `Create`, or after `Close` |
| 3 | `Busy` | The clipboard could not be opened, or `Close` still has work in flight (a history request's WinRT work, or another thread's read or write) |
| 4 | `Empty` | The format is present but carries no data |
| 5 | `FormatUnavailable` | The requested format is not on the clipboard |
| 6 | `InvalidData` | The data failed structural validation, such as a malformed DIB |
| 7 | `BufferTooSmall` | Reserved: never returned. The 1.x C ABI's caller buffer was too small |
| 8 | `OutOfMemory` | An allocation failed |
| 9 | `AccessDenied` | The system refused the operation |
| 10 | `HistoryDisabled` | Clipboard history is turned off in Windows Settings |
| 11 | `ItemDeleted` | The history item no longer exists |
| 12 | `MonitorRegisterFailed` | A listener or event token could not be registered or revoked |
| 13 | `PartialState` | A placement failed and the rollback failed too; call `RecoverDeferredState` |
| 14 | `WrongThread` | An owner-thread-only operation was called from another thread |
| 15 | `Canceled` | Cancelled, or drained by `Close` |
| 16 | `NotSupported` | No Windows equivalent, or a second session |
| 17 | `NotForeground` | This process is not in the foreground; reported through the handler |
| 18 | `WrongApartment` | The calling thread is not an STA |
| 19 | `Unknown` | Anything else |

<!-- id: c-abi -->
## C ABI

- The same clipboard for C, and for any language that can call a C DLL.
- The session is a handle: `ntk_clipboard_session_create` on an STA thread that pumps messages, then `ntk_clipboard_session_close` from that same thread and `ntk_clipboard_session_free`.
- `ntk_clipboard_reserve_deferred` takes `user_data` and a `release` callback, and `release` is called exactly once whatever the call returned - that is where a binding frees what it allocated. The session options and the history handlers carry `user_data` only; they last as long as the session.
- Reads hand back handles: `ntk_string`, `ntk_bytes` and `ntk_string_list`, each freed with its own `_free`. A pointer read from a handle stays valid until that handle is freed.
- The write flags are `NTK_CLIPBOARD_WRITE_DEFAULT`, `_EXCLUDE_HISTORY`, `_EXCLUDE_ROAMING` and `_SENSITIVE` (both exclusions).

<!-- id: the-session-its-listeners-and-closing -->
### The session, its listeners and closing

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_clipboard_changed(void* user_data)
{
    /* On the owner thread, and never inside the call that caused it.
       Changes this session made itself are not reported. */
    (void)user_data;
}

static void NTK_CALL on_history_changed(void* user_data)         { (void)user_data; }
static void NTK_CALL on_history_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }
static void NTK_CALL on_roaming_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }

/* The calling thread must already be an STA and must pump messages. */
ntk_clipboard_session_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.on_clipboard_changed = &on_clipboard_changed;   /* NULL: no listener */
options.user_data = NULL;

ntk_clipboard_session* session = NULL;
ntk_clipboard_error error = ntk_clipboard_session_create(&options, &session);
if (error != NTK_CLIPBOARD_ERROR_NONE) {
    return;   /* WRONG_APARTMENT when the thread is not an STA */
}

/* History events. Owner thread only; a zeroed struct unregisters all three. */
ntk_clipboard_history_handlers handlers;
memset(&handlers, 0, sizeof(handlers));
handlers.struct_size = (uint32_t)sizeof(handlers);
handlers.on_history_changed = &on_history_changed;
handlers.on_history_enabled_changed = &on_history_enabled;
handlers.on_roaming_enabled_changed = &on_roaming_enabled;
handlers.user_data = NULL;
error = ntk_clipboard_set_history_handlers(session, &handlers);

/* Closing is the caller's job and can fail. Call close from the owner's
   message loop (for example once per frame) until it succeeds: every
   failure but WRONG_THREAD leaves the session open and can clear later. */
error = ntk_clipboard_session_close(session);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_session_free(session);
    session = NULL;
} else if (error != NTK_CLIPBOARD_ERROR_WRONG_THREAD) {
    /* Not closed yet (BUSY while a history request's WinRT work or another
       thread's read or write is in flight). Handle messages, then call close
       again; can_close says whether anything is left to wait for. */
    int32_t nothing_left = ntk_clipboard_session_can_close(session);
    (void)nothing_left;
}
```

<!-- id: writing -->
### Writing

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* Text. An empty string is a valid payload. */
ntk_clipboard_error error =
    ntk_clipboard_copy_text(session, "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* Sensitive: kept out of the history and off other devices. */
error = ntk_clipboard_copy_text(session, "Sensitive sample value", NTK_CLIPBOARD_WRITE_SENSITIVE);

/* HTML. The CF_HTML header is built inside the library; the second string is
   the plain text alternative written alongside it. */
error = ntk_clipboard_copy_html(session, "<b>Hello</b> from native-toolkit",
                                "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* Files. Every path is a full path and the list must not be empty. */
const char* paths[2];
paths[0] = "C:\\temp\\native-toolkit-1.txt";
paths[1] = "C:\\temp\\native-toolkit-2.txt";
error = ntk_clipboard_copy_files(session, paths, 2, NTK_CLIPBOARD_WRITE_DEFAULT);

/* An image, as a packed DIB. The header is checked. */
error = ntk_clipboard_copy_dib(session, dib_bytes, dib_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* A custom format. The name is registered with Windows if it is not standard. */
error = ntk_clipboard_copy_custom(session, "NativeToolkitSample",
                                  payload_bytes, payload_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* Several formats in one write. Build the list, then copy it: the richest
   format goes first, because the order is what receiving programs see. */
ntk_clipboard_items* items = NULL;
if (ntk_clipboard_items_create(&items) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_items_add_html(items, "HTML Format", "<b>Hello</b> from native-toolkit");
    ntk_clipboard_items_add_text(items, "CF_UNICODETEXT", "Hello from native-toolkit");
    ntk_clipboard_items_add_bytes(items, "CF_DIB", dib_bytes, dib_size);
    error = ntk_clipboard_copy_multiple(session, items, NTK_CLIPBOARD_WRITE_DEFAULT);
    ntk_clipboard_items_free(items);
}

/* Empty the clipboard. */
error = ntk_clipboard_clear(session);
```

<!-- id: reading-and-inspecting -->
### Reading and inspecting

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* Text and HTML come back as ntk_string. */
ntk_string* text = NULL;
ntk_clipboard_error error = ntk_clipboard_paste_text(session, &text);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    const char* utf8 = ntk_string_data(text);   /* valid until ntk_string_free */
    size_t size = ntk_string_size(text);
    (void)utf8; (void)size;
    ntk_string_free(text);
} else if (error == NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE) {
    /* There is no text on the clipboard. */
}

ntk_string* html = NULL;
if (ntk_clipboard_paste_html(session, &html) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_free(html);   /* the fragment, with the CF_HTML header removed */
}

/* Files come back as a list. */
ntk_string_list* files = NULL;
if (ntk_clipboard_paste_files(session, &files) == NTK_CLIPBOARD_ERROR_NONE) {
    size_t count = ntk_string_list_count(files);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* path = ntk_string_list_at(files, i, NULL);
        (void)path;
    }
    ntk_string_list_free(files);
}

/* Images and custom formats come back as bytes. */
ntk_bytes* dib = NULL;
if (ntk_clipboard_paste_dib(session, &dib) == NTK_CLIPBOARD_ERROR_NONE) {
    const uint8_t* data = ntk_bytes_data(dib);
    size_t size = ntk_bytes_size(dib);
    (void)data; (void)size;
    ntk_bytes_free(dib);
}

ntk_bytes* custom = NULL;
if (ntk_clipboard_paste_custom(session, "NativeToolkitSample", &custom) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_bytes_free(custom);
}

/* What is on the clipboard: one format, every format, the preferred one. */
int32_t present = 0;
error = ntk_clipboard_has_format(session, "CF_UNICODETEXT", &present);

ntk_string_list* formats = NULL;
if (ntk_clipboard_get_formats(session, &formats) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_list_free(formats);
}

ntk_string* preferred = NULL;
if (ntk_clipboard_get_preferred_format(session, &preferred) == NTK_CLIPBOARD_ERROR_NONE) {
    /* An empty string means there is no candidate. */
    ntk_string_free(preferred);
}
```

<!-- id: c-abi-deferred-rendering -->
### Deferred rendering

Owner thread only. The provider runs on the owner thread, inside the message that collects the data: it must not call any clipboard function, must not block, and hands the bytes over with at most one `ntk_clipboard_render_target_set`.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static ntk_clipboard_error NTK_CALL render(void* user_data, const char* format_name,
                                           ntk_clipboard_render_target* target)
{
    const uint8_t* bytes = NULL;
    size_t size = 0;
    if (!lookup_payload(user_data, format_name, &bytes, &size)) {
        return NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE;   /* renders nothing */
    }
    return ntk_clipboard_render_target_set(target, bytes, size);
}

static void NTK_CALL release_payloads(void* user_data)
{
    /* Called exactly once: when the reservation ends (a later reservation, a
       write, a clear, another program emptying the clipboard, recovery, a
       successful close or free), and before the call returns when it failed. */
    (void)user_data;
}

const char* formats[2];
formats[0] = "HTML Format";
formats[1] = "CF_UNICODETEXT";

ntk_clipboard_error error =
    ntk_clipboard_reserve_deferred(session, formats, 2, &render, payloads, &release_payloads);

/* After PARTIAL_STATE, clear what the failed reservation left behind. */
if (error == NTK_CLIPBOARD_ERROR_PARTIAL_STATE) {
    error = ntk_clipboard_recover_deferred_state(session);
}
```

<!-- id: clipboard-history -->
### Clipboard history

Each of the five is asynchronous: the call reports whether the request was accepted, and the completion comes later on the owner thread, exactly once, never inside the call that started it. `NTK_CLIPBOARD_ERROR_HISTORY_DISABLED` means the user has the history turned off.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_availability(void* user_data, uint32_t request_id,
                                     ntk_clipboard_error error, uint32_t system_code,
                                     int32_t history_enabled, int32_t roaming_enabled)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        (void)history_enabled; (void)roaming_enabled;
    }
}

static void NTK_CALL on_history(void* user_data, uint32_t request_id,
                                ntk_clipboard_error error, uint32_t system_code,
                                const ntk_clipboard_history* history)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;   /* history is NULL on failure */
    }
    /* Valid during this call only. */
    size_t count = ntk_clipboard_history_count(history);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* id = ntk_clipboard_history_item_id(history, i, NULL);
        const char* text = ntk_clipboard_history_item_text(history, i, NULL);  /* NULL when it carries none */
        int64_t when = ntk_clipboard_history_item_timestamp_unix_ms(history, i);
        size_t types = ntk_clipboard_history_item_content_type_count(history, i);
        size_t t;
        for (t = 0; t < types; ++t) {
            const char* type = ntk_clipboard_history_item_content_type_at(history, i, t, NULL);
            (void)type;
        }
        (void)id; (void)text; (void)when;
    }
}

static void NTK_CALL on_done(void* user_data, uint32_t request_id,
                             ntk_clipboard_error error, uint32_t system_code)
{
    /* CANCELED when the request was cancelled or drained by close. */
    (void)user_data; (void)request_id; (void)error; (void)system_code;
}

uint32_t request = 0;
ntk_clipboard_error error =
    ntk_clipboard_get_history_availability(session, &on_availability, NULL, &request);

error = ntk_clipboard_get_history(session, &on_history, NULL, &request);

/* item_id comes from ntk_clipboard_history_item_id, copied out of the callback. */
error = ntk_clipboard_restore_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_delete_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_clear_unpinned_history(session, &on_done, NULL, &request);

/* Cancel one that has not completed; its completion still runs, with CANCELED. */
error = ntk_clipboard_cancel_request(session, request);
```

| C++ API | C ABI |
|---|---|
| `Session::Create` | `ntk_clipboard_session_create` |
| `Session::Close` / destructor | `ntk_clipboard_session_close` / `ntk_clipboard_session_free` |
| `Session::CanClose` | `ntk_clipboard_session_can_close` |
| `Session::SetHistoryHandlers` | `ntk_clipboard_set_history_handlers` |
| `CopyText` / `CopyHtml` / `CopyFiles` / `CopyDib` / `CopyCustom` | `ntk_clipboard_copy_text` / `_copy_html` / `_copy_files` / `_copy_dib` / `_copy_custom` |
| `CopyMultiple` with `FormatPayload` | `ntk_clipboard_items_create` and its `_add_text` / `_add_html` / `_add_bytes`, then `ntk_clipboard_copy_multiple` |
| `PasteText` / `PasteHtml` / `PasteFiles` / `PasteDib` / `PasteCustom` | `ntk_clipboard_paste_text` / `_paste_html` / `_paste_files` / `_paste_dib` / `_paste_custom` |
| `HasFormat` / `GetFormats` / `GetPreferredFormat` / `Clear` | `ntk_clipboard_has_format` / `_get_formats` / `_get_preferred_format` / `_clear` |
| `ReserveDeferred` / `RecoverDeferredState` | `ntk_clipboard_reserve_deferred` (with `ntk_clipboard_render_target_set`) / `_recover_deferred_state` |
| `GetHistory` / `RestoreHistoryItem` / `DeleteHistoryItem` / `ClearUnpinnedHistory` / `GetHistoryAvailability` | `ntk_clipboard_get_history` / `_restore_history_item` / `_delete_history_item` / `_clear_unpinned_history` / `_get_history_availability` |
| `HistoryItem` | `ntk_clipboard_history_count` / `_item_id` / `_item_text` / `_item_content_type_at` / `_item_timestamp_unix_ms` |
| `CancelRequest` | `ntk_clipboard_cancel_request` |
| `WriteOptions` | The `flags` argument: `NTK_CLIPBOARD_WRITE_DEFAULT` / `_EXCLUDE_HISTORY` / `_EXCLUDE_ROAMING` / `_SENSITIVE` |
