# Windows ライブラリの構成再編と C++ API / C ABI 分離 — 未決事項（8 章）

- 2026-12-12 に README から移した（`topic-document-size`、`sdk-maintenance` の段階 3）。中身と章の番号は変えていない。今の状態は [README](../README.md)
- 本文の `results/…`・`reviews/…` などの相対のパスは、トピックのフォルダー（`artifact/topics/<topic>/`）から見たもの

## 8. 未決事項

| ID | 決めること | 選択肢 | 推奨 |
|---|---|---|---|
| D-1 | `windows-toolchain-migration` との関係 | 統合する / 分ける | **決定（2026-09-20）: 統合**。段階 1 の C++ 標準の決定がそのまま移行作業になる。分けると、C++17 のまま API を設計して後でやり直すことになる。ツールセット・SDK の版・対応 OS は段階 3 の設計書で決める |
| D-2 | C++ 標準とエラーの返し方 | C++20 + 自前の `Result<T>` / C++23 + `std::expected` | **決定（2026-09-19）: C++20 + 自前の `Result<T>`**。今の MSVC（VS 17.14、14.44）では `std::expected` は `/std:c++23preview` でしか使えず、公開ヘッダーで使うと C++ API の利用者にもプレビューのオプションを強いる。`Result<T>` は `std::expected` と同じ使い方にする（段階 3 の設計書で決める） |
| D-3 | WindowsLibrary の配り方 | A: 静的ライブラリ + ヘッダー / B: DLL のまま、公開ヘッダーを C ABI の薄い C++ ラッパーにする | **決定（2026-09-20）: A**。C++ の型を DLL の境界で受け渡すと、別ヒープでの解放やイテレータのデバッグ水準の違いが**実行時に**壊れる。A ではこの不一致が `LNK2038` として**リンク時のエラーになる**（問題が消えるのではなく、検出が早くなる）。そのため構成ごとの `.lib` を配る必要があり、x64 の Debug / Release × `/MD` / `/MT` の 4 種を基本とする（`/MT` の可否は段階 3 のスパイクで確かめる）。配る `.lib` では `/GL` を使わない。DLL が要る利用者は C ABI を使う |
| D-4 | 破壊的変更の扱い | 2.0.0 で一度に切り替える / 1.x の間は C ABI も非推奨として残す | **決定（2026-09-20）: 2.0.0 で一度に切り替える**。D-6 〜 D-10 で C ABI は JSON・`wchar_t*`・`pError` をすべて捨てる全面刷新になるので、1.x に残すと実質 2 つの ABI を並行して保守し、両方に UI テストを維持することになる。今の DLL は `dist/1.11.0/` に残るので、既存の利用者はその版を使い続けられる。移行の手順はマニュアルに書く |
| D-5 | C ABI の公開方法 | `.def` だけにする / `__declspec(dllexport)` だけにする | `.def` だけにする。公開する関数が 1 か所で分かる |
| D-6 | C ABI でのデータの受け渡し形式 | 今の JSON 文字列のまま / C の構造体を公開する / 不透明なハンドルと取得関数 | **データの種類ごとに使い分ける**（下の表）。JSON はやめる |
| D-7 | C ABI の文字コード | UTF-16（`wchar_t*`。今の形） / UTF-8（`char*`） / 両方 | **UTF-8 を基本にする**。C# 向けに UTF-16 版を足すかは後で決める |
| D-8 | C ABI の公開ヘッダーで使う型 | Windows の型（`DWORD` / `BOOL` / `UINT` / `BYTE`。今の形） / `<stdint.h>` の固定幅の型 | **`<stdint.h>` の型だけを使い、`<windows.h>` を include しない** |
| D-9 | コールバックの文脈ポインタ | 今のまま / すべてのコールバックに `void* user_data` を付ける | **すべてに付ける** |
| D-10 | エラーの返し方 | 最後の引数 `DWORD* pError`（今の形） / 戻り値でエラーコードを返し、結果は出力引数で返す | **戻り値で返す**（libgit2 と同じ形） |

D-6 〜 D-10 は、全言語から使える汎用の C ABI にするための条件である。どれも段階 5 で `WindowsLibraryCApi` を新しく作るときに最初から決めておけば手間はかからない。後から変えると、すべての利用者にとって破壊的変更になる。

#### D-6: データの種類ごとの受け渡し方

| データ | 方式 | 手本 |
|---|---|---|
| 単純な文字列・バイト列 | 呼び出し側がバッファを用意し、必要なサイズを問い合わせてから取得する（今のまま） | Win32 |
| 一覧・複合データ（履歴、形式の一覧など） | 不透明なハンドルと取得関数、解放関数 | SQLite、libgit2 |
| 入力オプション | サイズ欄（`cbSize`）付きの構造体 | Win32 |

```c
ntk_clipboard_history* h;
ntk_clipboard_get_history(&h, &err);

size_t n = ntk_clipboard_history_count(h);
for (size_t i = 0; i < n; ++i) {
    const char* text = ntk_clipboard_history_item_text(h, i);  // h が生きている間だけ有効
    bool pinned = ntk_clipboard_history_item_is_pinned(h, i);
}
ntk_clipboard_history_free(h);
```

選んだ理由:

- 全言語で使われている C ライブラリ（SQLite、libcurl、libgit2）はどれもハンドル方式で、ほぼ全ての言語にバインディングがある
- 構造体をそのまま公開すると、項目を足しただけで ABI が壊れる。ハンドル方式なら内部に項目を足しても利用者に影響しない
- JSON は使う側が言語ごとにデータの形を定義し直す必要があり、間違いに実行時まで気づけない
- ハンドル方式は関数の数が増えるが、C# は ClangSharp、Rust は bindgen、Python は cffi、Go は cgo でヘッダーからバインディングを自動生成できる

短所: データの項目 1 つにつき取得関数が 1 つ必要になり、公開関数は今の 47 個から大きく増える。

#### D-7 〜 D-10: 今の公開ヘッダーの状態

| ID | 今の状態 |
|---|---|
| D-7 | 文字列はすべて `wchar_t*`（UTF-16）。JSON も `wchar_t*` で渡しているが、JSON は仕様上 UTF-8 でやり取りするものなので、JSON を残す場合でもずれている。libgit2 と libcurl は UTF-8 だけを扱い、SQLite は UTF-8 と UTF-16 の両方の関数を用意している |
| D-8 | `<windows.h>` を include しているのは `WindowsClipboardManager.h` だけ。`WindowsDialogManager.h` と `WindowsNotificationManager.h` は include せずに `DWORD` などを使っているので、先に `<windows.h>` を読み込まないとコンパイルできない。バインディングの自動生成ツールでは `windows.h` 全体を読み込むことになる |
| D-9 | コールバックの型は 6 つあり、文脈ポインタを持つのは `ClipboardRenderCallback` だけ。`ClipboardChangedCallback`、`ClipboardHistoryChangedCallback`、`ClipboardFlagChangedCallback`、`ClipboardRequestCallback`、`NotificationInvokedCallback` には無く、Rust のクロージャや C# のインスタンスメソッドなどをグローバル変数なしで渡せない |
| D-10 | すべての関数が最後の引数 `DWORD* pError` でエラーを返している |

決定済み:

| 決定 | 内容 |
|---|---|
| `WindowsLibrary` は C++ API にする | ネイティブの利用者向け |
| C ABI は `WindowsLibraryCApi` に移す | Unity 専用ではなく汎用の C ABI とする。名前を変える理由は 3.1 |
