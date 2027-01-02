---
title: "Windows"
sidebar:
  order: 1
translation:
  intro: "d598026a"
---

<!-- id: supported-platform-windows-x64-win-x64 src: 498177aa -->
## 対応プラットフォーム: Windows x64（win-x64）

Windows ライブラリは、1 つの実装を 2 つの NuGet パッケージとして配布します。呼び出し方に合う方を入れてください。両方入れても構いません。

| パッケージ | 対象 | 内容 |
|---|---|---|
| `NativeToolkit` | C++ から呼ぶ場合 | C++ API の公開ヘッダー（`NativeToolkit/`）と静的ライブラリ |
| `NativeToolkit.CApi` | C から、また他の言語から呼ぶ場合 | C ABI の公開ヘッダー（`NativeToolkitC/`）、`NativeToolkitC.dll`、その import ライブラリ |

`NativeToolkit` は MSVC v143、`/std:c++20`、DLL ランタイム（`/MD`、`/MDd`）、x64 で作った静的ライブラリです。これらの設定が異なるプロジェクトは LNK2038 でリンクに失敗します。`NativeToolkit.CApi` にはこの制約はありません。ヘッダーが C99 だけで書かれているためです。

どちらも `Microsoft.WindowsAppSDK.Foundation` と `Microsoft.WindowsAppSDK.Runtime` の 2.7.2 に依存しており、NuGet が一緒に復元します。WinUI 3 など、Windows App SDK のほかの部分も使うアプリでは、`Microsoft.WindowsAppSDK` 2.7.2 を自分で追加してください。

通知を使うには、アプリを動かす PC に Windows App Runtime 2.7.2 またはそれより新しい 2.x が必要です（[インストーラー](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/downloads)）。パッケージ識別子を持たないアプリでは、`Microsoft.WindowsAppRuntime.Bootstrap.dll` を実行ファイルの隣に置く必要もあります。

ライブラリのマイナーバージョンで、エラーと enum の値が増えることがあります。それらに対する `switch` には `default` の分岐を書いてください。[Versions and support](../../spec/versions.md)（英語）を参照してください。

1. `windows-native-toolkit-{{lib.windows}}.nupkg` と `windows-native-toolkit-capi-{{lib.windows}}.nupkg` を `C:\packages` にコピーします。
2. Visual Studio 2022 を起動し、**ツール** → **オプション** → **NuGet パッケージ マネージャー** → **パッケージ ソース** を開きます。
3. 右上の **+** を押し、次の内容を入力します。
   - 名前: LocalPackages
   - ソース: C:\packages  
     入力後、**更新** ボタンを押して保存します。
4. 対象のソリューションを開きます。
5. **ソリューション エクスプローラー** でプロジェクトを右クリックし、**NuGet パッケージの管理** を選択します。
6. 右上の **パッケージ ソース** を **LocalPackages** に切り替えます。
7. 検索欄で **NativeToolkit** または **NativeToolkit.CApi** を検索し、**インストール** をクリックします。
8. ライセンス確認が表示された場合は承諾し、インストール完了です。

<!-- id: debug-log src: e9d5fc9d -->
### デバッグログ

ライブラリは、警告とエラーをデバッガーの出力に書き込みます。Visual Studio の **出力** ウィンドウか [DebugView](https://learn.microsoft.com/en-us/sysinternals/downloads/debugview) で見られます。受け取った呼び出しも見るには、環境変数 `NATIVE_TOOLKIT_LOG` を `debug` にしてアプリを起動します。ビルドし直す必要はありません。

```powershell
$env:NATIVE_TOOLKIT_LOG = "debug"
.\MyApp.exe
```

クリップボードの内容、アラートの本文、通知の文言と引数と返信は記録されません。出るのは、多くても長さや件数だけです。ダイアログのタイトル、通知のタグとグループ、クリップボードの形式の名前は記録されます。
