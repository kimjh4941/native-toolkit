# 段階 W（1.16.0 に入れる Windows の作業）の結果

- 依頼: [Windows 端末の agent への依頼（段階 W）](../plans/2026-12-29-windows-agent-tasks-w.md)
- ブランチ: `feature/NTKIT-20-windows`
- 段ごとに節を足す。今あるのは W1〜W4

| 段 | 状態 |
|---|---|
| W1 | 済み（2027-01-02）。すべて合格。今の失敗は無い |
| W2 | 済み（2027-01-02）。Windows App SDK 2.7.2 で、全件と ASan が合格した |
| W3 | 済み（2027-01-02）。6 項目を入れ、全件と ASan が合格した。公開面の比較は Mac の側で流す |
| W4 | 済み（2027-01-02）。不具合 6 件を直し、通知の活性化のテストと CI を足した。全件、ASan、GitHub の CI が合格した。UI テストを流す場所（P5）は、案を 4.5 に書いた |
| W5 | まだ。Mac の側が W4 を受け取ってから進む |

## 1. W1: 今の状態を確かめる（2027-01-02）

`feature/NTKIT-20` の `40200df4` からブランチを切り直し、何も変えずに流した。製品のコードもスクリプトも直していない。

### 1.1 流したもの

| コマンド | 結果 | 時間 |
|---|---|---|
| `python scripts/windows/check_c_abi_contract_windows.py` | 合格。FAIL 0（105 関数、12 の列挙） | 5 秒 |
| `python scripts/windows/check_cpp_api_contract.py` | 合格。FAIL 0（49 操作） | 4 秒 |
| `python scripts/windows/check_manual_c_examples_windows.py --require-compile` | 合格。105 関数がすべて例に出て、12 個の例が C として組めた | 45 秒 |
| `scripts/windows/tests` の自己テスト（依頼には無い。照合器が変わったので足した） | 合格。83 件、うち 2 件は skip | 89 秒（5 つのファイルを同時に流した） |
| `scripts\windows\test_windows.ps1`（全件。オプションなし） | 合格。終わりの値 0。単体テスト 404 件、smoke 2 件、UI 89 件中 88 件が合格し、1 件が `NotExecuted`（合わせて 494 件合格） | 8 分 16 秒 |

- 基準（2026-09-23、495 件）との違いは、`ClipboardHistoryDestructiveTests.ClearUnpinned_RemovesTheUnpinnedItems` の `Passed -> NotExecuted` の 1 件だけ。`-IncludeDestructive` を付けていないためで、失敗ではない。基準は取り直していない
- UI テストが変えた Windows の設定は、すべて元に戻った（`[settings]` の行）
- ASan の構成（`-Asan`）は W1 の依頼に無いので流していない。最後に通ったのは 2026-12-21（[結果](../../memory-sanitizers/results/2026-12-14-windows-asan-result.md)）

環境: Windows 11 Home 26H2（ビルド 26300.10251）、Visual Studio Community 2022 17.14.16、MSVC 14.44.35207（v143）、Windows SDK 10.0.26100、.NET SDK 10.0.400、Python 3.9.6。

### 1.2 テストの記録

`build/test-records/windows.json` は、直さずに書かれた。Windows でも動く。

- 始まりに `[record] windows: begun`、終わりに `[record] windows: 494 passed, 1 skipped; it counts for a release until its files change` と出た
- `python scripts/common/test_record.py status` は `OK windows 494 passed, 1 skipped, 2027-01-02, 40200df4` と言う
- 照らすファイルは 248 個で、読むのに約 5 秒。記録に PC の名前、ユーザー名、道は入っていない
- この記録は W2 で Windows のファイルを変えると無効になる。リリースに使う記録は W5 の 4 で取る

### 1.3 気づいたこと（直していない）

