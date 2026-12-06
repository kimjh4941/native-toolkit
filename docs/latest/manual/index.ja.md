# native-toolkit マニュアル

言語:

- 日本語（このページ）
- English: [index.md](index.md)
- 한국어: [index.ko.md](index.ko.md)

このディレクトリの Markdown は、バージョン付きドキュメントとして `docs/<version>/manual/` に公開されます。

# このマニュアルの目的

- 自動生成ドキュメント（Dokka / DocC / Doxygen）だけでは補いにくい、導入手順や実運用のポイントをまとめる
- 手書きドキュメントを生成物（`docs/`）と分離し、publish 時に上書きされないようにする

# このページで分かること

- インストール / 導入
- プラットフォーム別セットアップ
  - Android (Gradle)
  - iOS (Xcode)
  - Windows (Visual Studio)
  - macOS (Xcode)
- API 使用例

# 自動生成ドキュメント（API リファレンス）

- Android: `docs/<version>/android/`
- iOS: `docs/<version>/ios/`
- Windows: `docs/<version>/windows/`
- macOS: `docs/<version>/mac/`

# 配布物の場所（`dist/<version>/`）

- Android (Kotlin API): `dist/1.15.0/android/android-native-toolkit-2.0.0.aar`
- Android (C ABI): `dist/1.15.0/android/android-native-toolkit-capi-2.0.0.aar`、ヘッダーは `dist/1.15.0/android/include/NativeToolkitC/`
- Android（両方の AAR、POM、Gradle Module Metadata を収めた Maven リポジトリ）: `dist/1.15.0/android/m2/`
- iOS (Swift API): `dist/1.15.0/ios/ios-native-toolkit-2.0.0.xcframework`
- iOS (C ABI): `dist/1.15.0/ios/ios-native-toolkit-capi-2.0.0.xcframework`、ヘッダーは `dist/1.15.0/ios/include/NativeToolkitC/` にもあります
- Windows (C++ API): `dist/1.15.0/windows/windows-native-toolkit-2.0.0.nupkg`
- Windows (C ABI): `dist/1.15.0/windows/windows-native-toolkit-capi-2.0.0.nupkg`
- macOS (Swift API): `dist/1.15.0/mac/mac-native-toolkit-2.0.0.xcframework`
- macOS (C ABI): `dist/1.15.0/mac/mac-native-toolkit-capi-2.0.0.xcframework`、ヘッダーは `dist/1.15.0/mac/include/NativeToolkitC/` にもあります

# Native Toolkit

- native-toolkit は、各プラットフォームのネイティブ機能を統一的に扱うためのツールキットです。
- パッケージには Android / iOS / Windows / macOS 向けのネイティブプラグインとサンプルが含まれ、各プラットフォームのネイティブ機能をシングルトン API で利用できます。

# バージョン

## 1.15.0

