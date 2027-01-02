# 段階 W（1.16.0 に入れる Windows の作業）の結果

- 依頼: [Windows 端末の agent への依頼（段階 W）](../plans/2026-12-29-windows-agent-tasks-w.md)
- ブランチ: `feature/NTKIT-20-windows`
- 段ごとに節を足す。今あるのは W1 だけ

| 段 | 状態 |
|---|---|
| W1 | 済み（2027-01-02）。すべて合格。今の失敗は無い |
| W2〜W5 | まだ。Mac の側が W1 を受け取ってから W2 に進む |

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
