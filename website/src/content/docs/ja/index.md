---
title: "native-toolkit マニュアル"
translation:
  intro: "13e606ce"
---

<!-- id: purpose-of-this-manual src: 68657c7a -->
## このマニュアルの目的

- 自動生成ドキュメント（Dokka / DocC / Doxygen）だけでは補いにくい、導入手順や実運用のポイントをまとめる

<!-- id: generated-documentation-api-references src: d609ffd4 -->
## 自動生成ドキュメント（API リファレンス）

- このサイトでは、サイドバーの「API リファレンス」から開きます。読んでいるマニュアルと同じ版のものです
- Android: Kotlin API は Dokka、C ABI は Doxygen
- iOS と macOS: Swift API は DocC、C ABI は Doxygen
- Windows: C++ API と C ABI のそれぞれに Doxygen

<!-- id: download src: 277bcdfa -->
## ダウンロード

1. [GitHub のリリース {{release}}](https://github.com/kimjh4941/native-toolkit/releases/tag/{{release}}) を開き、`SHA256SUMS` と、使う OS の zip をダウンロードします。zip は `native-toolkit-{{release}}-android.zip`、`-ios.zip`、`-mac.zip`、`-windows.zip` です。
2. 両方をダウンロードしたフォルダーで、zip を確かめます。`OK` と出れば正しいファイルです。

   ```bash
   # macOS
   shasum -a 256 --ignore-missing -c SHA256SUMS
   # Linux
   sha256sum --ignore-missing -c SHA256SUMS
   ```

   Windows では、PowerShell の `Get-FileHash native-toolkit-{{release}}-windows.zip` の出力を、`SHA256SUMS` の行と比べます。
3. zip を展開します。中のフォルダー（例: `native-toolkit-{{release}}-android`）が、このマニュアルの `dist/{{release}}/android/` に当たります。

同じファイルは、リポジトリの `dist/{{release}}/` にもあります。1.15.0 までのリリースには zip がないので、そのリリースのタグの `dist/` から取ってください。

<!-- id: artifact-locations-distversion src: b13a29ff -->
## 配布物の場所（`dist/<version>/`）

- Android (Kotlin API): `dist/{{release}}/android/android-native-toolkit-{{lib.android}}.aar`
- Android (C ABI): `dist/{{release}}/android/android-native-toolkit-capi-{{lib.android}}.aar`、ヘッダーは `dist/{{release}}/android/include/NativeToolkitC/`
- Android（両方の AAR、POM、Gradle Module Metadata を収めた Maven リポジトリ）: `dist/{{release}}/android/m2/`
- iOS (Swift API): `dist/{{release}}/ios/ios-native-toolkit-{{lib.ios}}.xcframework`
- iOS (C ABI): `dist/{{release}}/ios/ios-native-toolkit-capi-{{lib.ios}}.xcframework`、ヘッダーは `dist/{{release}}/ios/include/NativeToolkitC/` にもあります
- Windows (C++ API): `dist/{{release}}/windows/windows-native-toolkit-{{lib.windows}}.nupkg`
- Windows (C ABI): `dist/{{release}}/windows/windows-native-toolkit-capi-{{lib.windows}}.nupkg`
- macOS (Swift API): `dist/{{release}}/mac/mac-native-toolkit-{{lib.macos}}.xcframework`
- macOS (C ABI): `dist/{{release}}/mac/mac-native-toolkit-capi-{{lib.macos}}.xcframework`、ヘッダーは `dist/{{release}}/mac/include/NativeToolkitC/` にもあります

<!-- id: native-toolkit src: 542ef312 -->
## Native Toolkit

- native-toolkit は、各プラットフォームのネイティブ機能を統一的に扱うためのツールキットです。
- パッケージには Android / iOS / Windows / macOS 向けのネイティブプラグインとサンプルが含まれ、各プラットフォームのネイティブ機能をシングルトン API で利用できます。

<!-- id: version src: 6e78919c -->
## バージョン

<!-- id: 1150 src: b4c90a02 -->
### 1.15.0

- macOS ライブラリは 2.0.0 になりました。Swift 6 の並行処理のアノテーション、新しいエラーケース、メインキューを止めなくなったダイアログ、起動時に設定する通知の delegate、通知イベント、リクエストのキャンセル、C ABI を含みます。`UnityMacPlugin` は削除しました。[macOS ライブラリを 2.0.0 へ移行する](guide/macos/migrate-2-0.md) を参照してください。

<!-- id: 1140 src: 224e78f8 -->
### 1.14.0

- iOS ライブラリは 2.0.0 になりました。Swift 6 の並行処理のアノテーション、新しいエラーケース、起動時に設定する通知の delegate、通知イベント、リクエストのキャンセル、C ABI を含みます。[iOS ライブラリを 2.0.0 へ移行する](guide/ios/migrate-2-0.md) を参照してください。

<!-- id: 1130 src: 1ca9f0e4 -->
### 1.13.0

- Android ライブラリは 2.0.0 になりました。パッケージ名の変更、機能ごとのマネージャー、C ABI を含みます。[Android ライブラリを 2.0.0 へ移行する](guide/android/migrate-2-0.md) を参照してください。

<!-- id: supported-os-versions src: e2c95909 -->
## 対応 OS バージョン

- Android 12 以降
- iOS 18 以降
- Windows 11 以降
- macOS 15 以降

版の番号が約束すること、最低の版を上げるとき、直しを出すリリースについては、[Versions and support](spec/versions.md)（英語）を参照してください。

<!-- id: feature-list src: ba0fd084 -->
## 機能一覧

<!-- id: android src: b6d0cfe4 -->
### Android

- [ダイアログ機能](guide/android/dialog.md)
  - 基本ダイアログ
  - 確認ダイアログ
  - シングル選択ダイアログ
  - マルチ選択ダイアログ
  - 入力ダイアログ
  - ログインダイアログ
  - コルーチンで結果を待つ
  - ダイアログのキャンセル
- [通知機能](guide/android/notification.md)
  - 通知の権限（確認、リクエスト、リクエストの取り消し、設定画面を開く）
  - 通知の表示 / 更新 / 取り消し
  - 通知チャンネル管理
  - インタラクションイベント（タップ、アクション、消去）
  - 進捗通知
  - フォアグラウンドサービス通知
  - スケジュール通知
- [シェア機能](guide/android/share.md)
  - テキスト / URL シェア
  - 画像シェア
  - ファイルシェア
  - リッチプレビュー
  - カスタム Chooser Action（Android 14 以降）
  - Direct Share Target
  - コールバック付きシェア
  - 選択イベント（選ばれたアプリ）
  - 共有コンテンツの受信
- [クリップボード機能](guide/android/clipboard.md)
  - コピー（プレーンテキスト・HTML・URI・複数テキスト）
  - 機微情報コピー（プレビュー抑止、Android 13 以降）
  - 読み取り / データ有無確認 / メタデータ確認
  - クリア
  - クリップボード変更監視

上の Android の機能は、C ABI（`libntk.so` の `ntk_*` 関数）を通じて C、C++、その他の言語（C#、Rust、Dart など）からも使えます。ただし、共有コンテンツの受信はアプリ自身の Activity で行う処理のため対象外です。C の関数は各機能ページに記載しています。「ライブラリ組み込み方法」の [C ABI](guide/android/index.md#c-abi) も参照してください。

<!-- id: ios src: 1c679e8c -->
### iOS

- [ダイアログ機能](guide/ios/dialog.md)
  - 基本ダイアログ
  - 確認ダイアログ
  - ディストラクティブなダイアログ
  - アクションシート
  - 入力ダイアログ
  - ログインダイアログ
  - 1 つのリクエストに 1 つの結果（`DialogRequest`、async）
  - 表示に使うビューコントローラーの指定（presenter）
  - ダイアログのキャンセル
- [通知機能](guide/ios/notification.md)
  - 起動時に設定する delegate（以前の delegate への転送）
  - パーミッション（確認、リクエスト、許可状態、設定画面を開く）
  - 通知の表示 / 更新 / 取り消し / 削除
  - スケジュール通知（時間間隔、カレンダー、位置）
  - 添付ファイル付き通知
  - バッジ
  - カテゴリとアクション
  - 通知イベント（タップ、アクション、テキスト入力、設定アプリからのリンク）と、アプリを起動した通知
- [共有機能](guide/ios/share.md)
  - テキスト / URL 共有
  - リッチプレビュー
  - 画像 / ファイル共有（単一・複数）
  - 組み合わせコンテンツ（件名、アクティビティタイプの除外）
  - presenter と結果（シートがどのように閉じられたか）
- [クリップボード機能](guide/ios/clipboard.md)
  - コピー（プレーンテキスト、HTML、URL、画像ファイル / データ、色、カスタムデータ、複数テキスト、複数表現）
  - コピーオプション（localOnly、有効期限）
  - 追記
  - 読み取り / データ読み取り / メタデータのスナップショット
  - 名前付き・ユニークペーストボードのライフサイクル
  - 非同期ロード（テキスト / URL / 画像 / ファイル）と、個々のロードのキャンセル
  - パターン検出（11 種類）
  - クリップボード変更監視
  - システムペーストボタン（UIPasteControl）

上の iOS の機能は、C ABI（`ios-native-toolkit-capi-{{lib.ios}}.xcframework` の `ntk_*` 関数）を通じて C、C++、Objective-C、その他の言語からも使えます。ただし、システムペーストボタン、クリップボードのロードの一括キャンセル、クリップボードのタイムアウトと上限の独自指定、表示に使うビューコントローラーの指定（C ABI は前面にあるものを使います）、通知のフォアグラウンド表示オプション、仮の通知許可（provisional）、年・月・日・時・分・秒以外の日付要素を使うカレンダートリガー、一覧で取得した通知の `userInfo` は対象外です。C の関数は各機能ページに記載しています。「ライブラリ組み込み方法」の [C ABI](guide/ios/index.md#c-abi) も参照してください。

<!-- id: windows src: 9ac8a807 -->
### Windows

- [ダイアログ機能](guide/windows/dialog.md)
  - 基本ダイアログ
  - ファイル選択ダイアログ
  - 複数ファイル選択ダイアログ
  - フォルダ選択ダイアログ
  - 複数フォルダ選択ダイアログ
  - ファイル保存ダイアログ
- [通知機能](guide/windows/notification.md)
  - 通知の表示 / 更新 / 取り消し
  - スケジュール通知
  - 進捗通知
  - バッジ（パッケージ済みアプリ）
  - アクションボタンとテキスト入力

- [クリップボード機能](guide/windows/clipboard.md)
  - コピー（テキスト、HTML、ファイル、画像、独自形式、複数形式の同時指定）
  - 書き込みオプション（履歴から除外、同期から除外、機密）
  - 貼り付け（テキスト、HTML、ファイル、画像、独自形式）
  - 形式の検査（有無、一覧、優先形式）
  - クリア
  - クリップボード変更の監視
  - 遅延レンダリング（形式の予約、要求時の生成）
  - クリップボード履歴（利用可否、一覧、復元、削除、未固定のクリア、キャンセル）

<!-- id: mac src: 6435c010 -->
### Mac

- [ダイアログ機能](guide/macos/dialog.md)
  - 基本ダイアログ（アイコン、サプレッションチェックボックス、ヘルプボタン）
  - ファイル選択ダイアログ
  - 複数ファイル選択ダイアログ
  - フォルダ選択ダイアログ
  - 複数フォルダ選択ダイアログ
  - ファイル保存ダイアログ
  - 1 つのリクエストに 1 つの結果（`DialogRequest`、async）
  - ダイアログのキャンセル
  - 表示の前に確認すること（presenter）
- [通知機能](guide/macos/notification.md)
  - 起動時に設定する delegate（以前の delegate への転送）
  - パーミッション（確認、リクエスト、許可状態、設定画面を開く）
  - 通知の表示 / 更新 / 取り消し / 削除
  - スケジュール通知（時間間隔、カレンダー）
  - バッジ
  - カテゴリとアクション
  - 通知イベント（クリック、アクション、テキスト入力、アプリの通知設定を表示するようにというシステムからのリクエスト）と、アプリを起動した通知
- [Share 機能](guide/macos/share.md)
  - ピッカー経由のテキスト / URL / 画像 / ファイル共有（単数・複数）
  - ピッカーからのサービス除外
  - 個別サービスの直接実行（recipients、subject）
  - サービスが実行可能かの確認
  - ウィンドウとアンカーのビューの指定（presenter）
- [クリップボード機能](guide/macos/clipboard.md)
  - コピー（テキスト、URL、画像、複数アイテム、複数表現）
  - コピーオプション（localOnly、既定で有効）
  - 追記
  - 読み取り / データ読み取り / 型で絞ったスナップショット
  - 名前付き・ユニークペーストボードのライフサイクル
  - 検出（パターン、値、メタデータ。macOS 15.4 以降）と、個々の検出のキャンセル
  - クリップボード変更監視（複数の受け手）
  - システムペーストボタン（PasteButton）
  - クリア

上の macOS の機能は、C ABI（`mac-native-toolkit-capi-{{lib.macos}}.xcframework` の `ntk_*` 関数）を通じて C、C++、Objective-C、その他の言語からも使えます。ただし、システムペーストボタン、クリップボードの上限の独自指定、共有サービスが実行可能かの確認、ウィンドウや共有のアンカーの指定（C ABI は前面にあるウィンドウを使います）、一覧で取得したスケジュール済みの通知のトリガーは対象外です。C の関数は各機能ページに記載しています。「ライブラリ組み込み方法」の [C ABI](guide/macos/index.md#c-abi) も参照してください。

<!-- id: samples src: 1fac1254 -->
### サンプル

- Android サンプル
  - Android Studio をインストールします。
    - <a href="https://developer.android.com/studio?hl=ja" target="_blank" rel="noopener noreferrer">参考サイト</a>
  - Android Studio を起動します。
  - 「File」→「Open...」 を選択します。
  - 「native-toolkit/android/AndroidLibraryExample」を選択して「開く」ボタンをクリックします。
  - Android 端末を接続します。
  - 「Run」ボタンをクリックして、サンプルアプリをインストールします。
    <p align="center">
        <img src="/images/android/overview/Example_Top.webp" alt="Example_Top" width="400" />
    </p>

- iOS サンプル
  - Xcode をインストールしてください。
    - <a href="https://developer.apple.com/jp/xcode" target="_blank" rel="noopener noreferrer">参考サイト</a>
  - Xcode を起動します。
  - 「Open Existing Project...」 を選択します。
  - 「native-toolkit/ios/IosWorkspace.xcworkspace」を選択して「Open」ボタンをクリックします。
  - 「Run」ボタンをクリックして、サンプルアプリをインストールします。
    <p align="center">
        <img src="/images/ios/overview/Example_Top.webp" alt="Example_Top" width="400" />
    </p>

- Windows サンプル
  - Visual Studio 2022 をインストールしてください。
    - <a href="https://visualstudio.microsoft.com/ja/vs/" target="_blank" rel="noopener noreferrer">参考サイト</a>
  - Visual Studio 2022 を起動します。
  - 「プロジェクトやソリューションを開く(P)」 を選択します。
  - 「native-toolkit\windows\WindowsLibraryExample\WindowsLibraryExample.sln」を選択して「開く」ボタンをクリックします。
  - 「デバッグ(D)」→「デバッグ開始(S)」 を選択して、サンプルアプリをインストールします。
    <p align="center">
        <img src="/images/windows/overview/Example_Top.webp" alt="Example_Top" width="800" />
    </p>

- Mac サンプル
  - Xcode をインストールしてください。
    - <a href="https://developer.apple.com/jp/xcode" target="_blank" rel="noopener noreferrer">参考サイト</a>
  - Xcode を起動します。
  - 「Open Existing Project...」 を選択します。
  - 「native-toolkit/mac/MacWorkspace.xcworkspace」を選択して「Open」ボタンをクリックします。
  - 「Run」ボタンをクリックして、サンプルアプリをインストールします。
    <p align="center">
        <img src="/images/macos/overview/Example_Top.webp" alt="Example_Top" width="800" />
    </p>
