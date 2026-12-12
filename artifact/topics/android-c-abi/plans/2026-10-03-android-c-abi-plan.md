# Android の汎用 C ABI — 企画（0〜7 章）

- 2026-12-12 に README から移した（`topic-document-size`、`sdk-maintenance` の段階 3）。中身と章の番号は変えていない。今の状態は [README](../README.md)
- 本文の `results/…`・`reviews/…` などの相対のパスは、トピックのフォルダー（`artifact/topics/<topic>/`）から見たもの
- README の頭にあった記録（改訂）は、下の「README の頭から移した記録」にそのまま置いた

## README の頭から移した記録

- 改訂: 2026-10-03 に別モデル 2 者のレビュー（`reviews/2026-10-03-android-c-abi-plan-review-v1.md`）を反映した。決定を 4 つ決め直した（D-7、D-10 の ABI、D-11、D-17）。同日に 2 回目のレビュー（`reviews/2026-10-03-android-c-abi-plan-review-v2.md`）を反映し、D-2 の代わりの経路を消し、D-18（minSdk）を足し、D-11 と D-17 を具体にした。3 回目の確認（`reviews/2026-10-03-android-c-abi-plan-review-v3.md`）で残った 2 件を直し、レビューを終えた

## 0. 調べたこと

2026-10-03 に、観点の違う 3 つの調査と、ツールチェーンの版の調査を行った。外部の版情報は、レビューのときに公式の出典と Google Maven の AAR の実物でもう一度確かめた（レビュー v1 の事実の照合）。この README の事実は、断りがない限りこれらから引いている。

| 観点 | 調べたもの |
|---|---|
| Windows の C ABI のうち引き継ぐもの | C ABI の設計書（全 1,591 行）、段階 5・6 の結果、レビュー 2 回分、公開ヘッダー 4 つ、`check_c_abi_contract.py` / `check_manual_c_examples.py` |
| Android の今の公開面 | `unity_android_plugin` と `android_library` の全公開メソッド、JSON の入力、listener、manifest、テスト、`unity-native-plugin`（別リポジトリ）の C# 側 |
| NDK で C ABI を作る前提 | developer.android.com の JNI Tips、middleware ベンダー向けガイド、16 KB ページ、Prefab、NDK のリリース、Unity 6 / Flutter / Godot の公式文書（出典は 8.5） |
| ツールチェーンの版 | AGP、Gradle、Kotlin、androidx の最新の版と、利用者（Unity、Flutter）の上限（8.3） |

## 1. 何が問題か

### 1.1 Android には C ABI が無い

Windows の README（`windows-architecture/README.md` 1.1）は Android の構成を「`unity_android_plugin`: C ABI / JNI ブリッジ」と書いたが、実際には **Android に C / C++ のコードは 1 行も無い**（`externalNativeBuild`、CMake、`.so` はどれも無い）。

| 層 | 実体 |
|---|---|
| `android_library` | Kotlin の API（UseCase の集まり、`AndroidDialogFragment` など） |
| `unity_android_plugin` | Kotlin の `object` 4 つ（`UnityAndroid{Clipboard,Dialog,Notification,Share}Manager`）。Unity の C# が `AndroidJavaObject` で呼び、入力は JSON 文字列、結果は `AndroidJavaProxy` の listener で返す |

そのため、Unity 以外の C の利用者（Flutter の `dart:ffi`、Rust、Godot、React Native の C++、NDK のアプリ）は Android のライブラリを使えない。Unity も JNI の呼び出しを毎回 C# 側で組み立てている（`unity-native-plugin` の `Android*Manager.cs`、合計 2,395 行）。

### 1.2 ネイティブの利用者に届かないロジックが Unity のブリッジにある

`agent-rules/coding-rules/android.md` は「ネイティブ利用者に必要な機能を `unity_android_plugin` に置かない」と定めているが、次のものはブリッジにしか無い。C ABI はブリッジではなく `android_library` の上に載せるので、**これらを先に `android_library` へ移さないと C ABI から届かない**。

| 機能 | ブリッジにしか無いもの |
|---|---|
| Notification | 本文のタップ・アクションのボタン・dismiss を受ける `NotificationActionReceiver`（manifest に宣言）と、そのイベントの配送。リソース名から drawable / layout / id を引く処理（`getIdentifier`）。PendingIntent の request code の体系。`canScheduleExactAlarms` と設定画面を開く処理のフォールバック（ライブラリでは `ComponentActivity` が要る `NotificationPermissionHelper` の中にしか無い） |
| Share | カスタムの Chooser Action を受ける動的 Receiver の一式（`ShareChooserActionReceiverRegistry`、世代 token、`RECEIVER_NOT_EXPORTED`）。アイコンの Base64 のデコード |
| Clipboard | エラーコードの表（`CLIPBOARD_EMPTY_CONTENT` など 7 つ） |
| Dialog | `FragmentActivity` への変換と `show`。結果の値の正規化（単一選択の `null` → `-1`） |
| 共通 | main スレッドへの受け渡し |

ネイティブのサンプル（`AndroidLibraryExample`）も、通知のアクション・dismiss と Chooser Action を受ける Receiver を 3 つ自前で持っている。中身は Toast や画面内の broadcast などサンプル固有の表示だが、イベントを受ける仕組みがライブラリに無いので、利用者が自分で書く必要がある。

### 1.3 コールバックを返すスレッドが機能ごとに違う

| 機能 | 今の listener のスレッド |
|---|---|
| Clipboard | main |
| Share | main |
| Dialog | UI スレッド（Fragment から）。ただし内部のエラーは呼び出し元のスレッドで同期的に返る |
| Notification の操作の結果 | **呼び出し元のスレッドで同期的に**返る |
| Notification のアクション | main（`BroadcastReceiver.onReceive`） |

C ABI では 1 つの規則にそろえる必要がある（D-6）。

### 1.4 その他、移す前に分かっている不備

- Dialog: ブリッジの KDoc は「キャンセル時の入力は `null`」と書いているが、`AndroidDialogFragment.onCancel` は `""` を返す。Fragment の listener は保持されないので、画面の回転で消える。`showLoginDialog` がパスワードを `Log.d` に出している（`UnityAndroidDialogManager.kt` 406 行）。これは `agent-rules/coding-rules/android.md` の「全メソッドの先頭で全パラメータを `Log.d`」に従った結果で、規則どおりに受け口を書くと、パスワードやクリップボードの本文がまたログに出る（8.6）
- Notification: `launchAction` を JSON から読むが使っていない。shown のイベントはスケジュール通知でしか出ない
- Notification: 予約したスケジュール通知は、`AndroidNotificationCommandPayload` を Parcel ごと Base64 にして `SharedPreferences` に保存している（`NotificationSchedulerSupport.kt` 51-52 行）。Parcel には Parcelable のクラス名が入り、`platformOptions` は旧 `NotificationActionReceiver` を指す Intent を含む。`AlarmManager` に登録した PendingIntent も `ScheduledNotificationReceiver` のクラス名を明示している。そのため、**パッケージ名を変える（D-15）と、更新前に予約した通知は表示されず、`loadAll` の `runCatching` で黙って捨てられるので `restoreScheduled` でも作り直せない**。R8 でクラス名を難読化したアプリでも、更新のたびに同じ形で壊れうる（D-11）
- テスト: Dialog のテストはどのモジュールにも無い。Notification の instrumented テストと UI テストも無い。Android 用のテスト実行スクリプト（Windows の `scripts/windows/test_windows.ps1` に当たるもの）も無い
- `consumer-rules.pro` が 2 つとも空。JNI から名前で引くクラスを R8 から守る設定が無い
- 依存: `android_library` は `material` を宣言しているが、コードで 1 度も import していない。`appcompat` は `AppCompatResources` の 1 か所だけで、`AndroidDialogFragment` が使う `fragment` は宣言せず `appcompat` 経由で入っている

