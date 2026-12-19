# 変えた機能のテストだけを流す — Windows での確かめ

- 日付: 2026-12-14
- 依頼: [Windows 端末の agent が行うこと](../../sdk-maintenance/plans/2026-12-14-windows-agent-tasks.md) の作業 1
- 前の結果（Mac 側）: [2026-12-14-feature-scoped-testing-result.md](2026-12-14-feature-scoped-testing-result.md)。これは書き換えていない
- ブランチ: `feature/NTKIT-20-windows`

## 1. 環境

| もの | 版 |
|---|---|
| Windows | Windows 11 Home 26H2（ビルド 26300.10251） |
| Visual Studio | Community 2022 17.14.16 |
| MSVC | 14.44.35207（v143） |
| .NET SDK | 10.0.400 |
| Python | 3.9.6 |

## 2. 流したもの

| 項目 | コマンド | 結果 | 時間 |
|---|---|---|---|
| 1-1 | `test_windows.ps1 -Feature Dialog` | 合格（3 章の 1 を直した後）。終わりの値 0。単体テスト 404 件、smoke 2 件、UI 16 件（`DialogTests` 14 件と `SmokeTests` 2 件）がすべて合格。`[not run]` が 73 件（Clipboard・Notification・Share）を言う。基準（2026-09-23、495 件）と同じ | 1 分 2 秒 |
| 1-1 の抜けの検査 | `DialogTests.SaveFile_ExistingFile_AsksBeforeOverwriting` の `[TestMethod]` を一時的に外して同じコマンド | 期待どおり失敗。`missing ui/DialogTests.SaveFile_ExistingFile_AsksBeforeOverwriting (was Passed)` と `[baseline] FAILED: 1 test(s) of the baseline did not run.`、終わりの値 1。元に戻し、`git diff` で差が無いことを見た | 1 分 4 秒 |
| 1-2 | `test_feature.py plan --feature Dialog --skip android --skip ios --skip mac` | 合格。終わりの値 0 | 数秒 |
| 1-2 | `test_feature.py run --feature Dialog --skip android --skip ios --skip mac` | 合格。終わりの値 0。中身は 1-1 と同じ（422 件、基準と同じ）。結果の表と「Not run」の一覧が出た | 1.6 分 |
| 1-2 の合格の条件、1-3 | `test_feature.py run --changed --skip android --skip ios --skip mac`（`windows-architecture` の README に空行を一時的に足して、照合器も流れる形にした。終わってから戻した） | 合格の条件どおり。`cannot start it` は出ない。照合器 2 つ（`check_c_abi_contract_windows.py`・`check_cpp_api_contract.py`）が流れて合格。自己テスト（`test_scripts.sh`）は `NOT RUN` と出て、そのために終わりの値は 1。Windows の全件は合格: 単体テスト 404 件、smoke 2 件、UI 89 件中 88 件が合格、`ClipboardHistoryDestructive` の 1 件が `NotExecuted`（合わせて 494 件合格）。基準との違いはその 1 件の `changed (Passed -> NotExecuted)` だけで、失敗ではない | 全体 6 分 40 秒（Windows の全件 6 分 36 秒） |
| 1-4 | `check_manual_c_examples_windows.py --require-compile` | 合格。書き出されている 105 関数がすべて例に出る。12 個の例が C としてコンパイルできた。例の誤りは無く、原稿は直していない | 3 秒 |
| 1-5 | `python -m unittest discover -s scripts\windows\tests -t scripts\windows\tests -p "test_*.py"` | 合格（3 章の 3 を直した後）。74 件、うち 2 件は MSBuild が無いとき用で skip | 108 秒 |

1-3 は `test_windows.ps1` を直接は呼んでいない。UI テストの基盤（`FlaUiHelpers.cs`）を変えたので、`--changed` の計画は Windows の全件（`-Feature` の無い `test_windows.ps1`）を選ぶ。1-3 と同じコマンドが入口から流れるので、それを 1-3 の結果とした。

`--changed` の計画は、ほかに iOS と macOS の Dialog（選ぶ仕組みの `test_feature.py` を変えたため）と、Android のすべての機能（4 章の `build/` のため）を選んだ。どれも `--skip` で外した。結果の表では、照合器の名前は `python3 …` のまま出るが、起動は `sys.executable` で行われている。

## 3. 直したもの

### 3-1. Dialog の UI テストが、遷移の途中の位置を押していた

1-1 の 1 回目は、Dialog の UI テスト 16 件中 7 件が落ちた（「10 秒待っても #32770 のダイアログが出ない」、違うダイアログが開く、結果の文字が出ない）。1 秒ごとの画面の写しと、20 ミリ秒ごとのウィンドウの位置とカーソルの記録で調べた。

