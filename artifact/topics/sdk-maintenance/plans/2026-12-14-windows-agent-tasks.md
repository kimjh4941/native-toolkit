# Windows 端末の agent への依頼（作業 1・2）

- 日付: 2026-12-14
- 読む人: Windows 端末でこのリポジトリを作業する agent。これまでの会話は知らない前提で書く
- 依頼: 作業 1（Mac で書いたが Windows で流していないものの確かめ）と、作業 2（C ABI のテストを AddressSanitizer で流す。sdk-maintenance の項目 H）。この順に行う
- 作業するブランチ: `feature/NTKIT-20-windows`（`feature/NTKIT-20` から切る）

## 1. 始める前に

### 読むもの

1. [agent-rules/index.md](../../../../agent-rules/index.md)（すべての作業の決まり）と [windows.md](../../../../agent-rules/coding-rules/windows.md)
2. [scripts/README.md](../../../../scripts/README.md) の「The tests of one feature」と `test_windows.ps1` の節
3. 作業 1: [feature-scoped-testing の結果](../../feature-scoped-testing/results/2026-12-14-feature-scoped-testing-result.md)
4. 作業 2: [memory-sanitizers](../../memory-sanitizers/README.md)（なぜ要るか、方針、着手するときに確かめること）

### 準備

- Visual Studio 2022（C++、v143）と「C++ AddressSanitizer」のコンポーネント、.NET 10 の SDK、Python 3、git
- ブランチ:

  ```powershell
  git fetch origin
  git switch -c feature/NTKIT-20-windows origin/feature/NTKIT-20
  ```

- NuGet のパッケージ（`packages.config` の形。`test_windows.ps1` は復元しない）。Developer PowerShell で、取り出した後に 1 回:

  ```powershell
  msbuild windows\WindowsLibrary\WindowsLibrary.sln /t:Restore /p:RestorePackagesConfig=true
  msbuild windows\WindowsLibraryExample\WindowsLibraryExample.sln /t:Restore /p:RestorePackagesConfig=true
  ```

- Windows App Runtime 1.7（x64）。無いと通知のテストが「the Windows App Runtime 1.7 could not be made available」で落ちる
- 道具やランタイムが足りないときは、入れる前に利用者に尋ねる

### テストが PC に触れること（流す前に毎回、利用者に知らせて許可を得る）

- UI テストは本物の画面を操作する。流している間は PC を使えず、画面をロックできない
- クリップボードを書き換える。UI テストのほか、`test_windows.ps1` の smoke（`--overwrite-clipboard`）も書き換える
- 通知を出し、Windows の設定を一時的に変えて戻す（戻らなければ `[settings]` の行が言う）
- **`-IncludeDestructive` は付けない。** クリップボードの履歴の、ピン留めしていない項目をすべて消し、元に戻せない。付けなければ `ClipboardHistoryDestructive` は `NotExecuted` になり、失敗にはならない

## 2. 作業 1: 書いたまま未確認のものの確かめ

### 1-1. `test_windows.ps1 -Feature Dialog`

```powershell
powershell -File scripts\windows\test_windows.ps1 -Feature Dialog
```

合格の条件:

- 終わりの値が 0。単体テスト 404 件と smoke 2 件がすべて流れる（機能では絞らない）
- UI テストは、クラスの名前に Clipboard・Notification・Share が入るものだけが外れる（今の基準の 89 件のうち、流れるのは 16 件（`DialogTests` と `SmokeTests`））
- `[not run]` の行が、外したものの件数を言う
- 基準（`scripts/windows/baselines/test_windows.baseline.json`、495 件、2026-09-23）と違う結果が無い

続けて、**抜けを見つける検査が働くこと**も見る。`DialogTests` の `[TestMethod]` を 1 つ、一時的に外して同じコマンドを流し、`missing` と出て終わりの値が 1 になることを確かめてから、元に戻す。戻したことを `git diff` で見る。

### 1-2. 入口のスクリプト

```powershell
python scripts\common\test_feature.py plan --feature Dialog --skip android --skip ios --skip mac
python scripts\common\test_feature.py run --feature Dialog --skip android --skip ios --skip mac
```

`run` は 1-1 と同じテストを流すので、1-1 を通してから 1 回だけ流す。終わりの値が 0 で、結果の表と「Not run」の一覧が出ればよい。

**`--changed`・`--since` は、Windows では今のままだと動かないはず**（Mac で書いた後に、コードを読んで見つけた。動かして確かめてから直す）。`run_logged` が、照合器を `python3` という名前で、自己テスト（`test_scripts.sh`）を `.sh` のまま起動する。Windows には `python3` が無いか Microsoft Store を開く別名で、`.sh` は直接起動できない。直す形:

- `.py` は、今動いている Python（`sys.executable`）で起動する
- `.sh` の自己テストは Windows では起動せず、「Mac か CI で流す」と書いて、流していないもの（`NOT RUN`）として出す。流していないのに合格に見えないという、今の決まりを保つ。`--skip` で済ませたと言える形にするかは、今の `windows-dist` の扱いに合わせる
- `scripts/common/tests/test_test_feature.py` に、Windows のときの起動の形のテストを足す（OS の判定を差し替えて、Mac と Linux でも流れるように）

合格の条件: Windows のファイルを変えた状態での `run --changed --skip android --skip ios --skip mac` が、`cannot start it` を出さず、照合器が流れ、自己テストが流していないものとして出る。

### 1-3. 全件（1 回）

```powershell
powershell -File scripts\windows\test_windows.ps1
```

`-Feature` の無い実行でも、基準にあって流れなかったテストを失敗にするように変えた。その形で通ることを見る。

合格の条件: 終わりの値が 0 で、494 件が `Passed`、1 件（`ClipboardHistoryDestructive` のテスト）が `NotExecuted`。基準は `-IncludeDestructive` を付けて取ったので、この 1 件は `changed` と出るが、失敗にはならない。ほかの違いは無い。

**`-Baseline` は付けない**（基準を取り直すのは、違いの理由が分かり、利用者が決めてから）。

### 1-4. ガイドの C の例

```powershell
python scripts\windows\check_manual_c_examples_windows.py --require-compile
```

Mac では名前と訳の一致しか見ていない。`compile` が通ることを見る。例が誤っていたら、英語の原稿（`website/src/content/docs/guide/windows/`）と ja・ko の訳を一緒に直す。マニュアルの検査（`verify_manual.sh`）は Mac 側で流すので、直したことを結果に書く。

### 1-5. スクリプトの自己テスト

Windows では `windows` の分だけを流す:

```powershell
python -m unittest discover -s scripts\windows\tests -t scripts\windows\tests -p "test_*.py"
```

`scripts/common/tests` の `test_feature_names.py`・`test_test_feature.py` は、Windows の Python では流れない（iOS と macOS のランナーが `fcntl`・`pwd` を読み、改行の入ったファイル名を作る）。Windows で流れるように直す必要は無い。1-2 で `scripts/common/` を直したら、流していないことを結果に書く。Mac 側が流し、PR の `script-tests`（Linux）でも流れる。