- macOS ライブラリは 2.0.0 になりました。Swift 6 の並行処理のアノテーション、新しいエラーケース、メインキューを止めなくなったダイアログ、起動時に設定する通知の delegate、通知イベント、リクエストのキャンセル、C ABI を含みます。`UnityMacPlugin` は削除しました。[macOS ライブラリを 2.0.0 へ移行する](#macos-ライブラリを-200-へ移行する) を参照してください。

## 1.14.0

- iOS ライブラリは 2.0.0 になりました。Swift 6 の並行処理のアノテーション、新しいエラーケース、起動時に設定する通知の delegate、通知イベント、リクエストのキャンセル、C ABI を含みます。[iOS ライブラリを 2.0.0 へ移行する](#ios-ライブラリを-200-へ移行する) を参照してください。

## 1.13.0

- Android ライブラリは 2.0.0 になりました。パッケージ名の変更、機能ごとのマネージャー、C ABI を含みます。[Android ライブラリを 2.0.0 へ移行する](#android-ライブラリを-200-へ移行する) を参照してください。

# 対応 OS バージョン

- Android 12 以降
- iOS 18 以降
- Windows 11 以降
- macOS 15 以降

# 機能一覧

## Android

- ダイアログ機能
  - 基本ダイアログ
  - 確認ダイアログ
  - シングル選択ダイアログ
  - マルチ選択ダイアログ
  - 入力ダイアログ
  - ログインダイアログ
  - コルーチンで結果を待つ
  - ダイアログのキャンセル
- 通知機能
  - 通知の権限（確認、リクエスト、リクエストの取り消し、設定画面を開く）
  - 通知の表示 / 更新 / 取り消し
  - 通知チャンネル管理
  - インタラクションイベント（タップ、アクション、消去）
  - 進捗通知
  - フォアグラウンドサービス通知
  - スケジュール通知
- シェア機能
  - テキスト / URL シェア
  - 画像シェア
  - ファイルシェア
  - リッチプレビュー
  - カスタム Chooser Action（Android 14 以降）
  - Direct Share Target
  - コールバック付きシェア
  - 選択イベント（選ばれたアプリ）
  - 共有コンテンツの受信
- クリップボード機能
  - コピー（プレーンテキスト・HTML・URI・複数テキスト）
  - 機微情報コピー（プレビュー抑止、Android 13 以降）
  - 読み取り / データ有無確認 / メタデータ確認
  - クリア
  - クリップボード変更監視

上の Android の機能は、C ABI（`libntk.so` の `ntk_*` 関数）を通じて C、C++、その他の言語（C#、Rust、Dart など）からも使えます。ただし、共有コンテンツの受信はアプリ自身の Activity で行う処理のため対象外です。C の関数は各機能ページに記載しています。「ライブラリ組み込み方法」の [C ABI](#c-abi) も参照してください。

## iOS

- ダイアログ機能
  - 基本ダイアログ
  - 確認ダイアログ
  - ディストラクティブなダイアログ
  - アクションシート
  - 入力ダイアログ
  - ログインダイアログ
  - 1 つのリクエストに 1 つの結果（`DialogRequest`、async）
  - 表示に使うビューコントローラーの指定（presenter）
  - ダイアログのキャンセル
- 通知機能
  - 起動時に設定する delegate（以前の delegate への転送）
  - パーミッション（確認、リクエスト、許可状態、設定画面を開く）
  - 通知の表示 / 更新 / 取り消し / 削除
  - スケジュール通知（時間間隔、カレンダー、位置）
  - 添付ファイル付き通知
  - バッジ
  - カテゴリとアクション
  - 通知イベント（タップ、アクション、テキスト入力、設定アプリからのリンク）と、アプリを起動した通知
- 共有機能
  - テキスト / URL 共有
  - リッチプレビュー
  - 画像 / ファイル共有（単一・複数）
  - 組み合わせコンテンツ（件名、アクティビティタイプの除外）
  - presenter と結果（シートがどのように閉じられたか）
- クリップボード機能
  - コピー（プレーンテキスト、HTML、URL、画像ファイル / データ、色、カスタムデータ、複数テキスト、複数表現）
  - コピーオプション（localOnly、有効期限）
  - 追記
  - 読み取り / データ読み取り / メタデータのスナップショット
  - 名前付き・ユニークペーストボードのライフサイクル
  - 非同期ロード（テキスト / URL / 画像 / ファイル）と、個々のロードのキャンセル
  - パターン検出（11 種類）
  - クリップボード変更監視
  - システムペーストボタン（UIPasteControl）

上の iOS の機能は、C ABI（`ios-native-toolkit-capi-2.0.0.xcframework` の `ntk_*` 関数）を通じて C、C++、Objective-C、その他の言語からも使えます。ただし、システムペーストボタン、クリップボードのロードの一括キャンセル、クリップボードのタイムアウトと上限の独自指定、表示に使うビューコントローラーの指定（C ABI は前面にあるものを使います）、通知のフォアグラウンド表示オプション、仮の通知許可（provisional）、年・月・日・時・分・秒以外の日付要素を使うカレンダートリガー、一覧で取得した通知の `userInfo` は対象外です。C の関数は各機能ページに記載しています。「ライブラリ組み込み方法」の [C ABI](#c-abi-1) も参照してください。

## Windows

- ダイアログ機能
  - 基本ダイアログ
  - ファイル選択ダイアログ
  - 複数ファイル選択ダイアログ
  - フォルダ選択ダイアログ
  - 複数フォルダ選択ダイアログ
  - ファイル保存ダイアログ
- 通知機能
  - 通知の表示 / 更新 / 取り消し
  - スケジュール通知
  - 進捗通知
  - バッジ（パッケージ済みアプリ）
  - アクションボタンとテキスト入力

- クリップボード機能
  - コピー（テキスト、HTML、ファイル、画像、独自形式、複数形式の同時指定）
  - 書き込みオプション（履歴から除外、同期から除外、機密）
  - 貼り付け（テキスト、HTML、ファイル、画像、独自形式）
  - 形式の検査（有無、一覧、優先形式）
  - クリア
  - クリップボード変更の監視
  - 遅延レンダリング（形式の予約、要求時の生成）
  - クリップボード履歴（利用可否、一覧、復元、削除、未固定のクリア、キャンセル）

## Mac

- ダイアログ機能
  - 基本ダイアログ（アイコン、サプレッションチェックボックス、ヘルプボタン）
  - ファイル選択ダイアログ
  - 複数ファイル選択ダイアログ
  - フォルダ選択ダイアログ
  - 複数フォルダ選択ダイアログ
  - ファイル保存ダイアログ
  - 1 つのリクエストに 1 つの結果（`DialogRequest`、async）
  - ダイアログのキャンセル
  - 表示の前に確認すること（presenter）
- 通知機能
  - 起動時に設定する delegate（以前の delegate への転送）
  - パーミッション（確認、リクエスト、許可状態、設定画面を開く）
  - 通知の表示 / 更新 / 取り消し / 削除
  - スケジュール通知（時間間隔、カレンダー）
  - バッジ
  - カテゴリとアクション
  - 通知イベント（クリック、アクション、テキスト入力、アプリの通知設定を表示するようにというシステムからのリクエスト）と、アプリを起動した通知
- Share 機能
  - ピッカー経由のテキスト / URL / 画像 / ファイル共有（単数・複数）
  - ピッカーからのサービス除外
  - 個別サービスの直接実行（recipients、subject）
  - サービスが実行可能かの確認
  - ウィンドウとアンカーのビューの指定（presenter）
- クリップボード機能
  - コピー（テキスト、URL、画像、複数アイテム、複数表現）
  - コピーオプション（localOnly、既定で有効）
  - 追記
  - 読み取り / データ読み取り / 型で絞ったスナップショット
  - 名前付き・ユニークペーストボードのライフサイクル
  - 検出（パターン、値、メタデータ。macOS 15.4 以降）と、個々の検出のキャンセル
  - クリップボード変更監視（複数の受け手）
  - システムペーストボタン（PasteButton）
  - クリア

上の macOS の機能は、C ABI（`mac-native-toolkit-capi-2.0.0.xcframework` の `ntk_*` 関数）を通じて C、C++、Objective-C、その他の言語からも使えます。ただし、システムペーストボタン、クリップボードの上限の独自指定、共有サービスが実行可能かの確認、ウィンドウや共有のアンカーの指定（C ABI は前面にあるウィンドウを使います）、一覧で取得したスケジュール済みの通知のトリガーは対象外です。C の関数は各機能ページに記載しています。「ライブラリ組み込み方法」の [C ABI](#c-abi-2) も参照してください。

## サンプル

- Android サンプル
  - Android Studio をインストールします。
    - <a href="https://developer.android.com/studio?hl=ja" target="_blank" rel="noopener noreferrer">参考サイト</a>
  - Android Studio を起動します。
  - 「File」→「Open...」 を選択します。
  - 「native-toolkit/android/AndroidLibraryExample」を選択して「開く」ボタンをクリックします。
  - Android 端末を接続します。
  - 「Run」ボタンをクリックして、サンプルアプリをインストールします。
    <p align="center">
        <img src="images/android/Example_Top.png" alt="Example_Top" width="400" />
    </p>

- iOS サンプル
  - Xcode をインストールしてください。
    - <a href="https://developer.apple.com/jp/xcode" target="_blank" rel="noopener noreferrer">参考サイト</a>
  - Xcode を起動します。
  - 「Open Existing Project...」 を選択します。
  - 「native-toolkit/ios/IosWorkspace.xcworkspace」を選択して「Open」ボタンをクリックします。
  - 「Run」ボタンをクリックして、サンプルアプリをインストールします。
    <p align="center">
        <img src="images/ios/Example_Top.png" alt="Example_Top" width="400" />
    </p>

- Windows サンプル
  - Visual Studio 2022 をインストールしてください。
    - <a href="https://visualstudio.microsoft.com/ja/vs/" target="_blank" rel="noopener noreferrer">参考サイト</a>
  - Visual Studio 2022 を起動します。
  - 「プロジェクトやソリューションを開く(P)」 を選択します。
  - 「native-toolkit\windows\WindowsLibraryExample\WindowsLibraryExample.sln」を選択して「開く」ボタンをクリックします。
  - 「デバッグ(D)」→「デバッグ開始(S)」 を選択して、サンプルアプリをインストールします。
    <p align="center">
        <img src="images/windows/Example_Top.png" alt="Example_Top" width="800" />
    </p>

- Mac サンプル
  - Xcode をインストールしてください。
    - <a href="https://developer.apple.com/jp/xcode" target="_blank" rel="noopener noreferrer">参考サイト</a>
  - Xcode を起動します。
  - 「Open Existing Project...」 を選択します。
  - 「native-toolkit/mac/MacWorkspace.xcworkspace」を選択して「Open」ボタンをクリックします。
  - 「Run」ボタンをクリックして、サンプルアプリをインストールします。
    <p align="center">
        <img src="images/mac/Example_Top.png" alt="Example_Top" width="800" />
    </p>

## ライブラリ組み込み方法

### Android

#### 対応プラットフォーム: Android 12（API 31）以降

Android ライブラリは 2 つの AAR で配布します。

| AAR | 対象 | 内容 |
|---|---|---|
| `android-native-toolkit-2.0.0.aar` | Kotlin・Java から呼ぶ場合 | Kotlin の API（`com.jonghyunkim.nativetoolkit.*`） |
| `android-native-toolkit-capi-2.0.0.aar` | C、C++、その他の言語から呼ぶ場合 | C ABI。`libntk.so`（`arm64-v8a`、`x86_64`）、Prefab で提供するそのヘッダー、そこから呼ぶ Kotlin 側を含みます。Kotlin の API の AAR に依存します |

要件:

- `minSdk` 31 以降、`compileSdk` 36 以降
- Android Gradle Plugin 8.9.1 以降（AndroidX の依存が必要とするため）
- アプリを Kotlin で書く場合は Kotlin 2.1 以降（ライブラリは実行時に `kotlin-stdlib` 2.2 以降を必要とし、Gradle がこれを解決します）

##### 方法 A: Maven リポジトリ（推奨）

`dist/1.15.0/android/m2/` は、2 つの AAR とその依存情報を収めた Maven リポジトリです。AAR が必要とする AndroidX と Kotlin のライブラリは Gradle が解決します。

1. `dist/1.15.0/android/m2/` をプロジェクトにコピーします（例: `third_party/native-toolkit-m2/`）。
2. `settings.gradle.kts` にリポジトリとして追加します。
3. `app/build.gradle.kts` に依存関係を追加します。
4. Gradle 同期を実行し、ビルドします。

**settings.gradle.kts:**

```kotlin
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
        maven { url = uri("third_party/native-toolkit-m2") }
    }
}
```

**app/build.gradle.kts:**

```kotlin
dependencies {
    // Kotlin の API です。
    implementation("io.github.kimjh4941:android-native-toolkit:2.0.0")
    // C ABI です。C や他の言語からライブラリを呼ぶ場合に追加します。実行時に Kotlin の API を必要とし、
    // それを実行時の依存として取り込みます。アプリ自身の Kotlin・Java のコードも Kotlin の API を
    // 呼ぶ場合は、上の行も残してください。
    implementation("io.github.kimjh4941:android-native-toolkit-capi:2.0.0")
}
```

##### 方法 B: AAR ファイル

AAR ファイルを自分で配置する場合、Gradle はそれらの依存先を知らないため、下の依存関係もあわせて追加してください。

1. `android-native-toolkit-2.0.0.aar`（C ABI を使う場合は `android-native-toolkit-capi-2.0.0.aar` も）を `app/libs` に配置します。
2. `app/build.gradle.kts` に AAR と依存関係を追加します。

**app/build.gradle.kts:**

```kotlin
dependencies {
    implementation(files("libs/android-native-toolkit-2.0.0.aar"))
    implementation(files("libs/android-native-toolkit-capi-2.0.0.aar")) // C ABI を使う場合のみ

    // AAR が実行時に必要とするものです。
    implementation("org.jetbrains.kotlin:kotlin-stdlib:2.2.21")
    implementation("org.jetbrains.kotlin:kotlin-parcelize-runtime:2.2.21")
    implementation("androidx.core:core-ktx:1.18.0")
    implementation("androidx.fragment:fragment:1.9.1")
    implementation("androidx.media:media:1.8.0")
    implementation("androidx.startup:startup-runtime:1.2.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.9.0")
}
```

<!-- ntk-android-dependencies: the list above is checked against the Gradle Module Metadata of the release by scripts/check_android_dist.py -->

##### 初期化

ライブラリは、アプリの起動時に AndroidX App Startup（`androidx.startup.InitializationProvider`。AAR がマージ後のマニフェストに追加します）を通じて自動で初期化されます。呼び出す必要のあるものはありません。

App Startup が先に動かない次の場合は、最初の呼び出しの前に自分で初期化してください。

- アプリが App Startup を無効にしている（またはマージ後のマニフェストからライブラリの initializer を取り除いている）場合
- アプリの既定のプロセス以外のプロセスからライブラリを呼ぶ場合（App Startup は既定のプロセスでしか動きません）
- 自前の `ContentProvider` から呼ぶ場合（App Startup のものより先に生成されることがあります）

方法:

- Kotlin の API: 最初の Activity の `onCreate` から、その Activity を渡して `LibraryRuntime.ensureInitialized(activity)`（`com.jonghyunkim.nativetoolkit.common.runtime`）を呼びます。ライブラリはそれ以降、前面の Activity を追跡します。アプリケーションコンテキストだけを渡すと、すでに画面に出ている Activity を取りこぼし、次の Activity が始まるまでダイアログと権限リクエストは「前面にない」として完了します
- C ABI: C からは `ntk_android_init(env, activity)`、Kotlin からは `NativeToolkitCApi.init(activity)` を呼びます。ダイアログなど前面で動く機能が Activity を見つけられるよう、現在の Activity があれば渡してください。どちらも待ちません。`ntk_android_init` は `NTK_ANDROID_ERROR_IN_PROGRESS`（別のスレッドが初期化中）や `NTK_ANDROID_ERROR_JNI_FAILURE` を、`NativeToolkitCApi.init` は `IN_PROGRESS` や `RETRYABLE_ERROR` を返すことがあります。その場合は後でもう一度呼んでください。C ABI の準備ができているかは `ntk_android_is_initialized()` で確認できます

##### アプリに加わる権限とコンポーネント

Kotlin の API の AAR は通知機能が使う権限を宣言しており、それらはアプリのマニフェストにマージされます。不要なものは `tools:node="remove"` で取り除いてください。

| 権限 | ない場合に動かなくなること | あわせて取り除くもの |
|---|---|---|
| `POST_NOTIFICATIONS` | Android 13 以降で通知が表示されません。`hasPermission` は false になり、権限リクエストはすぐに拒否されます | - |
| `RECEIVE_BOOT_COMPLETED` | 端末の再起動後にスケジュール通知が復元されません | - |
| `SCHEDULE_EXACT_ALARM` | スケジュールは不正確なアラームを使います（`canScheduleExactAlarms` は false） | - |
| `USE_FULL_SCREEN_INTENT` | フルスクリーンインテントはヘッドアップ通知として表示されます | - |
| `FOREGROUND_SERVICE` | 進捗通知と通話スタイルの通知がフォアグラウンドサービスを開始できません | 下の 2 つのサービス。あわせてそれらの API も呼ばないでください |
| `FOREGROUND_SERVICE_DATA_SYNC` | 進捗通知がフォアグラウンドサービスを開始できません | `com.jonghyunkim.nativetoolkit.notification.presentation.progress.ProgressForegroundService` |
| `FOREGROUND_SERVICE_SPECIAL_USE` | 通話スタイルの通知がフォアグラウンドサービスを開始できません | `com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleForegroundService` |

**AndroidManifest.xml（アプリ側）:**

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_DATA_SYNC" tools:node="remove" />

    <application>
        <service
            android:name="com.jonghyunkim.nativetoolkit.notification.presentation.progress.ProgressForegroundService"
            tools:node="remove" />
    </application>
</manifest>
```

##### C ABI

C ABI は、C、C++、その他の言語からライブラリを呼ぶアプリ向けです。Kotlin・Java のアプリは Kotlin の API を直接呼んでください。C ABI を経由しても、JNI の往復が増えるだけです。

- アプリは Kotlin・Java のコードを持つ通常の Android アプリです（`android:hasCode="true"`）。C の関数は JNI を通じて Kotlin の API を呼ぶため、AAR の Kotlin のクラスとマニフェストのエントリがアプリに含まれている必要があります。`libntk.so` だけをコピーしても動きません
- `libntk.so` は `arm64-v8a` と `x86_64` 向けにだけビルドしています。32 ビットの端末や、32 ビットの ABI だけでビルドしたアプリにはこのライブラリがありません。アプリは起動しますが、`libntk.so` の読み込みに失敗します（たとえば C# では `DllNotFoundException`）。これに対処するか、アプリを 64 ビットの ABI だけでビルドしてください。C ABI の AAR に依存するモジュールで Prefab が有効で、32 ビットの ABI 向けにネイティブコードをビルドする場合は、そのコードが `ntk::ntk` を使わなくても、ビルド自体が `CXX1210` で停止します（後述）
- 完了、イベント、受け付けた呼び出しの `release` は Android のメインスレッドで届き、呼び出し元のスレッドではありません。コールバックを登録したスレッドでしか受け取れないランタイムは、C ABI をそのままでは使えません。（入口で拒否された呼び出しは、エラーを返し、戻る前に呼び出し元のスレッドで `release` を呼びます。完了は届きません）
- ダイアログ、Share、設定画面、まだ許可されていない通知権限のリクエストは、アプリが前面にある必要があります。バックグラウンドから呼ぶと `NOT_FOREGROUND` で完了します

CMake を使う C・C++ では、AAR が Prefab を通じてヘッダーと `libntk.so` を提供します。

**app/build.gradle.kts:**

```kotlin
android {
    buildFeatures { prefab = true }
    defaultConfig {
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        externalNativeBuild {
            cmake { abiFilters("arm64-v8a", "x86_64") }
        }
    }
}
```

**CMakeLists.txt:**

```cmake
find_package(ntk REQUIRED CONFIG)
target_link_libraries(your_library PRIVATE ntk::ntk)
```

`ntk::ntk` を使う CMake のビルドは、上のように 64 ビットの ABI に限定してください。Prefab には 32 ビットの ABI 向けの `libntk.so` がありません。Android Gradle Plugin は CMake のビルドが対象とするすべての ABI について Prefab パッケージを検査し、`CXX1210` で停止します。`CMakeLists.txt` の `if()` では回避できません。アプリが独自の 32 ビットのネイティブコードも含む場合は、Prefab を使わない別のモジュールでビルドしてください。

他の言語からは、アプリの起動後に `libntk.so` を名前（`ntk`）で読み込みます。関数、スレッド、エラーは、各機能ページの Android の節にある C ABI の項に記載しています。

C ABI の AAR には R8 のルールが含まれているため、minify を有効にしたリリースビルドでも追加の設定は不要です。アプリが App Startup を無効にし、`NativeToolkitCApi.init` をリフレクションや別のランタイムから呼ぶ場合は、そのクラスを keep してください。`NativeToolkitCApi` は Kotlin の `object` で、`init` は static ではありません。`INSTANCE` フィールドに対して呼んでください（Java からは `NativeToolkitCApi.INSTANCE.init(activity)`）。

```
-keep class com.jonghyunkim.nativetoolkit.capi.NativeToolkitCApi { *; }
-keep class com.jonghyunkim.nativetoolkit.capi.NativeToolkitCApi$InitResult { *; }
```

##### Android ライブラリを 2.0.0 へ移行する

2.0.0 は 1.x と互換性がありません。1.x 向けに書いたコードは変更が必要です。

| 1.x | 2.0.0 |
|---|---|
| パッケージ `android.library.*` | パッケージ `com.jonghyunkim.nativetoolkit.*` |
| 機能ごとのユースケースとヘルパー | 機能ごとに 1 つのマネージャー: `AndroidDialogManager`、`AndroidNotificationManager`、`AndroidShareManager`、`AndroidClipboardManager`（`getInstance(context)`） |
| 1.x でスケジュールした通知 | アプリが初めて 2.0.0 で動いたときに **一度だけ破棄されます**（保存形式が変わったため）。もう一度スケジュールしてください |
| 1.x が表示し、まだ画面に残っている通知 | 更新後はタップやアクションに反応しません（レシーバーの名前が変わったため）。必要なら表示し直してください |
| 1.x のマニュアルに従ってシェア用に宣言した `FileProvider` | **削除してください。** ライブラリが独自のもの（authority `${applicationId}.native_toolkit.share.fileprovider`）を宣言します。マニフェストで `androidx.core.content.FileProvider` を再度宣言すると、マニフェストのマージで衝突します。独自の provider は `FileProvider` のサブクラスにする必要があります |
| アプリの起動時にライブラリは何も追加しませんでした | AndroidX App Startup（`InitializationProvider`）を追加し、自動で初期化します（上の「初期化」を参照） |
| 1 つの AAR ファイル | これまでどおりの Kotlin の API の AAR（Kotlin・Java のアプリはこれだけで足ります）に加え、C や他の言語向けの C ABI の AAR と、両方を収めた Maven リポジトリ（上の「方法 A」と「方法 B」を参照） |

操作ごとの変更は、各機能ページの Android の節に記載しています。

### iOS

#### 対応プラットフォーム: iOS（実機: arm64 / Simulator: arm64, x86_64）

iOS ライブラリは 2 つの XCFramework で配布します。

| XCFramework | 対象 | 内容 |
|---|---|---|
| `ios-native-toolkit-2.0.0.xcframework` | Swift から呼ぶ場合 | Swift の API（`IosLibrary.framework`、モジュール `IosLibrary`）とそのプライバシーマニフェスト |
| `ios-native-toolkit-capi-2.0.0.xcframework` | C、C++、Objective-C、その他の言語から呼ぶ場合 | C ABI（`IosLibraryCApi.framework`、ヘッダー `NativeToolkitC/`）。Swift の API を呼ぶため、上の XCFramework に依存します。両方を埋め込んでください |

`dist/1.15.0/ios/include/NativeToolkitC/` には、C ABI の XCFramework と同じヘッダーを収めています。ヘッダーからバインディングを生成するツール向けです。

要件:

- アプリの最小デプロイメントターゲットが iOS 18.0 以降
- アプリが Swift の API を使う場合は Xcode 26.3 以降（Xcode がライブラリの Swift インターフェースを読み込むため）。C ABI だけを使うアプリは、どの Xcode 26 でもビルドできます
- ライブラリは UIKit のアプリの中で動きます。App Extension とコマンドラインツールには対応していません
- 2 つのフレームワークはどちらも動的フレームワークで、署名されていません。**Embed & Sign** にすると、Xcode がアプリの証明書で署名します

手順:

1. `ios-native-toolkit-2.0.0.xcframework` を、作成した Xcode プロジェクト直下の `Frameworks` フォルダ（なければ作成）にコピーします。C ABI を使う場合は `ios-native-toolkit-capi-2.0.0.xcframework` も同じ場所にコピーします。
2. Xcode 26.3 以降（C ABI だけを使うアプリは任意の Xcode 26）で対象プロジェクトを開き、**Project Navigator** でアプリのターゲットを選択します。
3. **General** タブを開き、**Frameworks, Libraries, and Embedded Content** の **+** を押します。
4. **Add Other...** → **Add Files...** を選択し、`Frameworks/` から XCFramework（または 2 つの XCFramework）を追加します。
5. それぞれの XCFramework の Embed 設定を **Embed & Sign** に変更します。ここで追加した XCFramework のフレームワークとヘッダーは Xcode が自分で見つけるため、`Framework Search Paths` に追加する必要はありません。
6. **Signing & Capabilities** で Team が正しく設定されていることを確認します。
7. **Product** → **Clean Build Folder** を実行してから、**Run** でビルド・起動します。
8. エラーなく起動できれば組み込み完了です。

##### プライバシーマニフェスト

`IosLibrary.framework` にはプライバシーマニフェスト（`PrivacyInfo.xcprivacy`）が含まれています。ファイルのタイムスタンプの API を理由 `C617.1` で宣言しており、収集するデータとトラッキングはありません。アーカイブ時に、Xcode がこれをアプリのプライバシーレポートにまとめます。

##### 通知の delegate

通知イベント（タップ、アクション、テキスト入力、設定アプリからのリンク）と、アプリが前面にあるときに表示する通知には、ライブラリの `UNUserNotificationCenter` delegate が必要です。起動が終わる前に、メインスレッドで `application(_:didFinishLaunchingWithOptions:)` の中から設定してください（SwiftUI のアプリは `App.init` で設定できます）。

- Swift の API: `IosNotificationManager.installDelegate()`
- C ABI: アプリのネイティブコードから `ntk_notification_install()` を呼びます。起動後に自身のコードを動かし始めるランタイム（ゲームエンジンのスクリプト、Dart の isolate など）からでは遅すぎます。アプリを起動したタップが失われます

ライブラリは、それまで設定されていた delegate を保持し、そこへ転送します。ライブラリが作成していない通知は、その delegate がメソッドを実装していればそちらに渡ります。その後に別の `UNUserNotificationCenter` delegate を設定しないでください。設定すると、ライブラリがイベントを受け取れなくなります。[通知機能](notification.ja.md) の iOS の節を参照してください。

##### C ABI

C ABI は、C、C++、Objective-C、その他の言語からライブラリを呼ぶアプリ向けです。Swift のアプリは Swift の API を直接呼んでください。

- ヘッダーは、フレームワークから `#include <IosLibraryCApi/NativeToolkitC/Notification.h>` のように取り込むか、`dist/1.15.0/ios/include` をヘッダー検索パスに加えて `#include <NativeToolkitC/Notification.h>` と書きます。モジュールを有効にした Objective-C では `@import IosLibraryCApi;` と書けます
- どの関数も任意のスレッドから呼べます（`ntk_notification_install` だけはメインスレッド限定です）。また、どの関数もメインスレッドを待ちません。完了、イベント、受け付けた呼び出しの `release` はメインキューで非同期に届きます。これはランタイムが作成したスレッドではないことがあります。Dart では `NativeCallable.isolateLocal` ではなく `NativeCallable.listener` を使ってください。（入口で拒否された呼び出しは、エラーを返し、戻る前に呼び出し元のスレッドで `release` を呼びます）
- ダイアログ、Share、通知の設定画面、まだ応答されていない通知権限のリクエストは、前面にあるシーンを必要とします。アプリがバックグラウンドにあるときに呼ぶと `NOT_FOREGROUND` で完了します。アプリの複数のウィンドウを並べて表示している iPad では、どのウィンドウに表示されるかは決まっていません。Swift の API では、そのために presenter を指定できます
- 他のアプリがクリップボードに置いた内容を読み取ると（`ntk_clipboard_read_async`、`ntk_clipboard_read_data_async`）、iOS がユーザーにペーストの許可を求めることがあり、ユーザーが応答するまでアプリのメインスレッドが止まります。メインスレッドを止めたくない場合は `ntk_clipboard_load_item_async` を使ってください。これはメインスレッドを止めず、`ntk_clipboard_cancel_load` でキャンセルできます
- 文字列は NUL 終端の UTF-8 です。iOS では `ntk_last_system_code()` は常に 0 です

関数、スレッド、エラーは、各機能ページの iOS の節にある C ABI の項に記載しています。

##### iOS ライブラリを 2.0.0 へ移行する

2.0.0 は 1.x とソース互換性がありません。モジュール名は `IosLibrary` のままなので、`import IosLibrary` は変わりません。1.x 向けに書いたコードは、次のものを使っている箇所で変更が必要です。

| 1.x | 2.0.0 |
|---|---|
| フレームワークのバンドル ID `ios.library.IosLibrary` | `com.jonghyunkim.nativetoolkit.IosLibrary` |
| 隔離（isolation）のない完了ハンドラー | Dialog、Share、Notification の完了と、ダイアログのボタンのコールバックと `textFields` は `@MainActor @Sendable` で、メインスレッドで届きます。`NotificationActionHandler` と `NotificationTextInputActionHandler` は `@Sendable` です。Clipboard の完了は変わりません。ライブラリは Swift 6 の言語モードでビルドしています |
| 独自に実装した `ShareRepository` と `NotificationRepository` | どちらのプロトコルも `Sendable` を要求します。`ShareRepository.present(content:)` は `present(content:presenter:)` に、`NotificationRepository.openNotificationSettings()` は `async -> Bool` になります。1.x のシグネチャの実装はコンパイルできなくなります。`NotificationRepository` には `enqueueCategoryChange(_:completion:)` が加わります（デフォルト実装があります） |
| `NotificationRepositoryImpl(center:)` | `NotificationRepositoryImpl()`（渡せた値は `.current()` だけでした） |
| どのコンテキストからも呼べた `IosDialogManager.getRootViewController()` | `@MainActor` です。同期の nonisolated なコンテキストからは呼べません |
| 通知の `show`、`update`、`schedule` の `content` | 引数は `sending` です。Swift 6 の言語モード（または complete の並行性チェック）では、呼び出し後も使い続ける content はコンパイルできません。呼び出しごとに新しい `NotificationContent` を作ってください |
| 任意の `Error` を持つ `NotificationError` と `ShareError` のケース | `FailureDetail` を持つケースになり、一部のケースは削除され、一部は追加されました。これらに対する網羅的な `switch` はコンパイルできなくなります。ダイアログは `DialogError` を報告します |
| `IosNotificationManager.setup()` | 起動が終わる前に `IosNotificationManager.installDelegate()`（上の「通知の delegate」を参照）。`setup()` は非推奨です |
| `onActionReceived`、`onTextInputActionReceived` | `IosNotificationManager.shared.responses.addListener`。複数のリスナーを登録でき、イベントはリスナーが登録されるまで保持されます。`launchResponse()` はアプリを起動した通知を返します。2 つのプロパティは非推奨です |
| `IosNotificationManager` が `UNUserNotificationCenterDelegate` に準拠 | 準拠しません。ライブラリの delegate は内部のものです |
| `userNotificationCenter(_:openSettingsFor:)`（設定アプリにある、アプリの通知設定へのリンク）で設定アプリを開いていました | ライブラリは何も開きません。リクエストはイベントとして `IosNotificationManager.shared.settingsRequests` に届くので、アプリ独自の設定画面を表示してください |
| `async` のコンテキストからの、完了ハンドラーのない呼び出し | 同じ名前の `async` 版が加わったため、そうした呼び出しには `await`（と `try`）が必要です |
| 任意の `userInfo` の値 | 値はプロパティリストの型である必要があります（`NSNull` と `NSURL` は拒否されます）。キー `com.jonghyunkim.nativetoolkit` は予約済みです。ライブラリは自身の通知にこのキーを加え、返す `userInfo` からは取り除きます |
| 登録済みの識別子でカテゴリを登録すると、両方が残ることがありました | 新しいカテゴリが古いものを置き換えます |
| `Log` | 非推奨です。ライブラリは `os.Logger` でログを出し、秘密の値は非公開にします |
| `NotificationPermissionHelper`、`NotificationCategoryOptions.allowAnnouncement` | 非推奨です。`NotificationPermissionHelper` の代わりに `IosNotificationManager.requestPermission(options:presenter:)` を使ってください。`allowAnnouncement` は効果がありません（iOS 15 以降、iOS が無視します） |
| 通知の操作、表示に失敗したダイアログや共有シート、失敗した共有アクティビティの `errorMessage` | 固定の英語の文です（例: `"Notification permission was denied."`）。文ではなく、エラーケースかエラーコードで分岐してください |
| Swift の API のみ | 2 つ目の XCFramework にある C ABI（上の「C ABI」を参照） |

1.x がスケジュールまたは表示した通知と、1.x が登録したカテゴリは、更新後も残ります。一覧に含まれ、識別子で取り消しや削除ができます。それらのタップとアクションは、以前の delegate が処理しない場合、ライブラリのリスナーに届きます。

2.0.0 では、ダイアログ、Share、通知権限のリクエスト、通知の設定画面に presenter 引数が加わりました。また、ダイアログや非同期のクリップボードのロードをキャンセルするためのリクエストボックスと、`DialogRequest` を受け取る `IosDialogManager.show(_:)` が加わりました。操作ごとの変更は、各機能ページの iOS の節に記載しています。

### Windows

#### 対応プラットフォーム: Windows x64（win-x64）

Windows ライブラリは、1 つの実装を 2 つの NuGet パッケージとして配布します。呼び出し方に合う方を入れてください。両方入れても構いません。

| パッケージ | 対象 | 内容 |
|---|---|---|
| `NativeToolkit` | C++ から呼ぶ場合 | C++ API の公開ヘッダー（`NativeToolkit/`）と静的ライブラリ |
| `NativeToolkit.CApi` | C から、また他の言語から呼ぶ場合 | C ABI の公開ヘッダー（`NativeToolkitC/`）、`NativeToolkitC.dll`、その import ライブラリ |

`NativeToolkit` は MSVC v143、`/std:c++20`、DLL ランタイム（`/MD`、`/MDd`）、x64 で作った静的ライブラリです。これらの設定が異なるプロジェクトは LNK2038 でリンクに失敗します。`NativeToolkit.CApi` にはこの制約はありません。ヘッダーが C99 だけで書かれているためです。

どちらも `Microsoft.WindowsAppSDK` を依存として宣言しており、NuGet が一緒に復元します。パッケージ識別子を持たないアプリでは、`Microsoft.WindowsAppRuntime.Bootstrap.dll` を実行ファイルの隣に置く必要もあります。

1. `windows-native-toolkit-2.0.0.nupkg` と `windows-native-toolkit-capi-2.0.0.nupkg` を `C:\packages` にコピーします。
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

#### 1.x からの移行

1.x は C ABI だけを公開する 1 つのパッケージでした（`showAlertDialog`、`initNotificationManager`、`initClipboardManager` など）。2.0.0 はそれを置き換えます。すべての関数の名前とシグネチャが変わるため、1.x 向けに書いたコードはそのままではコンパイルできません。

| 1.x | 2.0.0 |
|---|---|
| `<common.h>`、`<WindowsDialogManager.h>`、`<WindowsNotificationManager.h>`、`<WindowsClipboardManager.h>` | `<NativeToolkit/Dialog.h>` など、または `<NativeToolkitC/Dialog.h>` など |
| JSON の文字列 | 型のある構造体（C++）、または内容のビルダー（C ABI） |
| `wchar_t*` のバッファーと 2 回の呼び出し | 呼び出しが返す値（C++）、または `_free` で解放するハンドル（C ABI） |
| `DWORD* pError` | `Result<T>`（C++）、または戻り値と `ntk_last_system_code()`（C ABI） |
| プロセス全体の状態を持つ自由関数 | 寿命が明示された `Clipboard::Session` と `Notification::Manager` |

操作ごとの対応は、各機能ページの Windows の節にあります。まだ移行できないプロジェクトは、1.11.0 のリリースのままで使えます。そちらの Windows のパッケージには 1.x の C ABI が残っています。

### macOS

#### 対応プラットフォーム: macOS arm64, x86_64

macOS ライブラリは 2 つの XCFramework で配布します。

| XCFramework | 対象 | 内容 |
|---|---|---|
| `mac-native-toolkit-2.0.0.xcframework` | Swift から呼ぶ場合 | Swift の API（`MacLibrary.framework`、モジュール `MacLibrary`） |
| `mac-native-toolkit-capi-2.0.0.xcframework` | C、C++、Objective-C、その他の言語から呼ぶ場合 | C ABI（`MacLibraryCApi.framework`、ヘッダー `NativeToolkitC/`）。Swift の API を呼ぶため、上の XCFramework に依存します。両方を埋め込んでください |

`dist/1.15.0/mac/include/NativeToolkitC/` には、C ABI の XCFramework と同じヘッダーを収めています。ヘッダーからバインディングを生成するツール向けです。

要件:

- アプリの最小デプロイメントターゲットが macOS 15.0 以降。ライブラリは macOS 15.8.3 と macOS 26.6.2 で試験しました。対応しているほかのバージョン（15.0〜15.8.2 と、26.6.2 以外の 26 のバージョン）は試験していません。macOS 27 は試験しておらず、後のリリースで対応する予定です
- アプリが Swift の API を使う場合は Xcode 26.3 以降（Xcode がライブラリの Swift インターフェースを読み込むため）。C ABI だけを使うアプリは、どの Xcode 26 でもビルドできます。`dist/1.15.0/mac/` の XCFramework は Xcode 26.6 でビルドしています
- ライブラリはアプリの中で動きます（メインランループを `NSApplication` が回している `.app` バンドル）。コマンドラインツールのようにアプリバンドルのないプロセスでは、通知の操作は通知センターに触れずに失敗します
- 2 つのフレームワークはどちらも動的で、ユニバーサル（arm64 と x86_64）の、シンボリックリンクを含むバージョン付きバンドルです（手順 1 を参照）。署名はリンカーのアドホック署名だけで、Team ID はありません。**Embed & Sign** にすると、Xcode がアプリの証明書で署名し直します
- iOS ライブラリと違い、macOS のフレームワークにはプライバシーマニフェスト（`PrivacyInfo.xcprivacy`）は含まれていません

手順:

1. `mac-native-toolkit-2.0.0.xcframework` を、作成した Xcode プロジェクト直下の `Frameworks` フォルダ（なければ作成）にコピーします。C ABI を使う場合は `mac-native-toolkit-capi-2.0.0.xcframework` も同じ場所にコピーします。コピーには、フレームワークの中のシンボリックリンクを保つ Finder、`cp -R`、`ditto` を使ってください。シンボリックリンクをファイルのコピーに置き換えるツールではフレームワークが壊れ、署名が `bundle format is ambiguous (could be app or framework)` で失敗します。コピーを確かめるには、`ls -l Frameworks/mac-native-toolkit-2.0.0.xcframework/macos-arm64_x86_64/MacLibrary.framework/Versions/Current` が `Current -> A` を表示することを確認します。
2. Xcode 26.3 以降（C ABI だけを使うアプリは任意の Xcode 26）で対象プロジェクトを開き、**Project Navigator** でアプリのターゲットを選択します。
3. **General** タブを開き、**Frameworks, Libraries, and Embedded Content** の **+** を押します。
4. **Add Other...** → **Add Files...** を選択し、`Frameworks/` から XCFramework（または 2 つの XCFramework）を追加します。
5. それぞれの XCFramework の Embed 設定を **Embed & Sign** に変更します。ここで追加した XCFramework のフレームワークとヘッダーは Xcode が自分で見つけるため、`Framework Search Paths` に追加する必要はありません。
6. **Signing & Capabilities** で Team が正しく設定されていることを確認し、下の [コード署名と Library Validation](#コード署名と-library-validation) を読んでください。
7. **Product** → **Clean Build Folder** を実行してから、**Run** でビルド・起動します。
8. エラーなく起動できれば組み込み完了です。

Unity については、`unity-native-plugin` リポジトリを参照してください。

このライブラリは、Swift（サンプルアプリ）、C と Objective-C の試験用のアプリ、`unity-native-plugin` を通した Unity から呼んで確かめました。Flutter・Rust・Godot などのほかの環境では確かめていません。

##### コード署名と Library Validation

Hardened Runtime が有効な場合、Library Validation により、アプリが読み込めるのは Apple またはアプリ自身の Team が署名したフレームワークだけになります。2 つのフレームワークが読み込まれるかどうかは、アプリの署名で決まります。

| アプリ | Hardened Runtime | 結果 |
|---|---|---|
| Team の証明書で署名（フレームワークも Embed & Sign で署名） | 有効 | 読み込まれます。リリースではこれを使ってください |
| アドホック署名（"Sign to Run Locally"）。Team ID はありません | 無効 | 読み込まれます |
| アドホック署名 | 有効で、エンタイトルメント `com.apple.security.cs.disable-library-validation` あり | 読み込まれます |
| アドホック署名 | 有効で、そのエンタイトルメントなし | **起動しません**。アプリとフレームワークの Team ID が異なるため dyld がフレームワークの読み込みを拒否し、アプリは起動時にクラッシュレポートを残して止まります |

Team を使わずに開発している間は、Hardened Runtime を無効にするか、`com.apple.security.cs.disable-library-validation` を追加してください。リリースでは、アプリと 2 つのフレームワークを同じ Team の証明書で署名し、Library Validation は有効のままにしてください。確かめたこと: 1 つの Team の Apple Development 証明書で署名したアプリと 2 つのフレームワークは、Hardened Runtime を有効にした状態で読み込まれ、動作します。Developer ID 証明書での署名と公証（notarization）は確かめていません。

サンドボックス化したアプリ（App Sandbox）では、C ABI を通じて次のことを確かめました。通知の delegate のインストールとリスナーの追加、名前付きペーストボードの作成・書き込み・読み取り・削除、アラートの表示とキャンセル、そしてオープンパネルで選んだパスを後で読み取り、続けて Share のピッカーを表示することです。そのほか（通知の表示、一般ペーストボード、保存パネル、名前を指定した共有サービス）は、サンドボックスでは確かめていません。オープンパネルと保存パネルには、利用者が選んだファイルのエンタイトルメントが必要です。[ダイアログ機能](dialog.ja.md#macdialogmanager) の macOS の節を参照してください。

##### 通知の delegate

通知イベント（クリック、アクションボタン、テキスト入力の返信、アプリ自身の通知設定を表示するようにというシステムからのリクエスト）と、アプリがアクティブなときに表示する通知には、ライブラリの `UNUserNotificationCenter` delegate が必要です。起動が終わる前に、メインスレッドでインストールしてください。`main` の中、SwiftUI の `App.init` の中、またはアプリケーション delegate の `applicationWillFinishLaunching(_:)` までに行います。

- Swift の API: `MacNotificationManager.shared.installDelegate()`
- C ABI: アプリのネイティブコードから `ntk_notification_install()` を呼びます。起動後に自身のコードを動かし始めるランタイム（ゲームエンジンのスクリプト、Dart の isolate など）からでは、アプリを起動した応答には間に合いません。その応答は、起動時の応答ではなく通常のイベントとして届きます

ライブラリは、それまで設定されていた delegate を保持し、そこへ転送します。ライブラリが作成していない通知は、その delegate がメソッドを実装していればそちらに渡ります。独自の delegate は、ライブラリの delegate をインストールする前に設定してください。その後に別の `UNUserNotificationCenter` delegate を設定しないでください。設定すると、ライブラリがイベントを受け取れなくなります。[通知機能](notification.ja.md#delegate-のインストール-1) の macOS の節を参照してください。

##### C ABI

C ABI は、C、C++、Objective-C、その他の言語からライブラリを呼ぶアプリ向けです。Swift のアプリは Swift の API を直接呼んでください。

- ヘッダーは、フレームワークから `#include <MacLibraryCApi/NativeToolkitC/Notification.h>` のように取り込むか、`dist/1.15.0/mac/include` をヘッダー検索パスに加えて `#include <NativeToolkitC/Notification.h>` と書きます。モジュールを有効にした Objective-C では `@import MacLibraryCApi;` と書けます
- どの関数も任意のスレッドから呼べます（`ntk_notification_install` だけはメインスレッド限定です）。また、どの関数もメインスレッドを待ちません。完了、イベント、受け付けた呼び出しの `release` はメインキューで非同期に届きます（`ntk_dialog_cancel` でキャンセルしたダイアログの完了は、メインキューではなくメインランループを通じてメインスレッドに届きます）。メインキューは、ランタイムが作成したスレッドではないことがあります。Dart では `NativeCallable.isolateLocal` ではなく `NativeCallable.listener` を使ってください。入口で拒否された呼び出しは、エラーを返し、戻る前に呼び出し元のスレッドで `release` を呼びます
- AppKit のアプリと同じく、アプリのメインスレッドはランループを回している必要があります。ライブラリのダイアログやパネルが開いている間もメインキューは動き続けるため、ほかの完了も届きます。アプリが `DispatchQueue.main.async` のブロックの中から開始したモーダルセッションはメインキューを占有し、ライブラリの完了はそのセッションが閉じるまで待ちます（失われはしません）
- ダイアログ、オープンパネルと保存パネル、Share には、アプリが前面にあることが必要です。つまり、アプリがアクティブで、キーウィンドウ（なければメインウィンドウ）があり、それが表示されていて、最小化されておらず、アクティブな Space にあることです。そうでない場合は `NOT_FOREGROUND` で完了します。ウィンドウのないアプリ（メニューバーのアプリ）は、C ABI ではこれらを表示できません。Swift の API は、ウィンドウがなくてもダイアログを表示できます。Share は常にそのウィンドウのコンテンツビューに表示されます。通知権限のリクエストと通知の設定画面には、アプリが前面にあることは必要ありません
- 他のアプリが一般ペーストボードに置いた内容を読み取ると、macOS がペーストを許可するかどうかを利用者に尋ねることがあります（macOS 15.4 以降）。macOS が尋ねている間も、メインスレッドは動き続けます。拒否された読み取りはエラーではなく、空として読まれます。[クリップボード機能](clipboard.ja.md#プライバシー-macos-が確認すること) の macOS の節を参照してください
- アプリバンドルのないプロセスでは、通知センターに届きうる通知の関数（読み取りの関数、`_free` の関数、内容のビルダーの設定関数、`ntk_notification_listener_remove` を除くすべて）が `NOT_SUPPORTED` を返します。`ntk_notification_install` は最初にスレッドを確認します。メインスレッド以外では、アプリバンドルの有無にかかわらず `WRONG_THREAD` を返します
- 文字列は NUL 終端の UTF-8 です。macOS では `ntk_last_system_code()` は常に 0 です

既知の制限:

- U+0000 を含む通知の識別子（ライブラリを使わずに追加した通知だけが持ちえます）と、U+0000 を含む Share のサービスのタイトルは、試験しておらず、対応していません。
- U+0000 を含むクリップボードの型識別子（他のアプリがペーストボードに置いたもの）は、その位置を U+FFFD に置き換えて報告されます。また、`ntk_clipboard_read_data_async` ではその型を読み取れません。

関数、スレッド、エラーは、各機能ページの macOS の節にある C ABI の項に記載しています。

##### macOS ライブラリを 2.0.0 へ移行する

2.0.0 は 1.x とソース互換性がありません。モジュール名は `MacLibrary` のままなので、`import MacLibrary` は変わりません。1.x 向けに書いたコードは、次のものを使っている箇所で変更が必要です。

| 1.x | 2.0.0 |
|---|---|
| `UnityMacPlugin`（Unity ブリッジ） | 削除しました。すべての言語について、C ABI（`mac-native-toolkit-capi-2.0.0.xcframework`）がこれに代わります。まだ移行できないプロジェクトは 1.14.0 のリリースのままで使えます。そちらの macOS のファイルには 1.x のブリッジが残っています |
| フレームワークのバンドル ID `mac.library.MacLibrary.MacLibrary` | `com.jonghyunkim.nativetoolkit.MacLibrary`（C ABI は `com.jonghyunkim.nativetoolkit.MacLibraryCApi`）。1.x と 2.0.0 の `MacLibrary.framework` を同じアプリに入れることはできません |
| ログのサブシステム `com.unity.native.toolkit`、カテゴリ `NativeToolkit` | サブシステムは `com.jonghyunkim.nativetoolkit.MacLibrary`（C ABI は `com.jonghyunkim.nativetoolkit.MacLibraryCApi`）で、カテゴリはログを出すライブラリの型の名前です。ライブラリは `os.Logger` でログを出し、秘密の値は非公開にします |
| 隔離（isolation）のない完了ハンドラー | Dialog、Share、Notification の完了は `@MainActor @Sendable` で、メインスレッドで届きます。Clipboard のコールバックは `@Sendable` です。値の型は `Sendable` で、ライブラリは Swift 6 の言語モードでビルドしています |
| 独自に実装した `ShareRepository` と `NotificationRepository` | どちらのプロトコルも `Sendable` を要求します |
| `NotificationRepository`、`NotificationRepositoryImpl`、通知のユースケースを直接呼ぶ、または実装する | それらの完了は `@Sendable` で、メインスレッドで呼ばれる保証はありません。独自の `NotificationRepository` は、その `setCategories` から `NotificationCategoryUseCases` を呼ばないでください。ユースケースは再入できないロックを持ったまま `setCategories` を呼ぶため、その呼び出しは戻りません |
| `NSAlertDelegate` に準拠した `MacDialogManager` | 準拠しません（ライブラリはリクエストごとに内部の delegate を使います）。また、`final` です。マネージャーをアラートの delegate に設定しないでください |
| ダイアログが閉じるまでメインキューが止まっていました | ダイアログの表示中も、メインキューとメインアクターは動き続けます。ライブラリのダイアログ、パネル、共有ピッカーは 1 つのキューで待ちます。ダイアログを表示する前に見つかった失敗は、呼び出しが戻った後に完了で届きます |
| ダイアログのヘルプボタンでリクエストが完了していました | `DialogOptions.onHelp` を呼び、アラートは開いたままです。`DialogResult.helpButtonPressed` は非推奨で、常に `false` です |
| `NSApp.abortModal()` や `NSApp.stopModal()` で閉じたダイアログが最初のボタンを押したように見えることがあり、4 つ目以降のボタンは最初のボタンとして報告されていました | `DialogError.cancelledBySystem` になります。ライブラリが知らない戻り値は `.executionFailed` です。4 つ目以降のボタンは、そのボタン自身のインデックスで報告されます（4 つ目は `.button(index: 3)`）。`showSaveFileDialog` は、ほかのパネルと同じく空のタイトルを拒否します |
| 任意の `Error` を持つ `DialogError`、`ShareError`、`NotificationDomainError` のケース | 一部のケースは削除され、一部は追加されました。システムの失敗は `FailureDetail` を持ちます（`underlying` を読んでいた箇所で読んでください）。これらに対する網羅的な `switch` はコンパイルできなくなります。ライブラリは library evolution を有効にしてビルドしているため、その enum に対する `switch` には、すべてのケースを並べていても `@unknown default` の分岐が必要です |
| 失敗した共有の `errorMessage` はシステムのローカライズされた説明でした | ライブラリの英語の文で、システムのエラーのドメインとコードを含みます。文ではなく、エラーケースかエラーコードで分岐してください |
| `MacNotificationManager.shared.setup()` でマネージャーが `UNUserNotificationCenterDelegate` になっていました | 起動が終わる前に `installDelegate()`（上の [通知の delegate](#通知の-delegate-1) を参照）。`setup()` は非推奨で、`MacNotificationManager` は `UNUserNotificationCenterDelegate` に準拠しません |
| `setActionReceivedHandler(_:)`、`setTextInputActionReceivedHandler(_:)`（`onActionReceived`、`onTextInputActionReceived`） | `MacNotificationManager.shared.events` のハンドラー。`launchResponse()` はアプリを起動した応答を返します。以前の受け取り方は非推奨で、クロージャーは `@MainActor @Sendable` です。これらも引き続き呼ばれるため、これらと `events` の両方を使うアプリは、通知の応答をそれぞれ 2 回受け取ります |
| `requestPermission` は拒否を失敗として報告していました | 変わりません。新しい `requestPermission(options:presenter:completion:)` とその `async` 版は、拒否を `false` として報告します |
| `registerCategory(_:)` は、通知センターのカテゴリを、ライブラリが登録したカテゴリで置き換えていました | ライブラリはシステムからカテゴリを読み取り、渡されたカテゴリだけを変更します。アプリ独自のカテゴリは残ります。完了は、変更を読み戻した後に届きます。読み戻せなかったことは `NotificationDomainError.isCategoryNotReadBack` で分かります |
| 任意の `userInfo` のキー | キー `com.jonghyunkim.nativetoolkit` は予約済みです（`invalidUserInfo`）。ライブラリは自身の通知にこのキーを加え、返す `userInfo` からは取り除きます。文字列でない値（ライブラリの外のコードが入れたもの）は、イベントの `userInfo` から除かれます |
| 0 以下や NaN の時間間隔、または 60 秒未満の繰り返し間隔で、プロセスがシステムの例外で止まっていました | `invalidTrigger` で失敗します。`NotificationTrigger.isValid` は呼び出しの前にそれらを確認します。1 秒未満の間隔は確認しませんが、それも `show` と `schedule` は `invalidTrigger` で拒否します（`update` は拒否しません） |
| 完了のない `cancelScheduled`、`cancelAllScheduled`、`removeDelivered`、`removeAllDelivered` | その形は残ります。完了を持つ 2 つ目の形は、システムの削除の呼び出しが戻った後に呼ばれます。これが示すのは呼び出しの順序で、システムが削除を反映したことではありません |
| `NotificationRepositoryImpl(center:)` | `NotificationRepositoryImpl()`。ユースケースの型、`NotificationRepositoryImpl`、`NotificationPermissionHelper`、`IconConfiguration.from(json:)` は非推奨です |
| `BridgeError`、`Log`、`ClipboardLog` | 公開 API から外しました。`BridgeError` と `Log` はなくなり、`ClipboardLog` は内部のものです |
| アプリバンドルのないプロセスでの通知の操作がプロセスを止めることがありました | `unavailableInProcess` で失敗します。また、`MacNotificationManager.shared` に触れただけでは通知センターに触れません |
| Share | 1 つ目の共有が終わる前に要求した 2 つ目の共有は、メインキューの同じ周回であっても、`alreadyInProgress` で 1 回完了します。2 つの完了の順序は保証されません。アプリのモーダルセッションが開いている間に開始した共有は、ピッカーを表示せずに完了します。2.0.0 の形（`share(content:presenter:anchor:)`、`shareViaService(content:serviceName:presenter:)`）では `noPresenter` で、1.x の形では `noAnchorView` で完了します。ライブラリは、タイムアウトなしでサービスの結果を待ちます。`shareViaService(content:serviceName:presenter:)` とその完了ハンドラーの形が、`shareViaService(content:serviceName:)` と `share(content:serviceName:completion:)` に代わります。この 2 つは非推奨で、キューを通さずにすぐサービスを実行し、別の共有が表示中または実行中の間は `alreadyInProgress` で失敗します |
| `makePasteButton` が返したビューをメインスレッド以外で解放すると、プロセスが止まっていました | 止まらなくなりました。ビューはメインスレッドで解放してください。その後は `onPaste` は呼ばれません。別のスレッドで解放した場合は、その時点で届けている途中の `onPaste` が 1 回届くことがあります |
| `async` のコンテキストからの、完了ハンドラーのない呼び出し | 同じ名前の `async` 版が加わったため、そうした呼び出しには `await`（と `try`）が必要です |

1.x がスケジュールまたは表示した通知と、1.x が登録したカテゴリは、更新後も残ります。一覧に含まれ、識別子で取り消しや削除ができます。それらの応答は、以前の delegate が処理しない場合、ライブラリのイベントに届きます。

このうちスケジュールまたは表示した通知が残るのは、1.x がそれらを追加したときに macOS が保存したコード署名の要件を、更新後のアプリが満たす場合だけです。ad hoc で署名したアプリの要件は、そのビルドそのもの（cdhash）を指します。そのような 1.x のアプリを ad hoc で署名した別のビルドに置き換えたところ、1.x がスケジュールまたは表示した通知は、更新後のアプリの一覧に 1 件も含まれませんでした。通知の許可とカテゴリは、macOS がバンドル ID ごとに保持するため残りました。これはライブラリではなく macOS の動作です（macOS 15.8.3 と 26.6.2 で確認）。同じ Team の Developer ID で署名した更新は確認していません。

2.0.0 のフレームワークの署名はアドホック署名だけで、Embed & Sign で署名されます。Hardened Runtime と Library Validation を有効にしたアドホック署名のアプリは、これらを読み込めません。[コード署名と Library Validation](#コード署名と-library-validation) を参照してください。

2.0.0 で加わったもの: ダイアログ、Share、通知権限のリクエストの presenter 引数（`PresenterSelection`）、`DialogRequest` を受け取る `MacDialogManager.show(_:presenter:requestBox:completion:)`、ダイアログやクリップボードの検出をキャンセルするためのリクエストボックス、共有のアンカー、クリップボードの変更の複数の受け手、`MacNotificationManager.isDelegateInstalled`、そして 2 つ目の XCFramework にある C ABI（上の [C ABI](#c-abi-2) を参照）です。操作ごとの変更は、各機能ページの macOS の節に記載しています。

# API 使用方法

- [ダイアログ機能](dialog.ja.md)
- [通知機能](notification.ja.md)
- [シェア機能](share.ja.md)
- [クリップボード機能](clipboard.ja.md)