## 2. なぜ今やるか

- Windows の C ABI が 1.12.0 で出荷され、規約（名前、エラー、UTF-8、ハンドル、`struct_size`、`user_data` と `release`）が確定した。規約が新しいうちに 2 つ目の OS に広げれば、OS をまたいで同じ作法を保てる
- `unity-native-plugin` は Windows の P/Invoke を書き直したばかりで、C ABI を扱う C# の土台（`[MonoPInvokeCallback]`、ハンドルの `SafeHandle` など）がある。Android も同じ形にすれば、C# 側の 2,395 行の `AndroidJavaObject` の組み立てを P/Invoke に置き換えられる
- 1.2 のロジックの移設は、C ABI と関係なくルール違反の解消である

## 3. 目標の構成

段階 4 が終わった時点の形（D-15・D-16 の決定を反映した後の名前で描く）。`(新)` は新しく作るもの、`(移)` は 1.2 のロジックを移して作るもの。クラス名は案で、設計書で決める。

```
android/                                         # Gradle のルート（D-16）
  settings.gradle.kts                            # 各モジュールを相対パスで include する
  gradle/libs.versions.toml                      # 8.3 の版。NDK、androidx.startup、UiAutomator を足す
  android_library/                               # Kotlin の API（android-native-toolkit-2.0.0.aar）
    consumer-rules.pro                           # (新) manifest と Parcel / JSON の保存で名前を使うクラスを R8 から守る
    src/main/AndroidManifest.xml                 # 今の Receiver / Service に、移した Receiver と透明な Activity が加わる
    src/main/java/com/jonghyunkim/nativetoolkit/ # パッケージ名（D-15）
      clipboard/{domain,application,data,presentation}/
        domain/error/ClipboardDomainError.kt     # (移) ブリッジのエラーの分類（7 つ）をここで表す
      notification/{domain,application,data,presentation}/
        data/ResourceNameResolver.kt             # (移) リソース名 → drawable / layout / id
        data/PendingIntentRequestCodes.kt        # (移) request code の体系（衝突と桁あふれを直す）
        data/ScheduledNotificationStore.kt       # (新) 予約の保存。ライブラリのデータは JSON、利用者の Intent は Intent.toUri。1.x の保存データと Alarm を破棄する（D-11）
        presentation/NotificationEventReceiver.kt # (移) 本文のタップ・アクション・dismiss を受ける
        presentation/NotificationEvents.kt       # (移) イベントを受け取る口。受け手が登録されるまでイベントを保つ（4 章）。
                                                 # 層の外にある今の NotificationShownSupport（表示のイベント）もここに入れる
        presentation/settings/                   # (移) Activity の要らない canScheduleExactAlarms と設定画面を開く処理
      share/{domain,application,data,presentation}/
        presentation/ChooserActionReceiverRegistry.kt # (移) Chooser Action の動的 Receiver の一式
      dialog/{domain,application,presentation}/  # (変) 今は AndroidDialogFragment.kt の 1 ファイル。ほかの機能と同じ層に分ける（4 章）。
                                                 # 保存するデータが無いので data/ は作らず、port の実装を presentation/ に置く
        domain/model/                            # (新) Dialog の要求（6 種）と結果
        domain/error/                            # (新) アプリが前面にいない、ほかの Dialog が出ている など
        application/{port,usecase}/              # (新) Dialog を出す port と、利用者が呼ぶ UseCase
        presentation/                            # AndroidDialogFragment と、前面の Activity の上に出す port の実装（D-7）
      common/presentation/
        LibraryInitializer.kt                    # (新) androidx.startup。ForegroundActivityTracker を登録する（Kotlin だけの利用者にも効く）
        ForegroundActivityTracker.kt             # (新) ActivityLifecycleCallbacks で前面の Activity を追う。遅い初期化では明示的に渡された Activity から始める
        HostActivity.kt                          # (新) 透明な FragmentActivity。前面が FragmentActivity でないときだけ使う（D-7）
    src/test/  src/androidTest/

  android_library_capi/                          # (新) 汎用の C ABI（android-native-toolkit-capi-2.0.0.aar）
    build.gradle.kts                             # ndkVersion（r30）、externalNativeBuild、prefabPublishing、abiFilters（arm64-v8a / x86_64）
    consumer-rules.pro                           # JNI から名前で引く Kotlin のクラスと native メソッドを R8 から守る
    src/main/AndroidManifest.xml                 # androidx.startup の Initializer の登録
    src/main/cpp/
      CMakeLists.txt                             # ANDROID_STL=none で組み、libc++ を手で静的にリンクする（Prefab に stl: none。1a）、
                                                 # -fvisibility=hidden、16 KB のページ
      libntk.map                                 # 公開するシンボル: ntk_* と JNI_OnLoad だけ（Windows の .def に当たる）
      include/NativeToolkitC/                    # 公開ヘッダー（Prefab と dist/ に入れる）
        Common.h                                 # OS に依存しない部分（Windows と共通。分け方は 3.3）
        Android.h                                # ntk_android_init など Android だけの関数と定数
        Clipboard.h  Dialog.h  Notification.h  Share.h
      src/
        Common/                                  # JNI_OnLoad と RegisterNatives、JNIEnv の取得と attach / detach、
                                                 # jclass / jmethodID のキャッシュ、ハンドル、UTF-8 と Modified UTF-8、
                                                 # エラー、struct_size の読み取り、コールバックの登録表と release
        Clipboard/  Dialog/  Notification/  Share/   # C の入口。検査して Kotlin の受け口を JNI で呼ぶだけ
    src/main/java/com/jonghyunkim/nativetoolkit/capi/  # Kotlin の受け口。android_library を呼んで型を変換するだけ
      NtkInitializer.kt                          # androidx.startup（LibraryInitializer に依存）: Context を保存して System.loadLibrary("ntk")。
                                                 # UnsatisfiedLinkError（32 ビットで入れたアプリ）は捕まえて「C ABI は使えない」状態にし、アプリを落とさない
      clipboard/  dialog/  notification/  share/ # 機能ごとの受け口と、ネイティブへ戻す native メソッド

  android_library_capi_test/                     # (新) C ABI のテスト。テスト用の .so（GoogleTest とテストの入口）を持つ。
                                                 # 配る AAR にテスト用のものが混ざらないよう、モジュールを分ける
  android_library_capi_smoke/                    # (新) 配布物だけを使う C のアプリ（Windows の CT-21 に当たる）。
                                                 # ビルドが作った Maven リポジトリ（リリースでは dist の m2/）から 2 つの AAR を解決し、
                                                 # Prefab でヘッダーを使う。R8 を有効にして組む
  AndroidLibraryExample/app/                     # ネイティブのサンプル。Kotlin の API だけを使う
    src/androidTest/                             # (新) 全機能の UI テスト（段階 0c）
  AndroidLibraryExample/testShareTarget/         # (新) UI テスト専用の共有先アプリ。受け取った中身を表示するだけ。配布物に入れない（UI テストの設計書の U-10）
```

無くなるもの:

| 対象 | 時期 |
|---|---|
| `android/unity_android_plugin/`（`unity-android-native-toolkit-*.aar`） | 段階 3 |
| `android/AndroidLibraryExample/` の Gradle のルートとしての役割（`settings.gradle.kts`、`gradlew`、`gradle/`） | 段階 0（D-16） |
| `android/AndroidLibraryExample/android_library/` と `android/AndroidLibraryExample/unity_android_plugin/`（どこからも使っていない古い雛形。Git の管理下にある） | 段階 0 |
| `android_library` の `material` の依存（使っていない） | 段階 0g |

配布物（`dist/<リリース版>/android/`。D-9、D-17）:

| ファイル | 中身 | 使う人 |
|---|---|---|
| `android-native-toolkit-2.0.0.aar` | Kotlin の API | Kotlin / Java のアプリ |
| `android-native-toolkit-capi-2.0.0.aar` | Kotlin の受け口、`jni/<abi>/libntk.so`、`prefab/`（ヘッダー） | C の利用者。`android-native-toolkit-2.0.0.aar` も一緒に入れる |
| `m2/`（ファイルの Maven リポジトリ） | 上の 2 つの AAR と、POM・Gradle Module Metadata。座標は `io.github.kimjh4941:android-native-toolkit:2.0.0` と `io.github.kimjh4941:android-native-toolkit-capi:2.0.0`（D-17） | Gradle で組む利用者。リポジトリを足せば androidx などの依存も解決される。ただし足す場所はホストによって違う（Flutter はプラグインではなくアプリのプロジェクトに足す。Unity が書き出す Gradle は `PREFER_SETTINGS` と flatDir なので、`unity-native-plugin` は m2 を使わず依存を明示的に足す。2c） |
| `include/NativeToolkitC/*.h` | 公開ヘッダー（AAR の中と同じもの） | ヘッダーからバインディングを作る人（ClangSharp、bindgen、ffigen） |

依存の向きは `android_library_capi` → `android_library`。Windows と同じく、**機能の実装は `android_library` にだけ置き**、`android_library_capi` は型の変換（UTF-8 のバイト列と `String`、ハンドルと Kotlin のオブジェクト、関数ポインタと Kotlin のラムダ）だけを受け持つ。

| 利用者 | 使うもの |
|---|---|
| Kotlin / Java のアプリ | `android_library`（今のまま） |
| C の利用者（Unity、Flutter、Rust、Godot、React Native の C++、NDK のアプリ） | `android_library_capi` |

### 3.1 利用者の前提

`android_library_capi` は汎用の C ABI で、C の関数を呼べる言語（C#、Dart、Rust、C / C++、Go、Python の cffi など）から使える。ただし Windows の DLL と違い、次の前提がある。C ABI の設計書では、Windows のスレッドの前提と同じく冒頭に置く。言語ごとの導入の手順（AAR の置き場所、Gradle の依存、`.so` の名前、Prefab、初期化、コールバックの受け方、R8）はマニュアルに書く（段階 4）。

| 前提 | 理由 | 成り立たない使い方 |
|---|---|---|
| Android アプリのプロセスの中で呼び、アプリが Kotlin / Java のコードを持つ（`android:hasCode="true"`） | 中身は JNI で Kotlin を呼ぶので、ART（JavaVM）と Context と AAR のクラスが要る | `adb shell` で動かす単体の実行ファイル。`hasCode="false"` の NativeActivity だけのアプリ |
| アプリの既定のプロセスから呼ぶ | androidx.startup の Initializer は既定のプロセスでしか動かない | 別のプロセス（`android:process`）から呼ぶ場合は、`ntk_android_init` を先に呼ぶ必要がある（D-4） |
| 2 つの AAR と、それが依存するライブラリをアプリの Gradle のビルドに入れる | Kotlin の受け口、manifest の Receiver と Activity、Initializer が AAR に入っている。依存（androidx の core、fragment、startup など）は `m2/` の POM から解決するか、マニュアルの一覧のとおり足す（D-17） | `.so` だけをコピーして `dlopen` する使い方。なお Kotlin だけの利用者にも、2.0.0 から androidx.startup の依存と `InitializationProvider` が入る（`LibraryInitializer`） |
| 自分が作っていないスレッドからのコールバックを受けられる | コールバックは Android の main スレッドから呼ぶ（D-6） | 呼び出し元のスレッドでしか関数ポインタを受けられない仕組み（Dart の `NativeCallable.isolateLocal` など）。Unity は `[MonoPInvokeCallback]`、Dart は `NativeCallable.listener` で受ける |
| Dialog と権限の要求は、アプリが前面にいるときに呼ぶ | 前面の Activity の上に出す。前面が `FragmentActivity` でなければ透明な Activity を起動するが、Android 10 以降はバックグラウンドから Activity を起動できない（D-7） | アプリが後ろにいるときの呼び出し（専用のエラーを返す） |
| アプリの minSdk が 31 以上（D-18） | AAR の minSdk | Android 11 以前の端末 |
| C ABI を使えるのは 64 ビット（`arm64-v8a` か `x86_64`）で動くときだけ | 出荷する `.so` は 64 ビットだけ（D-10） | 32 ビットで入ったアプリ（32 ビットだけの端末、32 ビットの ABI だけを組んだアプリ）。この場合もアプリは落ちないが（`NtkInitializer` が捕まえる）、`.so` が無いので、C# の `DllImport` は `DllNotFoundException`、Dart の `DynamicLibrary.open` は例外になる。利用者はこれを扱うか、`abiFilters` で 64 ビットだけを組む（マニュアルに書く） |
| manifest の merge で、通知の権限とコンポーネントがアプリに入る | `android_library` が通知の機能のために宣言している（`USE_FULL_SCREEN_INTENT`、`SCHEDULE_EXACT_ALARM`、前景サービスの権限、`RECEIVE_BOOT_COMPLETED`、BootReceiver、前景サービス 2 つ） | 要らない権限は、利用者が `tools:node="remove"` で外す（手順をマニュアルに書く。8.6） |

Kotlin / Java のアプリは C ABI を使わず、`android_library` を直接呼ぶ。C ABI を通すと JNI を往復するだけになる。

### 3.2 Windows と同じにするもの、Android で決め直すもの

Windows の C ABI の設計書の決定 E-1〜E-21 と、前提の D-4〜D-10 を次のとおり扱う。

| 扱い | 対象 |
|---|---|
| そのまま引き継ぐ | 名前の規則（`ntk_<機能>_<動詞>`）、エラーは戻り値（機能ごとの `int32_t` の列挙、0 が成功、欠番は詰めない）、UTF-8 だけ（E-7）、真偽値は `int32_t`（E-8）、0 で埋めた構造体が既定値（E-9）、出力はすべてハンドル（E-5）、`struct_size` の読み方（先頭 8 バイト、8 バイト単位で増やす、上限 4096。64 ビットだけを出すので Windows と同じ配置になる。D-10）、すべてのコールバックの `void* user_data` と、ちょうど 1 回呼ぶ `release`（E-12 の形）、`_free(NULL)` は何もしない、`NULL` の入力の扱い（E-15）、U+FFFD への置き換え（E-16）、件数は `size_t`（E-17）、非同期の完了はシステムコードを引数で渡す（E-18）、`ntk_version()` とリテラルの版のマクロ、公開ヘッダーは `<stdint.h>` と `<stddef.h>` だけ・ASCII だけ・C99 と C++ の両方でコンパイルできる |
| Android で決め直す | 寿命の対応先（C++ のオブジェクト → JNI のグローバル参照、E-1）、`ntk_last_system_code()` に入れる値（E-4、D-13）、公開の方法（`.def` → リンカーの version script と `RegisterNatives`、D-5・D-10）、対象の ABI（x64 だけ → `arm64-v8a` と `x86_64`、E-17）、スレッドの規則（STA とメッセージループ → Android の main スレッド。D-6）、`release` を呼ぶスレッド（D-6）、`HWND` の代わりに使うもの（Context と前面の Activity。D-4、D-7）、文字列の変換（JNI の Modified UTF-8 を通さない。8.6） |
| Windows 専用で関係しない | E-6、E-10 の中身、E-11、E-13、E-19、E-20 の中身、E-21 |

### 3.3 OS をまたいだヘッダーの扱い

規約と、OS に依存しない部分のヘッダーは OS 間で共通にし、機能のヘッダーは OS ごとに持つ（D-3）。機能の中身が OS ごとに違うためである（Windows の Clipboard には履歴と遅延レンダリングがあり、Android には URI と sensitive がある。通知の作り方はまったく違う）。**同じ意味の操作には同じ名前を付ける**（たとえば `ntk_clipboard_read` 系）が、OS をまたいで同じヘッダーで書ける 1 つの API にはしない。それは `unity-native-plugin` の C# の層が受け持つ。