- 全件の組み立てで警告が 4 つ出た。前の出力が残ったままの組み立てなので、コンパイルし直さなかったファイルの警告はここに出ない
  - MSB3106 が 3 つ: Windows App SDK 1.7 のパッケージが、自分の中に無い `Microsoft.Windows.AI.Foundation.winmd` を指している。W2 で版を上げた後に、消えたかを見る
  - MSB8028 が 1 つ: `x64\Release\` の中間フォルダーに、もう無いプロジェクト（`WindowsLibraryCore`）の古い出力が残っている。この PC の中だけのもので、リポジトリには関係ない
- **W2 の前に分かったこと**: この PC には Windows App Runtime 2 の framework・Main・Singleton（2.7.2 まで）が入っているが、**DDLM が無い**（あるのは 1.7 のものだけ）。パッケージ化しないアプリが bootstrap でランタイムを使うには DDLM が要り、単体テストの通知の部分がこの形で動く。W2 では 2 系のランタイムのインストーラーを入れる必要がある見込みで、入れる前に利用者に尋ねる
  - **訂正（W2、2027-01-02）**: この見込みは誤り。2.7.2 の bootstrap は、DDLM の無いこの PC でランタイムを読み込めた。何も入れていない（2.3）
- 単体テストは、bootstrap に渡す版を `windows/WindowsLibraryTest/Support/AppSdkRuntimeForTest.cpp` の `kAppSdkMajorMinor`（`0x00010007`）に持つ。W2 で書き換える所の 1 つ

### 1.4 PC を最初から用意する手順（N49）

今の PC に入っているものから書いた。**この手順で新しい PC を最初から通したことは無い。** 入れた日が残っていないものは、順番を推定した。Visual Studio のインストーラーで手で選んだものと、ワークロードに付いて入ったものは、この PC の記録からは見分けられなかった。

#### 入れるもの（入れる順）

| 順 | もの | 今の版 | 入れ方 | 何に要るか |
|---|---|---|---|---|
| 1 | Windows 11 | Home 26H2、ビルド 26300.10251 | Windows Update | UI テストは、ログオンしている本物の画面で流す |
| 2 | Git for Windows | 2.42.0 | <https://git-scm.com/download/win> | `core.autocrlf` は `true` |
| 3 | Python | 3.9.6（`python` で動くもの） | <https://www.python.org/downloads/>。`PATH` に足す | 照合器、スクリプトの自己テスト、テストの記録。3.10.11 と 3.12.1 も入っているが、確かめは 3.9.6 で行った |
| 4 | Visual Studio Community 2022 | 17.14.16（2025-10-03 に入れた） | <https://visualstudio.microsoft.com/> のインストーラー。選ぶものは下 | 組み立て、`vstest.console`、`dumpbin` |
| 5 | .NET 10 SDK（x64） | 10.0.400（2026-08-20 に入れた） | <https://dotnet.microsoft.com/download/dotnet/10.0> | UI テスト（`net10.0-windows`）。Visual Studio に付いてくるのは 9.0.305 で、足りない |
| 6 | GitHub CLI | 2.100.0（2026-09-13 に入れた） | <https://cli.github.com/>、`gh auth login` | PR の状態を見る。テストには要らない |
| 7 | Windows App Runtime 1.7（x64） | 7000.498.2246.0 以上（NuGet の `1.7.250513003` が求める版） | <https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/downloads> の 1.7 の x64 のインストーラー | 通知のテスト。framework・Main・Singleton・DDLM の 4 つが要る。W2 で 2 系に変わる |

`python3` は、Microsoft Store を開くだけの別名（版 0.0.0.0）のままになっている。手で流すときは `python` と打つ。

Doxygen 1.14.0 も入っているが、今の文書は Mac で 1.18.0 を使って組むので、Windows には要らない。

#### Visual Studio で選ぶもの

ワークロードは 3 つ入っている。

| ワークロード | 識別子 |
|---|---|
| C++ によるデスクトップ開発 | `Microsoft.VisualStudio.Workload.NativeDesktop` |
| .NET デスクトップ開発 | `Microsoft.VisualStudio.Workload.ManagedDesktop` |
| Windows アプリケーション開発 | `Microsoft.VisualStudio.Workload.Universal` |

次のコンポーネントが入っていることを、「個別のコンポーネント」で確かめる。

| コンポーネント | 識別子 | 何に要るか |
|---|---|---|
| MSVC v143 x64/x86 ビルドツール | `Microsoft.VisualStudio.Component.VC.Tools.x86.x64` | ライブラリ、C ABI、サンプル |
| Windows 11 SDK 10.0.26100 | `Microsoft.VisualStudio.Component.Windows11SDK.26100` | 同じ。入っている SDK はこれだけ |
| C++ AddressSanitizer | `Microsoft.VisualStudio.Component.VC.ASAN` | `test_windows.ps1 -Asan` |
| C++ の Windows App SDK の部品 | `Microsoft.VisualStudio.ComponentGroup.WindowsAppSDK.Cpp` | サンプルアプリ（WinUI 3） |
| MSIX のパッケージの道具 | `Microsoft.VisualStudio.ComponentGroup.MSIX.Packaging` | 同じ |

ほかにも ARM64、ATL/MFC、CMake、Vcpkg などが入っている。要らないものを外して通るかは確かめていない。

#### 変える設定

| 設定 | 値 | 理由 |
|---|---|---|
| 開発者モード | オン | 署名していないサンプルアプリの AppX を登録する |
| PowerShell の実行ポリシー（CurrentUser） | `RemoteSigned` | `.ps1` を流す |
| 通知 | オン | 通知の UI テスト |

次は今の値で、これでなければ通らないかは確かめていない: 表示言語は日本語、画面は 1 枚で 1920×1080、拡大率は 100%、クリップボードの履歴はオン。

#### リポジトリの用意

Developer PowerShell で 1 回だけ行う。`test_windows.ps1` は `packages.config` のパッケージを復元しない。

```powershell
git clone https://github.com/kimjh4941/native-toolkit
cd native-toolkit
msbuild windows\WindowsLibrary\WindowsLibrary.sln /t:Restore /p:RestorePackagesConfig=true
msbuild windows\WindowsLibraryExample\WindowsLibraryExample.sln /t:Restore /p:RestorePackagesConfig=true
```

コミットの名前とメールは、このリポジトリだけに設定する（`git config user.name`・`user.email`）。公開のリポジトリなので、個人や会社のメールを入れない。

#### 終わりの確かめ

```powershell
python scripts\windows\check_c_abi_contract_windows.py
python scripts\windows\check_cpp_api_contract.py
python scripts\windows\check_manual_c_examples_windows.py --require-compile
powershell -File scripts\windows\test_windows.ps1 -Asan
powershell -File scripts\windows\test_windows.ps1
python scripts\common\test_record.py status
```

最後の全件は、約 10 分のあいだ画面とマウスを使い、クリップボードを書き換える。画面をロックしない。`status` の `windows` と `windows-asan` が `OK` になれば、用意は終わり。

### 1.5 Mac の側に渡すもの

- 1.4 を [`test-environment.md`](../../../../agent-rules/test-environment.md) の 5 章に移す
- 項目の表の N49 の「Windows の PC の分」を済みにする

尋ねたいこと（W2 の前に）:

| 問い | 推奨 | 理由 |
|---|---|---|
| W2 で上げる先は、2.0 の最新のパッチか、2 系の最新か | W2 の最初に公式の表で版ごとの期限を確かめ、案を返してから決める | 依頼は「2.0」と書くが、この PC には 2.1.3 の NuGet と 2.7.2 のランタイムがすでにあり、2 系は 2.0 より先に進んでいる。期限とランタイムの配り方を見ずに選ぶと、上げ直しになりうる |

## 2. W2: Windows App SDK 2.7.2 と道具の版（2027-01-02）

上げた先は 2.7.2（2026-12-08）。始めた時点でも、2 系の最新の安定版だった。

### 2.1 流したもの

| コマンド | 結果 | 時間 |
|---|---|---|
| `test_windows.ps1`（全件。オプションなし） | 合格。終わりの値 0。単体テスト 404 件、smoke 2 件、UI 89 件中 88 件が合格し、1 件が `NotExecuted`（合わせて 494 件合格）。W1 と同じ | 7 分 7 秒 |
| `test_windows.ps1 -Asan` | 合格。406 件、報告 0 件 | 1 分 27 秒 |
| 照合 2 本 | 合格。どちらも FAIL 0 | - |
| `check_manual_c_examples_windows.py --require-compile` | 合格。12 個の例が組めた | - |
| `scripts/windows/tests` の自己テスト | 合格。83 件、うち 2 件は skip | 60 秒 |
| `scripts/common/tests/test_maintaining.py` | 1 件だけ失敗: `android/local.properties` が無い。コミットしないファイルで、この PC には Android の環境が無い。版を照らす検査は通る。Mac で流して確かめてほしい | 1 秒 |
| nupkg を使う側の確かめ（2.4） | 合格。C と C++ のアプリが組めて、2.7.2 のランタイムを読み込んだ | - |

- 環境は W1 と同じ（Windows 11 Home 26H2 ビルド 26300.10251、Visual Studio 17.14.16、MSVC 14.44.35207）
- 全件は 1 回目に、サンプルの登録で止まった（`0x80073CFB`。UI テストの前）。同じ版のまま依存するランタイムが変わると、Windows は登録し直しを断る。サンプルの `Package.appxmanifest` の版を 1.0.0.0 から 1.0.1.0 に上げて通った。製品の版とは関係ない
- ASan はその版上げの前に流したので、ASan の記録は無効になっている。製品のコードは変わっていない。リリース用の記録は W5 で取り直す
- W1 の MSB3106 の警告 3 つは消えた

### 2.2 リリースノートで関係する変更（1.7.2 から 2.7.2）

読んだもの: [1.7](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/release-notes/windows-app-sdk-1-7)・[1.8](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/release-notes/windows-app-sdk-1-8)・[2.0](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/release-notes/windows-app-sdk-2-0) の安定版の部分と、[配り方の文書](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/deployment-architecture)。

| 版 | 変更 | 扱い |
|---|---|---|
| 1.7.4 | 古い Singleton が動いていると、インストーラーが更新に失敗する不具合の直し | 関係ない（利用者のインストーラーの側） |
| 1.8.0 | NuGet が部品ごとのパッケージに分かれ、`Microsoft.WindowsAppSDK` はそれらをまとめるだけになった | **直した**（2.4） |
| 1.8.0 | MSIX の組み立てが `Microsoft.Windows.SDK.BuildTools.MSIX` に分かれた | **直した**（`packages.config` と `Import` に足した） |
| 1.8.0 | AppContainer のアプリに `packageManagement` の権限が要る | 関係ない（サンプルは AppContainer でない） |
| 2.0.1 | 版の付け方が変わり、ランタイムの系列の名前が `1.7` のような形から `2` だけになった | **動きが変わる**（2.3） |
| 2.0.1 | `packages.config` の C++ のプロジェクトは、古い参照を外してから足し直す | **直した**（その形で書き直した） |
| 2.6.4 | `AppNotificationManager` の一部の API が落ちる不具合の直し | 良くなる。直すことは無い |
| 2.6.4 | self-contained のアプリで、通知のコールバックの登録に失敗することがある不具合の直し | 良くなる。直すことは無い |

通知（`AppNotificationManager`・builder・badge）の API が壊れる変更は、見つからなかった。

### 2.3 利用者のアプリに要るもの（移行の手引きへ）

bootstrap の DLL を 1.7 と 2.7.2 で入れ替え、渡す版を変えて、この PC で読み込まれたものを見た。

| 渡す版 | 1.7 の `Bootstrap.dll` | 2.7.2 の `Bootstrap.dll` |
|---|---|---|
| `0x00010007` | 1.7 のランタイム | **1.7 のランタイム。エラーにならない** |
| `0x00020000` | 失敗（`0x80670016`） | 2.7.2 のランタイム |
| `0x00020009`（まだ無い版） | 失敗（`0x80670016`） | 2.7.2 のランタイム。2 系ではマイナーは見ない（2.7.2 の `MddBootstrap.h` の説明のとおり） |

- **渡す版を直し忘れても、サポートの切れた 1.7 が黙って使われる。** 1.7 が無い PC でだけ失敗するので、手引きに書く
- `Microsoft.WindowsAppRuntime.Bootstrap.dll` も 2.7.2 のものに替える
- 2 系の古いランタイムだけの PC:
  - パッケージ化しないアプリ: 動く見込み。ライブラリは下限の版を渡さず、2 系なら選ばれる。古いランタイムだけの PC では試していない
  - MSIX のアプリ: 断られる。組んだときのマニフェストに `MinVersion="2.7.2.0"` が入る
- DDLM: Windows 11 のこの PC では、無くても読み込めた。公式の文書も、対応した Windows 11 では OS の仕組みを使うと言う。Windows 10 では試していないので、手引きではランタイムのインストーラー（4 つとも入る）を案内する

C++:

```cpp
// 2.x
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00010007 });
// 3.0.0
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00020000 });
```

C:

```c
/* 2.x */
ntk_notification_error error = ntk_notification_runtime_initialize(0x00010007u, &runtime);
/* 3.0.0 */
ntk_notification_error error = ntk_notification_runtime_initialize(0x00020000u, &runtime);
```

### 2.4 nupkg とライブラリの依存を、2 つの部品に絞った（利用者が決定、2027-01-02）

`Microsoft.WindowsAppSDK` への依存をやめ、`Microsoft.WindowsAppSDK.Foundation` と `Microsoft.WindowsAppSDK.Runtime` の 2.7.2 にした。全部入りのまま上げると、使っていない Windows ML のソースが、それを参照するプロジェクトに足される。

- **配る静的ライブラリに `WindowsMLAutoInitializer.obj` が混ざった。** `OrtGetApiBase` を定義するので、ONNX Runtime を使うアプリの同じ名前の関数とぶつかりうる。テストはすべて通っていて、`lib /list` で中身を見て分かった。絞った後の中身は、1.15.0 と同じ 16 個
- **`NativeToolkit.CApi` を入れた C のアプリが組めない**（`WindowsAppSDK-VersionInfo.h` が C++17 を求める。C2429）。絞った形では、設定なしで組めて動いた
- 入るパッケージは 15 個から 6 個に減り、WebView2 の DLL も利用者の出力に付かなくなった
- `Runtime` を外さない。外すと、`Base` がアプリを self-contained にする
- WinUI なども使うアプリは、これまでどおり `Microsoft.WindowsAppSDK` を自分で足す。サンプルもそうしている

`test_maintaining.py` は、両方の `packages.config` にある `Microsoft.WindowsAppSDK.Runtime` の版を読むように直した。

### 2.5 道具の版（利用者が決定、2027-01-02）

| 道具 | 前 | 後 | 理由 |
|---|---|---|---|
| Windows SDK の Build Tools | ライブラリ 22621.756、サンプル 26100.4188 | 両方 26100.4654 | 2.7.2 の `Base` が求める最低の版。前の 2 つは足りない |
| WebView2 | 1.0.2903.40 | サンプルだけ 1.0.3719.77 | 2.7.2 の `WinUI` が求める最低の版。ライブラリからは外した（使っていない） |
| C++/WinRT | 2.0.250303.1 | 変えない | 2.7.2 は版を求めない。最新は 3.1 |
| Toolset | v143 | 変えない | 依頼の案のとおり。**新しい Toolset のアプリに組み込む確かめは W4 に回した**。この PC には Visual Studio 2022 しか無く、GitHub の runner なら何も入れずに済む |

### 2.6 Mac の側に渡すもの

- ガイドの `notification.md`（en・ja・ko）の `0x00010007` を `0x00020000` に直す。「1.7」の説明も直す
- ガイドの `index.md` の「Both declare `Microsoft.WindowsAppSDK` as a dependency」を、2 つの部品の名前に直す
- `migrate-3-0.md` に 2.3 を足す
- `test_maintaining.py` を Mac で流す
- W5 の `check_windows_dist.py` に、静的ライブラリの中身（`.obj` の一覧）の検査を足すことを勧める。2.4 の混ざりは、今のテストと照合のどれも見つけない

## 3. W3: 製品のコードと検査（2027-01-02）

依頼の 6 項目を、1 項目 1 コミットで入れた。作業中に見つけた 2 つを、別のコミットで足した（3.3）。Windows App SDK は 2.7.2 のまま。

### 3.1 流したもの

| コマンド | 結果 | 時間 |
|---|---|---|
| `test_windows.ps1`（全件。オプションなし） | 合格。終わりの値 0。単体テスト 426 件、smoke 2 件、UI 89 件中 88 件が合格し、1 件が `NotExecuted`（合わせて 516 件合格） | 7 分 5 秒 |
| `test_windows.ps1 -Asan` | 合格。428 件、報告 0 件 | 約 2 分 |
| 照合器 3 本（`check_c_abi_contract_windows.py`、`check_cpp_api_contract.py`、`check_c_names.py`） | 合格。どれも FAIL 0 | 各 2 秒以内 |
| `check_manual_c_examples_windows.py --require-compile` | 合格 | 5 秒 |
| `scripts/windows/tests` の自己テスト | 合格。95 件、うち 2 件は skip | 61 秒（同時に流した） |
| `scripts/common/tests` の `test_warning_settings.py`・`test_no_artifact.py` | 合格。14 件 | 8 秒 |
| Android・iOS・macOS の照合器 | 合格。FAIL 0 | - |
| 公開面の比較（`check_api.py windows`） | 流していない。Mac でしか流せない | - |

- 基準（2026-09-23）との違いは、W1・W2 と同じ `ClearUnpinned_RemovesTheUnpinnedItems` の `NotExecuted` と、足した単体テスト 22 件だけ。基準は取り直していない
- **全件は 1 回目に、UI テスト 6 件が失敗した。** 製品の不具合ではなく、UI テストとサンプルの表示文に N1 の前の番号が残っていた（3.3 の 2）。直して流し直し、合格した
- ASan はその直しの前に流した。後から変わったのはサンプル、UI テスト、行末だけで、製品のコードは同じ。記録は無効なので、リリース用は W5 で取る
- 環境は W2 と同じ（Windows 11 Home 26H2 ビルド 26300.10251、Visual Studio 17.14.16、MSVC 14.44.35207）

この PC だけで失敗する自己テスト。W3 の変更が原因のものは無い。Mac で流して確かめてほしい。

| テスト | 失敗 | 理由 |
|---|---|---|
| `test_check_c_abi_contract_ios` / `_mac` / `_android` | 5 / 7 / 2 件 | 偽の `nm` が Windows で動かない。道の区切りが `\` になる |
| `test_check_c_names` | 1 件 | 道の区切りが `\` になる |
| `test_feature_names`、`test_test_feature` | 2 / 15 件 | `fcntl` が無い。Python 3.9 に `enterContext` が無い |
| `test_maintaining` | 1 件 | `android/local.properties` が無い（W2 と同じ） |

### 3.2 直したもの

| 項目 | コミット | 直したこと |
|---|---|---|
| N1 | `3fa9caa0` | 番号を共通の表に合わせた。版を 3.0.0、`NATIVETOOLKIT_ABI_VERSION` を `"2"` にした。返さない番号に非推奨の印を付けた。Windows の番号も `c_abi_error_numbers.json` と照らす |
| N20 | `0e1a34ca` | `DFLLog`・`ToWString`・`ConcatWStrings` を消した |
| N4 | `9f7fdbca` | 普段のログは `NATIVE_TOOLKIT_LOG=debug` のときだけ、エラーはいつも出す。Alert の本文、通知の中身、クリップボードの中身、例外の文は、どちらでも出さない。番兵の値のテスト（`LogTest`、11 件）と、ソースの検査（`test_debug_log.py`）を足した |
| N11 | `75a15a73` | `/W4` と `/WX` を `windows/Warnings.props` の 1 か所に置き、7 つの `.vcxproj` が読む。C# の UI テストも警告をエラーにした。ただし NuGet の脆弱性の警告（NU1901〜NU1904）は止めない。新しい情報が出た日に、コードを変えなくても組めなくなるため |
| N17 | `817ba8e9` | 本物の Win32 と COM のダイアログを、見えないデスクトップで動かすテスト（`DialogWin32Test`、6 件、約 5 秒）を足した。UI テストの固定の待ちを、印を待つ形に替えた |
| 構造体の大きさ | `58534d26` | 初めて出た大きさを `StructFirstSize.h` に数字で書いた。表に無い構造体は組めない。今ある構造体は 1.15.0 から大きさが変わっていない |

- N17 で残した固定の待ち: サンプルの「Delayed Worker Check」の 5 秒（画面の機能そのもの）。条件を見ながら繰り返す短い待ちもそのまま

### 3.3 作業中に足した 2 つ

1. **`systemCode` を、OS の値が無いときは 0 にした**（利用者が決定、2027-01-02。`bb878120`）。`Error.h` と `Common.h` は「無いときは 0」と言うが、クリップボードと通知はライブラリ自身の番号を入れていた。N1 で番号が変わるとこの値も変わるので、3.0.0 で説明に合わせた。クリップボードの C ABI のメモリ不足は、Dialog・Notification と同じ `NTK_SYSTEM_CODE_E_OUTOFMEMORY` にした
2. **サンプルと UI テストに残っていた古い番号を直した**（`a59e9e39`）。N1 の直し漏れ。`scripts/windows/tests/test_written_error_numbers.py` を足し、書いてある「名前(番号)」を共通の表と照らす

### 3.4 動きが変わったもの（移行の手引きとガイドへ）

| 対象 | 変更前 | 変更後 |
|---|---|---|
| エラーの番号（C と C++） | Windows だけの番号 | 4 つの OS で共通の番号（下の表） |
| C ABI のメモリ不足（Dialog） | `NTK_DIALOG_ERROR_UNKNOWN` | `NTK_DIALOG_ERROR_OUT_OF_MEMORY` |
| C ABI のメモリ不足（Notification） | `NTK_NOTIFICATION_ERROR_HRESULT_FAILURE` | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` |
| `systemCode`・`ntk_last_system_code()`（Clipboard・Notification）で、OS の値が無い失敗 | ライブラリ自身のエラーの番号 | 0 |
| 同じ値で、クリップボードの C ABI がメモリ不足のとき | `8`（古い `OUT_OF_MEMORY` の番号） | `0x8007000E`（`NTK_SYSTEM_CODE_E_OUTOFMEMORY`） |
| 普段のログ | いつも出る | 環境変数 `NATIVE_TOOLKIT_LOG=debug` のときだけ出る |
| エラーのログ | いつも出る | いつも出る（変わらない） |
| ログの中の、Alert の本文と通知の文 | 出る | 出ない |
| 予約した通知の警告 | 5 分より先の予約で出る | 時刻が過ぎた予約でだけ出る |
| アプリが自分の `DLog` を持つとき（静的ライブラリ） | ライブラリのログがアプリの `DLog` に流れる、またはリンクに失敗する | 互いに関係しない |
| 構造体の `struct_size` | 今の大きさより小さいと断る | 初めて出た大きさから受け取る（今は同じ大きさなので、見える違いは無い） |

