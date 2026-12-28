# N1: Windows のエラー番号を共通の表に合わせる

- 日付: 2026-12-29
- 位置付け: [残りの計画](../plans/2026-12-27-remaining-maintenance-plan.md)の段階 6 で設計し、段階 W で Windows の agent が実装する
- レビュー: [2026-12-29](../reviews/2026-12-29-n1-and-windows-request-review.md)。v1 の指摘をこの v2 に入れた
- 目的: `NTK_<機能>_ERROR_<名前>` の番号を、4 つの OS で同じにする。今は Windows だけ数え方が違い、同じ名前が別の番号になる（例: Dialog の `CANCELED` は Windows 2、ほか 6）。複数の OS に向けて C ABI を 1 つの表で受ける利用者（`unity-native-plugin` など）が、Windows だけ別の表を持つことになっている
- しないこと: 名前を変えること、エラーを増やして細かく分けること、dialog のボタンの番号や通知の設定の番号をそろえること（OS ごとに意味が違う）

## 1. 決め方

| # | 決めること | 案 | 理由 |
|---|---|---|---|
| N1-1 | どこまで変えるか | C ABI の番号と、C++ の enum（`DialogError`・`NotificationError`・`ClipboardError`）、内部の定数（`*_ERROR_*`）を同じ番号にする | 今の作りは、3 つが同じ番号であることを前提に `static_cast` で渡し、照合器とテストもそれを見る。C だけ変えると変換の表が要り、片方だけ直す誤りが起きうる |
| N1-2 | 名前 | **変えない**。似た名前（`BADGE_FAILED` と `SET_BADGE_COUNT_FAILED`、`DISABLED` と `PERMISSION_DENIED`）もまとめない | 名前で書いたコードは、組み直すだけで動く。`common.md` の「今ある名前は変えない」にも合う |
| N1-3 | 表に無い名前の番号 | 表の今の最後の番号の次から、今の Windows の順に足す | 表の「番号 1 つに名前 1 つ」を守る。Android・iOS・macOS の番号は 1 つも変わらない |
| N1-4 | 返さない予約の名前（`BUFFER_TOO_SMALL`、`INVALID_PAYLOAD`） | 残して番号を付け、正式な非推奨の印を付ける（C は `@deprecated`、C++ は `[[deprecated("...")]]`。代わりは「無い。返さない値なので、比べる行を消す」） | 版の方針では、印を付けて 6 か月以上たってから major で消す。黙って消すと、使っているコードが組めなくなる |
| N1-5 | 0〜5 の共通の名前 | Windows の Dialog に `NOT_INITIALIZED`・`NOT_SUPPORTED`・`OUT_OF_MEMORY`、Notification に `UNKNOWN`・`OUT_OF_MEMORY` を足す | 表は「0〜5 はどの機能にもある」と決めていて、照合器が見る |
| N1-6 | 足した名前を返すか | C ABI がメモリ不足（`std::bad_alloc`）を捕まえたとき、Dialog と Notification も `OUT_OF_MEMORY` を返す（今は `UNKNOWN` と `HRESULT_FAILURE`）。`ntk_last_system_code()` の値は変えない。ほかの足した名前は「今は返さない」と説明に書く | Clipboard はすでに `OUT_OF_MEMORY` を返す。同じ名前があるのに機能で違うと、利用者が迷う |

## 2. 新しい番号

太字は変わるもの。「—」は、その機能の Windows に無かったもの。

### Dialog

| 名前 | 今 | 新 |
|---|---|---|
| `NONE` | 0 | 0 |
| `INVALID_PARAMETER` | 1 | 1 |
| `NOT_INITIALIZED` | — | **2**（足す） |
| `NOT_SUPPORTED` | — | **3**（足す） |
| `UNKNOWN` | 5 | **4** |
| `OUT_OF_MEMORY` | — | **5**（足す） |
| `CANCELED` | 2 | **6** |
| `BUFFER_TOO_SMALL`（予約） | 3 | **11**（表に足す） |
| `SYSTEM_ERROR` | 4 | **12**（表に足す） |

### Notification