ただし、今の Windows の `Common.h` には Windows 専用のもの（`NTK_SYSTEM_CODE_E_OUTOFMEMORY` = HRESULT の値）と「DLL の版」という説明があり、そのままでは共通にできない。C ABI の設計で次の 2 つを決める（8.6）。

- `Common.h` を「OS に依存しない部分」と「OS ごとの定数（`Windows.h` / `Android.h`）」にどう分けるか。共通の部分をリポジトリの 1 か所に置いて両方のビルドから使うか、OS ごとに写して照合スクリプトで一致を確かめるか。Windows の側を直すなら、Windows の C ABI の互換を保つ形（定数を移すだけで値と名前は変えない）にし、ヘッダー・`check_c_abi_contract.py`・Windows のマニュアルを段階 2a で一緒に直す
- `NTK_VERSION` が OS ごとのライブラリの版か、OS をまたいだ規約の版か。C# の 1 つのバインディングで定数を共有できるかに関わる

Share のヘッダーは Windows に無い。Android で初めて作るので、名前は OS に依存しない形にしておく（後で Windows / iOS / macOS に足せるように）。

## 4. Kotlin の API の方針

C ABI の前に、1.2 のロジックを `android_library` へ移し、ネイティブの利用者が Kotlin だけで全機能を使えるようにする。Windows の段階 3（C++ API）に当たるが、Windows のように API を全部書き直すのではなく、**足りない部分を足す**作業になる。

足す API の形（イベントの口、前面の Activity、権限の要求、Context の扱い）は、C ABI の要求（main からの非同期のコールバック、ちょうど 1 回の `release`、複数の登録）で決まる。そのため、**C ABI の設計書のスレッド・寿命・Context の章を先に決めてから、Kotlin の API の設計書を書く**（5.1）。

| 足すもの | 置き場所（案） |
|---|---|
| 通知のタップ・アクション・dismiss を受ける Receiver と、イベントを受け取る口（今はグローバルの listener 1 つ）。**受け手が登録されるまでイベントを保ち、登録したときに 1 回だけ渡す**。プロセスが死んだ後やコールドスタートで、利用者の関数ポインタがまだ登録されていない間に届いたイベントを捨てないため（今のブリッジは捨てている）。保つ件数・期限・順序・重複の扱いは設計書で決める | `notification/presentation/` |
| リソース名からの解決 | `notification/data/` |
| PendingIntent の request code の体系（今は `id + Int.MAX_VALUE/4` などで、衝突と桁あふれの余地がある） | `notification/data/` |
| 予約の保存形式を変える: ライブラリのデータは JSON、利用者が渡した `Intent` は `Intent.toUri` で保存する（Parcel は永続化に使わない）。1.x で保存したデータと Alarm は、2.0.0 への更新の後に一度だけ破棄する（D-11） | `notification/data/` |
| Activity の要らない `canScheduleExactAlarms` と、設定画面を開く処理 | `notification/presentation/` |
| 前面の Activity を追う仕組みと、その上に Dialog と通知の権限の要求を出す口。前面が `FragmentActivity` でなければ透明な `FragmentActivity` を起動する（D-7）。追う仕組みは `android_library` の Initializer（androidx.startup）が登録するので、Kotlin だけの利用者にも効く。Startup を無効にしたアプリや遅い初期化では、明示的な初期化で今の Activity を受け取れるようにする | `common/presentation/`、`dialog/`、`notification/presentation/permission/` |
| Chooser Action の動的 Receiver の一式 | `share/presentation/` |
| Clipboard のエラーの分類（今のブリッジの 7 つのコード） | `clipboard/domain/error/`（`ClipboardDomainError` との対応を決める） |
| Dialog を、ほかの機能と同じ層に分ける（2026-10-03 に決定）。今は `dialog/AndroidDialogFragment.kt` の 1 ファイル（622 行）に、種類・listener 6 つ・表示・結果づくりが入っている。上の「前面の Activity の上に出す口」と完了のコールバック（D-8）を足すのに合わせて、要求と結果（domain）、Dialog を出す port と UseCase（application）、`AndroidDialogFragment` と port の実装（presentation）に分ける。`AndroidDialogFragment` を公開の API に残すか、UseCase だけを公開するかは設計書で決める | `dialog/{domain,application,presentation}/` |
| notification の依存の向きを直す（2026-10-03 に決定）。application が data に依存している（`NotificationUseCases` が `data.repository.NotificationSchedulerSupport` を直接呼ぶ）のを port を通す形にする。presentation の前景サービス 2 つが `NotificationRepositoryImpl` と data の payload を直接使っているのを、application を通す形にする。層の外にある `notification/NotificationShownSupport.kt` を、上のイベントの口に入れる（今の名前の枠は、ブリッジが使うので段階 3 まで残す）。**ただし、既存の公開の口 `NotificationUseCases.isScheduled(context, id, tag)` は、今と同じく data の保存を直接読む形を残す**（2026-10-04 に決定。この口は repository を介さずにライブラリの保存を読むことが今の動作で、port に替えると Startup を無効にした場面などで結果が変わり、1b の「動作を変えない」に反するため。Kotlin の API の設計書 8.14）。application が Android の型（`Notification`、`Service`、`Intent` など）を持つのは、前景サービスに要るので変えない。clipboard と share は依存の向きが守れているので変えない | `notification/application/`、`notification/data/`、`notification/presentation/` |

`shareText` が Chooser Action を JSON 文字列で受け取っている（`ShareTextUseCase.kt` 22 行）のは、Kotlin の API としては型にする。

ブリッジには手を入れない（段階 3 で消すので、委譲の形に作り替えても出荷されない）。そのため段階 1b から 3 までは、移したロジックがブリッジと `android_library` の 2 か所にある。この間に見つけた不具合は `android_library` の側だけを直し、ブリッジの側は直さない。

## 5. 段階

1 段階 = 1 PR を基本にする。Windows と同じく、段階 0a〜0d でテストをそろえてから着手する。

