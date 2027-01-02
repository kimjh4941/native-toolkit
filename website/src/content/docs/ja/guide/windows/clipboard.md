---
title: "Clipboard 機能 (Windows)"
sidebar:
  label: "Clipboard 機能"
  order: 10
translation:
  intro: "b80b5da9"
---

Win32 のクリップボードと WinRT のクリップボード履歴です。Windows 11 以降が必要です。Windows ライブラリは、1 つの実装を 2 つの公開 API から提供します。サンプルアプリは C++ API を使用しています。

| API | 名前 | ヘッダー | NuGet パッケージ |
|---|---|---|---|
| C++ API | `NativeToolkit::Clipboard` | `<NativeToolkit/Clipboard.h>` | `NativeToolkit` |
| C ABI | `ntk_clipboard_*` | `<NativeToolkitC/Clipboard.h>` | `NativeToolkit.CApi` |

- 対応範囲: テキスト・HTML・ファイル・画像・独自形式のコピーと貼り付け、複数形式の同時書き込み、内容の検査、変更の監視、遅延レンダリング、クリップボード履歴です。

この節のスクリーンショットは `WindowsLibraryExample` のものです。サンプルのクリップボード画面は、以下の節と同じ順序で操作を並べています。

<p align="center">
    <img src="/images/windows/clipboard/Example_WindowsClipboardManager.webp" alt="Example_WindowsClipboardManager" width="800" />
</p>

<!-- id: setup src: 87191268 -->
## セットアップ

```cpp
#include <NativeToolkit/Clipboard.h>

namespace Clipboard = NativeToolkit::Clipboard;
```

<!-- id: the-owner-sta-thread src: 80b38d40 -->
### オーナー STA スレッド

`Clipboard::Session::Create` を呼んだスレッドがセッションの所有者になり、次の 2 つの責任を負います。

1. セッションが生きている間、メッセージループを回し続けること。実行時には確認できないため、エラーではなく呼び出し側との約束です。
2. すでに STA（シングルスレッドアパートメント）であること（`CoInitializeEx` に `COINIT_APARTMENTTHREADED`、または `winrt::init_apartment(winrt::apartment_type::single_threaded)`）。こちらは**確認します**。MTA や未初期化のスレッドでは `ErrorCode::WrongApartment` になり、セッションは作られません。

アパートメントの初期化・解除はツールキットでは行いません。ホスト側のものです。

クリップボードはプロセスに 1 つなので、2 回目の `Create` は失敗します。所有スレッドからなら `ErrorCode::NotSupported`、ほかのスレッドからなら `ErrorCode::WrongThread` です。

プロセス全体の状態を触る操作は所有スレッド専用で、ほかのスレッドからは `ErrorCode::WrongThread` になります: `SetHistoryHandlers`、`Close`、`ReserveDeferred`、`RecoverDeferredState` です。ハンドラーはすべて所有スレッドで呼ばれます。

ハンドラーの中でセッションを破棄しないでください。`Close` と `SetHistoryHandlers` も呼べません。渡すハンドラーでセッションを捕捉するのも循環になるため避けてください。

<!-- id: synchronous-and-asynchronous-operations src: 3d11b619 -->
### 同期と非同期の操作

| 形式 | 結果 | 対象 |
|---|---|---|
| 同期 | 戻る前に `Clipboard::Result<T>` | コピー・貼り付け・検査のすべて |
| 非同期リクエスト | `Clipboard::Result<RequestId>`。ハンドラーはちょうど 1 回 | 履歴の 5 つの操作 |

受け付けられたリクエストは `RequestId` を返し、そのハンドラーは所有スレッドでちょうど 1 回呼ばれます。受け付けられなかった場合は失敗が返り、ハンドラーは呼ばれません。

値には型が付きます。読み取りは `std::wstring` や `std::vector<std::byte>` をそのまま返すので、サイズを問い合わせる呼び出しもバッファの管理もありません。

<!-- id: setup-write-options src: ae0c0f54 -->
### 書き込みオプション

コピー系の操作はすべて `Clipboard::WriteOptions` を受け取ります。Windows が内容をどこまで広げてよいかを指定します。どちらの項目も既定は許可です。