番号が変わった名前。`INVALID_PARAMETER`（Dialog・Clipboard）と `NOT_INITIALIZED`（Clipboard）は変わらない。

| 機能 | 名前: 前 → 後 |
|---|---|
| Dialog | `CANCELED` 2 → 6、`BUFFER_TOO_SMALL` 3 → 11、`SYSTEM_ERROR` 4 → 12、`UNKNOWN` 5 → 4 |
| Notification | `NOT_INITIALIZED` 1 → 2、`DISABLED` 2 → 21、`INVALID_PAYLOAD` 3 → 22、`PROGRESS_NOT_FOUND` 4 → 23、`HRESULT_FAILURE` 5 → 24、`BADGE_FAILED` 6 → 25、`INVALID_PARAMETER` 7 → 1、`NOT_SUPPORTED` 8 → 3 |
| Clipboard | `BUSY` 3 → 32、`EMPTY` 4 → 33、`FORMAT_UNAVAILABLE` 5 → 34、`INVALID_DATA` 6 → 35、`BUFFER_TOO_SMALL` 7 → 36、`OUT_OF_MEMORY` 8 → 5、`ACCESS_DENIED` 9 → 37、`HISTORY_DISABLED` 10 → 38、`ITEM_DELETED` 11 → 39、`MONITOR_REGISTER_FAILED` 12 → 40、`PARTIAL_STATE` 13 → 41、`WRONG_THREAD` 14 → 42、`CANCELED` 15 → 27、`NOT_SUPPORTED` 16 → 3、`NOT_FOREGROUND` 17 → 43、`WRONG_APARTMENT` 18 → 44、`UNKNOWN` 19 → 4 |

