---
title: "Android"
sidebar:
  order: 1
translation:
  intro: "6d612a86"
---

<!-- id: supported-platform-android-12-api-31-and-later src: b71ad1f2 -->
## 対応プラットフォーム: Android 12（API 31）以降

Android ライブラリは 2 つの AAR で配布します。

| AAR | 対象 | 内容 |
|---|---|---|
| `android-native-toolkit-{{lib.android}}.aar` | Kotlin・Java から呼ぶ場合 | Kotlin の API（`com.jonghyunkim.nativetoolkit.*`） |
| `android-native-toolkit-capi-{{lib.android}}.aar` | C、C++、その他の言語から呼ぶ場合 | C ABI。`libntk.so`（`arm64-v8a`、`x86_64`）、Prefab で提供するそのヘッダー、そこから呼ぶ Kotlin 側を含みます。Kotlin の API の AAR に依存します |

要件:

- `minSdk` 31 以降、`compileSdk` 36 以降
- Android Gradle Plugin 8.9.1 以降（AndroidX の依存が必要とするため）
- アプリを Kotlin で書く場合は Kotlin 2.1 以降（ライブラリは実行時に `kotlin-stdlib` 2.2 以降を必要とし、Gradle がこれを解決します）
- ライブラリのマイナーバージョンで、エラーと enum の値、既存の sealed 型の種類が増えることがあります。Kotlin では `else`、C では `default` の分岐を書いてください。[Versions and support](../../spec/versions.md)（英語）を参照してください

<!-- id: option-a-the-maven-repository-recommended src: afe194ac -->
### 方法 A: Maven リポジトリ（推奨）

`dist/{{release}}/android/m2/` は、2 つの AAR とその依存情報を収めた Maven リポジトリです。AAR が必要とする AndroidX と Kotlin のライブラリは Gradle が解決します。

1. `dist/{{release}}/android/m2/` をプロジェクトにコピーします（例: `third_party/native-toolkit-m2/`）。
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
    implementation("io.github.kimjh4941:android-native-toolkit:{{lib.android}}")
    // C ABI です。C や他の言語からライブラリを呼ぶ場合に追加します。実行時に Kotlin の API を必要とし、
    // それを実行時の依存として取り込みます。アプリ自身の Kotlin・Java のコードも Kotlin の API を
    // 呼ぶ場合は、上の行も残してください。
    implementation("io.github.kimjh4941:android-native-toolkit-capi:{{lib.android}}")
}
```

<!-- id: option-b-the-aar-files src: 6468ed6f -->
### 方法 B: AAR ファイル

AAR ファイルを自分で配置する場合、Gradle はそれらの依存先を知らないため、下の依存関係もあわせて追加してください。

1. `android-native-toolkit-{{lib.android}}.aar`（C ABI を使う場合は `android-native-toolkit-capi-{{lib.android}}.aar` も）を `app/libs` に配置します。
2. `app/build.gradle.kts` に AAR と依存関係を追加します。

**app/build.gradle.kts:**

```kotlin
dependencies {
    implementation(files("libs/android-native-toolkit-{{lib.android}}.aar"))
    implementation(files("libs/android-native-toolkit-capi-{{lib.android}}.aar")) // C ABI を使う場合のみ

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

<!-- id: initialization src: 43759eea -->
### 初期化

ライブラリは、アプリの起動時に AndroidX App Startup（`androidx.startup.InitializationProvider`。AAR がマージ後のマニフェストに追加します）を通じて自動で初期化されます。呼び出す必要のあるものはありません。

App Startup が先に動かない次の場合は、最初の呼び出しの前に自分で初期化してください。

- アプリが App Startup を無効にしている（またはマージ後のマニフェストからライブラリの initializer を取り除いている）場合
- アプリの既定のプロセス以外のプロセスからライブラリを呼ぶ場合（App Startup は既定のプロセスでしか動きません）
- 自前の `ContentProvider` から呼ぶ場合（App Startup のものより先に生成されることがあります）

方法:

- Kotlin の API: 最初の Activity の `onCreate` から、その Activity を渡して `LibraryRuntime.ensureInitialized(activity)`（`com.jonghyunkim.nativetoolkit.common.runtime`）を呼びます。ライブラリはそれ以降、前面の Activity を追跡します。アプリケーションコンテキストだけを渡すと、すでに画面に出ている Activity を取りこぼし、次の Activity が始まるまでダイアログと権限リクエストは「前面にない」として完了します
- C ABI: C からは `ntk_android_init(env, activity)`、Kotlin からは `NativeToolkitCApi.init(activity)` を呼びます。ダイアログなど前面で動く機能が Activity を見つけられるよう、現在の Activity があれば渡してください。どちらも待ちません。`ntk_android_init` は `NTK_ANDROID_ERROR_IN_PROGRESS`（別のスレッドが初期化中）や `NTK_ANDROID_ERROR_JNI_FAILURE` を、`NativeToolkitCApi.init` は `IN_PROGRESS` や `RETRYABLE_ERROR` を返すことがあります。その場合は後でもう一度呼んでください。C ABI の準備ができているかは `ntk_android_is_initialized()` で確認できます

<!-- id: permissions-and-components-added-to-your-app src: 28d3fa26 -->
### アプリに加わる権限とコンポーネント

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

<!-- id: debug-log src: 5d5409c4 -->
### デバッグログ

ライブラリは、警告とエラーを logcat に出力します。受け取った呼び出しも見るには、端末でデバッグログを有効にしてからアプリを操作します。ビルドし直す必要はありません。

```bash
adb shell setprop log.tag.NativeToolkit DEBUG
```

logcat に、タグが `ntk`（C ABI）の行と、`com.jonghyunkim.nativetoolkit` で始まるタグ（Kotlin のコード）の行が出ます。この設定は端末を再起動するまで有効です。`DEBUG` の代わりに `INFO` を指定すると無効になります。クリップボードの内容、ダイアログの入力、通知の文言と `data` の値、共有する文言とファイル名は記録されません。出るのは、多くても長さや有無だけです。ダイアログのタイトル、メッセージ、選択肢、ボタンの文言は記録されます。

<!-- id: crash-reports src: ed6d1e77 -->
### クラッシュレポート

アプリがネイティブコードでクラッシュすると、logcat と tombstone には `libntk.so` の行がアドレスで出ます。C ABI の AAR には、アプリに入る小さいライブラリのほかに、Prefab 用のデバッグシンボル付きのライブラリが入っています。Android NDK の `ndk-stack` にこれを渡すと、アドレスを関数名と行番号に直せます。

```bash
unzip android-native-toolkit-capi-{{lib.android}}.aar 'prefab/*' -d ntk
ndk-stack -sym ntk/prefab/modules/ntk/libs/android.arm64-v8a -dump crash.txt
```

アプリに入れたものと同じリリースの AAR を使ってください。x86_64 の端末でのクラッシュには `android.x86_64` を使います。Kotlin のクラスの名前は、AAR の中でも元のままです。アプリを R8 でビルドしている場合は、アプリの `mapping.txt` にライブラリのクラスも含まれます。

<!-- id: c-abi src: 46386d2b -->
### C ABI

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