| 段階 | 内容 | 動作の変更 |
|---|---|---|
| 0 | Gradle のルートを `android/` に移す（D-16）。サンプルを `android/AndroidLibraryExample/app` のままモジュールの 1 つにし、全モジュールを相対パスで include する。どこからも使っていない古い雛形もここで消す。`scripts/android/build_android_library_aar.sh`、`scripts/common/publish_docs.sh`、`agent-rules/workflows/` の Gradle の呼び出しを直す。**完了**（`results/2026-10-03-android-c-abi-stage0-result.md`。release の AAR は 1.12.0 の出荷物と中身が同じ） | 無し |
| 0a | スパイク: サンプルの UI テストで扱える項目を確定する（7.2）。UiAutomator で、通知のシェードのタイトル・本文・アクションのボタン・入力欄・dismiss、POST_NOTIFICATIONS のダイアログ、Chooser と Chooser Action、Direct Share、スケジュール通知、前景サービスの通知を扱えるか。アプリ内の Dialog は Espresso / Compose のテストで扱えるか。予約の復元を、2 段の手順（予約 → プロセスの終了か再起動 → 確認）で自動化できるか。アプリの更新で `AlarmManager` の Alarm が残るか（D-11）。**完了**（`results/2026-10-03-android-c-abi-stage0a-spike-result.md`。試した項目はすべて自動化できた。更新の後も Alarm は残る。予約の保存が失われる場合を見つけた） | 無し |
| 0b | サンプルの画面に testTag を付ける（今は全画面で 0 個。Windows の AutomationId に当たる。見た目も動作も変えない）。**完了**（`results/2026-10-03-android-c-abi-stage0b-result.md`） | 無し |
| 0c | Dialog / Notification / Share の UI テストを足す（Clipboard は 14 件ある）。UiAutomator で扱えない項目は、人の確認の手順書にする。テストの依存（UiAutomator 2.4.0 など）は、今のツールチェーンで入る版を使う（8.3 で確かめた範囲では AGP 8.1.1 / compileSdk 34 で入る）。**完了**（`results/2026-10-03-android-c-abi-stage0c-result.md`。設計書の全ケースをテストにし、両方の環境で通る。ライブラリの instrumented テストの失敗 9 件をテストの側で直した） | 無し |
| 0d | `scripts/android/test_android.sh` を作り（unit・instrumented・UI テストをまとめて実行）、**今のコードで全件通ることを確かめ、結果を基準として記録する**。基準は API 35（エミュレータ）と API 36（実機）の 2 つで取る（0h で targetSdk 36 にしたときの変化を見るため。7.2）。**完了**（`results/2026-10-03-android-c-abi-stage0d-result.md`。両方の環境で全 317 件が通り、基準を `scripts/android/baselines/test_android.baseline.<機種>-<API>.json` に保存した。人の確認 CU-01・CU-02 も合格） | 無し |
| 0e | パッケージ名を `com.jonghyunkim.nativetoolkit.*` に変える（D-15）。機械的な改名だけを行い、0d の基準と同じ結果になることを確かめる。ブリッジ（`android.unity.*`）は改名しない（段階 3 で消すので）。改名の前の名前と作り方（`SharedPreferences` の名前、Alarm のコンポーネント名、action の文字列、request code の式（`"tag::id".hashCode()`）、data の URI の scheme、PendingIntent の flags）を結果に記録する（1b で 1.x の Alarm を取り消すときに使う）。**完了**（`results/2026-10-04-android-c-abi-stage0e-result.md`。保存と通信の識別子 3 つは変えず、1b で決める。改名で壊れうる所のテストは両方の環境で通った。全体の実行は 0h の後） | Kotlin の利用者から見たパッケージ名が変わる（2.0.0） |
| 0f | ビルドの道具を上げる: AGP 9.3.1、Gradle 9.7.0、Kotlin 2.4.20（`languageVersion = apiVersion = 2.2`）、AGP 9 の新しい DSL と組み込みの Kotlin、Dokka 2.2.0（`publish_docs.sh` の `dokkaHtml` も直す）、JVM 17。**SDK と依存の版は変えない**。0d の基準と同じ結果になることを確かめる。**完了**（`results/2026-10-04-android-c-abi-stage0f-result.md`。単体テストは debug だけになり、Dokka v2 の対象は `release` の source set。AGP 9 の既定で AAR の `minCompileSdk` が 35 になった） | 無し |
| 0g | 依存と compileSdk を上げる: compileSdk 36、androidx（8.3）、`aarMetadata.minCompileSdk = 36`。使っていない `material` を外し、`fragment` を明示の依存にする。`appcompat` を外せるかも確かめる。0d の基準と同じ結果になることを確かめる。**完了**（`results/2026-10-04-android-c-abi-stage0g-result.md`。ライブラリから `material` と `appcompat` を外し、`fragment` を `api` で明示した。利用者に伝わる stdlib が 2.4.20 になる件を 8.2 に足した） | 利用者の最低条件が 8.3 のとおり上がる |
| 0h | サンプルの targetSdk を 36 にする。UI テストを直してよいのはこの段だけで、直した理由を結果に記録する。**完了**（`results/2026-10-04-android-c-abi-stage0h-result.md`。UI テストは直さずに通った。0e〜0h の後の全体の実行で、両方の環境とも 317 件すべて成功し、0d の基準と同じ） | サンプルの targetSdk が 36 になる |
| 1a | スパイク: NDK のビルド（8.2）。結果で D-4・D-6・D-9・D-10・D-13 を決め、C ABI の設計書を書く。**スパイクは完了**（`results/2026-10-04-android-c-abi-stage1a-spike-result.md`。前提 3 つの直し方を確かめた: Prefab は `c++_static` の共有ライブラリを拒むので `ANDROID_STL=none` + libc++ を手でリンク、`JNI_OnLoad` は 2 回呼ばれうるので冪等に、利用者に伝わる stdlib を 2.2.21 に）。**C ABI の設計書の第 1 部（スレッド・寿命・Context と D-4・D-6・D-8・D-9・D-10・D-13）も決定**（`designs/2026-10-04-android-c-abi-c-abi-design.md`。2 者のレビューを 5 回と、直した所の確かめ）。第 2 部（関数の一覧、対応表、付録 A）は 2b の前に書く | 無し |
| 1b | Kotlin の API を補完する（4 章）。1.2 のロジックを `android_library` へ移し、イベントを保つ口、予約の保存形式と 1.x のデータの破棄、前面の Activity と透明な Activity を足す。サンプルの Receiver を、移したライブラリの仕組みに置き換える。Dialog を層に分け、notification の依存の向きを直す（4 章）。新しい API（Activity の要らない Dialog と権限の要求、イベントの口）を使う画面をサンプルに足す | 1.x で予約した通知を破棄する（D-11）。Share の結果が古い Chooser の選択を新しい要求に付けて届けうる不具合を直す（C ABI の設計書 AC-22）。それ以外の、ネイティブの利用者から見た動作は変えない。Kotlin の利用者に androidx.startup の依存が入る |
| 2a | `check_c_abi_contract.py` と `check_manual_c_examples.py` を OS ごとに動くようにする（共通のモジュールと OS ごとのファイルに分ける。2026-10-05 の利用者の決定、C ABI の設計書 第 2 部 0.3。パス、機能名、操作の数、公開シンボルの読み方、コンパイラを OS ごとの設定にする）。照合の対象に、イベントと完了のコールバック（6 章の振る舞いの集合）を入れる。C ABI の設計で `Common.h` を分けると決めた場合は、Windows の側（ヘッダー、照合、マニュアル）もここで直す（3.3） | 無し（`Common.h` を分ける場合も、Windows の C ABI の名前と値は変えない） |
| 2b | `android_library_capi` を作り、C ABI を実装する。C ABI のテスト（`android_library_capi_test`）と smoke（`android_library_capi_smoke`）。ビルドスクリプトに capi の AAR と `maven-publish` の Maven リポジトリの生成を足し、smoke はその一時的なリポジトリから解決する（リリースのときに `dist/<版>/android/m2/` へ写す）。**完了の条件に 2a の機械照合を入れる**。**完了**（2026-10-10。`results/2026-10-10-android-c-abi-stage2b-result.md`。実装のレビューを 3 回通し、両方の環境の全件の実行で基準を取り直した） | C ABI が増える（新しい配布物） |
| 2c | `unity-native-plugin`（別リポジトリ）を C ABI に移す: AAR のコピー（`PreBuildProcessor` は今、古い 2 つの AAR を必須にしている）、P/Invoke、KGP の適用をやめて実行時の `kotlin-stdlib` 2.2 以上と androidx の依存だけを足す（`PostBuildProcessor` は KGP 2.0.21 を当てており、AGP 9 の Unity ではビルドの失敗の原因になりうる）、Runtime / PlayMode / Player テスト。こちらは対応表を出し、書き換えは向こうで行う。~~2c の成功を段階 3 を始める条件にする~~ **2c の成功を 2.0.0 のリリースの条件にする**（利用者の決定。2026-10-10。下の「順番の理由」）。**申し送りは作成済み**（TC-1。2026-10-10。`results/2026-10-10-android-c-abi-stage2c-handoff.md`。レビューを 2 回通した）。**完了**（2026-10-17。`unity-native-plugin` の `feature/UNT-13`。4 機能が C ABI 2.0.0 を呼び、同梱は `dist/1.13.0/android` の 2 つの AAR だけ。native-toolkit の `a7684dee` で EditMode 1397、PlayMode 337、実機（Pixel 6a、IL2CPP ARM64）166 が通った。32 ビットと Mono は対象外（申し送り 3.1 の訂正）。C ABI の直しの依頼は無かった） | Unity が C ABI を呼ぶ |
| 3 | `unity_android_plugin` を削除する。ビルドスクリプト、`publish_docs.sh`、`scripts/common/check_design_consistency.py`、`scripts/README.md`、`dist/`、Dokka、README、`agent-rules/coding-rules/{android,common}.md`、`agent-rules/workflows/`（write-manual、implement-sample-app など）から外す。**完了**（2026-10-10。`results/2026-10-10-android-c-abi-stage3-result.md`。両方の環境の全件の実行で基準を取り直した。設計 8.13 の 2 つの口の削除が残り） | `unity-android-native-toolkit-*.aar` が無くなる（D-2） |
| 4 | ドキュメント: マニュアルの Android の章に C ABI の節を足す（3 言語）。既存の Android の章の `android.library.*` を新しいパッケージ名に書き換える（dialog と notification の 3 言語で計 75 か所）。2.0.0 の移行ガイド（パッケージ名、ブリッジの AAR の廃止、1.x で予約した通知の破棄、Unity の動作環境）、言語ごとの導入の手順、依存の一覧、権限の外し方を書く。Doxygen と `docs/` を合わせる。**決定（利用者。2026-10-10）: リリース版は 1.13.0（Android のライブラリは 2.0.0。`dist/1.13.0/android/android-native-toolkit-2.0.0.aar`）。マニュアルは Kotlin の API を本文にし、C ABI を各機能の章の節にする。移行ガイドは index に書く**（Windows の F-1、F-3 と同じ。`windows-architecture` の段階 6 の結果）。**完了**（2026-10-10。`results/2026-10-10-android-c-abi-stage4-result.md`。リリース（版、公開、マージとタグ）は 2c の後。`dist/1.13.0` は 2c で使うため先に作った） | - |