- ウィンドウは出た後は動いていない（起動ごとに位置が段々にずれるだけ）
- 落ちたクリックは、ページが出てから約 260 ミリ秒後だった。通ったものは約 410 ミリ秒後
- 押した位置は、狙ったボタンより 1〜2 個下に当たっていた。`ShowFileDialog` を押して「Open Files」が開き、`ShowMultiFolderDialog` を押して「Save File」が開いた

原因は、WinUI の `Frame` の遷移で新しいページが下から滑り込む動き（entrance transition）の途中で、ボタンの位置を読んで押していたこと。前の `WaitUntilStable` は、100 ミリ秒あけた 2 回の読みが同じなら止まっていた。滑り込みの最初は動きが小さいため、2 回の読みが同じになって、動いている途中で通っていた。

直し方: `FlaUiHelpers.WaitUntilStable` が、位置が 500 ミリ秒続けて変わらないことを待つ（上限 3 秒）。直した後、Dialog の UI テストは 14 件中 14 件、1-1 は 16 件中 16 件が通った。

2026-09-23 の基準を取ったときは通っていた。2026-12-07〜11 に入った Windows の更新（KB5121794・KB5135565・KB5137299・KB5143579）で遷移の速さが変わったのが引き金とみているが、確かめてはいない。直し方は速さに依らない。

### 3-2. 入口のスクリプトが、Windows で照合器と自己テストを起動できなかった

依頼の読みどおりだった。Windows のファイルを変えて `run --changed` を流すと、照合器は `python3`（Microsoft Store を開く別名）で起動されて終わりの値 9009、自己テストの `.sh` は `cannot start it: [WinError 2]` になった。

直し方（`scripts/common/test_feature.py`）:

- `python3` で書いた照合器は、`test_feature.py` を動かしている Python（`sys.executable`）で起動する。Mac と Linux でも同じ
- Windows では `.sh`（`test_scripts.sh`・`verify_manual.sh`）を起動しない。`NOT RUN: Windows does not start a shell script; run it on a Mac or in CI, then --skip sh-checks` と出して、実行を失敗にする。流していないのに合格に見えない、という今の決まりを保つ
- Mac で流した後は `--skip sh-checks` で済ませたと言える。表には `left out (--skip sh-checks)` と出て、「Not run」の一覧にも残る。`--skip windows-dist` と同じ扱い
- `plan` も、起動できない確かめに同じ文を出す

`scripts/common/tests/test_test_feature.py` に、起動の形のテストを 2 つ足した（OS の判定を差し替えるので、Mac と Linux でも流れる）。照合器が `sys.executable` で起動されること（darwin・linux・win32）と、Windows で `.sh` を起動せずに NOT RUN と出すこと、`--skip sh-checks` で通ること、Mac では今までどおり起動すること。

### 3-3. C の例の検査器が、訳のコードを ASCII で書き出していた

1-5 で `test_a_stale_translation_whose_code_differs_warns` が落ちた（`clipboard_ja block 2 is not ascii`）。訳が古くてコードが英語と違うとき、検査器は訳のコードもコンパイルする。訳のコードには日本語や韓国語のコメントがある。Android・iOS・macOS の検査器は UTF-8 で書き出すが、Windows だけが ASCII だった。MSBuild のある Windows でしかこの段階を通らないので、Mac では見えなかった。

直し方: Windows の検査器も UTF-8 で書き出し、MSVC に `/utf-8` を渡す（`/utf-8` が無いと、MSVC はソースを画面の文字コードで読む）。`/utf-8` が付いていることを見るテストを 1 つ足した（MSBuild の無い Mac と CI でも流れる）。

## 4. 見つけて、直さなかったもの

| 見つけたもの | 扱い |
|---|---|
| `android/AndroidLibraryExample/build/` が無視されていない。Windows で Android をビルドしたことのある手元では、`--changed` が Android の「すべての機能」を選ぶ | 直していない。今回は `--skip android` で避けた。**2026-12-14 に利用者が決めた: `.gitignore` に足す。** この結果をマージする PR で、Mac 側が足す |
| 古い置き場所 `scripts/nuget/nuget.exe` が手元に残っていて、`--changed` が「no rule for scripts/nuget/nuget.exe」で止まった。scripts/ を組み直す前にダウンロードされたもの（無視されないファイル） | 手元のファイルを、ビルドのスクリプトが今使う無視される置き場所（`scripts/windows/nuget/nuget.exe`）へ移した。リポジトリは変えていない。同じ手元を持つ人は同じことが起きる |
| `scripts/common/tests` の 2 つ（`test_feature_names.py`・`test_test_feature.py`）は Windows の Python 3.9 では流れない（`enterContext` は 3.11 から、ランナーが `fcntl` を読む） | 依頼のとおり、Windows で流れる形にはしていない。3-2 で足したテストは、`enterContext` を補う形で手元で流し、Execute・Main・Paths・Features の 32 件が通ることだけを見た。全体は Mac 側と PR の `script-tests` で流す |
| 1-1 の実行で、MSBuild の警告 MSB8028（中間ディレクトリを `WindowsLibraryCore` と共有）と MSB3106（`Microsoft.Windows.AI.Foundation.winmd` が見つからない）が出る | 失敗ではない。前から出ているかは確かめていない |

