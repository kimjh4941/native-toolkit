# N36: Doxygen の API リファレンスの入口のページ

- 日付: 2026-12-19
- 項目: [N36](../plans/2026-12-06-sdk-maintenance-items.md)（5 つの Doxygen の API リファレンスの入口が白紙）
- 状態: 済み。1.16.0 の公開の前に入る

## 1. 何をしたか

サイドバーから開く入口のページ（Doxygen の Main Page）に、次を出すようにした。対象は Android・iOS・macOS の C、Windows の C++ と C の 5 つのツリー。

- 何のリファレンスか（誰が使うものか、ほかの言語ならどれを使うか）
- 全ヘッダーの一覧と、各ヘッダーの `@brief` の 1 文目
- 同じ OS のもう 1 つの API リファレンス（Kotlin・Swift・C++・C）と、その OS のガイドへのリンク

ヘッダーと Doxyfile は変えていない。どちらも API リファレンスの入力で、製品のタグの後には変えられない（`website/api-roots.json` の注）。入口の文は `website/scripts/build_api.py` が組むたびに作り、Doxygen に渡す（`INPUT +=`・`USE_MDFILE_AS_MAINPAGE`）。

| ファイル | 変えたこと |
|---|---|
| `website/api-roots.json` | Doxygen の 5 つの行に `about`（入口の 1 文目。手で書く）を足した |
| `website/scripts/build_api.py` | `entry_page`（入口の Markdown を作る）と `header_brief`。`about`・ガイド・ヘッダーが無ければ止まる |
| `website/scripts/api_checks.py` | 入口が全ヘッダーのページにリンクしていなければ失敗。入口のファイル自身のページ（下の 3 章）は、ほかのツリーのヘッダーと数えない。入口のページのルートのアドレスは、ツリーの中では辿らない |
| `website/scripts/check_site.py` | `--assembled` で、入口のページのリンクが版の中のファイルに届くかを見る（`entry_page_problems`） |

## 2. 確かめたこと

| 確かめたこと | 結果 |
|---|---|
| 5 つのツリーを本物の Doxygen 1.18.0 で組む（`build_api.py make --version 1.16.0 --only …`） | 合格。Doxygen の警告は増えていない（増えれば止まる）。ヘッダーへの `@ref` はすべて解決した |
| 組んだサイト（`website/dist`）に 5 つのツリーを重ねて、入口のリンクを辿る | ガイドへの 5 本と、Windows の C++ と C の相互リンクは届いた。Kotlin・Swift の 3 本は、そのツリーを組んでいないので届かない。行き先は各ツリーの入口（`api-roots.json` の `entry`）で、リリースの組み立てでは `--assembled` が辿る |
| サイトのスクリプトの自己テスト（10 ファイル） | 合格。足したテスト: 入口の中身と止まる場合、入口が全ヘッダーのページにリンクすること（同じ名前のヘッダーが 2 つの場合も）、入口のファイルのページを数えないこと、入口以外のページのルートのアドレスは今までどおり失敗、`--assembled` のリンクの辿り |
| `verify_manual.sh` | 0 件 |

レビュー: Codex 1 本（コードの正しさと、作り直せない API リファレンスへの影響の 1 観点なので 1 本）。A 0、B 3、C 1。B はすべて直した。

- ルートのアドレスを、すべてのページで辿らなくしていた → 入口のページだけにした
- 同じ名前のヘッダーを区別して指せない → フォルダーからの道で指す（`@ref NativeToolkitC/Clipboard.h "Clipboard.h"`）
- 入口のリンクの検査が、ヘッダーの名前ごとだった → ページのファイルごとにした
- C: `@brief` の書き方によっては 1 文目を取れない（`@file` と `@brief` の間に空の行がある、`\brief` で書く、など）。今のヘッダーはすべて取れるので直していない。取れなければ表の説明が空になるだけで、止まらない

## 3. 残したもの

- Doxygen は、`EXTRACT_ALL = YES` のツリー（C の 4 つ）で、入口のファイル（`mainpage.md`）にも中身の無いページを 1 枚作る。一覧とサイドバーには出ず、Doxygen の検索で「mainpage」と打つと出る。消す設定は無かった（`.dox`・`.md`・`.txt`、`EXCLUDE_SYMBOLS`、`@internal` を試した）。このページの題に手元のフォルダーが出ないよう、`STRIP_FROM_PATH` を足した
- 入口の説明は、ヘッダーの `@brief` の 1 文目をそのまま出す。直すとよいものは E で直す（N37）

## 4. 入口の例（Android の C）

> **Android (C) API reference**
>
> The C functions, types and constants of the Android library (libntk.so), for a caller in C or in a language that calls C. Kotlin code uses the Kotlin API instead.
>
> | Header | What it declares |
> |---|---|
> | Android.h | Initializing the C ABI on Android: … |
> | Clipboard.h | The clipboard: copying, reading, the description of the clip and change events. |
> | … | … |
>
> Elsewhere: Android (Kotlin): the other API reference / The Android guide: how to use each feature, with examples