**順番の理由**:

- 0e〜0h は、0d の基準と同じ UI テストが通ることで、動作が変わっていないことを確かめる。0f〜0h を 3 つに分けるのは、差が出たときに原因を切り分けるため（Windows の段階 1 で C++20 にしたのと同じ考え方）
- 1a（NDK のスパイク）を 1b の前に置くのは、1b で足す Kotlin の API の形が C ABI の要求で決まるため。1a は 1b に依存しない（NDK の雛形だけで試せる）
- 1b を 2b の前に置くのは、逆にすると C ABI の受け口がブリッジの中のロジックに依存するか、ブリッジのロジックを C ABI 用にもう 1 つ書くことになるため
- 2a を 2b の前に置くのは、C ABI の完了を機械照合で判定するため
- ~~3（ブリッジの削除）は 2c の後。先に消すと `unity-native-plugin` が組めなくなる~~ **3 は 2c を待たずに進める**（利用者の決定。2026-10-10。Unity への申し送りは最後に行う）。`unity-native-plugin` は `dist/` に出した AAR を写して使うので、リポジトリから消しても出し済みの `dist/`（1.12.0 まで）には影響しない。2c の作業で作る `dist/2.0.0` にブリッジの AAR が無いのは、2.0.0 の正しい形である。2c が終わるまで 2.0.0 を出さないこと（下の D-2 の段落）で、Unity が組めなくなる時期は生じない

**段階 3 は段階 2 と同じリリースで出す**（D-2）。Unity は、このリリースから `android_library_capi` の C ABI を P/Invoke で呼ぶ。2c が終わらなければ、2.0.0 のリリースを待つ（ブリッジをもう 1 リリース配る経路は作らない）。

### 5.1 設計書

この README は企画書の役割を持つ。設計書は公開 API を決める段階とテストの段階だけに書く。

| 設計書 | 書く時期 | 書くこと |
|---|---|---|
| UI テスト（**作成済み**: `designs/2026-10-03-android-c-abi-ui-test-design.md`。別モデル 2 者のレビューを 2 回通した） | 0a の後、0b の前 | 機能ごとのテストケースの一覧と、確かめる内容。UiAutomator で扱う項目と人が確かめる項目の分担（0a の結果に基づく）。出発点は既存のサンプルアプリの設計書にある手動確認の観点 |
| C ABI（**第 1 部は作成済み**: `designs/2026-10-04-android-c-abi-c-abi-design.md`。別モデル 2 者のレビューを 5 回通した） | 1a の後。1b の前に、スレッド・寿命・Context の章と D-4・D-6・D-8・D-9・D-10・D-13 の決定を終える。関数の一覧と付録 A のヘッダーまで含めた全体は 2b の前に終える | 公開 API。Windows の設計書と同じ構成（名前の規則、3 つの受け渡し方式、スレッドの前提、エラー、メモリ、`struct_size`、全関数の一覧、付録 A のヘッダー）。**今のブリッジの 69 メソッドと新しい関数の対応表**と、6 章の振る舞いの集合。8.6 の項目 |
| Kotlin の API の補完（**作成済み**: `designs/2026-10-04-android-c-abi-kotlin-api-design.md`。別モデル 2 者のレビューを 5 回と、直した所の確かめ） | C ABI の設計書のスレッド・寿命・Context の章と残りの決定を終えた後、1b の前（C ABI の設計書の全体を待たない） | ネイティブの利用者に公開する Kotlin の API が増える。**今のブリッジの約束が新しい API のどこで守られるかの対応表**を含める |

スパイク（0a、1a）の結果は設計書にせず `results/` に記録する。0b・0c は UI テストの設計書に従う。段階 0・0d・0e〜0h・2a・2c・3・4 は設計書を書かない（この README の表で足りる。2c は対応表を渡す）。

C ABI の設計書は、Windows の設計書を手本に、3.2 の「Android で決め直す」項目と 8.6 を新しく書く。公開 API の 2 本（Kotlin の API の追加分と C ABI）は、これまでと同じく別のモデルにレビューしてもらってから着手する。

置き場所:

```
artifact/topics/android-c-abi/
  README.md                                          # この文書
  designs/
    YYYY-MM-DD-android-c-abi-ui-test-design.md       # 段階 0
    YYYY-MM-DD-android-c-abi-design.md               # 1a の後に書く。スレッド・寿命・Context の章は 1b の前、全体は 2b の前に終える
    YYYY-MM-DD-android-c-abi-kotlin-api-design.md    # 段階 1b
  reviews/
  results/
```

ファイル名に OS 名を入れるのは、`artifact/README.md` の決まり（ファイル名だけで引用されても OS が分かる）に合わせるためである。

### 5.2 段階ごとに壊れる場所