| 項目 | 効果 |
|---|---|
| 何も設定しない | 制限しません |
| `excludeFromHistory` | クリップボード履歴（Win+V）に残しません |
| `excludeFromRoaming` | 他の端末へ同期しません |
| 両方 | C ABI が SENSITIVE と呼ぶ状態です |

これらは履歴と同期にのみ効きます。いずれを指定して書き込んだ内容も、Ctrl+V では通常どおり貼り付けられます。マーカーの設定はベストエフォートではありません。失敗した場合は書き込み全体が巻き戻ります。

<!-- id: init-lifecycle src: 8e76b754 -->
## 初期化 / ライフサイクル

<!-- id: create-the-session src: e930a1f3 -->
### セッションの作成

```cpp
#include <optional>

// ムーブ専用で、作成した画面より長く生きます。
std::optional<Clipboard::Session> g_session;

void OnClipboardChanged()
{
    // このセッション以外がクリップボードに書き込みました。
    // 所有スレッドで呼ばれ、原因となった呼び出しの中では呼ばれません。
}

Clipboard::SessionOptions options;
// 空のままにすると、リスナーの登録自体を行いません。
options.onClipboardChanged = &OnClipboardChanged;

auto created = Clipboard::Session::Create(options);
if (created.has_value())
{
    g_session.emplace(std::move(created).value());
}
else
{
    // WrongApartment: 呼び出したスレッドが初期化済みの STA ではありません。
    const Clipboard::ErrorCode code = created.error().code;
}
```

<!-- id: history-event-handlers src: 56fd8a86 -->
### 履歴イベントのハンドラー

所有スレッド専用です。既定構築した `HistoryHandlers` を渡すと、すべての登録が解除されます。`onHistoryChanged` は項目が追加されたときに呼ばれます。削除やクリアでは呼ばれません。

```cpp
Clipboard::HistoryHandlers handlers;
handlers.onHistoryChanged = &OnHistoryChanged;                  // void()
handlers.onHistoryEnabledChanged = &OnHistoryEnabledChanged;    // void(bool)
handlers.onRoamingEnabledChanged = &OnRoamingEnabledChanged;    // void(bool)

const auto result = g_session->SetHistoryHandlers(std::move(handlers));
// 失敗した場合は、以前のハンドラーがそのまま残ります。
```

<!-- id: close src: 1d469687 -->
### 終了処理

所有スレッド専用です。閉じるのは呼び出し側の責任です。`Close` は終えられなかった理由を返すので、受け取った側でやり直してください。`WrongThread` 以外の失敗では、セッションは開いたままで、後の試行で解消することがあります。所有スレッドのメッセージループから（たとえば毎フレーム）、成功するまで `Close` を呼んでください。

処理中のリクエストは取り消され、その完了は `Close` の中で届きます。取り消された履歴のリクエストが始めていた処理は、取り消しでは止まりません。その WinRT の処理が終わるまで `Close` は `Busy` を返し、処理は所有スレッドがメッセージを処理している間にしか終わりません。メッセージを処理せずにやり直し続けると、`Busy` のままです。

```cpp
const auto closed = g_session->Close();
if (closed.has_value())
{
    g_session.reset();
}
else
{
    // まだ閉じていません: Busy（履歴のリクエストの WinRT の処理か、別スレッドの
    // 読み書きが残っている）、Canceled、PartialState、MonitorRegisterFailed。
    // メッセージの処理を続け、もう一度 Close を呼びます。
}
```

閉じることに成功しないまま破棄すると、セッションは**放棄**されます。ウィンドウ・リスナー・処理中のリクエストはプロセス終了まで残り、以後 `Create` は失敗し続け、元に戻す方法はありません。

<!-- id: canclose src: 105e33d1 -->
### 破棄可能かの確認

2 回の `Close` の間で、始まった終了処理に待つものが残っていないかを答えます。まだ閉じ始めていない開いたセッションは false、閉じたセッションは true を返します。そのため、最初に `Close` を呼ぶかどうかの判断には使えません。

```cpp
const bool canClose = !g_session.has_value() || g_session->CanClose();
```

<!-- id: copy src: cafa95ca -->
## コピー

<!-- id: copy-plain-text src: 01fc80e1 -->
### プレーンテキストのコピー