| 名前 | 今 | 新 |
|---|---|---|
| `NONE` | 0 | 0 |
| `INVALID_PARAMETER` | 7 | **1** |
| `NOT_INITIALIZED` | 1 | **2** |
| `NOT_SUPPORTED` | 8 | **3** |
| `UNKNOWN` | — | **4**（足す） |
| `OUT_OF_MEMORY` | — | **5**（足す） |
| `DISABLED` | 2 | **21**（表に足す） |
| `INVALID_PAYLOAD`（予約） | 3 | **22**（表に足す） |
| `PROGRESS_NOT_FOUND` | 4 | **23**（表に足す） |
| `HRESULT_FAILURE` | 5 | **24**（表に足す） |
| `BADGE_FAILED` | 6 | **25**（表に足す） |

### Clipboard

| 名前 | 今 | 新 |
|---|---|---|
| `NONE` | 0 | 0 |
| `INVALID_PARAMETER` | 1 | 1 |
| `NOT_INITIALIZED` | 2 | 2 |
| `NOT_SUPPORTED` | 16 | **3** |
| `UNKNOWN` | 19 | **4** |
| `OUT_OF_MEMORY` | 8 | **5** |
| `CANCELED` | 15 | **27** |
| `BUSY` | 3 | **32**（表に足す） |
| `EMPTY` | 4 | **33**（表に足す） |
| `FORMAT_UNAVAILABLE` | 5 | **34**（表に足す） |
| `INVALID_DATA` | 6 | **35**（表に足す） |
| `BUFFER_TOO_SMALL`（予約） | 7 | **36**（表に足す） |
| `ACCESS_DENIED` | 9 | **37**（表に足す） |
| `HISTORY_DISABLED` | 10 | **38**（表に足す） |
| `ITEM_DELETED` | 11 | **39**（表に足す） |
| `MONITOR_REGISTER_FAILED` | 12 | **40**（表に足す） |
| `PARTIAL_STATE` | 13 | **41**（表に足す） |
| `WRONG_THREAD` | 14 | **42**（表に足す） |
| `NOT_FOREGROUND` | 17 | **43**（表に足す） |
| `WRONG_APARTMENT` | 18 | **44**（表に足す） |

`WRONG_THREAD` は通知では 16、`NOT_FOREGROUND` は機能ごとに番号が違う。表は機能ごとで、機能をまたいで同じ番号にはしていない（今の決まりのまま）。

## 3. 直す所

段階 W で、1 つのコミットにまとめる（途中の状態では照合が通らない）。

| 所 | 中身 |
|---|---|
| `scripts/common/c_abi_error_numbers.json` | 2 章の「表に足す」の名前 |
| `windows/WindowsLibraryCApi/include/NativeToolkitC/` の `Dialog.h`・`Notification.h`・`Clipboard.h` | 番号、足した名前、予約の説明、「番号は全 OS で同じ」の文 |
| `windows/WindowsLibrary/include/NativeToolkit/Error.h` | 3 つの enum |
| 内部の定数 | `ClipboardCodes.h`・`NotificationCodes.h`、`PublicApiErrorMappingTest.cpp` の対応 |
| メモリ不足の受け口 | `DialogCApi.cpp`・`NotificationCApi.cpp`・`NotificationContentCApi.cpp` の `Guarded` と、そのテスト |
| 番号を直に書いた所 | `ClipboardHistoryTests.cs` の `GetClipboardHistory error=15`（`CANCELED`）→ 27。ほかに無いかを、`error=` と `code=` の後の数字で探す |
| 照合器 | iOS の照合器の `every_os=True` の比べ方に Windows を足す（表の名前を宣言する OS があるかは、4 つの OS で見る）。Windows の照合器からも `check_error_numbers` を呼ぶ。「values」（C と C++ が同じか）は今のまま。`scripts/common/check_c_names.py` の、`_ERROR_` の比較から Windows を外す行（207 行の付近）を消す |
| 照合器の自己テスト | 今あるものを直す: 古い番号を書いているもの（`test_check_c_abi_contract_windows.py` の 109・122・141 行、`test_check_cpp_api_contract.py` の 96・113 行の付近）、一時の木に写すファイル（Windows の側に番号の表、iOS の側に Windows の 3 つのヘッダー）、番号の違いを許している `test_check_c_names.py` の `test_windows_numbers_its_errors_and_nothing_else`。足すもの: Windows の番号を 1 つずらすと落ちる、Windows だけの名前を表から消すと落ちる。何も変えない一時の木が通ることも見る |
| 規則 | `common.md` の「エラー処理」と 388 行、`review-document` と `design-feature` のワークフロー、`scripts/README.md` の「Windows は表の外」を直す |
| 予約の値の非推奨の印 | `BufferTooSmall`・`InvalidPayload` を値の照合で使う内部のコードとテストは、その行だけ C4996 を止める |
| 版 | Windows のライブラリを 3.0.0 にする（[版の方針](2026-12-27-version-policy-design-v1.md)の 72 行） |
| 静的ライブラリの印 | `BuildStamp.h` の `NATIVETOOLKIT_ABI_VERSION` を `"1"` から `"2"` に上げる。リンカーが比べるのは版ではなくこの値なので、上げないと、古いヘッダーで組んだコードと新しい静的ライブラリがつながり、番号を取り違える。混ぜるとリンクが LNK2038 で止まることを 1 回確かめる |
| ガイド | Windows の Clipboard・Notification の番号の表、仕様の Clipboard・Dialog・Notification の番号の表（3 言語・仕様は英語だけ）、移行の手引き `guide/windows/migrate-3-0.md`（Mac で先に書く） |