古い番号の多くは別の意味で使い直されている（Dialog の 5 は、前が `UNKNOWN`、今が `OUT_OF_MEMORY`）。数字を直に書いたアプリは、組み直しても黙って誤るので、手引きでは名前を使うように書くのがよい。

### 3.5 見つけて、直していないもの

| もの | 影響 | 推奨 |
|---|---|---|
| `ShowMultiFolderDialog` は、成功したときとバッファーが足りないときに `pFileOpen` を解放しない | 呼ぶたびに COM のオブジェクトが 1 つ残る | 直す。小さく、公開の動きも変わらない |
| MSIX のアプリで、通知のハンドラーが `winrt::hresult_error` 以外の例外を投げると、ログを残さず C++/WinRT の層に渡る | 原因が分からない。MSIX でないアプリでは、受け止めてログに残す | MSIX でない側に合わせる |
| `agent-rules/workflows/design-sample-app/workflow.md` の 78 行が、`DLog`/`DFLog` の例に `common.h` を挙げている | 手順を読む人が、無いヘッダーを探す | Mac の側で直す |

### 3.6 Mac の側に渡すもの

- 公開面の比較と、4 つの OS の照合器・自己テストを流す
- macOS のヘッダー 4 つ（`Clipboard.h`・`Dialog.h`・`Notification.h`・`Share.h`）の**コメントだけ**を直した。番号の説明を Windows も含む形にした。文書を組み直すときに出る
- 3.4 を `migrate-3-0.md` とガイドに入れる。ガイドにログの出し方（`NATIVE_TOOLKIT_LOG=debug`）を足す
- 項目の表の N1・N4・N11・N17・N20 と構造体の大きさを済みにし、3.5 の 3 つを足すかを決める