```cpp
const auto result = g_session->CopyText(L"Hello from native-toolkit", Clipboard::WriteOptions{});
```

<!-- id: copy-plain-text-empty src: 5f4bd065 -->
### 空文字列のコピー

空文字列は正しい値であり、エラーではありません。

```cpp
const auto result = g_session->CopyText(L"", Clipboard::WriteOptions{});
```

<!-- id: copy-html src: b1381e98 -->
### HTML のコピー

CF_HTML のヘッダーはライブラリの中で組み立てます。2 番目の引数は、同時に書き込むプレーンテキストの代替です。

```cpp
const auto result = g_session->CopyHtml(
    L"<b>Hello</b> from native-toolkit",   // HTML の断片
    L"Hello from native-toolkit",          // プレーンテキストの代替
    Clipboard::WriteOptions{});
```

<!-- id: copy-files src: 3cfc412f -->
### ファイルのコピー

各パスはフルパスで、一覧を空にはできません。

```cpp
const std::vector<std::wstring> paths{ firstFilePath, secondFilePath };
const auto result = g_session->CopyFiles(paths, Clipboard::WriteOptions{});
```

<!-- id: copy-image src: 46a7b07c -->
### 画像のコピー

バイト列はパックされた DIB（`BITMAPINFOHEADER`、あればカラーテーブル、画素）です。ヘッダーはライブラリが検査します。

```cpp
const std::vector<std::byte> dib = BuildSampleDib();  // 8x8、32bpp、BI_RGB
const auto result = g_session->CopyDib(dib, Clipboard::WriteOptions{});
```

<!-- id: copy-custom-format src: 049c4730 -->
### 独自形式のコピー

標準の形式名でない場合は、Windows に登録されます。

```cpp
const std::vector<std::byte> blob = ToBytes("native-toolkit-sample-payload");
const auto result = g_session->CopyCustom(L"NativeToolkitSample", blob, Clipboard::WriteOptions{});
```

<!-- id: copy-multiple-formats src: 5eb13fd7 -->
### 複数形式の同時コピー

1 回の書き込みで複数の形式を配置します。1 項目はテキスト・HTML・バイト列のいずれかで、混ざることはありません。配置の順序は受け取るアプリから見える情報なので、いちばん豊かな形式を先頭に置きます。

```cpp
const std::vector<Clipboard::FormatPayload> items{
    Clipboard::HtmlPayload{ L"HTML Format", L"<b>Hello</b> from native-toolkit" },
    Clipboard::TextPayload{ L"CF_UNICODETEXT", L"Hello from native-toolkit" },
    Clipboard::BytesPayload{ L"CF_DIB", BuildSampleDib() },
};
const auto result = g_session->CopyMultiple(items, Clipboard::WriteOptions{});
```

形式名が重複している場合や、形式に合わない値を入れた項目がある場合は `ErrorCode::InvalidParameter` になり、何も書き込まれません。

<!-- id: write-options src: 5613302e -->
## 書き込みオプション

```cpp
// 両方の除外を同時に指定します。C ABI が SENSITIVE と呼ぶ状態です。
const Clipboard::WriteOptions sensitive{ true, true };
const auto result = g_session->CopyText(L"Sensitive sample value", sensitive);

// 片方ずつ指定することもできます。
const Clipboard::WriteOptions excludeHistory{ true, false };
const Clipboard::WriteOptions excludeRoaming{ false, true };
```

<!-- id: paste src: 0d0ac038 -->
## 貼り付け

<!-- id: paste-plain-text src: 81949cf7 -->
### プレーンテキストの貼り付け

```cpp
const auto text = g_session->PasteText();
if (text.has_value())
{
    const std::wstring& value = text.value();
}
else if (text.error().code == Clipboard::ErrorCode::FormatUnavailable)
{
    // クリップボードにテキストがありません。
}
```

<!-- id: paste-html src: 72f85462 -->
### HTML の貼り付け

CF_HTML のヘッダーを取り除いた断片を返します。

```cpp
const auto html = g_session->PasteHtml();
```

<!-- id: paste-files src: eb49b97a -->
### ファイルの貼り付け

