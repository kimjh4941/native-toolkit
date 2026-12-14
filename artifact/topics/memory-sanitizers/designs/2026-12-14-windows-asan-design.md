# Windows の C ABI と C++ の実装を ASan で流す — 設計

- 日付: 2026-12-14
- 依頼: [Windows 端末の agent が行うこと](../../sdk-maintenance/plans/2026-12-14-windows-agent-tasks.md) の作業 2（項目 H）
- 状態: 了承（2026-12-14。W-1〜W-4 は利用者が推奨のとおりに決めた。6 章）

## 1. 目的と範囲

C ABI と C++ の実装のメモリの誤り（解放した後の使用、領域の外の読み書き、二重解放、抜けた後のスタックの使用）を、今あるテストを ASan のビルドで流して見つける。Android・iOS・macOS は済んでいて、Windows だけが無い。

| 対象 | 中身 |
|---|---|
| 流す | `WindowsLibraryCApiTest`（130 件）、`WindowsLibraryTest`（274 件）、`WindowsLibraryCApiSmoke`・`WindowsLibraryCApiSmokeCpp` |
| 流さない | サンプルアプリと UI テスト（画面を使わずに流せるようにするため） |
| 見ないもの | リーク（MSVC の ASan にリークの検出は無い）、スレッドの競合（MSVC に TSan は無い）、初期化していない変数（ふつうの Debug の `/RTC1` が見る） |

テストが通らないコードの誤りは見つからない。「報告 0 件」は「テストが通る範囲に誤りが無い」という意味。

## 2. 小さく試して分かったこと（2026-12-14）

VS 2022 17.14.16、MSVC 14.44.35207 で、`WindowsLibrary.sln` の Debug|x64 を ASan で組み、1 クラスを流した。リポジトリのファイルは変えず、試しの後にふつうの Debug に組み直した。

| 確かめたこと | 結果 |
|---|---|
| 組めるか | `/p:EnableASAN=true` をソリューションに渡すと、静的ライブラリ・C ABI の DLL・テスト 2 つ・smoke 2 つのすべてが ASan で組まれた（3 分 11 秒）。すべてが `clang_rt.asan_dynamic-x86_64.dll` を読む |
| Debug の既定 | `/ZI` と増分リンクは、ASan のときに MSBuild が自分で外す（VS の `Platform.Common.props`）。**`/RTC1` は外れない**ので、`ForceImportBeforeCppTargets` で読ませた小さな props で `BasicRuntimeChecks` を `Default` にした。プリコンパイル済みヘッダーも一緒に ASan で組まれるので問題は無い |
| ASan の DLL の見つけ方 | MSVC の `bin\Hostx64\x64` にしか無く、パッケージでないアプリには出力先へコピーされない。`PATH` が無いと、テストはすべて「Failed to set up the execution context」で落ちる（落ちたことは分かる）。`PATH` の先頭に足すと動いた |
| ASan の無い入れ物から読めるか | vstest のテストの入れ物（ASan で組んでいない）から読めた。`CApiNotificationContentTest` の 11 件が合格（9 秒） |
| 報告が出るか | 一時的に足したテスト（内容を `free` した後に `set_title` を呼ぶ）で、`heap-use-after-free` と、C ABI のどの行かのスタック（`NotificationContentCApi.cpp:105` の `SetOptional`）が出た。足したテストは消した |
| 報告が出たときの実行 | **テストの入れ物ごと止まる**（`==ABORTING`）。vstest の集計も `.trx` も出ず、終わりの値は 1。残りのテストは流れない |

ほかに、ふつうの全ビルドでも出ていた警告 C4819 を見つけた（4 章）。

## 3. 設計

### 3.1 流す口

`test_windows.ps1 -Asan`。単体テストと smoke だけを、ASan で組んで流す。UI テストは流さない。

- 一緒に使えない引数: `-Feature`、`-Filter`、`-SkipUnitTests`、`-Baseline`、`-IncludeDestructive`（UI テストのための引数で、ASan の実行には意味が無い）
- smoke はクリップボードを書き換える（今と同じ `--overwrite-clipboard`）。単体テストもクリップボードに触れる。流す前の許可は今と同じく要る
- `test_feature.py` からは呼ばない（毎回流すものではないため）

### 3.2 組み方

`WindowsLibrary.sln` を Debug|x64 で、次の 2 つを MSBuild のコマンドラインに渡して組む。

- `/p:EnableASAN=true`（自前の props に書いた `EnableASAN` は効かないという既知の問題があるため、コマンドラインの大域のプロパティで渡す）
- `/p:ForceImportBeforeCppTargets=scripts\windows\asan.props`（新しいファイル。`/RTC` を外し、出力先を分ける）

