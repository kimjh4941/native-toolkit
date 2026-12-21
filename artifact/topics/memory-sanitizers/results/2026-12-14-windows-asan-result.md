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
| リリースの手順のチェックに `-Asan` が無い | `windows.md` に「リリースの前に流す」と書いた。チェックの行は足していない（N14 は 2026-12-19 に済んだが、この行は入っていない。7 章の「Mac の側に渡すもの」） |

## 6. レビュー

Codex に頼んだ（[記録](../reviews/2026-12-15-windows-asan-implementation-review.md)）。指摘は 5 件で、4 件を直し、1 件は理由を書いて直さなかった。大きいのは、ASan で組まれたことを確かめていなかったこと（設定が効かなくなると、何も見ずに合格になる）。今は、テストの前に全プロジェクトのコンパイルの命令と、流す DLL・exe を確かめる。

## 7. E の取り込み（2026-12-21）

- 依頼: [段階 7 の E を取り込む](../../sdk-maintenance/plans/2026-12-19-windows-agent-tasks-e.md) の作業 3
- 取り込んだもの: `feature/NTKIT-20` の `c87e918a`（作業 1 の PR #37 と、段階 7 の E を含む）。`git merge` で取り込んだ
- 環境: 上と同じ（Windows 11 Home 26H2 ビルド 26300.10251、Visual Studio 17.14.16、MSVC 14.44.35207）

### 確かめた結果

| コマンド | 結果 | 時間 |
|---|---|---|
| `check_c_abi_contract_windows.py` | 合格。FAIL 0（9 項目。新しい「design numbers」も OK） | 3 秒 |
| `check_cpp_api_contract.py` | 合格。FAIL 0（13 項目。同じく OK） | 5 秒 |
| `scripts/windows/tests` の自己テスト（`test_check_*.py` を含む全部） | 合格。82 件、うち 2 件は MSBuild が無いとき用で skip | 4 分 48 秒 |
| `check_manual_c_examples_windows.py --require-compile` | 合格。105 関数が例に出て、12 個の例がコンパイルできた | 34 秒 |
| `test_windows.ps1`（ふつうの構成の全件） | 合格。494 件が合格、`ClipboardHistoryDestructive` の 1 件が `NotExecuted`。基準との違いはその 1 件だけ | 10 分 2 秒 |
| `test_windows.ps1 -Asan` | 合格。406 件、報告 0 件、基準と同じ。6 プロジェクトの 102 本の命令がすべて ASan | 2 分 26 秒 |

- **版が 2.0.1 になって止まった所は無い。** smoke は `ntk_version()` をヘッダーの `NTK_VERSION` と比べていて、C からも C++ からも合格した
- 直したものは無い。基準は取り直していない

### ぶつかったもの

`sdk-maintenance` の README と、項目の表の 2 つだけ。コードはぶつからなかった。どちらも利用者の決定（2026-12-21）で、Mac の側のものをそのまま採った。作業 2 でこちらが書いた分は、次の表に移した。

### Mac の側に渡すもの

| 足すもの | 中身 |
|---|---|
| README の順番の表の 8 | H は済み（2026-12-15。この結果）。I は未 |
| 項目の表の H | 済み（2026-12-15）: Windows の C ABI と C++ の実装のテストを ASan で流す口（`test_windows.ps1 -Asan`） |
| 新しい項目（N39 から。優先度 中、大きさ 中） | 毎年の OS とツールの更新に追随する手順が無い。Apple（Xcode・iOS・macOS）、Android（API レベル・AGP）、Windows（SDK・Windows App SDK・Visual Studio）は毎年新しい版を出すが、今は気づいたときに個別に追っている（N25・N26 など）。年に 1 回、決まった時期に、新しい版で組めるか・テストが通るか・使っている API が非推奨になっていないか・対応する OS の最低の版を上げるかを確かめる手順を作る |
| 新しい項目（優先度 中、大きさ 小） | 対応する版の表とサポートの期間が、利用者向けに書かれていない。製品のどの版がどの OS のどの版で動くか、古い版にいつまで直しを出すかを、そのたびに決めている（例: 2026-09-27 の「1.x には直しを出さない」）。仕様のページに表と期間を書く。N3 の版の方針と一緒に行う |
| 新しい項目（優先度 中、大きさ 小） | 公開リポジトリなのに、不具合の受け付けが決まっていない。Issue の雛形（OS・版・再現の手順）、`SECURITY.md`（報告先と返事の目安。N6 には含めないと決まっている）、受けた Issue の振り分けの決まりが無い |
| リリースの手順のステップ 3 | Windows のソースが変わった版では、Windows の機械で `test_windows.ps1 -Asan` を流す行。リリースは Mac で行うので、結果を渡す形にする |

新しい項目の 3 つは、2026-12-14 に利用者が足すと決めたもの。`61df0437` では N37〜N39 としたが、Mac の側が N37・N38 を別の項目に使ったので、番号を振り直す。