尋ねたいこと:

| 問い | 推奨 | 理由 |
|---|---|---|
| 3.5 の初めの 2 つを、いつ直すか | W4 の最初に、1 つ 1 コミットで直す | W4 は通知のテストを足すので、同じ所を見る。1.16.0 に間に合い、全件も W4 で 1 回流せば済む |

## 4. W4: 通知の自動テスト、CI、UI テストの場所（2027-01-02）

`c6d46518` から始めた。Windows App SDK は 2.7.2 のまま。

### 4.1 流したもの

この PC:

| コマンド | 結果 | 時間 |
|---|---|---|
| `test_windows.ps1`（全件。オプションなし） | 合格。終わりの値 0。単体テスト 435 件、smoke 2 件、UI 91 件中 90 件が合格し、1 件が `NotExecuted`（合わせて 527 件合格） | 8 分 26 秒 |
| `test_windows.ps1 -Asan` | 合格。437 件、報告 0 件 | 2 分 55 秒 |
| `check_windows_packages.ps1`（3.0.0 の nupkg、v143、`-OverwriteClipboard`） | 合格。4 つのアプリが組めて動いた | 約 1 分 |
| 照合器 3 本、`check_manual_c_examples_windows.py --require-compile` | 合格。FAIL 0 | 1 分以内（自己テストと同時に流した） |
| `scripts/windows/tests` の自己テスト | 合格。97 件、うち 2 件は skip | 67 秒（同時に流した） |
| `test_warning_settings.py`・`test_no_artifact.py` | 合格。15 件 | 12 秒 |

