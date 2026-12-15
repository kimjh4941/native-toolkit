# Windows の C ABI と C++ の実装を ASan で流す — 結果

- 日付: 2026-12-14〜15
- 依頼: [Windows 端末の agent が行うこと](../../sdk-maintenance/plans/2026-12-14-windows-agent-tasks.md) の作業 2（項目 H）
- 設計: [2026-12-14-windows-asan-design.md](../designs/2026-12-14-windows-asan-design.md)（W-1〜W-4 は利用者が推奨のとおりに決めた）
- 環境: Windows 11 Home 26H2（ビルド 26300.10251）、Visual Studio Community 2022 17.14.16、MSVC 14.44.35207

## 1. できたもの

| もの | 中身 |
|---|---|
| `test_windows.ps1 -Asan` | 単体テスト 404 件と smoke 2 件を ASan で組んで流す。UI テストは流さない |
| `scripts/windows/asan.props` | ASan のビルドだけが読む設定。`/RTC` を外し、出力先を `asan\` のフォルダーに分ける |
| 自己テスト | `scripts/windows/tests/test_test_windows.py` に 6 件（報告・途中で止まった実行・流れなかったテスト・ASan の付いていないビルドを失敗にすることなど） |

プロジェクトのファイル、`build_windows_library_dll.ps1`、`dist/` は変えていない。

## 2. 流した結果

| 実行 | 結果 | 時間 |
|---|---|---|
| `-Asan`（1 回目） | 報告 1 件で失敗（3 章） | 8 秒（組んだ後） |
| `-Asan`（直した後） | 合格。単体テスト 404 件、smoke 2 件、報告 0 件、基準と同じ | 16 秒 |
| `-Asan`（C ABI にわざと誤りを入れた） | 期待どおり失敗。`ntk_notification_content_free` で `delete` の後に読む 1 行を入れると、`heap-use-after-free … NotificationContentCApi.cpp:136` が出て終わりの値 1。smoke の exe を直接流しても（本物の DLL を通る）同じ報告が出た | 14 秒 |
| `-Asan`（誤りを消した後） | 合格。C ABI のソースに差が無いことを `git diff` で見た | 20 秒 |
| `test_windows.ps1`（ふつうの構成の全件） | 合格。作業 1 の 1-3 と同じ: 494 件が合格、`ClipboardHistoryDestructive` の 1 件が `NotExecuted`、ほかに基準との違いは無い | 7 分 29 秒 |

- 初めて組むときは約 4 分かかる
- `asan\` に組んだとき、ふつうの出力先には 1 つもファイルが書かれなかった（W-1）
- `-Feature`・`-Filter`・`-SkipUnitTests`・`-Baseline`・`-IncludeDestructive` と一緒に渡すと、何も始めずに止まる（5 つとも確かめた）

外したテストと、外した報告は無い。

レビューの直しの後の実行: `-Asan` は合格（406 件、報告 0 件、17 秒。6 プロジェクトの 102 本の命令がすべて ASan）。`-Feature Dialog` も合格（422 件、基準と同じ、1 分 2 秒）。全件は流し直していない（全件の後に変えたのは、`-Asan` のときだけ通る部分と、単体テスト 1 件だけのため）

## 3. 見つけた誤り

| 場所 | 誤り | 直し方 |
|---|---|---|
| `windows/WindowsLibraryTest/Notification/NotificationApiTest.cpp` の `Test_Close_IsIdempotentAndUnregisters`（報告が出た）と `Test_MovedFromManager_DoesNotClose`（同じ形なので一緒に直した） | **テストの側の** heap-use-after-free。`Manager::Close` は、受け口（backend）の登録を解いてから解放する。テストは、手元に残したポインタで解放後の `backend->unregistered` を読んでいた | 登録を解いた回数を、受け口の外の `g_unregisterCalls` で数える。説明に書いてあるだけで確かめていなかった 2 つ（「2 回目の `Close` では登録を解かない」と「移した元の Manager は閉じない」）も確かめるようにした |

製品のコードの誤りは見つかっていない。`Close` が自分の持つものを解放する動きは正しい。「0 件」は、テストが通る範囲に誤りが無いという意味で、テストの無い所（たとえば Win32 の Dialog の部分。項目の表の N17）は見ていない。

## 4. 設計との違い

| 設計 | 実装 | 理由 |
|---|---|---|
| 出力先が分けられないときは、終わりにふつうの Debug に組み直す | 要らなかった | `ForceImportBeforeCppTargets` で読む props で、`IntDir` と `OutDir` に `asan\` を足すだけで分けられた |

`ASAN_OPTIONS` は、この実行の間だけ消す。利用者の環境に「報告の後も続ける」設定があっても、W-3 のとおり最初の報告で止まるようにするため。

## 5. 見つけて、直さなかったもの

| 見つけたもの | 扱い |
|---|---|
| 警告 C4819（設計の 4 章）。ログの文 3 か所が文字化けする | N11 か N4 と一緒に決める |
| リリースの手順のチェックに `-Asan` が無い | `windows.md` に「リリースの前に流す」と書いた。チェックの行は、照合器などをまとめて足す N14 と一緒に足す |

## 6. レビュー

Codex に頼んだ（[記録](../reviews/2026-12-15-windows-asan-implementation-review.md)）。指摘は 5 件で、4 件を直し、1 件は理由を書いて直さなかった。大きいのは、ASan で組まれたことを確かめていなかったこと（設定が効かなくなると、何も見ずに合格になる）。今は、テストの前に全プロジェクトのコンパイルの命令と、流す DLL・exe を確かめる。