| 場所 | 内容 | 影響する段階 |
|---|---|---|
| `android/AndroidLibraryExample/settings.gradle.kts` | ライブラリを絶対パスで include している。ルートを移すと消える | 0 |
| `scripts/android/build_android_library_aar.sh` | `android/AndroidLibraryExample` の gradlew を呼び、`gradle.properties` の `libraryVersion` を書き換える。ブリッジの AAR も作る。capi の AAR と Maven リポジトリは作らない | 0・2b（capi と m2 を足す）・3 |
| `agent-rules/workflows/release/workflow.md` | Android の配布物を `dist/` に置く手順。m2 とヘッダーが加わる | 2b |
| `scripts/common/publish_docs.sh` | `android/AndroidLibraryExample` の gradlew と、`:android_library:dokkaHtml` / `:unity_android_plugin:dokkaHtml` を呼ぶ | 0・0f（Dokka v2 で `dokkaHtml` が無くなる）・3 |
| `agent-rules/workflows/implement-feature/workflow.md` など | Android の Gradle の呼び出しの手順。write-manual・implement-sample-app などはブリッジを参照している | 0・3 |
| `agent-rules/coding-rules/{android,common}.md`、`scripts/common/check_design_consistency.py`、`scripts/README.md` | ブリッジ（`unity_android_plugin`）を参照している | 3 |
| 予約した通知の保存データと Alarm | クラス名とパッケージ名が入っている（1.4） | 0e（壊れる）・1b（破棄して新しい形式にする） |
| `unity-native-plugin` の `PreBuildProcessor` / `PostBuildProcessor` | 古い 2 つの AAR を必須にし、KGP 2.0.21 を当てている | 2c（直す）・3（直していないと組めない） |
| マニュアル（`manual/<版>/{dialog,notification}.*.md`） | `android.library.*` を 3 言語で計 75 か所参照している | 0e・4 |
| `unity-native-plugin` の `AndroidNotificationManager.cs`（654 行） | 通知の表示のイベントを `AndroidJavaProxy("android.library.notification.NotificationShownSupport$NotificationShownListener")` で受けている。0e の後にこのリポジトリで作った AAR では、クラス名が変わって受け取れなくなる。Unity の側の基準は 1.12.0 の出荷物の AAR で取る | 0e（壊れる）・2c（C ABI に移して消える） |
| `unity-native-plugin` の Runtime テスト | 約 79 件は JSON の組み立てと解析のテストで（2c の申し送りで数え直した。最初の版は約 60 件と書いた）、C ABI では意味を失う。書き換えではなく作り直しになる | 2c |

### 5.3 リリース（1.13.0）

**1.13.0 はリリース済み**（2026-10-18、Mac で実施）。Android のライブラリの版は 2.0.0。

- タグ `1.13.0`（main の `b507c42c`）。`feature/NTKIT-17` は PR #30 で develop に、develop は PR #31 で main にマージした（どちらも `--merge`）。GitHub Release `1.13.0` も公開した（添付ファイルは無い。成果物は `dist/` から配る）
- `docs/1.13.0/` を公開し、`docs/latest/` は 1.13.0 になった（`7941b6c2`、マニュアルは `a9b1e329` で写し直した）
- 出荷した AAR の MD5: `android-native-toolkit-2.0.0.aar` は `9e068bc9492f82a81a23b38ee6dd8d52`、`android-native-toolkit-capi-2.0.0.aar` は `c706a8a6df164f813ef96eee3063282f`。`unity-native-plugin` が通しの検証をした `a7684dee` の AAR と同じ
- `unity-native-plugin`（`unity-native-plugin-05`）に、タグ、Release、AAR と m2 の `.module` が `a7684dee` から変わっていないこと（差分 0 行）、両方の MD5 を伝えた（2026-10-18）。向こうは S4-5（版を 1.13.0 にしてリリースノートを書く）に進む
- Unity の記載は、このリポジトリのマニュアルと README から消し、`unity-native-plugin` のマニュアルに任せた（段階 4 の結果の M-4）
- `verify_manual.sh 1.13.0` の停止項目（画像の参照切れ 30 件）は、1.12.0 から引き継いだまま出荷した（`manual-integrity`）

小さな残り（段階 4 の結果 8 章）:

1. エミュレータ（API 35）の基準は段階 3 のまま。次に全件を流すときに `--baseline` で取り直す
2. エミュレータで時々、`ShareUiTest` の s14 が「the Sharesheet did not open」で失敗する（遅いときに 10 秒で開かない）。直していない

## 6. 公開面の規模

今のブリッジの公開面（調査の結果）:

| 機能 | 公開メソッド | うち操作・問い合わせ | 入力 JSON | listener |
|---|---|---|---|---|
| Clipboard | 15 | 10 | 4 種 | 2 |
| Dialog | 13 | 6 | 無し（位置引数） | 6 |
| Notification | 27 | 20 | 3 種（style 6 種、action、view action、リソース参照などが入れ子） | 3 |
| Share | 14 | 9 | 6 種 | 2（メソッドは 3） |
| 計 | 69 | 45 | | 13（メソッドは 14） |

C ABI が置き換えるのは、45 の操作だけでなく、**次の振る舞いの集合**である（D-5）。これを C ABI の設計書の対応表と 2a の機械照合の対象にする。操作だけを数えると、イベントを置き換えないまま段階 3 でブリッジを消せてしまう。

| 種類 | 中身 |
|---|---|
| 操作・問い合わせ | 45（上の表） |
| 操作の完了 | Clipboard / Notification / Share の操作の結果（今の `on*Operation`）、Dialog の 6 種の結果 |
| 自発のイベント | Clipboard の変更、通知のタップ・アクション・dismiss、通知の shown、Chooser Action、Share の選ばれたアプリ（今の `onShareResult`。C ABI では要求の ID を付けたイベントにする。C ABI の設計書 AC-22） |
| 登録と解除 | 上のイベントの受け手の登録と解除（今の `set*Listener` / `clear*Listener`）、Clipboard の監視の開始と停止 |
| 追加 | 通知の権限の要求（今は C# が Unity の `Permission.RequestUserPermission` で済ませている） |

この集合に ID を付けた表（操作 BH-01〜BH-45、イベント EV-01〜EV-05、登録と解除 RG-01〜RG-06、追加 PR-01）と、それぞれを置き換える C の関数は、C ABI の設計書 第 2 部（`designs/2026-10-05-android-c-abi-c-abi-design-part2.md`）の 10 章にある。2a の機械照合はこの表を読む。

Windows では 47 の操作が 105 の C 関数になった（ハンドルの読み取り関数とビルダーで増える）。Android は 155 の関数になった（第 2 部 8.2）。Notification が 86 で、そのうちビルダー（通知の内容 40、チャンネル 11）が半分ほどを占める。

`android_library` にあるがブリッジが公開していないもの（CallStyle、`getActive`、`createChannels`、`restoreScheduled`、Media の style）は 2.0.0 の C ABI に入れない（D-5）。後から関数を足せば互換を保てる。

## 7. 検証方法

| 層 | 手段 | 守るもの |
|---|---|---|
| Kotlin の単体テスト | `android_library` の unit テスト（今 83 件） | ライブラリの内部 |
| instrumented テスト | `android_library` の androidTest（今 20 件）。1b で、移すロジックに当たるブリッジのテストを書き直して足す | Android の API を通した動作 |
| C ABI のテスト | `android_library_capi_test`: テスト用の `.so`（GoogleTest とテストの入口）を instrumented テストから動かす。C ABI は JavaVM と Context が要るので、端末かエミュレータの上でしか試せない | NULL と不正な入力の拒否、`struct_size`、`release` の回数と競合、スレッド、attach / detach、UTF-8 と Modified UTF-8、JNI の例外、初期化（自動・明示・Startup の無効・`dlopen` だけ・別の provider が先） |
| smoke | `android_library_capi_smoke`: ビルドが作った Maven リポジトリから 2 つの AAR だけを解決し、Prefab のヘッダーで組む C のアプリ。R8 を有効にした release で組み、`arm64-v8a` と `x86_64` の両方でリンクする | 配布物だけで使えること。R8 を有効にした利用者で JNI の名前が壊れないこと |
| サンプルの UI テスト | `AndroidLibraryExample` の androidTest（段階 0c で全機能に広げた。今 125 件: 通常の 115 件、`HostState` 6 件、`Host` の 1 段目 3 件、雛形 1 件）。API 35（エミュレータ）と API 36（実機） | 0e〜0h と 1b の前後で、ネイティブの利用者から見た動作が変わらないこと |
| 更新のテスト | 1.x のサンプルで予約した後に 2.0.0 へ更新する（0a で確かめる 2 段の手順を使う）。保存した予約（`persistAcrossBoot=true`）は Alarm が取り消され保存データが消えること、保存しなかった予約は発火しても何も表示されずアプリが落ちないこと、新しく予約できることを確かめる | D-11 |
| 32 ビットのテスト | 64 ビットの端末に `adb install --abi armeabi-v7a` でサンプル（32 ビットの ABI も組んだもの）を入れ、起動して Kotlin の機能が使えることを確かめる（`.so` が無いので C ABI の関数そのものが存在しない。C ABI の利用者の側の扱いは 3.1 のとおりマニュアルの契約にする） | D-10 |
| Unity | `unity-native-plugin` の Android のテスト（今の Runtime はメソッド 97・展開後 116 ケース、PlayMode はメソッド 11（`[UnityTest]`。実機の Player で流す。最初の版の 12 はログの文字列の `[Test]` を数えていた。2c の申し送りで数え直した）。C ABI に合わせて作り直す）と Player テスト | Unity から C ABI を通した動作。別リポジトリで行う（段階 2c） |