GitHub の runner（`.github/workflows/windows.yml`、`af3c010f`）:

| ジョブ | image | 結果 | 時間 |
|---|---|---|---|
| `tests` | `windows-2022`（20261213.394.1、Visual Studio 17.14.46） | 合格。単体テストと C ABI のテスト 435 件、smoke 2 件 | 3 分 47 秒 |
| `package` | 同じ | 合格。nupkg 2 つ | 2 分 29 秒 |
| `consumer` | `windows-2025-vs2026`（20261213.340.1） | 合格。4 つのアプリ | 1 分 21 秒 |

- 基準との違いは、W1〜W3 と同じ `ClearUnpinned_RemovesTheUnpinnedItems` の `NotExecuted` と、足したテストだけ。基準は取り直していない
- 全件の記録は「流れている間に 2 つのファイルが変わった」で無効になった（CI の直しと重なった）。全件の後に変えた製品のコードは無く、単体テスト 1 件の道の比べ方、nupkg の確かめのスクリプト、ワークフローだけを変えた。変えた単体テストは ASan の構成と CI で通った。リリース用の記録は W5 で取る
- この PC だけで失敗する自己テストは 3.1 の表と同じ（`test_feature_names` 2 件、`test_test_feature` 15 件、`test_maintaining` 1 件を流して確かめた）。CI では `script-tests` が流すので、PR で確かめてほしい
- 環境は W3 と同じ（Windows 11 Home 26H2 ビルド 26300.10251、Visual Studio 17.14.16、MSVC 14.44.35207）