```cpp
const auto files = g_session->PasteFiles();
if (files.has_value())
{
    for (const std::wstring& path : files.value())
    {
        // 受け取ったファイル 1 件です。
    }
}
```

<!-- id: paste-image src: 0d183167 -->
### 画像の貼り付け

クリップボードにあるパックされた DIB をそのまま返します。

```cpp
const auto pasted = g_session->PasteDib();
if (pasted.has_value())
{
    const std::vector<std::byte>& dib = pasted.value();
}
```

<!-- id: paste-custom-format src: 7bb741cd -->
### 独自形式の貼り付け

```cpp
const auto pasted = g_session->PasteCustom(L"NativeToolkitSample");
```

<!-- id: inspect-clear src: b26fd448 -->
## 検査 / クリア

<!-- id: has-format src: 09f1c676 -->
### 形式の有無

```cpp
const auto present = g_session->HasFormat(L"CF_UNICODETEXT");
const bool yes = present.has_value() && present.value();
```

<!-- id: get-clipboard-formats src: 099d0ae9 -->
### 形式一覧の取得

いまクリップボードにある形式を名前で返します。

```cpp
const auto formats = g_session->GetFormats();
```

<!-- id: get-preferred-format src: 5c9ddb85 -->
### 優先形式の取得

Windows が最初に渡す形式です。空文字列は候補が無いことを意味します。

```cpp
const auto name = g_session->GetPreferredFormat();
```

<!-- id: clear-clipboard src: 7a2c6a22 -->
### クリップボードのクリア

```cpp
const auto result = g_session->Clear();
```

<!-- id: deferred-rendering src: 8f33c8dd -->
## 遅延レンダリング

バイト列を用意せずに形式だけを提示し、他のアプリが貼り付けたときに初めてプロバイダーへ要求します。

<!-- id: reserve-deferred-formats src: 306c9c48 -->
### 形式の予約

所有スレッド専用です。プロバイダーは所有スレッドで、データを集めるメッセージの中から呼ばれます。そのため 3 つの厳しい制限があります。クリップボードの操作を一切呼べないこと、ブロックしないこと、セッションを捕捉しないことです。

```cpp
Clipboard::Result<std::vector<std::byte>> RenderDeferredFormat(std::wstring_view formatName)
{
    const auto it = g_deferredPayloads.find(std::wstring(formatName));
    if (it == g_deferredPayloads.end())
    {
        return NativeToolkit::Unexpected{ Clipboard::Error{ Clipboard::ErrorCode::FormatUnavailable } };
    }
    return it->second;   // 形式を提示した時点で確定させたバイト列です。
}

const std::vector<std::wstring> formats{ L"HTML Format", L"CF_UNICODETEXT" };
const auto result = g_session->ReserveDeferred(formats, &RenderDeferredFormat);
```

失敗を返したり例外を投げたりすると、その形式は空として渡ります。その時点で相手のアプリは貼り付けの途中で、報告できる相手がいないためです。どちらもログには残ります。

<!-- id: recover-deferred-state src: e7ce1278 -->
### 部分状態からの復旧

所有スレッド専用です。`ErrorCode::PartialState` の後に、中途半端に残った予約を片付けます。

```cpp
const auto result = g_session->RecoverDeferredState();
```

<!-- id: history src: c7ff17ec -->
## 履歴

履歴の 5 つの操作は非同期です。`RequestId` を返し、ハンドラーを所有スレッドでちょうど 1 回呼びます。`ErrorCode::HistoryDisabled` は、Windows の設定で履歴が無効になっていることを意味します。

<!-- id: get-history-availability src: 49ed46f9 -->
### 履歴の利用可否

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

<!-- id: get-clipboard-history src: 289943da -->
### 履歴一覧の取得

```cpp
const auto accepted = g_session->GetHistory(
    [](Clipboard::RequestId id, Clipboard::Result<std::vector<Clipboard::HistoryItem>> result)
    {
        if (!result.has_value()) return;
        for (const Clipboard::HistoryItem& item : result.value())
        {
            const std::wstring& id = item.id;                    // 復元・削除に使います
            const std::optional<std::wstring>& text = item.text;  // テキストを持たない項目では空です
            const std::vector<std::wstring>& types = item.contentTypes;
            const int64_t ticks = item.timestampTicks;
        }
    });
```