件数は、ランナーが報告する展開後の件数で記録する（`test_android.sh` の基準も同じ）。

**全体の実行の時期**（2026-10-04 に決定）: 全体の実行（両方の環境、Host を含む）は 1 回に約 1 時間かかる（0h の後の実行で、実機 19 分、エミュレータ 46 分。順に流すので合わせて 65 分）。そこで、各段・各機能を直した直後は、ビルドと単体テスト、直した所に関係するテストだけを両方の環境で流す（例: 1b で Dialog を直したら `--filter Dialog`）。全体を流して 0d の基準と比べるのは、区切りの 2 回（0h の後と 1b の後）とする。各段は別のコミットにするので、区切りで落ちたら段ごとに遡って原因を探す。Windows（windows-architecture）は段階ごとに全件を流したが、全件が 1 回 8〜24 分だったからで、Android はその 3〜8 倍かかり、端末の再起動も伴うので分ける。

**ABI ごとに確かめられる範囲**（2026-10-03 に確認）: 試験環境は 2 つとも arm64 である（実機の Pixel 6a、Apple Silicon の Mac の上のエミュレータ。Apple Silicon の Mac のエミュレータは arm64 のイメージしか動かせない）。

| ABI | 手元で確かめられること |
|---|---|
| `arm64-v8a` | C ABI のテスト・smoke を実機とエミュレータの両方で動かす |
| `x86_64` | 動かせない。組めること、公開シンボル（`nm -D`）、16 KB の整列、smoke のリンクだけを確かめる。動かす確認は `x86_64` のエミュレータを動かせる環境（CI の Linux のランナーか、Intel の機械）で行い、それまでは段階 2b の結果に「実行していない」と明記する |
| `armeabi-v7a`（出荷しない） | 実機で、32 ビットで入れたサンプルが落ちないこと（32 ビットのテスト）だけ |

1b は「動作を変えない」移設なので、Windows の段階 3 と同じく、**移す前後で同じサンプルの UI テストが通ること**を根拠にする。ただし、移すロジックの多く（リソース名の解決、request code、Clipboard のエラー、Activity の要らない Dialog と権限の要求）はサンプルの UI テストを通らない。そこで 1b の完了の条件に、次の 2 つを足す。

- 移すロジックに当たるブリッジのテスト（unit 77 件・instrumented 10 件のうちの該当分）を `android_library` のテストに書き直し、すべて通ること
- 新しい API を使う画面をサンプルに足し、UI テストで通すこと

今のブリッジのテストそのものは基準にしない。ブリッジは段階 3 で消え、Unity は C ABI を呼ぶ形に書き換わるので、ブリッジの動作を前後で比べる場面が無い。

### 7.1 サンプルの UI テストで守れる範囲

Windows では、移行前のサンプルが C ABI を呼んでいたので、サンプルの UI テストがそのまま C ABI の動作の基準になった。**Android のサンプルはブリッジを通らず、`android_library` を直接呼んでいる**（`AndroidLibraryExample` は `unity_android_plugin` に依存しない決まり）。そのため、サンプルの UI テストで守れるのは、ネイティブの利用者から見た動作だけである。

| 守るもの | 基準 | 1b で変わる所 |
|---|---|---|
| ネイティブの利用者から見た動作 | サンプルの UI テスト（段階 0c） | サンプルが自前で持つ Receiver 3 つを、`android_library` に移した仕組みに置き換える。**通知のタップ・アクション・dismiss と Chooser Action がこれまでどおり届くこと**を UI テストで確かめる。ここが 1b でいちばん壊れやすい |
| Unity から見た動作 | 前後の比較はしない。Unity は `android_library_capi` を呼ぶ形に書き換わり、ブリッジは 1b で手を入れずに段階 3 で消す | 無し。変わる振る舞いは、C ABI の設計書の対応表（今のブリッジの 69 メソッドと 6 章の振る舞いの集合 → 新しい関数）に書く |
| C ABI | C ABI のテストと smoke（段階 2b）、`unity-native-plugin` の C ABI 版のテスト（段階 2c） | 新規なので前後の比較は無い |

サンプルは段階 2 以降も Kotlin の API だけを使い、C ABI は使わない（Windows でもサンプルは C++ API だけを使う）。

### 7.2 UiAutomator と人の確認の使い分け

基本は自動化する。アプリ内の画面と Dialog は Compose / Espresso のテストで、通知のシェード・権限のダイアログ・Chooser などのシステムの UI は UiAutomator で扱う。**扱えないと段階 0a で確かめた項目だけ**を人の確認にし、手順書を用意する（Windows の computer use の決まり（`windows-architecture/README.md` 7.3）に合わせ、判定があいまいなら失敗とする）。

システムの UI は OS の版で見た目と構造が変わるので、UI テストは版を固定した 2 つの環境で流す（2026-10-03 に決定）。

| 環境 | 機種と版 | 使い道 |
|---|---|---|
| 実機（開発用。利用者の確認済み） | Pixel 6a、Android 16（API 36）、`google/bluejay/bluejay:16/BP2A.250705.008/13578956`、ABI は `arm64-v8a` / `armeabi-v7a` / `armeabi`、表示言語は en-US | API 36 の基準。32 ビットのテスト（D-10。Pixel 7 以降は 64 ビット専用なので、この端末で行う）。システムの自動更新は切る。fingerprint が変わったら基準を取り直す |
| エミュレータ | `Pixel_8_Android_15`（API 35）、`google/sdk_gphone64_arm64/emu64a:15/AE3A.240806.036/12592187`、イメージは `system-images/android-35/google_apis_playstore/arm64-v8a`（Apple Silicon の Mac の上）、1080x2400、420dpi、表示言語は en-US | API 35 の基準。fingerprint が変わったら基準を取り直す |

段階 0a のスパイク（`results/2026-10-03-android-c-abi-stage0a-spike-result.md`）で、試した項目はすべて自動化できると確かめた。自動化しないのは次の 2 つだけである。

| 項目 | 理由 | 扱い |
|---|---|---|
| 画像の中身（BigPicture、大きいアイコン、カスタムビューの画像） | 画像の要素があることは分かるが、どの画像かは分からない（Windows と同じ） | 人の確認（Claude のデスクトップアプリの computer use で画面を見る） |
| 音・振動 | UI からは確かめられない | 対象外。チャンネルの設定値は API で確かめる |

自動化するもの: アプリ内の画面と Dialog、通知のシェードのタイトル・本文・展開・アクションのボタン・dismiss（行を幅いっぱいにスワイプ）・進捗・グループ・CallStyle・Media の style（Android 16 ではシェードの中に出た）・スケジュール通知、通知の権限のダイアログ（取り消しはホストで行う）、Chooser と Chooser Action、Direct Share の共有先が Chooser に並ぶこと、設定画面を開く 3 つの操作、Toast（アクセシビリティのイベントで読む）。アプリの更新と端末の再起動をまたぐ予約は、`test_android.sh` から 2 段の手順（予約 → `adb install -r` か `adb reboot` → `dumpsys notification`）で確かめる。通知の中の入力欄（RemoteInput）は、ライブラリにもサンプルにも無いので対象外とする。