**出力先は、ふつうの Debug と分ける**（`x64\Debug` の中の `asan\` などの、別の中間・出力のフォルダー）。同じ場所に組むと、ASan の実行の後に、ふつうの Debug が ASan のビルドに置き換わったまま残る。そのまま vstest で流すと、`PATH` が無いために全件が落ちる。次のふつうの実行は、組み直しに約 4 分かかる。分け方は実装で確かめる。分けられない場合は、終わりにふつうの Debug に組み直す形にして、そのことを結果に書く。

プロジェクトのファイル（`.vcxproj`・`.sln`）には構成を足さない。足すと 6 つのプロジェクトと 2 つのソリューションに同じ設定を写すことになり、Debug と ASan の設定がずれていく。`build_windows_library_dll.ps1`、配布物、ふつうの Debug と Release の動きは変わらない。

### 3.3 流し方

- 子のプロセスにだけ、`PATH` の先頭に MSVC の `bin\Hostx64\x64` を足す（`vswhere` と `Microsoft.VCToolsVersion.default.txt` から求める）。ASan の DLL が見つからなければ、流す前に止める
- vstest は、今と同じく 2 つのテストの DLL を 1 回で流す。smoke の exe 2 つも今と同じ
- 出力はすべてログのファイルにも書く（ASan の報告は vstest の出力に混ざって出るため）

### 3.4 失敗にする条件

次のどれかがあれば、終わりの値を 1 にする。

1. 出力に `ERROR: AddressSanitizer` がある。報告の最初の 40 行ほどを結果に写し、ログのファイルの場所を言う
2. `.trx` が無い（入れ物が止まった）
3. 基準（`test_windows.baseline.json`）の `unit/` と `smoke/` の全件（406 件）のうち、`Passed` でないもの、または流れなかったものがある。ASan 用の基準は作らない（流すテストはふつうの実行と同じで、全部が通るはずのため）
4. smoke の exe の終わりの値が 0 でない

報告が出ると、その後のテストは流れない。ASan には報告を出しても続ける設定（`continue_on_error`）もあるが、メモリが壊れた後の結果は信じられないので使わない。直してから流し直す。

### 3.5 OS や Windows App SDK の側の報告

MSVC の ASan には、報告を外す一覧（suppression のファイル）が無い（文書の「special case list files は未対応」）。外せるのは、テストを外すことか、自分のコードの関数に `__declspec(no_sanitize_address)` を付けることだけ。どちらもテストを緩めることなので、根拠（スタック）を示し、利用者に尋ねてから行う。外すものは `test_windows.ps1` に理由と一緒に書く。

### 3.6 検査が働くことの確かめ

依頼の 4 のとおり、C ABI の側に解放した後に読む誤りを一時的に 1 つ入れ、`-Asan` が失敗することを見てから戻す（2 章の試しでは、テストの側に入れた）。いつも入れておく「わざとの誤り」は作らない。

## 4. 見つけたもの（直さない）

| 見つけたもの | 扱い |
|---|---|
| 警告 C4819 が、ふつうの全ビルドでも 27 回出る（`WindowsClassicActivator.cpp` ほか 6 ファイル）。BOM の無い UTF-8 のファイルにある全角のダッシュ（U+2014）・`→`・`×` を、MSVC が画面の文字コード（932）で読んでいる。多くはコメントだが、`WindowsClassicActivator.cpp` の 553・642・648 行はログの文の中にあり、ログが文字化けする | 直していない。項目の表の N11（警告）か N4（ログ）と一緒に、`/utf-8` を足すか文字を ASCII にするかを決める |

## 5. 文書

`scripts/README.md`（`-Asan` の使い方）、`agent-rules/coding-rules/windows.md`（いつ流すか: リリースの前と、登録・解放・スレッド・コールバックのまわりを変えたとき）、`memory-sanitizers/README.md`（Windows の今の状態）。

## 6. 決めたこと

2026-12-14 に、利用者が 4 つとも推奨のとおりに決めた。

| # | 決めること | 決めたこと |
|---|---|---|
| W-1 | 出力先をふつうの Debug と分けるか | 分ける（3.2） |
| W-2 | 基準と比べるか | ASan 用の基準は作らず、今の基準の単体テストと smoke の 406 件がすべて `Passed` であることを求める（3.4 の 3） |
| W-3 | 報告の後も続けるか | 続けない。最初の報告で止まり、直してから流し直す（3.4） |
| W-4 | `WindowsLibraryTest`（依頼では「できれば」）を入れるか | 入れる。試しでは組めて、ASan の DLL を読んでいる。全件で問題が出たら、そのときに理由を書いて尋ねる |
