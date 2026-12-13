---
title: "ダイアログ機能 (Windows)"
sidebar:
  label: "ダイアログ機能"
  order: 11
translation:
  intro: "4454cbbf"
---

Windows ライブラリは、同じダイアログを 2 つの公開 API から提供します。どちらも実装は 1 つで、サンプルアプリは C++ API を使用しています。

| API | 名前 | ヘッダー | NuGet パッケージ |
|---|---|---|---|
| C++ API | `NativeToolkit::Dialog` | `<NativeToolkit/Dialog.h>` | `NativeToolkit` |
| C ABI | `ntk_dialog_*` | `<NativeToolkitC/Dialog.h>` | `NativeToolkit.CApi` |

<!-- id: nativetoolkitdialog src: 449cab46 -->
## NativeToolkit::Dialog

- ダイアログはすべてモーダルで、呼び出したスレッドをブロックします。UI スレッドから呼び出してください。
- 戻り値は `Dialog::Result<T>` です。`has_value()` で成否を判定し、成功なら `value()`、失敗なら `error()`（`Dialog::Error`）を参照します。`Dialog::Error` は、定義済みの `code` と、OS が報告した生の値 `systemCode` を持ちます。
- 利用者がファイルやフォルダーのダイアログを選ばずに閉じた場合は、呼び出しの失敗ではありませんが値でもないため、`Dialog::ErrorCode::Canceled` として返ります。メッセージボックスのキャンセルはほかと同じボタンで、値の `AlertResult::Cancel` として返ります。
- 公開ヘッダーは `<windows.h>` を include しません。`request.owner` は `NativeToolkit::WindowHandle`（`HWND` と同じ型）を受け取ります。

<!-- id: showalert-basic-dialog src: 690adf7d -->
### ShowAlert - 基本ダイアログ

- メッセージボックスを表示し、押されたボタンを返します。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::AlertRequest request;
// タイトルを設定します。
request.title = L"Native Windows Dialog";
// メッセージを設定します。
request.message = L"This is a native Windows dialog!";
// 表示するボタンを設定します。ここでは OK と キャンセル です。
request.buttons = Dialog::AlertButtons::OkCancel;
// アイコンを設定します。ここでは情報アイコンです。
request.icon = Dialog::AlertIcon::Information;
// 最初にフォーカスが当たるボタンを設定します。ここでは 2 番目です。
request.defaultButton = Dialog::AlertDefaultButton::Second;
// 任意: 所有者ウィンドウ、MB_TOPMOST、MB_HELP も指定できます。
// request.owner = hwnd;
// request.topMost = true;
// request.showHelpButton = true;

const auto result = Dialog::ShowAlert(request);
if (result.has_value())
{
    // キャンセルも 1 つのボタンなので、失敗ではなく
    // AlertResult::Cancel として返ります。
    const Dialog::AlertResult pressed = result.value();
    if (pressed == Dialog::AlertResult::Ok)
    {
        // OK が押されたときの処理です。
    }
}
else
{
    // code が定義済みの区分、systemCode が OS の生の値です。
    const Dialog::ErrorCode code = result.error().code;
    const uint32_t systemCode = result.error().systemCode;
}
```

<p align="center">
    <img src="/images/windows/dialog/Example_WindowsDialogManager_ShowAlertDialog.webp" alt="Example_WindowsDialogManager_ShowAlertDialog" width="300" />
</p>

<!-- id: showopenfile-file-picker-dialog src: 9db7c090 -->
### ShowOpenFile - ファイル選択ダイアログ

- 既存のファイルを 1 つ選ばせ、そのフルパスを返します。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::FileRequest request;
// タイトルを設定します。
request.title = L"Open File";
// 種類の一覧を設定します。1 項目は説明とパターンの組です。
// フィルターを 1 つも設定しない場合は、すべてのファイルが対象になります。
request.filters = { Dialog::FileFilter{ L"All Files", { L"*.*" } } };
// 選択するファイルが実在することを求めます（OFN_FILEMUSTEXIST）。既定値です。
request.fileMustExist = true;

const auto result = Dialog::ShowOpenFile(request);
if (result.has_value())
{
    // フルパスです。
    const std::wstring& filePath = result.value();
}
else if (result.error().code == Dialog::ErrorCode::Canceled)
{
    // 利用者がダイアログを閉じました。
}
else
{
    const uint32_t systemCode = result.error().systemCode;
}
```

<p align="center">
    <img src="/images/windows/dialog/Example_WindowsDialogManager_ShowFileDialog.webp" alt="Example_WindowsDialogManager_ShowFileDialog" width="1000" />
</p>

<!-- id: showopenfiles-multi-file-picker-dialog src: 90b5bdbf -->
### ShowOpenFiles - 複数ファイル選択ダイアログ

- 既存のファイルを 1 つ以上、ダイアログが返した順に取得します。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::FileRequest request;
// タイトルを設定します。
request.title = L"Open Files";
// 種類の一覧を設定します。
request.filters = { Dialog::FileFilter{ L"All Files", { L"*.*" } } };