## 5. Windows で、サンプルアプリを画面に出さずに UI テストを流せるか

利用者から尋ねられた。macOS の UI テストは tart の VM で流していて、利用者の Mac の画面は使わない（`agent-rules/device-testing.md`。2026-11-28 の D-21 の見直し。押す直前に来たほかのアプリの通知が、テストのクリックを取りうるため）。Windows は今、手元の PC の画面で流している。`device-testing.md` に Windows の節は無い。

- FlaUI（UI Automation）は、本物のマウスの座標で押す。サンプルを出す画面が要り、画面がロックされると流れない。今回の 3-1 のように、押す位置の正しさも画面に依る
- macOS で VM に移した理由（ほかのアプリの通知がクリックを取りうる）は、Windows の手元の PC にも同じく当てはまる
- この PC は Windows 11 Home なので、Hyper-V と Windows Sandbox が使えない。手元で隔てた画面を作れない

| 案 | 中身 | 長所 | 短所 |
|---|---|---|---|
| A | Windows 11 Pro に上げて、Hyper-V の VM で流す | macOS の tart と同じ形。Windows Sandbox も使える（項目 I の配布物の確かめに使える） | Pro の費用。VM の中の Windows の準備と、その更新 |
| B | VMware Workstation Pro（個人の利用は無料）の VM で流す | Home のまま使える | 道具が 1 つ増える。VM の中の準備は A と同じ |
| C | GitHub の Windows の runner で流す | 手元の PC が要らない。段階 7 の CI の下見になる | runner の画面の大きさと DPI、通知と設定の変更が流せるかが分からない |
| D | 今のまま、手元の PC で、流す前に利用者の許可を得て流す | 今すぐ使える | 流している間は PC が使えない |

**2026-12-14 に利用者が推奨のとおりに決めた:** しばらくは D。長く続けるなら A。C と A のどちらにするかは、項目 I（CI）を考えるときに決める。

## 6. 流していないもの

- `scripts/common/tests` の自己テスト（4 章）と、`test_scripts.sh`・`verify_manual.sh`（Windows では起動しない。3-2）。Mac 側で流す
- `-IncludeDestructive`（依頼のとおり付けていない。`ClipboardHistoryDestructive` は `NotExecuted`）
- `-Baseline`（基準は取り直していない）
- `build_windows_library_dll.ps1` の確かめ（依頼の 5 章のとおり、配布物の組み直しと一緒に）

## 7. Mac 側の確かめ（2026-12-19、マージの前）

| 確かめたこと | 結果 |
|---|---|
| 関係する自己テスト（`common/test_test_feature`・`test_feature_names`、`windows` の 5 つ、`android/test_android_selection`） | 合格 |
| 入口から、このブランチの変更が求める確かめ（`run --since origin/feature/NTKIT-20`、OS はすべて `--skip`） | 合格。自己テストの全件（`test_scripts.sh`）が 14.6 分 |
| 照合器が選ばれる形（`windows-architecture` の README を一時的に変えて `run --changed`） | 合格。2 つの照合器が `/usr/local/bin/python3`（`sys.executable`）で起動された。変えたファイルは戻した |

見つけて直したもの:

- **`--skip sh-checks` が、OS のテストまで外していた。** OS のテストのスクリプト（`test_android.sh` など）も `.sh` なので、Windows では起動されない。そこへ `--skip sh-checks` を付けると、Android の端末を指定しても `left out (--skip sh-checks)` になり、流していないのに実行が合格になった（Mac で `platform="win32"` として再現した）。`--skip sh-checks` は照合だけを外す形にし、OS のテストは `NOT RUN … then --skip <OS>` と出して失敗にした。テストを 1 つ足し、直しを外すと落ちることを見た
- 4 章の決定のとおり、`android/.gitignore` に `/AndroidLibraryExample/build` を足した

流していないもの: Android・iOS・macOS の Dialog。設計では `test_feature.py` を変えると全 OS の Dialog を求める。ただ、今回の変更は照合と Windows の起動の仕方だけで、Mac・Linux で OS のテストを起動する道（`launched` がそのまま返す）は変わらない。その道は上の 2 回の実行と自己テストで通っている。