<!-- id: restore-history-item src: e62d543a -->
### 履歴項目の復元

項目をクリップボードに戻します。id は `GetHistory` で得たものです。

完了が成功であることは、シェルが要求を受け付けたという意味で、クリップボードがその項目になったことまでは保証しません。置き換える対象の内容が `excludeFromHistory`（`sensitive` はこれを含みます）で書かれていた場合、Windows は成功を返したままクリップボードを変えず、断ったことを示す状態も返しません。確実にする必要がある場合は、クリップボードを読み戻すか、呼び出しの前後で `GetClipboardSequenceNumber` を比べてください。

```cpp
const auto accepted = g_session->RestoreHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

<!-- id: delete-history-item src: 8acdbef6 -->
### 履歴項目の削除

`ErrorCode::ItemDeleted` は、その項目がすでに無いことを意味します。

```cpp
const auto accepted = g_session->DeleteHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

<!-- id: clear-unpinned-history src: e852887c -->
### 未固定履歴のクリア

利用者が固定していない項目をすべて削除します。

```cpp
const auto accepted = g_session->ClearUnpinnedHistory(
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

<!-- id: cancel-request src: 87fd3485 -->
### リクエストのキャンセル

完了していないリクエストを取り消します。ハンドラーは `ErrorCode::Canceled` で 1 回呼ばれます。

```cpp
if (accepted.has_value())
{
    const auto result = g_session->CancelRequest(accepted.value());
}
```

<!-- id: error-handling src: 440be1cc -->
## エラー処理

同期の操作は戻り値の `Result` で、非同期のリクエストはハンドラーが受け取る `Result` で報告します。`Clipboard::Error` は区分と OS の生の値 `systemCode` を持ちます。ライブラリに OS の値がないとき、`systemCode` は 0 です。

```cpp
const auto result = g_session->CopyText(text, Clipboard::WriteOptions{});
if (!result.has_value())
{
    const Clipboard::ErrorCode code = result.error().code;
    const uint32_t systemCode = result.error().systemCode;
}
```

`Clipboard::ErrorCode`（`NativeToolkit::ClipboardError`）です。同じ数値が C ABI の `NTK_CLIPBOARD_ERROR_*` になります。

| コード | 名前 | 発生する場面 |
|---|---|---|
| 0 | `None` | 成功 |
| 1 | `InvalidParameter` | 引数が不正、ファイル一覧が空、複数形式の項目が重複または不一致、`CF_BITMAP` |
| 2 | `NotInitialized` | `Create` の前、または `Close` の後に使用しました |
| 3 | `Busy` | クリップボードを開けなかったか、`Close` の処理がまだ残っています（履歴のリクエストの WinRT の処理か、別スレッドの読み書き） |
| 4 | `Empty` | 形式はありますがデータが空です |
| 5 | `FormatUnavailable` | 要求した形式がクリップボードにありません |
| 6 | `InvalidData` | 構造の検査に失敗しました（壊れた DIB など） |
| 7 | `BufferTooSmall` | 予約済みで返りません。1.x の C ABI で呼び出し側のバッファが小さかった場合の値です |
| 8 | `OutOfMemory` | 確保に失敗しました |
| 9 | `AccessDenied` | システムが操作を拒否しました |
| 10 | `HistoryDisabled` | Windows の設定でクリップボード履歴が無効です |
| 11 | `ItemDeleted` | その履歴項目はすでにありません |
| 12 | `MonitorRegisterFailed` | リスナーやイベントトークンを登録・解除できませんでした |
| 13 | `PartialState` | 配置に失敗し、巻き戻しにも失敗しました。`RecoverDeferredState` を呼んでください |
| 14 | `WrongThread` | 所有スレッド専用の操作を別スレッドから呼びました |
| 15 | `Canceled` | 取り消された、または `Close` により打ち切られました |
| 16 | `NotSupported` | Windows に対応する機能が無い、または 2 つ目のセッションです |
| 17 | `NotForeground` | このプロセスが前面にありません。コールバックで報告されます |
| 18 | `WrongApartment` | 呼び出したスレッドが STA ではありません |
| 19 | `Unknown` | それ以外 |

<!-- id: c-abi src: ff5f454a -->
## C ABI

- C から、そして C の DLL を呼べる言語から同じクリップボードを使うための API です。
- セッションはハンドルです。メッセージループを回す STA スレッドで `ntk_clipboard_session_create` を呼び、同じスレッドで `ntk_clipboard_session_close` を呼んでから `ntk_clipboard_session_free` します。
- `ntk_clipboard_reserve_deferred` は `user_data` と `release` を受け取ります。`release` は呼び出しの結果にかかわらず必ず 1 回呼ばれます。バインディングが確保したものは、ここで解放します。セッションのオプションと履歴のハンドラーは `user_data` だけを持ち、セッションと同じだけ生きます。
- 読み取りはハンドルで返ります。`ntk_string`、`ntk_bytes`、`ntk_string_list` があり、それぞれ対応する `_free` で解放します。ハンドルから取り出したポインターは、そのハンドルを解放するまで有効です。
- 書き込みのフラグは `NTK_CLIPBOARD_WRITE_DEFAULT`、`_EXCLUDE_HISTORY`、`_EXCLUDE_ROAMING`、`_SENSITIVE`（両方の除外）です。

<!-- id: the-session-its-listeners-and-closing src: b32bbb23 -->
### セッション・リスナー・終了

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_clipboard_changed(void* user_data)
{
    /* 所有スレッドで呼ばれ、原因となった呼び出しの中では呼ばれません。
       このセッション自身の書き込みは通知されません。 */
    (void)user_data;
}

static void NTK_CALL on_history_changed(void* user_data)         { (void)user_data; }
static void NTK_CALL on_history_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }
static void NTK_CALL on_roaming_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }

/* 呼び出すスレッドは STA で、メッセージループを回している必要があります。 */
ntk_clipboard_session_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.on_clipboard_changed = &on_clipboard_changed;   /* NULL ならリスナー無し */
options.user_data = NULL;

ntk_clipboard_session* session = NULL;
ntk_clipboard_error error = ntk_clipboard_session_create(&options, &session);
if (error != NTK_CLIPBOARD_ERROR_NONE) {
    return;   /* STA でないスレッドなら WRONG_APARTMENT です */
}

/* 履歴のイベントです。所有スレッド専用で、0 で埋めた構造体を渡すと
   3 つとも登録を解除します。 */
ntk_clipboard_history_handlers handlers;
memset(&handlers, 0, sizeof(handlers));
handlers.struct_size = (uint32_t)sizeof(handlers);
handlers.on_history_changed = &on_history_changed;
handlers.on_history_enabled_changed = &on_history_enabled;
handlers.on_roaming_enabled_changed = &on_roaming_enabled;
handlers.user_data = NULL;
error = ntk_clipboard_set_history_handlers(session, &handlers);

/* 閉じるのは呼び出し側の責任で、失敗することがあります。所有スレッドの
   メッセージループから（たとえば毎フレーム）、成功するまで close を呼びます。
   WRONG_THREAD 以外の失敗では開いたままで、後で解消することがあります。 */
error = ntk_clipboard_session_close(session);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_session_free(session);
    session = NULL;
} else if (error != NTK_CLIPBOARD_ERROR_WRONG_THREAD) {
    /* まだ閉じていません（履歴のリクエストの WinRT の処理か、別スレッドの
       読み書きが残っていれば BUSY）。メッセージを処理してから close を呼び直します。
       can_close は、待つものが残っているかを答えます。 */
    int32_t nothing_left = ntk_clipboard_session_can_close(session);
    (void)nothing_left;
}
```