const auto result = Dialog::ShowOpenFiles(request);
if (result.has_value())
{
    // 各要素はフルパスで、フォルダー自体は要素に含まれません。
    const std::vector<std::wstring>& paths = result.value();
    for (const std::wstring& path : paths)
    {
        // 選択されたファイル 1 件です。
    }
}
else if (result.error().code == Dialog::ErrorCode::Canceled)
{
    // 利用者がダイアログを閉じました。
}
```

<p align="center">
    <img src="/images/windows/dialog/Example_WindowsDialogManager_ShowMultiFileDialog.webp" alt="Example_WindowsDialogManager_ShowMultiFileDialog" width="1000" />
</p>

<!-- id: showpickfolder-folder-picker-dialog src: ca47c6b1 -->
### ShowPickFolder - フォルダー選択ダイアログ

- フォルダーを 1 つ選ばせます。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::FolderRequest request;
// タイトルを設定します。空にすると OS の既定のタイトルになります。
request.title = L"Select Folder";

const auto result = Dialog::ShowPickFolder(request);
if (result.has_value())
{
    const std::wstring& folderPath = result.value();
}
else if (result.error().code == Dialog::ErrorCode::Canceled)
{
    // 利用者がダイアログを閉じました。
}
```

<p align="center">
    <img src="/images/windows/dialog/Example_WindowsDialogManager_ShowFolderDialog.webp" alt="Example_WindowsDialogManager_ShowFolderDialog" width="1000" />
</p>

<!-- id: showpickfolders-multi-folder-picker-dialog src: 905330a0 -->
### ShowPickFolders - 複数フォルダー選択ダイアログ

- フォルダーを 1 つ以上選ばせます。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::FolderRequest request;
// タイトルを設定します。
request.title = L"Select Folders";

const auto result = Dialog::ShowPickFolders(request);
if (result.has_value())
{
    // 各要素はフルパスです。
    const std::vector<std::wstring>& paths = result.value();
}
else if (result.error().code == Dialog::ErrorCode::Canceled)
{
    // 利用者がダイアログを閉じました。
}
```

<p align="center">
    <img src="/images/windows/dialog/Example_WindowsDialogManager_ShowMultiFolderDialog.webp" alt="Example_WindowsDialogManager_ShowMultiFolderDialog" width="1000" />
</p>

<!-- id: showsavefile-save-file-dialog src: a0a6bdd5 -->
### ShowSaveFile - 保存ダイアログ

- 保存先を選ばせます。ファイル自体は作成されません。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::SaveFileRequest request;
// タイトルを設定します。
request.title = L"Save File";
// 種類の一覧を設定します。
request.filters = { Dialog::FileFilter{ L"All Files", { L"*.*" } } };
// 拡張子が入力されなかったときに付ける拡張子を設定します。
request.defaultExtension = L"txt";
// 既存のファイルを選んだときに確認します（OFN_OVERWRITEPROMPT）。既定値です。
request.overwritePrompt = true;

const auto result = Dialog::ShowSaveFile(request);
if (result.has_value())
{
    const std::wstring& savePath = result.value();
}
else if (result.error().code == Dialog::ErrorCode::Canceled)
{
    // 利用者がダイアログを閉じました。
}
```

<p align="center">
    <img src="/images/windows/dialog/Example_WindowsDialogManager_ShowSaveFileDialog.webp" alt="Example_WindowsDialogManager_ShowSaveFileDialog" width="1000" />
</p>

<!-- id: c-abi src: 5ff4b939 -->
## C ABI

- C から、そして C の DLL を呼べる言語から使うための API です。ヘッダーは C99 で、`<stddef.h>` と `<stdint.h>` 以外を include しません。
- 文字列は入出力とも NUL 終端の UTF-8 です。`NULL` は空文字列を意味します。
- 要求の構造体は 0 で埋め、`struct_size` に自身の `sizeof` を入れます。0 が既定値です。既定値を 0 に保つため、2 つのフラグは C++ API と名前の向きが逆になっています。`allow_missing_file` は `fileMustExist` の逆、`skip_overwrite_prompt` は `overwritePrompt` の逆です。
- エラーは戻り値で報告されます。OS が返した生の値は、同じスレッドで失敗の直後に `ntk_last_system_code()` で読みます。
- ライブラリが返すものはハンドルで、対応する `_free` で解放します。ハンドルから取り出したポインターは、そのハンドルを解放するまで有効です。

<!-- id: message-box src: 8dff99e6 -->
### メッセージボックス

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Dialog.h>

/* ヘッダーと DLL は同じ版である必要があります。 */
if (ntk_version() != NTK_VERSION) {
    return;
}

/* 0 で埋めた状態が既定値です。struct_size は、この構造体がどの版かを
   DLL に伝えます。 */
ntk_dialog_alert_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.title = "Native Windows Dialog";
request.message = "This is a native Windows dialog!";
request.buttons = NTK_DIALOG_ALERT_BUTTONS_OK_CANCEL;
request.icon = NTK_DIALOG_ALERT_ICON_INFORMATION;
request.default_button = NTK_DIALOG_ALERT_DEFAULT_BUTTON_SECOND;
/* 任意: request.top_most = 1; request.show_help_button = 1;
   request.owner = hwnd; */

