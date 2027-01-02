# 段階 W（1.16.0 に入れる Windows の作業）の結果

- 依頼: [Windows 端末の agent への依頼（段階 W）](../plans/2026-12-29-windows-agent-tasks-w.md)
- ブランチ: `feature/NTKIT-20-windows`
- 段ごとに節を足す。今あるのは W1 と W2

| 段 | 状態 |
|---|---|
| W1 | 済み（2027-01-02）。すべて合格。今の失敗は無い |
| W2 | 済み（2027-01-02）。Windows App SDK 2.7.2 で、全件と ASan が合格した |
| W3〜W5 | まだ。Mac の側が W2 を受け取ってから W3 に進む |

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