### 4.2 直したもの

| # | コミット | 直したこと |
|---|---|---|
| 1 | `cb9c3dae` | `ShowMultiFolderDialog` の漏れ。COM のポインターを `ComPtr` にし、アパートメントを持つ物をその前に宣言した。どの道でも `CoUninitialize` より前に解放される。偽の `IFileOpenDialog` で、残った数を数えるテストを足した（直す前は落ちる） |
| 2 | `fdfa541b` | MSIX のアプリのハンドラーの例外を、すべて受け止めてログに残す。例外の文は出さない |
| 3 | `2c532388` | 通知の失敗で、OS の `HRESULT` を `systemCode`・`ntk_last_system_code()` に入れる。無いときは 0 |
| 4 | `b1e1b3e0` | 4 つのログの関数を `noexcept` にし、書けない行は捨てる |
| 5 | `124b0bb8` | debug のログに道を出さない。アイコンは有無だけ。ショートカットの道と、`LocalServer32` に書く exe の道も消した。`windows.md` の表と `test_debug_log.py` に「パス」を足した |
| 6 | `166c8568` | サンプルは、捨てた完了を要求の番号付きでログに書く。UI テスト 2 件は、前の要求そのものの完了を待って数える |

- 3 は、依頼の `HResultFailure` に加えて `BadgeFailed` にも `HRESULT` を入れた。`Error.h` が、どの失敗でも `systemCode` を約束しているため
- 6 は、完了を 2 回届ける変異で 2 件とも落ちた。**前のページの完了を新しいページに渡す変異では落ちなかった。** 完了が、次のページが開く前に届くため。このテストが見るのは「2 回届かない」と「前の要求の完了を 1 回だけ捨てる」まで
- CI で見つけたテストの直し（`371f1a48`）: 一時フォルダーの名前が短い形（`RUNNER~1`）だと、`Test_EveryFileDialog_ReturnsWhatWasPicked` が落ちた。製品の不具合ではない

### 4.3 通知の活性化の自動テスト（`c7a11fb1`）

**物理のクリックは要らなかった。** 通知センターのボタンを UI Automation で押すと、パッケージ化しないアプリにも届く。

- `windows/WindowsLibraryNotificationProbe`: パッケージ化しない小さなアプリ。静的ライブラリだけをリンクし、通知を 1 つ出して、ハンドラーに届いたものを書く。画面は無い
- `NotificationActivationTests` の 2 件（各 4〜5 秒）:
  - アプリが動いているとき: そのプロセスに `{"action":"open"}` がちょうど 1 回届く。別のプロセスは起きない
  - アプリが終わっているとき: Windows がアプリを起こし、ちょうど 1 回届く
- 過去の 2 つの不具合を戻すと落ちることを見た
  - `CustomActivator` を書かない（2026-09-27 の不具合）: 2 件とも「届かない」で落ちる
  - コールドスタートで空の `{}` を余分に届ける（2026-09-30 の不具合）: コールドスタートの方が「2 回」で落ちる
- アプリの登録（レジストリ、スタートメニューのショートカット）と、Windows が残す通知の設定は、テストが始めと終わりに消す。流した後に残っていないことを見た
- `test_windows.ps1` は、サンプルの `.sln` を全部組むようにした。中身はサンプル、ライブラリ、このアプリだけ

[windows-architecture の README](../../windows-architecture/README.md) の「次にすること」の 1 は、これで済み。

### 4.4 CI と、新しい Toolset での確かめ（`148624fb`、`9bb068fd`、`af3c010f`）

`.github/workflows/windows.yml`。action はほかのワークフローと同じ SHA で固定し、権限は `contents: read` だけ。始まる条件は、Windows に関わるパスの `pull_request` と、`feature/NTKIT-20-windows` への push。

| 確かめたこと | 結果 |
|---|---|
| 新しい Toolset のある image | `windows-2025-vs2026`（`windows-latest` と `windows-2025` も今はこれ）。Visual Studio Enterprise 2026 18.13、Toolset **v145**、**MSVC 14.52.37025** |
| v143 で組んだ `NativeToolkit` を v145 の C++ のアプリに入れる | Debug・Release とも組めて動いた。文字列、`vector`、`std::function` を両方向に渡した |
| `NativeToolkit.CApi` を v145 の C のアプリに入れる | Debug・Release とも組めて動いた（`smoke.c` を使った） |

- Mac の側の推奨どおり、1 回で終わらせず CI に残した。手元でも `scripts/windows/check_windows_packages.ps1 -Packages <フォルダー> [-Toolset v145]` で流せる。`windows/WindowsLibraryPackageConsumer` がそのアプリで、`NativeToolkit` の 2 つは手元のフォルダーからしか取らない（`nuget.config`）
- Windows App Runtime は、復元した NuGet の中の MSIX から入れる。別のダウンロードは要らない
- **checkout の step だけ `core.protectNTFS` を切った。** `docs/` に `:` を含む名前があり、取り出さなくても git が止まるため。この step の外には効かない
- リリースの PR は、変わるファイルが 3,000 を超えると `paths` の見る範囲から外れ、始まらないことがある（`site-build.yml` の説明と同じ）。それまでの PR で流れているので、条件は変えていない

### 4.5 UI テストを流す場所（P5）の下調べ

試しのワークフローを 2 回流して、消した。1 回目は、画面が 1024×768 と小さくてボタンが押せず、Windows 11 では初めてのサインインの画面（プライバシーの設定）が前に残っていた。2 回目は、画面を 1920×1080 にし、その画面を閉じてから流した。下は 2 回目の件数。