ntk_dialog_alert_result pressed = 0;
ntk_dialog_error error = ntk_dialog_show_alert(&request, &pressed);
if (error == NTK_DIALOG_ERROR_NONE) {
    /* キャンセルもボタンなので、ここでは NTK_DIALOG_ALERT_RESULT_CANCEL です。 */
} else if (error == NTK_DIALOG_ERROR_SYSTEM_ERROR) {
    uint32_t system_code = ntk_last_system_code();
    (void)system_code;
}
```

<!-- id: file-pickers src: 7f2c4d36 -->
### ファイルの選択

`ntk_dialog_show_open_file` と `ntk_dialog_show_save_file` はパスを 1 つ `ntk_string` で返します。`ntk_dialog_show_open_files` は `ntk_string_list` を返し、各項目は添字で読み、リストを解放するまで有効です。

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Dialog.h>

/* 種類の一覧です。パターンは ';' で区切ります。すべてのファイルを対象に
   するときは NULL と 0 件を渡します。 */
ntk_dialog_filter filters[1];
filters[0].name = "All Files";
filters[0].patterns = "*.*";

/* --- 既存のファイルを 1 つ ----------------------------------------- */
ntk_dialog_file_request open_request;
memset(&open_request, 0, sizeof(open_request));
open_request.struct_size = (uint32_t)sizeof(open_request);
open_request.title = "Open File";
/* 0 は「選ぶファイルが実在すること」を求めます（OFN_FILEMUSTEXIST）。 */
open_request.allow_missing_file = 0;

ntk_string* path = NULL;
ntk_dialog_error error = ntk_dialog_show_open_file(&open_request, filters, 1, &path);
if (error == NTK_DIALOG_ERROR_NONE) {
    /* 借りたポインターです。ntk_string_free までは有効です。 */
    const char* utf8 = ntk_string_data(path);
    size_t size = ntk_string_size(path);
    (void)utf8; (void)size;
    ntk_string_free(path);
} else if (error == NTK_DIALOG_ERROR_CANCELED) {
    /* 利用者がダイアログを閉じました。path は NULL のままです。 */
}

/* --- 既存のファイルを 1 つ以上 ------------------------------------- */
ntk_string_list* paths = NULL;
error = ntk_dialog_show_open_files(&open_request, filters, 1, &paths);
if (error == NTK_DIALOG_ERROR_NONE) {
    size_t count = ntk_string_list_count(paths);
    size_t i;
    for (i = 0; i < count; ++i) {
        size_t size = 0;
        const char* entry = ntk_string_list_at(paths, i, &size);  /* フルパス */
        (void)entry; (void)size;
    }
    ntk_string_list_free(paths);
}

/* --- 保存先 --------------------------------------------------------- */
ntk_dialog_save_file_request save_request;
memset(&save_request, 0, sizeof(save_request));
save_request.struct_size = (uint32_t)sizeof(save_request);
save_request.title = "Save File";
save_request.default_extension = "txt";
/* 0 は「既存のファイルを選んだときに確認する」です。 */
save_request.skip_overwrite_prompt = 0;

ntk_string* save_path = NULL;
error = ntk_dialog_show_save_file(&save_request, filters, 1, &save_path);
if (error == NTK_DIALOG_ERROR_NONE) {
    ntk_string_free(save_path);
}
```

<!-- id: folder-pickers src: 8b49c66a -->
### フォルダーの選択

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Dialog.h>

ntk_dialog_folder_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
/* NULL か "" にすると OS の既定のタイトルになります。 */
request.title = "Select Folder";

/* --- フォルダーを 1 つ ---------------------------------------------- */
ntk_string* folder = NULL;
ntk_dialog_error error = ntk_dialog_show_pick_folder(&request, &folder);
if (error == NTK_DIALOG_ERROR_NONE) {
    const char* utf8 = ntk_string_data(folder);
    (void)utf8;
    ntk_string_free(folder);
}

/* --- フォルダーを 1 つ以上 ------------------------------------------ */
request.title = "Select Folders";

ntk_string_list* folders = NULL;
error = ntk_dialog_show_pick_folders(&request, &folders);
if (error == NTK_DIALOG_ERROR_NONE) {
    size_t count = ntk_string_list_count(folders);
    size_t i;
    for (i = 0; i < count; ++i) {
        size_t size = 0;
        const char* entry = ntk_string_list_at(folders, i, &size);
        (void)entry; (void)size;
    }
    ntk_string_list_free(folders);
}
```

| C++ API | C ABI |
|---|---|
| `Dialog::ShowAlert` | `ntk_dialog_show_alert` |
| `Dialog::ShowOpenFile` | `ntk_dialog_show_open_file` |
| `Dialog::ShowOpenFiles` | `ntk_dialog_show_open_files` |
| `Dialog::ShowSaveFile` | `ntk_dialog_show_save_file` |
| `Dialog::ShowPickFolder` | `ntk_dialog_show_pick_folder` |
| `Dialog::ShowPickFolders` | `ntk_dialog_show_pick_folders` |