分担: ガイド・仕様・移行の手引きは Mac、ほかは Windows の agent。Windows のコミットを受けた後、Mac で 4 つの OS の照合器・自己テスト・`check_api.py windows` を流し、結果を返す（`check_api.py` の C++ の読み取りは Mac の `clang++` を使うので、Windows では流せない）。

番号の表と照合器は、Android・iOS・macOS のテストの記録（`test_record.py`）の入力でもある。リリースに使う記録は、Windows の変更をすべて取り込んだ後に、段階 R で取る。段階 6 の全件のテストは、直しと基準のためのもので、記録には使わない。

## 4. 利用者への影響

- **番号が変わったことについては、名前で比べているコードは組み直すだけでよい**
- メモリ不足は、Dialog と Notification で返す名前が変わる（`UNKNOWN`・`HRESULT_FAILURE` から `OUT_OF_MEMORY`）。これまでの名前でメモリ不足を扱っていたコードは、分岐を足す。移行の手引きでは、番号と別の節に書く
- C++ の静的ライブラリを使うアプリは、ヘッダーとライブラリを一緒に替えて組み直す。混ぜるとリンクで止まる
- **番号を書いているコードと、番号を保存・記録しているアプリは直す。** ほかの言語から呼ぶ側（C# の P/Invoke の enum など）は、番号を写していることが多い。黙って意味が変わる（例: Dialog の 2 は「取り消し」から「初期化していない」に変わる）ので、移行の手引きの最初に書く
- 古いヘッダーで組んだアプリに、新しい DLL だけを差し替えてはいけない。`ntk_version()` の major が 3 になるので、major を見ているアプリはここで気づける
- `versions.md`（サイトの「Versions and support」。まだ公開していない）は「一度使ったエラーの番号は、同じ OS のライブラリで別の意味に使わない」と約束している。今回は使い回すので、合わない。**文を直すかは利用者が決める。** 案: 「Windows の 3.0.0 で、全 OS に合わせるために 1 回だけ番号を付け直した。それより後は使い回さない」と書き足す。理由: 共通の表に合わせる限り使い回しは避けられず、約束を弱めずに例外を 1 つに限れる
- `unity-native-plugin` には、1.16.0 の前に新しい番号の表を送る（送る前に利用者の許可を得る）

## 5. 確かめ

1. 3 つの照合器（Android・iOS・Windows）が表と合う。macOS の照合器は iOS の仕組みで合う
2. 2 章の「新」と、ヘッダー・表が 1 つずつ合う
3. Mac で、`check_api.py windows` が「破壊的」と言い、版 3.0.0 で通る
4. Windows の全件のテストと、C ABI の smoke