| 機能 | `windows-11-arm`（Windows 11） | `windows-2025-vs2026`（Server 2025） |
|---|---|---|
| クリップボード（50 件） | 合格 49、失敗 0、流さない 1 | 合格 42、失敗 7、流さない 1 |
| ダイアログ（14 件） | 合格 14 | 合格 14 |
| 通知（25 件） | 合格 7、失敗 18 | 合格 7、失敗 18 |
| 起動など（2 件） | 合格 2 | 合格 2 |
| 合わせて（91 件） | **合格 72、失敗 18、流さない 1** | 合格 65、失敗 25、流さない 1 |

- 流さない 1 件は、クリップボードの履歴を消すテスト（`-IncludeDestructive` が要る）
- 通知の失敗 18 件は、両方とも同じもの。**MSIX のサンプルで、通知の設定が読めない（`-1`）**。runner のプロセスは管理者で動いていて、管理者で動くアプリの通知を Windows App SDK が支えていないのが原因と見ている。確かめてはいない
- 通知の合格 7 件には、4.3 の活性化の 2 件とバッジの 2 件が入る
- Server のクリップボードの失敗 7 件は、履歴が有効にならないため
- かかった時間は、組み立て約 4 分、テスト 8〜9 分（2 つを同時）
- サンプルは x64 のまま、Arm の Windows のエミュレーションで動く。UI テストの方だけ `PlatformTarget=AnyCPU` で組んだ

**推奨: クリップボード、ダイアログ、通知の活性化の 65 件を `windows-11-arm` で流し、MSIX の通知は今のまま手元の PC で流す。** 理由: Mac の側の案の「流せた機能だけを移す」に当たり、費用が要らず、Windows 11 の上で流れる。手元に残るのは、通知の残りと履歴を消すテスト。Hyper-V の VM は、残りが負担になるまで要らない。

ただし、移す前に 4.7 の C++/WinRT の版をそろえる必要がある。試しでは、runner の Windows SDK の C++/WinRT を、サンプルと同じ版に置き換えて組んだ。

### 4.6 動きが変わったもの（移行の手引きとガイドへ）

| 対象 | 変更前 | 変更後 |
|---|---|---|
| 通知の失敗の `systemCode`・`ntk_last_system_code()`（`HResultFailure`、`BadgeFailed`） | いつも 0 | OS が返した `HRESULT`。無いときは 0 |
| MSIX のアプリのハンドラーが投げた例外（`winrt::hresult_error` 以外） | ログ無しで Windows App SDK の層に渡る | 受け止めて、エラーのログに 1 行残す（例外の文は出さない） |
| debug のログの中の、アイコン・ショートカット・exe の道 | 出る | 出ない（アイコンは有無だけ） |
| メモリが足りず、ログの 1 行を作れないとき | 例外を投げる（`noexcept` の中ならアプリが終わる） | その行を捨てる |
| `ShowMultiFolderDialog`（C++ の `ShowPickFolders`） | 呼ぶたびに COM の物が 1 つ残る | 残らない |

### 4.7 見つけて、直していないもの

| もの | 影響 | 推奨 |
|---|---|---|
| **配る静的ライブラリの C++/WinRT の版が、組んだ PC の Windows SDK で決まる。** `WindowsLibrary.vcxproj` は、固定した NuGet（2.0.250303.1）ではなく Windows SDK の中のヘッダーを使う。今のこの PC では同じ版だが、runner の SDK は 2.0.250303.5 だった | C++/WinRT は版が違うとリンクを止める（LNK2038）。C++/WinRT を使うアプリは、ライブラリと**同じ版**でないと組めない。runner ではサンプルがこれで組めなかった。リリース用の PC の SDK を更新すると、配布物の版も黙って変わる | 2 つに分ける。(a) W5 で配布物を組む前に、ライブラリも NuGet の 2.0.250303.1 を使うようにして、版を固定する。(b) 求める版をガイドの `index.md` に書く（今は v143・C++20・`/MD`・x64 だけ）。C ABI の DLL は関係しない |
| `WindowsLibraryCApi.rc` の版が 2.0.0 のまま。組むスクリプトが、流すたびにヘッダーの版（3.0.0）へ書き換える | 配布物の版は正しい。スクリプトを通さずに組んだ DLL だけが 2.0.0 と名乗る。W5 で配布物を組むと、このファイルが変わる | W5 の配布物を組む前に 3.0.0 にしてコミットする。組んだ後に `windows/` を変えずに済む |

### 4.8 Mac の側に渡すもの

- PR で `windows` と `script-tests` が通ることを見る
- 4.6 を `migrate-3-0.md` とガイドに入れる
- 項目の表: 通知の自動テストと CI（I）を済みにし、P5 に 4.5 の結果を写す。4.7 を足すかを決める
- [windows-architecture の README](../../windows-architecture/README.md) の「次にすること」の 1 と 2 を済みにする

尋ねたいこと:

| 問い | 推奨 | 理由 |
|---|---|---|
| UI テストをどこで流すか（P5） | 4.5 のとおり、65 件を `windows-11-arm` に移し、残りは手元で流す | 費用が要らない。流せることを実際に見た |
| 移すのをいつにするか | 1.16.0 の後 | W5 の後はソースを変えられない。4.7 の (a) が先に要る。手元の全件は 8 分台で、今は負担が小さい |
| 4.7 の (a) をいつ直すか | W5 の初め、配布物を組む前 | 3.0.0 で配る静的ライブラリの版が決まる時。組み方だけの変更で、今の PC では版は変わらない |