<!-- id: writing src: db9c1348 -->
### 書き込み

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* テキストです。空文字列も正しい値です。 */
ntk_clipboard_error error =
    ntk_clipboard_copy_text(session, "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* SENSITIVE: 履歴に残さず、他の端末にも同期しません。 */
error = ntk_clipboard_copy_text(session, "Sensitive sample value", NTK_CLIPBOARD_WRITE_SENSITIVE);

/* HTML です。CF_HTML のヘッダーはライブラリの中で組み立てます。2 番目の
   文字列は、同時に書き込むプレーンテキストの代替です。 */
error = ntk_clipboard_copy_html(session, "<b>Hello</b> from native-toolkit",
                                "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* ファイルです。各パスはフルパスで、一覧を空にはできません。 */
const char* paths[2];
paths[0] = "C:\\temp\\native-toolkit-1.txt";
paths[1] = "C:\\temp\\native-toolkit-2.txt";
error = ntk_clipboard_copy_files(session, paths, 2, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 画像です。パックされた DIB で、ヘッダーは検査されます。 */
error = ntk_clipboard_copy_dib(session, dib_bytes, dib_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 独自形式です。標準の名前でなければ Windows に登録されます。 */
error = ntk_clipboard_copy_custom(session, "NativeToolkitSample",
                                  payload_bytes, payload_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 1 回の書き込みで複数の形式を置きます。一覧を組んでからコピーします。
   配置の順序は受け取るアプリから見えるので、豊かな形式を先頭にします。 */
ntk_clipboard_items* items = NULL;
if (ntk_clipboard_items_create(&items) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_items_add_html(items, "HTML Format", "<b>Hello</b> from native-toolkit");
    ntk_clipboard_items_add_text(items, "CF_UNICODETEXT", "Hello from native-toolkit");
    ntk_clipboard_items_add_bytes(items, "CF_DIB", dib_bytes, dib_size);
    error = ntk_clipboard_copy_multiple(session, items, NTK_CLIPBOARD_WRITE_DEFAULT);
    ntk_clipboard_items_free(items);
}

/* クリップボードを空にします。 */
error = ntk_clipboard_clear(session);
```

<!-- id: reading-and-inspecting src: cf823350 -->
### 読み取りと検査

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* テキストと HTML は ntk_string で返ります。 */
ntk_string* text = NULL;
ntk_clipboard_error error = ntk_clipboard_paste_text(session, &text);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    const char* utf8 = ntk_string_data(text);   /* ntk_string_free までは有効 */
    size_t size = ntk_string_size(text);
    (void)utf8; (void)size;
    ntk_string_free(text);
} else if (error == NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE) {
    /* クリップボードにテキストがありません。 */
}

ntk_string* html = NULL;
if (ntk_clipboard_paste_html(session, &html) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_free(html);   /* CF_HTML のヘッダーを取り除いた断片です */
}

/* ファイルは一覧で返ります。 */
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

/* 画像と独自形式はバイト列で返ります。 */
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

/* クリップボードの中身の検査です。特定の形式の有無、形式の一覧、優先形式。 */
int32_t present = 0;
error = ntk_clipboard_has_format(session, "CF_UNICODETEXT", &present);

ntk_string_list* formats = NULL;
if (ntk_clipboard_get_formats(session, &formats) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_list_free(formats);
}

ntk_string* preferred = NULL;
if (ntk_clipboard_get_preferred_format(session, &preferred) == NTK_CLIPBOARD_ERROR_NONE) {
    /* 空文字列は候補が無いことを意味します。 */
    ntk_string_free(preferred);
}
```

<!-- id: c-abi-deferred-rendering src: 940411d5 -->
### 遅延レンダリング

所有スレッド専用です。プロバイダーは所有スレッドで、データを集めるメッセージの中から呼ばれます。クリップボードの関数を一切呼べず、ブロックもできません。バイト列は `ntk_clipboard_render_target_set` で 1 回だけ渡します。

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static ntk_clipboard_error NTK_CALL render(void* user_data, const char* format_name,
                                           ntk_clipboard_render_target* target)
{
    const uint8_t* bytes = NULL;
    size_t size = 0;
    if (!lookup_payload(user_data, format_name, &bytes, &size)) {
        return NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE;   /* 空として渡ります */
    }
    return ntk_clipboard_render_target_set(target, bytes, size);
}

static void NTK_CALL release_payloads(void* user_data)
{
    /* ちょうど 1 回呼ばれます。予約が終わったとき（次の予約、書き込み、
       クリア、他のプログラムがクリップボードを空にしたとき、復旧、close の
       成功、free）と、呼び出しが失敗したときは戻る前に呼ばれます。 */
    (void)user_data;
}

const char* formats[2];
formats[0] = "HTML Format";
formats[1] = "CF_UNICODETEXT";

ntk_clipboard_error error =
    ntk_clipboard_reserve_deferred(session, formats, 2, &render, payloads, &release_payloads);

/* PARTIAL_STATE の後は、失敗した予約が残したものを片付けます。 */
if (error == NTK_CLIPBOARD_ERROR_PARTIAL_STATE) {
    error = ntk_clipboard_recover_deferred_state(session);
}
```

<!-- id: clipboard-history src: d41fcd97 -->
### クリップボード履歴

5 つとも非同期です。呼び出しはリクエストが受け付けられたかどうかを返し、完了はあとから所有スレッドでちょうど 1 回届きます。開始した呼び出しの中では呼ばれません。`NTK_CLIPBOARD_ERROR_HISTORY_DISABLED` は、利用者が履歴を無効にしていることを意味します。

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
        return;   /* 失敗のときは history が NULL です */
    }
    /* この呼び出しの間だけ有効です。 */
    size_t count = ntk_clipboard_history_count(history);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* id = ntk_clipboard_history_item_id(history, i, NULL);
        const char* text = ntk_clipboard_history_item_text(history, i, NULL);  /* 持たない項目では NULL */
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
    /* 取り消されたか close で打ち切られたときは CANCELED です。 */
    (void)user_data; (void)request_id; (void)error; (void)system_code;
}

uint32_t request = 0;
ntk_clipboard_error error =
    ntk_clipboard_get_history_availability(session, &on_availability, NULL, &request);

error = ntk_clipboard_get_history(session, &on_history, NULL, &request);

/* item_id は ntk_clipboard_history_item_id の値を、コールバックの中で複写して
   持っておいたものです。 */
error = ntk_clipboard_restore_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_delete_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_clear_unpinned_history(session, &on_done, NULL, &request);

/* 完了していないリクエストを取り消します。完了は CANCELED で 1 回呼ばれます。 */
error = ntk_clipboard_cancel_request(session, request);
```

| C++ API | C ABI |
|---|---|
| `Session::Create` | `ntk_clipboard_session_create` |
| `Session::Close` / デストラクター | `ntk_clipboard_session_close` / `ntk_clipboard_session_free` |
| `Session::CanClose` | `ntk_clipboard_session_can_close` |
| `Session::SetHistoryHandlers` | `ntk_clipboard_set_history_handlers` |
| `CopyText` / `CopyHtml` / `CopyFiles` / `CopyDib` / `CopyCustom` | `ntk_clipboard_copy_text` / `_copy_html` / `_copy_files` / `_copy_dib` / `_copy_custom` |
| `CopyMultiple` と `FormatPayload` | `ntk_clipboard_items_create` と `_add_text` / `_add_html` / `_add_bytes`、そして `ntk_clipboard_copy_multiple` |
| `PasteText` / `PasteHtml` / `PasteFiles` / `PasteDib` / `PasteCustom` | `ntk_clipboard_paste_text` / `_paste_html` / `_paste_files` / `_paste_dib` / `_paste_custom` |
| `HasFormat` / `GetFormats` / `GetPreferredFormat` / `Clear` | `ntk_clipboard_has_format` / `_get_formats` / `_get_preferred_format` / `_clear` |
| `ReserveDeferred` / `RecoverDeferredState` | `ntk_clipboard_reserve_deferred`（`ntk_clipboard_render_target_set` と組で） / `_recover_deferred_state` |
| `GetHistory` / `RestoreHistoryItem` / `DeleteHistoryItem` / `ClearUnpinnedHistory` / `GetHistoryAvailability` | `ntk_clipboard_get_history` / `_restore_history_item` / `_delete_history_item` / `_clear_unpinned_history` / `_get_history_availability` |
| `HistoryItem` | `ntk_clipboard_history_count` / `_item_id` / `_item_text` / `_item_content_type_at` / `_item_timestamp_unix_ms` |
| `CancelRequest` | `ntk_clipboard_cancel_request` |
| `WriteOptions` | `flags` 引数: `NTK_CLIPBOARD_WRITE_DEFAULT` / `_EXCLUDE_HISTORY` / `_EXCLUDE_ROAMING` / `_SENSITIVE` |
