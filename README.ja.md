# native-toolkit

ネイティブアプリから利用できる、クロスプラットフォームのネイティブ機能ツールキットです。

- Android: Kotlin の API と、その上の C ABI
- iOS: Swift の API と、その上の C ABI
- macOS: Swift の API と、その上の C ABI
- Windows: C++ の API と、その上の C ABI

OS ごとの機能の一覧は、[マニュアル](https://kimjh4941.github.io/native-toolkit/latest/ja/)を参照。

> 目的: ネイティブアプリから、各 OS の標準機能を一貫した呼び方で利用できるようにする。

他言語 README:

- English: [README.md](README.md)
- Korean: [README.ko.md](README.ko.md)

## はじめに（最短）

1. [最新のリリース](https://github.com/kimjh4941/native-toolkit/releases/latest)から対象 OS の zip をダウンロード（[配布物](#配布物)）。
2. 組み込み手順は、[マニュアル](https://kimjh4941.github.io/native-toolkit/latest/ja/)の対象 OS のガイドを参照。
3. API 仕様は、マニュアルのサイドバーの「API リファレンス」から開く。

## ドキュメント

- 最新版: [日本語](https://kimjh4941.github.io/native-toolkit/latest/ja/) / [English](https://kimjh4941.github.io/native-toolkit/latest/) / [한국어](https://kimjh4941.github.io/native-toolkit/latest/ko/)
- [版の一覧](https://kimjh4941.github.io/native-toolkit/)
- このリポジトリにあるマニュアルの原稿: [日本語](website/src/content/docs/ja/index.md) / [English](website/src/content/docs/index.md) / [한국어](website/src/content/docs/ko/index.md)。読むにはサイトを使う（GitHub の上では画像が出ない）

1.15.0 までのドキュメントは [docs/](docs/README.md) にある。

## バージョン

- [最新のリリース](https://github.com/kimjh4941/native-toolkit/releases/latest)
- このソースが説明しているリリースと、OS ごとのライブラリの版: [website/release.json](website/release.json)

## 対応 OS

- Android 12 以降
- iOS 18 以降
- Windows 11 以降
- macOS 15 以降

版の番号が約束することと、直しを出すリリース: [Versions and support](https://kimjh4941.github.io/native-toolkit/latest/spec/versions/)（英語）

不具合を見つけたら [Issue を開く](https://github.com/kimjh4941/native-toolkit/issues/new/choose)。脆弱性は Issue に書かず、[SECURITY.md](SECURITY.md)（英語）の方法で知らせる。

## 配布物

1.16.0 から、[リリース](https://github.com/kimjh4941/native-toolkit/releases)に、`android`・`ios`・`mac`・`windows` ごとの `native-toolkit-<version>-<os>.zip`、iOS と macOS のデバッグシンボル、確かめるための `SHA256SUMS` が付く。同じファイルは、このリポジトリの `dist/<version>/<os>/` にもある（1.15.0 まではここだけ）。

ライブラリの版は OS ごとに持つ。

- Android:
  - `android-native-toolkit-<library version>.aar`（Kotlin API）
  - `android-native-toolkit-capi-<library version>.aar`（C ABI）、ヘッダーは `include/NativeToolkitC/`
- iOS:
  - `ios-native-toolkit-<library version>.xcframework`（Swift API）
  - `ios-native-toolkit-capi-<library version>.xcframework`（C ABI）、ヘッダーは `include/NativeToolkitC/`
- macOS:
  - `mac-native-toolkit-<library version>.xcframework`（Swift API）
  - `mac-native-toolkit-capi-<library version>.xcframework`（C ABI）、ヘッダーは `include/NativeToolkitC/`
- Windows:
  - `windows-native-toolkit-<library version>.nupkg`（C++ API）
  - `windows-native-toolkit-capi-<library version>.nupkg`（C ABI）

## 収録モジュール（概要）

### Android

- `android/android_library`
  - 中核: `AndroidDialogFragment` / Android 通知 API / `ShareUseCases` / `ClipboardUseCases`
  - 対応: Simple / Confirm / Single Choice / Multi Choice / Text Input / Login / Notification / Share / Clipboard
  - Doc: Dokka

- `android/android_library_capi`（AAR `android-native-toolkit-capi` の `libntk.so`）
  - Kotlin の API の上の汎用の C ABI: `ntk_*` 関数、UTF-8 の文字列、不透明なハンドル
  - ヘッダ: `android/android_library_capi/src/main/cpp/include/NativeToolkitC/`
  - C、C++、C#、Rust などの言語向け

### iOS

- `ios/IosLibrary`
  - 中核: `IosDialogManager` / `IosNotificationManager` / `IosShareManager` / `IosClipboardManager`
  - 対応: Alert / Confirm / Destructive / ActionSheet / TextInput / Login / Notification / Share / Clipboard
  - Doc: DocC

- `ios/IosLibraryCApi`（XCFramework `ios-native-toolkit-capi` の `IosLibraryCApi.framework`）
  - Swift の API の上の汎用の C ABI: `ntk_*` 関数、UTF-8 の文字列、不透明なハンドル
  - ヘッダ: `ios/IosLibraryCApi/include/NativeToolkitC/`
  - Doc: Doxygen（`ios/IosLibraryCApi/Doxyfile`）
  - C、C++、C#、Rust などの言語向け

### macOS

- `mac/MacLibrary`
  - 中核: `MacDialogManager` / `MacNotificationManager` / `MacShareManager` / `MacClipboardManager`
  - 対応: Alert / File / MultiFile / Folder / MultiFolder / Save / Notification / Share / Clipboard
  - Doc: DocC

- `mac/MacLibraryCApi`（XCFramework `mac-native-toolkit-capi` の `MacLibraryCApi.framework`。macOS 2.0.0 から）
  - Swift の API の上の汎用の C ABI: `ntk_*` 関数、UTF-8 の文字列、不透明なハンドル
  - ヘッダ: `mac/MacLibraryCApi/include/NativeToolkitC/`
  - C、C++、C#、Rust などの言語向け

### Windows

- `windows/WindowsLibrary`（`WindowsLibrary.vcxproj`、静的ライブラリ）
  - C++ API: `NativeToolkit::Dialog`、`NativeToolkit::Notification`、`NativeToolkit::Clipboard`
  - ヘッダ: `windows/WindowsLibrary/include/NativeToolkit/`
  - ネイティブの C++ アプリは `windows/WindowsLibrary/build/NativeToolkit.WindowsLibrary.props` でリンクする
  - Doc: Doxygen（`windows/WindowsLibrary/Doxyfile`）

- `windows/WindowsLibraryCApi`（DLL、`NativeToolkitC.dll`）
  - C++ API の上の汎用の C ABI: `ntk_*` 関数、UTF-8 の文字列、不透明なハンドル
  - ヘッダ: `windows/WindowsLibraryCApi/include/NativeToolkitC/`
  - C#、Rust、Python などの言語向け
  - Doc: Doxygen（`windows/WindowsLibraryCApi/Doxyfile`）

## リポジトリ構成

```text
android/
  android_library/
  android_library_capi/
  AndroidLibraryExample/

ios/
  IosWorkspace.xcworkspace  # 下の 3 つのプロジェクトを開く
  IosLibrary/
  IosLibraryCApi/
  IosLibraryExample/

mac/
  MacWorkspace.xcworkspace  # 下の 3 つのプロジェクトを開く
  MacLibrary/
  MacLibraryCApi/
  MacLibraryExample/

windows/
  WindowsLibrary/           # C++ API（静的ライブラリ）
  WindowsLibraryCApi/       # C ABI（DLL）
  WindowsLibraryExample/

website/                    # 文書のサイト（マニュアルの原稿と、公開する道具）

manual/
  <version>/                # 1.15.0 まで

docs/
  <version>/                # 1.15.0 まで
  latest/
```

## 必要環境

- Android: Gradle の起動に JDK 17 以降（ビルドに使う JetBrains Runtime 21 は Gradle が用意） / Android SDK / Android Studio
- iOS: ソースからライブラリをビルドするには Xcode 26.4 以降（Swift 6.3）が必要です。ビルド済みの framework を使うアプリはマニュアルを参照してください（Xcode 26.3 以降。C ABI だけを使うアプリは Xcode 26 のどれでも可）
- macOS: ソースからライブラリをビルドするには Xcode 26.4 以降（Swift 6.3）が必要です
- Windows: Visual Studio 2022（C++）

## ビルド（配布物作成）

`<version>` にリリースの版、`<library version>` にライブラリの版を入れる。

```bash
# Android AAR（全モジュール）
./scripts/android/build_android_library_aar.sh -b release -m android_library -m android_library_capi -v "<library version>" -r "<version>" --m2

# iOS XCFramework（全モジュール）。Xcode 26.4 以降が必要。DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer で選択
./scripts/ios/build_ios_library_xcframework.sh -c release -m IosLibrary -m IosLibraryCApi -v "<library version>" --output-dir dist/"<version>"/ios

# macOS XCFramework（全モジュール）。Xcode 26.4 以降が必要。DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer で選択
./scripts/mac/build_mac_library_xcframework.sh -c release -m MacLibrary -m MacLibraryCApi -v "<library version>" --output-dir dist/"<version>"/mac

# Windows（2 つのライブラリ、ヘッダ、NuGet パッケージ）。Windows で実行
./scripts/windows/build_windows_library_dll.ps1 -c release -v "<library version>" -r "<version>" -Package
```

## API リファレンス

API リファレンスは文書のサイトの一部で、リリースごとに 1 式あります。GitHub Actions がソースから（Dokka、DocC、Doxygen で）作り、マニュアルと一緒に公開します。リポジトリには置きません。`docs/<version>/` と `manual/<version>/` は、1.15.0 までの文書を公開したときのまま残したものです。

Mac で作るには:

```bash
# 1 つだけ作り、変更の結果を見る（道は website/api-roots.json にあります）
python3 -I website/scripts/build_api.py make --version "<version>" --only ios/swift --any-tools --out /tmp/api
```

`--only` と `--any-tools` を付けなければ、`website/api-tools.json` に書いた版の Xcode と Doxygen で、すべてを作ります。サイトの道具の一覧は [scripts/README.md](scripts/README.md) にあります。

## Native 連携の参照先

- Android: `android/android_library/MODULE.md`
- iOS: `ios/IosLibrary/IosLibrary/IosLibrary.docc/IosLibrary.md`
- macOS: `mac/MacLibrary/MacLibrary/MacLibrary.docc/MacLibrary.md`
- Windows: `windows/WindowsLibrary/include/NativeToolkit/`（C++ API）、`windows/WindowsLibraryCApi/include/NativeToolkitC/`（C ABI）

## Unity Native Toolkit (Unity 6)

- Unity 6 以降でネイティブ機能を提供するツールキットです。
- パッケージには Android / iOS / Windows / macOS 向けのネイティブプラグインとサンプルシーンが含まれ、各プラットフォームのネイティブ機能をシングルトン API で扱えます。
- Editor 用ウィンドウからネイティブライブラリや Gradle / Xcode 設定を追加でき、ビルド後のプロジェクト整備をワークフロー化できます。
- Repository: [unity-native-plugin](https://github.com/kimjh4941/unity-native-plugin)

## ライセンス

Apache License 2.0（詳細は `LICENSE`）。
