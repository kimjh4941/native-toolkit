---
title: "Windows ライブラリを 3.0.0 へ移行する"
sidebar:
  order: 3
translation:
  intro: "91fcec6c"
---

3.0.0 ではエラーの番号を変え、`NTK_<FEATURE>_ERROR_<NAME>` が Windows、Android、iOS、macOS で同じ番号になるようにしました。名前は変わりません。また、Windows App SDK 2 を使うようになり、すべてのアプリで対応が必要です（[Windows App SDK 2](#windows-app-sdk-2) を参照）。3.0.0 のヘッダーとライブラリをそろえて、アプリをビルドし直してください。2.x のヘッダーでビルドしたアプリに新しい DLL だけを組み合わせたり、異なるバージョンのヘッダーと静的ライブラリを混ぜたりしないでください。`ntk_version()` はメジャーバージョン 3 を返します。

<!-- id: error-numbers src: 1295dd72 -->
## エラーの番号

`NTK_CLIPBOARD_ERROR_BUSY` や `Clipboard::ErrorCode::Busy` のように名前で比べているコードは、ビルドし直すだけで済みます。番号そのものを持つコードは変更してください。

- 番号を書き写した、ほかの言語のバインディング（例: P/Invoke 用の C# の `enum`）
- アプリがファイルに保存した番号や、ログやサーバーに送る番号
- 数値との比較（例: `error == 2`）

**以前の番号が、別の意味になっていることがあります。** Dialog の 2 は「キャンセル」でしたが、3.0.0 では「初期化されていない」です。

C ABI と C++ の列挙型は同じ番号を使います。`NONE` はどの機能でも 0 のままです。次の表にない番号は変わっていません。

<!-- id: dialog-error-numbers src: 45393a13 -->
### Dialog

| C ABI (`NTK_DIALOG_ERROR_`) | C++ (`Dialog::ErrorCode`) | 2.x | 3.0.0 |
|---|---|---|---|
| `NOT_INITIALIZED` | `NotInitialized` | — | 2 |
| `NOT_SUPPORTED` | `NotSupported` | — | 3 |
| `UNKNOWN` | `Unknown` | 5 | 4 |
| `OUT_OF_MEMORY` | `OutOfMemory` | — | 5 |
| `CANCELED` | `Canceled` | 2 | 6 |
| `BUFFER_TOO_SMALL` | `BufferTooSmall` | 3 | 11 |
| `SYSTEM_ERROR` | `SystemError` | 4 | 12 |

<!-- id: notification-error-numbers src: 7926d404 -->
### Notification

| C ABI (`NTK_NOTIFICATION_ERROR_`) | C++ (`Notification::ErrorCode`) | 2.x | 3.0.0 |
|---|---|---|---|
| `INVALID_PARAMETER` | `InvalidParameter` | 7 | 1 |
| `NOT_INITIALIZED` | `NotInitialized` | 1 | 2 |
| `NOT_SUPPORTED` | `NotSupported` | 8 | 3 |
| `UNKNOWN` | `Unknown` | — | 4 |
| `OUT_OF_MEMORY` | `OutOfMemory` | — | 5 |
| `DISABLED` | `Disabled` | 2 | 21 |
| `INVALID_PAYLOAD` | `InvalidPayload` | 3 | 22 |
| `PROGRESS_NOT_FOUND` | `ProgressNotFound` | 4 | 23 |
| `HRESULT_FAILURE` | `HResultFailure` | 5 | 24 |
| `BADGE_FAILED` | `BadgeFailed` | 6 | 25 |

<!-- id: clipboard-error-numbers src: 81362c4e -->
### Clipboard

| C ABI (`NTK_CLIPBOARD_ERROR_`) | C++ (`Clipboard::ErrorCode`) | 2.x | 3.0.0 |
|---|---|---|---|
| `NOT_SUPPORTED` | `NotSupported` | 16 | 3 |
| `UNKNOWN` | `Unknown` | 19 | 4 |
| `OUT_OF_MEMORY` | `OutOfMemory` | 8 | 5 |
| `CANCELED` | `Canceled` | 15 | 27 |
| `BUSY` | `Busy` | 3 | 32 |
| `EMPTY` | `Empty` | 4 | 33 |
| `FORMAT_UNAVAILABLE` | `FormatUnavailable` | 5 | 34 |
| `INVALID_DATA` | `InvalidData` | 6 | 35 |
| `BUFFER_TOO_SMALL` | `BufferTooSmall` | 7 | 36 |
| `ACCESS_DENIED` | `AccessDenied` | 9 | 37 |
| `HISTORY_DISABLED` | `HistoryDisabled` | 10 | 38 |
| `ITEM_DELETED` | `ItemDeleted` | 11 | 39 |
| `MONITOR_REGISTER_FAILED` | `MonitorRegisterFailed` | 12 | 40 |
| `PARTIAL_STATE` | `PartialState` | 13 | 41 |
| `WRONG_THREAD` | `WrongThread` | 14 | 42 |
| `NOT_FOREGROUND` | `NotForeground` | 17 | 43 |
| `WRONG_APARTMENT` | `WrongApartment` | 18 | 44 |

<!-- id: windows-app-sdk-2 src: e6cb8165 -->
## Windows App SDK 2

ライブラリは Windows App SDK 2.7.2 を使うようになりました。以前の 1.7 は、2026 年 3 月 18 日に Microsoft のサポートが終了しています。すべてのアプリで、次の変更が必要です。

1. プロジェクトから `Microsoft.WindowsAppSDK` 1.7 を削除します。ライブラリの 2 つのパッケージは `Microsoft.WindowsAppSDK.Foundation` と `Microsoft.WindowsAppSDK.Runtime` に依存するようになり、NuGet が一緒に復元します。WinUI 3 など、Windows App SDK のほかの部分も使うアプリでは、`Microsoft.WindowsAppSDK` 2.7.2 を自分で追加してください。
2. 通知を使うアプリでは、アプリを動かす PC に Windows App Runtime 2.7.2 またはそれより新しい 2.x が入っているようにします。インストーラーは Microsoft の [Latest Windows App SDK downloads](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/downloads) にあります。

パッケージ識別子を持たないアプリでは、次の変更も必要です。

1. 実行ファイルの隣にある `Microsoft.WindowsAppRuntime.Bootstrap.dll` を、2.7.2 のものに置き換えます。1.7 の DLL のままでは、ランタイム 2 の読み込みに失敗します。エラーは `HResultFailure`（`NTK_NOTIFICATION_ERROR_HRESULT_FAILURE`）、システムコードは `0x80670016` です。
2. ランタイムのバージョンとして `0x00020000` を渡します。

```cpp
// 2.x
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00010007 });
// 3.0.0
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00020000 });
```

```c
/* 2.x */
ntk_notification_error error = ntk_notification_runtime_initialize(0x00010007u, &runtime);
/* 3.0.0 */
ntk_notification_error error = ntk_notification_runtime_initialize(0x00020000u, &runtime);
```

**ランタイム 1.7 が入っている PC では、以前のバージョンを渡してもエラーになりません。** その場合、アプリはセキュリティの修正が提供されない 1.7 で動きます。失敗するのは 1.7 が入っていない PC だけなので、コードを `0x00010007` で検索して確認してください。

<!-- id: deprecated-in-3-0-0 src: 019f69fc -->
## 非推奨になったもの

`BUFFER_TOO_SMALL`（Dialog と Clipboard）と `INVALID_PAYLOAD`（Notification）は、C でも C++ でも非推奨になりました。ライブラリはこれらを返さないので、比較しているコードを削除してください。名前は今後のメジャーバージョンで削除されます。

<!-- id: changed-behavior src: 6b5e43ab -->
## 動作が変わったもの

| | 2.x | 3.0.0 |
|---|---|---|
| C ABI の Dialog の関数でメモリが不足したとき | `NTK_DIALOG_ERROR_UNKNOWN` | `NTK_DIALOG_ERROR_OUT_OF_MEMORY` |
| C ABI の Notification の関数でメモリが不足したとき | `NTK_NOTIFICATION_ERROR_HRESULT_FAILURE` | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` |
| Clipboard と Notification の失敗で、ライブラリに Windows の値がないときの `systemCode` と `ntk_last_system_code()` | エラーの番号そのもの | 0。システムコードではなくエラーを見てください |
| C ABI の Clipboard の関数でメモリが不足したときの `ntk_last_system_code()` | 8 | `NTK_SYSTEM_CODE_E_OUTOFMEMORY`（`0x8007000E`） |
| ライブラリのデバッグ用の行 | 常にデバッガーの出力に書き込みます | 環境変数 `NATIVE_TOOLKIT_LOG` が `debug` のときだけ書き込みます（[デバッグログ](index.md#debug-log) を参照）。エラーは以前と同じように書き込みます |
| デバッグ用の行に含まれる、アラートの本文と通知の文言 | 書き込みます | 書き込みません |
| 静的ライブラリを使うアプリにある、`DLog` や `DFLog` という名前のグローバル関数 | ライブラリの関数と衝突することがあります | 衝突しません |