改行（CRLF）や道の区切り（`\`）のせいで落ちるものは、テストでなくスクリプトの側が Windows で正しく動くかを先に見る。

### 作業 1 では行わないこと

`build_windows_library_dll.ps1` の確かめ（2026-12-12 に、呼んでいる照合器の場所を直した）は、配布物の組み直しと一緒に行う（5 章）。ここでは流さない。

## 3. 作業 2: AddressSanitizer（項目 H）

### 目的

C ABI のメモリの誤り（解放した後の使用、領域の外の読み書き）は利用者のアプリを壊すが、ふつうのビルドのテストでは見つからない。Android・iOS・macOS はサニタイザーで流していて、Windows だけが無い。

### 範囲

- 必ず: `WindowsLibraryCApiTest`（C ABI のソースを自分で組み、`WindowsLibrary` の静的ライブラリをリンクする）と、`WindowsLibraryCApiSmoke`・`WindowsLibraryCApiSmokeCpp`（本物の DLL を通る）
- できれば: `WindowsLibraryTest`（C++ の API のテスト。静的ライブラリをリンクせず、製品のソースを自分で組む）。難しければ、理由を書いて外す
- サンプルアプリと UI テストは対象外

### 進め方

1. **小さく試す。** ソリューションを ASan の構成で組み、1 クラスだけ流す。[MSVC の ASan の文書](https://learn.microsoft.com/en-us/cpp/sanitizers/asan) と[既知の問題](https://learn.microsoft.com/en-us/cpp/sanitizers/asan-known-issues)を先に読み、次を確かめる
   - Debug の既定の設定（`/RTC`、`/ZI`、増分リンク）と一緒に使えるか
   - テストは DLL で、`vstest.console` が読み込む。ASan の付いていない実行ファイルから読む形で動くか、ASan の DLL をどう見つけさせるか
   - 静的ライブラリ、C ABI、テストのすべてを ASan で組んでいるか（一部だけだと、リンクの誤りか、偽の報告になりうる）
2. **短い設計を書く**（`artifact/topics/memory-sanitizers/designs/<日付>-windows-asan-design.md`、1〜2 ページ）。構成の足し方、流す口（`test_windows.ps1` の引数の名前と、一緒に使えない引数）、基準と比べるか、報告をどう失敗にするか。**利用者に見せて、了承を得てから実装する**
3. 実装する。守ること
   - 配布物には入れない。`build_windows_library_dll.ps1` と、Debug・Release の構成の今の動きを変えない
   - ASan の報告が 1 件でもあれば、終わりの値を 0 以外にする。テストが途中で止まって結果が出ないときも失敗にする
   - 画面を使わずに流せるようにする（UI テストを含めない）。smoke はクリップボードを書き換えるので、そのことは残る
4. **検査が本当に働くことを確かめる。** C ABI の側に、解放した後に読む誤りを一時的に 1 つ入れ、ASan の報告で失敗することを見てから戻す。これが無いと、0 件が「誤りが無い」のか「見ていない」のか分からない
5. 全件を流し、報告を 1 件ずつ調べて直す
   - 直したものには、その誤りを通るテストがあるかを見て、無ければ足す
   - Windows App SDK や OS の側の報告は、根拠（スタック）を書いてから外す。外し方は、できるだけ狭くする
6. 別のモデルにレビューを頼む（Claude が実装したなら Codex、逆も同じ）。記録は `artifact/topics/memory-sanitizers/reviews/`
7. 文書を直す: `scripts/README.md`、`windows.md`（いつ流すか: リリースの前と、登録・解放・スレッド・コールバックのまわりを変えたとき）、`memory-sanitizers/README.md`（Windows の今の状態）

### 合格の条件

- 範囲のテストが、ASan の構成ですべて流れ、報告が 0 件（外したものは理由とともに記録にある）
- 4 の、わざと入れた誤りを見つけた
- ふつうの構成の `test_windows.ps1`（全件）が、1-3 と同じ結果のまま

## 4. 進め方の決まり

### 止まって利用者に尋ねること

- 公開のもの（`NativeToolkit/*.h`、`NativeToolkitC/*.h`、`.def`、エラーの番号）や、利用者から見える動きを変えること。誤りの直しで避けられないときも、案と影響を示して尋ねる
- `dist/` を変えること、版の番号を変えること
- 基準（`test_windows.baseline.json`）を取り直すこと、`-IncludeDestructive` を付けること
- テストを消す・外す・条件を緩めること
- コミットと push。`agent-rules/workflows/commit-msg/workflow.md` のとおり、ファイルの一覧・差分の要約・メッセージを見せてから行う。push は `feature/NTKIT-20-windows` だけ

### 行わないこと

- PR・マージ・タグ・リリース（Mac 側で、利用者の許可を得て行う）
- `feature/NTKIT-20`・`develop`・`main` への push
- 5 章の作業

### 書かないこと

リポジトリは公開している。PC の名前、ユーザーの名前、`C:\Users\...` の道、クリップボードや通知の中身を、ファイル・コミット・ログの写しに書かない。`.trx` とテストのログはコミットしない。

### ブランチの出し入れ

1. **作業 1 が終わったら一度区切る。** push して結果を返す。Mac 側が PR（base は `feature/NTKIT-20`）を作り、利用者の許可を得て merge commit でマージし、ブランチを消す
2. 作業 2 は、マージの後の `feature/NTKIT-20` から、同じ名前のブランチを切り直して行う（手元の古いブランチは、マージを確かめてから `git branch -d` で消す）
3. 途中で `feature/NTKIT-20` が進んだら、`git merge origin/feature/NTKIT-20` で取り込む。**rebase・squash・force push はしない**（記録にコミットの番号を書くので、変わると辿れない）。Windows のコードかテストに関わる変更が入ったら、関係するテストを流し直す

## 5. まだ行わないこと

| 作業 | いつ |
|---|---|
| Windows の配布物の組み直しと、`check_windows_dist.py` の `source` の不一致の解消 | 1.16.0 を出すとき。版の扱いを利用者が決めてから |
| 項目 I（通知の活性化の自動テスト、CI、ツールチェーンの移行先） | 作業 2 の後。別に依頼する |
| ヘッダーの説明の直し（N13・N33・N34）、エラーの番号（N1）、ログ（N4）、警告（N11）、使われないヘルパー（N20） | 段階 7 以降。[項目の表](2026-12-06-sdk-maintenance-items.md) |

作業の途中で新しい問題を見つけたら、直さずに記録へ書く（作業 1・2 の合格に要るものは別）。

## 6. 結果の書き場所と、返すもの

| 作業 | 書き場所 |
|---|---|
| 1 | 新しいファイル `artifact/topics/feature-scoped-testing/results/<日付>-feature-scoped-testing-windows-result.md`（前の結果は書き換えない）。C の例の結果もここに書く。トピックの README の状態とリンク、`scripts/README.md` の「has not been run on a Windows machine yet」を直す |
| 2 | `artifact/topics/memory-sanitizers/results/<日付>-windows-asan-result.md` と、その README の状態 |
| 両方 | [sdk-maintenance の README](../README.md) の順番の表の状態 |

利用者には、作業ごとに次を返す:

- 流したコマンドごとの、合否・件数・時間
- Windows の版とビルド、Visual Studio と MSVC の版
- 直したものと、その理由。直さずに残したもの
- コミットの番号
- 尋ねたいこと（推奨を 1 つ付ける）
