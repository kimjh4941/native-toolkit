# native-toolkit

ネイティブアプリから利用できる、クロスプラットフォームのネイティブ機能ツールキットです。

- Android: Kotlin の API と、その上の C ABI
- iOS: Swift の API と、その上の C ABI
- macOS: Swift の API と、その上の C ABI
- Windows: C++ の API と、その上の C ABI

OS ごとの機能の一覧は、マニュアル（`docs/<version>/manual/index.ja.md`）を参照。

> 目的: ネイティブアプリから、各 OS の標準機能を一貫した呼び方で利用できるようにする。

他言語 README:

- English: [README.md](README.md)
- Korean: [README.ko.md](README.ko.md)

## はじめに（最短）

1. 配布物を使う場合は、`dist/<version>/` から対象 OS の成果物を取得。
2. 組み込み手順は `docs/<version>/manual/index.ja.md` を参照。
3. API 仕様は `docs/<version>/`（または `docs/latest/`）の各プラットフォーム資料を参照。

例（`1.15.0`）:

- マニュアル: `docs/1.15.0/manual/index.ja.md`
- 公開ドキュメント: `docs/1.15.0/manual/`

## 詳細ドキュメント

- 最新版（日本語）: [docs/latest/manual/index.ja.md](docs/latest/manual/index.ja.md)
- 最新版（English）: [docs/latest/manual/index.md](docs/latest/manual/index.md)
- 最新版（한국어）: [docs/latest/manual/index.ko.md](docs/latest/manual/index.ko.md)

## バージョン

- 現在のリリース: 1.15.0
- 最新公開ドキュメントのバージョン: [docs/latest/VERSION.txt](docs/latest/VERSION.txt)

## 対応 OS（1.15.0）

- Android 12 以降
- iOS 18 以降
- Windows 11 以降
- macOS 15 以降

## 配布物（1.15.0）

- Android:
  - `dist/1.15.0/android/android-native-toolkit-2.0.0.aar`（Kotlin API）
  - `dist/1.15.0/android/android-native-toolkit-capi-2.0.0.aar`（C ABI）
- iOS:
  - `dist/1.15.0/ios/ios-native-toolkit-2.0.0.xcframework`（Swift API）
  - `dist/1.15.0/ios/ios-native-toolkit-capi-2.0.0.xcframework`（C ABI）、ヘッダーは `dist/1.15.0/ios/include/NativeToolkitC/`
- macOS:
  - `dist/1.15.0/mac/mac-native-toolkit-2.0.0.xcframework`（Swift API）
  - `dist/1.15.0/mac/mac-native-toolkit-capi-2.0.0.xcframework`（C ABI）、ヘッダーは `dist/1.15.0/mac/include/NativeToolkitC/`
- Windows:
  - `dist/1.15.0/windows/windows-native-toolkit-2.0.0.nupkg`（C++ API）
  - `dist/1.15.0/windows/windows-native-toolkit-capi-2.0.0.nupkg`（C ABI）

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
  generate_docc.sh

mac/
  MacWorkspace.xcworkspace  # 下の 3 つのプロジェクトを開く
  MacLibrary/
  MacLibraryCApi/
  MacLibraryExample/
  generate_docc.sh

windows/
  WindowsLibrary/           # C++ API（静的ライブラリ）
  WindowsLibraryCApi/       # C ABI（DLL）
  WindowsLibraryExample/

manual/
  <version>/

docs/
  <version>/
  latest/
```

## 必要環境

- Android: JDK 11 / Android SDK / Android Studio
- iOS: ソースからライブラリをビルドするには Xcode 26.4 以降（Swift 6.3）が必要です（1.14.0 は Xcode 26.6 でビルドしています）。ビルド済みの framework を使うアプリはマニュアルを参照してください（Xcode 26.3 以降。C ABI だけを使うアプリは Xcode 26 のどれでも可）
- macOS: ソースからライブラリをビルドするには Xcode 26.4 以降（Swift 6.3）が必要です（`dist/1.15.0/mac` の macOS 2.0.0 の framework は Xcode 26.6 でビルドしています）
- Windows: Visual Studio 2022（C++）、必要に応じて Doxygen

## ビルド（配布物作成）

```bash
# Android AAR（全モジュール）
./scripts/android/build_android_library_aar.sh -b release -m android_library -m android_library_capi -v 2.0.0 -r 1.15.0 --m2

# iOS XCFramework（全モジュール）。Xcode 26.4 以降が必要。DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer で選択
./scripts/ios/build_ios_library_xcframework.sh -c release -m IosLibrary -m IosLibraryCApi -v 2.0.0 --output-dir dist/1.15.0/ios

# macOS XCFramework（全モジュール）。Xcode 26.4 以降が必要。DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer で選択
./scripts/mac/build_mac_library_xcframework.sh -c release -m MacLibrary -m MacLibraryCApi -v 2.0.0 --output-dir dist/1.15.0/mac

# Windows C ABI（DLL、import ライブラリ、ヘッダ）
./scripts/windows/build_windows_library_dll.ps1 -c release -v 2.0.0
```

## API ドキュメント生成

- Android (Dokka)

```bash
cd android
./gradlew :android_library:dokkaGeneratePublicationHtml
```

- iOS (DocC)

```bash
cd ios
./generate_docc.sh
```

- iOS C ABI (Doxygen)

```bash
cd ios/IosLibraryCApi
doxygen Doxyfile
```

- macOS (DocC)

```bash
cd mac
./generate_docc.sh
```

- macOS C ABI (Doxygen)

```bash
cd mac/MacLibraryCApi
doxygen Doxyfile
```

- Windows (Doxygen)

```bash
cd windows/WindowsLibrary
doxygen Doxyfile
```

## ドキュメント公開（version / latest）

`docs/<version>/` を作成し、`docs/latest/` は `docs/` 配下の最大バージョンで更新されます。

```bash
./scripts/common/publish_docs.sh 1.15.0
```

既存の生成物をコピーだけする場合:

```bash
./scripts/common/publish_docs.sh 1.15.0 --skip-build
```

manual のコピー元は `manual/<version>/` です。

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
